"""Structured data and prefetch rules of both homes, and the duplicates the critical CSS must not carry.

    python -m unittest discover -s pipeline/tests -v
"""
import json
import re
import sys
import unittest
from pathlib import Path

PIPELINE = Path(__file__).resolve().parents[1]
ROOT = PIPELINE.parent
sys.path.insert(0, str(PIPELINE))
import build_i18n as I  # noqa: E402
import services_data as S  # noqa: E402

SITE = "https://gaphunterlabs.com"
SERVICES = S.load()["services"]


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def nodes(path):
    out = {}
    for m in I.LD_SCRIPT_RE.finditer(read(path)):
        data = json.loads(m.group(2))
        for node in data.get("@graph", [data]):
            out[node["@type"]] = node
    return out


def prefetch(path):
    rules = json.loads(I.SPECULATION_RE.search(read(path)).group(2))
    return [r["where"]["href_matches"] for r in rules["prefetch"]]


class HomeStructuredDataTest(unittest.TestCase):
    def test_the_spanish_home_describes_itself_in_spanish(self):
        ld = nodes("es/index.html")
        catalog = ld["Organization"]["hasOfferCatalog"]
        for node in (ld["WebSite"], ld["Organization"], catalog):
            self.assertEqual(("es", SITE + "/es/"), (node["inLanguage"], node["url"]), node["@type"])
        self.assertEqual(SITE + "/es/#about", ld["Person"]["url"])

    def test_every_offer_points_to_an_existing_page_in_its_language(self):
        for path, prefix in (("index.html", "/"), ("es/index.html", "/es/")):
            offers = nodes(path)["Organization"]["hasOfferCatalog"]["itemListElement"]
            self.assertEqual(len(SERVICES), len(offers), path)
            for offer in offers:
                self.assertNotIn("url", offer, path)
                url = offer["itemOffered"]["url"]
                self.assertTrue(url.startswith(SITE + prefix), url)
                self.assertEqual(prefix == "/es/", "/es/" in url, url)
                self.assertTrue((ROOT / url[len(SITE):].strip("/") / "index.html").is_file(), url)

    def test_the_person_url_is_an_anchor_that_exists(self):
        for path in ("index.html", "es/index.html"):
            anchor = nodes(path)["Person"]["url"].split("#")[1]
            self.assertEqual("about", anchor, path)
            self.assertEqual(1, read(path).count('id="%s"' % anchor), path)

    def test_the_prefetch_rule_matches_the_catalog_of_each_language(self):
        self.assertEqual(["/catalog/*"], prefetch("index.html"))
        self.assertEqual(["/es/catalogo/*"], prefetch("es/index.html"))


class LocalizeFailsFastTest(unittest.TestCase):
    def page(self, graph):
        return '<script type="application/ld+json">%s</script>' % json.dumps({"@graph": graph})

    def test_a_service_without_a_spanish_page_stops_the_build(self):
        graph = [{"@type": "Organization", "url": SITE + "/", "hasOfferCatalog": {
            "name": "Developer tooling services",
            "itemListElement": [{"itemOffered": {"url": SITE + "/no-such-service/"}}]}}]
        table = {I.normalize("Developer tooling services")[0]: "Servicios"}
        with self.assertRaises(SystemExit) as caught:
            I.localize_home_jsonld(self.page(graph), table)
        self.assertIn("no-such-service", str(caught.exception))

    def test_a_description_without_translation_stops_the_build(self):
        graph = [{"@type": "Organization", "url": SITE + "/", "description": "Never translated."}]
        with self.assertRaises(SystemExit) as caught:
            I.localize_home_jsonld(self.page(graph), {})
        self.assertIn("Never translated", str(caught.exception))

    def test_blocks_of_other_types_are_left_byte_for_byte(self):
        page = '<script type="application/ld+json">{"@type": "FAQPage",  "url": "x"}</script>'
        self.assertEqual(page, I.localize_home_jsonld(page, {}))

    def test_a_prefetch_path_without_a_spanish_version_is_kept(self):
        page = '<script type="speculationrules">{"prefetch":[{"where":{"href_matches":"/nowhere/*"}}]}</script>'
        self.assertEqual(page, I.localize_speculation(page))


class CriticalCssTest(unittest.TestCase):
    def test_no_selector_of_other_pages(self):
        css = read("pipeline/critical/home.css")
        for selector in (".methodology-main", ".contact-main", ".catalog-pager-btn"):
            self.assertNotIn(selector, css)

    def test_one_app_shell_rule_and_one_hero_rule_per_context(self):
        css = read("pipeline/critical/home.css")
        self.assertEqual(1, len(re.findall(r"(?:^|})\s*\.app-shell\s*\{", css)))
        contexts, stack, buffer = [], [], ""
        for ch in css:
            if ch == "{":
                stack.append(buffer.strip())
                buffer = ""
            elif ch == "}":
                selector = stack.pop()
                if selector == ".nb-hero":
                    contexts.append(tuple(stack))
                buffer = ""
            elif ch == ";":
                buffer = ""
            else:
                buffer += ch
        self.assertEqual(len(contexts), len(set(contexts)), contexts)


if __name__ == "__main__":
    unittest.main()
