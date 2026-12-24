from __future__ import annotations

import argparse
from pathlib import Path

from .storage import AssetStorage, DownloadRootLease


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="blendkit-clean")
    parser.add_argument("download_root", type=Path)
    args = parser.parse_args(argv)
    storage = AssetStorage(args.download_root)
    lease = DownloadRootLease(storage.root)
    try:
        storage.clean()
    finally:
        lease.release()
