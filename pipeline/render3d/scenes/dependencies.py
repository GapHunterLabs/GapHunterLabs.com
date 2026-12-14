"""Dependency and CI/CD security (dependencies.cjs): a dependency tree on the floor; one package three levels down
is the vulnerable one (orange). The project stands tallest, its dependencies lower, theirs lowest."""
import flat3d as F
from flat3d import rr, bar

LINKS = [(320, 128, 320, 160), (320, 160, 192, 160), (192, 160, 192, 192), (320, 160, 448, 160), (448, 160, 448, 192),
         (192, 256, 192, 288), (192, 288, 112, 288), (112, 288, 112, 320), (192, 288, 250, 288), (250, 288, 250, 320),
         (448, 256, 448, 288), (448, 288, 390, 288), (390, 288, 390, 320), (448, 288, 528, 288), (528, 288, 528, 320)]


def build(k):
    k.floor()
    P = F.Plane(k, "floor", (320, 224))
    for x0, y0, x1, y1 in LINKS:
        P.piece(bar(x0, y0, x1, y1, 8), 0.05, "ink")
    P.piece(rr(256, 64, 128, 64, 20), 0.7, "solid")                     # the project
    P.piece(rr(128, 192, 128, 64, 20), 0.5, "soft")                     # its dependencies
    P.piece(rr(384, 192, 128, 64, 20), 0.5, "soft")
    for x, role in ((64, "faint"), (202, "faint"), (342, "accent"), (480, "faint")):   # and theirs
        P.piece(rr(x, 320, 96, 64, 20), 0.35, role)
    F.finish(k)
