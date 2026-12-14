"""Render one 3D figure of the site with Blender (Cycles, CPU), from the command line.

    blender -b --factory-startup -P pipeline/render3d/render.py -- <scene> [--preview] [--out DIR]

Writes <DIR>/<scene>.png (16-bit) at 1600 x 1200 (4:3, the frame of the page figures), or a quick 400 x 300 preview
with few samples. Before it, a 400 x 300 fit pass (<DIR>/<scene>-fit.png) frames the camera on the pieces and their
shadow (fit.py); it exits 1 if that pass is empty or cut. pipeline/render3d/publish.py turns the PNG into the WebP
files the pages use.
"""
import argparse
import importlib.util
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import kit  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser(prog="render.py")
ap.add_argument("scene")
ap.add_argument("--preview", action="store_true")
ap.add_argument("--samples", type=int, default=None)
ap.add_argument("--out", default=str(HERE / "out"))
a = ap.parse_args(argv)

path = HERE / "scenes" / (a.scene + ".py")
if not path.is_file():
    sys.exit("render.py: no scene %s (looked for %s)" % (a.scene, path))
spec = importlib.util.spec_from_file_location("scene_" + a.scene, path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402
import fit  # noqa: E402

FORMATS = {4 / 3: ((400, 300), (1600, 1200)), 1.0: ((300, 300), (1024, 1024))}   # page figures; thumbnails
aspect = getattr(mod, "ASPECT", 4 / 3)
fmt = next((v for a_, v in FORMATS.items() if abs(a_ - aspect) < 1e-9), None)
if fmt is None:
    sys.exit("render.py: %s: ASPECT must be 4/3 (page figure) or 1 (thumbnail), got %r" % (a.scene, aspect))
k = kit.Kit()
mod.build(k)
out = Path(a.out).resolve() / (a.scene + ("-preview" if a.preview else "") + ".png")
out.parent.mkdir(parents=True, exist_ok=True)

# Fit pass: a quick render with the camera pulled back (the geometry framing leaves the shadow out), whose alpha
# frames the final render on the pieces and their shadow (fit.py).
t = time.time()
cam = k.scene.camera
cam.data.ortho_scale *= 2.0           # wide enough for the shadow of a tall upright piece
probe = out.with_name(a.scene + "-fit.png")
probe.unlink(missing_ok=True)
k.render_settings(*fmt[0], 16, str(probe))
bpy.ops.render.render(write_still=True)
img = bpy.data.images.load(str(probe))
px = np.empty(img.size[0] * img.size[1] * 4, dtype=np.float32)
img.pixels.foreach_get(px)
alpha = px.reshape(img.size[1], img.size[0], 4)[::-1, :, 3]            # Blender rows run bottom to top
try:
    dx, dy, scale = fit.fit(alpha, cam.data.ortho_scale)
except fit.FitError as e:
    sys.exit("render.py: %s: %s" % (a.scene, e))
bpy.context.view_layer.update()
cam.location = cam.matrix_world @ Vector((dx, dy, 0))
print("render.py: fit pass %.0f s: camera moved %.3f right, %.3f up; ortho scale %.3f -> %.3f" % (
    time.time() - t, dx, dy, cam.data.ortho_scale, scale))
cam.data.ortho_scale = scale

w, h = fmt[0] if a.preview else fmt[1]
samples = a.samples or (24 if a.preview else 160)
k.render_settings(w, h, samples, str(out))
t = time.time()
bpy.ops.render.render(write_still=True)
print("render.py: %s %dx%d, %d samples, %.0f s -> %s" % (a.scene, w, h, samples, time.time() - t, out))
