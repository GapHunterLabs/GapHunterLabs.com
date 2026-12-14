"""Evidence thumbnail, open-source security reports (thumb-security.cjs): the lock of the security page, reduced to
three pieces, standing. One render, for the evidence hub card only."""
import flat3d as F
from flat3d import band, notched, quarter, rr

ASPECT = 1


def pieces(k):
    k.floor()
    P = F.Plane(k, "wall", (128, 240))
    P.piece(band(128, 104, 32, 64, 180, 360), 0.25, "metal", base=0.12)
    for x in (128 - 64, 128 + 32):                                         # the shackle's legs, down into the body
        P.piece(rr(x, 102, 32, 28, 0), 0.23, "metal", base=0.13)   # inside the arch
    P.piece(notched(48, 120, 160, 120, 24, 64, "se"), 0.5, "solid")
    P.piece(quarter(208, 240, 48, "nw"), 0.5, "accent")


def build(k, aspect=ASPECT):
    pieces(k)
    F.finish(k, aspect)
