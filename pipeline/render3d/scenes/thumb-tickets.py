"""Evidence thumbnail, platform tickets (thumb-tickets.cjs): a ticket and its stub on the floor, one slot apart; the
stub is the orange piece. One render, for the evidence hub card only."""
import flat3d as F
from flat3d import rr

ASPECT = 1


def pieces(k):
    k.floor()
    P = F.Plane(k, "floor", (128, 128))
    t = 0.3
    P.piece(rr(16, 64, 160, 128, 24), t, "solid")
    P.piece(rr(192, 64, 48, 128, 24), t, "accent")
    for i, w in ((0, 96), (1, 112), (2, 64)):
        P.piece(rr(40, 92 + i * 28, w, 14, 7), 0.03, "faint", base=t)


def build(k, aspect=ASPECT):
    pieces(k)
    F.finish(k, aspect)
