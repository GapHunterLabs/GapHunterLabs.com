"""Tests for pipeline/platform_pages.py (/catalog/vscode/ and /catalog/atlassian/) and for the links that point at them.

    python -m unittest discover -s pipeline/tests -v
"""
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import platform_pages as P  # noqa: E402
from build_chrome import ES_PATHS, alternates_html, lang_switch_html  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
S = P.SITE
CATALOG = (ROOT / "catalog" / "index.html").read_text(encoding="utf-8")
DATA = {
    "vscode": json.loads((ROOT / "data" / "vscode-catalog-data.json").read_text(encoding="utf-8"))["extensions"],
    "atlassian": json.loads((ROOT / "data" / "atlassian-catalog-data.json").read_text(encoding="utf-8"))["apps"],
}


def derive(key, html=CATALOG, items=None):
    return P.derive(html, key, DATA[key] if items is None else items, alternates_html, lang_switch_html)


def jsonld(html):
    return json.loads(re.search(r'<script type="application/ld\+json" id="catalog-jsonld">(.*?)</script>', html, re.S).group(1))


class DeriveTest(unittest.TestCase):
    def test_head_is_the_platform_page(self):
        for key, cfg in P.PLATFORMS.items():
            with self.subTest(key=key):
                h = derive(key)
                url = S + cfg["path"]
                self.assertEqual(re.findall(r'<link rel="canonical" href="([^"]+)">', h), [url])
                self.assertIn('<meta property="og:url" content="%s">' % url, h)
                self.assertIn('<link rel="alternate" hreflang="en" href="%s">' % url, h)
                self.assertIn('<link rel="alternate" hreflang="es" href="%s%s">' % (S, cfg["es_path"]), h)
                self.assertIn('<link rel="alternate" hreflang="x-default" href="%s">' % url, h)
                self.assertEqual(len(re.findall(r"<title>", h)), 1)
                self.assertNotEqual(re.search(r"<title>([^<]*)", h).group(1), re.search(r"<title>([^<]*)", CATALOG).group(1))

    def test_only_its_own_panel_and_scripts_remain(self):
        for key, cfg in P.PLATFORMS.items():
            with self.subTest(key=key):
                h = derive(key)
                panels = re.findall(r'<section class="platform-panel[^"]*" id="([^"]+)"', h)
                self.assertEqual(panels, [cfg["panel"]])
                self.assertNotIn('class="plugin-card"', h)  # the JetBrains grid is gone
                self.assertNotIn("catalog-services", h)
                self.assertNotIn("catalog-about", h)
                scripts = [s for s in re.findall(r'<script src="/js/([a-z-]+\.js)', h)
                           if s.startswith(("catalog", "vscode-catalog", "atlassian-catalog"))]
                self.assertEqual(scripts, list(cfg["scripts"]))

    def test_switcher_is_a_nav_of_links_with_this_page_current(self):
        for key in P.PLATFORMS:
            with self.subTest(key=key):
                h = derive(key)
                self.assertNotIn('role="tablist"', h)
                self.assertNotIn('role="tab"', h)
                self.assertNotIn("aria-selected", h)
                links = re.findall(r'<a class="platform-tab" href="([^"]+)" data-platform="([a-z]+)"( aria-current="page")?>', h)
                self.assertEqual([(href, name) for href, name, _ in links], [(v, k) for k, v in P.TAB_PATHS.items()])
                self.assertEqual([name for _, name, cur in links if cur], [key])

    def test_json_ld_lists_this_platform_only(self):
        for key, cfg in P.PLATFORMS.items():
            with self.subTest(key=key):
                ld = jsonld(derive(key))
                self.assertEqual(ld["@type"], "CollectionPage")
                self.assertEqual(ld["url"], S + cfg["path"])
                named = [x for x in DATA[key] if x.get("name")]
                self.assertEqual(ld["mainEntity"]["numberOfItems"], len(named))
                self.assertEqual([i["url"] for i in ld["mainEntity"]["itemListElement"]],
                                 ["%s/catalog/%s/%s/" % (S, cfg["folder"], x["name"]) for x in named])
                self.assertEqual([i["item"] for i in ld["breadcrumb"]["itemListElement"]],
                                 [S + "/", S + "/catalog/", S + cfg["path"]])

    def test_items_without_a_name_are_skipped_and_an_empty_list_is_valid(self):
        ld = jsonld(derive("vscode", items=[{"name": ""}, {"displayName": "x"}, {"name": "a", "displayName": "A"},
                                            {"name": "b"}]))
        elements = ld["mainEntity"]["itemListElement"]
        self.assertEqual([i["name"] for i in elements], ["A", "b"])  # displayName, else the name
        self.assertEqual([i["position"] for i in elements], [1, 2])  # no gaps where an item was skipped
        self.assertEqual(ld["mainEntity"]["numberOfItems"], 2)
        self.assertEqual(jsonld(derive("atlassian", items=[]))["mainEntity"]["numberOfItems"], 0)

    def test_no_platform_query_survives(self):
        for key in P.PLATFORMS:
            with self.subTest(key=key):
                self.assertNotIn("?platform=", derive(key))

    def test_unknown_platform_fails(self):
        for key in ("jetbrains", "", "VSCODE", "vscode/"):
            with self.subTest(key=key), self.assertRaises(P.PlatformPageError):
                P.derive(CATALOG, key, [], alternates_html, lang_switch_html)


class BrokenSourceTest(unittest.TestCase):
    """Every part of the source page the derivation relies on must be there exactly once, or the build stops."""

    CASES = {
        "canonical missing": (r'<link rel="canonical" href="[^"]*">', ""),
        "canonical twice": (r'(<link rel="canonical" href="[^"]*">)', r"\1\1"),
        "title missing": (r"<title>[^<]*</title>", ""),
        "description missing": (r'<meta name="description" content="[^"]*">', ""),
        "og:url missing": (r'<meta property="og:url" content="[^"]*">', ""),
        "hreflang block missing": (r"<!-- HREFLANG:START -->", ""),
        "language switch missing": (r"<!-- LANG:START -->", ""),
        "hero copy changed": (r'<p class="eyebrow">', '<p class="kicker">'),
        "tab list missing": (r'<div class="platform-tabs" role="tablist" aria-label="Platform">', "<div>"),
        "a tab missing": (r'<a class="platform-tab"[^>]*data-platform="atlassian"[^>]*>', "<a>"),
        "unknown tab": (r'data-platform="atlassian"', 'data-platform="eclipse"'),
        "VS Code panel missing": (r'<section class="platform-panel vsx-section" id="vsxSection"', "<section"),
        "about section missing": (r'<section class="catalog-about"', "<section"),
        "VS Code script missing": (r'<script src="/js/catalog-vsx\.js[^"]*"[^>]*></script>', ""),
        "catalog JSON-LD missing": (r'id="catalog-jsonld"', 'id="other"'),
    }

    def test_each_missing_part_stops_the_build(self):
        for label, (pattern, repl) in self.CASES.items():
            broken, n = re.subn(pattern, repl, CATALOG, count=1)
            self.assertEqual(n, 1, "the case %r no longer matches the catalog page" % label)
            with self.subTest(case=label), self.assertRaises(P.PlatformPageError):
                P.derive(broken, "vscode", DATA["vscode"], alternates_html, lang_switch_html)

    def test_a_panel_hidden_on_the_catalog_is_shown_on_its_own_page(self):
        self.assertRegex(CATALOG, r'id="vsxSection" role="tabpanel" aria-labelledby="tab-vscode" hidden>')
        page = P.derive(CATALOG, "vscode", DATA["vscode"], alternates_html, lang_switch_html)
        opening = re.search(r'<section [^>]*id="vsxSection"[^>]*>', page).group(0)
        for attribute in (" hidden", "tabpanel", "aria-labelledby"):
            self.assertNotIn(attribute, opening)

    def test_sections_out_of_order_fail(self):
        about = re.search(r'\n\s*<section class="catalog-about".*?</section>', CATALOG, re.S).group(0)
        moved = CATALOG.replace(about, "", 1).replace('\n  <section class="platform-panel"', about + '\n  <section class="platform-panel"', 1)
        self.assertNotEqual(moved, CATALOG)
        with self.assertRaises(P.PlatformPageError):
            P.derive(moved, "vscode", DATA["vscode"], alternates_html, lang_switch_html)


class SiteTest(unittest.TestCase):
    def test_built_pages_match_a_fresh_derivation(self):
        # the committed pages are what build_catalog_grid.py writes from the committed catalog page, before the
        # ?v= hashes; compare without them
        strip = lambda h: re.sub(r"\?v=[0-9a-f]+", "", h)
        for key, cfg in P.PLATFORMS.items():
            with self.subTest(key=key):
                built = (ROOT / cfg["path"].strip("/") / "index.html").read_text(encoding="utf-8")
                self.assertEqual(strip(built), strip(derive(key)))

    def test_both_languages_are_paired_and_in_the_sitemap(self):
        sitemap = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
        for key, cfg in P.PLATFORMS.items():
            with self.subTest(key=key):
                self.assertEqual(ES_PATHS.get(cfg["path"]), cfg["es_path"])
                for path in (cfg["path"], cfg["es_path"]):
                    self.assertIn("<loc>%s%s</loc>" % (S, path), sitemap)
                    self.assertTrue((ROOT / path.strip("/") / "index.html").exists(), path)
                es = (ROOT / cfg["es_path"].strip("/") / "index.html").read_text(encoding="utf-8")
                self.assertIn('<html lang="es"', es)
                self.assertIn('<link rel="canonical" href="%s%s">' % (S, cfg["es_path"]), es)
                self.assertEqual(jsonld(es)["inLanguage"], "es")
                self.assertTrue(all(i["url"].startswith(S + "/es/catalogo/") for i in jsonld(es)["mainEntity"]["itemListElement"]))

    def test_no_page_links_to_a_platform_query(self):
        offenders = []
        for f in ROOT.rglob("*.html"):
            rel = f.relative_to(ROOT).as_posix()
            if rel.startswith(("pipeline/", "_review/", "a11y/", "node_modules/")) or "/node_modules/" in rel:
                continue
            text = f.read_text(encoding="utf-8", errors="replace")
            if re.search(r'(?:href="|"item":\s*")[^"]*\?platform=', text):
                offenders.append(rel)
        self.assertEqual(offenders, [])

    def test_catalog_tabs_point_at_the_platform_pages(self):
        for tab, path in (("jetbrains", "/catalog/"), ("vscode", "/catalog/vscode/"), ("atlassian", "/catalog/atlassian/")):
            with self.subTest(tab=tab):
                self.assertRegex(CATALOG, r'<a class="platform-tab" role="tab" id="tab-%s" href="%s"' % (tab, re.escape(path)))


PLUGINS = json.loads((ROOT / "data" / "catalog-data.json").read_text(encoding="utf-8"))["plugins"]
PAID_REPOS = sorted(p["repo"] for p in PLUGINS if p.get("pricing") in ("PAID", "FREEMIUM"))


def derive_paid(html=CATALOG, plugins=None):
    return P.derive_paid(html, PLUGINS if plugins is None else plugins, alternates_html, lang_switch_html)


def card_repos(html):
    return re.findall(r'<a class="plugin-card" href="/catalog/[^"]*" data-repo="([^"]+)"', html)


class PaidPageTest(unittest.TestCase):
    """/catalog/paid/ (2026-12-09): the paid and freemium JetBrains plugins, so no link has to use ?pricing=paid."""

    def test_head_is_the_paid_page(self):
        h = derive_paid()
        url = S + P.PAID["path"]
        self.assertEqual(re.findall(r'<link rel="canonical" href="([^"]+)">', h), [url])
        self.assertIn('<link rel="alternate" hreflang="es" href="%s%s">' % (S, P.PAID["es_path"]), h)
        self.assertIn("<title>Paid and Pro JetBrains Plugins | Gap Hunter Labs</title>", h)

    def test_cards_are_exactly_the_paid_and_freemium_plugins_in_catalog_order(self):
        h = derive_paid()
        repos = card_repos(h)
        self.assertEqual(sorted(repos), PAID_REPOS)
        self.assertEqual(repos, [r for r in card_repos(CATALOG) if r in PAID_REPOS])
        self.assertNotIn('data-pricing="FREE"', h)
        self.assertIn('<h2 id="paidTitle">%d plugins with a paid or Pro tier</h2>' % len(PAID_REPOS), h)

    def test_nothing_that_filters_the_whole_catalog_is_left(self):
        h = derive_paid()
        for gone in ('class="platform-panel', "catalog-explore", 'id="pricingFilter"', 'id="searchInput"',
                     "catalog-about", "/js/catalog", "/js/vscode-catalog", "/js/atlassian-catalog"):
            with self.subTest(gone=gone):
                self.assertNotIn(gone, h)
        self.assertIn("catalog-services", h)            # team licenses stay: they are about these plugins
        self.assertNotIn(P.PAID_BUTTON, h)             # but not the button to this same page

    def test_switcher_has_no_current_platform(self):
        h = derive_paid()
        self.assertIn('<nav class="platform-tabs" aria-label="Platform">', h)
        self.assertNotIn('aria-current="page"', re.search(r'<nav class="platform-tabs".*?</nav>', h, re.S).group(0))

    def test_json_ld_lists_the_paid_plugins(self):
        ld = jsonld(derive_paid())
        self.assertEqual(ld["url"], S + P.PAID["path"])
        self.assertEqual(ld["mainEntity"]["numberOfItems"], len(PAID_REPOS))
        self.assertEqual(sorted(i["url"] for i in ld["mainEntity"]["itemListElement"]),
                         sorted("%s/catalog/%s/" % (S, r) for r in PAID_REPOS))
        self.assertEqual([i["item"] for i in ld["breadcrumb"]["itemListElement"]],
                         [S + "/", S + "/catalog/", S + P.PAID["path"]])

    def test_no_query_url_survives(self):
        h = derive_paid()
        self.assertNotIn("?pricing=", h)
        self.assertNotIn("?platform=", h)

    def test_one_plugin_is_singular(self):
        one = [dict(p, pricing="FREE") if p["repo"] != PAID_REPOS[0] else p for p in PLUGINS]
        html = CATALOG
        for r in PAID_REPOS[1:]:     # the catalog page agrees with the data: only the first card stays paid
            html = re.sub(r'(data-repo="%s"[^>]*data-pricing=")(?:PAID|FREEMIUM)"' % re.escape(r), r'\1FREE"', html, count=1)
        self.assertIn('<h2 id="paidTitle">1 plugin with a paid or Pro tier</h2>', derive_paid(html, one))

    def test_cards_and_data_that_disagree_stop_the_build(self):
        extra = PLUGINS + [{"repo": "not-on-the-page-companion", "pricing": "PAID", "name": "X"}]
        no_paid = [dict(p, pricing="FREE") for p in PLUGINS]
        dropped = re.sub(r'<a class="plugin-card" href="/catalog/%s/".*?</a>' % re.escape(PAID_REPOS[0]), "", CATALOG,
                         count=1, flags=re.S)
        demoted = re.sub(r'(data-repo="%s"[^>]*data-pricing=")(?:PAID|FREEMIUM)"' % re.escape(PAID_REPOS[0]),
                         r'\1FREE"', CATALOG, count=1)
        self.assertNotEqual(dropped, CATALOG)
        self.assertNotEqual(demoted, CATALOG)
        for label, html, plugins in (("a paid plugin missing from the data", CATALOG, extra),
                                     ("no paid plugin at all", CATALOG, no_paid),
                                     ("a paid card missing from the page", dropped, None),
                                     ("a paid card marked free on the page", demoted, None)):
            with self.subTest(case=label), self.assertRaises(P.PlatformPageError):
                derive_paid(html, plugins)

    def test_no_paid_plugin_on_the_page_nor_in_the_data_stops_the_build(self):
        # both sides agree on zero: only the "no paid plugin" guard stops an empty page
        html = re.sub(r'data-pricing="(?:PAID|FREEMIUM)"', 'data-pricing="FREE"', CATALOG)
        self.assertNotIn('data-pricing="PAID"', html)
        with self.assertRaisesRegex(P.PlatformPageError, "no paid or freemium plugin"):
            derive_paid(html, [dict(p, pricing="FREE") for p in PLUGINS])

    def test_missing_parts_of_the_source_stop_the_build(self):
        for label, (pattern, repl) in (
                ("the catalog's paid button", (re.escape(P.PAID_BUTTON), "")),
                ("the services section", (r'<section class="catalog-services"', "<section")),
                ("the about section", (r'<section class="catalog-about"', "<section")),
                ("the JetBrains panel", (r'<section class="platform-panel" id="jetbrains"', "<section")),
                ("the canonical", (r'<link rel="canonical" href="[^"]*">', ""))):
            broken, n = re.subn(pattern, repl, CATALOG, count=1)
            self.assertEqual(n, 1, label)
            with self.subTest(case=label), self.assertRaises(P.PlatformPageError):
                derive_paid(broken)

    def test_built_pages_match_and_both_languages_are_paired(self):
        strip = lambda h: re.sub(r"\?v=[0-9a-f]+", "", h)
        built = (ROOT / "catalog" / "paid" / "index.html").read_text(encoding="utf-8")
        self.assertEqual(strip(built), strip(derive_paid()))
        self.assertEqual(ES_PATHS.get(P.PAID["path"]), P.PAID["es_path"])
        sitemap = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
        for path in (P.PAID["path"], P.PAID["es_path"]):
            self.assertIn("<loc>%s%s</loc>" % (S, path), sitemap)
        es = (ROOT / P.PAID["es_path"].strip("/") / "index.html").read_text(encoding="utf-8")
        self.assertIn('<link rel="canonical" href="%s%s">' % (S, P.PAID["es_path"]), es)
        self.assertEqual(sorted(card_repos(es.replace('href="/es/catalogo/', 'href="/catalog/'))), PAID_REPOS)

    def test_no_page_links_to_a_pricing_query(self):
        offenders = []
        for f in ROOT.rglob("*.html"):
            rel = f.relative_to(ROOT).as_posix()
            if rel.startswith(("pipeline/", "_review/", "a11y/", "node_modules/")) or "/node_modules/" in rel:
                continue
            if re.search(r'(?:href="|"item":\s*")[^"]*\?pricing=', f.read_text(encoding="utf-8", errors="replace")):
                offenders.append(rel)
        self.assertEqual(offenders, [])


class BreadcrumbCheckTest(unittest.TestCase):
    """_review/verify_seo.py's site-wide breadcrumb check: the gap that let /catalog/?platform=vscode through."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / "_review"))
        import verify_seo  # noqa: WPS433
        cls.V = verify_seo

    def page(self, *items, graph=True):
        crumbs = {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i, "name": "n%d" % i, **({} if it is None else {"item": it})}
            for i, it in enumerate(items, 1)]}
        data = {"@context": "https://schema.org", "@graph": [{"@type": "WebPage"}, crumbs]} if graph else crumbs
        return '<script type="application/ld+json">%s</script>' % json.dumps(data)

    def problems(self, *items, **kw):
        return self.V.breadcrumb_problems("x.html", self.page(*items, **kw))

    def test_valid_breadcrumbs_pass(self):
        self.assertEqual(self.problems(S + "/", S + "/catalog/", S + "/catalog/vscode/", None), [])
        self.assertEqual(self.problems(S + "/es/", S + "/es/catalogo/vscode/", graph=False), [])

    def test_the_original_bug_is_caught(self):
        self.assertEqual(len(self.problems(S + "/", S + "/catalog/", S + "/catalog/?platform=vscode", None)), 1)

    def test_each_kind_of_bad_item_is_caught(self):
        for item in (S + "/catalog/#vsx", "https://example.com/catalog/", "http://gaphunterlabs.com/catalog/",
                     S + "/catalog", S + "/catalog/does-not-exist-2026/", S + "/catalog.html", 42, ""):
            with self.subTest(item=item):
                self.assertEqual(len(self.problems(item)), 1, item)

    def test_nested_breadcrumb_and_odd_json_do_not_crash(self):
        nested = '<script type="application/ld+json">%s</script>' % json.dumps(
            {"@type": "CollectionPage", "breadcrumb": {"@type": "BreadcrumbList", "itemListElement": [
                {"item": S + "/?platform=x"}]}})
        self.assertEqual(len(self.V.breadcrumb_problems("x.html", nested)), 1)
        for raw in ("{not json", "[]", "1", '"x"', "null", '[{"@type": "BreadcrumbList"}]'):
            with self.subTest(raw=raw):
                self.assertEqual(self.V.breadcrumb_problems("x.html", '<script type="application/ld+json">%s</script>' % raw), [])


if __name__ == "__main__":
    unittest.main()
