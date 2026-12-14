"""secret-scanner-cli (secret-scanner.cjs): a key lying on the floor, crossed by the scan line (orange), which stands
as a blade where the key is cut: it is caught before it goes further."""
import flat3d as F
from flat3d import rr, band


def build(k):
    k.floor()
    P = F.Plane(k, "floor", (320, 240))
    t = 0.2
    for a0 in (0, 180):                                                    # the bow
        P.piece(band(152, 240, 32, 80, a0, a0 + 180), t, "solid")
    P.piece(rr(248, 224, 88, 32, 16), t, "solid")                         # the shaft, before the line
    P.piece(rr(392, 224, 152, 32, 16), t, "solid")                        # and after it
    P.piece(rr(464, 240, 24, 64, 8), t, "solid")                          # the bit
    P.piece(rr(512, 240, 24, 48, 8), t, "solid")
    P.piece(rr(352, 96, 24, 288, 12), 1.1, "accent")                      # the scan line
    F.finish(k)
