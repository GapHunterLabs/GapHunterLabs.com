"""ghl-jail (ghl-jail.cjs): a sandbox. The process (orange) sits inside a thick wall; what it tries to reach stops
short of the wall."""
import flat3d as F
from flat3d import rr


def build(k):
    k.floor()
    P = F.Plane(k, "floor", (320, 240))
    wall = P.piece(rr(112, 56, 416, 368, 40), 0.7, "solid")                # the wall
    hole = P.piece(rr(144, 88, 352, 304, 24), 2.0, "solid", base=-0.5, bevel=0)
    k.cut(wall, hole)
    P.piece(rr(144, 88, 352, 304, 24), 0.06, "faint")                     # the inside
    P.piece(rr(256, 176, 128, 128, 24), 0.5, "accent", base=0.06)         # the process
    for box in ((192, 232, 40, 16), (408, 232, 40, 16), (312, 120, 16, 40), (312, 320, 16, 40)):   # reaching out
        P.piece(rr(*box, 8), 0.12, "ink", base=0.06)
    F.finish(k)
