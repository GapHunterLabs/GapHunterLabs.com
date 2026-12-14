"""fit.py: the camera is framed on the silhouette the render shows (pieces and shadow), centred, with a small margin."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "render3d"))
import fit as F  # noqa: E402

W, H, S = 400, 300, 12.0          # the fit pass: 4:3, ortho scale 12 (scene units across the 400 px)
U = S / W                         # scene units per pixel


def field(box=None, value=1.0, w=W, h=H):
    """A transparent pass with an opaque block at box = (x0, y0, x1, y1), end exclusive."""
    a = np.zeros((h, w))
    if box:
        x0, y0, x1, y1 = box
        a[y0:y1, x0:x1] = value
    return a


class FitTest(unittest.TestCase):
    def test_a_centred_silhouette_does_not_move_the_camera(self):
        dx, dy, s = F.fit(field((100, 75, 300, 225)), S, margin=0.0)
        self.assertAlmostEqual(dx, 0)
        self.assertAlmostEqual(dy, 0)
        self.assertAlmostEqual(s, 200 * U)                      # 200 px wide fills the frame

    def test_the_camera_follows_the_silhouette_right_and_up(self):
        # Right of centre and above it (rows count downwards): the camera moves right (+dx) and up (+dy).
        dx, dy, _ = F.fit(field((250, 20, 350, 100)), S)
        self.assertAlmostEqual(dx, (300 - 200) * U)
        self.assertAlmostEqual(dy, (150 - 60) * U)
        dx, dy, _ = F.fit(field((20, 200, 120, 280)), S)        # left and below
        self.assertLess(dx, 0)
        self.assertLess(dy, 0)

    def test_the_margin_is_kept_on_the_side_the_silhouette_fills(self):
        _, _, s = F.fit(field((100, 140, 300, 160)), S, margin=0.03)   # wide: width decides
        self.assertAlmostEqual(s, 200 * U / 0.94)
        _, _, s = F.fit(field((190, 50, 210, 250)), S, margin=0.03)    # tall: height x aspect decides
        self.assertAlmostEqual(s, 200 * U * (W / H) / 0.94)

    def test_a_portrait_pass_uses_its_height(self):
        # 300 x 400: the ortho scale spans the 400 px height. A 200 x 200 block: its width, over a frame 3/4 as wide
        # as tall, decides (200 px x 4/3 of height).
        a = field((50, 100, 250, 300), w=300, h=400)
        _, _, s = F.fit(a, S, margin=0.0)
        self.assertAlmostEqual(s, 200 * (S / 400) * 400 / 300)

    def test_the_level_is_exclusive(self):
        at = field((100, 75, 300, 225), value=F.LEVEL)           # exactly 8/255: not seen
        with self.assertRaises(F.FitError):
            F.fit(at, S)
        above = field((100, 75, 300, 225), value=9 / 255)
        self.assertAlmostEqual(F.fit(above, S, margin=0.0)[2], 200 * U)

    def test_a_lone_noisy_pixel_does_not_widen_the_frame(self):
        a = field((100, 75, 300, 225))
        a[10, 390] = 1.0                                          # a firefly far from the figure
        self.assertAlmostEqual(F.fit(a, S, margin=0.0)[2], 200 * U)
        a = field((100, 75, 300, 225))
        a[280:282, 20:22] = 1.0                                   # a 2 x 2 cluster is noise
        self.assertAlmostEqual(F.fit(a, S, margin=0.0)[2], 200 * U)
        a = field((100, 75, 300, 225))
        a[0:2, 40:42] = 46 / 255                                  # the clusters seen on the top edge of a fit pass
        a[0:2, 180:182] = 46 / 255
        self.assertAlmostEqual(F.fit(a, S, margin=0.0)[2], 200 * U)
        a = field((100, 75, 300, 225))
        a[0, :] = 20 / 255                                        # the denoiser's faint band along the top edge
        self.assertAlmostEqual(F.fit(a, S, margin=0.0)[2], 200 * U)
        a = field((100, 75, 300, 225))
        a[9:14, 386:391] = 1.0                                    # a 5 x 5 patch is a real piece
        self.assertGreater(F.fit(a, S, margin=0.0)[2], 200 * U)

    def test_a_faint_shadow_counts_in_the_frame(self):
        a = field((100, 75, 300, 225))
        a[150:200, 300:360] = 20 / 255                            # shadow tail to the right
        dx, _, s = F.fit(a, S, margin=0.0)
        self.assertAlmostEqual(s, 260 * U)
        self.assertAlmostEqual(dx, 30 * U)

    def test_a_silhouette_cut_by_any_edge_fails(self):
        for side, box in (("top", (100, 0, 300, 100)), ("bottom", (100, 200, 300, 300)),
                          ("left", (0, 75, 100, 225)), ("right", (300, 75, 400, 225))):
            with self.subTest(side=side), self.assertRaisesRegex(F.FitError, side):
                F.fit(field(box), S)

    def test_one_pixel_inside_each_edge_passes(self):
        F.fit(field((1, 1, W - 1, H - 1)), S)

    def test_an_empty_pass_fails(self):
        with self.assertRaisesRegex(F.FitError, "nothing"):
            F.fit(field(), S)

    def test_bad_inputs_fail(self):
        for bad in (np.zeros(10), np.zeros((2, 2)), np.zeros((3, 3, 3))):
            with self.subTest(shape=bad.shape), self.assertRaises(F.FitError):
                F.fit(bad, S)
        a = field((100, 75, 300, 225))
        for kwargs in ({"margin": 0.5}, {"margin": -0.1}):
            with self.subTest(**kwargs), self.assertRaisesRegex(F.FitError, "margin"):
                F.fit(a, S, **kwargs)
        for scale in (0, -1.0, float("nan")):
            with self.subTest(scale=scale), self.assertRaisesRegex(F.FitError, "ortho_scale"):
                F.fit(a, scale)
        for v in (1.5, -0.2, float("nan")):
            b = a.copy()
            b[0, 0] = v
            with self.subTest(value=v), self.assertRaisesRegex(F.FitError, "0..1"):
                F.fit(b, S)


if __name__ == "__main__":
    unittest.main()
