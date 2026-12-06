#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
sitemap_lastmod.py -- the <lastmod> of every sitemap URL moves when, and only when, what a reader sees on that page
changes.

2026-12-06 (Search Console review): 301 of the 408 URLs said 2026-09-22 or 2026-09-28. The home said 2026-09-24 after
its November redesign. Two causes: build_plugin_pages.py keeps the lastmod of a static page forever ("a page added here
keeps its lastmod afterwards"), and a plugin page only moved when one of its data fields changed (MATERIAL_FIELDS), never
when its template did. A lastmod that does not follow the content teaches Google to ignore it.

How the date is decided:
  - fingerprint = sha256 of the page's visible text: its <title>, its meta description and its <main>, without
    <script>, <style>, <svg>, <template>, comments, tags or attributes (so ?v= hashes and URLs do not count), with HTML
    entities decoded, every number (with its separators) replaced by "#" (download counts, install counts, snapshot
    dates and versions are refreshed twice a day and are not a content change), count nouns without their plural,
    whitespace collapsed, grid cards counted as a set (their order follows the downloads) and the related-plugin cards
    of a plugin page left out (they describe other pages);
  - same fingerprint as the one stored for that URL in _review/page_lastmod.json -> keeps the stored date;
  - different fingerprint, or a URL the store does not have yet -> today;
  - a URL that left the sitemap leaves the store.

This step owns the final <lastmod> values: it runs after every generator that writes sitemap.xml (build_plugin_pages.py,
build_i18n.py) and rewrites only the dates, keeping the URLs and their order.

Fail fast: a <loc> outside the site, a <loc> without its built page, a page without <main>, a missing, empty or corrupt
store, or a malformed sitemap stop the step and name the culprit.

Usage:
    python pipeline/sitemap_lastmod.py           # update sitemap.xml and the store
    python pipeline/sitemap_lastmod.py --check   # exit 1 if either file would change
    python pipeline/sitemap_lastmod.py --seed    # build the store from git history (once, or after losing the store)
"""

from __future__ import annotations

import argparse
import hashlib
import html as htmllib
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://gaphunterlabs.com"
SITEMAP = ROOT / "sitemap.xml"
STORE = ROOT / "_review" / "page_lastmod.json"
SEED_MAX_COMMITS = 400

ENTRY_RE = re.compile(r"<url>\s*<loc>([^<]+)</loc>\s*<lastmod>([^<]+)</lastmod>\s*</url>")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
MAIN_RE = re.compile(r"<main\b[^>]*>(.*?)</main>", re.S | re.I)
TITLE_RE = re.compile(r"<title>(.*?)</title>", re.S | re.I)
DESC_RE = re.compile(r'<meta name="description" content="([^"]*)"', re.I)
DROP_RE = re.compile(r"<(script|style|svg|template)\b[^>]*>.*?</\1\s*>|<!--.*?-->", re.S | re.I)
TAG_RE = re.compile(r"<[^>]+>")
# a whole number, with its thousands or decimal separators (12,630 in English, 12.630 in Spanish, 0.5.1): "285" and
# "12,630" are the same "#", or a count that crosses a thousand would move the date
DIGITS_RE = re.compile(r"\d+(?:[.,\u00a0\u202f]\d+)*")
SPACE_RE = re.compile(r"\s+")
# Found by simulating the twice-daily data refresh (only downloads and installs changing):
#  - the grids of the catalog and of the platform pages are sorted by downloads: a card moving up a place is not new
#    content. Their cards count as a set, so adding, removing or editing a card still moves the date;
#  - the "related" cards of a plugin page are the top few other plugins by downloads: they describe other pages and
#    their order and membership follow the counts, so they are left out of that plugin page's fingerprint;
#  - "1 install" becoming "3 installs" is a count, not a text change: the count nouns lose their plural.
CARD_RE = re.compile(r'<a\b[^>]*\bclass="[^"]*\b(?:plugin-card|vsx-card)\b[^"]*"[^>]*>.*?</a>', re.S)
RELATED_RE = re.compile(r'<a\b[^>]*\bclass="[^"]*\brel-card\b[^"]*"[^>]*>.*?</a>', re.S)
COUNT_NOUNS = (("installs?", "install"), ("downloads?", "download"), ("extensions?", "extension"), ("apps?", "app"),
               ("plugins?", "plugin"), ("instalaci(?:ón|ones)", "instalación"), ("descargas?", "descarga"),
               ("extensi(?:ón|ones)", "extensión"))
COUNT_RE = re.compile(r"# (%s)\b" % "|".join(p for p, _ in COUNT_NOUNS), re.I)


def _count_noun(m) -> str:
    word = m.group(1)
    for pattern, base in COUNT_NOUNS:
        if re.fullmatch(pattern, word, re.I):
            return "# " + base
    return m.group(0)


class LastmodError(Exception):
    pass


def _normalize(fragment: str) -> str:
    """fragment: text already without <script>, <style>, <svg>, <template> and comments (see visible_text)."""
    text = TAG_RE.sub(" ", fragment)
    text = SPACE_RE.sub(" ", DIGITS_RE.sub("#", htmllib.unescape(text))).strip()
    return COUNT_RE.sub(_count_noun, text)


def visible_text(page: str, where: str) -> str:
    m = MAIN_RE.search(page)
    if not m:
        raise LastmodError("%s has no <main>" % where)
    parts = []
    t = TITLE_RE.search(page)
    if t:
        parts.append(DROP_RE.sub(" ", t.group(1)))
    d = DESC_RE.search(page)
    if d:
        parts.append(d.group(1))
    # dropped first, so a card inside a <template> or a <script> is neither text nor a card
    main = RELATED_RE.sub(" ", DROP_RE.sub(" ", m.group(1)))
    cards = sorted(_normalize(c.group(0)) for c in CARD_RE.finditer(main))
    parts.append(CARD_RE.sub(" ", main))
    text = _normalize("\n".join(parts))
    return text + ("\n[cards] " + "\n".join(cards) if cards else "")


def fingerprint(page: str, where: str) -> str:
    return hashlib.sha256(visible_text(page, where).encode("utf-8")).hexdigest()[:20]


def file_for(loc: str, root: Path = ROOT) -> Path:
    if not loc.startswith(SITE + "/"):
        raise LastmodError("sitemap <loc> outside the site: %s" % loc)
    path = loc[len(SITE):]
    if "?" in path or "#" in path or not path.endswith("/"):
        raise LastmodError("sitemap <loc> is not a clean directory URL: %s" % loc)
    rel = path.strip("/")
    return root / rel / "index.html" if rel else root / "index.html"


def read_sitemap(text: str):
    entries = ENTRY_RE.findall(text)
    if not entries:
        raise LastmodError("sitemap.xml has no <url> entries with <loc> and <lastmod>")
    if text.count("<url>") != len(entries):
        raise LastmodError("sitemap.xml has %d <url> blocks but only %d with <loc> then <lastmod>"
                           % (text.count("<url>"), len(entries)))
    locs = [loc for loc, _ in entries]
    if len(set(locs)) != len(locs):
        raise LastmodError("sitemap.xml repeats a <loc>")
    return entries


def read_store(path: Path = STORE) -> dict:
    if not path.exists():
        raise LastmodError("%s is missing: run with --seed to build it from git history" % path.name)
    raw = path.read_text(encoding="utf-8")
    if not raw.strip():
        raise LastmodError("%s is empty: run with --seed to rebuild it" % path.name)
    try:
        store = json.loads(raw)
    except ValueError as exc:
        raise LastmodError("%s is not valid JSON (%s): run with --seed to rebuild it" % (path.name, exc))
    if not isinstance(store, dict):
        raise LastmodError("%s must be an object keyed by URL" % path.name)
    for loc, rec in store.items():
        if (not isinstance(rec, dict) or not isinstance(rec.get("fingerprint"), str)
                or not DATE_RE.match(str(rec.get("lastmod", "")))):
            raise LastmodError("%s: bad record for %s (needs fingerprint and lastmod YYYY-MM-DD)" % (path.name, loc))
    return store


def decide(entries, store: dict, today: str, page_reader):
    """-> (new entries, new store). page_reader(loc) returns the built HTML of that URL."""
    if not DATE_RE.match(today):
        raise LastmodError("today must be YYYY-MM-DD, got %r" % today)
    new_entries, new_store = [], {}
    for loc, _old in entries:
        fp = fingerprint(page_reader(loc), loc)
        prev = store.get(loc)
        lastmod = prev["lastmod"] if prev and prev["fingerprint"] == fp else today
        new_entries.append((loc, lastmod))
        new_store[loc] = {"fingerprint": fp, "lastmod": lastmod}
    return new_entries, new_store


def write_sitemap_text(text: str, entries) -> str:
    dates = dict(entries)

    def sub(m):
        return m.group(0).replace("<lastmod>%s</lastmod>" % m.group(2), "<lastmod>%s</lastmod>" % dates[m.group(1)], 1)
    return ENTRY_RE.sub(sub, text)


def store_text(store: dict) -> str:
    return json.dumps(store, ensure_ascii=False, indent=1, sort_keys=True) + "\n"


def built_page(loc: str) -> str:
    f = file_for(loc)
    if not f.exists():
        raise LastmodError("sitemap <loc> without a built page: %s (expected %s)" % (loc, f.relative_to(ROOT).as_posix()))
    return f.read_text(encoding="utf-8")


# ---- --seed: the date each page's current text first appeared, from git history ---------------------------------
def _git(*args, input_bytes=None):
    out = subprocess.run(["git", *args], cwd=ROOT, input=input_bytes, capture_output=True)
    if out.returncode != 0:
        raise LastmodError("git %s failed: %s" % (" ".join(args[:2]), out.stderr.decode("utf-8", "replace").strip()))
    return out.stdout


def seed_date(loc: str, fp: str, today: str, cat) -> str:
    """Walks the page's commits from the newest back while its fingerprint is still the current one; the oldest such
    commit is when the current text appeared. A page whose working copy differs from every commit is new: today."""
    rel = file_for(loc).relative_to(ROOT).as_posix()
    log = _git("log", "-n", str(SEED_MAX_COMMITS), "--format=%H %cs", "--", rel).decode("utf-8").split("\n")
    found = None
    for line in filter(None, log):
        sha, day = line.split(" ", 1)
        page = cat(sha, rel)
        try:
            same = page is not None and fingerprint(page, "%s@%s" % (rel, sha[:8])) == fp
        except LastmodError:
            same = False
        if not same:
            break
        found = day
    return found or today


class _CatFile:
    def __init__(self):
        self.proc = subprocess.Popen(["git", "cat-file", "--batch"], cwd=ROOT, stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE)

    def __call__(self, sha, rel):
        self.proc.stdin.write(("%s:%s\n" % (sha, rel)).encode("utf-8"))
        self.proc.stdin.flush()
        header = self.proc.stdout.readline().decode("utf-8")
        if header.endswith("missing\n"):
            return None
        size = int(header.split()[2])
        data = self.proc.stdout.read(size)
        self.proc.stdout.read(1)
        return data.decode("utf-8", "replace")

    def close(self):
        self.proc.stdin.close()
        self.proc.wait()


def seed(entries, today: str) -> dict:
    cat = _CatFile()
    try:
        store = {}
        for loc, _old in entries:
            fp = fingerprint(built_page(loc), loc)
            store[loc] = {"fingerprint": fp, "lastmod": seed_date(loc, fp, today, cat)}
        return store
    finally:
        cat.close()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--check", action="store_true", help="write nothing; exit 1 if sitemap.xml or the store would change")
    ap.add_argument("--seed", action="store_true", help="rebuild the store from git history")
    ap.add_argument("--today", default=date.today().isoformat(), help=argparse.SUPPRESS)
    args = ap.parse_args(argv)
    try:
        text = SITEMAP.read_text(encoding="utf-8")
        entries = read_sitemap(text)
        if args.seed:
            previous = {}
            store = seed(entries, args.today)
            entries = [(loc, store[loc]["lastmod"]) for loc, _ in entries]
        else:
            previous = read_store()
            entries, store = decide(entries, previous, args.today, built_page)
    except LastmodError as exc:
        print("[sitemap_lastmod] ERROR: %s" % exc, file=sys.stderr)
        return 1
    new_text, new_store = write_sitemap_text(text, entries), store_text(store)
    old_store = STORE.read_text(encoding="utf-8") if STORE.exists() else ""
    changed = [p.name for p, old, new in ((SITEMAP, text, new_text), (STORE, old_store, new_store)) if old != new]
    # against the store, not against the dates the earlier generators wrote into sitemap.xml
    added = sum(1 for loc in store if loc not in previous)
    moved = sum(1 for loc in store if loc in previous and previous[loc]["lastmod"] != store[loc]["lastmod"])
    dropped = sum(1 for loc in previous if loc not in store)
    if args.check:
        if changed:
            print("[sitemap_lastmod] out of date: %s (%d new URLs, %d changed pages, %d removed URLs)"
                  % (", ".join(changed), added, moved, dropped))
            return 1
        print("[sitemap_lastmod] up to date")
        return 0
    if new_text != text:
        SITEMAP.write_text(new_text, encoding="utf-8")
    if new_store != old_store:
        STORE.write_text(new_store, encoding="utf-8")
    if args.seed:
        print("[sitemap_lastmod] %d URLs seeded from git history" % len(entries))
    else:
        print("[sitemap_lastmod] %d URLs: %d new, %d with changed text (lastmod %s), %d removed"
              % (len(entries), added, moved, args.today, dropped))
    return 0


if __name__ == "__main__":
    sys.exit(main())
