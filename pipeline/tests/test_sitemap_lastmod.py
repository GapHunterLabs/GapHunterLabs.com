"""Tests for pipeline/sitemap_lastmod.py: the <lastmod> of a URL moves with its visible text and nothing else.

    python -m unittest discover -s pipeline/tests -v
"""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import regenerate as R  # noqa: E402
import sitemap_lastmod as L  # noqa: E402

ROOT = L.ROOT
S = L.SITE
OLD, TODAY = "2026-10-01", "2026-12-06"


def page(main="<p>Text</p>", title="Title", desc="Description", head_extra="", body_extra=""):
    return ('<!DOCTYPE html><html><head><title>%s</title><meta name="description" content="%s">%s</head>'
            '<body><header>Nav</header><main class="wrap">%s</main>%s<footer>Footer 2026</footer></body></html>'
            % (title, desc, head_extra, main, body_extra))


def sitemap(*locs):
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "".join("  <url>\n    <loc>%s</loc>\n    <lastmod>%s</lastmod>\n  </url>\n" % (l, OLD) for l in locs)
            + "</urlset>\n")


def run(pages, store, today=TODAY):
    """pages: {loc: html}; store: {loc: html of the stored version} -> {loc: new lastmod}."""
    stored = {loc: {"fingerprint": L.fingerprint(h, loc), "lastmod": OLD} for loc, h in store.items()}
    entries = [(loc, OLD) for loc in pages]
    new_entries, new_store = L.decide(entries, stored, today, lambda loc: pages[loc])
    return dict(new_entries), new_store


class FingerprintTest(unittest.TestCase):
    def assertSameDate(self, before, after):
        dates, _ = run({S + "/a/": after}, {S + "/a/": before})
        self.assertEqual(dates[S + "/a/"], OLD)

    def assertMoved(self, before, after):
        dates, _ = run({S + "/a/": after}, {S + "/a/": before})
        self.assertEqual(dates[S + "/a/"], TODAY)

    def test_identical_page_keeps_its_date(self):
        self.assertSameDate(page(), page())

    def test_asset_hash_and_attributes_do_not_count(self):
        self.assertSameDate(page('<p><a href="/x/?v=aaaa1111" class="a">Text</a></p>'),
                            page('<p><a href="/y/?v=bbbb2222" class="b" data-x="1">Text</a></p>'))

    def test_live_metrics_dates_and_versions_do_not_count(self):
        self.assertSameDate(page("<p>1,234 downloads. Data as of 2026-11-30. Version 0.5.1</p>"),
                            page("<p>98,765 downloads. Data as of 2026-12-06. Version 12.0.10</p>"))

    def test_a_count_that_crosses_a_thousand_does_not_count(self):
        # found by simulating the daily data refresh: 285 -> 12,630 moved 76 pages before the separators were folded in
        for before, after in (("285", "12,630"), ("285", "12.630"), ("999", "1,000,000"), ("7", "12\u00a0630"),
                              ("7", "12\u202f630"), ("0.5", "12.0.10")):
            with self.subTest(before=before, after=after):
                self.assertSameDate(page("<p>%s downloads</p>" % before), page("<p>%s downloads</p>" % after))

    def test_reordered_cards_do_not_count(self):
        # found by simulating the daily data refresh: the related plugins are sorted by downloads
        a = '<a class="rel-card" href="/catalog/a/">Alpha 12 downloads</a>'
        b = '<a class="rel-card" href="/catalog/b/">Beta 9 downloads</a>'
        for cls in ("rel-card", "plugin-card", "vsx-card atl-card"):
            with self.subTest(cls=cls):
                x, y = a.replace("rel-card", cls), b.replace("rel-card", cls)
                self.assertSameDate(page("<h2>Related</h2>%s%s<p>End</p>" % (x, y)),
                                    page("<h2>Related</h2>%s%s<p>End</p>" % (y, x)))

    def test_a_card_added_removed_or_edited_counts(self):
        a = '<a class="plugin-card" href="/catalog/a/">Alpha</a>'
        b = '<a class="plugin-card" href="/catalog/b/">Beta</a>'
        self.assertMoved(page(a), page(a + b))
        self.assertMoved(page(a + b), page(a))
        self.assertMoved(page(a + b), page(a + b.replace("Beta", "Beta, renamed")))

    def test_related_cards_are_not_this_page_content(self):
        # the top few other plugins by downloads: which ones show up follows the counts
        a = '<a class="rel-card" href="/catalog/a/">Alpha</a>'
        b = '<a class="rel-card" href="/catalog/b/">Beta</a>'
        self.assertSameDate(page("<p>Own text</p>" + a), page("<p>Own text</p>" + b))
        self.assertSameDate(page("<p>Own text</p>" + a), page("<p>Own text</p>" + a + b))

    def test_singular_and_plural_of_a_count_are_the_same(self):
        for one, many in (("1 install", "3 installs"), ("1 download", "1,200 downloads"), ("1 extension", "33 extensions"),
                          ("1 app", "2 apps"), ("1 plugin", "147 plugins"), ("1 instalación", "3 instalaciones"),
                          ("1 descarga", "1.200 descargas"), ("1 extensión", "33 extensiones"), ("1 Install", "3 INSTALLS")):
            with self.subTest(one=one):
                self.assertSameDate(page("<p>%s</p>" % one), page("<p>%s</p>" % many))

    def test_count_nouns_only_after_a_number(self):
        self.assertMoved(page("<p>1 plugin</p>"), page("<p>1 app</p>"))
        self.assertMoved(page("<p>See the plugin</p>"), page("<p>See the plugins</p>"))
        self.assertMoved(page("<p>3 appsettings</p>"), page("<p>3 app</p>"))

    def test_a_card_inside_a_template_or_script_is_not_content(self):
        card = '<a class="plugin-card" href="/catalog/x/">Ghost card</a>'
        self.assertSameDate(page("<p>T</p>"), page("<p>T</p><template>%s</template>" % card))
        self.assertSameDate(page("<p>T</p>"), page("<p>T</p><script>var t = '%s';</script>" % card))

    def test_reordered_plain_text_still_counts(self):
        self.assertMoved(page("<p>first</p><p>second</p>"), page("<p>second</p><p>first</p>"))

    def test_text_moving_into_or_out_of_a_card_counts(self):
        self.assertMoved(page('<p>Alpha</p><a class="rel-card" href="/x/">Beta</a>'),
                         page('<p>Beta</p><a class="rel-card" href="/x/">Alpha</a>'))

    def test_separators_outside_a_number_still_count(self):
        self.assertMoved(page("<p>a, b</p>"), page("<p>a. b</p>"))
        self.assertMoved(page("<p>3 apps</p>"), page("<p>3, apps</p>"))

    def test_scripts_styles_svg_templates_and_comments_do_not_count(self):
        self.assertSameDate(page("<p>Text</p><script>var a=1</script><style>p{}</style><svg><text>A</text></svg>"),
                            page("<p>Text</p><script>var a=2</script><style>a{}</style><svg><text>B</text></svg>"
                                 "<!-- note --><template><b>x</b></template>"))

    def test_json_ld_outside_main_does_not_count(self):
        self.assertSameDate(page(head_extra='<script type="application/ld+json">{"n":1}</script>'),
                            page(head_extra='<script type="application/ld+json">{"n":"changed"}</script>'))

    def test_header_and_footer_do_not_count(self):
        self.assertSameDate(page(body_extra="<aside>A</aside>"), page(body_extra="<aside>B</aside>"))

    def test_entities_and_whitespace_are_normalized(self):
        self.assertSameDate(page("<p>Tom &amp; Jerry</p>"), page("<p>Tom   &#38;\n Jerry</p>"))

    def test_changed_text_moves_the_date(self):
        self.assertMoved(page("<p>Text</p>"), page("<p>Text, now longer</p>"))

    def test_changed_title_moves_the_date(self):
        self.assertMoved(page(title="Old"), page(title="New"))

    def test_changed_description_moves_the_date(self):
        self.assertMoved(page(desc="Old"), page(desc="New"))

    def test_shortest_text_change_moves_the_date(self):
        # one letter, at the boundary of what the normalization keeps
        self.assertMoved(page("<p>a</p>"), page("<p>b</p>"))

    def test_a_number_that_appears_or_disappears_moves_the_date(self):
        # "#" replaces a run of digits, it does not erase it: a number added to a sentence is a text change
        self.assertMoved(page("<p>plugins</p>"), page("<p>3 plugins</p>"))

    def test_a_tag_between_words_still_separates_them(self):
        self.assertMoved(page("<p>ab</p>"), page("<p>a</p><p>b</p>"))


class DecideTest(unittest.TestCase):
    def test_new_url_gets_today(self):
        dates, store = run({S + "/new/": page()}, {})
        self.assertEqual(dates[S + "/new/"], TODAY)
        self.assertEqual(store[S + "/new/"]["lastmod"], TODAY)

    def test_removed_url_leaves_the_store(self):
        _, store = run({S + "/a/": page()}, {S + "/a/": page(), S + "/gone/": page()})
        self.assertEqual(sorted(store), [S + "/a/"])

    def test_page_without_main_names_the_url(self):
        with self.assertRaises(L.LastmodError) as cm:
            run({S + "/a/": "<html><title>x</title><body>no main</body></html>"}, {})
        self.assertIn(S + "/a/", str(cm.exception))

    def test_empty_page_fails(self):
        with self.assertRaises(L.LastmodError):
            run({S + "/a/": ""}, {})

    def test_malformed_today_fails(self):
        for bad in ("", "06-12-2026", "2026-12-6", "today", None):
            with self.subTest(today=bad), self.assertRaises((L.LastmodError, TypeError)):
                run({S + "/a/": page()}, {}, today=bad)

    def test_round_trip_through_the_store_file_changes_nothing(self):
        pages = {S + "/a/": page("<p>A</p>"), S + "/b/": page("<p>B</p>")}
        entries = [(loc, OLD) for loc in pages]
        first, store = L.decide(entries, {}, TODAY, lambda loc: pages[loc])
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "store.json"
            f.write_text(L.store_text(store), encoding="utf-8")
            second, store2 = L.decide(first, L.read_store(f), "2027-01-01", lambda loc: pages[loc])
        self.assertEqual(second, first)
        self.assertEqual(store2, store)


class StoreTest(unittest.TestCase):
    def read(self, text):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "page_lastmod.json"
            if text is not None:
                f.write_text(text, encoding="utf-8")
            return L.read_store(f)

    def test_missing_store_fails_and_points_to_seed(self):
        with self.assertRaises(L.LastmodError) as cm:
            self.read(None)
        self.assertIn("--seed", str(cm.exception))

    def test_empty_and_blank_store_fail(self):
        for text in ("", "  \n"):
            with self.subTest(text=text), self.assertRaises(L.LastmodError):
                self.read(text)

    def test_corrupt_store_fails(self):
        for text in ("{", "not json", '{"a": }'):
            with self.subTest(text=text), self.assertRaises(L.LastmodError):
                self.read(text)

    def test_store_of_the_wrong_type_fails(self):
        for text in ("[]", '"x"', "1", "null"):
            with self.subTest(text=text), self.assertRaises(L.LastmodError):
                self.read(text)

    def test_bad_records_name_the_url(self):
        for rec in ('"x"', "{}", '{"fingerprint": "f"}', '{"lastmod": "2026-12-06"}',
                    '{"fingerprint": 1, "lastmod": "2026-12-06"}', '{"fingerprint": "f", "lastmod": "yesterday"}'):
            with self.subTest(rec=rec), self.assertRaises(L.LastmodError) as cm:
                self.read('{"%s/a/": %s}' % (S, rec))
            self.assertIn(S + "/a/", str(cm.exception))

    def test_empty_object_is_a_valid_store(self):
        self.assertEqual(self.read("{}"), {})


class SitemapTest(unittest.TestCase):
    def test_only_the_dates_change_and_the_order_stays(self):
        text = sitemap(S + "/", S + "/b/", S + "/a/")
        out = L.write_sitemap_text(text, [(S + "/", "2026-12-01"), (S + "/b/", "2026-12-02"), (S + "/a/", "2026-12-03")])
        self.assertEqual(re.findall(r"<loc>([^<]+)</loc>", out), [S + "/", S + "/b/", S + "/a/"])
        self.assertEqual(re.findall(r"<lastmod>([^<]+)</lastmod>", out), ["2026-12-01", "2026-12-02", "2026-12-03"])
        self.assertEqual(re.sub(r"<lastmod>[^<]+</lastmod>", "", out), re.sub(r"<lastmod>[^<]+</lastmod>", "", text))

    def test_empty_sitemap_fails(self):
        with self.assertRaises(L.LastmodError):
            L.read_sitemap(sitemap())

    def test_url_without_lastmod_fails(self):
        text = sitemap(S + "/a/").replace("</urlset>", "  <url>\n    <loc>%s/b/</loc>\n  </url>\n</urlset>" % S)
        with self.assertRaises(L.LastmodError):
            L.read_sitemap(text)

    def test_repeated_loc_fails(self):
        with self.assertRaises(L.LastmodError):
            L.read_sitemap(sitemap(S + "/a/", S + "/a/"))

    def test_loc_must_be_a_clean_url_of_this_site(self):
        for loc in ("https://example.com/a/", "http://gaphunterlabs.com/a/", S + "/a", S + "/a/?x=1", S + "/a/#top",
                    S + "/a.html", S):
            with self.subTest(loc=loc), self.assertRaises(L.LastmodError):
                L.file_for(loc)

    def test_loc_maps_to_its_index_file(self):
        self.assertEqual(L.file_for(S + "/", Path("R")), Path("R") / "index.html")
        self.assertEqual(L.file_for(S + "/es/catalogo/vscode/", Path("R")),
                         Path("R") / "es" / "catalogo" / "vscode" / "index.html")

    def test_loc_without_built_page_names_it(self):
        with self.assertRaises(L.LastmodError) as cm:
            L.built_page(S + "/this-page-does-not-exist-2026/")
        self.assertIn("this-page-does-not-exist-2026", str(cm.exception))


class SiteTest(unittest.TestCase):
    def test_the_committed_sitemap_and_store_agree(self):
        text = L.SITEMAP.read_text(encoding="utf-8")
        entries = L.read_sitemap(text)
        store = L.read_store()
        self.assertEqual(sorted(loc for loc, _ in entries), sorted(store))
        for loc, lastmod in entries:
            self.assertEqual(lastmod, store[loc]["lastmod"], loc)

    def test_it_runs_after_every_sitemap_writer_and_before_the_asset_hashes(self):
        order = [s[0] for s in R.STEPS]
        i = order.index("sitemap_lastmod.py")
        for writer in ("build_plugin_pages.py", "build_i18n.py", "build_search_index.py"):
            self.assertLess(order.index(writer), i, writer)
        self.assertEqual(order[-1], "version_assets.py")

    def test_the_catalog_workflow_commits_the_store(self):
        wf = (ROOT / ".github" / "workflows" / "update-catalog.yml").read_text(encoding="utf-8")
        self.assertIn("_review/page_lastmod.json", wf)


if __name__ == "__main__":
    unittest.main()
