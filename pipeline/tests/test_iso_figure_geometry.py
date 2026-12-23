"""Geometry of the contact (envelope), services (gear and card) and security (padlock) figures.

Every figure is drawn with one projection, sx = K * (u - v) and sy = 0.5 * (u + v) - z, K = cos 30 degrees. These tests
read the committed SVGs (pipeline/iso/out) and check, in that same projection, what was wrong on 2026-12-22:

  * the padlock shackle hung about 40 units behind the body and was painted before it;
  * the envelope creases had different widths (a stroke inside the isometric matrix is stretched per direction),
    did not meet, and a stray line stuck out under the envelope;
  * the side wall of the orange cylinders was a row of polygons with two alternating opacities, so it showed seams.

    python -m unittest discover -s pipeline/tests -v
"""
import math
import re
import unittest
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "iso" / "out"
K = math.sqrt(3) / 2
TOL = 0.06                      # the SVG keeps two decimals


def read(name):
    return (OUT / (name + ".svg")).read_text(encoding="utf-8")


def numbers(text):
    return [float(x) for x in re.findall(r"-?\d+\.?\d*", text)]


def polygons(svg, fill):
    """The point lists of every <polygon> painted with `fill`, as lists of (x, y)."""
    out = []
    for pts in re.findall(r'<polygon points="([^"]+)" fill="%s"' % re.escape(fill), svg):
        n = numbers(pts)
        out.append(list(zip(n[0::2], n[1::2])))
    return out


class CylinderTest(unittest.TestCase):
    """The orange cylinder: one wall path with a gradient, a flat underlay and an exact elliptical cap."""

    def check(self, name):
        svg = read(name)
        self.assertEqual(polygons(svg, "var(--iso-hw-amber)"), [], "the wall is a row of polygons again")
        self.assertEqual(len(re.findall(r'<polygon[^>]*fill="var\(--iso-hw-amber\)"', svg)), 0)
        grad = "iso-%s-grad-cylinder" % name
        self.assertEqual(len(re.findall(r'<linearGradient id="%s"' % grad, svg)), 1)
        walls = re.findall(r'<path d="([^"]+)" fill="url\(#%s\)"/>' % grad, svg)
        self.assertEqual(len(walls), 1, "exactly one wall path painted with the gradient")
        under = re.findall(r'<path d="%s" fill="var\(--iso-hw-well\)"/>' % re.escape(walls[0]), svg)
        self.assertEqual(len(under), 1, "the dark underlay has the same outline as the wall")
        # the gradient runs left to right and keeps the amber of the theme, only its opacity changes
        block = re.search(r'<linearGradient id="%s"[^>]*>(.*?)</linearGradient>' % grad, svg).group(1)
        self.assertIn('x1="0" y1="0" x2="1" y2="0"', re.search(r'<linearGradient id="%s"[^>]*>' % grad, svg).group(0))
        self.assertEqual(set(re.findall(r'stop-color="([^"]+)"', block)), {"var(--iso-hw-amber)"})
        opacities = [float(x) for x in re.findall(r'stop-opacity="([\d.]+)"', block)]
        self.assertGreaterEqual(len(opacities), 3)
        self.assertEqual(opacities, sorted(opacities, reverse=True), "lit on the left, in shadow on the right")

        # the wall: M xl yt V yb A rx ry 0 0 0 xr yb V yt A rx ry 0 0 1 xl yt Z
        m = re.fullmatch(r"M(\S+) (\S+)V(\S+)A(\S+) (\S+) 0 0 0 (\S+) (\S+)V(\S+)A(\S+) (\S+) 0 0 1 (\S+) (\S+)Z", walls[0])
        self.assertIsNotNone(m, walls[0])
        xl, yt, yb, rx, ry, xr, yb2, yt2, rx2, ry2, xl2, yt3 = (float(g) for g in m.groups())
        self.assertEqual((yb, rx, ry, xl), (yb2, rx2, ry2, xl2))
        self.assertAlmostEqual(yt, yt2, delta=TOL)
        self.assertAlmostEqual(yt, yt3, delta=TOL)
        self.assertGreater(yb, yt, "the wall has height")
        self.assertAlmostEqual((xr - xl) / 2, rx, delta=TOL)
        # a circle on the floor is an ellipse whose axes are in the ratio 1 : sqrt(3)
        self.assertAlmostEqual(ry / rx, 1 / math.sqrt(3), delta=0.005)

        # the cap is the same ellipse, at the top of the wall
        cap = re.search(r'<ellipse cx="(\S+)" cy="(\S+)" rx="(\S+)" ry="(\S+)" fill="var\(--iso-hw-amber\)"', svg)
        self.assertIsNotNone(cap)
        cx, cy, crx, cry = (float(g) for g in cap.groups())
        self.assertAlmostEqual(cx, (xl + xr) / 2, delta=TOL)
        self.assertAlmostEqual(cy, yt, delta=TOL)
        self.assertAlmostEqual(crx, rx, delta=TOL)
        self.assertAlmostEqual(cry, ry, delta=TOL)
        return cx, cy, yb - yt

    def test_the_seal_of_the_envelope(self):
        self.check("contact")

    def test_the_hub_of_the_gear(self):
        self.check("services")

    def test_the_node_of_evidence_reports(self):
        self.check("evidence-reports")


class EnvelopeTest(unittest.TestCase):
    def setUp(self):
        self.svg = read("contact")

    def test_the_stray_trace_under_the_envelope_is_gone(self):
        self.assertNotIn("M30 120H60M180 120H214", self.svg)
        # that trace was the only path painted with the trace color at 45% inside a floor matrix
        self.assertNotIn('stroke="var(--iso-hw-trace)" stroke-width="4" stroke-opacity="0.45"', self.svg)

    def test_four_creases_of_one_width_meet_under_the_seal(self):
        clip = re.search(r'<clipPath id="iso-contact-clip-face"><path d="([^"]+)"/></clipPath>', self.svg)
        self.assertIsNotNone(clip, "the creases are clipped to the envelope face")
        n = numbers(clip.group(1))
        corners = set(zip(n[0::2], n[1::2]))
        self.assertEqual(len(corners), 4)

        group = re.search(r'<g clip-path="url\(#iso-contact-clip-face\)">(.*?)</g>', self.svg, re.S).group(1)
        strokes = re.findall(r'<path d="([^"]+)" fill="none" stroke="([^"]+)" stroke-width="([\d.]+)" '
                             r'stroke-opacity="([\d.]+)"', group)
        self.assertEqual(len(strokes), 1, "one stroked path: every crease shares width, color and opacity")
        d = strokes[0][0]
        num = r"(-?\d+(?:\.\d+)?)"
        segments = re.findall(r"M%s %sL%s %s" % (num, num, num, num), d)
        self.assertEqual(d.count("M"), 4, d)
        self.assertEqual(len(segments), 4)
        starts = {(float(a), float(b)) for a, b, _, _ in segments}
        ends = {(float(c), float(e)) for _, _, c, e in segments}
        self.assertEqual(len(ends), 1, "all four creases end at the same point")
        for s in starts:
            self.assertTrue(any(abs(s[0] - c[0]) < TOL and abs(s[1] - c[1]) < TOL for c in corners),
                            "a crease starts away from a corner of the envelope: %s" % (s,))
        self.assertEqual(len({(round(s[0], 1), round(s[1], 1)) for s in starts}), 4, "one crease per corner")
        # no other stroke painted in the same dark color with another width anywhere in the figure
        well_strokes = re.findall(r'stroke="var\(--iso-hw-well\)" stroke-width="([\d.]+)"', self.svg)
        self.assertEqual(len(set(well_strokes)), 1, well_strokes)

        # they meet at the foot of the seal, so the seal hides the crossing
        wall = re.search(r'<path d="M(\S+) (\S+)V(\S+)A[^"]*" fill="url\(#iso-contact-grad-cylinder\)"', self.svg)
        seal_cx = float(re.search(r'<ellipse cx="(\S+)" cy="(\S+)"', self.svg).group(1))
        foot_y = float(wall.group(3))
        meet = next(iter(ends))
        self.assertAlmostEqual(meet[0], seal_cx, delta=TOL)
        self.assertAlmostEqual(meet[1], foot_y, delta=TOL)


class PadlockChecks:
    """The shackle sits on the middle of the top face, with both legs centered, and is painted after the body.

    Mixed into one TestCase per padlock figure (NAME = file name in iso/out, Z_TOP = height of the body)."""

    NAME = None
    Z_TOP = None

    def setUp(self):
        self.svg = read(self.NAME)
        top = polygons(self.svg, "url(#iso-%s-grad-anodized-top)" % self.NAME)
        self.assertEqual(len(top), 1)
        right = polygons(self.svg, "url(#iso-%s-grad-anodized-right)" % self.NAME)
        # the body is the tall right face; the pedestal edge is only 16 or 18 units thick
        self.z_top = max(p[3][1] - p[0][1] for p in right)
        self.assertAlmostEqual(self.z_top, self.Z_TOP, delta=TOL)
        us, vs = [], []
        for sx, sy in top[0]:
            diff, total = sx / K, 2 * (sy + self.z_top)             # u - v and u + v on the plane z = z_top
            us.append((diff + total) / 2)
            vs.append((total - diff) / 2)
        self.u0, self.u1, self.v0, self.v1 = min(us), max(us), min(vs), max(vs)
        self.groups = [(m.start(), float(m.group(1)), float(m.group(2)), m.group(3), m.group(4), float(m.group(5)), m.group(6))
                       for m in re.finditer(
                           r'<g transform="matrix\(0\.8660 0\.5 0 1 (\S+) (\S+)\)"><path d="([^"]+)" fill="none" '
                           r'stroke="([^"]+)" stroke-width="([\d.]+)" stroke-linejoin="round" stroke-linecap="(\w+)"/></g>',
                           self.svg)]
        self.assertGreaterEqual(len(self.groups), 2)

    def plane_v(self, tx, ty):
        v = -tx / K
        self.assertAlmostEqual(0.5 * v - ty, self.z_top, delta=TOL, msg="the arch plane must start on the top face")
        return v

    def test_the_arch_is_centered_on_the_long_axis_of_the_top_face(self):
        vs = [self.plane_v(g[1], g[2]) for g in self.groups]
        self.assertAlmostEqual((min(vs) + max(vs)) / 2, (self.v0 + self.v1) / 2, delta=TOL)
        self.assertGreaterEqual(min(vs), self.v0)
        self.assertLessEqual(max(vs), self.v1)

    def test_both_legs_are_centered_in_u_and_inside_the_top_face(self):
        for _, _, _, d, _, width, _ in self.groups:
            m = re.fullmatch(r"M(\S+) 0V(\S+)A(\S+) (\S+) 0 0 1 (\S+) (\S+)V0", d)
            self.assertIsNotNone(m, d)
            left, _, r1, r2, right, _ = (float(x) for x in m.groups())
            self.assertAlmostEqual((left + right) / 2, (self.u0 + self.u1) / 2, delta=TOL)
            self.assertAlmostEqual(right - left, 2 * r1, delta=TOL)
            self.assertGreaterEqual(left - width / 2, self.u0)
            self.assertLessEqual(right + width / 2, self.u1)

    def test_the_legs_end_flush_on_the_top_face_without_round_caps(self):
        for g in self.groups:
            self.assertEqual(g[6], "butt", "a round cap would poke into the top face")
            self.assertTrue(g[3].startswith("M") and g[3].endswith("V0"), "the legs start at the plane of the top face")

    def test_the_shackle_is_painted_after_the_body(self):
        body_top = self.svg.index('fill="url(#iso-%s-grad-anodized-top)"' % self.NAME)
        keyhole = re.search(r'<circle [^>]*fill="var\(--iso-hw-amber\)"', self.svg).start()
        self.assertTrue(all(g[0] > body_top and g[0] > keyhole for g in self.groups))

    def test_the_visible_side_faces_of_the_legs_are_exact_parallelograms(self):
        sides = polygons(self.svg, "var(--iso-hw-top-a)")
        self.assertEqual(len(sides), 2)
        for quad in sides:
            self.assertAlmostEqual(quad[0][0], quad[3][0], delta=TOL)       # vertical edges
            self.assertAlmostEqual(quad[1][0], quad[2][0], delta=TOL)
            self.assertAlmostEqual(quad[1][1] - quad[0][1], 0.5 * (quad[1][0] - quad[0][0]) / (-K) * 1, delta=TOL * 4)

    def test_the_keyhole_is_centered_on_the_front_face_of_the_body(self):
        # the keyhole lives on the plane of the visible left face (v = v1); its circle is centered on the body in u
        circle = re.search(r'<g transform="matrix\(0\.8660 0\.5 0 1 (\S+) (\S+)\)"><circle cx="(\S+)" cy="\S+" r="(\S+)" '
                           r'fill="var\(--iso-hw-amber\)"/>', self.svg)
        self.assertIsNotNone(circle)
        tx, ty, cx, r = (float(g) for g in circle.groups())
        # the group origin is the top-left corner of that face: iso(u0, v1, z_top)
        self.assertAlmostEqual(tx, K * (self.u0 - self.v1), delta=TOL)
        self.assertAlmostEqual(ty, 0.5 * (self.u0 + self.v1) - self.z_top, delta=TOL)
        self.assertAlmostEqual(self.u0 + cx, (self.u0 + self.u1) / 2, delta=TOL)
        self.assertLess(r, (self.u1 - self.u0) / 2)


class PadlockTest(PadlockChecks, unittest.TestCase):
    NAME, Z_TOP = "security", 100


class ThumbPadlockTest(PadlockChecks, unittest.TestCase):
    """thumb-security is the same padlock on a smaller pedestal; its shackle hung 27 units behind and beside the body."""
    NAME, Z_TOP = "thumb-security", 70


class EvidenceReportsTest(unittest.TestCase):
    """evidence-reports: a document, an orange node and a check module joined by one trace on the pedestal."""

    def setUp(self):
        self.svg = read("evidence-reports")
        right = polygons(self.svg, "url(#iso-evidence-reports-grad-anodized-right)")
        top = polygons(self.svg, "url(#iso-evidence-reports-grad-anodized-top)")
        # the first right face is the pedestal edge (18 high), the second one belongs to the document
        self.assertEqual(len(right), 2)
        self.assertEqual(len(top), 1)
        self.z_doc = right[1][3][1] - right[1][0][1]
        self.doc = self.footprint(top[0], self.z_doc)
        mod = re.search(r'<path d="M(\S+) (\S+)L(\S+) (\S+)L(\S+) (\S+)L(\S+) (\S+)Z" fill="var\(--iso-hw-trace\)"', self.svg)
        self.assertIsNotNone(mod, "the check module has a flat top face")
        n = [float(g) for g in mod.groups()]
        faces = polygons(self.svg, "var(--iso-hw-trace)")
        self.z_mod = faces[0][3][1] - faces[0][0][1]
        self.mod = self.footprint(list(zip(n[0::2], n[1::2])), self.z_mod)

    @staticmethod
    def footprint(poly, z):
        """(u0, u1, v0, v1) of a horizontal face drawn at height z."""
        us, vs = [], []
        for sx, sy in poly:
            diff, total = sx / K, 2 * (sy + z)
            us.append((diff + total) / 2)
            vs.append((total - diff) / 2)
        return min(us), max(us), min(vs), max(vs)

    def trace(self):
        m = re.search(r'<g transform="matrix\(0\.8660 0\.5 -0\.8660 0\.5 0\.00 0\.00\)"><path d="M(\S+) (\S+)H(\S+)" fill="none" '
                      r'stroke="var\(--iso-hw-trace\)" stroke-width="([\d.]+)"', self.svg)
        self.assertIsNotNone(m)
        u0, v, u1, w = (float(g) for g in m.groups())
        return u0, u1, v, w

    def test_both_ends_of_the_trace_are_hidden_under_a_module(self):
        u0, u1, v, w = self.trace()
        cap = w / 2                                    # round caps
        for end, box in ((u0 - cap, self.doc), (u1 + cap, self.mod)):
            self.assertGreaterEqual(end, box[0], "the trace end sticks out of its module")
            self.assertLessEqual(end, box[1])
        for box in (self.doc, self.mod):
            self.assertGreaterEqual(v - cap, box[2])
            self.assertLessEqual(v + cap, box[3])

    def test_the_orange_node_sits_on_the_trace_between_the_two_modules(self):
        u0, u1, v, _ = self.trace()
        wall = re.search(r'<path d="M(\S+) (\S+)V(\S+)A(\S+) (\S+) 0 0 0 (\S+) \S+V', self.svg)
        xl, yt, yb, rx, ry, xr = (float(g) for g in wall.groups())
        cx = (xl + xr) / 2
        diff, total = cx / K, 2 * (yb)                 # the foot of the wall is on the pedestal, z = 0
        cu, cv = (diff + total) / 2, (total - diff) / 2
        self.assertAlmostEqual(cv, v, delta=TOL * 2)
        self.assertAlmostEqual(cu, (self.doc[1] + self.mod[0]) / 2, delta=TOL * 2)
        self.assertGreater(cu - rx / (K * math.sqrt(2)), self.doc[1], "the node touches the document")
        self.assertLess(cu + rx / (K * math.sqrt(2)), self.mod[0], "the node touches the check module")

    def test_the_modules_are_inside_the_pedestal_and_clear_of_the_screws(self):
        ped = polygons(self.svg, "url(#iso-evidence-reports-grad-pedestal)")
        self.assertEqual(len(ped), 1)
        pu0, pu1, pv0, pv1 = self.footprint(ped[0], 0)           # the top of the pedestal is the plane z = 0
        screws = [tuple(float(g) for g in m.groups()) for m in re.finditer(
            r'class="fastener" ><circle cx="(\S+)" cy="(\S+)" r="(\S+)"', self.svg)]
        self.assertEqual(len(screws), 4)
        for box in (self.doc, self.mod):
            self.assertGreater(box[0], pu0)
            self.assertLess(box[1], pu1)
            self.assertGreater(box[2], pv0)
            self.assertLess(box[3], pv1)
            for sx, sy, sr in screws:                            # distance from the screw to the rectangle
                dx = max(box[0] - sx, 0, sx - box[1])
                dy = max(box[2] - sy, 0, sy - box[3])
                self.assertGreater(math.hypot(dx, dy), sr, "a module covers a screw at (%s, %s)" % (sx, sy))


class HeroTest(unittest.TestCase):
    """The two orange nodes of the home hero sit on two glass plates, are drawn between the right layers of glass and
    are joined by a beam that goes behind the glass of the upper plate (it used to be painted over everything)."""

    PLATE = 240

    def setUp(self):
        self.svg = read("hero")

    def floor_groups(self):
        """(index, z, content) of every floor-plane group holding an orange glow: matrix(... -z)."""
        out = []
        for m in re.finditer(r'<g transform="matrix\(0\.8660 0\.5 -0\.8660 0\.5 0\.00 (-[\d.]+)\)">'
                             r'<ellipse cx="(\d+)" cy="(\d+)" rx="(\d+)" ry="\d+" fill="url\(#iso-hero-grad-amber\)"/></g>',
                             self.svg):
            out.append((m.start(), -float(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(4))))
        return out

    def chips(self):
        """Top face of every orange chip: the polygon painted amber with a rim stroke."""
        tops = re.findall(r'<polygon points="([^"]+)" fill="var\(--iso-hw-amber\)" stroke="var\(--iso-hw-rim\)"', self.svg)
        return [list(zip(numbers(t)[0::2], numbers(t)[1::2])) for t in tops]

    def test_the_old_flat_squares_and_their_black_rectangles_are_gone(self):
        self.assertNotIn("iso-hero-layer-amber-signal", self.svg)
        self.assertEqual(re.findall(r'<rect[^>]*fill="var\(--iso-hw-amber\)"', self.svg), [], "a flat orange square is left")
        # the black slots inside the squares: 40 x 10 and 24 x 8 rectangles filled with the well color
        self.assertEqual(re.findall(r'<rect[^>]*width="(?:40|24)" height="(?:10|8)"[^>]*fill="var\(--iso-hw-well\)"', self.svg), [])
        self.assertEqual(re.findall(r'<rect[^>]*width="64" height="64"[^>]*amber', self.svg), [])

    def test_two_chips_each_on_the_top_face_of_a_plate_and_inside_it(self):
        glows = self.floor_groups()
        chips = self.chips()
        self.assertEqual(len(glows), 2)
        self.assertEqual(len(chips), 2)
        self.assertEqual(sorted(g[1] for g in glows), [97, 149], "one chip on plate 1 and one on plate 2")
        gray = {}
        used = set()
        for _, z, cu, cv, r in glows:
            # the chip of this glow: a top face centered on the glow center, raised by a small height h above the plate
            # (both chips share the screen x, so they are told apart by the height they imply)
            match = []
            for k, c in enumerate(chips):
                cx = sum(p[0] for p in c) / 4
                cy = sum(p[1] for p in c) / 4
                h = 0.5 * (cu + cv) - z - cy
                if abs(cx - K * (cu - cv)) < TOL and 0 < h <= 20:
                    match.append((k, c, h))
            self.assertEqual(len(match), 1, "each glow has exactly one chip standing on its plate (z=%s)" % z)
            k, top, h = match[0]
            used.add(k)
            side = math.hypot(top[1][0] - top[0][0], top[1][1] - top[0][1])
            self.assertAlmostEqual(side, math.hypot(top[2][0] - top[1][0], top[2][1] - top[1][1]), delta=TOL, msg="a square")
            self.assertGreater(h, 0, "the chip stands on the plate")
            u0, u1, v0, v1 = cu - side / 2, cu + side / 2, cv - side / 2, cv + side / 2
            margin = 8
            self.assertGreaterEqual(min(u0, v0), margin)
            self.assertLessEqual(max(u1, v1), self.PLATE - margin, "the chip hangs over the edge of its plate")
            # the plate above is 52 higher: it covers u <= 188 and, with its 7 thick edge, 188 + h <= u <= 195 + h
            self.assertGreater(u0, 195 + h, "the glass edge of the plate above would cut the chip")
            # proportion with the gray square nodes drawn on the same plate
            gray[z] = side
        self.assertEqual(used, {0, 1}, "two different chips")
        for z, group in ((97, "iso-hero-plate-1"), (149, "iso-hero-plate-2")):
            after = self.svg[self.svg.index('<g id="%s">' % group):]
            # the first floor group of the plate is its circuit (it holds no nested group)
            plate = re.search(r'<g transform="matrix\(0\.8660 0\.5 -0\.8660 0\.5 0\.00 -%d\.00\)">(.*?)</g>' % z, after, re.S).group(1)
            sizes = sorted(float(w) for w in re.findall(
                r'<rect x="[\d.]+" y="[\d.]+" width="(\d+)" height="\d+" fill="var\(--iso-hw-well\)" stroke="var\(--iso-hw-trace\)"', plate))
            median = sizes[len(sizes) // 2]
            self.assertGreaterEqual(gray[z] / median, 1.5, "a chip must read as bigger than the gray nodes")
            self.assertLessEqual(gray[z] / median, 2.6, "the chip is out of proportion with the gray nodes (%s vs %s)" % (gray[z], median))

    def test_the_chip_is_a_box_not_a_flat_diamond(self):
        # two side faces (dark base + one orange layer each) and a top face with a die on it, for each chip
        sides = re.findall(r'<polygon points="[^"]+" fill="var\(--iso-hw-amber\)" fill-opacity="0\.(?:72|46)"/>', self.svg)
        self.assertEqual(len(sides), 4)
        self.assertEqual(len(re.findall(r'<polygon points="[^"]+" fill="var\(--iso-hw-rim\)" fill-opacity="0\.16"', self.svg)), 2)

    def test_the_beam_goes_between_the_chips_and_behind_the_glass_of_plate_2(self):
        glows = sorted(self.floor_groups(), key=lambda g: g[1])
        (i_low, z_low, cu, cv, _), (i_up, z_up, cu2, cv2, _) = glows
        self.assertEqual((cu, cv), (cu2, cv2), "same (u, v) on both plates: the beam is vertical")
        beams = re.findall(r'<line x1="(\S+)" y1="(\S+)" x2="(\S+)" y2="(\S+)" stroke="var\(--iso-hw-amber\)" stroke-width="3"/>',
                           self.svg)
        self.assertEqual(len(beams), 1)
        x1, y1, x2, y2 = (float(v) for v in beams[0])
        self.assertAlmostEqual(x1, x2, delta=TOL)
        self.assertAlmostEqual(x1, K * (cu - cv), delta=TOL)
        self.assertGreater(y1, y2, "it runs up from the lower chip to the upper one")
        self.assertAlmostEqual(y2, 0.5 * (cu + cv) - z_up, delta=TOL)
        beam_at = self.svg.index('stroke-width="3"/>', self.svg.index("stroke-opacity=\"0.16\" stroke-width=\"9\""))
        plate2 = self.svg.index('<g id="iso-hero-plate-2">')
        top_plate = self.svg.index('<g id="iso-hero-top">')
        plate1 = self.svg.index('<g id="iso-hero-plate-1">')
        self.assertTrue(plate1 < i_low < beam_at < plate2, "lower chip on plate 1; the beam after it and before plate 2")
        self.assertTrue(plate2 < i_up < top_plate, "upper chip after the glass of plate 2 and before the plate above")
        # the chip stands on the plate at the beam's top; the lower end is the roof of the lower chip
        self.assertGreater(z_up - z_low, 0)

    def test_the_circuit_tracks_reach_the_chips(self):
        """Every orange track ends at the chip's edge or at a gray node, nowhere else."""
        glows = sorted(self.floor_groups(), key=lambda g: g[1])
        (_, _, cu, cv, _) = glows[0]
        ends = set()
        for d in re.findall(r'<path d="([^"]+)" fill="none" stroke="var\(--iso-hw-amber\)" stroke-width="1\.6"', self.svg):
            n = numbers(d)
            ends.add((n[-2], n[-1]))
        self.assertTrue(ends, "no orange track")
        for u, v in ends:
            self.assertEqual(u, cu, "an orange track must end in line with the chip center")
            self.assertIn(round(abs(v - cv), 1), (12.0,), "an orange track ends on the edge of the chip, v=%s" % v)


class RulesTest(unittest.TestCase):
    """The new elements still follow the figure rules (CSS variables only, prefixed ids, no filters)."""

    def test_the_figures_pass_the_site_rules(self):
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        import iso_figures
        for name in ("contact", "services", "security", "hero", "thumb-security", "evidence-reports"):
            with self.subTest(name=name):
                self.assertEqual(iso_figures.problems(name, read(name).strip()), [])


if __name__ == "__main__":
    unittest.main()
