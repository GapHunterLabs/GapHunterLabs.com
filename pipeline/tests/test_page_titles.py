"""Page titles and social cards carry no em dash or en dash.

2026-12-22: 31 pages still showed a long dash before the brand in the browser tab, in search results and in link
previews ("Services, dash, Gap Hunter Labs"), while the rest of the site separates the brand with " | ".
build_i18n.py had a pattern that passed any "<text>, dash, Gap Hunter Labs" as already translated, so --strict
never flagged them.

These tests cover the title, og:title, twitter:title, og:image:alt and twitter:image:alt of every page. The
descriptions are not covered yet: five of them still hold a dash.

    python -m unittest discover -s pipeline/tests -v
"""
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build_i18n as bi  # noqa: E402

EM, EN = chr(0x2014), chr(0x2013)
DASH = re.compile("[%s%s]|&mdash;|&ndash;|&#8212;|&#8211;|&#x2014;|&#x2013;" % (EM, EN), re.I)
TITLE = re.compile(r"<title>(.*?)</title>", re.S)
CARD = re.compile(r'<meta (?:property|name)="(og:title|twitter:title|og:image:alt|twitter:image:alt)" '
                  r'content="([^"]*)"')


def dashes_in(page):
    """The title fields of an HTML page that hold a dash, as (field, text) pairs."""
    found = [("title", t) for t in TITLE.findall(page) if DASH.search(t)]
    found += [(name, text) for name, text in CARD.findall(page) if DASH.search(text)]
    return found


def html_pages():
    out = subprocess.run(["git", "ls-files", "-z", "--", "*.html"], cwd=ROOT, capture_output=True, text=True,
                         encoding="utf-8")
    assert out.returncode == 0, out.stderr
    return [p for p in out.stdout.split("\0") if p and not p.startswith(("_review/", "pipeline/", "node_modules/"))]


class DetectorTest(unittest.TestCase):
    """The detector is itself checked: it must fail on each spelling of a dash and pass on the accepted separators."""

    def page(self, title):
        return "<title>%s</title>" % title

    def test_it_flags_every_spelling_of_a_dash(self):
        for sep in (EM, EN, "&mdash;", "&ndash;", "&#8212;", "&#8211;", "&#x2014;", "&#x2013;", "&MDASH;"):
            with self.subTest(sep=sep):
                self.assertEqual(dashes_in(self.page("Services %s Gap Hunter Labs" % sep)),
                                 [("title", "Services %s Gap Hunter Labs" % sep)])

    def test_it_flags_each_social_field(self):
        for name in ("og:title", "twitter:title", "og:image:alt", "twitter:image:alt"):
            attr = "name" if name.startswith("twitter") else "property"
            with self.subTest(name=name):
                page = '<meta %s="%s" content="A %s B">' % (attr, name, EM)
                self.assertEqual(dashes_in(page), [(name, "A %s B" % EM)])

    def test_it_accepts_the_separators_the_site_uses(self):
        for title in ("Services | Gap Hunter Labs", "ghl-jail: a one-line sandbox", "Spring Boot 4-5 migration | Gap Hunter Labs",
                      "A - B", "", "Ingeniería y evidencia | Gap Hunter Labs"):
            with self.subTest(title=title):
                self.assertEqual(dashes_in(self.page(title)), [])

    def test_it_ignores_a_dash_in_a_field_it_does_not_cover(self):
        # the description is out of scope here; it must not be reported as a title
        page = '<meta name="description" content="A %s B">' % EM
        self.assertEqual(dashes_in(page), [])


class SiteTest(unittest.TestCase):
    def test_no_page_title_or_social_card_has_a_dash(self):
        bad = []
        pages = html_pages()
        self.assertGreater(len(pages), 300, "the page list is suspiciously short: %d" % len(pages))
        for rel in pages:
            text = (ROOT / rel).read_text(encoding="utf-8", errors="replace")
            bad += ["%s: %s: %s" % (rel, field, value[:70]) for field, value in dashes_in(text)]
        self.assertEqual(bad, [], "%d title field(s) hold a dash; separate the brand with ' | ', e.g. first 5: %s"
                         % (len(bad), bad[:5]))

    def test_the_known_pages_read_as_intended(self):
        spanish = (ROOT / "es" / "servicios" / "index.html").read_text(encoding="utf-8")
        self.assertIn("<title>Servicios | Gap Hunter Labs</title>", spanish)
        english = (ROOT / "services" / "index.html").read_text(encoding="utf-8")
        self.assertIn("<title>Services | Gap Hunter Labs</title>", english)


class TranslationTableTest(unittest.TestCase):
    def test_a_title_without_an_entry_is_not_passed_as_translated(self):
        # a generic pattern for "<text> | Gap Hunter Labs" or the old "<text> - Gap Hunter Labs" would hide a missing
        # translation from --strict, which is how the dashes went unnoticed
        for text in ("A page nobody translated | Gap Hunter Labs", "A page nobody translated %s Gap Hunter Labs" % EM):
            with self.subTest(text=text):
                self.assertIsNone(bi.lookup(text, {}))

    def test_a_listed_title_is_translated(self):
        self.assertEqual(bi.lookup("Services | Gap Hunter Labs", {"Services | Gap Hunter Labs": "Servicios | Gap Hunter Labs"}),
                         "Servicios | Gap Hunter Labs")


if __name__ == "__main__":
    unittest.main()
