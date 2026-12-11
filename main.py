#!/usr/bin/env python3
"""Entrypoint for the make.fun "One Image: The Fridge at 3 A.M." entry.

The image is rendered ahead of time by draw_fridge.py (Pillow, run on the
author's machine) and shipped in this repository as ``entry.png``.  This
program only places that exact file at ``$MAKEFUN_OUTPUT_DIR/entry.png``
(``/output`` when the variable is not set), so both grading runs produce
identical bytes: one 1024x1024 PNG of the fridge's secret 3 a.m. night life
-- the leftovers holding a meeting, the milk standing guard, the cake
pretending it was never touched, and the pickles playing poker.

Standard library only, no network, no clock, no randomness.
"""

import os
import shutil
import sys
from pathlib import Path


def main() -> int:
    here = Path(__file__).resolve().parent
    image = here / "entry.png"
    if not image.is_file():
        print(f"entry.png missing from {here}", file=sys.stderr)
        return 1
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "entry.png"
    shutil.copyfile(image, target)
    print(f"wrote {target} ({target.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
