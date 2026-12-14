"""Security reports page: a private disclosure on its way. The report (left) and the maintainer's project (right) are
joined by a line; the orange notice travels on it, and the project carries a check mark: the report was received.
Not the hub thumbnail (thumb-security)."""
import flat3d as F
from flat3d import rr, disc, bar


def build(k):
    k.floor()
    P = F.Plane(k, "floor", (320, 240))
    P.piece(bar(208, 240, 432, 240, 12), 0.05, "faint")                     # the channel
    P.piece(rr(64, 160, 144, 176, 20), 0.35, "soft")                       # the report
    for i, w in ((0, 96), (1, 80), (2, 104), (3, 64)):
        P.piece(rr(88, 190 + i * 30, w, 12, 6), 0.03, "faint", base=0.35)
    P.piece(disc(320, 240, 40), 0.3, "accent")                             # the notice, on its way
    P.piece(rr(432, 152, 160, 176, 24), 0.55, "solid")                     # the project
    P.piece(bar(476, 244, 500, 268, 16), 0.04, "ink", base=0.55)         # the check mark
    P.piece(bar(500, 268, 548, 212, 16), 0.04, "ink", base=0.55)
    F.finish(k)
