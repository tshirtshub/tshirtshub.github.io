# Tshirt Hub — zero-cost POD storefront

Live: https://tshirtshub.github.io/
Pinterest (Created pins): https://www.pinterest.com/TshirtsHub212/_created/

Professional static storefront for Mohamed's ViralStyle campaigns. Every Buy
button goes directly to ViralStyle for secure checkout. Built to run at **$0**
with GitHub Actions + GitHub Pages, stdlib-only Python, no build dependencies.

## Catalog sync (hourly)

`.github/workflows/sync-and-build.yml` runs **every hour at minutes 17 and 47 UTC**
(crons `17 * * * *` and `47 * * * *`, plus manual trigger): tests → sync → build → validate →
commit catalog → deploy GitHub Pages. GitHub may delay scheduled runs.

ViralStyle does not expose a public "all campaigns by seller" list, so sync
combines every legitimate public source available:

1. **Pinterest board (primary route)**: every pin on the public T-shirts Hub
   board with a real pin image becomes a product using the pin image/title;
   clicking Buy opens that pin's exact ViralStyle destination.
2. **ViralStyle campaign API** enriches pin/known products with exact title,
   USD price, status, product types and per-type mockup images. Richer API
   data wins; pin data fills gaps. Copyright-removed, 404/410, ended/FAILED
   or otherwise broken buy links are removed and blacklisted in
   `data/exclusions.json`, so hourly sync never re-adds them.
3. **Collection API + known campaigns + marketplace scan** add candidates
   beyond the board. Exclusions (`data/exclusions.json`) always apply.
4. Prerendered storefront HTML remains as fallback if the API fails.

**Final catalog rules (enforced every sync, build and validate):** include
every ONLINE product with a real image — generic titles, offensive,
political, alcohol and weed designs included. Exclude religion-related,
LGBTQ/mithliya, copyright-removed/broken/ended links, products without a real image
(including blank mockups and Pinterest loading-GIF placeholders), and
duplicate designs. No placeholder cards are rendered. A product type is
only filterable when that type's own mockup image exists, so Hoodies, Mugs
and Caps filters show only that type with its matching image.

Fetch failure never wipes the catalog. Foreign-currency prices are never
stored as USD.

## Site

- Entry splash with real product mockups and an **Enter Shop** button
  (remembered in `localStorage`, Esc closes, Tab is trapped in the dialog,
  background scroll locks, content remains crawlable and visible without JS).
- Landing page: welcome splash once per session, then the full
  **All designs** catalog grid (newest first, Load more), with only two
  combining filters — product type and design theme — plus the
  Find My Shirt game in the filter toolbar. No search, price filter,
  sort or product counts.
- Gift guides at /gift-guides/ (footer + homepage linked, nav unchanged):
  3 long-tail guides auto-picking real catalog designs by title keywords.
- Prominent Pinterest button (header, hero, splash, banner, product, footer)
  labelled **My Pins**, linking to the Created tab in a new tab.
- Shop: labelled product-type and design-theme filters only, **Clear**
  reset, pagination by default, **Load more** while filtering.
  There is no site search.
- Product-type categories (T-Shirts, Hoodies, Mugs, Caps & Hats, etc.) come
  from ViralStyle API products — never guessed from the design title.
  Pinterest-only products stay in Other Products until API data types them.
  Topic categories mirror ViralStyle marketplace groupings plus Funny & Quotes.
- Strict grid: fixed card/image aspect ratios, single-line category labels,
  aligned titles/prices/buttons, two-row mobile header with all links visible,
  no horizontal overflow (screenshot-QA'd at 390/768/1440px).
- Fast: one CSS + one JS file, lazy images below the fold, single
  `fetchpriority=high` hero image, preconnect to the ViralStyle image CDN,
  width/height on every image (no layout shift).
- SEO/share: unique title/meta per product, canonicals (none on the noindex
  404), 1200×630 store banner `assets/og-image.jpg` as default
  Open Graph/Twitter image (type/dimensions/alt included; product pages use
  the product mockup), PNG favicon/apple-touch/manifest icons,
  Open Graph (`og:type=product` + price meta on product pages) and Twitter
  cards, Organization/WebSite + CollectionPage/ItemList + Product/Breadcrumb
  JSON-LD, sitemap with catalog-freshness lastmod, robots.
- Accessibility: skip link, visible focus, `aria-current` nav/pagination/
  breadcrumb, one `h1` per page, alt text + dimensions enforced by validate,
  reduced-motion support, ≥44px pagination targets.

## Local commands

```bash
python3 -m unittest discover -s tests -v
python3 scripts/sync.py            # hourly-size sync batch
python3 scripts/build.py && python3 scripts/validate.py
python3 -m http.server 8765 --directory dist
```

`scripts/validate.py` fails the deploy on: excluded/duplicate products,
broken internal links, canonical or sitemap mismatch, invalid JSON-LD,
duplicate titles/descriptions, missing h1/alt/dimensions/OG tags, Pinterest
links that are not the configured Created URL, stale cadence copy, shop
filter hooks missing, unsafe buy-link `rel`, search remnants, or missing
product-type pages/counts.

SEO state (2026-12-30): sitemap.xml is a sitemap index (pages /
products / images children) after Search Console could not fetch the
single 212 KB file; 12 gift guides; catalog 561. Earlier: (2026-12-22): brand is **Tshirt Hub** (renamed 2026-12-20;
old spellings kept as structured-data alternateName). Homepage title is
brand-first, favicon set is live, Search Console ownership was verified
2026-12-15 and the sitemap submitted; Google still showed a 6-day-old
cached result (old title, "GitHub" site name, globe favicon) on
2026-12-22, so a recrawl is pending. Recheck Search Console and Google
from 2026-12-23, then about every 3 days. robots.txt advertises only
sitemap.xml on purpose (txt/feed muddy Search Console fetch status);
sitemap.txt/feed.xml still exist for other submission routes. IndexNow
(Bing/Yandex) is submitted by the workflow after deploy.

## Catalog coverage

549 products on 2026-12-21 evening (Pinterest shirt board 1,009 pins;
seller dashboard 888 campaigns / 871 active that day). Discovery merges
Pinterest pins with the ViralStyle API, collection, known campaigns and
marketplace scan. The seller dashboard total
includes religion/LGBTQ/copyright exclusions, no-image and duplicate
campaigns, plus campaigns never pinned/recorded publicly, which are not
publicly discoverable; adding campaigns to a public ViralStyle collection
(or exporting dashboard URLs into `data/known-campaigns.json`) makes them
appear here automatically on the next hourly sync, subject to final rules.

**Fast sync:** Pinterest pins are merged every hour; API verification is
diffed against a cache, rechecking catalog buy links daily in stalest-first
240/hour batches (8-way bounded parallel), then new candidates.

Background photo: "T-Shirts on a Rack" by Ali Babajahdi on Pexels (free license), optimized locally as `assets/background.jpg` / `assets/background-mobile.jpg`.
## Pinterest website claim (pending Mohamed)
Claiming tshirtshub.github.io on Pinterest (Settings > Claimed accounts >
Websites) gives a `p:domain_verify` meta value. Paste it into
`pinterest_claim_code` in config.json and rebuild — build.py emits the tag
on the homepage only when the value is non-empty. Do not invent a value.
Sitemap lastmod is honest: products use first_seen, listings use the newest
product in them, static pages use CONTENT_UPDATED in build.py.
