"""The social cards of the home, services and JetBrains tickets pages must say what those pages say.

    python -m unittest discover -s pipeline/tests -v
"""
import html
import json
import re
import sys
import unittest
from pathlib import Path

PIPELINE = Path(__file__).resolve().parents[1]
ROOT = PIPELINE.parent
sys.path.insert(0, str(PIPELINE))
import build_page_og as OG  # noqa: E402
import services_data as S  # noqa: E402

PAGES = {p["stem"]: p for p in OG.PAGES}
SERVICES = S.load()["services"]
TICKETS_DIR = "engineering-evidence/jetbrains-platform-tickets"
NUMBER_WORDS = {"en": {4: "Four", 5: "Five", 6: "Six", 7: "Seven", 8: "Eight", 9: "Nine", 10: "Ten"},
                "es": {4: "Cuatro", 5: "Cinco", 6: "Seis", 7: "Siete", 8: "Ocho", 9: "Nueve", 10: "Diez"}}


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def filed_directly_count():
    page = read(TICKETS_DIR + "/index.html")
    section = page[page.index(">Filed directly<"):page.index(">Fixes contributed<")]
    return section.count('<article class="ticket-card">')


def home_headline(path):
    found = re.search(r'id="heroTitle">(.*?)</h1>', read(path), re.S)
    return " ".join(html.unescape(found.group(1)).split())


class ServicesCardTest(unittest.TestCase):
    def test_one_row_for_every_published_service(self):
        for lang in ("en", "es"):
            rows = PAGES["og-services"][lang]["rows"]
            self.assertEqual(len(SERVICES), len(rows), lang)
            self.assertEqual(len(rows), len({name for name, _, _ in rows}), lang)

    def test_each_row_shows_the_lowest_price_and_says_from_when_there_are_levels(self):
        word = {"en": "from ", "es": "desde "}
        by_order = sorted(SERVICES, key=lambda s: OG.SERVICE_ORDER.index(s["key"]))
        for lang in ("en", "es"):
            for service, (_, price, _) in zip(by_order, PAGES["og-services"][lang]["rows"]):
                prefix = word[lang] if len(service["tiers"]) > 1 else ""
                self.assertEqual("%sUSD %s" % (prefix, S.usd(S.min_usd(service), lang)), price,
                                 (lang, service["key"]))

    def test_the_order_list_names_every_service_once(self):
        self.assertEqual(sorted(s["key"] for s in SERVICES), sorted(OG.SERVICE_ORDER))

    def test_one_day_is_singular(self):
        for lang, bad in (("en", "1 business days"), ("es", "1 días hábiles")):
            self.assertNotIn(bad, [days for _, _, days in PAGES["og-services"][lang]["rows"]])


class TicketsCardTest(unittest.TestCase):
    def test_the_count_matches_the_tickets_filed_directly(self):
        count = filed_directly_count()
        self.assertGreater(count, 0)
        for lang in ("en", "es"):
            lede = PAGES["og-evidence-jetbrains-tickets"][lang]["lede"]
            self.assertTrue(lede.startswith(NUMBER_WORDS[lang][count] + " "), (lang, count, lede))

    def test_the_card_and_the_page_description_do_not_credit_every_bug_to_one_check(self):
        texts = [PAGES["og-evidence-jetbrains-tickets"][lang]["lede"] for lang in ("en", "es")]
        for path in (TICKETS_DIR + "/index.html", "es/" + TICKETS_DIR + "/index.html"):
            if (ROOT / path).exists():
                texts.append(read(path))
        for text in texts:
            self.assertNotIn("after my catalog check", text)
            self.assertNotIn("tras hallarlos mi control", text)

    def test_the_page_description_gives_the_same_count(self):
        found = re.search(r'<meta name="description" content="([^"]*)"', read(TICKETS_DIR + "/index.html"))
        self.assertTrue(found.group(1).startswith(NUMBER_WORDS["en"][filed_directly_count()] + " "), found.group(1))


class HomeCardTest(unittest.TestCase):
    def test_the_headline_is_the_one_on_the_home(self):
        for lang, path in (("en", "index.html"), ("es", "es/index.html")):
            self.assertEqual(home_headline(path), " ".join(PAGES["og-image"][lang]["h1"].split()), lang)

    def test_the_image_text_alternative_is_not_the_old_slogan(self):
        for path, stale in (("index.html", "find the gap"), ("es/index.html", "encuentra la brecha")):
            alts = re.findall(r'<meta (?:property="og|name="twitter):image:alt" content="([^"]*)"', read(path))
            self.assertEqual(2, len(alts), path)
            for alt in alts:
                self.assertNotIn(stale, alt.lower(), path)


if __name__ == "__main__":
    unittest.main()
