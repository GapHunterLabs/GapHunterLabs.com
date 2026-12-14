"""Services (services.cjs): engineering (a gear lying on the floor, with the orange hub) and what it delivers: a
written report, standing behind it."""
import flat3d as F
from flat3d import rr, band, disc, rotate


def build(k):
    k.floor()
    G = F.Plane(k, "floor", (320, 240))
    cx, cy, t = 216, 240, 0.35
    for i in range(8):                                                     # eight teeth, from radius 96 to 144
        G.piece(rotate(rr(cx - 22, cy - 144, 44, 56, 10), i * 45, cx, cy), t - 0.012, "solid")   # under the ring top
    for a0 in (0, 180):
        G.piece(band(cx, cy, 48, 112, a0, a0 + 180), t, "solid")
    G.piece(disc(cx, cy, 32), t + 0.1, "accent")                          # the hub, one slot inside the ring
    R = F.Plane(k, "wall", (320, 384))                                     # the report, standing on the floor
    base = 0.9
    R.piece(rr(384, 96, 192, 288, 24), 0.18, "soft", base=base)
    R.piece(rr(408, 128, 112, 20, 10), 0.03, "solid", base=base - 0.03)
    for i, w in ((0, 144), (1, 128), (2, 144), (3, 96), (5, 136), (6, 112)):
        R.piece(rr(408, 176 + i * 28, w, 12, 6), 0.03, "faint", base=base - 0.03)
    F.finish(k)
