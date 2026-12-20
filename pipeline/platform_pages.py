#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
platform_pages.py -- one indexable page per platform: /catalog/vscode/ and /catalog/atlassian/.

2026-12-06 (Search Console): the VS Code and Atlassian plugin pages named /catalog/?platform=vscode as their parent in
the breadcrumb, a URL whose canonical is /catalog/. Google indexed it as a page of its own anyway, and /catalog/vscode/
answered 404. Each platform now has a real page with its own canonical, title, breadcrumb and ItemList.

The page is derived from the built /catalog/ page (pipeline/build_catalog_grid.py calls derive() right after writing
it), so the header, footer, cards and styles stay the same. What changes:
  - the <head>: title, description, canonical, Open Graph and Twitter fields, hreflang;
  - the hero copy;
  - the platform switcher becomes a <nav> of plain links (aria-current on this page), not a tab list;
  - only this platform's panel stays: the other panels, the team-license band and the catalog spec sheet go, so the
    page is not a near copy of /catalog/;
  - only the scripts this panel needs;
  - the catalog JSON-LD becomes this platform's CollectionPage, with its breadcrumb and its own ItemList.

Every replacement must match exactly once; anything else stops the build and names what is missing.
"""

from __future__ import annotations

import json
import re

SITE = "https://gaphunterlabs.com"
CATALOG_PATH = "/catalog/"

# key: data-platform of the tab; panel: id of its <section>; scripts: the /js files the panel needs, in page order.
PLATFORMS = {
    "vscode": {
        "path": "/catalog/vscode/",
        "es_path": "/es/catalogo/vscode/",
        "panel": "vsxSection",
        "folder": "vscode",
        "scripts": ("vscode-catalog.js", "catalog-scroll.js", "catalog-vsx.js"),
        "title": "VS Code Extensions Catalog | Gap Hunter Labs",
        "description": ("Every VS Code extension I build, free on the VS Code Marketplace. Search them by name or gap "
                        "and see the problem each one fixes."),
        "eyebrow": "VS Code extensions",
        "h1": "VS Code extensions for the gaps your editor leaves open",
        "lead": ("Each one targets a documented problem in Visual Studio Code, and all of them are free on the VS Code "
                 "Marketplace."),
        "ld_name": "Gap Hunter Labs VS Code extensions",
        "crumb": "VS Code extensions",
    },
    "atlassian": {
        "path": "/catalog/atlassian/",
        "es_path": "/es/catalogo/atlassian/",
        "panel": "atlassianSection",
        "folder": "atlassian",
        "scripts": ("atlassian-catalog.js", "catalog-scroll.js", "catalog-atlassian.js"),
        "title": "Jira Cloud Apps Catalog | Gap Hunter Labs",
        "description": ("The Jira Cloud apps I build for the Atlassian Marketplace, each one aimed at a documented gap "
                        "in Jira workflows."),
        "eyebrow": "Atlassian Marketplace apps",
        "h1": "Jira Cloud apps for the gaps your workflows leave open",
        "lead": "Each one targets a documented problem in Jira Cloud, backed by the same evidence as the rest of my catalog.",
        "ld_name": "Gap Hunter Labs Jira Cloud apps",
        "crumb": "Atlassian Marketplace apps",
    },
}

# 2026-12-09 (Search Console): the footer's "Paid & Pro plugins" link, on every page of the site, and the catalog's
# "See paid plugins" button pointed at /catalog/?pricing=paid, a URL whose canonical is /catalog/. Google crawled it
# and filed it under "Alternate page with proper canonical tag". The JetBrains plugins with a paid or Pro tier now have
# a page of their own: the cards of /catalog/ whose pricing is in "pricing", the team-license section, and nothing
# that filters (no search, no category board with catalog-wide counts, no catalog scripts).
PAID = {
    "path": "/catalog/paid/",
    "es_path": "/es/catalogo/de-pago/",
    "folder": "paid",
    "pricing": ("PAID", "FREEMIUM"),
    "title": "Paid and Pro JetBrains Plugins | Gap Hunter Labs",
    "description": ("The JetBrains plugins I sell: paid, or free with a Pro tier. Licenses, invoices and team seats go "
                    "through JetBrains Marketplace."),
    "eyebrow": "Paid and Pro plugins",
    "h1": "JetBrains plugins with a paid or Pro tier",
    "lead": ("Each one fixes a documented gap in IntelliJ-based IDEs. A freemium plugin works for free and adds its Pro "
             "features with a license."),
    "ld_name": "Gap Hunter Labs paid and Pro JetBrains plugins",
    "crumb": "Paid and Pro plugins",
}
VENDOR_URL = "https://plugins.jetbrains.com/vendor/gap-hunter-labs"
PAID_BUTTON = '<a class="btn" href="%s">See paid plugins</a>' % PAID["path"]
CARD_RE = re.compile(r'<a class="plugin-card" href="/catalog/[^"]*"[^>]*>.*?</a>', re.S)

# The three tabs of /catalog/ and the page each one stands for.
TAB_PATHS = {"jetbrains": CATALOG_PATH, "vscode": PLATFORMS["vscode"]["path"], "atlassian": PLATFORMS["atlassian"]["path"]}
PANEL_IDS = ("jetbrains", "vsxSection", "atlassianSection")


class PlatformPageError(Exception):
    pass


def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def _sub_once(pattern, repl, html, what, flags=re.S):
    out, n = re.subn(pattern, repl, html, count=0, flags=flags)
    if n != 1:
        raise PlatformPageError("%s: expected exactly 1 match, found %d" % (what, n))
    return out


def _find_once(html, needle, what):
    i = html.find(needle)
    if i < 0 or html.find(needle, i + 1) >= 0:
        raise PlatformPageError("%s: expected exactly 1 occurrence of %r" % (what, needle))
    return i


def _head(html, cfg, alternates_html, lang_switch_html):
    url = SITE + cfg["path"]
    title, desc = _esc(cfg["title"]), _esc(cfg["description"])
    html = _sub_once(r"<title>[^<]*</title>", lambda _m: "<title>%s</title>" % title, html, "<title>")
    for attr, name, value in (("name", "description", desc), ("property", "og:title", title),
                              ("property", "og:description", desc), ("name", "twitter:title", title),
                              ("name", "twitter:description", desc), ("property", "og:url", url)):
        html = _sub_once(r'<meta %s="%s" content="[^"]*">' % (attr, re.escape(name)),
                         lambda _m, a=attr, n=name, v=value: '<meta %s="%s" content="%s">' % (a, n, v), html, name)
    html = _sub_once(r'<link rel="canonical" href="[^"]*">',
                     lambda _m: '<link rel="canonical" href="%s">' % url, html, "canonical")
    html = _sub_once(r"<!-- HREFLANG:START -->.*?<!-- HREFLANG:END -->",
                     lambda _m: alternates_html(cfg["path"], cfg["es_path"]), html, "HREFLANG block")
    html = _sub_once(r"<!-- LANG:START -->.*?<!-- LANG:END -->",
                     lambda _m: lang_switch_html("en", cfg["path"], cfg["es_path"]), html, "LANG block")
    return html


def _hero(html, cfg):
    return _sub_once(
        r'(<div class="ch-copy">)<p class="eyebrow">[^<]*</p><h1>[^<]*</h1><p>[^<]*</p>',
        lambda m: '%s<p class="eyebrow">%s</p><h1>%s</h1><p>%s</p>' % (
            m.group(1), _esc(cfg["eyebrow"]), _esc(cfg["h1"]), _esc(cfg["lead"])),
        html, "hero copy")


def _switcher(html, key):
    """The tab list becomes a <nav> of links: on this page the other platforms are other pages, not hidden panels."""
    start = _find_once(html, '<div class="platform-tabs" role="tablist" aria-label="Platform">', "platform tab list")
    end = html.find("</div>", start)
    block = html[start:end + len("</div>")]
    tabs = re.findall(r"<a class=\"platform-tab\"[^>]*>", block)
    if len(tabs) != 3:
        raise PlatformPageError("platform tab list: expected 3 tabs, found %d" % len(tabs))
    for tab in tabs:
        m = re.search(r'data-platform="([a-z]+)"', tab)
        if not m or m.group(1) not in TAB_PATHS:
            raise PlatformPageError("platform tab without a known data-platform: %s" % tab)
        name = m.group(1)
        new = '<a class="platform-tab" href="%s" data-platform="%s"%s>' % (
            TAB_PATHS[name], name, ' aria-current="page"' if name == key else "")
        block = block.replace(tab, new, 1)
    block = block.replace('<div class="platform-tabs" role="tablist" aria-label="Platform">',
                          '<nav class="platform-tabs" aria-label="Platform">', 1)
    block = block[:-len("</div>")] + "</nav>"
    return html[:start] + block + html[end + len("</div>"):]


def _panels(html, cfg):
    """Keeps this platform's panel, drops the other two and the two catalog-wide sections after them."""
    starts = []
    for pid in PANEL_IDS:
        m = list(re.finditer(r'\n[ \t]*<section class="platform-panel[^"]*" id="%s"' % pid, html))
        if len(m) != 1:
            raise PlatformPageError("panel #%s: expected exactly 1, found %d" % (pid, len(m)))
        starts.append(m[0].start())
    services = _find_once(html, '<section class="catalog-services"', "catalog-services section")
    services = html.rfind("\n", 0, services)
    about = _find_once(html, '<section class="catalog-about"', "catalog-about section")
    about_end = html.find("</section>", about)
    if not (starts[0] < starts[1] < starts[2] < services < about < about_end):
        raise PlatformPageError("catalog sections are not in the expected order (panels, services, about)")
    bounds = dict(zip(PANEL_IDS, zip(starts, starts[1:] + [services])))
    keep_from, keep_to = bounds[cfg["panel"]]
    kept = html[keep_from:keep_to]
    # On /catalog/ this panel is one of three tabs (hidden until picked). On its own page there are no tabs: it is
    # always visible and is not a tab panel, so those attributes go.
    opening = re.match(r"\n[ \t]*<section[^>]*>", kept).group(0)
    plain = re.sub(r'\s(?:hidden|role="tabpanel"|aria-labelledby="tab-[a-z]+")(?=[\s>])', "", opening)
    kept = plain + kept[len(opening):]
    return html[:starts[0]] + kept + html[about_end + len("</section>"):]


def _scripts(html, cfg):
    keep = set(cfg["scripts"])
    found = set()

    def sub(m):
        name = m.group(1)
        if name in keep:
            found.add(name)
            return m.group(0)
        return ""
    html = re.sub(r'<script src="/js/((?:catalog|vscode-catalog|atlassian-catalog)[a-z-]*\.js)(?:\?v=[0-9a-f]+)?"[^>]*>'
                  r"</script>\n?", sub, html)
    missing = keep - found
    if missing:
        raise PlatformPageError("scripts not found in the catalog page: %s" % ", ".join(sorted(missing)))
    return html


def _jsonld(html, cfg, items):
    elements = [{"@type": "ListItem", "position": i, "url": "%s%s%s/%s/" % (SITE, CATALOG_PATH, cfg["folder"], x["name"]),
                 "name": x.get("displayName") or x["name"]}
                for i, x in enumerate((x for x in items if x.get("name")), 1)]
    return _put_jsonld(html, cfg, elements)


def _put_jsonld(html, cfg, elements):
    url = SITE + cfg["path"]
    payload = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": cfg["ld_name"],
        "url": url,
        "description": cfg["description"],
        "inLanguage": "en",
        "isPartOf": {"@id": SITE + "/#website"},
        "publisher": {"@id": SITE + "/#org"},
        "breadcrumb": {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Catalog", "item": SITE + CATALOG_PATH},
            {"@type": "ListItem", "position": 3, "name": cfg["crumb"], "item": url}]},
        "mainEntity": {"@type": "ItemList", "numberOfItems": len(elements),
                       "itemListOrder": "https://schema.org/ItemListUnordered", "itemListElement": elements},
    }
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    return _sub_once(r'(<script type="application/ld\+json" id="catalog-jsonld">).*?(</script>)',
                     lambda m: m.group(1) + body + m.group(2), html, "catalog-jsonld block")


def derive(catalog_html: str, key: str, items, alternates_html, lang_switch_html) -> str:
    """The page of one platform, from the built /catalog/ page. items: that platform's data rows (name, displayName)."""
    if key not in PLATFORMS:
        raise PlatformPageError("unknown platform %r (known: %s)" % (key, ", ".join(sorted(PLATFORMS))))
    cfg = PLATFORMS[key]
    html = _head(catalog_html, cfg, alternates_html, lang_switch_html)
    html = _hero(html, cfg)
    html = _switcher(html, key)
    html = _panels(html, cfg)
    html = _scripts(html, cfg)
    html = _jsonld(html, cfg, items)
    if "?platform=" in html:
        raise PlatformPageError("the %s page still links to a ?platform= URL" % key)
    return html


def _paid_cards(panel_html, plugins):
    """The cards of the paid and freemium plugins, in the catalog's order. They must be exactly the ones the data says."""
    cards = [c for c in CARD_RE.findall(panel_html)
             if re.search(r'\sdata-pricing="(%s)"' % "|".join(PAID["pricing"]), c.split(">", 1)[0])]
    repos = [re.search(r'\sdata-repo="([^"]+)"', c.split(">", 1)[0]).group(1) for c in cards]
    wanted = sorted(p["repo"] for p in plugins if p.get("pricing") in PAID["pricing"] and p.get("repo"))
    if not wanted:
        raise PlatformPageError("paid page: the catalog data has no paid or freemium plugin")
    if sorted(repos) != wanted:
        raise PlatformPageError("paid page: the cards on /catalog/ (%s) are not the paid and freemium plugins in the "
                                "data (%s)" % (", ".join(sorted(repos)) or "none", ", ".join(wanted)))
    return cards, repos


def derive_paid(catalog_html: str, plugins, alternates_html, lang_switch_html) -> str:
    """/catalog/paid/, from the built /catalog/ page. plugins: the JetBrains rows of data/catalog-data.json."""
    cfg = PAID
    html = _head(catalog_html, cfg, alternates_html, lang_switch_html)
    html = _hero(html, cfg)
    html = _switcher(html, None)   # a subset of the JetBrains catalog: no platform is the current page
    starts = []
    for pid in PANEL_IDS:
        m = list(re.finditer(r'\n[ \t]*<section class="platform-panel[^"]*" id="%s"' % pid, html))
        if len(m) != 1:
            raise PlatformPageError("panel #%s: expected exactly 1, found %d" % (pid, len(m)))
        starts.append(m[0].start())
    services = html.rfind("\n", 0, _find_once(html, '<section class="catalog-services"', "catalog-services section"))
    about = html.rfind("\n", 0, _find_once(html, '<section class="catalog-about"', "catalog-about section"))
    about_end = html.find("</section>", about)
    if not (starts[0] < starts[1] < starts[2] < services < about < about_end):
        raise PlatformPageError("catalog sections are not in the expected order (panels, services, about)")
    cards, repos = _paid_cards(html[starts[0]:starts[1]], plugins)
    services_html = html[services:about]
    _find_once(services_html, PAID_BUTTON, "the catalog's link to the paid page")
    services_html = services_html.replace(PAID_BUTTON, "", 1)   # it would point at this same page
    section = (
        '\n  <section class="catalog-paid" id="paidPlugins" aria-labelledby="paidTitle">\n'
        '    <div class="cv-head">\n'
        '      <div><h2 id="paidTitle">%s with a paid or Pro tier</h2><p class="cv-lead">Prices and licenses are '
        "on each plugin&rsquo;s page on JetBrains Marketplace.</p></div>\n"
        '      <a class="btn" href="%s" target="_blank" rel="noopener" data-goatcounter-click="out-vendor-paid">'
        "Vendor page &#8599;</a>\n"
        "    </div>\n"
        '    <div class="plugin-grid">%s</div>\n'
        "  </section>" % ("1 plugin" if len(cards) == 1 else "%d plugins" % len(cards), VENDOR_URL, "".join(cards)))
    html = html[:starts[0]] + section + services_html + html[about_end + len("</section>"):]
    html = _scripts(html, {"scripts": ()})
    names = {p["repo"]: p.get("name") or p["repo"] for p in plugins}
    elements = [{"@type": "ListItem", "position": i, "url": "%s%s%s/" % (SITE, CATALOG_PATH, r), "name": names[r]}
                for i, r in enumerate(repos, 1)]
    html = _put_jsonld(html, cfg, elements)
    for query in ("?platform=", "?pricing="):
        if query in html:
            raise PlatformPageError("the paid page still links to a %s URL" % query)
    return html
