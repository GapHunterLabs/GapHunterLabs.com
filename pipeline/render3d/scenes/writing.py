"""Blog (writing.cjs): a page of a case, standing, built like the mark. Its top corner is the notch, the orange
quarter disc fits in it, and the lines below are the write-up."""
import flat3d as F
from flat3d import rr, quarter, notched


def build(k):
    k.floor()
    x, y, w, h = 160, 32, 320, 416
    P = F.Plane(k, "wall", (320, y + h))
    d = 0.2
    P.piece(notched(x, y, w, h, 32, 112, "ne"), d, "paper")
    P.piece(quarter(x + w, y, 96, "sw"), d, "accent")
    P.piece(rr(x + 40, y + 48, 160, 32, 16), 0.03, "soft", base=-0.03)              # title
    for i, lw in ((0, 240), (1, 208), (2, 232), (3, 168), (5, 224), (6, 192), (7, 120)):
        P.piece(rr(x + 40, y + 120 + i * 32, lw, 14, 7), 0.03, "faint", base=-0.03)
    F.finish(k)
