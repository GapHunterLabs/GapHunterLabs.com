"""Frame a figure on what the render actually shows: the pieces and their shadow.

The camera is first placed from the geometry with a wide margin (kit.frame), a quick low-resolution pass is rendered,
and fit() reads its alpha: the silhouette (alpha above LEVEL, after a 5x5 median so a cluster of noisy pixels does not count)
is centred and scaled to fill the frame less MARGIN on its longest side. Centring the geometry alone pushed the figure
off centre, since the shadow runs to one side, and the margin that kept the shadow inside made the figure small.

Pure numpy, so it is tested outside Blender (pipeline/tests/test_render3d_fit.py).
"""
import numpy as np

LEVEL = 8 / 255          # the same limit publish.py checks at the edges: below it a pixel is not seen on the page
MARGIN = 0.03            # of the frame, on the side the silhouette fills


class FitError(ValueError):
    pass


def _median(a, n=5):
    """n x n median over a zero border. 5 x 5: the low-sample fit pass leaves pairs and 2 x 2 clusters of noisy
    pixels in the shadow catcher (alpha up to 46), which a 3 x 3 median keeps. The zero border: the denoiser leaves a
    faint band one pixel high along the image edge (alpha 5 to 20), which an edge-copying border would weigh three
    times and keep; a piece really cut by the edge spans many rows and still stands out."""
    r = n // 2
    p = np.pad(a, r, mode="constant", constant_values=0.0)
    h, w = a.shape
    stack = [p[dy:dy + h, dx:dx + w] for dy in range(n) for dx in range(n)]
    return np.median(np.stack(stack), axis=0)


def fit(alpha, ortho_scale, margin=MARGIN, level=LEVEL):
    """alpha: 2-D array (rows top to bottom) of the fit pass, 0..1, rendered with an orthographic camera of
    ortho_scale (the frame's longer side, in scene units). Returns (dx, dy, new_scale): how far to move the camera
    along its own right (dx) and up (dy) axes, and the ortho scale that makes the silhouette fill the frame less
    margin. Raises FitError if the pass is empty or the silhouette touches its edge (it was cut: widen the pass)."""
    a = np.asarray(alpha, dtype=np.float64)
    if a.ndim != 2 or min(a.shape) < 3:
        raise FitError("fit(): alpha must be a 2-D image of at least 3 x 3 pixels, got shape %s" % (a.shape,))
    if not np.isfinite(a).all() or a.min() < 0 or a.max() > 1:
        raise FitError("fit(): alpha must hold values in 0..1")
    if not (0 <= margin < 0.5):
        raise FitError("fit(): margin must be in [0, 0.5), got %r" % margin)
    if not ortho_scale > 0:
        raise FitError("fit(): ortho_scale must be positive, got %r" % ortho_scale)
    seen = _median(a) > level
    if not seen.any():
        raise FitError("fit(): the fit pass shows nothing above alpha %d/255" % round(level * 255))
    h, w = a.shape
    rows, cols = np.nonzero(seen.any(axis=1))[0], np.nonzero(seen.any(axis=0))[0]
    y0, y1, x0, x1 = rows[0], rows[-1] + 1, cols[0], cols[-1] + 1          # pixel edges, end exclusive
    for side, cut in (("top", y0 == 0), ("bottom", y1 == h), ("left", x0 == 0), ("right", x1 == w)):
        if cut:
            raise FitError("fit(): the silhouette reaches the %s edge of the fit pass; it is cut, widen the pass" % side)
    unit = ortho_scale / max(w, h)                                          # scene units per pixel
    dx = ((x0 + x1) / 2 - w / 2) * unit
    dy = (h / 2 - (y0 + y1) / 2) * unit
    sw, sh = (x1 - x0) * unit, (y1 - y0) * unit
    if w >= h:
        new_scale = max(sw, sh * w / h) / (1 - 2 * margin)
    else:
        new_scale = max(sh, sw * h / w) / (1 - 2 * margin)
    return dx, dy, new_scale
