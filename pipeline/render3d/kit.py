"""Shared kit for the 3D figures of the site, rendered with Blender (Cycles) from the command line.

    blender -b --factory-startup -P pipeline/render3d/render.py -- <scene> [--preview]

A scene module (scenes/<name>.py) defines build(k) and uses only this kit: rounded boxes and cylinders with real bevels,
a small set of materials (technical plastic, brushed aluminium, matte platform, black glass, emissive UI, the orange
accent), the studio lights and the isometric camera. Colors come from the brand palette; the orange is the accent only.
"""
from __future__ import annotations

import math

import bpy

# Brand palette (sRGB hex). Orange is --signal in dark mode; graphite and the light grays of the site.
PALETTE = {
    "orange": "#FF6A1A",
    "graphite": "#16181B",
    "platform": "#1B1D20",
    "floor": "#0B0C0D",
    "casing": "#C9CDD2",
    "casing_dark": "#2A2D31",
    "aluminium": "#B8BCC2",
    "glass": "#050607",
    "ui": "#8A9099",
    "ui_dim": "#3A3F46",
    "white": "#E9EBEE",
    "mid": "#5C626B",            # --iso-ink: the faint pieces, seen on the dark and on the light page
}


def srgb(hex_color: str) -> tuple[float, float, float, float]:
    """sRGB hex to linear RGBA, as Blender stores colors."""
    h = hex_color.lstrip("#")
    if len(h) != 6:
        raise ValueError("color must be #RRGGBB: %r" % hex_color)
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (*out, 1.0)


class Kit:
    def __init__(self) -> None:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene = bpy.context.scene
        self.mats: dict[str, bpy.types.Material] = {}
        self._materials()

    # ---------------------------------------------------------------- materials
    def _principled(self, name, color, rough, metal=0.0, coat=0.0, emit=None, emit_strength=0.0, aniso=0.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        p = m.node_tree.nodes["Principled BSDF"]
        p.inputs["Base Color"].default_value = srgb(PALETTE[color])
        p.inputs["Roughness"].default_value = rough
        p.inputs["Metallic"].default_value = metal
        if coat:
            p.inputs["Coat Weight"].default_value = coat
            p.inputs["Coat Roughness"].default_value = 0.12
        if aniso:
            p.inputs["Anisotropic"].default_value = aniso
        if emit:
            p.inputs["Emission Color"].default_value = srgb(PALETTE[emit])
            p.inputs["Emission Strength"].default_value = emit_strength
        self.mats[name] = m
        return m

    def _materials(self) -> None:
        self._principled("plastic", "casing", 0.38, coat=0.25)          # technical plastic, light
        self._principled("plastic_dark", "casing_dark", 0.42, coat=0.15)
        self._principled("aluminium", "aluminium", 0.28, metal=1.0, aniso=0.6)
        self._principled("platform", "platform", 0.55)                   # matte
        self._principled("glass", "glass", 0.06, coat=1.0)              # screen glass
        self._principled("accent", "orange", 0.32, coat=0.4)
        self._principled("led", "orange", 0.3, emit="orange", emit_strength=6.0)
        self._principled("led_dim", "ui", 0.3, emit="ui", emit_strength=1.2)
        self._principled("ui", "ui_dim", 0.5, emit="ui", emit_strength=0.9)
        self._principled("ui_dim", "ui_dim", 0.5, emit="ui_dim", emit_strength=0.8)
        self._principled("ui_accent", "orange", 0.5, emit="orange", emit_strength=2.5)
        self._principled("paper", "white", 0.45)
        self._principled("graphite", "platform", 0.5, coat=0.1)           # the dark pieces of the flat figures
        self._principled("mid", "mid", 0.45, coat=0.15)
        lens = self._principled("lens", "white", 0.04)                    # clear glass (the inspection lens)
        lens.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 1.0
        lens.node_tree.nodes["Principled BSDF"].inputs["IOR"].default_value = 1.5
        self._floor_material()

    def _floor_material(self) -> None:
        """Dark floor with a faint module grid, as the site's figure frame."""
        m = bpy.data.materials.new("floor")
        m.use_nodes = True
        nt = m.node_tree
        p = nt.nodes["Principled BSDF"]
        p.inputs["Roughness"].default_value = 0.7
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Object"], sep.inputs[0])
        lines = []
        for axis in ("X", "Y"):
            div = nt.nodes.new("ShaderNodeMath"); div.operation = "DIVIDE"; div.inputs[1].default_value = 0.6
            nt.links.new(sep.outputs[axis], div.inputs[0])
            fr = nt.nodes.new("ShaderNodeMath"); fr.operation = "FRACT"
            nt.links.new(div.outputs[0], fr.inputs[0])
            sub = nt.nodes.new("ShaderNodeMath"); sub.operation = "SUBTRACT"; sub.inputs[1].default_value = 0.5
            nt.links.new(fr.outputs[0], sub.inputs[0])
            ab = nt.nodes.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"
            nt.links.new(sub.outputs[0], ab.inputs[0])
            gt = nt.nodes.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 0.488
            nt.links.new(ab.outputs[0], gt.inputs[0])
            lines.append(gt)
        mx = nt.nodes.new("ShaderNodeMath"); mx.operation = "MAXIMUM"
        nt.links.new(lines[0].outputs[0], mx.inputs[0]); nt.links.new(lines[1].outputs[0], mx.inputs[1])
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
        mix.inputs["A"].default_value = srgb(PALETTE["floor"])
        mix.inputs["B"].default_value = srgb("#1A1C1F")
        nt.links.new(mx.outputs[0], mix.inputs["Factor"])
        nt.links.new(mix.outputs["Result"], p.inputs["Base Color"])
        self.mats["floor"] = m

    # ---------------------------------------------------------------- geometry
    def _finish(self, obj, mat, bevel, segments=5, angle=40):
        obj.data.materials.append(self.mats[mat])
        for poly in obj.data.polygons:
            poly.use_smooth = True
        if bevel > 0:
            b = obj.modifiers.new("bevel", "BEVEL")
            b.width = bevel
            b.segments = segments
            b.limit_method = "ANGLE"
            b.angle_limit = math.radians(angle)
            b.harden_normals = True
            b.miter_outer = "MITER_ARC"
        return obj

    def box(self, name, center, size, mat, bevel=0.03, rot_z=0.0, segments=5):
        """Rounded box: center (x, y, z), size (w, d, h)."""
        bpy.ops.mesh.primitive_cube_add(location=center, rotation=(0, 0, math.radians(rot_z)))
        o = bpy.context.active_object
        o.name = name
        o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
        bpy.ops.object.transform_apply(scale=True)
        return self._finish(o, mat, min(bevel, min(size) / 2 - 1e-4), segments)

    def cylinder(self, name, center, radius, height, mat, bevel=0.03, verts=96, axis="Z"):
        rot = {"Z": (0, 0, 0), "X": (0, math.pi / 2, 0), "Y": (math.pi / 2, 0, 0)}[axis]
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=height, location=center, rotation=rot)
        o = bpy.context.active_object
        o.name = name
        return self._finish(o, mat, min(bevel, height / 2 - 1e-4, radius - 1e-4))

    def quarter_slab(self, name, corner, radius, height, quadrant, mat, bevel=0.03, verts=64):
        """A quarter disc slab centered on corner (x, y, z_bottom); quadrant ne/nw/se/sw in plan view."""
        a0 = {"ne": 0, "nw": 90, "sw": 180, "se": 270}[quadrant]
        import bmesh
        bm = bmesh.new()
        cx, cy, z0 = corner
        pts = [(cx, cy)] + [(cx + radius * math.cos(math.radians(a0 + 90 * i / verts)),
                             cy + radius * math.sin(math.radians(a0 + 90 * i / verts))) for i in range(verts + 1)]
        bottom = [bm.verts.new((x, y, z0)) for x, y in pts]
        face = bm.faces.new(bottom)
        ext = bmesh.ops.extrude_face_region(bm, geom=[face])
        for v in ext["geom"]:
            if isinstance(v, bmesh.types.BMVert):
                v.co.z += height
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(name, me)
        self.scene.collection.objects.link(o)
        return self._finish(o, mat, bevel)

    def cut(self, target, cutter):
        """Boolean difference; the cutter is removed. Put the cut before the bevel."""
        m = target.modifiers.new("cut", "BOOLEAN")
        m.operation = "DIFFERENCE"
        m.object = cutter
        m.solver = "EXACT"
        cutter.hide_render = True
        cutter.hide_viewport = True
        target.modifiers.move(len(target.modifiers) - 1, 0)
        return target

    def cable(self, name, points, radius, mat):
        """A cable through the given points (smooth NURBS path with a round bevel)."""
        cu = bpy.data.curves.new(name, "CURVE")
        cu.dimensions = "3D"
        cu.bevel_depth = radius
        cu.bevel_resolution = 6
        cu.use_fill_caps = True
        sp = cu.splines.new("NURBS")
        sp.points.add(len(points) - 1)
        for p, (x, y, z) in zip(sp.points, points):
            p.co = (x, y, z, 1)
        sp.order_u = 3
        sp.use_endpoint_u = True
        sp.resolution_u = 24
        o = bpy.data.objects.new(name, cu)
        self.scene.collection.objects.link(o)
        o.data.materials.append(self.mats[mat])
        return o

    def floor(self, size=60):
        """The ground the figure stands on. It is a shadow catcher: the render keeps only the shadows and the
        occlusion it receives, over a transparent background, so the figure sits on the page itself (its background
        and its module grid) instead of in a rectangle of its own."""
        bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, 0))
        o = bpy.context.active_object
        o.name = "floor"
        o.data.materials.append(self.mats["floor"])
        o.is_shadow_catcher = True
        return o

    # ---------------------------------------------------------------- light, camera, render
    def area(self, name, loc, target, power, size, color="#FFFFFF"):
        bpy.ops.object.light_add(type="AREA", location=loc)
        L = bpy.context.active_object
        L.name = name
        L.data.energy = power
        L.data.size = size
        L.data.color = srgb(color)[:3]
        L.visible_camera = False             # it lights the figure; seen in a frame pulled back, it was a stray shape
        d = [t - l for t, l in zip(target, loc)]
        L.rotation_euler = _look_rotation(d)
        return L

    def studio(self, target=(0, 0, 0.8)):
        # Only the key casts shadows: the fill and the rim sit low, and their shadows would run across the floor to
        # the edge of the frame (publish.py refuses a render whose edge is not transparent).
        key = self.area("key", (-3.0, -4.0, 12.0), target, 2600, 4.5, "#FFF6EE")    # soft key, high front-left
        self.area("fill", (8.0, -3.0, 4.0), target, 700, 6.0, "#EEF3FF").data.use_shadow = False   # cool fill, right
        self.area("rim", (2.0, 9.0, 6.5), target, 900, 4.0).data.use_shadow = False                # rim from behind
        # The ground shadow comes from its own light. The key lights the pieces (and the shadows they cast on each
        # other) but not the floor; the floor key, on the key's bearing but higher, lights only the floor, so the
        # pieces cast a shorter shadow that stays under them. Cast by the key itself, the shadow of the tall pieces
        # ran far to the right: a grey haze apart from the platform, which on the light page read as a pale halo
        # between the two, and that pushed the figure off centre. Its power and size follow the distance, so the
        # floor gets the key's light and the key's softness.
        floor = self.scene.objects.get("floor")
        if floor is None:
            raise RuntimeError("studio(): no floor; call floor() first")
        kx, ky, kz = key.location
        lift = 0.6                                  # horizontal reach of the floor key, as a share of the key's
        fx, fy, fz = kx * lift, ky * lift, kz + 3.0
        ratio = (fx * fx + fy * fy + fz * fz) / (kx * kx + ky * ky + kz * kz)   # squared distances to the floor origin
        floor_key = self.area("floor_key", (fx, fy, fz), (0, 0, 0), key.data.energy * ratio,
                              key.data.size * math.sqrt(ratio), "#FFF6EE")
        key.light_linking.receiver_collection = self._link("key_receivers", floor, "EXCLUDE")
        floor_key.light_linking.receiver_collection = self._link("floor_key_receivers", floor, "INCLUDE")
        w = bpy.data.worlds.new("world")
        w.use_nodes = True
        w.node_tree.nodes["Background"].inputs["Color"].default_value = srgb("#0A0B0C")
        w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.9
        self.scene.world = w

    @staticmethod
    def _link(name, obj, state):
        """A light-linking collection holding obj with state INCLUDE (only obj receives) or EXCLUDE (all but obj)."""
        c = bpy.data.collections.new(name)
        c.objects.link(obj)
        c.collection_objects[0].light_linking.link_state = state
        return c

    def iso_camera(self, target, ortho_scale):
        """True isometric camera (35.264 degrees down, 45 degrees around), orthographic."""
        cam = bpy.data.cameras.new("cam")
        cam.type = "ORTHO"
        cam.ortho_scale = ortho_scale
        o = bpy.data.objects.new("cam", cam)
        self.scene.collection.objects.link(o)
        d = 40.0
        o.location = (target[0] + d, target[1] - d, target[2] + d * math.tan(math.radians(35.264)) * math.sqrt(2))
        o.rotation_euler = (math.radians(90 - 35.264), 0, math.radians(45))
        cam.clip_end = 200
        self.scene.camera = o
        return o

    def frame(self, aspect=4 / 3, margin=0.1):
        """Fit the camera to the scene: the evaluated geometry (all but the floor) is centered and fills the frame
        less the same margin on every scene, so every figure has one size and one margin."""
        cam = self.scene.camera
        if cam is None:
            raise RuntimeError("frame(): no camera; call iso_camera() first")
        bpy.context.view_layer.update()       # a camera just added has no world matrix until the scene updates
        dg = bpy.context.evaluated_depsgraph_get()
        inv = cam.matrix_world.inverted()
        xs, ys = [], []
        for o in self.scene.objects:
            if o.type not in ("MESH", "CURVE") or o.name == "floor" or o.hide_render:
                continue
            ev = o.evaluated_get(dg)
            me = ev.to_mesh()
            mw = ev.matrix_world
            for v in me.vertices:
                p = inv @ (mw @ v.co)
                xs.append(p.x)
                ys.append(p.y)
            ev.to_mesh_clear()
        if not xs:
            raise RuntimeError("frame(): the scene has no geometry")
        w, h = max(xs) - min(xs), max(ys) - min(ys)
        cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
        cam.data.ortho_scale = max(w, h * aspect) / (1 - 2 * margin)
        from mathutils import Vector
        cam.location = cam.matrix_world @ Vector((cx, cy, 0))
        return w, h

    def render_settings(self, width, height, samples, path):
        s = self.scene
        s.render.engine = "CYCLES"
        s.cycles.device = "CPU"
        s.cycles.samples = samples
        s.cycles.use_adaptive_sampling = True
        s.cycles.adaptive_threshold = 0.02
        s.cycles.use_denoising = True
        s.cycles.denoiser = "OPENIMAGEDENOISE"
        s.cycles.max_bounces = 8
        s.cycles.diffuse_bounces = 3
        s.cycles.glossy_bounces = 4
        s.cycles.transmission_bounces = 2
        s.cycles.transparent_max_bounces = 2
        s.render.resolution_x = width
        s.render.resolution_y = height
        s.render.resolution_percentage = 100
        s.render.film_transparent = True                        # with the shadow-catcher floor: no background
        s.render.filepath = path
        s.render.image_settings.file_format = "PNG"
        s.render.image_settings.color_mode = "RGBA"
        s.render.image_settings.color_depth = "16"
        s.view_settings.exposure = 0.35
        try:
            s.view_settings.view_transform = "AgX"
            s.view_settings.look = "AgX - Medium High Contrast"
        except TypeError:
            s.view_settings.view_transform = "Filmic"


def _look_rotation(direction):
    """Euler rotation that points an object's -Z (lights, cameras) along direction."""
    from mathutils import Vector
    return Vector(direction).to_track_quat("-Z", "Y").to_euler()
