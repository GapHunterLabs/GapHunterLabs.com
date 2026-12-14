"""Platform tickets page: a board of three lanes (reported, in review, fixed) with cards on them; the orange card has
reached the last lane. Not the hub thumbnail (thumb-tickets)."""
import flat3d as F
from flat3d import rr


def build(k):
    k.floor()
    P = F.Plane(k, "floor", (320, 240))
    lane = 0.06
    cards = {0: ("solid", "solid", "soft"), 1: ("soft", "solid"), 2: ("accent",)}
    for i in range(3):
        x = 80 + i * 168
        P.piece(rr(x, 96, 144, 288, 24), lane, "faint")                    # the lane
        for j, role in enumerate(cards[i]):
            y = 112 + j * 88
            P.piece(rr(x + 12, y, 120, 72, 16), 0.22, role, base=lane)
            P.piece(rr(x + 28, y + 26, 72 if j % 2 else 88, 12, 6), 0.03,
                    "paper" if role == "accent" else "faint", base=lane + 0.22)
    F.finish(k)
