"""Privacy, terms and EULA (legal.cjs): a document with its sections, standing, sealed with the quarter disc of the
mark in the notched corner."""
import flat3d as F
from flat3d import rr, quarter, notched

ROWS = [(132, "faint", 224), (156, "faint", 192), (196, "soft", 112), (228, "faint", 224), (252, "faint", 176),
        (292, "soft", 96), (324, "faint", 160), (348, "faint", 112)]


def build(k):
    k.floor()
    P = F.Plane(k, "wall", (320, 432))
    d = 0.2
    P.piece(notched(176, 48, 288, 384, 32, 96, "se"), d, "paper")
    P.piece(quarter(464, 432, 80, "nw"), d, "accent")
    P.piece(rr(208, 84, 160, 24, 12), 0.03, "soft", base=-0.03)
    for y, role, w in ROWS:
        P.piece(rr(208, y, w, 16 if role == "soft" else 12, 6), 0.03, role, base=-0.03)
    F.finish(k)
