#!/usr/bin/env python3
from __future__ import annotations

import os
import sys
from pathlib import Path


def main() -> None:
    arguments = sys.argv[1:]
    if "--render-policy" in arguments:
        policy_index = arguments.index("--render-policy")
        del arguments[policy_index : policy_index + 2]
    try:
        command_index = arguments.index("blender-driver")
    except ValueError as error:
        raise SystemExit(f"fake uv only supports blender-driver: {arguments}") from error
    fake_driver = Path(__file__).with_name("fake_driver.py")
    os.execv(sys.executable, [sys.executable, str(fake_driver), *arguments[command_index + 1 :]])


if __name__ == "__main__":
    main()
