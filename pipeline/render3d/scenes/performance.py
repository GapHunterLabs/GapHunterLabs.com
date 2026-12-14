"""Plugin performance audit (performance.cjs): a gauge in three bands, standing; the needle points at the slow zone
(orange)."""
import flat3d as F
from flat3d import rr, band, rotate


def build(k):
    k.floor()
    cx, cy = 320, 392
    P = F.Plane(k, "wall", (cx, cy))                       # the gauge's centre on the floor line
    for a0, a1, role in ((180, 236, "soft"), (242, 298, "soft"), (304, 360, "accent")):
        P.piece(band(cx, cy, 168, 248, a0, a1), 0.35, role)
    # the needle, from inside the hub (turned 45 degrees, a needle down to the centre would dip below the floor)
    P.piece(rotate(rr(cx - 10, cy - 152, 20, 134, 10), 45, cx, cy), 0.1, "solid", base=-0.14)
    P.piece(band(cx, cy, 0, 36, 180, 360), 0.3, "solid", base=-0.2)                            # its hub
    F.finish(k)
