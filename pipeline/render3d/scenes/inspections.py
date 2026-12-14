"""Custom plugins and inspections (inspections.cjs): a lens over the code, and the line it flags (orange). The code
lines lie on the pedestal; the lens lies on them, over the flagged line."""
import flat3d as F
from flat3d import rr, band, disc, bar


def build(k):
    k.floor()
    P = F.Plane(k, "floor", (320, 240))
    for y, w in ((88, 272), (128, 208), (168, 304), (208, 240), (248, 288), (288, 176), (328, 256), (368, 200)):
        P.piece(rr(64, y, w, 16, 8), 0.05, "faint")
    P.piece(rr(288, 208, 128, 16, 8), 0.07, "accent")                     # the flagged line, inside the lens
    lift = 0.07                                                            # the lens lies on the code lines
    for a0 in (0, 180):                                                    # the lens: a ring of two half bands
        P.piece(band(352, 216, 80, 112, a0, a0 + 180), 0.2, "solid", base=lift)
    P.piece(disc(352, 216, 82), 0.04, "glass", base=lift + 0.08)
    P.piece(bar(452, 316, 540, 404, 40), 0.2, "solid", base=lift)          # the handle
    F.finish(k)
