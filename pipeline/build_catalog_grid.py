#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_catalog_grid.py -- Fase 2 del SuperPlan de SEO: pre-renderiza
/catalog/'s propia grilla (Field) y tabla, en vez de dejar que el
navegador las pinte tras un fetch de data/catalog-data.json.

Escribe HTML real -- 146 <a class="plugin-card" href="/catalog/<repo>/">
y 146 <tr> de tabla, cada uno con sus data-* -- entre los marcadores
PRERENDER:* que pipeline/build_plugin_pages.py's Shell NO toca (viven
dentro de <main class="wrap">, que ese script reemplaza entero al
generar cada ficha; los dos scripts son independientes entre si).

Con esto, catalog/index.html deja de necesitar JS para pintar su
contenido principal: el script inline que queda en esa pagina solo
oculta (hidden)/reordena (appendChild) nodos que YA existen -- nunca
construye HTML ni hace fetch. Ver el propio <script> de la pagina para
el detalle de esa hidratacion.

Reusa Sources/PluginRenderer de build_plugin_pages.py (mismo parseo de
js/catalog-shared.js, mismos helpers de escape/color/icono) -- ningun
dato ni mapa se mantiene por duplicado.

Uso:
    python pipeline/build_catalog_grid.py
    python pipeline/build_catalog_grid.py --dry-run
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_plugin_pages import Sources, PluginRenderer, esc, thousands, die, plain_text, pitch_text, atl_icon_html  # noqa: E402
import json  # noqa: E402
import card_text  # noqa: E402
import iso_figures  # noqa: E402
import platform_pages  # noqa: E402
from build_chrome import alternates_html, lang_switch_html  # noqa: E402

PRICE_LABEL = {"FREE": "Free", "FREEMIUM": "Freemium", "PAID": "Paid"}
VS_ICON = ('<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M23.15 2.587L18.21.21a1.494 1.494 0 0 0-1.705.29l-9.46 8.63-4.12-3.128a.999.999 0 0 0-1.276.057L.327 7.261A1 1 0 0 0 .326 8.74L3.899 12 .326 15.26a1 1 0 0 0 .001 1.479L1.65 17.94a.999.999 0 0 0 1.276.057l4.12-3.128 9.46 8.63a1.492 1.492 0 0 0 1.704.29l4.942-2.377A1.5 1.5 0 0 0 24 20.06V3.939a1.5 1.5 0 0 0-.85-1.352zm-5.146 14.861L10.826 12l7.178-5.448v10.896z"/></svg>')


ROOT = Path(__file__).resolve().parents[1]
CATALOG_PAGE = ROOT / "catalog" / "index.html"


def marker_span(html, start, end, label):
    pattern = re.compile(re.escape(start) + r".*?" + re.escape(end), re.S)
    if len(pattern.findall(html)) != 1:
        die("marcador %s no encontrado (o duplicado) en catalog/index.html" % label)
    return pattern


def inject(html, start, end, content, label):
    pattern = marker_span(html, start, end, label)
    return pattern.sub(lambda _m: start + content + end, html, count=1)


def plugin_count_text(n: int) -> str:
    return "1 plugin" if n == 1 else "%d plugins" % n


def atl_spec_text(apps: list) -> str:
    if not apps:
        return "Coming soon"
    pending = sum(1 for a in apps if a.get("installs") is None)
    total = len(apps)
    if pending == total:
        return ("1 app, pending review" if total == 1 else "%d apps, pending review" % total)
    if pending == 0:
        return ("1 app" if total == 1 else "%d apps" % total)
    return "%d apps (%d pending review)" % (total, pending)


def decorative(svg: str) -> str:
    """An icon next to its own text: hidden from screen readers and out of the tab order."""
    return svg if "aria-hidden" in svg else svg.replace("<svg ", '<svg aria-hidden="true" focusable="false" ', 1)


def date_attr(value) -> str:
    date = card_text.iso_date(value)
    return ' data-firstpublished="%s"' % date if date else ""


def card_html(p, renderer: PluginRenderer, src: Sources) -> str:
    is_pending = p.get("downloads") is None
    cat = src.cat_by_key.get(p["categoryKey"], src.cat_by_key["other"])
    color = src.cat_var[cat["key"]]
    pr_cls, pr_text = renderer.pricing_label(p.get("pricing"), is_pending)
    search = (p["name"] + " " + (p.get("niche") or "") + " " + p["repo"]).lower()

    attrs = [
        'data-repo="%s"' % esc(p["repo"]),
        'data-cat="%s"' % esc(p["categoryKey"]),
        'data-pricing="%s"' % esc(p.get("pricing") or ""),
        'data-name="%s"' % esc(p["name"].lower()),
        'data-search="%s"' % esc(search),
    ]
    if is_pending:
        attrs.append('data-pending="1"')
    else:
        attrs.append('data-downloads="%d"' % p["downloads"])
    if p.get("reviews") is not None:
        attrs.append('data-reviews="%d"' % p["reviews"])
    if p.get("rating") is not None:
        attrs.append('data-rating="%s"' % p["rating"])
    if p.get("stars") is not None:
        attrs.append('data-stars="%d"' % p["stars"])
    if card_text.iso_date(p.get("firstPublished")):
        attrs.append('data-firstpublished="%s"' % card_text.iso_date(p["firstPublished"]))

    price_badge = ('<span class="price-badge price-pending">Pending</span>' if is_pending else
                   '<span class="price-badge price-%s">%s</span>'
                   % ((p.get("pricing") or "FREE").lower(), PRICE_LABEL.get(p.get("pricing"), esc(pr_text))))
    downloads = ("Pending moderation" if is_pending else
                 '<span class="dl-icon">%s</span><span class="card-dl">%s</span> downloads'
                 % (decorative(src.icons["downloads"]), thousands(p["downloads"])))
    # No aria-label: the card's visible text (name, niche, pitch, downloads,
    # "Details") is the accessible name, so it satisfies WCAG 2.5.3 (Label in
    # Name). A short aria-label here would drop most of that visible text and
    # axe flags the mismatch (label-content-name-mismatch).
    return (
        '<a class="plugin-card" href="/catalog/%s/" %s>'
        '<div class="card-header">'
        '<span class="card-cat" style="--cat:%s" title="%s" aria-hidden="true">%s</span>%s</div>'
        '<div class="card-top"><div class="card-name">%s</div><div class="card-niche">%s</div></div>'
        '<p class="card-pitch">%s</p>'
        '<div class="card-metrics"><span class="card-dl-wrap">%s</span><span class="card-go">Details</span></div></a>'
    ) % (esc(p["repo"]), " ".join(attrs), color, esc(cat["label"]),
         renderer.cat_icon_html(p["categoryKey"]), price_badge, esc(p["name"]), esc(p.get("niche")),
         esc(card_text.card_pitch("jetbrains", p["repo"], pitch_text(p.get("pitch")))), downloads)


def table_row_html(p, renderer: PluginRenderer, src: Sources) -> str:
    is_pending = p.get("downloads") is None
    pr_cls, pr_text = renderer.pricing_label(p.get("pricing"), is_pending)
    search = (p["name"] + " " + (p.get("niche") or "") + " " + p["repo"]).lower()

    attrs = [
        'data-repo="%s"' % esc(p["repo"]),
        'data-cat="%s"' % esc(p["categoryKey"]),
        'data-pricing="%s"' % esc(p.get("pricing") or ""),
        'data-name="%s"' % esc(p["name"].lower()),
        'data-search="%s"' % esc(search),
    ]
    if is_pending:
        attrs.append('data-pending="1"')
    else:
        attrs.append('data-downloads="%d"' % p["downloads"])
    if p.get("reviews") is not None:
        attrs.append('data-reviews="%d"' % p["reviews"])
    if p.get("rating") is not None:
        attrs.append('data-rating="%s"' % p["rating"])
    if p.get("stars") is not None:
        attrs.append('data-stars="%d"' % p["stars"])
    if p.get("firstPublished"):
        attrs.append('data-firstpublished="%s"' % esc(p["firstPublished"]))

    dl_cell = "—" if is_pending else (thousands(p["downloads"]) + renderer.growth_markup(p))
    return (
        '<tr class="row" %s>'
        '<td class="name-cell"><a href="/catalog/%s/"><div class="plugin-name">%s</div>'
        '<div class="niche">%s</div></a></td>'
        '<td class="num-cell" data-label="Downloads">%s</td>'
        '<td class="num-cell tbl-optional" data-label="Reviews">%s</td>'
        '<td class="num-cell tbl-optional" data-label="Rating">%s</td>'
        '<td class="num-cell" data-label="GitHub ★">%s</td>'
        '<td data-label="Pricing"><span class="chip %s">%s</span></td>'
        '<td class="num-cell" data-label="Published" style="text-align:left">%s</td>'
        '</tr>'
    ) % (" ".join(attrs), esc(p["repo"]), esc(p["name"]), esc(p.get("niche")), dl_cell,
         "—" if p.get("reviews") is None else p["reviews"],
         "—" if p.get("rating") is None else ("%.2f" % p["rating"]),
         "—" if p.get("stars") is None else p["stars"],
         pr_cls, esc(pr_text), esc(p.get("firstPublished") or "—"))


def sort_default(plugins):
    """Mismo default que el JS: sortKey='downloads', sortDir=-1 (desc),
    ausentes siempre al final sin importar la direccion."""
    def key(p):
        d = p.get("downloads")
        return (d is None, -(d or 0))
    return sorted(plugins, key=key)


def update_category_board(html: str, src: Sources) -> str:
    counts = {c["key"]: 0 for c in src.categories}
    for p in src.plugins:
        counts[p["categoryKey"]] = counts.get(p["categoryKey"], 0) + 1
    total = len(src.plugins)

    # Celda "All categories" (data-cat="").
    pattern = re.compile(r'(data-cat=""[^>]*>.*?<span class="cat-cell-count">)([^<]*)(</span>)', re.S)
    html, n = pattern.subn(lambda m: m.group(1) + plugin_count_text(total) + m.group(3), html, count=1)
    if n != 1:
        die("celda 'All categories' del cat-board no encontrada")

    for cat in src.categories:
        key = cat["key"]
        n_count = counts.get(key, 0)
        pattern = re.compile(
            r'(data-cat="%s"[^>]*>.*?<span class="cat-cell-count">)([^<]*)(</span>)' % re.escape(key), re.S)
        html, n = pattern.subn(lambda m: m.group(1) + plugin_count_text(n_count) + m.group(3), html, count=1)
        if n != 1:
            die("celda de categoria '%s' no encontrada en el cat-board" % key)

    # La celda 'other' se oculta si nunca hay ningun plugin sin categoria
    # mapeada -- mismo criterio que updateCategoryBoard() tenia en JS.
    other_button = re.compile(r'(<button type="button" class="cat-cell" data-cat="other"[^>]*?)(\s*hidden)?(>)')
    m = other_button.search(html)
    if not m:
        die("celda 'other' del cat-board no encontrada")
    replacement = m.group(1) + ("" if counts.get("other", 0) > 0 else " hidden") + m.group(3)
    html = html[:m.start()] + replacement + html[m.end():]
    return html


def build(dry_run: bool = False) -> None:
    src = Sources()
    renderer = PluginRenderer(src)
    html = CATALOG_PAGE.read_text(encoding="utf-8")

    rows = sort_default(src.plugins)

    total_downloads = src.data.get("totalDownloads", sum(p.get("downloads") or 0 for p in src.plugins))
    cat_count = len([c for c in src.categories if c["key"] != "other"])
    vsx_path = ROOT / "data" / "vscode-catalog-data.json"
    vsx = json.loads(vsx_path.read_text(encoding="utf-8")).get("extensions", []) if vsx_path.exists() else []
    atl_path = ROOT / "data" / "atlassian-catalog-data.json"
    atl = json.loads(atl_path.read_text(encoding="utf-8")).get("apps", []) if atl_path.exists() else []
    # 2026-10-19: spec sheet instead of four big numbers (no download totals in the header).
    by_price = {k: sum(1 for p in src.plugins if p.get("pricing") == k) for k in ("FREE", "FREEMIUM", "PAID")}
    snapshot = (src.data.get("generatedAt") or "")[:10]
    # Cada fila lleva su propia marca de "ancha" (wide=True va a ancho completo en el
    # grid movil de 2 columnas, @media max-width:700px en css/catalog.css). Antes el CSS
    # decidia esto por posicion (nth-child(n+5), asumiendo siempre 4 filas cortas seguidas
    # de 2 largas); la clase explicita hace que el conteo de filas ya no afecte el layout
    # por accidente. Atlassian Marketplace no tiene fila propia aqui a proposito: el mismo
    # dato ya aparece en la pestana (su badge de conteo) y en el subtitulo de su propia
    # seccion (ATLSUB) -- agregarla como 7ma fila volvia impar el grupo de filas cortas y
    # sumaba una fila visual entera de alto, desbordando la primera pantalla de un telefono
    # (confirmado: test de layout en 390x844 fallando por 62px).
    spec_rows = (
        ("JetBrains IDEs", "%d plugins" % len(src.plugins), False),
        ("VS Code", "%d extensions" % len(vsx), False),
        ("Pricing", "%d free &middot; %d freemium &middot; %d paid" % (by_price["FREE"], by_price["FREEMIUM"], by_price["PAID"]), False),
        ("Categories", "%d, each with its own filter" % cat_count, False),
        ("Source code", "A public GitHub repository for every plugin and extension", True),
        ("Data", "Synced twice a day from public JetBrains Marketplace and GitHub data; last snapshot %s" % snapshot, True),
    )
    stats_html = "".join(
        '<div class="spec-row%s"><dt>%s</dt><dd>%s</dd></div>' % (" spec-row-wide" if wide else "", label, value)
        for label, value, wide in spec_rows
    )
    _ = total_downloads
    # 2026-11-24 (catalog audit): the hero no longer repeats the counts (the platform tabs carry them) and the category
    # <select> is gone (the category board is the one category control, for the grid and the table). What the hero's
    # "free plugins" count said now lives where it is used: each pricing option carries its own count.
    pending = sum(1 for p in src.plugins if p.get("downloads") is None)
    price_options = (
        ("FREE", "Free", by_price["FREE"]), ("FREEMIUM", "Freemium", by_price["FREEMIUM"]),
        ("PAID", "Paid", by_price["PAID"]), ("PAIDANY", "Freemium or paid", by_price["FREEMIUM"] + by_price["PAID"]),
        ("PENDING", "Pending moderation", pending),
    )
    price_options_html = "".join(
        '<option value="%s">%s (%d)</option>' % (value, label, n) for value, label, n in price_options
        if n or value in ("FREE", "PAIDANY")
    )

    grid_html = "".join(card_html(p, renderer, src) for p in rows)
    table_html = "".join(table_row_html(p, renderer, src) for p in rows)

    html = inject(html, "<!-- PRERENDER:STATS:START -->", "<!-- PRERENDER:STATS:END -->", stats_html, "STATS")
    html = inject(html, "<!-- PRERENDER:PRICEOPTIONS:START -->", "<!-- PRERENDER:PRICEOPTIONS:END -->",
                  price_options_html, "PRICEOPTIONS")
    # 2026-11-24: the catalog's ItemList lists the three platforms, so it has to follow the VS Code and Atlassian data
    # as well: this step runs in every rebuild, the JetBrains updater only twice a day. Same function, same output.
    import auto_update_catalog  # noqa: E402
    html = auto_update_catalog.apply_seo_blocks(html, src.data["plugins"], src.data.get("generatedAt") or "", vsx, atl)
    html = inject(html, "<!-- PRERENDER:GRID:START -->", "<!-- PRERENDER:GRID:END -->", grid_html, "GRID")
    # 2026-09-27: la tabla ya no se pre-renderiza (duplicaba la grilla); la
    # arma js/catalog.js desde las tarjetas. El marcador queda vacio.
    _ = table_html
    html = inject(html, "<!-- PRERENDER:TABLE:START -->", "<!-- PRERENDER:TABLE:END -->", "", "TABLE")
    html = update_category_board(html, src)

    # ---- VS Code: tarjetas pre-renderizadas (mismo markup que js/catalog-vsx.js) --
    def vsx_card(e):
        # 2026-09-27: enlaza a la ficha propia (/catalog/vscode/<name>/); mismo
        # markup que cardHtml() de js/catalog-vsx.js.
        n = e.get("installs") or 0
        # No aria-label: visible text is the accessible name (WCAG 2.5.3).
        return (
            '<a class="vsx-card" href="/catalog/vscode/%s/"%s>'
            '<div class="card-header"><span class="card-cat vsx-mark" aria-hidden="true">%s</span>'
            '<span class="price-badge price-free">Free</span></div>'
            '<div class="card-top"><div class="card-name">%s</div><div class="card-niche">%s</div></div>'
            '<p class="card-pitch">%s</p>'
            '<div class="card-metrics"><span class="card-dl-wrap">%s %s</span>'
            '<span class="card-go">Details</span></div></a>'
            % (esc(e.get("name")), date_attr(e.get("publishedDate")), VS_ICON, esc(e.get("displayName")), esc(e.get("niche")),
               esc(card_text.card_pitch("vscode", e.get("name"), pitch_text(e.get("pitch")))), thousands(n),
               "install" if n == 1 else "installs"))

    html = inject(html, "<!-- PRERENDER:VSXSUB:START -->", "<!-- PRERENDER:VSXSUB:END -->",
                  "%d extensions, built with the same evidence-driven approach and free on the VS Code Marketplace." % len(vsx),
                  "VSXSUB")
    html = inject(html, "<!-- PRERENDER:VSXGRID:START -->", "<!-- PRERENDER:VSXGRID:END -->",
                  "".join(vsx_card(e) for e in vsx), "VSXGRID")
    html = inject(html, "<!-- PRERENDER:TABJB:START -->", "<!-- PRERENDER:TABJB:END -->", str(len(src.plugins)), "TABJB")
    html = inject(html, "<!-- PRERENDER:TABVSX:START -->", "<!-- PRERENDER:TABVSX:END -->", str(len(vsx)), "TABVSX")

    # ---- Atlassian Marketplace: tarjetas pre-renderizadas (2026-11-17) --------
    # Mismo markup que js/catalog-atlassian.js's cardHtml(); consciente de
    # "pending" (installs=null) igual que card_html() de JetBrains mas arriba --
    # nunca afirma una instalacion que todavia no existe.
    def atl_card(e):
        is_pending = e.get("installs") is None
        n = e.get("installs") or 0
        price_badge = ('<span class="price-badge price-pending">Pending</span>' if is_pending else
                       '<span class="price-badge price-free">Free</span>')
        metrics = ("Pending moderation" if is_pending else
                   "%s %s" % (thousands(n), "install" if n == 1 else "installs"))
        return (
            '<a class="vsx-card atl-card" href="/catalog/atlassian/%s/"%s>'
            '<div class="card-header">%s'
            '%s</div>'
            '<div class="card-top"><div class="card-name">%s</div><div class="card-niche">%s</div></div>'
            '<p class="card-pitch">%s</p>'
            '<div class="card-metrics"><span class="card-dl-wrap">%s</span>'
            '<span class="card-go">Details</span></div></a>'
            % (esc(e.get("name")), date_attr(e.get("publishedDate")), atl_icon_html(e, src.icons["atlassian"]), price_badge,
               esc(e.get("displayName")), esc(e.get("niche")),
               esc(card_text.card_pitch("atlassian", e.get("name"), pitch_text(e.get("pitch")))), metrics))

    html = inject(html, "<!-- PRERENDER:ATLSUB:START -->", "<!-- PRERENDER:ATLSUB:END -->",
                  ("Apps for Jira Cloud, built with the same evidence-driven approach as the rest of the catalog."
                   if not atl else
                   "%s, built with the same evidence-driven approach as the rest of the catalog." % atl_spec_text(atl)),
                  "ATLSUB")
    html = inject(html, "<!-- PRERENDER:ATLGRID:START -->", "<!-- PRERENDER:ATLGRID:END -->",
                  "".join(atl_card(e) for e in atl), "ATLGRID")
    html = inject(html, "<!-- PRERENDER:TABATL:START -->", "<!-- PRERENDER:TABATL:END -->", str(len(atl)), "TABATL")

    # ---- hubs: data/hubs.json (la seccion no existe hasta el primer hub) ----
    hubs_path = ROOT / "data" / "hubs.json"
    hubs = json.loads(hubs_path.read_text(encoding="utf-8")) if hubs_path.exists() else []
    hubs_html = ""
    if hubs:
        hubs_html = (
            '<section class="catalog-hubs" id="hubs" aria-labelledby="hubsTitle"><div class="cv-head"><div>'
            '<p class="cv-eyebrow">Plugin hubs</p><h2 id="hubsTitle">One install for a whole tool family</h2></div></div>'
            '<div class="svc-grid">%s</div></section>' % "".join(
                '<article class="svc-card"><p class="svc-kicker">%d plugins &middot; %s</p><h3>%s</h3><p>%s</p>'
                '<div class="svc-actions"><a class="btn primary" href="%s" target="_blank" rel="noopener" '
                'data-goatcounter-click="out-hub-%s">Get the hub &#8599;</a></div></article>'
                % (len(h.get("plugins", [])), PRICE_LABEL.get(h.get("pricing", "PAID"), "Paid"), esc(h["name"]),
                   esc(h.get("pitch")), esc(h["marketplaceUrl"]), esc(h["slug"]))
                for h in hubs))
    html = inject(html, "<!-- PRERENDER:CATHUBS:START -->", "<!-- PRERENDER:CATHUBS:END -->", hubs_html, "CATHUBS")
    html = iso_figures.inject_or_die(html, "catalog", "catalog/index.html", "build_catalog_grid")

    # 2026-12-06: /catalog/vscode/ and /catalog/atlassian/, derived from the finished catalog page (see platform_pages.py)
    try:
        derived = {key: platform_pages.derive(html, key, items, alternates_html, lang_switch_html)
                   for key, items in (("vscode", vsx), ("atlassian", atl))}
        # 2026-12-09: /catalog/paid/, the JetBrains plugins with a paid or Pro tier (see platform_pages.PAID)
        derived["paid"] = platform_pages.derive_paid(html, src.plugins, alternates_html, lang_switch_html)
    except platform_pages.PlatformPageError as exc:
        die("platform pages: %s" % exc)

    if dry_run:
        # 2026-12-06: this line used an undefined name (active_cats) and every --dry-run crashed here
        print("[dry-run] %d tarjetas, %d paginas de plataforma -- nada escrito" % (len(rows), len(derived)))
        return

    CATALOG_PAGE.write_text(html, encoding="utf-8")
    print("[build_catalog_grid] catalog/index.html: %d tarjetas pre-renderizadas (la tabla la arma catalog.js)" % len(rows))
    for key, page in derived.items():
        cfg = platform_pages.PAID if key == "paid" else platform_pages.PLATFORMS[key]
        out = ROOT / cfg["path"].strip("/") / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page, encoding="utf-8")
        print("[build_catalog_grid] %s" % out.relative_to(ROOT).as_posix())


def main():
    ap = argparse.ArgumentParser(description="Pre-renderiza la grilla/tabla de /catalog/")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    build(dry_run=args.dry_run)


if __name__ == "__main__":
    main()
