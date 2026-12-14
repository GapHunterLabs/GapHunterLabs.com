"""Evidence thumbnail, plugin case studies (thumb-analysis.cjs): a 3 x 3 grid of modules on the floor where one is
the finding (orange, standing taller). One render, for the evidence hub card only."""
import flat3d as F
from flat3d import rr

ASPECT = 1


def pieces(k):
    k.floor()
    P = F.Plane(k, "floor", (128, 128))
    S, G, o = 64, 16, 16
    for r in range(3):
        for c in range(3):
            role = "accent" if (r, c) == (1, 2) else ("faint" if (r + c) % 2 else "soft")
            P.piece(rr(o + c * (S + G), o + r * (S + G), S, S, 16), 0.55 if role == "accent" else 0.3, role)


def build(k, aspect=ASPECT):
    pieces(k)
    F.finish(k, aspect)
