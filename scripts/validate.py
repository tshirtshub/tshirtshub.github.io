#!/usr/bin/env python3
"""Validate catalog, generated pages, internal links, sitemap, schema, SEO uniqueness."""
import json, re, sys
from pathlib import Path
from urllib.parse import urlsplit
sys.path.insert(0, str(Path(__file__).resolve().parent))
from store_common import PRODUCT_TYPE_ORDER, ROOT, clean_products, content_blocked, is_excluded, load_json, product_types, slugify

def main():
    cfg = load_json("config.json", {})
    base = cfg.get("base_url", "").rstrip("/")
    pin_url = cfg.get("pinterest_url", "")
    google_verification = cfg.get("google_site_verification", "")
    exclusions = load_json("data/exclusions.json", {})
    products = load_json("data/products.json", {"products": []})["products"]
    errors, warnings = [], []
    seen_urls = set()
    kept, removed = clean_products(products, exclusions)
    if len(kept) != len(products):
        errors.append(f"catalog violates final rules: {[(x.get('title'), r) for x, r in removed[:5]]}")
    for p in products:
        if is_excluded(p, exclusions) or content_blocked(p):
            errors.append(f"excluded product present: {p['url']}")
        if not p.get("title") or not p.get("url", "").startswith("https://viralstyle.com/"):
            errors.append(f"bad product record: {p}")
        if not str(p.get("image") or "").startswith("https://"):
            errors.append(f"product without real image: {p.get('url')}")
        if p.get("url") in seen_urls:
            errors.append(f"duplicate product url: {p['url']}")
        seen_urls.add(p.get("url"))
    dist = ROOT / "dist"
    for name in ("index.html", "shop/index.html", "categories/index.html", "about/index.html",
                 "404.html", "sitemap.xml", "sitemap-pages.xml", "sitemap-products.xml", "sitemap-images.xml", "sitemap.txt", "feed.xml", "robots.txt", "manifest.webmanifest",
                 "assets/style.css", "assets/app.js", "assets/favicon.svg", "assets/og-image.jpg",
                 "assets/icon-192.png", "assets/icon-512.png", "assets/apple-touch-icon.png"):
        if not (dist / name).exists():
            errors.append(f"missing dist/{name}")
    html_files = sorted(dist.rglob("*.html")) if dist.exists() else []
    product_pages = list((dist / "products").glob("*/index.html")) if (dist / "products").exists() else []
    if len(product_pages) != len(products):
        errors.append(f"product pages {len(product_pages)} != products {len(products)}")
    # Internal links + canonical + titles/descriptions uniqueness + schema parse
    titles, descs = {}, {}
    internal_links = 0
    for page in html_files:
        text = page.read_text(encoding="utf-8")
        rel = "/" + str(page.relative_to(dist)).replace("index.html", "").replace("\\", "/")
        title_m = re.search(r"<title>(.*?)</title>", text, re.S)
        desc_m = re.search(r'<meta name="description" content="(.*?)"', text)
        if not title_m or not desc_m:
            errors.append(f"missing title/description: {rel}")
        else:
            for label, value, store in (("title", title_m.group(1), titles), ("description", desc_m.group(1), descs)):
                if value in store and "404" not in rel:
                    errors.append(f"duplicate {label}: {rel} and {store[value]}")
                store[value] = rel
            if len(desc_m.group(1)) > 170:
                warnings.append(f"long meta description ({len(desc_m.group(1))}): {rel}")
            if len(desc_m.group(1)) < 50:
                warnings.append(f"short meta description ({len(desc_m.group(1))}): {rel}")
        canon_m = re.search(r'<link rel="canonical" href="(.*?)"', text)
        if rel == "/404.html":
            if canon_m:
                errors.append("404 page must not declare a canonical")
            if 'name="robots" content="noindex' not in text:
                errors.append("404 page must be noindex")
        elif not canon_m or canon_m.group(1) != base + rel:
            errors.append(f"canonical mismatch {rel}: {canon_m.group(1) if canon_m else None} != {base + rel}")
        if text.count("<h1") != 1:
            errors.append(f"expected exactly one h1 in {rel}, found {text.count('<h1')}")
        for img in re.findall(r"<img\b[^>]*>", text):
            if 'alt="' not in img:
                errors.append(f"img without alt in {rel}: {img[:80]}")
            if 'width="' not in img or 'height="' not in img:
                errors.append(f"img without dimensions (layout shift) in {rel}: {img[:80]}")
        for tag in ('property="og:title"', 'property="og:description"', 'property="og:url"',
                    'property="og:image"', 'property="og:image:alt"', 'name="twitter:card"',
                    'name="twitter:image"', 'name="twitter:image:alt"',
                    'rel="preconnect" href="https://assets.viralstyle.com"'):
            if tag not in text:
                errors.append(f"missing {tag} in {rel}")
        if "{''.join" in text or "every 24 hours" in text or "synced daily" in text or "showing first 96" in text:
            errors.append(f"stale/template-leak copy in {rel}")
        if pin_url and "pinterest.com" in text and pin_url not in text:
            errors.append(f"Pinterest link is not the configured Created URL in {rel}")
        if 'href="https://www.pinterest.com/TshirtsHub212/"' in text:
            errors.append(f"Pinterest link points at profile root, not Created tab, in {rel}")
        for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
            try:
                json.loads(block)
            except Exception as e:
                errors.append(f"invalid JSON-LD in {rel}: {e}")
        for href in re.findall(r'(?:href|src)="(/[^"#]*)"', text):
            internal_links += 1
            target = urlsplit(href).path
            fs = dist / target.lstrip("/")
            if target.endswith("/"):
                fs = fs / "index.html"
            if not fs.exists():
                errors.append(f"broken internal link {href} in {rel}")
        for bad in exclusions.get("campaign_ids", []):
            if f"/c/{bad}" in text:
                errors.append(f"excluded id {bad} in {rel}")
    # Sitemap targets exist (sitemap.xml is an index of two children)
    sitemap = (dist / "sitemap.xml").read_text(encoding="utf-8") if (dist / "sitemap.xml").exists() else ""
    if "<sitemapindex" not in sitemap:
        errors.append("sitemap.xml must be a sitemap index")
    for child in ("sitemap-pages.xml", "sitemap-products.xml", "sitemap-images.xml"):
        if f"{base}/{child}" not in sitemap:
            errors.append(f"sitemap index missing {child}")
        if not (dist / child).exists():
            errors.append(f"missing {child}")
    child_xml = "".join((dist / c).read_text(encoding="utf-8")
                        for c in ("sitemap-pages.xml", "sitemap-products.xml")
                        if (dist / c).exists())
    locs = re.findall(r"<loc>(.*?)</loc>", child_xml)
    if len(locs) != len(set(locs)):
        errors.append("duplicate sitemap URLs")
    for loc in locs:
        if not loc.startswith(base + "/"):
            errors.append(f"sitemap URL outside base: {loc}")
            continue
        target = loc[len(base):]
        fs = dist / target.lstrip("/")
        if target.endswith("/"):
            fs = fs / "index.html"
        if not fs.exists():
            errors.append(f"sitemap target missing: {loc}")
    for lm in re.findall(r"<lastmod>(.*?)</lastmod>", sitemap + child_xml):
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", lm):
            errors.append(f"bad sitemap lastmod: {lm}")
    robots = (dist / "robots.txt").read_text(encoding="utf-8") if (dist / "robots.txt").exists() else ""
    if f"Sitemap: {base}/sitemap.xml" not in robots:
        errors.append("robots.txt missing sitemap.xml line")
    if "sitemap.txt" in robots or "feed.xml" in robots:
        errors.append("robots.txt must advertise only sitemap.xml (txt/feed muddy GSC fetch status)")
    if any("/page/" in loc for loc in locs):
        errors.append("sitemap must not contain pagination URLs")
    txt_locs = [x for x in ((dist / "sitemap.txt").read_text(encoding="utf-8").splitlines()
                            if (dist / "sitemap.txt").exists() else []) if x]
    if txt_locs != locs:
        errors.append("sitemap.txt URLs differ from sitemap.xml")
    feed = (dist / "feed.xml").read_text(encoding="utf-8") if (dist / "feed.xml").exists() else ""
    feed_locs = re.findall(r'<entry>.*?<link href="(.*?)" rel="alternate"/>', feed, re.S)
    if feed_locs != locs:
        errors.append("feed.xml URLs differ from sitemap.xml")
    if (dist / "search-index.json").exists():
        errors.append("search-index.json must not be generated (search removed)")
    type_counts = {}
    for prod in products:
        for typ in product_types(prod):
            type_counts[typ] = type_counts.get(typ, 0) + 1
    for typ, count in type_counts.items():
        page = dist / "types" / slugify(typ) / "index.html"
        if not page.exists():
            errors.append(f"missing product-type page: {typ}")
        elif f"<h1>Graphic {typ}</h1>" not in page.read_text(encoding="utf-8"):
            errors.append(f"product-type page count mismatch: {typ} expected {count}")
    for page in html_files:
        text = page.read_text(encoding="utf-8")
        rel = "/" + str(page.relative_to(dist)).replace("index.html", "").replace("\\", "/")
        for bad in ('id="search"', 'type="search"', "SearchAction", "search-index.json", "/shop/?q="):
            if bad in text:
                errors.append(f"search remnant {bad} in {rel}")
    home = (dist / "index.html").read_text(encoding="utf-8") if (dist / "index.html").exists() else ""
    for needle in ("Enter Shop", pin_url, "Product type", "Design theme", "Welcome to", "All designs", "My Pins",
                   "updated regularly", 'role="dialog"', 'id="enter-shop"', 'data-catalog-src="/assets/catalog.json?v=',
                   'id="product-type"', 'id="category"', 'id="load-more"'):
        if needle not in home:
            errors.append(f"homepage missing: {needle}")
    if google_verification:
        exact_meta = f'<meta name="google-site-verification" content="{google_verification}" />'
        if exact_meta not in home.split("</head>", 1)[0]:
            errors.append("homepage missing exact Google Search Console verification meta in head")
    catalog_json = dist / "assets/catalog.json"
    if not catalog_json.exists() or len(json.loads(catalog_json.read_text(encoding="utf-8"))) != len(products):
        errors.append("assets/catalog.json does not contain every product")
    if len(home.encode()) > 150_000:
        errors.append("homepage HTML too heavy (catalog must stay in lazy catalog.json)")
    for needle in (f'property="og:image" content="{base}/assets/og-image.jpg"',
                   'property="og:image:type" content="image/jpeg"',
                   'property="og:image:width" content="1200"',
                   'property="og:image:height" content="630"',
                   f'name="twitter:image" content="{base}/assets/og-image.jpg"'):
        if needle not in home:
            errors.append(f"homepage missing OG banner meta: {needle}")
    shop = (dist / "shop/index.html").read_text(encoding="utf-8") if (dist / "shop/index.html").exists() else ""
    for needle in ('id="product-type"', 'id="category"', 'id="count"', 'aria-live="polite"',
                   'data-catalog-src="/assets/catalog.json?v=', 'id="reset-filters"', 'id="load-more"', '>Clear</button>', 'Load more designs'):
        if needle not in shop:
            errors.append(f"shop page missing {needle}")
    app_js = (dist / "assets/app.js").read_text(encoding="utf-8") if (dist / "assets/app.js").exists() else ""
    if "product_types" not in app_js or ".includes(typeVal)" not in app_js:
        errors.append("shop type filter does not filter by available product_types")
    splash_sub = re.search(r'class="splash-sub"[^>]*>([^<]*)<', home)
    if splash_sub and any(ch.isdigit() for ch in splash_sub.group(1)):
        errors.append("welcome splash must not show a product count (sync changes it)")
    for rel_page in ("index.html", "shop/index.html", "categories/index.html", "about/index.html", "404.html"):
        txt = (dist / rel_page).read_text(encoding="utf-8") if (dist / rel_page).exists() else ""
        if re.search(r"\b\d+ designs\b|Showing \d+ of \d+|Shop all \d+|class=\"chip\"[^>]*>[^<]*\(\d+\)|sort by price", txt):
            errors.append(f"visible product count must not show in {rel_page} (sync changes it)")
    if "sessionStorage" not in app_js or "th-splash-seen" not in app_js:
        errors.append("welcome splash must show only on first entry per session (sessionStorage flag)")
    if "th-favorites" not in app_js or "th-recent" not in app_js:
        errors.append("favorites/recently-viewed local storage missing")
    nav_m = re.search(r'<nav aria-label="Main">(.*?)</nav>', home)
    nav_links = re.findall(r">([^<]+)</a>", nav_m.group(1)) if nav_m else []
    if nav_links != ["Shop", "Categories", "Contact", "About"]:
        errors.append(f"top nav must be Shop/Categories/Contact/About (no Home, About last), got {nav_links}")
    for rel_page in ("index.html", "contact/index.html", "shop/index.html"):
        txt = (dist / rel_page).read_text(encoding="utf-8") if (dist / rel_page).exists() else ""
        if 'id="splash"' not in txt or 'id="enter-shop"' not in txt or "Welcome to" not in txt:
            errors.append(f"welcome splash must be first on {rel_page}")
        if txt.find('id="splash"') > txt.find("<header>"):
            errors.append(f"welcome splash must precede header on {rel_page}")
    if "/assets/app.js?v=" not in home or "/assets/style.css?v=" not in home:
        errors.append("homepage assets are not cache-busted")
    if "no-image" in app_js or any("no-image" in page.read_text(encoding="utf-8") for page in html_files):
        errors.append("placeholder no-image card present (final rules require real images)")
    if shop.count("dd-option") < 5 or "filter-chip" in shop:
        errors.append("shop category filter has too few options (template leak?)")
    buy_links = 0
    for page in product_pages:
        text = page.read_text(encoding="utf-8")
        if ("Buy this design on ViralStyle" not in text and "View on ViralStyle" not in text) or "application/ld+json" not in text:
            errors.append(f"product page missing buy link/schema: {page}")
        if '"@type": "Product"' not in text or '"@type": "BreadcrumbList"' not in text:
            errors.append(f"product page missing Product/Breadcrumb schema: {page}")
        if 'property="og:type" content="product"' not in text:
            errors.append(f"product page missing og:type=product: {page}")
        buy = re.search(r'<a class="btn" href="(https://viralstyle\.com/[^"]+)" rel="nofollow sponsored noopener" target="_blank" aria-label="(?:Buy|View) [^"]* on ViralStyle \(opens in a new tab\)">(?:Buy this design|View on ViralStyle)', text)
        if not buy:
            errors.append(f"product page buy link missing/unsafe rel: {page}")
        buy_links += text.count("Buy this design on ViralStyle") + text.count(">View on ViralStyle</a>")
    print(f"products={len(products)} types={type_counts} html_pages={len(html_files)} product_pages={len(product_pages)} "
          f"buy_links={buy_links} sitemap_urls={len(locs)} internal_links={internal_links} warnings={len(warnings)}")
    for w in warnings:
        print("WARN:", w)
    if errors:
        print("\n".join("ERROR: " + e for e in errors[:50]))
        return 1
    print("VALIDATION OK")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
