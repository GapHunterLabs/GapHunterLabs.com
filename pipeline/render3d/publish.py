#!/usr/bin/env python3
"""publish.py -- turns a 3D render (pipeline/render3d/out/<name>.png, from render.py) into the WebP files the pages use.

    python pipeline/render3d/publish.py <name> [<name> ...]

Writes images/figures/<name>-1600.webp and images/figures/<name>-800.webp for a 4:3 page figure, or
<name>-512.webp and <name>-256.webp for a 1:1 thumbnail (rendered at 1024 px or more). The page generators inline the
figure as an <img> when these files exist (pipeline/iso_figures.py); otherwise they keep the SVG figure.
The render has a transparent background (render.py uses a shadow-catcher floor), so the figure sits on the page and
its grid; the WebP files keep the alpha channel.
Fails (exit 1) if the render is missing, is neither 4:3 nor 1:1, is smaller than 1600 px (4:3) or 1024 px (1:1)
wide, has no alpha channel, is not
transparent along its edges (something is cut off), or a WebP exceeds its budget.
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SRC = HERE / "out"
DST = ROOT / "images" / "figures"
SIZES = ((1600, 1200, 82, 260_000), (800, 600, 80, 90_000))     # page figure, 4:3: width, height, quality, budget
THUMB_SIZES = ((512, 512, 82, 60_000), (256, 256, 80, 25_000))  # thumbnail, 1:1 (shown at about 100 px)
THUMB_MIN = 1024
EDGE_ALPHA = 8          # the outermost pixels must stay (almost) transparent: nothing may be cut by the frame


def publish(name: str, src: Path = SRC, dst: Path = DST) -> list[Path]:
    png = src / (name + ".png")
    if not png.is_file():
        raise SystemExit("publish.py: missing %s (render it first with render.py)" % png)
    im = Image.open(png)
    im.load()
    w, h = im.size
    if w * 3 == h * 4:
        sizes, least = SIZES, SIZES[0][0]
    elif w == h:
        sizes, least = THUMB_SIZES, THUMB_MIN
    else:
        raise SystemExit("publish.py: %s is %dx%d, not 4:3 (page figure) or 1:1 (thumbnail)" % (png.name, w, h))
    if w < least:
        raise SystemExit("publish.py: %s is %d px wide, needs at least %d" % (png.name, w, least))
    if "A" not in im.getbands():
        raise SystemExit("publish.py: %s has no alpha channel; the figure must sit on the page, not on a background "
                         "of its own (render with the shadow-catcher floor)" % png.name)
    im = im.convert("RGBA")
    # A 3x3 median first: a lone noisy pixel of the shadow catcher is not a cut, while a shadow or a piece that
    # reaches the edge always spans several pixels.
    # The check reads the row and column one pixel in from each edge: the denoiser leaves a faint band one pixel wide
    # on the outermost row or column (alpha up to 13), which the median there does not remove; a piece cut by the
    # edge is wider than that and still reaches the line one pixel in. The lines stop one pixel short of the corners,
    # where the filter repeats the border and would keep the band of the other edge.
    alpha = im.getchannel("A").filter(ImageFilter.MedianFilter(3))
    for side, box in (("top", (1, 1, w - 1, 2)), ("bottom", (1, h - 2, w - 1, h - 1)), ("left", (1, 1, 2, h - 1)),
                      ("right", (w - 2, 1, w - 1, h - 1))):
        peak = alpha.crop(box).getextrema()[1]
        if peak > EDGE_ALPHA:
            raise SystemExit("publish.py: %s reaches its %s edge (alpha %d): a piece or its shadow is cut off; give "
                             "the camera more margin" % (png.name, side, peak))
    dst.mkdir(parents=True, exist_ok=True)
    out = []
    for tw, th, q, budget in sizes:
        f = dst / ("%s-%d.webp" % (name, tw))
        im.resize((tw, th), Image.LANCZOS).save(f, "WEBP", quality=q, method=6)
        size = f.stat().st_size
        if size > budget:
            raise SystemExit("publish.py: %s is %d bytes, over its budget of %d" % (f.name, size, budget))
        print("publish.py: %s %d bytes" % (f, size))
        out.append(f)
    return out


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    for name in argv:
        publish(name)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
