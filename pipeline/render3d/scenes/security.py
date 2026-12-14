"""Security (security.cjs): a lock drawn with the mark, standing. The shackle is a metal arch, the body is the
notched module, and the orange quarter disc closes the corner: nothing leaves the machine."""
import flat3d as F
from flat3d import rr, band, notched, quarter


def build(k):
    k.floor()
    bx, by, bw, bh = 176, 232, 288, 224
    P = F.Plane(k, "wall", (320, by + bh))
    d = 0.6
    P.piece(band(320, by - 16, 72, 120, 180, 360), 0.3, "metal", base=0.15)    # shackle, one slot above the body
    for x in (320 - 120, 320 + 72):                                              # and its legs, down into the body
        P.piece(rr(x, by - 18, 48, 40, 0), 0.28, "metal", base=0.16)   # inside the arch
    P.piece(notched(bx, by, bw, bh, 32, 112, "se"), d, "solid")
    P.piece(quarter(bx + bw, by + bh, 96, "nw"), d, "accent")
    P.piece(rr(bx + 56, by + 56, 48, 48, 24), 0.03, "faint", base=-0.03)        # keyhole
    P.piece(rr(bx + 72, by + 96, 16, 56, 8), 0.03, "faint", base=-0.03)
    F.finish(k)
