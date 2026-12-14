"""Plugin updates (updates.cjs): the plugin on the old platform version (graphite) carried over (the orange arc) to
the new one (light). On the pedestal: the two modules lie on it and the arc runs over the top of the floor from the
old to the new, ending in its arrowhead."""
import flat3d as F
from flat3d import rr, band, poly


def build(k):
    k.floor()
    P = F.Plane(k, "floor", (320, 296))
    d = 0.45
    P.piece(rr(64, 224, 192, 192, 32), d, "soft")                         # before
    P.piece(rr(384, 224, 192, 192, 32), d, "solid")                       # after
    P.piece(band(320, 176, 96, 128, 180, 360), 0.12, "accent")            # carried over
    P.piece(poly((400, 176), (464, 176), (432, 208)), 0.12, "accent")
    for x, role in ((64, "faint"), (384, "soft")):
        for y, w in ((264, 96), (296, 128), (328, 72)):
            P.piece(rr(x + 32, y, w, 16, 8), 0.03, role, base=d)
    F.finish(k)
