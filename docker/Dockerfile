# syntax=docker/dockerfile:1.7
# Build context: repository root (.)
# Example:
#   docker build -t blender-driver:latest externals/blender-driver
#   docker build -f docker/Dockerfile --build-arg DRIVER_IMAGE=blender-driver:latest -t blender-universe:latest .

ARG DRIVER_IMAGE=blender-driver:latest
FROM ${DRIVER_IMAGE} AS runtime

USER root

# Bundled CJK and Latin fonts for deterministic Blender text rendering.
RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        ca-certificates curl fontconfig tar unzip xz-utils \
    && rm -rf /var/lib/apt/lists/*

RUN <<'SH'
set -eu
mkdir -p /tmp/fonts
curl -fL --retry 3 https://github.com/adobe-fonts/source-han-sans/releases/download/2.005R/04_SourceHanSansOTF.zip -o /tmp/fonts/sans.zip
curl -fL --retry 3 https://github.com/adobe-fonts/source-han-serif/releases/download/2.003R/04_SourceHanSerifOTF.zip -o /tmp/fonts/serif.zip
curl -fL --retry 3 https://github.com/dejavu-fonts/dejavu-fonts/releases/download/version_2_37/dejavu-fonts-ttf-2.37.tar.bz2 -o /tmp/fonts/dejavu.tar.bz2
printf '%s\n' \
    '10e323bb2edb2f5bbeb22c3be8fc51c724292962591ecce7f90e44b7a07e9044  /tmp/fonts/sans.zip' \
    '984e21cce5e14ab9c35530b4c5ced7a28406b0e69e04e5b4a5c849ca33c066c6  /tmp/fonts/serif.zip' \
    'fa9ca4d13871dd122f61258a80d01751d603b4d3ee14095d65453b4e846e17d7  /tmp/fonts/dejavu.tar.bz2' | sha256sum -c -
python3 - <<'PYFONT'
from pathlib import Path, PurePosixPath
import shutil, tarfile, zipfile

for family in ("sans", "serif"):
    with zipfile.ZipFile(f"/tmp/fonts/{family}.zip") as archive:
        for entry in archive.infolist():
            rel = PurePosixPath(entry.filename)
            if entry.is_dir() or rel.is_absolute() or ".." in rel.parts or "__MACOSX" in rel.parts or rel.name.startswith("._"):
                continue
            if rel.suffix.lower() == ".otf":
                root = Path("/usr/local/share/fonts/source-han")
            elif any(w in rel.name.lower() for w in ("license", "licence", "ofl", "readme")):
                root = Path("/usr/local/share/doc/source-han")
            else:
                continue
            dst = root / family / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(entry) as src, dst.open("wb") as out:
                shutil.copyfileobj(src, out)
            dst.chmod(0o644)

with tarfile.open("/tmp/fonts/dejavu.tar.bz2", "r:bz2") as archive:
    for member, destination in (
        ("ttf/DejaVuSans.ttf", "/usr/local/share/fonts/dejavu/DejaVuSans.ttf"),
        ("ttf/DejaVuSansMono.ttf", "/usr/local/share/fonts/dejavu/DejaVuSansMono.ttf"),
        ("LICENSE", "/usr/local/share/doc/dejavu/LICENSE"),
    ):
        entry = archive.getmember("dejavu-fonts-ttf-2.37/" + member)
        dst = Path(destination)
        dst.parent.mkdir(parents=True, exist_ok=True)
        with archive.extractfile(entry) as src, dst.open("wb") as out:
            shutil.copyfileobj(src, out)
        dst.chmod(0o644)
PYFONT
rm -rf /tmp/fonts
fc-cache -f /usr/local/share/fonts/source-han /usr/local/share/fonts/dejavu
fc-match -f '%{family}\n' 'Source Han Sans SC' | grep -F 'Source Han Sans SC'
fc-match -f '%{family}\n' 'Source Han Serif SC' | grep -F 'Source Han Serif SC'
fc-match -f '%{family}\n' 'DejaVu Sans' | grep -F 'DejaVu Sans'
fc-match -f '%{family}\n' 'DejaVu Sans Mono' | grep -F 'DejaVu Sans Mono'
SH

# Optional: bake a Linux Blender tarball into /opt/blender.
# Leave empty (default) to bind-mount a host Blender at runtime: -v /host/blender:/opt/blender:ro
ARG BLENDER_URL=""
ARG BLENDER_SHA256=""
RUN if [ -n "${BLENDER_URL}" ]; then \
        curl -fL --retry 3 "${BLENDER_URL}" -o /tmp/blender.tar.xz \
        && if [ -n "${BLENDER_SHA256}" ]; then echo "${BLENDER_SHA256}  /tmp/blender.tar.xz" | sha256sum -c -; fi \
        && mkdir -p /opt/blender \
        && tar -xf /tmp/blender.tar.xz -C /opt/blender --strip-components=1 \
        && rm -f /tmp/blender.tar.xz; \
    fi

WORKDIR /opt/blender-universe
COPY pyproject.toml uv.lock README.md ./
COPY src/ ./src/
COPY externals/hermes-agent/ ./externals/hermes-agent/
COPY configs/prompts/ ./configs/prompts/
COPY scripts/install_agent_skills.py ./scripts/install_agent_skills.py

ENV UV_PYTHON_DOWNLOADS=never

RUN UV_PROJECT_ENVIRONMENT=/opt/blender-universe/.venv \
        uv sync --project . --frozen --no-dev --no-editable --python /usr/bin/python3 \
    && UV_PROJECT_ENVIRONMENT=/opt/agent-env \
        uv sync --project . --only-group agent --no-install-project --frozen --python /usr/bin/python3 \
    && /opt/blender-universe/.venv/bin/python scripts/install_agent_skills.py \
        src/blender_universe/skills /opt/agent-skills \
    && uv cache clean \
    && chown -R driver:driver /opt/blender-universe /opt/agent-env /opt/agent-skills

ENV PATH=/opt/blender-universe/.venv/bin:/opt/blender-driver/.venv/bin:/opt/blender:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
    HOME=/tmp \
    UV_CACHE_DIR=/tmp/uv-cache \
    XDG_CACHE_HOME=/tmp/.cache \
    PYTHONNOUSERSITE=1 \
    PYTHONPATH=

USER driver:driver
WORKDIR /workspace

ENTRYPOINT ["blender-universe"]
CMD ["--help"]
