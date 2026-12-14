"""Case studies page: a measured result. Three columns on a card, rising one step each; the last, the result after
the fix, is orange. Labels lie on the card below each column. Not the hub thumbnail (thumb-analysis)."""
import flat3d as F
from flat3d import rr


def build(k):
    k.floor()
    P = F.Plane(k, "floor", (320, 240))
    t = 0.12
    P.piece(rr(96, 112, 448, 256, 32), t, "soft")                          # the card
    for i, (h, role) in enumerate(((0.5, "faint"), (1.0, "solid"), (1.5, "accent"))):
        x = 144 + i * 128
        P.piece(rr(x + 12, 200, 72, 72, 18), h, role, base=t)
        P.piece(rr(x + 8, 312, 80, 14, 7), 0.03, "faint" if i < 2 else "paper", base=t)
    F.finish(k)
