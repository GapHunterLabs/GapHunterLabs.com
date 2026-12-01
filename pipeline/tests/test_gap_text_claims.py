"""The gap section of a plugin page describes the problem it solves, never another product's faults (2026-11-30).

    python -m unittest discover -s pipeline/tests -v
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build_plugin_pages as B  # noqa: E402
import build_i18n as I  # noqa: E402

STORED = json.loads(I.GAPS_FILE.read_text(encoding="utf-8"))


class GapClaimsPatternTest(unittest.TestCase):
    def test_flags_each_kind_of_claim_in_english(self):
        for text in ["The leading plugin ($39/year) is slow.",
                     "It costs 24 / year.",
                     "Rated 2.9/5 by its users.",
                     "83% of its reviews sit at 3 stars or fewer.",
                     "A 4.7★ plugin.",
                     "Its rating dropped.",
                     "The plugin has 308K downloads.",
                     "Reviewers report crashes.",
                     "The incumbent verifies HS256 only.",
                     "Not the usual paid competitor story.",
                     "Not a competitor-complaint build.",
                     "Users keep complaining about it.",
                     "Repeated complaints on record.",
                     "The free alternative was abandoned in 2019.",
                     "The free themes are unmaintained.",
                     "A freemium plugin.",
                     "The paid tier locks it.",
                     "The competitor's users report freezes.",
                     "It requires a paid Ultimate Plus license.",
                     "A real, paid-adjacent competitor in this niche."]:
            with self.subTest(text=text):
                self.assertTrue(B.gap_claims(text), text)

    def test_flags_each_kind_of_claim_in_spanish(self):
        for text in ["Cuesta $39 al año.", "Tiene 3 estrellas.", "Una calificación baja.", "308K descargas.",
                     "Sus reseñas lo dicen.", "Las quejas se repiten.", "Abandonado desde 2019.",
                     "Un plugin freemium.", "El competidor de pago falla.", "El plugin de pago se cuelga."]:
            with self.subTest(text=text):
                self.assertTrue(B.gap_claims(text, "es"), text)

    def test_problem_descriptions_pass(self):
        # Neighbours of the banned words that describe the user's problem, not a rival.
        for text in ["bundle install never complains, it just ships the gem everywhere.",
                     "a code review or a security review, far from the line",
                     "so the common review comments are caught before a reviewer sees them",
                     "with zero forced UI elements and zero paywalled customization",
                     "every construction pays real connection-setup cost",
                     "VS Code's Error Lens extension has 10M+ installs",
                     "An original idea, not a port of an existing competitor.",
                     "Existing detectors for it run in CI scans.",
                     "the second call crashes with a real runtime exception",
                     "", None]:
            with self.subTest(text=text):
                self.assertEqual(B.gap_claims(text), [])
        for text in ["sin personalización de pago", "antes de que los vea un revisor", "una queja del compilador", ""]:
            with self.subTest(text=text):
                self.assertEqual(B.gap_claims(text, "es"), [])

    def test_unknown_language_fails_fast(self):
        with self.assertRaises(KeyError):
            B.gap_claims("text", "fr")


class CatalogGapTextsTest(unittest.TestCase):
    def test_every_english_gap_is_clean(self):
        src = B.Sources()
        renderer = B.PluginRenderer(src)
        for p in src.plugins:
            with self.subTest(plugin=p["repo"]):
                self.assertEqual(B.gap_claims(renderer.gap_text(p)), [])

    def test_every_spanish_gap_is_clean(self):
        for key, v in STORED.items():
            with self.subTest(plugin=key):
                self.assertEqual(B.gap_claims(v["es"], "es"), [])

    def test_the_builder_stops_on_a_judging_gap(self):
        src = B.Sources()
        renderer = B.PluginRenderer(src)
        p = dict(src.plugins[0], why="The leading paid plugin has 83% of its reviews at 3 stars or fewer.")
        with mock.patch.dict(src.gap_overrides, {}, clear=True), self.assertRaises(SystemExit) as ctx:
            renderer.gap_text(p)
        self.assertIn(p["repo"], str(ctx.exception))
        self.assertIn("stars", str(ctx.exception))

    def test_an_override_cannot_bring_a_claim_back(self):
        src = B.Sources()
        renderer = B.PluginRenderer(src)
        p = src.plugins[0]
        with mock.patch.dict(src.gap_overrides, {p["repo"]: "Its 308K downloads hide the complaints."}), \
                self.assertRaises(SystemExit):
            renderer.gap_text(p)

    def test_i18n_stops_on_a_judging_spanish_gap(self):
        bad = dict(STORED)
        key = next(iter(bad))
        bad[key] = dict(bad[key], es="El plugin de pago tiene 3 estrellas.")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "plugin-gaps.es.json"
            path.write_text(json.dumps(bad, ensure_ascii=False), encoding="utf-8")
            with mock.patch.object(I, "_GAPS", None), mock.patch.object(I, "GAPS_FILE", path), \
                    self.assertRaises(SystemExit) as ctx:
                I._gap_tables()
        self.assertIn(key, str(ctx.exception))
        self.assertIn("estrellas", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
