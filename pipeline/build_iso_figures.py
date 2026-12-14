#!/usr/bin/env python3
"""build_iso_figures.py -- draw the site figures (pipeline/iso/figures/*.cjs) into pipeline/iso/out/*.svg.

Runs pipeline/iso/build.cjs with Node. Since 2026-12-10 the figures are flat (pipeline/iso/flat.cjs: the module grid
and the primitives of the logo) and need no npm package. The output is committed; the page generators only read it,
so this script is not part of regenerate.py. Run it by hand after changing a figure or the kit, then
python pipeline/regenerate.py --strict.

Fails when a figure breaks its budget (40 KB, 400 nodes, no filters, no hard-coded colors, prefixed ids).
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

PIPELINE = Path(__file__).resolve().parent


def main() -> int:
    node = shutil.which("node")
    if not node:
        print("[build_iso_figures] ERROR: Node is not installed", file=sys.stderr)
        return 2
    return subprocess.run([node, str(PIPELINE / "iso" / "build.cjs")], cwd=PIPELINE).returncode


if __name__ == "__main__":
    sys.exit(main())
