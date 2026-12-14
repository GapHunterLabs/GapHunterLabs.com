"""Engineering evidence (evidence.cjs): rings traced in from the outside to a root cause (the orange quarter disc), and
the public source that backs it (a card with its lines). On the floor, each ring one step higher than the one around
it, so the eye climbs to the cause."""
import flat3d as F
from flat3d import rr, band, quarter


def build(k):
    k.floor()
    P = F.Plane(k, "floor", (336, 240))
    cx, cy = 64, 448
    P.piece(band(cx, cy, 336, 416, 270, 360), 0.15, "faint")
    P.piece(band(cx, cy, 224, 320, 270, 360), 0.3, "soft")
    P.piece(band(cx, cy, 112, 208, 270, 360), 0.45, "solid")
    P.piece(quarter(cx, cy, 96, "ne"), 0.6, "accent")
    P.piece(rr(448, 48, 160, 128, 24), 0.25, "solid")                     # the source
    for i, w in enumerate((96, 64, 80)):
        P.piece(rr(472, 76 + i * 28, w, 12, 6), 0.03, "faint", base=0.25)
    F.finish(k)
