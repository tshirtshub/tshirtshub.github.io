#!/usr/bin/env python3
"""Gently sync public ViralStyle storefront products into data/products.json.

Resumable/incremental: each run re-checks page 1 (newest products) and then
continues the backfill from data/sync-state.json. Nothing is deleted on a
partial run; a product is only pruned after two complete catalog cycles in
which it was absent. Stdlib only, no API keys, no paid services.
"""
import argparse, gzip, html, json, re, sys, time, urllib.error, urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from store_common import ROOT, campaign_id, is_excluded, load_json, save_json

CAMPAIGN_RE = re.compile(r'href=["\']((?:https://viralstyle\.com)?/(?:c/[A-Za-z0-9]+|nicolasanna/[a-z0-9-]+))["\']', re.I)
IMG_RE = re.compile(r'<img[^>]+(?:src|data-src)=["\']([^"\']+)["\'][^>]*>', re.I)
ALT_RE = re.compile(r'alt=["\']([^"\']*)["\']', re.I)
PRICE_RE = re.compile(r'\$\s?(\d{1,3}(?:\.\d{2})?)')
TAG_RE = re.compile(r'<[^>]+>')

def clean(text):
    return re.sub(r"\s+", " ", html.unescape(TAG_RE.sub(" ", text or ""))).strip()

def humanize_slug(url):
    m = re.search(r"/nicolasanna/([a-z0-9-]+)", url)
    return m.group(1).replace("-", " ").title() if m else ""

def parse_storefront_page(page_html):
    """Extract campaign products from one public storefront page."""
    products, seen = [], set()
    # JSON-LD first (most reliable when present)
    for block in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', page_html, re.S | re.I):
        try:
            data = json.loads(html.unescape(block))
        except Exception:
            continue
        items = data if isinstance(data, list) else data.get("itemListElement", [data])
        for item in items:
            obj = item.get("item", item) if isinstance(item, dict) else {}
            url = obj.get("url", "")
            if "viralstyle.com" not in url or url in seen:
                continue
            offers = obj.get("offers", {}) if isinstance(obj.get("offers", {}), dict) else {}
            price = offers.get("price")
            seen.add(url)
            products.append({"id": campaign_id(url), "title": clean(obj.get("name", "")),
                             "url": url, "image": obj.get("image", "") if isinstance(obj.get("image", ""), str) else "",
                             "price": float(price) if price else None, "currency": offers.get("priceCurrency", "USD"),
                             "description": clean(obj.get("description", "")), "source": "viralstyle-sync"})
    # Anchor scan with a surrounding window for image/price/title
    for m in CAMPAIGN_RE.finditer(page_html):
        path = m.group(1)
        url = path if path.startswith("http") else "https://viralstyle.com" + path
        if url in seen:
            continue
        window = page_html[m.start(): m.end() + 2500]
        anchor_end = page_html.find("</a>", m.end())
        anchor_text = clean(page_html[m.end():anchor_end]) if anchor_end != -1 else ""
        img = IMG_RE.search(window)
        if not img:  # image may sit just before the link in some card layouts
            back = list(IMG_RE.finditer(page_html[max(0, m.start() - 1200):m.start()]))
            img = back[-1] if back else None
        image, alt = "", ""
        if img:
            image = html.unescape(img.group(1))
            alt_m = ALT_RE.search(img.group(0))
            alt = clean(alt_m.group(1)) if alt_m else ""
        title = alt or (anchor_text if len(anchor_text) > 3 and "$" not in anchor_text else "") or humanize_slug(url)
        if not title:
            continue  # bare /c/ID with no verified title: skip rather than invent
        price_m = PRICE_RE.search(window)
        seen.add(url)
        products.append({"id": campaign_id(url), "title": title, "url": url, "image": image,
                         "price": float(price_m.group(1)) if price_m else None, "currency": "USD",
                         "description": "", "source": "viralstyle-sync"})
    return products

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
    by_url = {p["url"]: p for p in catalog.get("products", [])}
    today = datetime.now(timezone.utc).date().isoformat()
    max_pages = args.max_pages or cfg["sync"]["max_pages_per_run"]
    pages = [1]
    cursor = int(state.get("next_page", 1))
    while len(pages) < max_pages:
        if cursor != 1:
            pages.append(cursor)
        cursor += 1
    seen_cycle = set(state.get("seen_in_cycle", []))
    added = updated = excluded = fetched = 0
    cycle_complete = False
    for page in pages:
        url = f"{cfg['viralstyle_store_url']}/{page}"
        try:
            page_html = fetch(url, cfg)
        except urllib.error.HTTPError as e:
            print(f"page {page}: HTTP {e.code} — stopping this run, state preserved")
            if e.code in (404, 410):
                cycle_complete = True
            break
        except Exception as e:
            print(f"page {page}: fetch failed ({e}) — stopping, state preserved")
            break
        fetched += 1
        found = parse_storefront_page(page_html)
        print(f"page {page}: {len(found)} campaign links")
        if not found and page > 1:
            cycle_complete = True
            break
        for prod in found:
            if is_excluded(prod, exclusions):
                excluded += 1
                continue
            seen_cycle.add(prod["url"])
            old = by_url.get(prod["url"])
            if old:
                changed = False
                for key in ("title", "image", "price", "description"):
                    if prod.get(key) and prod[key] != old.get(key):
                        old[key] = prod[key]; changed = True
                old["last_seen"] = today
                updated += int(changed)
            else:
                prod["first_seen"] = prod["last_seen"] = today
                by_url[prod["url"]] = prod
                added += 1
        time.sleep(cfg["sync"]["request_delay_seconds"])
    # Prune only after complete cycles, twice absent
    if cycle_complete:
        streak = state.get("absent_streak", {})
        for url in list(by_url):
            if url in seen_cycle:
                streak.pop(url, None)
            else:
                streak[url] = streak.get(url, 0) + 1
                if streak[url] >= 2 and by_url[url].get("source") == "viralstyle-sync":
                    del by_url[url]; streak.pop(url, None)
        state["absent_streak"] = streak
        seen_cycle = set()
        cursor = 1
    products = [p for p in by_url.values() if not is_excluded(p, exclusions)]
    products.sort(key=lambda p: (p.get("first_seen", ""), p.get("title", "")), reverse=True)
    state.update({"next_page": cursor, "seen_in_cycle": sorted(seen_cycle),
                  "last_run": datetime.now(timezone.utc).isoformat(), "cycle_complete": cycle_complete})
    print(f"fetched_pages={fetched} added={added} updated={updated} excluded={excluded} total={len(products)} next_page={cursor}")
    if not args.dry_run:
        save_json("data/products.json", {"generated_at": datetime.now(timezone.utc).isoformat(),
                                        "source": "viralstyle-public-storefront-sync", "products": products})
        save_json("data/sync-state.json", state)

if __name__ == "__main__":
    main()
