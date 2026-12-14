"""Spring Boot 4 migration (migration.cjs): the stack of an application moved, layer by layer, from the old version
(left, graphite) to the new one (right, light; its top layer orange). The three layers of each side are stacked."""
import flat3d as F
from flat3d import rr, poly


def build(k):
    k.floor()
    P = F.Plane(k, "floor", (320, 240))
    t = step = 0.62                                       # each layer rests on the one below
    for i in range(3):                                     # i = 0 is the top layer, as the drawing's first row
        z = (2 - i) * step
        P.piece(rr(64, 152, 176, 176, 20), t, "soft", base=z)                               # before
        P.piece(rr(400, 152, 176, 176, 20), t, "accent" if i == 0 else "solid", base=z)    # after
    P.piece(rr(272, 232, 72, 16, 8), 0.06, "ink")                                          # the move
    P.piece(poly((344, 216), (376, 240), (344, 264)), 0.06, "ink")
    F.finish(k)
