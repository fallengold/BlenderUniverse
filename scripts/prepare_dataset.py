#!/usr/bin/env python3
# ruff: noqa: E501
"""Download BlenderUniverse dataset from Hugging Face and restore external resources.

Supports --download (via huggingface_hub) to fetch the dataset snapshot into
--dataset-root (default: ../BlenderUniverse-v1-public), plus automated restoration
of non-redistributed resources listed in <dataset-root>/prepare_manifest.json.

Standalone script (zero dependency on blender_universe internals).
Supports:
  - blenderkit       : Official BlenderKit API (requires BLENDERKIT_API_KEY env var).
                       Optional --blender-bin to localize broken library refs on the
                       re-saved scenes.
  - bilibili         : Direct anonymous download via /x/frontend/finger/spi + WBI
                       playurl (no login required; optional --bilibili-cookie /
                       BILIBILI_COOKIE upgrades resolution from 480p to 720p/1080p).
                       Crops/trims scale proportionally to stream resolution.
                       AI watermark removal / delogo / drawbox are intentionally skipped.
  - youtube          : Via yt-dlp (requires yt-dlp installed) + ffmpeg frame/clip extraction.
  - http_file        : Direct HTTP/HTTPS downloads with Wayback/mirror fallback_urls.
                       Supports HF_TOKEN env var for gated HuggingFace datasets (e.g. DL3DV).
  - http_pdf_page    : Downloads PDF (with fallback_urls) and renders/extracts page or
                       embedded image with optional normalized crop_box_norm.
  - hf_dataset_row   : Fetches an image row from a public HuggingFace dataset via the
                       datasets-server API (no `datasets` library required) + optional rotate.
  - minecraft_assets : Reconstructs edit-S06 Minecraft 1.21.1 resource zip + catalog PNG
                       deterministically from official Mojang client.jar.

Special manifest statuses:
  - prepare                  : Automated restoration via this script.
  - manual_download_required : Upstream blocks automated fetch (e.g. Cloudflare/bot check).
                               Place the file in <local-source>/<task_id>/<filename> (or
                               <local-source>/<rel_path>) and re-run with --local-source.
  - unavailable_upstream     : Asset permanently removed upstream (e.g. HTTP 404).

Safety: API keys and cookies are never printed to stdout/stderr/logs.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import fnmatch
import hashlib
import io
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zipfile
from typing import Any

UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
BILI_BASE_HDRS = {
    "User-Agent": UA,
    "Referer": "https://www.bilibili.com/",
    "Origin": "https://www.bilibili.com",
}
WBI_MIXIN_TAB = (
    46, 47, 18, 2, 53, 8, 23, 32, 15, 50, 10, 31, 58, 3, 45, 35,
    27, 43, 5, 49, 33, 9, 42, 19, 29, 28, 4, 37, 1, 51, 25, 13,
    39, 12, 48, 26, 21, 56, 57, 24, 63, 14, 7, 59, 11, 54, 16, 36,
    55, 22, 30, 34, 41, 44, 17, 20, 38, 52, 60, 6, 0, 62, 61, 40,
)
WBI_SAFE = "!~()*'-._"


def _find_ffmpeg() -> str | None:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg  # type: ignore

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def _encode_url(url: str) -> str:
    """Percent-encode only non-ASCII characters and spaces without touching signed query strings."""
    if all(32 < ord(c) < 127 for c in url):
        return url
    parts = urllib.parse.urlsplit(url)
    path = "".join(c if 32 < ord(c) < 127 else urllib.parse.quote(c) for c in parts.path)
    query = "".join(c if 32 < ord(c) < 127 else urllib.parse.quote(c) for c in parts.query)
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc, path, query, parts.fragment))


def _atomic_place(src_tmp: pathlib.Path, target_paths: list[str], dataset_root: pathlib.Path) -> None:
    if not target_paths:
        raise ValueError("entry has empty target_paths")
    primary = dataset_root / target_paths[0]
    primary.parent.mkdir(parents=True, exist_ok=True)
    if primary.exists() or primary.is_symlink():
        primary.unlink()
    shutil.move(str(src_tmp), str(primary))
    for rel in target_paths[1:]:
        dst = dataset_root / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if dst.exists() or dst.is_symlink():
            dst.unlink()
        try:
            os.link(primary, dst)
        except OSError:
            shutil.copy2(primary, dst)


def _write_bytes_atomic(data: bytes, target_paths: list[str], dataset_root: pathlib.Path) -> None:
    if not data:
        raise RuntimeError("refusing to write empty file")
    primary = dataset_root / target_paths[0]
    primary.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".prep_", dir=str(primary.parent))
    tmp_path = pathlib.Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        _atomic_place(tmp_path, target_paths, dataset_root)
    finally:
        tmp_path.unlink(missing_ok=True)


def _http_get_bytes(
    url: str,
    *,
    headers: dict[str, str] | None = None,
    timeout: int = 60,
    direct: bool = False,
    retries: int = 3,
) -> bytes:
    enc = _encode_url(url)
    hdrs = {"User-Agent": UA}
    if headers:
        hdrs.update(headers)
    opener = (
        urllib.request.build_opener(urllib.request.ProxyHandler({}))
        if direct
        else urllib.request.build_opener()
    )
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(enc, headers=hdrs)
            with opener.open(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            last_err = e
            if (
                e.code == 403
                and not any(k.lower() in ("authorization", "cookie") for k in hdrs)
                and (curl_bin := shutil.which("curl")) is not None
            ):
                proc = subprocess.run(
                    [curl_bin, "-fsSL", "--max-time", str(timeout), enc],
                    capture_output=True,
                )
                if proc.returncode == 0 and proc.stdout:
                    return proc.stdout
            if e.code in (429, 500, 502, 503, 504) and attempt + 1 < retries:
                time.sleep(1.5 * (attempt + 1))
                continue
            raise
        except Exception as e:
            last_err = e
            if attempt + 1 < retries:
                time.sleep(1.5 * (attempt + 1))
                continue
            raise
    raise RuntimeError(str(last_err))


class BilibiliSession:
    """Thread-safe anonymous (or cookie-upgraded) Bilibili direct-network session."""

    def __init__(self, cookie: str | None = None) -> None:
        self._lock = threading.Lock()
        self._cookie = (cookie or "").strip()
        self._hdrs: dict[str, str] | None = None
        self._mixin_key: str | None = None
        self._video_locks: dict[str, threading.Lock] = {}

    def _ensure_init(self) -> tuple[dict[str, str], str]:
        with self._lock:
            if self._hdrs is not None and self._mixin_key is not None:
                return self._hdrs, self._mixin_key
            if self._cookie:
                ck = self._cookie
            else:
                spi = json.loads(
                    _http_get_bytes(
                        "https://api.bilibili.com/x/frontend/finger/spi",
                        headers=BILI_BASE_HDRS,
                        direct=True,
                    ).decode("utf-8")
                )
                ck = f"buvid3={spi['data']['b_3']}; buvid4={spi['data']['b_4']}"
            hdrs = {**BILI_BASE_HDRS, "Cookie": ck}
            nav = json.loads(
                _http_get_bytes(
                    "https://api.bilibili.com/x/web-interface/nav",
                    headers=hdrs,
                    direct=True,
                ).decode("utf-8")
            )
            wbi = nav["data"]["wbi_img"]
            raw = (
                wbi["img_url"].rsplit("/", 1)[-1].split(".")[0]
                + wbi["sub_url"].rsplit("/", 1)[-1].split(".")[0]
            )
            self._mixin_key = "".join(raw[i] for i in WBI_MIXIN_TAB)[:32]
            self._hdrs = hdrs
            return self._hdrs, self._mixin_key

    def _wbi_qs(self, params: dict[str, Any], mixin_key: str) -> str:
        p = dict(params)
        p["wts"] = int(time.time())
        q = "&".join(
            f"{k}={urllib.parse.quote(str(p[k]), safe=WBI_SAFE)}"
            for k in sorted(p)
        )
        p["w_rid"] = hashlib.md5((q + mixin_key).encode("utf-8")).hexdigest()
        return urllib.parse.urlencode(p)

    def ensure_video(self, bvid: str, part: int, cache_dir: pathlib.Path) -> pathlib.Path:
        with self._lock:
            vlock = self._video_locks.setdefault(bvid, threading.Lock())
        with vlock:
            cache_dir.mkdir(parents=True, exist_ok=True)
            out = cache_dir / f"bilibili_{bvid}_p{part}.mp4"
            if out.exists() and out.stat().st_size > 10_000:
                return out
            hdrs, mixin_key = self._ensure_init()
            view = json.loads(
                _http_get_bytes(
                    f"https://api.bilibili.com/x/web-interface/view?bvid={bvid}",
                    headers=hdrs,
                    direct=True,
                ).decode("utf-8")
            )
            if view.get("code") != 0:
                raise RuntimeError(f"Bilibili view API error for {bvid}: code={view.get('code')}")
            pages = view["data"]["pages"]
            page = next((pg for pg in pages if pg.get("page") == part), pages[0])
            cid = page["cid"]
            qs = self._wbi_qs(
                {"bvid": bvid, "cid": cid, "qn": 80, "fnval": 4048, "fnver": 0, "fourk": 1, "try_look": 1},
                mixin_key,
            )
            play = json.loads(
                _http_get_bytes(
                    f"https://api.bilibili.com/x/player/wbi/playurl?{qs}",
                    headers=hdrs,
                    direct=True,
                ).decode("utf-8")
            )
            vids = ((play.get("data") or {}).get("dash") or {}).get("video") or []
            h264 = [x for x in vids if (x.get("codecs") or "").startswith("avc")]
            pool = h264 or vids
            if not pool:
                raise RuntimeError(f"Bilibili playurl returned no video streams for {bvid}")
            best = max(
                pool,
                key=lambda x: ((x.get("width") or 0) * (x.get("height") or 0), x.get("bandwidth") or 0),
            )
            urls = [best.get("baseUrl") or best.get("base_url")] + (
                best.get("backupUrl") or best.get("backup_url") or []
            )
            last_err: Exception | None = None
            for u in urls:
                if not u:
                    continue
                try:
                    data = _http_get_bytes(u, headers=BILI_BASE_HDRS, timeout=120, direct=True)
                    tmp = out.with_suffix(".mp4.tmp")
                    tmp.write_bytes(data)
                    tmp.replace(out)
                    return out
                except Exception as e:
                    last_err = e
            raise RuntimeError(f"Bilibili CDN download failed for {bvid}: {last_err}")


def _probe_video_dims(ffmpeg: str, path: pathlib.Path) -> tuple[int, int]:
    p = subprocess.run([ffmpeg, "-hide_banner", "-i", str(path)], capture_output=True, text=True)
    m = re.search(r"Video:.*?,\s*(\d{2,5})x(\d{2,5})", p.stderr)
    return (int(m.group(1)), int(m.group(2))) if m else (0, 0)


def _crop_filter(crop_norm: list[float] | None, vw: int, vh: int, even: bool = False) -> str | None:
    if not crop_norm or vw <= 0 or vh <= 0:
        return None
    x0, y0, x1, y1 = crop_norm
    if x0 <= 0.001 and y0 <= 0.001 and x1 >= 0.999 and y1 >= 0.999:
        return None
    cx = max(0, int(round(x0 * vw)))
    cy = max(0, int(round(y0 * vh)))
    cw = max(2, int(round((x1 - x0) * vw)))
    ch = max(2, int(round((y1 - y0) * vh)))
    cw = min(cw, vw - cx)
    ch = min(ch, vh - cy)
    if even:
        cw = max(2, cw - (cw % 2))
        ch = max(2, ch - (ch % 2))
    return f"crop={cw}:{ch}:{cx}:{cy}"


def _extract_media(
    ffmpeg: str,
    src_video: pathlib.Path,
    entry: dict[str, Any],
    dataset_root: pathlib.Path,
) -> None:
    params = entry.get("params") or {}
    vw, vh = _probe_video_dims(ffmpeg, src_video)
    out_ext = pathlib.Path(entry["target_paths"][0]).suffix.lower()
    primary = dataset_root / entry["target_paths"][0]
    primary.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".prep_", suffix=out_ext, dir=str(primary.parent))
    os.close(fd)
    tmp_path = pathlib.Path(tmp_name)
    try:
        crop_norm = params.get("crop_box_norm")
        if out_ext in (".jpg", ".jpeg", ".png"):
            ts = float(params.get("timestamp_seconds", 0.0))
            vf_parts = []
            cf = _crop_filter(crop_norm, vw, vh, even=False)
            if cf:
                vf_parts.append(cf)
            cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{ts:.3f}", "-i", str(src_video)]
            if vf_parts:
                cmd += ["-vf", ",".join(vf_parts)]
            cmd += ["-frames:v", "1"]
            if out_ext in (".jpg", ".jpeg"):
                cmd += ["-q:v", "2"]
            cmd.append(str(tmp_path))
        else:
            start = float(params.get("start_seconds", 0.0))
            end = params.get("end_seconds")
            speed = float(params.get("speed_factor", 1.0))  # >1 means slow down
            vf_parts = []
            if speed and abs(speed - 1.0) > 1e-3:
                vf_parts.append(f"setpts={speed:.4f}*PTS")
            cf = _crop_filter(crop_norm, vw, vh, even=True)
            if cf:
                vf_parts.append(cf)
            # Ensure even dims for H.264 yuv420p
            if not cf and (vw % 2 != 0 or vh % 2 != 0):
                vf_parts.append("scale=trunc(iw/2)*2:trunc(ih/2)*2")
            cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{start:.3f}", "-i", str(src_video)]
            if end is not None:
                cmd += ["-t", f"{max(0.1, float(end) - start):.3f}"]
            if vf_parts:
                cmd += ["-vf", ",".join(vf_parts)]
            cmd += ["-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(tmp_path)]
        subprocess.run(cmd, check=True)
        if not tmp_path.exists() or tmp_path.stat().st_size == 0:
            raise RuntimeError(f"ffmpeg produced empty output for {entry['task_id']}/{entry['rel_path']}")
        _atomic_place(tmp_path, entry["target_paths"], dataset_root)
    finally:
        tmp_path.unlink(missing_ok=True)


def _localize_blend_with_blender(blender_bin: str, blend_path: pathlib.Path) -> None:
    """Deterministic cleanup matching Blender 5.2 preparation: localize broken library refs & drop unused libs."""
    expr = (
        "import bpy\n"
        "for ng in list(bpy.data.node_groups):\n"
        "    if ng.library is not None:\n"
        "        try: ng.make_local()\n"
        "        except Exception: pass\n"
        "for lib in list(bpy.data.libraries):\n"
        "    if lib.users == 0:\n"
        "        try: bpy.data.libraries.remove(lib)\n"
        "        except Exception: pass\n"
        "bpy.ops.wm.save_as_mainfile(filepath=" + repr(str(blend_path)) + ")\n"
    )
    proc = subprocess.run(
        [blender_bin, "--background", "--factory-startup", str(blend_path), "--python-expr", expr],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    if proc.returncode != 0:
        msg = (proc.stderr or "").strip().splitlines()
        hint = msg[-1] if msg else f"exit={proc.returncode}"
        print(
            f"  WARN [blenderkit] skipped optional library localization for {blend_path.name} "
            f"(keeping raw .blend; Blender 5.x required): {hint}",
            file=sys.stderr,
            flush=True,
        )


def _prepare_blenderkit(
    entry: dict[str, Any],
    dataset_root: pathlib.Path,
    bk_key: str,
    blender_bin: str | None,
) -> None:
    if not bk_key:
        raise RuntimeError("BLENDERKIT_API_KEY env var is not set")
    params = entry["params"]
    bid = params["asset_base_id"]
    vid = params.get("asset_version_id")
    auth = {"Authorization": f"Bearer {bk_key}", "User-Agent": "BlenderKit-Client/3.12"}

    item = None
    if vid:
        try:
            item = json.loads(_http_get_bytes(f"https://www.blenderkit.com/api/v1/assets/{vid}/", headers=auth).decode("utf-8"))
        except Exception:
            item = None
    if not item or not item.get("files"):
        q = urllib.parse.urlencode({"query": f"asset_base_id:{bid}"})
        search = json.loads(_http_get_bytes(f"https://www.blenderkit.com/api/v1/search/?{q}", headers=auth).decode("utf-8"))
        results = search.get("results") or []
        if not results:
            raise RuntimeError(f"BlenderKit asset not found for {entry['task_id']}")
        item = results[0]

    blend_entry = next((f for f in (item.get("files") or []) if f.get("fileType") == "blend"), None)
    if not blend_entry:
        raise RuntimeError(f"No .blend file entry returned for {entry['task_id']}")
    dl_meta_url = blend_entry.get("downloadUrl")
    if not dl_meta_url:
        raise RuntimeError(f"No downloadUrl returned for {entry['task_id']} (check BlenderKit subscription plan)")
    sep = "&" if "?" in dl_meta_url else "?"
    dl_meta_url = f"{dl_meta_url}{sep}scene_uuid={uuid.uuid4()}"
    dl_meta = json.loads(_http_get_bytes(dl_meta_url, headers=auth).decode("utf-8"))
    file_url = dl_meta.get("filePath")
    if not file_url:
        raise RuntimeError(f"BlenderKit download ticket missing filePath for {entry['task_id']}")
    blend_bytes = _http_get_bytes(file_url, timeout=300)
    if not blend_bytes:
        raise RuntimeError(f"Downloaded empty .blend for {entry['task_id']}")

    primary = dataset_root / entry["target_paths"][0]
    primary.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".prep_", suffix=".blend", dir=str(primary.parent))
    tmp_path = pathlib.Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(blend_bytes)
        if params.get("localize_libraries") and blender_bin:
            _localize_blend_with_blender(blender_bin, tmp_path)
        _atomic_place(tmp_path, entry["target_paths"], dataset_root)
    finally:
        tmp_path.unlink(missing_ok=True)


def _fetch_with_fallbacks(entry: dict[str, Any], hf_token: str | None) -> bytes:
    urls = [entry["source_url"]] + list(entry.get("fallback_urls") or [])
    last_err: Exception | None = None
    for u in urls:
        if not u:
            continue
        hdrs: dict[str, str] = {}
        if hf_token and "huggingface.co/" in u:
            hdrs["Authorization"] = f"Bearer {hf_token}"
        try:
            return _http_get_bytes(u, headers=hdrs, timeout=180)
        except Exception as e:
            last_err = e
    raise RuntimeError(f"All URLs failed for {entry['task_id']}/{entry['rel_path']}: {last_err}")


def _prepare_http_file(
    entry: dict[str, Any],
    dataset_root: pathlib.Path,
    cache_dir: pathlib.Path,
    ffmpeg: str | None,
    hf_token: str | None,
) -> None:
    params = entry.get("params") or {}
    if params.get("requires_hf_token") and not hf_token:
        raise RuntimeError("HF_TOKEN env var required (accept upstream dataset terms on HuggingFace)")

    data = _fetch_with_fallbacks(entry, hf_token)
    out_ext = pathlib.Path(entry["target_paths"][0]).suffix.lower()
    # Reject HTML error/landing pages masquerading as binary media
    if out_ext in (".jpg", ".jpeg", ".png", ".webp", ".gif", ".mp4", ".webm", ".pdf", ".step", ".zip", ".blend"):
        head = data[:256].lstrip().lower()
        if head.startswith((b"<!doctype html", b"<html")):
            raise RuntimeError(f"Received HTML instead of {out_ext} from {entry['source_url']}")
    crop_norm = params.get("crop_box_norm")
    rotate = params.get("rotate", 0)
    ts = params.get("timestamp_seconds")

    if ts is not None and out_ext in (".jpg", ".jpeg", ".png"):
        if not ffmpeg:
            raise RuntimeError("ffmpeg required to extract frame from video")
        cache_dir.mkdir(parents=True, exist_ok=True)
        h = hashlib.sha256(entry["source_url"].encode("utf-8")).hexdigest()[:12]
        vtmp = cache_dir / f"httpvid_{h}.mp4"
        if not vtmp.exists():
            vtmp.write_bytes(data)
        _extract_media(ffmpeg, vtmp, entry, dataset_root)
        return

    needs_convert = (
        (out_ext == ".png" and not data.startswith(b"\x89PNG\r\n\x1a\n"))
        or (out_ext in (".jpg", ".jpeg") and not data.startswith(b"\xff\xd8"))
    )
    if crop_norm or rotate or needs_convert:
        from PIL import Image  # type: ignore

        im = Image.open(io.BytesIO(data))
        if rotate:
            im = im.rotate(rotate, expand=True)
        if crop_norm:
            x0, y0, x1, y1 = crop_norm
            im = im.crop((int(x0 * im.width), int(y0 * im.height), int(x1 * im.width), int(y1 * im.height)))
        buf = io.BytesIO()
        fmt = "PNG" if out_ext == ".png" else "JPEG"
        if fmt == "JPEG" and im.mode not in ("RGB", "L"):
            im = im.convert("RGB")
        elif fmt == "PNG" and im.mode not in ("RGB", "RGBA", "L", "LA"):
            im = im.convert("RGBA" if "transparency" in im.info else "RGB")
        im.save(buf, format=fmt, quality=92)
        data = buf.getvalue()

    _write_bytes_atomic(data, entry["target_paths"], dataset_root)


def _prepare_http_pdf_page(
    entry: dict[str, Any],
    dataset_root: pathlib.Path,
    cache_dir: pathlib.Path,
    pdf_locks: dict[str, threading.Lock],
    meta_lock: threading.Lock,
) -> None:
    params = entry.get("params") or {}
    urls = [entry["source_url"]] + list(entry.get("fallback_urls") or [])
    key = hashlib.sha256(entry["source_url"].encode("utf-8")).hexdigest()[:16]
    with meta_lock:
        lock = pdf_locks.setdefault(key, threading.Lock())
    with lock:
        cache_dir.mkdir(parents=True, exist_ok=True)
        pdf_path = cache_dir / f"pdf_{key}.pdf"
        if not (pdf_path.exists() and pdf_path.stat().st_size > 1000 and pdf_path.read_bytes()[:4] == b"%PDF"):
            last_err: Exception | None = None
            got = False
            for u in urls:
                try:
                    raw = _http_get_bytes(u, timeout=180)
                    if raw[:4] != b"%PDF":
                        raise RuntimeError(f"Non-PDF response from {u}")
                    tmp = pdf_path.with_suffix(".pdf.tmp")
                    tmp.write_bytes(raw)
                    tmp.replace(pdf_path)
                    got = True
                    break
                except Exception as e:
                    last_err = e
            if not got:
                raise RuntimeError(f"Failed to download valid PDF for {entry['task_id']}/{entry['rel_path']}: {last_err}")

    page_num = int(params.get("page", 1))
    crop_norm = params.get("crop_box_norm")
    dpi = int(params.get("dpi", 200))
    xref = params.get("embedded_xref")
    out_ext = pathlib.Path(entry["target_paths"][0]).suffix.lower()

    try:
        import fitz  # type: ignore
        from PIL import Image  # type: ignore

        doc = fitz.open(pdf_path)
        if xref is not None:
            raw_img = doc.extract_image(int(xref))["image"]
            im = Image.open(io.BytesIO(raw_img))
        else:
            page = doc[max(0, min(len(doc) - 1, page_num - 1))]
            pix = page.get_pixmap(dpi=dpi, alpha=False)
            im = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            if crop_norm:
                x0, y0, x1, y1 = crop_norm
                if x0 > 0.001 or y0 > 0.001 or x1 < 0.999 or y1 < 0.999:
                    im = im.crop((int(x0 * im.width), int(y0 * im.height), int(x1 * im.width), int(y1 * im.height)))
        buf = io.BytesIO()
        fmt = "PNG" if out_ext == ".png" else "JPEG"
        if fmt == "JPEG" and im.mode not in ("RGB", "L"):
            im = im.convert("RGB")
        im.save(buf, format=fmt, quality=92)
        _write_bytes_atomic(buf.getvalue(), entry["target_paths"], dataset_root)
    except ImportError:
        if xref is not None:
            raise RuntimeError(
                "Extracting embedded PDF images (xref) requires PyMuPDF (`uv run --with pymupdf --with pillow ...`)"
            )
        pdftoppm = shutil.which("pdftoppm")
        if not pdftoppm:
            raise RuntimeError("Install PyMuPDF (`pip install pymupdf pillow`) or poppler (`pdftoppm`)")
        with tempfile.TemporaryDirectory() as td:
            prefix = pathlib.Path(td) / "page"
            subprocess.run(
                [pdftoppm, "-png", "-r", str(dpi), "-f", str(page_num), "-l", str(page_num), str(pdf_path), str(prefix)],
                check=True,
            )
            pngs = sorted(pathlib.Path(td).glob("page-*.png"))
            if not pngs:
                raise RuntimeError(f"pdftoppm rendered no page {page_num}")
            data = pngs[0].read_bytes()
            if crop_norm:
                from PIL import Image  # type: ignore

                im = Image.open(io.BytesIO(data))
                x0, y0, x1, y1 = crop_norm
                im = im.crop((int(x0 * im.width), int(y0 * im.height), int(x1 * im.width), int(y1 * im.height)))
                buf = io.BytesIO()
                im.save(buf, format="PNG" if out_ext == ".png" else "JPEG")
                data = buf.getvalue()
            _write_bytes_atomic(data, entry["target_paths"], dataset_root)


def _prepare_hf_dataset_row(entry: dict[str, Any], dataset_root: pathlib.Path) -> None:
    from PIL import Image  # type: ignore

    params = entry["params"]
    repo = params["repo"]
    split = params.get("split", "train")
    row_id = params.get("row_index")
    config = params.get("config", "default")
    image_field = params.get("image_field", "image")
    rotate = int(params.get("rotate", 0))

    if row_id is None:
        raise RuntimeError(f"hf_dataset_row missing row_index for {entry['task_id']}")
    api = (
        "https://datasets-server.huggingface.co/rows?"
        + urllib.parse.urlencode({"dataset": repo, "config": config, "split": split, "offset": row_id, "length": 1})
    )
    payload = json.loads(_http_get_bytes(api, timeout=60).decode("utf-8"))
    row = payload["rows"][0]["row"]
    img_info = row[image_field]
    img_url = img_info["src"] if isinstance(img_info, dict) else img_info
    raw = _http_get_bytes(img_url, timeout=60)
    im = Image.open(io.BytesIO(raw))
    if rotate:
        im = im.rotate(rotate, expand=True)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    _write_bytes_atomic(buf.getvalue(), entry["target_paths"], dataset_root)


def _prepare_minecraft_assets(
    entry: dict[str, Any],
    dataset_root: pathlib.Path,
    cache_dir: pathlib.Path,
) -> None:
    """Reconstruct edit-S06 reference_01_assets.zip and texture-catalog.png from official Mojang client.jar."""
    from PIL import Image, ImageDraw  # type: ignore

    params = entry["params"]
    cache_dir.mkdir(parents=True, exist_ok=True)
    jar_path = cache_dir / "minecraft_1.21.1_client.jar"
    if not (jar_path.exists() and jar_path.stat().st_size > 1_000_000):
        raw = _http_get_bytes(params["client_url"], timeout=180)
        tmp = jar_path.with_suffix(".jar.tmp")
        tmp.write_bytes(raw)
        tmp.replace(jar_path)

    allowed_blocks = params["allowed_blocks"]
    extracted_textures = params["extracted_textures"]
    source_meta = {
        "version": params["version"],
        "version_manifest": params["version_manifest"],
        "client_url": params["client_url"],
        "extracted_textures": extracted_textures,
        "license": "Mojang game assets, copyright retained; not declared open license",
    }
    allowed_meta = {
        "version": params["version"],
        "unit": "one full cube = 1 scene grid unit; original model coordinates use 0..16 internally",
        "allowed_blocks": allowed_blocks,
    }

    # Build deterministic nearest-neighbor texture atlas (6 cols)
    tile = 160
    pad = 24
    cols = 6
    rows = (len(extracted_textures) + cols - 1) // cols
    atlas = Image.new("RGB", (cols * tile + pad, rows * (tile + 22) + pad), (32, 32, 32))
    draw = ImageDraw.Draw(atlas)

    with zipfile.ZipFile(jar_path, "r") as jar:
        jar_names = set(jar.namelist())
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as out_zf:
            out_zf.writestr("source.json", json.dumps(source_meta, ensure_ascii=False, indent=2))
            out_zf.writestr("allowed-blocks.json", json.dumps(allowed_meta, ensure_ascii=False, indent=2))
            # Blockstates for allowed blocks
            for blk in allowed_blocks:
                bs = f"assets/minecraft/blockstates/{blk}.json"
                if bs in jar_names:
                    out_zf.writestr(bs, jar.read(bs))
            # All block models & block textures (matches original zip structure)
            for name in sorted(jar_names):
                if name.startswith(("assets/minecraft/models/block/", "assets/minecraft/textures/block/")):
                    out_zf.writestr(name, jar.read(name))
            # Root textures + texture-catalog.png
            for idx, tex in enumerate(extracted_textures):
                src_p = f"assets/minecraft/textures/block/{tex}.png"
                if src_p not in jar_names:
                    continue
                tbytes = jar.read(src_p)
                out_zf.writestr(f"{tex}.png", tbytes)
                tim = Image.open(io.BytesIO(tbytes)).convert("RGBA")
                tim = tim.resize((tile - 16, tile - 16), Image.NEAREST)
                r_i, c_i = divmod(idx, cols)
                x = pad // 2 + c_i * tile + 8
                y = pad // 2 + r_i * (tile + 22) + 4
                atlas.paste(tim.convert("RGB"), (x, y))
                draw.text((x, y + tile - 12), tex[:20], fill=(230, 230, 230))
            abuf = io.BytesIO()
            atlas.save(abuf, format="PNG")
            atlas_bytes = abuf.getvalue()
            out_zf.writestr("texture-catalog.png", atlas_bytes)

    if pathlib.Path(entry["target_paths"][0]).suffix.lower() == ".png":
        _write_bytes_atomic(atlas_bytes, entry["target_paths"], dataset_root)
    else:
        _write_bytes_atomic(buf.getvalue(), entry["target_paths"], dataset_root)


def _match_task(task_id: str, filters: list[str] | None) -> bool:
    if not filters:
        return True
    return any(fnmatch.fnmatch(task_id, pat) for pat in filters)


def _is_present(entry: dict[str, Any], dataset_root: pathlib.Path) -> bool:
    return all(
        (dataset_root / rel).is_file() and (dataset_root / rel).stat().st_size > 0
        for rel in entry["target_paths"]
    )


def _download_dataset(repo_id: str, dataset_root: pathlib.Path, revision: str | None) -> None:
    try:
        from huggingface_hub import snapshot_download
    except ImportError as exc:
        raise RuntimeError(
            "Downloading from Hugging Face requires `huggingface_hub`. "
            "Install it (`pip install huggingface_hub`) or run:\n"
            f"  uvx --from huggingface_hub hf download {repo_id} "
            f"--repo-type dataset --local-dir {dataset_root}"
        ) from exc
    dataset_root.mkdir(parents=True, exist_ok=True)
    kwargs: dict[str, Any] = {
        "repo_id": repo_id,
        "repo_type": "dataset",
        "local_dir": str(dataset_root),
    }
    if revision:
        kwargs["revision"] = revision
    token = os.environ.get("HF_TOKEN", "").strip() or None
    if token:
        kwargs["token"] = token
    print(f"Downloading dataset {repo_id} into {dataset_root}...", flush=True)
    snapshot_download(**kwargs)
    print(f"Dataset download complete: {dataset_root}", flush=True)


DEFAULT_HF_REPO = "FALLENGOLD/BlenderUniverse"
DEFAULT_DATASET_ROOT = pathlib.Path(__file__).resolve().parents[1].parent / "BlenderUniverse-v1-public"


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Download BlenderUniverse dataset and restore external resources."
    )
    ap.add_argument(
        "--dataset-root",
        type=pathlib.Path,
        default=DEFAULT_DATASET_ROOT,
        help="Target dataset directory (default: ../BlenderUniverse-v1-public)",
    )
    ap.add_argument(
        "--download",
        action="store_true",
        help="Download the dataset snapshot from Hugging Face Datasets first",
    )
    ap.add_argument(
        "--repo-id",
        default=os.environ.get("BLENDER_UNIVERSE_HF_REPO", DEFAULT_HF_REPO),
        help=f"Hugging Face dataset repo ID (default: {DEFAULT_HF_REPO})",
    )
    ap.add_argument(
        "--revision",
        default=None,
        help="Optional Hugging Face dataset git revision / tag / commit",
    )
    ap.add_argument(
        "--download-only",
        action="store_true",
        help="Exit after --download without restoring external resources",
    )
    ap.add_argument("--manifest", type=pathlib.Path, default=None)
    ap.add_argument("--tasks", default=None, help="Comma-separated task IDs or glob patterns (e.g. edit-*,multi-v4-spatial-01)")
    ap.add_argument("--providers", default="all", help="Comma-separated providers or 'all'")
    ap.add_argument(
        "--skip-gated",
        action="store_true",
        help="Skip entries that require gated Hugging Face access (HF_TOKEN)",
    )
    ap.add_argument("--check", action="store_true", help="Audit present vs missing files and exit")
    ap.add_argument("--dry-run", action="store_true", help="Show planned downloads without fetching")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--blender-bin", default=shutil.which("blender"), help="Blender binary for optional library localization")
    ap.add_argument("--bilibili-cookie", default=os.environ.get("BILIBILI_COOKIE"))
    ap.add_argument("--cache-dir", type=pathlib.Path, default=pathlib.Path(tempfile.gettempdir()) / "blender_universe_cache")
    ap.add_argument("--local-source", type=pathlib.Path, default=None, help="Optional directory containing manually downloaded files (<task_id>/<filename> or <rel_path>)")
    args = ap.parse_args()

    dataset_root: pathlib.Path = args.dataset_root.resolve()
    if args.download:
        try:
            _download_dataset(args.repo_id, dataset_root, args.revision)
        except RuntimeError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2
        if args.download_only:
            return 0
    manifest_path: pathlib.Path = (args.manifest or (dataset_root / "prepare_manifest.json")).resolve()
    if not manifest_path.is_file():
        print(
            f"ERROR: manifest not found: {manifest_path}\n"
            f"Run with --download to fetch the dataset into {dataset_root}.",
            file=sys.stderr,
        )
        return 2
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    entries: list[dict[str, Any]] = manifest["entries"]

    task_filters = [x.strip() for x in args.tasks.split(",") if x.strip()] if args.tasks else None
    prov_filter = None if args.providers.strip() == "all" else {x.strip() for x in args.providers.split(",") if x.strip()}

    selected = [
        e for e in entries
        if _match_task(e["task_id"], task_filters)
        and (prov_filter is None or e["provider"] in prov_filter)
    ]

    # Audit mode
    if args.check:
        counts: dict[str, dict[str, int]] = {}
        missing_avail = 0
        for e in selected:
            st = e["status"]
            prov = e["provider"]
            bucket = counts.setdefault(f"{st}:{prov}", {"present": 0, "missing": 0})
            if _is_present(e, dataset_root):
                bucket["present"] += 1
            else:
                bucket["missing"] += 1
                if st == "prepare":
                    missing_avail += 1
        print(f"Audit for {dataset_root} ({len(selected)} manifest entries):")
        for k in sorted(counts):
            v = counts[k]
            print(f"  {k:44s} present={v['present']:3d} missing={v['missing']:3d}")
        return 0 if missing_avail == 0 else 1

    # Dry-run mode
    if args.dry_run:
        todo = [e for e in selected if e["status"] == "prepare" and not _is_present(e, dataset_root)]
        print(f"Would prepare {len(todo)} missing entries (skipping present/manual/unavailable):")
        for e in todo[:60]:
            print(f"  [{e['provider']:16s}] {e['task_id']}/{e['rel_path']} <- {e['source_url'][:80]}")
        if len(todo) > 60:
            print(f"  ... and {len(todo) - 60} more")
        return 0

    bk_key = os.environ.get("BLENDERKIT_API_KEY", "").strip()
    hf_token = os.environ.get("HF_TOKEN", "").strip() or None
    ffmpeg = _find_ffmpeg()
    bili_session = BilibiliSession(cookie=args.bilibili_cookie)
    pdf_locks: dict[str, threading.Lock] = {}
    meta_lock = threading.Lock()
    yt_locks: dict[str, threading.Lock] = {}

    todo: list[dict[str, Any]] = []
    skipped_present = 0
    skipped_gated = 0
    manual_copied = 0
    manual_missing = 0
    unavail = 0

    for e in selected:
        if _is_present(e, dataset_root):
            skipped_present += 1
            continue
        if e["status"] == "unavailable_upstream":
            unavail += 1
            continue
        if args.skip_gated and (e.get("params") or {}).get("requires_hf_token"):
            skipped_gated += 1
            continue
        if e["status"] == "manual_download_required":
            if args.local_source:
                cand = args.local_source / e["task_id"] / pathlib.Path(e["rel_path"]).name
                if not cand.exists():
                    cand = args.local_source / e["rel_path"]
                if cand.is_file():
                    _write_bytes_atomic(cand.read_bytes(), e["target_paths"], dataset_root)
                    manual_copied += 1
                    continue
            manual_missing += 1
            continue
        todo.append(e)

    def run_one(e: dict[str, Any]) -> tuple[str, str]:
        prov = e["provider"]
        if prov == "blenderkit":
            _prepare_blenderkit(e, dataset_root, bk_key, args.blender_bin)
        elif prov == "bilibili":
            if not ffmpeg:
                raise RuntimeError("ffmpeg not found (install ffmpeg or `pip install imageio-ffmpeg`)")
            p = e["params"]
            src_v = bili_session.ensure_video(p["bvid"], int(p.get("part", 1)), args.cache_dir)
            _extract_media(ffmpeg, src_v, e, dataset_root)
        elif prov == "youtube":
            if not ffmpeg:
                raise RuntimeError("ffmpeg not found")
            ytdlp = shutil.which("yt-dlp")
            if not ytdlp:
                raise RuntimeError("yt-dlp not found (`pip install yt-dlp`)")
            vid_url = e["source_url"]
            h = hashlib.sha256(vid_url.encode("utf-8")).hexdigest()[:12]
            with meta_lock:
                yl = yt_locks.setdefault(h, threading.Lock())
            with yl:
                args.cache_dir.mkdir(parents=True, exist_ok=True)
                vpath = args.cache_dir / f"yt_{h}.mp4"
                if not vpath.exists():
                    subprocess.run(
                        [ytdlp, "-f", "bestvideo[ext=mp4]/best[ext=mp4]/best", "-o", str(vpath), vid_url],
                        check=True,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.PIPE,
                    )
            _extract_media(ffmpeg, vpath, e, dataset_root)
        elif prov == "http_file":
            _prepare_http_file(e, dataset_root, args.cache_dir, ffmpeg, hf_token)
        elif prov == "http_pdf_page":
            _prepare_http_pdf_page(e, dataset_root, args.cache_dir, pdf_locks, meta_lock)
        elif prov == "hf_dataset_row":
            _prepare_hf_dataset_row(e, dataset_root)
        elif prov == "minecraft_assets":
            _prepare_minecraft_assets(e, dataset_root, args.cache_dir)
        else:
            raise RuntimeError(f"Unknown provider: {prov}")
        return ("ok", f"{e['task_id']}/{e['rel_path']}")

    ok_cnt = 0
    errors: list[tuple[str, str, str]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
        futs = {ex.submit(run_one, e): e for e in todo}
        for fut in concurrent.futures.as_completed(futs):
            e = futs[fut]
            try:
                _, label = fut.result()
                ok_cnt += 1
                print(f"  OK   [{e['provider']:16s}] {label}", flush=True)
            except Exception as err:
                msg = str(err)[:220]
                errors.append((e["provider"], f"{e['task_id']}/{e['rel_path']}", msg))
                print(f"  FAIL [{e['provider']:16s}] {e['task_id']}/{e['rel_path']}: {msg}", flush=True)

    print(
        f"\nSUMMARY: prepared={ok_cnt}, skipped_present={skipped_present}, "
        f"skipped_gated={skipped_gated}, manual_copied={manual_copied}, "
        f"manual_missing={manual_missing}, unavailable_upstream={unavail}, failed={len(errors)}"
    )
    return 0 if not errors else 2


if __name__ == "__main__":
    raise SystemExit(main())
