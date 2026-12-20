#!/usr/bin/env python3
"""Fast incremental sync: discovery diff + verification cache +
bounded parallel checks (only new/changed/stale candidates each hour).
Gently sync public ViralStyle storefront products into data/products.json.

Runs every hour from GitHub Actions. Resumable/incremental: each run
re-checks page 1 (newest products) and continues backfill from
data/sync-state.json. A fetch failure never deletes products and never
advances the cursor past unfetched pages. Pruning requires two complete
catalog cycles where a synced product was absent. Stdlib only.
"""
import argparse, gzip, html, http.cookiejar, json, re, sys, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from store_common import ROOT, campaign_id, categorize, clean_products, is_excluded, load_json, product_slug_from_url, product_type_from_name, quality_reason, save_json, sort_newest_first

CAMPAIGN_RE = re.compile(r'href=["\']((?:https://viralstyle\.com)?/(?:c/[A-Za-z0-9]+|nicolasanna/[A-Za-z0-9-]+)/?)["\']', re.I)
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
    if not re.fullmatch(r"/(?:c/[A-Za-z0-9]+|nicolasanna/[A-Za-z0-9-]+)", path):
        return ""
    return "https://viralstyle.com" + path

def normalize_image(src):
    src = html.unescape(str(src or "")).strip()
    if src.startswith("//"):
        src = "https:" + src
    if src.startswith("data:") or "placeholder" in src.lower() or "blank" in src.lower() or "icon-thumbnails" in src.lower() or "shirt_render" in src.lower() or ("pinimg.com" in src.lower() and src.lower().split("?")[0].endswith(".gif")):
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
            status = "ENDED" if any(x in availability for x in ("outofstock","soldout","discontinued")) else "ONLINE"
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
                             "price": price, "currency": offers.get("priceCurrency", "USD"), "status": status,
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

API_BASE = "https://api.customers.viralstyle.com/api/v3"

def collection_slugs(cfg):
    """Public ViralStyle collection slugs to sync (direct route).

    No unauthenticated seller/all-campaigns endpoint exists (probed
    2026-12-15: /public/clients/nicolasanna 422, .../collections and
    .../stores 404, marketplace has no creator filter, no seller
    sitemap/feed). The closest direct route is the public collection
    campaigns API, so sync every collection listed in config:
    adding campaigns to any listed public collection (or adding a new
    collection URL to viralstyle_store_urls) imports them next run.
    """
    urls = list(cfg.get("viralstyle_store_urls") or [])
    if cfg.get("viralstyle_store_url"):
        urls.append(cfg["viralstyle_store_url"])
    slugs = []
    for url in urls:
        slug = str(url).rstrip("/").rsplit("/", 1)[-1]
        if slug and slug not in slugs:
            slugs.append(slug)
    return slugs

def parse_collection_api(payload):
    """Products from ViralStyle public collection API (exact price/image/uri)."""
    items = ((payload.get("data") or {}).get("_embedded") or {}).get("items") or []
    out=[]
    for it in items:
        url=normalize_url(it.get("uri",""))
        if not url or not it.get("name"): continue
        price=it.get("selling_price")
        out.append({"id":campaign_id(url),"title":clean(it["name"]),"url":url,
                    "image":normalize_image(it.get("preview_image","")),
                    "price":float(price) if price not in (None,"") else None,
                    "currency":"USD","description":"","source":"viralstyle-collection",
                    "status":str(it.get("status") or "ONLINE").upper()})
    return out

def parse_campaign_api(payload):
    """One nicolasanna campaign in any status (ended included)."""
    d=payload.get("data") or {}
    url=normalize_url(d.get("url",""))
    if not url.startswith("https://viralstyle.com/nicolasanna/") or d.get("copyright_violation"):
        return None
    products=d.get("products") or []
    product=next((x for x in products if any(c.get("is_default") for c in x.get("colors") or [])), products[0] if products else {})
    colors=product.get("colors") or []
    color=next((c for c in colors if c.get("is_default")), colors[0] if colors else {})
    side=str(product.get("default_side") or "FRONT").lower()
    image=color.get(side+"_url") or color.get("front_url") or color.get("back_url") or ""
    if not normalize_image(image):
        # Some old campaigns only expose a generic render icon on the default
        # product; search every product/colour for a real campaign mockup.
        image=""
        for alt_product in products:
            for alt_color in alt_product.get("colors") or []:
                for key in ("front_url","back_url"):
                    if normalize_image(alt_color.get(key,"")):
                        image=alt_color[key]; break
                if image: break
            if image: break
    images={}
    for item in products:
        typ=product_type_from_name(item.get("name",""), item.get("product_group",""))
        if not typ or typ in images: continue
        item_side=str(item.get("default_side") or "FRONT").lower()
        item_colors=sorted(item.get("colors") or [], key=lambda c: not c.get("is_default"))
        for item_color in item_colors:
            item_image=item_color.get(item_side+"_url") or item_color.get("front_url") or item_color.get("back_url") or ""
            if normalize_image(item_image):
                images[typ]=normalize_image(item_image);break
    if not normalize_image(image) and images:
        image=next(iter(images.values()))
    alt=normalize_url(d.get("alternate_url",""))
    return {"id":campaign_id(url),"alt_id":campaign_id(alt) if alt else "","title":clean(d.get("name","")),
            "product_type":product_type_from_name(product.get("name",""), product.get("product_group","")) or "Other Products",
            "product_types":list(dict.fromkeys(filter(None,(product_type_from_name(x.get("name",""), x.get("product_group","")) for x in products)))) or ["Other Products"],
            "product_name":clean(product.get("name","")), "images":images, "status":str(d.get("status") or "ONLINE").upper(),
            "url":url,"image":normalize_image(image),
            "price":float(product["selling_price"]) if product.get("selling_price") not in (None,"") else None,
            "currency":"USD","description":clean(d.get("description","")),"source":"viralstyle-known"}

def slug_from_campaign_html(page_html):
    text = page_html or ""
    m = re.search(r'property="og:url"[^>]+content="https://viralstyle\.com/nicolasanna/([A-Za-z0-9-]+)', text)
    if m:
        return m.group(1).rstrip(".")
    m = re.search(r"(?:viralstyle\.com)?/nicolasanna/([A-Za-z0-9-]+)", text)
    return m.group(1).rstrip(".") if m else ""

def campaign_page_reason(page_html):
    """Copyright/ended marker in a prerendered campaign page, else ''."""
    text = clean(page_html).lower()
    if "copyright violation" in text and "removed due to potentially infringing" in text:
        return "copyright-removed"
    if "campaign ended" in text:
        return "broken-or-ended-link"
    return ""

def merge_products(existing, found, exclusions, today, now_iso=None):
    """Merge found products into existing list. Returns (products, stats, seen_urls)."""
    by_url = {}
    alias = {}
    for p in existing:
        url = normalize_url(p.get("url", "")) or p.get("url", "")
        if url:
            q = dict(p); q["url"] = url; by_url[url] = q
            alias[campaign_id(url)] = url
            if q.get("alt_id"): alias[q["alt_id"]] = url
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
        old_url = alias.get(prod.get("alt_id") or "") or alias.get(campaign_id(prod["url"])) or prod["url"]
        old = by_url.get(old_url)
        if old and old_url != prod["url"]:
            by_url.pop(old_url, None); old["url"] = prod["url"]; by_url[prod["url"]] = old
        if old:
            changed = False
            # Pinterest is the primary discovery/image source, but richer
            # ViralStyle API data wins where it already exists. Pin data
            # only fills gaps on an existing product.
            keys=("title", "image", "description") if prod.get("source")=="pinterest-board" else (
                "title", "image", "price", "description", "currency", "alt_id", "source",
                "product_type", "product_types", "product_name", "images", "status", "last_verified")
            for key in keys:
                if prod.get(key) not in (None, "") and prod[key] != old.get(key):
                    if prod.get("source")=="pinterest-board" and old.get(key) not in (None, ""):
                        continue
                    old[key] = prod[key]; changed = True
            if prod.get("source")=="pinterest-board" and not old.get("images") and old.get("image"):
                old["images"]={old.get("product_type") or "Other Products":old["image"]}
            if prod.get("pin_position") is not None:
                old["pin_position"] = prod["pin_position"]
                # Board order IS newest-first: re-derive sort_at from the
                # current pin position every sync. Previously only new
                # products got this, so a pin whose catalog URL differs
                # (slug vs /c/ id) looked "newly pinned" every run and old
                # shirts kept jumping to the front, burying real new pins.
                if now_iso:
                    old["sort_at"] = (datetime.fromisoformat(now_iso)
                                      - timedelta(seconds=prod["pin_position"])).isoformat()
            old["last_seen"] = today
            updated += int(changed)
        else:
            prod["first_seen"] = prod["last_seen"] = today
            # Pin-sourced: rank by board position so an old pin discovered
            # late does not jump ahead of genuinely newer pins.
            if now_iso and isinstance(prod.get("pin_position"), int):
                prod["sort_at"] = (datetime.fromisoformat(now_iso)
                                   - timedelta(seconds=prod["pin_position"])).isoformat()
            else:
                prod["sort_at"] = now_iso or today
            by_url[prod["url"]] = prod
            alias[campaign_id(prod["url"])] = prod["url"]
            if prod.get("alt_id"): alias[prod["alt_id"]] = prod["url"]
            added += 1
    products = [p for p in by_url.values() if not is_excluded(p, exclusions)]
    products = sort_newest_first(products)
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
            if streak[url] >= 2 and p.get("source") in ("viralstyle-sync", "viralstyle-collection"):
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

def fetch_json(url, cfg, token=""):
    headers={"User-Agent":cfg["sync"]["user_agent"],"Accept":"application/json","Content-Type":"application/json",
             "Origin":"https://viralstyle.com","Referer":"https://viralstyle.com/"}
    if token: headers["Authorization"]="Bearer "+token
    req=urllib.request.Request(url,headers=headers)
    with urllib.request.urlopen(req,timeout=cfg["sync"]["timeout_seconds"]) as resp:
        return json.loads(resp.read().decode("utf-8","replace"))

def public_token(cfg):
    payload=fetch_json(API_BASE+"/token",cfg)
    data=payload.get("data") or {}
    return data.get("token") or data.get("jwt") or payload.get("jwt") or ""

PINTEREST_BOARD_ID = "860820984966191853"
PINTEREST_BOARD_URL = "https://www.pinterest.com/TshirtsHub212/t-shirts-hub/"

def parse_pinterest_pins(pins):
    """ViralStyle campaign candidates from public Pinterest board pin links."""
    out, seen = [], set()
    for pin in pins or []:
        url = normalize_url(html.unescape(str((pin or {}).get("link") or "")).split("?")[0])
        if not url or url in seen:
            continue
        m = re.search(r"viralstyle\.com/c/([A-Za-z0-9]{6})$", url)
        if m:
            seen.add(url); out.append(("id", m.group(1))); continue
        m = re.search(r"viralstyle\.com/nicolasanna/([A-Za-z0-9-]+)$", url)
        if m:
            seen.add(url); out.append(("slug", m.group(1)))
    return out

def parse_pinterest_products(pins):
    """Products from every board pin: pin image/title + ViralStyle destination.

    This is the primary catalog route. API verification later enriches
    price/type/status; a pin with a real image is listable even if the
    campaign API no longer returns data.
    """
    out, seen = [], set()
    for position, pin in enumerate(pins or []):
        if not isinstance(pin, dict):
            continue
        url = normalize_url(html.unescape(str(pin.get("link") or "")).split("?")[0])
        if not url or url in seen:
            continue
        images = pin.get("images") or {}
        image = ""
        for key in ("orig", "736x", "564x", "474x", "236x"):
            value = images.get(key) or {}
            image = normalize_image(value.get("url", "") if isinstance(value, dict) else value)
            if image:
                break
        if not image:
            continue
        title = clean(pin.get("title") or pin.get("grid_title") or pin.get("description") or humanize_slug(url))
        if not title:
            continue
        seen.add(url)
        out.append({"id": campaign_id(url), "alt_id": campaign_id(url) if "/c/" in url else "",
                    "title": title, "url": url, "image": image,
                    "images": {"Other Products": image}, "price": None,
                    "currency": "USD", "description": clean(pin.get("description") or ""),
                    "product_type": "Other Products", "product_types": ["Other Products"],
                    "product_name": "", "status": "ONLINE", "source": "pinterest-board",
                    "pin_position": position})
    return out

def parse_marketplace_hits(payload):
    """nicolasanna campaign slugs from a public marketplace API page."""
    out=[]
    for hit in ((payload.get("data") or {}).get("hits") or []):
        if hit.get("creator_slug") != "nicolasanna":
            continue
        slug = product_slug_from_url(normalize_url(hit.get("uri", ""))) or str(hit.get("campaign_slug") or "")
        if slug and ("slug", slug) not in out:
            out.append(("slug", slug))
    return out

def discover_marketplace_candidates(cfg, token, state, delay):
    """Scan 3 newest marketplace pages + one rotating page (no seller filter).

    Newly launched campaigns with Shopping Feeds on surface in the newest
    marketplace pages, so hourly sync can discover them even before a
    Pinterest pin exists; the pin/collection/known routes remain primary.
    """
    found, pages = [], []
    cursor = int(state.get("marketplace_cursor", 0)) % 4200
    for frm in dict.fromkeys([0, 48, 96, cursor]):
        query = urllib.parse.quote(f"from={frm}&size=48&sort=age:DESC", safe="=&[]:")
        payload = fetch_json(f"{API_BASE}/public/marketplace?{query}", cfg, token)
        hits = parse_marketplace_hits(payload)
        found.extend(c for c in hits if c not in found)
        pages.append(frm)
        time.sleep(delay)
    state["marketplace_cursor"] = (cursor + 48) % 4200
    state["marketplace_pages_last_run"] = pages
    return found

def discover_pinterest_pins(cfg, delay):
    """Page the public board feed (gated=false exposes destination links).

    The 951-pin board is the discovery index for campaigns that are not in
    the small public ViralStyle collection. Gentle: <=12 requests/run at page_size=250 (whole board in ~5).
    """
    ua = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131 Safari/537.36"
    jar = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    timeout = cfg["sync"]["timeout_seconds"]
    page = opener.open(urllib.request.Request(PINTEREST_BOARD_URL, headers={"User-Agent": ua}), timeout=timeout).read().decode("utf-8", "replace")
    app = re.search(r'"appVersion":\s*"([^"]+)"', page).group(1)
    csrf = next(c.value for c in jar if c.name == "csrftoken")
    bookmark, pins = "", []
    for _ in range(12):
        options = {"add_vase": True, "board_id": PINTEREST_BOARD_ID,
                   "field_set_key": "react_grid_pin", "filter_section_pins": True,
                   "gated": False, "is_react": True, "page_size": 250,
                   "prepend": False, "redux_normalize_feed": True,
                   "bookmarks": [bookmark]}
        params = {"source_url": "/TshirtsHub212/t-shirts-hub/",
                  "data": json.dumps({"options": options, "context": {}})}
        url = "https://www.pinterest.com/resource/BoardFeedResource/get/?" + urllib.parse.urlencode(params)
        headers = {"User-Agent": ua, "Accept": "application/json", "x-csrftoken": csrf,
                   "x-app-version": app, "x-requested-with": "XMLHttpRequest",
                   "x-pinterest-pws-handler": "www/[username]/[slug].js",
                   "Referer": PINTEREST_BOARD_URL}
        payload = json.loads(opener.open(urllib.request.Request(url, headers=headers), timeout=timeout).read())
        data = (payload.get("resource_response") or {}).get("data") or []
        pins.extend(data)
        bookmark = ((payload.get("resource") or {}).get("options", {}).get("bookmarks") or [""])[0]
        if not data or bookmark == "-end-":
            break
        time.sleep(delay)
    return pins

def discover_pinterest_candidates(cfg, delay):
    pins=discover_pinterest_pins(cfg, delay)
    return parse_pinterest_pins(pins), len(pins)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-pages", type=int, default=None)
    ap.add_argument("--known-batch", type=int, default=None, help="known candidates to verify this run")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    cfg = load_json("config.json", {})
    exclusions = load_json("data/exclusions.json", {})
    catalog = load_json("data/products.json", {"products": []})
    state = load_json("data/sync-state.json", {"next_page": 1, "seen_in_cycle": [], "absent_streak": {}})
    known = load_json("data/known-campaigns.json", {"campaign_ids": [], "slugs": []})
    products = catalog.get("products", [])
    before = len(products)
    products, pre_removed = clean_products(products, exclusions)
    if pre_removed:
        from collections import Counter
        print(f"clean catalog: removed {len(pre_removed)} final-rule products {dict(Counter(r for _, r in pre_removed))}")
    sync_started = datetime.now(timezone.utc)
    today = sync_started.date().isoformat()
    now_iso = sync_started.isoformat()
    delay = float(cfg["sync"].get("request_delay_seconds", 1.5))
    totals = {"added": 0, "updated": 0, "excluded": 0}
    discovered = verified_known = rejected_known = 0
    seen_cycle = set(state.get("seen_in_cycle", []))
    fetched = 0
    cycle_complete = False
    pin_candidates = []
    # 0) Pinterest primary route: every pin with a real image becomes a
    # product pointing at its ViralStyle destination; API data enriches it.
    try:
        pins = discover_pinterest_pins(cfg, delay)
        pin_products = parse_pinterest_products(pins)
        pin_candidates = parse_pinterest_pins(pins)
        print(f"pinterest board: {len(pins)} pins, {len(pin_products)} pin products, "
              f"{len(pin_candidates)} unique ViralStyle destinations")
        state["pinterest_pins_last_run"] = len(pins)
        state["pinterest_candidates_last_run"] = len(pin_candidates)
        if pin_products:
            fetched += 1
            discovered += len(pin_products)
            products, stats, seen = merge_products(products, pin_products, exclusions, today, now_iso)
            # A product newly pinned since last sync jumps to the front,
            # even if it was already in the catalog. First run only seeds.
            pin_urls = [p["url"] for p in pin_products]
            # Identity, not raw URL: the same campaign appears as both
            # /c/<id> and /nicolasanna/<slug>, so URL diffing falsely
            # flagged old pins as new every run. Ordering now comes from
            # pin_position in merge_products; this is diagnostic only.
            pin_ids = {p.get("alt_id") or campaign_id(p["url"]) for p in pin_products}
            prev_pin_ids = state.get("seen_pin_ids")
            if prev_pin_ids is not None:
                new_pin_ids = pin_ids - set(prev_pin_ids)
                if new_pin_ids:
                    print(f"newly pinned since last sync: {len(new_pin_ids)}")
            state["seen_pin_ids"] = sorted(pin_ids)
            state["seen_pin_urls"] = sorted(set(pin_urls))
            seen_cycle |= seen
            for k in totals: totals[k] += stats[k]
    except Exception as e:
        print(f"pinterest discovery failed ({e}); using known candidates only")
    token = ""
    # 1) Public collection API: exact titles/prices/images for the collection.
    try:
        token = public_token(cfg)
        for slug in collection_slugs(cfg):
            found, total_results, page = [], 0, 0
            while page < 20:  # 100/page; collections are capped well below
                payload = fetch_json(f"{API_BASE}/public/clients/nicolasanna/stores/{slug}/campaigns?page={page}&limit=100&search=true&sort=age:DESC", cfg, token)
                batch = parse_collection_api(payload)
                total_results = (payload.get("data") or {}).get("total_results", len(batch))
                found.extend(batch)
                if len(batch) < 100 or len(found) >= int(total_results or 0):
                    break
                page += 1
                time.sleep(delay)
            print(f"collection API {slug}: {len(found)} products (total_results={total_results})")
            if found:
                fetched += 1
                discovered += len(found)
                products, stats, seen = merge_products(products, found, exclusions, today, now_iso)
                seen_cycle |= seen
                for k in totals: totals[k] += stats[k]
                cycle_complete = len(found) >= int(total_results or 0)
    except Exception as e:
        print(f"collection API failed ({e}); falling back to prerendered pages")
    # 2) Prerender fallback only if API gave nothing.
    if not fetched:
        max_pages = max(1, args.max_pages or cfg["sync"]["max_pages_per_run"])
        for page in range(1, max_pages + 1):
            try:
                page_html = fetch(f"{cfg['viralstyle_store_url']}/{page}?_escaped_fragment_=", cfg)
            except Exception as e:
                print(f"page {page}: fetch failed ({e}) — catalog preserved")
                break
            found = parse_storefront_page(page_html)
            print(f"page {page}: {len(found)} campaign links")
            if not found:
                cycle_complete = page > 1 and fetched > 0
                break
            fetched += 1
            discovered += len(found)
            products, stats, seen = merge_products(products, found, exclusions, today, now_iso)
            seen_cycle |= seen
            for k in totals: totals[k] += stats[k]
            time.sleep(delay)
    # 3) Verify known campaigns from Mohamed's records, rotating hourly.
    #    Each candidate must resolve to an ONLINE nicolasanna campaign;
    #    copyright-removed/broken/ended links are dropped and blacklisted.
    candidates = [("slug", x) for x in known.get("slugs", [])] + [("id", x) for x in known.get("campaign_ids", [])]
    missing_type_slugs = []
    for p in products:
        m = re.search(r"/nicolasanna/([A-Za-z0-9-]+)$", p.get("url", ""))
        if m and not p.get("product_type"):
            missing_type_slugs.append(("slug", m.group(1)))
    if pin_candidates:
        candidates = pin_candidates + [c for c in candidates if c not in set(pin_candidates)]
    if token:
        try:
            market_candidates = discover_marketplace_candidates(cfg, token, state, delay)
            print(f"marketplace: {len(market_candidates)} nicolasanna candidates on scanned pages")
            candidates = market_candidates + [c for c in candidates if c not in set(market_candidates)]
        except Exception as e:
            print(f"marketplace discovery failed ({e}); continuing")
    excluded_slugs = set(exclusions.get("excluded_slugs", []))
    excluded_ids = set(exclusions.get("campaign_ids", []))
    candidates = [c for c in candidates if not (
        (c[0] == "slug" and c[1] in excluded_slugs) or
        (c[0] == "id" and c[1] in excluded_ids))]
    candidates = missing_type_slugs + [c for c in candidates if c not in set(missing_type_slugs)]
    # Fast incremental verification: cache every candidate result for
    # verify_cache_days; each hour verify only (a) new/unknown candidates,
    # then (b) the stalest catalog products, in bounded parallel. Ended /
    # problem products are dropped as soon as their recheck comes due
    # (full catalog rechecked over ~4 hourly runs at batch=120).
    batch_size = max(0, args.known_batch if args.known_batch is not None else int(cfg["sync"].get("known_batch_per_run", 120)))
    cache_days = float(cfg["sync"].get("verify_cache_days", 7))
    now_ts = time.time()
    if state.get("rules_version") != 5:
        state["candidate_cache"] = {}
        state["rules_version"] = 5
    cache = {k: v for k, v in (state.get("candidate_cache") or {}).items()
             if now_ts - float(v.get("ts", 0)) < 30 * 86400}
    catalog_slugs = {product_slug_from_url(p.get("url", "")) for p in products}
    catalog_alt = {p.get("alt_id") for p in products if p.get("alt_id")}
    def cand_key(c): return f"{c[0]}:{c[1]}"
    def cache_fresh(c):
        v = cache.get(cand_key(c))
        # Catalog buy links are rechecked daily (120/hour covers the whole
        # catalog in a few runs); non-catalog candidates use the cache TTL.
        ttl = min(cache_days, 1) if in_catalog(c) else cache_days
        return bool(v and now_ts - float(v.get("ts", 0)) < ttl * 86400)
    def in_catalog(c):
        return c[1] in catalog_slugs if c[0] == "slug" else c[1] in catalog_alt
    # One candidate per catalog product (its own buy-link form first), so
    # slug+short-ID duplicates never waste the hourly verification batch.
    catalog_cands = []
    for prod in products:
        slug = product_slug_from_url(prod.get("url", ""))
        cand = ("slug", slug) if slug else ("id", campaign_id(prod.get("url", "")))
        if cand[1] and cand not in catalog_cands:
            catalog_cands.append(cand)
    stale_cands = [c for c in catalog_cands if not cache_fresh(c)]
    stale_cands.sort(key=lambda c: float((cache.get(cand_key(c)) or {}).get("ts", 0)))
    new_cands = [c for c in dict.fromkeys(candidates)
                 if not in_catalog(c) and not cache_fresh(c)]
    batch = list(dict.fromkeys(missing_type_slugs + stale_cands + new_cands))[:batch_size]
    print(f"verify plan: candidates={len(candidates)} new={len(new_cands)} stale={len(stale_cands)} "
          f"cached_fresh={len(candidates)-len(new_cands)-len(stale_cands)} batch={len(batch)}")
    if batch and not token:
        try: token = public_token(cfg)
        except Exception as e: print(f"public token failed ({e}); known verification skipped")
    checked = 0
    removed_ended = 0
    def drop_existing(kind, value, slug=""):
        nonlocal products, removed_ended
        def matches(p):
            return ((kind == "slug" and product_slug_from_url(p.get("url", "")) == value) or
                    (kind == "id" and value in {p.get("alt_id"), campaign_id(p.get("url", ""))}) or
                    (slug and product_slug_from_url(p.get("url", "")) == slug))
        kept = [p for p in products if not matches(p)]
        removed_ended += len(products) - len(kept)
        products = kept
        # Never re-add a copyright-removed/broken campaign from Pinterest,
        # the collection, or known-campaign discovery.
        if kind == "id":
            exclusions["campaign_ids"] = sorted(set(exclusions.get("campaign_ids", [])) | {value})
        for dead_slug in {value if kind == "slug" else "", slug} - {""}:
            exclusions["excluded_slugs"] = sorted(set(exclusions.get("excluded_slugs", [])) | {dead_slug})
    def verify_one(kind, value):
        """Returns (status, product_or_None, slug).

        ok = ONLINE nicolasanna campaign with a working buy link.
        copyright/broken/excluded = remove from catalog and blacklist.
        ratelimit/error = transient, keep catalog and retry next hour.
        """
        if kind == "id" and value in set(exclusions.get("campaign_ids", [])):
            return ("excluded", None, "")
        if kind == "slug" and value in set(exclusions.get("excluded_slugs", [])):
            return ("excluded", None, value)
        slug = value if kind == "slug" else ""
        try:
            if kind == "id":
                page = fetch(f"https://viralstyle.com/c/{value}?_escaped_fragment_=", cfg)
                reason = campaign_page_reason(page)
                if reason:
                    return (reason, None, slug_from_campaign_html(page))
                slug = slug_from_campaign_html(page)
                if not slug:
                    return ("broken-or-ended-link", None, "")
            payload = fetch_json(f"{API_BASE}/public/clients/nicolasanna/campaigns/{slug}", cfg, token)
            data = payload.get("data") or {}
            if data.get("copyright_violation"):
                return ("copyright-removed", None, slug)
            prod = parse_campaign_api(payload)
            if not prod:
                return ("broken-or-ended-link", None, slug)
            if str(prod.get("status") or "").upper() != "ONLINE":
                return ("broken-or-ended-link", None, slug)
            reason = quality_reason(prod, exclusions)
            if reason:
                return (reason, None, slug)
            return ("ok", prod, slug)
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                return ("broken-or-ended-link", None, slug)
            if e.code in (403, 429):
                return ("ratelimit", None, slug)
            return ("error", None, slug)
        except Exception:
            return ("error", None, slug)
    if batch and token:
        workers = max(1, min(16, int(cfg["sync"].get("parallel_workers", 8))))
        t0 = time.time()
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = {pool.submit(verify_one, k, v): (k, v) for k, v in batch}
            for fut in as_completed(futures):
                kind, value = futures[fut]
                status, prod, slug = fut.result()
                checked += 1
                if status == "ok":
                    cache[cand_key((kind, value))] = {"ts": now_ts, "status": "ok"}
                    discovered += 1; verified_known += 1
                    prod["last_verified"] = today
                    products, stats, seen = merge_products(products, [prod], exclusions, today, now_iso)
                    for k in totals: totals[k] += stats[k]
                elif status in ("copyright-removed", "broken-or-ended-link", "excluded",
                                "religion-or-lgbtq", "no-real-image"):
                    cache[cand_key((kind, value))] = {"ts": now_ts, "status": status}
                    rejected_known += 1
                    totals["excluded"] += 1
                    drop_existing(kind, value, slug)
                elif status == "ratelimit":
                    print("known verification hit HTTP 403/429; remaining results kept, cache not poisoned")
                    rejected_known += 1
                else:
                    rejected_known += 1  # transient: no cache, retry next hour
        print(f"verify done: checked={checked} workers={workers} elapsed={time.time()-t0:.1f}s")
    state["candidate_cache"] = cache
    state["known_cursor"] = 0
    # Backfill sort_at once: pinned products by board order (newest pin
    # first), others by first_seen date. Later runs keep the timestamp.
    for prod in products:
        if not prod.get("sort_at"):
            pos = prod.get("pin_position")
            if isinstance(pos, int):
                prod["sort_at"] = (sync_started - timedelta(seconds=pos)).isoformat()
            elif prod.get("first_seen"):
                prod["sort_at"] = prod["first_seen"]
    products, final_removed = clean_products(products, exclusions)
    products = sort_newest_first(products)
    if final_removed:
        from collections import Counter
        print(f"clean catalog final: removed {len(final_removed)} {dict(Counter(r for _, r in final_removed))}")
    if cycle_complete:
        seen_cycle = set()
    state.update({"next_page": 1, "seen_in_cycle": sorted(seen_cycle),
                  "last_run": datetime.now(timezone.utc).isoformat(),
                  "cycle_complete": cycle_complete, "fetched_pages_last_run": fetched,
                  "known_candidates": len(candidates), "known_checked_last_run": checked,
                  "known_verified_last_run": verified_known, "known_rejected_last_run": rejected_known,
                  "removed_ended_last_run": removed_ended, "clean_removed_last_run": len(pre_removed) + len(final_removed)})
    print(f"before={before} discovered={discovered} verified_known={verified_known} rejected_known={rejected_known} "
          f"added={totals['added']} updated={totals['updated']} excluded={totals['excluded']} total={len(products)} "
          f"known_cursor={state.get('known_cursor',0)}/{len(candidates)} cycle_complete={cycle_complete}")
    if fetched == 0 and verified_known == 0 and not pre_removed and not final_removed and not removed_ended:
        print("Nothing fetched; catalog left untouched.")
        return 2
    if not args.dry_run:
        for p in products:
            p["categories"] = categorize(p)  # exactly one primary theme
        save_json("data/products.json", {"generated_at": datetime.now(timezone.utc).isoformat(),
                                        "source": "viralstyle-public-api+known-campaign-verification", "products": products})
        save_json("data/sync-state.json", state)
        save_json("data/exclusions.json", exclusions)
        known_slugs = sorted(set(known.get("slugs", [])) | {product_slug_from_url(p.get("url", "")) for p in products} - {""})
        if known_slugs != known.get("slugs", []):
            known["slugs"] = known_slugs
            save_json("data/known-campaigns.json", known)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
