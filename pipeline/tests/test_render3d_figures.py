"""The 3D renders of the page figures: publish.py (PNG to WebP) and how iso_figures inlines them."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

PIPELINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PIPELINE))
sys.path.insert(0, str(PIPELINE / "render3d"))
import iso_figures  # noqa: E402
import publish  # noqa: E402


def png(path: Path, w: int, h: int, mode: str = "RGBA", edge_alpha: int = 0) -> Path:
    """A render: a transparent field (alpha edge_alpha) with an opaque figure in the middle, as render.py makes."""
    if mode == "RGB":
        im = Image.new("RGB", (w, h), "#202225")
    else:
        im = Image.new("RGBA", (w, h), (0, 0, 0, edge_alpha))
        im.paste((40, 42, 46, 255), (w // 4, h // 4, 3 * w // 4, 3 * h // 4))
        im = im.convert(mode)
    im.save(path)
    return path


class PublishTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.src = Path(self.tmp.name) / "src"
        self.dst = Path(self.tmp.name) / "dst"
        self.src.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def test_a_4_3_render_becomes_two_webp_files_within_budget(self):
        png(self.src / "home.png", 1600, 1200)
        out = publish.publish("home", self.src, self.dst)
        self.assertEqual([p.name for p in out], ["home-1600.webp", "home-800.webp"])
        for p, (w, h) in zip(out, ((1600, 1200), (800, 600))):
            with Image.open(p) as im:
                self.assertEqual((im.format, im.size, im.mode), ("WEBP", (w, h), "RGBA"))
                self.assertEqual(im.getpixel((0, 0))[3], 0)                  # the page shows through
                self.assertEqual(im.getpixel((w // 2, h // 2))[3], 255)      # the figure does not

    def test_a_larger_render_is_scaled_down(self):
        png(self.src / "home.png", 2000, 1500)
        with Image.open(publish.publish("home", self.src, self.dst)[0]) as im:
            self.assertEqual(im.size, (1600, 1200))

    def test_a_grayscale_render_with_alpha_is_converted(self):
        png(self.src / "home.png", 1600, 1200, mode="LA")
        with Image.open(publish.publish("home", self.src, self.dst)[1]) as im:
            self.assertEqual(im.mode, "RGBA")

    def test_a_render_without_alpha_fails(self):
        for mode in ("RGB", "L"):
            with self.subTest(mode=mode):
                png(self.src / "home.png", 1600, 1200, mode=mode)
                with self.assertRaisesRegex(SystemExit, "no alpha channel"):
                    publish.publish("home", self.src, self.dst)
        self.assertFalse(self.dst.exists() and any(self.dst.iterdir()))

    def test_the_edge_limit_is_inclusive(self):
        png(self.src / "home.png", 1600, 1200, edge_alpha=publish.EDGE_ALPHA)
        self.assertEqual(len(publish.publish("home", self.src, self.dst)), 2)

    def test_an_opaque_or_faint_background_fails(self):
        for a in (publish.EDGE_ALPHA + 1, 255):
            with self.subTest(alpha=a):
                png(self.src / "home.png", 1600, 1200, edge_alpha=a)
                with self.assertRaisesRegex(SystemExit, "reaches its top edge"):
                    publish.publish("home", self.src, self.dst)

    def test_a_lone_noisy_pixel_at_the_edge_passes(self):
        im = Image.new("RGBA", (1600, 1200), (0, 0, 0, 0))
        im.paste((40, 42, 46, 255), (400, 300, 1200, 900))
        for xy in ((1599, 0), (0, 600), (800, 1199)):
            im.putpixel(xy, (0, 0, 0, 255))
        im.save(self.src / "home.png")
        self.assertEqual(len(publish.publish("home", self.src, self.dst)), 2)

    def test_the_denoiser_band_one_pixel_wide_on_an_edge_passes(self):
        w, h = 1600, 1200
        for side, box in (("top", (0, 0, w, 1)), ("bottom", (0, h - 1, w, h)), ("left", (0, 0, 1, h)),
                          ("right", (w - 1, 0, w, h))):
            with self.subTest(side=side):
                im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
                im.paste((40, 42, 46, 255), (400, 300, 1200, 900))
                im.paste((0, 0, 0, 13), box)                    # as seen on the right edge of a thumbnail preview
                im.save(self.src / "home.png")
                self.assertEqual(len(publish.publish("home", self.src, self.dst)), 2)

    def test_a_piece_cut_by_any_edge_fails(self):
        w, h = 1600, 1200
        for side, box in (("top", (700, 0, 900, 2)), ("bottom", (700, h - 40, 900, h)), ("left", (0, 500, 40, 700)),
                          ("right", (w - 2, 500, w, 700))):
            with self.subTest(side=side):
                im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
                im.paste((40, 42, 46, 255), box)
                im.save(self.src / "home.png")
                with self.assertRaisesRegex(SystemExit, "reaches its %s edge" % side):
                    publish.publish("home", self.src, self.dst)

    def test_a_missing_render_fails(self):
        with self.assertRaisesRegex(SystemExit, "missing"):
            publish.publish("home", self.src, self.dst)

    def test_a_render_that_is_not_4_3_fails(self):
        for w, h in ((1600, 1201), (1600, 900), (1200, 1600)):
            with self.subTest(size=(w, h)):
                png(self.src / "home.png", w, h)
                with self.assertRaisesRegex(SystemExit, "not 4:3"):
                    publish.publish("home", self.src, self.dst)

    def test_a_render_below_1600_px_fails_and_writes_nothing(self):
        png(self.src / "home.png", 1596, 1197)
        with self.assertRaisesRegex(SystemExit, "at least 1600"):
            publish.publish("home", self.src, self.dst)
        self.assertFalse(self.dst.exists() and any(self.dst.iterdir()))

    def test_a_file_over_its_budget_fails(self):
        png(self.src / "home.png", 1600, 1200)
        with mock.patch.object(publish, "SIZES", ((1600, 1200, 82, 10), (800, 600, 80, 90_000))):
            with self.assertRaisesRegex(SystemExit, "over its budget"):
                publish.publish("home", self.src, self.dst)

    def test_a_square_render_becomes_two_thumbnail_files(self):
        png(self.src / "thumb-x.png", 1024, 1024)
        out = publish.publish("thumb-x", self.src, self.dst)
        self.assertEqual([p.name for p in out], ["thumb-x-512.webp", "thumb-x-256.webp"])
        for p, side in zip(out, (512, 256)):
            with Image.open(p) as im:
                self.assertEqual(im.size, (side, side))
                self.assertEqual(im.mode, "RGBA")

    def test_a_square_render_below_1024_px_fails(self):
        png(self.src / "thumb-x.png", 1023, 1023)
        with self.assertRaisesRegex(SystemExit, "at least 1024"):
            publish.publish("thumb-x", self.src, self.dst)
        png(self.src / "thumb-x.png", 1600, 1600)                    # larger than the minimum is fine
        publish.publish("thumb-x", self.src, self.dst)

    def test_a_square_render_keeps_the_edge_and_alpha_checks(self):
        png(self.src / "thumb-x.png", 1024, 1024, edge_alpha=publish.EDGE_ALPHA + 1)
        with self.assertRaisesRegex(SystemExit, "edge"):
            publish.publish("thumb-x", self.src, self.dst)
        png(self.src / "thumb-x.png", 1024, 1024, mode="RGB")
        with self.assertRaisesRegex(SystemExit, "no alpha"):
            publish.publish("thumb-x", self.src, self.dst)

    def test_a_thumbnail_over_its_budget_fails(self):
        png(self.src / "thumb-x.png", 1024, 1024)
        with mock.patch.object(publish, "THUMB_SIZES", ((512, 512, 82, 10), (256, 256, 80, 25_000))):
            with self.assertRaisesRegex(SystemExit, "over its budget"):
                publish.publish("thumb-x", self.src, self.dst)

    def test_no_argument_prints_the_usage(self):
        self.assertEqual(publish.main([]), 2)


class RenderedFigureTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.patch = mock.patch.object(iso_figures, "RENDERS", self.dir)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.tmp.cleanup()

    def write(self, *names):
        for n in names:
            (self.dir / n).write_bytes(b"RIFF")

    def test_without_a_render_the_svg_figure_stays(self):
        self.assertIsNone(iso_figures.rendered("contact"))
        self.assertTrue(iso_figures.load("contact").startswith("<svg"))

    def test_with_both_sizes_the_page_gets_a_decorative_img(self):
        self.write("contact-800.webp", "contact-1600.webp")
        img = iso_figures.load("contact")
        self.assertTrue(img.startswith('<img class="iso-figure render-figure"'))
        for part in ('alt=""', 'width="800" height="600"', 'loading="lazy"', "/images/figures/contact-1600.webp 1600w"):
            self.assertIn(part, img)
        self.assertNotIn("fetchpriority", img)

    def test_the_home_hero_loads_first(self):
        self.write("hero-800.webp", "hero-1600.webp")
        img = iso_figures.load("hero")
        self.assertIn('loading="eager" fetchpriority="high"', img)
        self.assertNotIn('loading="lazy"', img)

    def test_one_size_alone_is_an_error(self):
        for present in ("contact-800.webp", "contact-1600.webp"):
            with self.subTest(present=present):
                for f in self.dir.iterdir():
                    f.unlink()
                self.write(present)
                with self.assertRaisesRegex(iso_figures.FigureError, "needs both"):
                    iso_figures.load("contact")

    def test_a_thumbnail_render_gets_a_square_img(self):
        self.write("thumb-x-256.webp", "thumb-x-512.webp")
        img = iso_figures.rendered("thumb-x")
        for part in ('width="256" height="256"', 'sizes="104px"', "/images/figures/thumb-x-256.webp 256w",
                     "/images/figures/thumb-x-512.webp 512w", 'loading="lazy"', 'alt=""'):
            self.assertIn(part, img)

    def test_one_thumbnail_size_alone_is_an_error(self):
        for present in ("thumb-x-256.webp", "thumb-x-512.webp"):
            with self.subTest(present=present):
                for f in self.dir.iterdir():
                    f.unlink()
                self.write(present)
                with self.assertRaisesRegex(iso_figures.FigureError, "needs both"):
                    iso_figures.rendered("thumb-x")

    def test_a_page_figure_and_a_thumbnail_under_one_name_is_an_error(self):
        self.write("x-800.webp", "x-1600.webp", "x-256.webp", "x-512.webp")
        with self.assertRaisesRegex(iso_figures.FigureError, "keep one"):
            iso_figures.rendered("x")

    def test_an_invalid_name_is_refused_before_any_file_lookup(self):
        for bad in ("", "../hero", "Hero", "hero.webp"):
            with self.subTest(name=bad):
                with self.assertRaises(iso_figures.FigureError):
                    iso_figures.load(bad)

    def test_inject_puts_the_img_between_the_markers(self):
        self.write("contact-800.webp", "contact-1600.webp")
        html = "<p><!-- PRERENDER:ISO:contact:START --><!-- PRERENDER:ISO:contact:END --></p>"
        out = iso_figures.inject(html, "contact", "test")
        self.assertIn('START --><img class="iso-figure render-figure"', out)
        self.assertEqual(iso_figures.inject(out, "contact", "test"), out)


if __name__ == "__main__":
    unittest.main()
