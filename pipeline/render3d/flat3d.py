"""The flat figures (pipeline/iso/figures/*.cjs) as 3D pieces: each scene copies the shapes and coordinates of its
drawing, so the render keeps what the figure shows and adds only depth, material and light.

Shapes are simple polygons in drawing units (x right, y down, as the SVG), with the same conventions as flat.cjs:
rr(x, y, w, h, r); disc(cx, cy, r); band(cx, cy, r1, r2, a0, a1) with angles clockwise from +x in screen
coordinates; quarter(cx, cy, r, q) opening towards quadrant q; notched(x, y, w, h, r, R, corner); poly(points).

A Plane places them in the scene and extrudes them:
  Plane(k, "floor", origin): the drawing lies on the floor (drawing up = scene +y, away from the camera), each piece
      rising from z0 by its depth;
  Plane(k, "wall", origin): the drawing stands upright facing -y (drawing up = scene +z), each piece extruded from
      y0 backwards by its depth.
origin is the drawing point placed at the scene origin; S scene units per drawing unit.
Roles map the figure's paints to the kit's materials, the same in every scene:
  solid -> plastic (light casing), soft -> graphite, faint -> mid, ink -> plastic_dark, accent -> accent (orange),
  paper -> paper.
"""
from __future__ import annotations

import math

import bmesh
import bpy

S = 1 / 64                      # scene units per drawing unit: the 32-unit module of the figures is half a unit
ROLE = {"solid": "plastic", "soft": "graphite", "faint": "mid", "ink": "plastic_dark", "accent": "accent",
        "paper": "paper", "metal": "aluminium", "glass": "lens"}


class FlatError(ValueError):
    pass


def _arc(cx, cy, r, a0, a1, seg):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / seg)),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / seg))) for i in range(seg + 1)]


def rr(x, y, w, h, r=0.0, seg=10):
    if w <= 0 or h <= 0:
        raise FlatError("rr(): empty rectangle %sx%s" % (w, h))
    r = max(0.0, min(r, w / 2, h / 2))
    if r == 0:
        return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
    pts = []
    pts += _arc(x + w - r, y + r, r, 270, 360, seg)
    pts += _arc(x + w - r, y + h - r, r, 0, 90, seg)
    pts += _arc(x + r, y + h - r, r, 90, 180, seg)
    pts += _arc(x + r, y + r, r, 180, 270, seg)
    return _dedupe(pts)


def disc(cx, cy, r, seg=96):
    if r <= 0:
        raise FlatError("disc(): radius must be positive")
    return _arc(cx, cy, r, 0, 360, seg)[:-1]


def band(cx, cy, r1, r2, a0, a1, seg=64):
    if not (0 <= r1 < r2) or not (a1 > a0 and a1 - a0 <= 180):
        raise FlatError("band(): radii %s, %s and angles %s to %s" % (r1, r2, a0, a1))
    outer = _arc(cx, cy, r2, a0, a1, seg)
    inner = [(cx, cy)] if r1 == 0 else _arc(cx, cy, r1, a0, a1, seg)[::-1]
    return outer + inner


QUAD = {"ne": (1, -1), "nw": (-1, -1), "se": (1, 1), "sw": (-1, 1)}


def quarter(cx, cy, r, q, seg=48):
    if q not in QUAD or r <= 0:
        raise FlatError("quarter(): quadrant %r, radius %s" % (q, r))
    sx, sy = QUAD[q]
    a0 = math.degrees(math.atan2(0, sx))
    a1 = math.degrees(math.atan2(sy, 0))
    if a1 - a0 > 180:
        a1 -= 360
    if a0 - a1 > 180:
        a0 -= 360
    lo, hi = min(a0, a1), max(a0, a1)
    return [(cx, cy)] + _arc(cx, cy, r, lo, hi, seg)


def notched(x, y, w, h, r, R, corner="se", seg=24):
    """Rounded rectangle whose corner is cut by a concave arc of radius R (the body of the mark)."""
    if corner not in QUAD or not (R > 0 and R + r <= w and R + r <= h):
        raise FlatError("notched(): notch %s does not fit %sx%s with radius %s (corner %r)" % (R, w, h, r, corner))
    # the 'se' case in local coordinates (u right, v down from the top-left corner), then mirrored
    loc = []
    loc += [(r, 0), (w - r, 0)] + _arc(w - r, r, r, 270, 360, seg)[1:]
    loc += [(w, h - R)] + _arc(w, h, R, 270, 180, seg)[1:]                # concave: around the corner, inwards
    loc += [(r, h)] + _arc(r, h - r, r, 90, 180, seg)[1:]
    loc += [(0, r)] + _arc(r, r, r, 180, 270, seg)[1:-1]
    mx, my = {"se": (1, 1), "sw": (-1, 1), "ne": (1, -1), "nw": (-1, -1)}[corner]
    ox, oy = (x if mx > 0 else x + w), (y if my > 0 else y + h)
    return _dedupe([(ox + mx * u, oy + my * v) for u, v in loc])


def poly(*pts):
    if len(pts) < 3:
        raise FlatError("poly(): a polygon needs 3 points")
    return list(pts)


def rotate(pts, deg, cx, cy):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in pts]


def bar(x0, y0, x1, y1, width):
    """A stroke segment of the drawing (a connector line) as a rounded bar."""
    length = math.hypot(x1 - x0, y1 - y0)
    if length <= 0 or width <= 0:
        raise FlatError("bar(): empty segment")
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    pts = rr(cx - length / 2 - width / 2, cy - width / 2, length + width, width, width / 2)
    return rotate(pts, math.degrees(math.atan2(y1 - y0, x1 - x0)), cx, cy)


PEDESTAL_H = 0.32                # the home hero's platform height
SLOT = 0.12                      # the constant slot of the mark


def _footprint(k, objs):
    from mathutils import Vector  # noqa: F401  (bpy's math types)
    dg = bpy.context.evaluated_depsgraph_get()
    xs, ys, zs = [], [], []
    for o in objs:
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        for v in me.vertices:
            p = ev.matrix_world @ v.co
            xs.append(p.x), ys.append(p.y), zs.append(p.z)
        ev.to_mesh_clear()
    if not xs:
        raise FlatError("finish(): the scene has no pieces")
    return min(xs), max(xs), min(ys), max(ys), min(zs)


def pedestal(k):
    """Seat the figure on a pedestal, as the home hero: every piece is centred on it and stands on its top, and the
    pedestal is the dark platform with the mark (the concave notch in its front corner and the orange quarter disc in
    it, one slot away). Its size follows the figure, with a margin that keeps the notch clear of every piece."""
    pieces = [o for o in k.scene.objects if o.type == "MESH" and o.name != "floor"]
    seen = [o for o in pieces if not o.hide_render]
    x0, x1, y0, y1, z0 = _footprint(k, seen)
    if z0 < -1e-3:
        raise FlatError("pedestal(): a piece goes below the floor (z %.3f); it must stand on it" % z0)
    bw, bd = x1 - x0, y1 - y0
    notch = max(0.55, min(1.1, 0.16 * (min(bw, bd) + 0.9)))
    margin = max(0.45, notch / math.sqrt(2) + 0.12)
    w, d = bw + 2 * margin, max(bd + 2 * margin, 0.55 * (bw + 2 * margin))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    for o in pieces:                                              # cutters move with the pieces they cut
        o.location = (o.location.x - cx, o.location.y - cy, o.location.z + PEDESTAL_H)
    plat = k.box("pedestal", (0, 0, PEDESTAL_H / 2), (w, d, PEDESTAL_H), "platform", bevel=0.09, segments=6)
    cutter = k.cylinder("pedestal_notch", (w / 2, -d / 2, PEDESTAL_H / 2), notch, PEDESTAL_H * 3, "platform",
                        bevel=0, verts=128)
    k.cut(plat, cutter)
    k.quarter_slab("pedestal_mark", (w / 2, -d / 2, 0.0), notch - SLOT, PEDESTAL_H, "nw", "accent", bevel=0.05)
    bpy.context.view_layer.update()          # the moved pieces' matrices, before the camera is framed on them
    return w, d


def finish(k, aspect=4 / 3):
    """The pedestal, then lights and camera, the same for every flat-figure scene; render.py then frames the render
    on what it shows."""
    pedestal(k)
    k.studio(target=(0, 0, 0.6))
    k.iso_camera((0, 0, 0.6), 10.0)
    k.frame(aspect=aspect)


def scene(name):
    """Another scene module (pipeline/render3d/scenes/<name>.py), to share its build()."""
    import importlib.util
    from pathlib import Path
    path = Path(__file__).resolve().parent / "scenes" / (name + ".py")
    spec = importlib.util.spec_from_file_location("scene_" + name.replace("-", "_"), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _dedupe(pts, eps=1e-6):
    out = []
    for p in pts:
        if not out or abs(p[0] - out[-1][0]) > eps or abs(p[1] - out[-1][1]) > eps:
            out.append(p)
    if len(out) > 2 and abs(out[0][0] - out[-1][0]) < eps and abs(out[0][1] - out[-1][1]) < eps:
        out.pop()
    return out


class Plane:
    def __init__(self, k, kind, origin=(320, 240), scale=S):
        if kind not in ("floor", "wall"):
            raise FlatError("Plane(): kind must be floor or wall, got %r" % kind)
        self.k, self.kind, self.ox, self.oy, self.s = k, kind, origin[0], origin[1], scale
        self.n = 0

    def _xyz(self, x, y, base):
        u, v = (x - self.ox) * self.s, -(y - self.oy) * self.s
        return (u, v, base) if self.kind == "floor" else (u, base, v)

    def piece(self, pts, depth, role, base=0.0, bevel=0.03, name=None):
        """Extrude the polygon pts by depth (scene units) from base: z on the floor, y on a wall (backwards)."""
        if depth <= 0:
            raise FlatError("piece(): depth must be positive")
        if role not in ROLE:
            raise FlatError("piece(): unknown role %r" % role)
        self.n += 1
        name = name or "%s_%d" % (role, self.n)
        bm = bmesh.new()
        vs = [bm.verts.new(self._xyz(x, y, base)) for x, y in pts]
        face = bm.faces.new(vs)
        ext = bmesh.ops.extrude_face_region(bm, geom=[face])
        step = (0, 0, depth) if self.kind == "floor" else (0, depth, 0)
        moved = [g for g in ext["geom"] if isinstance(g, bmesh.types.BMVert)]
        bmesh.ops.translate(bm, verts=moved, vec=step)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(name, me)
        self.k.scene.collection.objects.link(o)
        return self.k._finish(o, ROLE[role], min(bevel, depth / 2 - 1e-4))
