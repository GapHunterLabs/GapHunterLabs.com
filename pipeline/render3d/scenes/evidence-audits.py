"""Third-party plugin audits page: three plugin modules in a row, each with its connector knob; an orange pennant
stands on the one with the finding. Not the hub thumbnail (thumb-audits)."""
import flat3d as F
from flat3d import rr, disc, poly


def build(k):
    k.floor()
    G = F.Plane(k, "floor", (320, 240))
    h = 0.4
    for i, role in enumerate(("soft", "solid", "soft")):
        x = 72 + i * 176
        G.piece(rr(x, 176, 144, 144, 28), h, role)
        G.piece(disc(x + 72, 160, 24), h, role)                             # the connector knob
    G.piece(disc(320, 232, 10), 0.05, "ink", base=h)                       # where the pennant stands
    W = F.Plane(k, "wall", (320, 248))                                      # the pennant, upright on the middle module
    W.piece(rr(314, 24, 12, 224, 6), 0.08, "metal", base=-0.04)
    W.piece(poly((326, 32), (440, 72), (326, 112)), 0.06, "accent", base=-0.03)
    F.finish(k)
