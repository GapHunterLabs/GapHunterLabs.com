"""Contact (contact.cjs): a conversation. Your message (light) and my answer (orange), each with a quarter disc of
the mark as its tail. The two bubbles lie on the pedestal, the message behind and the answer in front, as the
drawing reads from top to bottom."""
import flat3d as F
from flat3d import rr, quarter


def build(k):
    k.floor()
    P = F.Plane(k, "floor", (320, 240))
    d = 0.3
    P.piece(rr(64, 64, 320, 160, 32), d, "solid")
    P.piece(quarter(112, 224, 48, "se"), d, "solid")
    P.piece(rr(256, 256, 320, 128, 32), d, "accent")
    P.piece(quarter(528, 384, 48, "sw"), d, "accent")
    for i, w in enumerate((224, 192, 128)):
        P.piece(rr(96, 100 + i * 32, w, 16, 8), 0.03, "faint", base=d)
    for i, w in enumerate((208, 144)):
        P.piece(rr(288, 292 + i * 32, w, 16, 8), 0.03, "paper", base=d)
    F.finish(k)
