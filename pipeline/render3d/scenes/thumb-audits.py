"""Evidence thumbnail, third-party plugin audits (thumb-audits.cjs): a checklist of three rows on the floor; the last
check is the open finding (orange). One render, for the evidence hub card only."""
import flat3d as F
from flat3d import rr

ASPECT = 1


def pieces(k):
    k.floor()
    P = F.Plane(k, "floor", (128, 128))
    for i, mark, w in ((0, "solid", 144), (1, "solid", 112), (2, "accent", 128)):
        y = 32 + i * 72
        P.piece(rr(24, y, 48, 48, 12), 0.4, mark)
        P.piece(rr(88, y + 12, w, 24, 12), 0.15, "soft")


def build(k, aspect=ASPECT):
    pieces(k)
    F.finish(k, aspect)
