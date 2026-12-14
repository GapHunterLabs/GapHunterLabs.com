"""Methodology (methodology.cjs): three steps in order (one, two and three marks), joined by a line; the third, the
result, is orange. On the floor, with each step's label below it."""
import flat3d as F
from flat3d import rr


def build(k):
    k.floor()
    P = F.Plane(k, "floor", (320, 240))
    S, y, h = 128, 144, 0.5
    P.piece(rr(208, y + 56, 32, 16, 8), 0.08, "ink")
    P.piece(rr(400, y + 56, 32, 16, 8), 0.08, "ink")
    for i, x in enumerate((64, 256, 448)):
        P.piece(rr(x, y, S, S, 28), h, "accent" if i == 2 else "soft")
        marks = i + 1
        w = marks * 24 + (marks - 1) * 12
        for m in range(marks):
            P.piece(rr(x + (S - w) / 2 + m * 36, y + 52, 24, 24, 12), 0.04, "paper" if i == 2 else "solid", base=h)
        P.piece(rr(x + 16, y + S + 32, 96, 16, 8), 0.04, "soft")
        P.piece(rr(x + 16, y + S + 60, 64, 16, 8), 0.04, "faint")
    F.finish(k)
