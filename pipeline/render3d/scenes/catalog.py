"""Catalog (pipeline/iso/figures/catalog.cjs): an IDE window with its modules, one empty slot, and the plugin (orange)
on its way into that slot. On the pedestal: the window is a tray, the modules stand in it, the plugin stands beside the
slot, the chevron between them."""
import flat3d as F
from flat3d import rr, disc, poly


def build(k):
    k.floor()
    P = F.Plane(k, "floor", (320, 240))
    tray = 0.22
    P.piece(rr(64, 64, 320, 368, 24), tray, "soft")                       # the window
    for x in (88, 112, 136):
        P.piece(disc(x + 7, 95, 7), 0.03, "faint", base=tray)
    P.piece(rr(88, 136, 128, 128, 20), 0.5, "solid", base=tray)            # the modules already in it
    P.piece(rr(232, 136, 128, 128, 20), 0.32, "faint", base=tray)
    P.piece(rr(88, 280, 128, 128, 20), 0.32, "faint", base=tray)
    P.piece(rr(236, 284, 120, 120, 18), 0.015, "ink", base=tray)          # the empty slot
    P.piece(poly((422, 318), (398, 344), (422, 370), (428, 364), (410, 344), (428, 324)), 0.06, "ink")   # in it goes
    P.piece(rr(432, 280, 128, 128, 20), 0.5, "accent")                    # the plugin, beside the slot
    for i, w in enumerate((72, 88, 56)):
        P.piece(rr(108, 168 + i * 24, w, 12, 6), 0.03, "soft", base=tray + 0.5)
    F.finish(k)
