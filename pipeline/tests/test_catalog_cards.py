#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The catalog cards: short texts, Spanish niches, first release dates and the markup of both catalog pages."""
import html
import json
import re
import sys
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))

import auto_update_catalog as updater  # noqa: E402
import build_i18n as I18N  # noqa: E402
import card_text  # noqa: E402
from build_plugin_pages import pitch_text, plain_text  # noqa: E402

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
CARD = re.compile(r'<a class="(?:plugin-card|vsx-card(?: atl-card)?)"[^>]*>.*?</a>', re.S)


DATE_SOURCES = (("data/catalog-data.json", "plugins", "firstPublished"),
                ("data/vscode-catalog-data.json", "extensions", "publishedDate"),
                ("data/atlassian-catalog-data.json", "apps", "publishedDate"))


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def rows(rel, key):
    return json.loads(read(rel))[key]


def cut_automatically(data_rows, spanish, hand_written):
    """Keys whose card would be a cut of the long description, in English or Spanish, instead of a written sentence."""
    found = []
    for key, pitch in data_rows:
        if key in hand_written:
            continue
        translation = spanish.get(key)
        texts = [pitch_text(pitch) or "", plain_text(translation["es"]) if translation else ""]
        if any(len(text) > card_text.CARD_MAX for text in texts):
            found.append(key)
    return found


class Balance(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack, self.errors = [], []

    def handle_starttag(self, tag, attrs):
        if tag not in VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if self.stack and self.stack[-1] == tag:
            self.stack.pop()
        else:
            self.errors.append("line %d: </%s>" % (self.getpos()[0], tag))


def unbalanced(text):
    parser = Balance()
    parser.feed(text)
    parser.close()
    return parser.errors + ["never closed: " + t for t in parser.stack]


class CardTextTest(unittest.TestCase):
    def test_a_short_text_is_left_alone(self):
        self.assertEqual(card_text.shorten("Short text."), "Short text.")
        self.assertEqual(card_text.shorten("x" * card_text.CARD_MAX), "x" * card_text.CARD_MAX)

    def test_a_long_text_is_cut_at_a_sentence_or_a_clause_and_never_with_an_ellipsis(self):
        sentence = "This first sentence is long enough to stand on its own in a card. " + "More detail follows here " * 6
        self.assertEqual(card_text.shorten(sentence), "This first sentence is long enough to stand on its own in a card.")
        clause = "Warns when a configuration value is outside of its documented range: " + "and more words " * 6
        self.assertEqual(card_text.shorten(clause), "Warns when a configuration value is outside of its documented range.")
        for text in ("word " * 60, "x" * 400, sentence, clause):
            cut = card_text.shorten(text)
            self.assertLessEqual(len(cut), card_text.CARD_MAX, cut)
            self.assertNotIn(chr(0x2026), cut)
            self.assertTrue(cut.endswith("."), cut)

    def test_empty_values(self):
        for value in (None, "", "   "):
            self.assertEqual(card_text.shorten(value), "")

    def test_only_real_dates_are_dates(self):
        self.assertEqual(card_text.iso_date("2026-09-03"), "2026-09-03")
        self.assertEqual(card_text.iso_date("2026-09-07T13:31:33.83Z"), "2026-09-07")
        for bad in (None, "", "2026-13-01", "2026-02-30", "03-09-2026", "2026-9-3", "2026-09-03x", 20260903):
            self.assertIsNone(card_text.iso_date(bad), bad)

    def test_every_hand_written_text_fits_in_both_languages_and_matches_its_long_description(self):
        sources = {"jetbrains:" + k: v.get("pitch")
                   for k, v in json.loads(read("pipeline/catalog_static_metadata.json"))["plugins"].items()}
        sources.update({"vscode:" + e["name"]: e.get("pitch")
                        for e in rows("data/vscode-catalog-data.json", "extensions")})
        for key, entry in card_text.table().items():
            for lang in ("en", "es"):
                text = entry[lang]
                self.assertLessEqual(len(text), card_text.CARD_MAX, "%s %s" % (key, lang))
                self.assertTrue(text.endswith("."), "%s %s" % (key, lang))
                for bad in (chr(0x2013), chr(0x2014), chr(0x2026)):
                    self.assertNotIn(bad, text, key)
            if key.startswith("jetbrains:"):   # the VS Code data is rewritten by the updater: not compared there
                self.assertEqual(entry["src"], card_text.source_hash(sources[key]),
                                 key + ": the long description changed, rewrite its card text")


class WholeSentenceTest(unittest.TestCase):
    def test_a_long_translation_without_a_written_text_is_found(self):
        spanish = {"a:x": {"es": "Palabra " * 20}, "a:y": {"es": "Corta."}}
        data_rows = [("a:x", "Short."), ("a:y", "Short."), ("a:z", "word " * 30)]
        self.assertEqual(cut_automatically(data_rows, spanish, {}), ["a:x", "a:z"])
        self.assertEqual(cut_automatically(data_rows, spanish, {"a:x": 1, "a:z": 1}), [])

    def test_no_card_of_the_catalog_is_an_automatic_cut(self):
        data_rows = []
        for platform, rel, key, name in (("jetbrains", "data/catalog-data.json", "plugins", "repo"),
                                         ("vscode", "data/vscode-catalog-data.json", "extensions", "name"),
                                         ("atlassian", "data/atlassian-catalog-data.json", "apps", "name")):
            data_rows += [("%s:%s" % (platform, r[name]), r.get("pitch")) for r in rows(rel, key)]
        spanish = json.loads(read("pipeline/i18n/plugin-pitches.es.json"))
        self.assertEqual(cut_automatically(data_rows, spanish, card_text.table()), [],
                         "write these card texts in pipeline/card_pitches.json")


class CatalogPagesTest(unittest.TestCase):
    PAGES = ("catalog/index.html", "es/catalogo/index.html")

    def test_no_tag_is_left_open_or_closed_twice(self):
        self.assertTrue(unbalanced("<div></div></div>"), "the checker must see an orphan </div>")
        self.assertTrue(unbalanced("<div><p></div>"), "the checker must see an unclosed <p>")
        for page in self.PAGES:
            self.assertEqual(unbalanced(read(page)), [], page)

    def test_every_card_with_a_known_date_carries_it(self):
        # A plugin not published yet, or a date lookup that failed, has no date in the data either. Counting those
        # (and not a fixed number) keeps a data refresh from turning this test red.
        unknown = sum(1 for rel, key, field in DATE_SOURCES for r in rows(rel, key) if not card_text.iso_date(r.get(field)))
        for page in self.PAGES:
            cards = CARD.findall(read(page))
            without = [c for c in cards if "data-firstpublished" not in c.split(">", 1)[0]]
            self.assertEqual(len(without), unknown, "%s: %s" % (page, [c[:90] for c in without][:5]))
            for card in cards:
                for value in re.findall(r'data-firstpublished="([^"]*)"', card):
                    self.assertEqual(card_text.iso_date(value), value, card[:90])

    def test_no_card_description_is_long_or_cut(self):
        for page in self.PAGES:
            for card in CARD.findall(read(page)):
                text = html.unescape(re.search(r'<p class="card-pitch">(.*?)</p>', card, re.S).group(1))
                self.assertLessEqual(len(text), card_text.CARD_MAX, "%s: %s" % (page, text))
                self.assertNotIn(chr(0x2026), text, page)

    def test_spanish_cards_have_spanish_niches_and_can_be_searched_by_them(self):
        niches = json.loads(read("pipeline/i18n/niches.es.json"))
        allowed = {html.unescape(v) for v in niches.values()}
        for card in CARD.findall(read("es/catalogo/index.html")):
            niche = html.unescape(re.search(r'<div class="card-niche">(.*?)</div>', card, re.S).group(1))
            self.assertIn(niche, allowed)
            search = re.search(r'data-search="([^"]*)"', card)
            if search:
                self.assertIn(niche.lower(), html.unescape(search.group(1)))

    def test_the_inactive_platforms_start_hidden_and_out_of_the_tab_order(self):
        for page in self.PAGES:
            text = read(page)
            for panel in ("vsxSection", "atlassianSection"):
                self.assertRegex(text, r'<section [^>]*id="%s"[^>]* hidden>' % panel, page)
                self.assertRegex(text, r'aria-controls="%s" aria-selected="false" tabindex="-1"' % panel, page)
            self.assertNotRegex(text, r'<section [^>]*id="jetbrains"[^>]* hidden', page)

    def test_each_platform_page_shows_its_own_panel(self):
        for page, panel in (("catalog/vscode/index.html", "vsxSection"), ("es/catalogo/vscode/index.html", "vsxSection"),
                            ("catalog/atlassian/index.html", "atlassianSection"),
                            ("es/catalogo/atlassian/index.html", "atlassianSection")):
            opening = re.search(r'<section [^>]*id="%s"[^>]*>' % panel, read(page)).group(0)
            self.assertNotIn(" hidden", opening, page)
            self.assertNotIn("tabpanel", opening, page)

    def test_head_and_icons(self):
        for page in self.PAGES:
            text = read(page)
            self.assertNotIn('http-equiv="X-Content-Type-Options"', text, page)
            self.assertIn("Atlassian", re.search(r'<meta name="description" content="([^"]*)"', text).group(1), page)
            icons = re.findall(r'<span class="dl-icon">(<svg[^>]*>)', text)
            self.assertTrue(icons, page)
            self.assertEqual([i for i in icons if 'aria-hidden="true"' not in i], [], page)

    def test_sortable_headers_hold_a_button_and_stay_column_headers(self):
        for page in self.PAGES:
            headers = re.findall(r"<th data-key=[^>]*>.*?</th>", read(page), re.S)
            self.assertEqual(len(headers), 7, page)
            for header in headers:
                self.assertIn('<button type="button" class="th-sort">', header)
                self.assertNotIn("role=", header)
                self.assertNotIn("tabindex", header)

    def test_the_spanish_organization_description_is_in_spanish(self):
        found = []
        for script in re.findall(r'<script type="application/ld\+json">(.*?)</script>', read("es/catalogo/index.html"), re.S):
            data = json.loads(script)
            found += [n["description"] for n in data.get("@graph", [data]) if n.get("@type") == "Organization"]
        self.assertTrue(found)
        for text in found:
            self.assertTrue(text.startswith("Gap Hunter Labs es mi "), text)


class SpanishBuildTest(unittest.TestCase):
    def test_an_unknown_niche_is_reported_as_missing(self):
        card = '<a class="plugin-card" href="/x" data-search="x"><div class="card-niche">Brand New</div></a>'
        missing = {}
        self.assertEqual(I18N.translate_card_niches(card, "/catalog/", missing, {"Diagrams": "Diagramas"}), card)
        self.assertTrue(any("Brand New" in key for key in missing))

    def test_a_known_niche_is_translated_and_added_to_the_search_text(self):
        card = '<a class="plugin-card" href="/x" data-search="x"><div class="card-niche">Diagrams</div></a>'
        out = I18N.translate_card_niches(card, "/catalog/", {}, {"Diagrams": "Diagramas"})
        self.assertIn('<div class="card-niche">Diagramas</div>', out)
        self.assertIn('data-search="x diagramas"', out)


class FirstReleaseDateTest(unittest.TestCase):
    STAMP = 1756857600000  # 2025-09-03T00:00:00Z

    def test_the_oldest_release_wins_across_pages(self):
        pages = [[{"cdate": str(self.STAMP + 10 ** 9)}] * 100, [{"cdate": str(self.STAMP)}]]
        self.assertEqual(updater.first_release_date(7, lambda url: pages.pop(0)), "2025-09-03")

    def test_bad_answers_give_no_date(self):
        def broken(url):
            raise OSError("network down")
        for fetch in (broken, lambda url: [], lambda url: {"error": 1}, lambda url: [{"cdate": "soon"}, None]):
            self.assertIsNone(updater.first_release_date(7, fetch))

    def test_previous_dates_survive_a_missing_or_broken_file(self):
        self.assertEqual(updater.previous_dates(str(ROOT / "data" / "no-such-file.json")), {})
        self.assertEqual(updater.previous_dates(str(ROOT / "README.md")), {})
        self.assertIn("mermaid-companion", updater.previous_dates())


if __name__ == "__main__":
    unittest.main()
