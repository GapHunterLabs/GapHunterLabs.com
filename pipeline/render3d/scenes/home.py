"""Home hero: the systems I work on, on one platform. A workstation (display, aluminium stand, code on the screen), a
tower server (five drive bays with status lights), and a RAG store: the vector database (three stacked disks) with the
source documents beside it; the retrieved document is orange. The platform carries the mark of Gap Hunter Labs: its
front corner is the concave notch of the logo, and the orange quarter disc sits in it, one slot away."""

PLATFORM = dict(w=5.6, d=4.2, h=0.32)
NOTCH_R = 1.1           # concave notch of the platform corner (the logo's notch)
SLOT = 0.12             # the constant slot of the mark
TARGET = (0.15, 0.0, 1.25)
ORTHO = 9.6


def build(k):
    import bpy
    w, d, h = PLATFORM["w"], PLATFORM["d"], PLATFORM["h"]
    x1, y0 = w / 2, -d / 2                                   # front corner: right (+x) and toward the camera (-y)

    k.floor()
    plat = k.box("platform", (0, 0, h / 2), (w, d, h), "platform", bevel=0.09, segments=6)
    notch = k.cylinder("notch_cutter", (x1, y0, h / 2), NOTCH_R, h * 3, "platform", bevel=0, verts=128)
    k.cut(plat, notch)
    k.quarter_slab("mark", (x1, y0, 0.0), NOTCH_R - SLOT, h, "nw", "accent", bevel=0.05)

    top = h
    # ---------------------------------------------------------------- workstation, screen facing -y
    mx, my = -1.35, -0.3
    k.box("stand_base", (mx, my + 0.15, top + 0.035), (1.05, 0.72, 0.07), "aluminium", bevel=0.03)
    k.box("stand_neck", (mx, my + 0.36, top + 0.42), (0.3, 0.12, 0.8), "aluminium", bevel=0.04)
    dw, dh, dd = 2.7, 1.75, 0.2
    dz = top + 0.62 + dh / 2
    k.box("display", (mx, my + 0.2, dz), (dw, dd, dh), "plastic", bevel=0.07)
    k.box("display_back", (mx, my + 0.34, dz - 0.05), (dw * 0.6, 0.12, dh * 0.58), "plastic", bevel=0.05)
    sw, sh = dw - 0.2, dh - 0.2
    k.box("screen", (mx, my + 0.096, dz), (sw, 0.012, sh), "glass", bevel=0.004)
    fy = my + 0.087                                          # the screen surface, for the UI
    sx0, sz1 = mx - sw / 2, dz + sh / 2
    k.box("titlebar", (mx, fy, sz1 - 0.12), (sw - 0.04, 0.004, 0.2), "ui_dim", bevel=0.002)
    for i, mat in enumerate(("ui_accent", "ui", "ui")):
        k.cylinder("dot%d" % i, (sx0 + 0.16 + i * 0.13, fy - 0.004, sz1 - 0.12), 0.035, 0.006, mat, bevel=0, axis="Y",
                   verts=32)
    k.box("sidebar", (sx0 + 0.2, fy, dz - 0.12), (0.22, 0.004, sh - 0.42), "ui_dim", bevel=0.002)
    lines = [(0.0, 1.05), (0.13, 0.62), (0.26, 0.86), (0.39, 0.5), (0.52, 0.94), (0.65, 0.72), (0.78, 0.4)]
    for i, (dz_line, lw) in enumerate(lines):
        indent = 0.12 if i in (1, 2, 4, 5) else 0.0
        z = sz1 - 0.42 - dz_line
        k.box("code%d" % i, (sx0 + 0.48 + indent + lw / 2, fy - 0.003, z), (lw, 0.004, 0.045), "ui", bevel=0.002)

    # ---------------------------------------------------------------- tower server, front facing -y
    # Layout in screen terms (u = (x + y) / sqrt 2 to the right, v = (x - y) / sqrt 2 toward the camera): the
    # display at u -1.2, the tower behind it at u 0.3, the disks in front at u 1.65 and the documents at u 2.6, so
    # no piece hides the base of another.
    sx, sy = -0.64, 1.06
    tw, td, th = 1.15, 1.25, 2.85
    k.box("tower", (sx, sy, top + th / 2), (tw, td, th), "plastic", bevel=0.06)
    k.box("tower_top_seam", (sx, sy, top + th - 0.08), (tw + 0.002, td + 0.002, 0.012), "plastic_dark", bevel=0.004)
    front = sy - td / 2
    for i in range(5):
        bz = top + 0.32 + i * 0.5
        k.box("bay%d" % i, (sx, front - 0.008, bz), (tw - 0.2, 0.03, 0.4), "plastic_dark", bevel=0.03)
        k.box("bay%d_slot" % i, (sx + 0.06, front - 0.026, bz - 0.02), (0.46, 0.008, 0.06), "glass", bevel=0.01)
        k.cylinder("bay%d_led" % i, (sx + 0.38, front - 0.03, bz - 0.02), 0.03, 0.012,
                   "led" if i in (1, 3) else "led_dim", bevel=0.004, axis="Y", verts=32)
        k.cylinder("bay%d_btn" % i, (sx - 0.36, front - 0.03, bz + 0.06), 0.022, 0.012, "led_dim", bevel=0.004,
                   axis="Y", verts=32)
    for j, (ox, oy) in enumerate(((-0.4, -0.45), (0.4, 0.45))):
        k.cylinder("screw%d" % j, (sx + ox, sy + oy, top + th + 0.004), 0.028, 0.012, "aluminium", bevel=0.005,
                   verts=32)

    # ---------------------------------------------------------------- RAG: vector database and its documents
    vx, vy = 1.73, 0.6
    r, ch, gap = 0.6, 0.34, 0.05
    for i in range(3):
        k.cylinder("disk%d" % i, (vx, vy, top + ch / 2 + i * (ch + gap)), r, ch, "plastic", bevel=0.07, verts=128)
    qx, qy = 1.94, 1.73                                       # the front document; the others stand behind it
    for i in range(3):                                        # the source documents, upright, one behind the other
        mat = "accent" if i == 0 else "paper" if i == 1 else "plastic"
        k.box("doc%d" % i, (qx + i * 0.12, qy + i * 0.16, top + 0.62 + i * 0.06), (0.95, 0.05, 1.24),
              mat, bevel=0.035)
    for i, lw in enumerate((0.55, 0.38, 0.62, 0.3)):
        k.box("doc_line%d" % i, (qx - 0.3 + lw / 2, qy - 0.03, top + 1.0 - i * 0.16), (lw, 0.01, 0.05),
              "paper", bevel=0.01)

    # ---------------------------------------------------------------- the connections
    k.cable("cable_db", [(sx + 0.3, sy - 0.3, top + 0.02), (sx + 0.9, front - 0.3, top + 0.02),
                         (vx - 0.4, vy - 0.25, top + 0.02), (vx - 0.55, vy, top + 0.12)], 0.035, "plastic_dark")
    k.cable("cable_ws", [(mx + 0.3, my + 0.5, top + 0.02), (mx + 0.6, front - 0.15, top + 0.02),
                         (sx - 0.3, front - 0.05, top + 0.02), (sx - 0.3, front + 0.02, top + 0.12)], 0.035,
            "plastic_dark")

    k.studio(target=TARGET)
    k.iso_camera(TARGET, ORTHO)
    k.frame()
