#!/usr/bin/env python3
"""Validate catalog exclusions, generated pages, sitemap and buy links."""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from store_common import ROOT, is_excluded, load_json

def main():
    exclusions = load_json("data/exclusions.json", {})
    products = load_json("data/products.json", {"products": []})["products"]
    errors = []
    for p in products:
        if is_excluded(p, exclusions):
            errors.append(f"excluded product present: {p['url']}")
        if not p.get("title") or not p.get("url", "").startswith("https://viralstyle.com/"):
            errors.append(f"bad product record: {p}")
    dist = ROOT / "dist"
    for name in ("index.html", "shop/index.html", "sitemap.xml", "robots.txt", "search-index.json"):
        if not (dist / name).exists():
            errors.append(f"missing dist/{name}")
    product_pages = list((dist / "products").glob("*/index.html")) if (dist / "products").exists() else []
    if len(product_pages) != len(products):
        errors.append(f"product pages {len(product_pages)} != products {len(products)}")
    sitemap = (dist / "sitemap.xml").read_text(encoding="utf-8") if (dist / "sitemap.xml").exists() else ""
    for bad in exclusions.get("campaign_ids", []):
        if bad in sitemap:
            errors.append(f"excluded id in sitemap: {bad}")
    buy_links = 0
    for page in product_pages:
        text = page.read_text(encoding="utf-8")
        if "Buy this design on ViralStyle" not in text or "application/ld+json" not in text:
            errors.append(f"product page missing buy link/schema: {page}")
        buy_links += text.count("Buy this design on ViralStyle")
    print(f"products={len(products)} product_pages={len(product_pages)} buy_links={buy_links} sitemap_urls={sitemap.count('<loc>')}")
    if errors:
        print("\n".join("ERROR: " + e for e in errors)); return 1
    print("VALIDATION OK"); return 0

if __name__ == "__main__":
    raise SystemExit(main())
