#!/usr/bin/env python3
"""Gently sync public ViralStyle storefront products into data/products.json.

Runs once every 24 hours from GitHub Actions. Resumable/incremental: each run
re-checks page 1 (newest products) and continues backfill from
data/sync-state.json. A fetch failure never deletes products and never
advances the cursor past unfetched pages. Pruning requires two complete
catalog cycles where a synced product was absent. Stdlib only.
"""
import argparse, gzip, html, json, re, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from store_common import ROOT, campaign_id, is_excluded, load_json, save_json

CAMPAIGN_RE = re.compile(r'href=["\']((?:https://viralstyle\.com)?/(?:c/[A-Za-z0-9]+|nicolasanna/[a-z0-9-]+)/?)["\']', re.I)
IMG_TAG_RE = re.compile(r'<img\b[^>]*>', re.I)
ATTR_RE = lambda name: re.compile(rf'{name}=["\']([^"\']*)["\']', re.I)
PRICE_RE = re.compile(r'\$\s?(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)')
TAG_RE = re.compile(r'<[^>]+>')
HEADING_RE = re.compile(r'<h[1-6][^>]*>(.*?)</h[1-6]>', re.I | re.S)
TITLE_ATTR_RE = re.compile(r'title=["\']([^"\']+)["\']', re.I)

def clean(text):
    return re.sub(r"\s+", " ", html.unescape(TAG_RE.sub(" ", str(text or "")))).strip()

def normalize_url(url):
    url = html.unescape(str(url or "")).strip()
    if url.startswith("/"):
        url = "https://viralstyle.com" + url
    parts = urllib.parse.urlsplit(url)
    if parts.netloc.lower().removeprefix("www.") != "viralstyle.com":
        return ""
    path = re.sub(r"/+$", "", parts.path)
    if not re.fullmatch(r"/(?:c/[A-Za-z0-9]+|nicolasanna/[a-z0-9-]+)", path, re.I):
        return ""
    return "https://viralstyle.com" + path

def normalize_image(src):
    src = html.unescape(str(src or "")).strip()
    if src.startswith("//"):
        src = "https:" + src
    if src.startswith("data:") or "placeholder" in src.lower() or "blank" in src.lower():
        return ""
    return src

def image_from_tag(tag):
    for attr in ("data-src", "data-lazy-src", "src"):
        m = ATTR_RE(attr).search(tag)
        if m and normalize_image(m.group(1)):
            return normalize_image(m.group(1))
    m = ATTR_RE("srcset").search(tag)
    if m:
        candidates = [part.strip().split()[0] for part in m.group(1).split(",") if part.strip()]
        for candidate in reversed(candidates):
            if normalize_image(candidate):
                return normalize_image(candidate)
    return ""

def humanize_slug(url):
    m = re.search(r"/nicolasanna/([a-z0-9-]+)", url)
    return m.group(1).replace("-", " ").title() if m else ""

def _jsonld_objects(data):
    if isinstance(data, list):
        for item in data:
            yield from _jsonld_objects(item)
    elif isinstance(data, dict):
        if isinstance(data.get("@graph"), list):
            yield from _jsonld_objects(data["@graph"])
        if isinstance(data.get("itemListElement"), list):
            yield from _jsonld_objects(data["itemListElement"])
        if isinstance(data.get("item"), dict):
            yield data["item"]
        else:
            yield data

def _first(value):
    if isinstance(value, list):
        return _first(value[0]) if value else ""
    if isinstance(value, dict):
        return value.get("url") or value.get("contentUrl") or ""
    return value or ""

def parse_storefront_page(page_html):
    """Extract campaign products from one public storefront page."""
    products, seen = [], set()
    for block in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', page_html, re.S | re.I):
        try:
            data = json.loads(html.unescape(block).strip())
        except Exception:
            continue
        for obj in _jsonld_objects(data):
            if not isinstance(obj, dict):
                continue
            url = normalize_url(obj.get("url", ""))
            if not url or url in seen:
                continue
            offers = obj.get("offers", {})
            if isinstance(offers, list):
                offers = offers[0] if offers and isinstance(offers[0], dict) else {}
            if not isinstance(offers, dict):
                offers = {}
            availability = str(offers.get("availability", "")).lower()
            if "outofstock" in availability or "soldout" in availability or "discontinued" in availability:
                continue
            price = offers.get("price", offers.get("lowPrice"))
            try:
                price = float(str(price).replace(",", "")) if price not in (None, "") else None
            except ValueError:
                price = None
            title = clean(obj.get("name", "")) or humanize_slug(url)
            if not title:
                continue
            seen.add(url)
            products.append({"id": campaign_id(url), "title": title, "url": url,
                             "image": normalize_image(_first(obj.get("image", ""))),
                             "price": price, "currency": offers.get("priceCurrency", "USD"),
                             "description": clean(obj.get("description", "")), "source": "viralstyle-sync"})
    matches = list(CAMPAIGN_RE.finditer(page_html))
    for i, m in enumerate(matches):
        url = normalize_url(m.group(1))
        if not url or url in seen:
            continue
        next_start = matches[i + 1].start() if i + 1 < len(matches) else len(page_html)
        window = page_html[m.start():min(next_start, m.end() + 2500)]
        anchor_end = page_html.find("</a>", m.end(), next_start)
        anchor_open_end = page_html.find(">", m.end(), next_start)
        anchor_text = clean(page_html[anchor_open_end + 1:anchor_end]) if anchor_end != -1 and anchor_open_end != -1 else ""
        image, alt = "", ""
        for tag in IMG_TAG_RE.findall(window):
            image = image_from_tag(tag)
            if image:
                alt_m = ATTR_RE("alt").search(tag)
                alt = clean(alt_m.group(1)) if alt_m else ""
                break
        if not image:
            back_start = max(0, m.start() - 1200)
            for tag in reversed(IMG_TAG_RE.findall(page_html[back_start:m.start()])):
                image = image_from_tag(tag)
                if image:
                    alt_m = ATTR_RE("alt").search(tag)
                    alt = clean(alt_m.group(1)) if alt_m else ""
                    break
        if alt.lower() in {"loading animation", "loading", "image", "product image"}:
            alt = ""
        heading = HEADING_RE.search(window)
        title_attr = TITLE_ATTR_RE.search(page_html[m.start():m.end() + 200])
        anchor_title = re.sub(r"(?:Rs|MAD|USD|EUR|\$|€)\s?[\d,]+(?:\.\d{2})?", "", anchor_text).strip(" -")
        title = (alt or (clean(heading.group(1)) if heading else "")
                 or (clean(title_attr.group(1)) if title_attr else "")
                 or (anchor_title if len(anchor_title) > 3 else "")
                 or humanize_slug(url))
        if not title or title.lower() in {"buy now", "view", "shop now", "add to bag"}:
            continue
        price_m = PRICE_RE.search(window)
        seen.add(url)
        products.append({"id": campaign_id(url), "title": title, "url": url, "image": image,
                         "price": float(price_m.group(1).replace(",", "")) if price_m else None,
                         "currency": "USD", "description": "", "source": "viralstyle-sync"})
    return products

def parse_pagination(page_html, store_url):
    """Return sorted page numbers linked from pagination, if present."""
    pages = set()
    pattern = re.compile(re.escape(store_url.rstrip("/")) + r"/(\d+)", re.I)
    for m in pattern.finditer(page_html or ""):
        pages.add(int(m.group(1)))
    return sorted(pages)

def merge_products(existing, found, exclusions, today):
    """Merge found products into existing list. Returns (products, stats, seen_urls)."""
    by_url = {}
    for p in existing:
        url = normalize_url(p.get("url", "")) or p.get("url", "")
        if url:
            q = dict(p); q["url"] = url; by_url[url] = q
    added = updated = excluded = 0
    seen_urls = set()
    for prod in found:
        prod = dict(prod)
        prod["url"] = normalize_url(prod.get("url", ""))
        if not prod["url"] or not prod.get("title"):
            continue
        if is_excluded(prod, exclusions):
            excluded += 1
            continue
        seen_urls.add(prod["url"])
        old = by_url.get(prod["url"])
        if old:
            changed = False
            for key in ("title", "image", "price", "description", "currency"):
                if prod.get(key) not in (None, "") and prod[key] != old.get(key):
                    old[key] = prod[key]; changed = True
            old["last_seen"] = today
            updated += int(changed)
        else:
            prod["first_seen"] = prod["last_seen"] = today
            by_url[prod["url"]] = prod
            added += 1
    products = [p for p in by_url.values() if not is_excluded(p, exclusions)]
    products.sort(key=lambda p: (p.get("first_seen", ""), p.get("title", "")), reverse=True)
    return products, {"added": added, "updated": updated, "excluded": excluded}, seen_urls

def prune_absent(products, seen_cycle, absent_streak):
    streak = dict(absent_streak or {})
    kept = []
    for p in products:
        url = p["url"]
        if url in seen_cycle:
            streak.pop(url, None); kept.append(p)
        else:
            streak[url] = streak.get(url, 0) + 1
            if streak[url] >= 2 and p.get("source") == "viralstyle-sync":
                streak.pop(url, None)
            else:
                kept.append(p)
    return kept, streak

def fetch(url, cfg):
    req = urllib.request.Request(url, headers={"User-Agent": cfg["sync"]["user_agent"],
                                                "Accept-Encoding": "gzip", "Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=cfg["sync"]["timeout_seconds"]) as resp:
        raw = resp.read()
        if resp.headers.get("Content-Encoding") == "gzip":
            raw = gzip.decompress(raw)
        return raw.decode("utf-8", "replace")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-pages", type=int, default=None)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    cfg = load_json("config.json", {})
    exclusions = load_json("data/exclusions.json", {})
    catalog = load_json("data/products.json", {"products": []})
    state = load_json("data/sync-state.json", {"next_page": 1, "seen_in_cycle": [], "absent_streak": {}})
    products = catalog.get("products", [])
    today = datetime.now(timezone.utc).date().isoformat()
    max_pages = max(1, args.max_pages or cfg["sync"]["max_pages_per_run"])
    cursor = max(1, int(state.get("next_page", 1)))
    pages = [1] + [p for p in range(cursor, cursor + max_pages) if p != 1][:max_pages - 1]
    seen_cycle = set(state.get("seen_in_cycle", []))
    totals = {"added": 0, "updated": 0, "excluded": 0}
    fetched = 0
    cycle_complete = False
    last_fetched_page = None
    for page in pages:
        url = f"{cfg['viralstyle_store_url']}/{page}?_escaped_fragment_="  # public prerendered HTML (SPA shell has no products)
        try:
            page_html = fetch(url, cfg)
        except urllib.error.HTTPError as e:
            print(f"page {page}: HTTP {e.code} — stopping this run, catalog and cursor preserved")
            if e.code in (404, 410) and page > 1 and fetched:
                cycle_complete = True
            break
        except Exception as e:
            print(f"page {page}: fetch failed ({e}) — stopping, catalog and cursor preserved")
            break
        found = parse_storefront_page(page_html)
        print(f"page {page}: {len(found)} campaign links")
        if not found:
            if page > 1 and fetched:
                cycle_complete = True
            else:
                print("page 1 returned no products; treating as fetch/parser failure, nothing pruned")
            break
        fetched += 1
        last_fetched_page = page
        products, stats, seen = merge_products(products, found, exclusions, today)
        seen_cycle |= seen
        for k in totals:
            totals[k] += stats[k]
        if page != pages[-1]:
            time.sleep(cfg["sync"]["request_delay_seconds"])
    if cycle_complete:
        products, streak = prune_absent(products, seen_cycle, state.get("absent_streak", {}))
        state["absent_streak"] = streak
        seen_cycle = set()
        cursor = 1
    elif last_fetched_page is not None:
        # Advance only past pages actually fetched. Page 1 alone does not move backfill cursor.
        backfill_fetched = [p for p in pages[:fetched] if p != 1]
        cursor = (max(backfill_fetched) + 1) if backfill_fetched else cursor
    # else: cursor unchanged on total fetch failure.
    state.update({"next_page": cursor, "seen_in_cycle": sorted(seen_cycle),
                  "last_run": datetime.now(timezone.utc).isoformat(),
                  "cycle_complete": cycle_complete, "fetched_pages_last_run": fetched})
    print(f"fetched_pages={fetched} added={totals['added']} updated={totals['updated']} "
          f"excluded={totals['excluded']} total={len(products)} next_page={cursor} cycle_complete={cycle_complete}")
    if fetched == 0:
        print("No pages fetched; catalog left untouched.")
        return 2
    if not args.dry_run:
        save_json("data/products.json", {"generated_at": datetime.now(timezone.utc).isoformat(),
                                        "source": "viralstyle-public-storefront-sync", "products": products})
        save_json("data/sync-state.json", state)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
