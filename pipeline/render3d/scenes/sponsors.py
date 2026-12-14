"""Sponsors (sponsors.cjs): a heart (orange) resting on the row of modules it keeps going: the free tools and the
reports. Upright; the heart is a square turned 45 degrees and two discs on its upper edges."""
import math

import flat3d as F
from flat3d import rr


def build(k):
    k.floor()
    P = F.Plane(k, "wall", (320, 432))
    for i, role in enumerate(("solid", "soft", "solid", "soft")):           # the work it supports
        P.piece(rr(64 + i * 132, 368, 116, 64, 20), 1.0, role)
    cx, s = 320, 160
    half = s / 2
    cy = 368 - half * math.sqrt(2)                                         # the heart's tip rests on the modules
    P.piece(heart(cx, cy, half), 0.4, "accent", base=0.3)
    F.finish(k)


def heart(cx, cy, half, seg=48):
    """The outline of a square turned 45 degrees (centre cx, cy; half its side) with a disc on each upper edge, as
    one piece: three overlapping solids left their inner faces crossing, which showed through as a lighter patch.
    From the tip, up the lower left edge, over the left disc, over the right disc and down to the tip again."""
    d = half * math.sqrt(2)                                                # centre to a corner of the square
    kk = math.sqrt(0.5) * half                                             # centre to the middle of an upper edge
    tip = (cx, cy + d)
    left = F._arc(cx - kk, cy - kk, half, 135, 315, seg)                   # from the left corner to the top one
    right = F._arc(cx + kk, cy - kk, half, 225, 405, seg)[1:]              # from the top corner to the right one
    return [tip] + left + right
