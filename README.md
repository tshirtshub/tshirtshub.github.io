# T-shirts Hub — zero-cost POD storefront

Live: https://tshirtshub.github.io/
Pinterest (Created pins): https://www.pinterest.com/TshirtsHub212/_created/

Professional static storefront for Mohamed's ViralStyle campaigns. Every Buy
button goes directly to ViralStyle for secure checkout. Built to run at **$0**
with GitHub Actions + GitHub Pages, stdlib-only Python, no build dependencies.

## Catalog sync (hourly)

`.github/workflows/sync-and-build.yml` runs **every hour at minute 17 UTC**
(cron `17 * * * *`, plus manual trigger): tests → sync → build → validate →
commit catalog → deploy GitHub Pages. GitHub may delay scheduled runs.

ViralStyle does not expose a public "all campaigns by seller" list, so sync
combines every legitimate public source available:

1. **Collection API** (`api.customers.viralstyle.com`, public token): exact
   title, USD price, image and campaign URL for the public collection
   `Unique-T-Shirt-Designs-Collection` (a subset of the ~800 campaigns).
2. **Known-campaign verification**: `data/known-campaigns.json` holds campaign
   IDs/slugs from Mohamed's own records and Pinterest discovery. Each run
   verifies a rotating batch; a candidate is added only if the public campaign
   API confirms it is `ONLINE`, owned by `nicolasanna`, and not
   copyright-violating. Exclusions (`data/exclusions.json`) are always enforced.
3. **Pinterest board destinations** (public board feed) and a rotating
   **marketplace scan** (newest + one rotating page; the marketplace API has
   no working seller filter) feed new candidates into verification.
4. Prerendered storefront HTML remains as fallback if the API fails.

**Clean-catalog rules (enforced every sync, build and validate):** only
products with a real mockup image, proper non-generic title, USD price,
known product type and working `nicolasanna` buy link are kept. Generic
titles ("Shirt", "Limited edition", "Nice shirt"…), no-image/placeholder,
blank-mockup, ended/FAILED, duplicate same design/title, and excluded
religion/alcohol/weed/copyright campaigns are removed automatically and
never reintroduced. Verified-ended campaigns are dropped when their
rotating check returns not-ONLINE/404.

Fetch failure never wipes the catalog. Foreign-currency prices are never
stored as USD. On 2026-12-14 this raised the catalog from 77 to 184 verified
products; expansion toward all campaigns continues via Pinterest discovery.

## Site

- Entry splash with real product mockups and an **Enter Shop** button
  (remembered in `localStorage`, Esc closes, Tab is trapped in the dialog,
  background scroll locks, content remains crawlable and visible without JS).
- Landing page: hero collage, product-type tiles, category tiles, Featured /
  Latest grids, how-buying-works, Pinterest banner.
- Prominent Pinterest button (header, hero, splash, banner, product, footer)
  labelled **My Pins**, linking to the Created tab in a new tab.
- Shop: labelled product-type/category/sort filters, obvious **Reset
  filters**, clear "Showing X of N — page P of T" count, pagination by
  default, **Load more** while filtering. There is no site search.
- Product-type categories (T-Shirts, Hoodies, Mugs, Caps & Hats, etc.) come
  from each campaign's default ViralStyle product in the public API — never
  guessed from the design title; unknown-type products are held out of the
  clean catalog until typed.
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

Next SEO step: submit `https://tshirtshub.github.io/sitemap.xml` in
Google Search Console.

## Catalog coverage

495 clean verified products (2026-12-15; T-Shirts 467, Hoodies 17, Long
Sleeve 6, Sweatshirts 2, Mugs 2, Tank Tops 1), discovered hourly from the
public ViralStyle collection API, Pinterest board destinations, marketplace
scan, and recorded campaign links; every product is verified as an ONLINE
`nicolasanna` campaign before publishing. The seller dashboard total (822)
includes ended, excluded, duplicate, generic-title and no-image campaigns
plus campaigns never pinned/recorded publicly, which are not publicly
discoverable; adding campaigns to a public ViralStyle collection (or
exporting dashboard URLs into `data/known-campaigns.json`) makes them appear
here automatically on the next hourly sync, subject to the clean rules.

**Content filter:** only inoffensive products are kept — profanity, insults,
hate/violence, sexual content, alcohol/weed, religion/occult/holiday
symbols (incl. Christmas/Santa/Halloween), and divisive/questionable themes
are removed in sync, build and validate (64 removed 2026-12-15).

**Fast sync:** discovery (collection + Pinterest + marketplace) is diffed
against a 7-day verification cache; each hour only new/unknown candidates
plus the stalest catalog slice (120) are rechecked, 8-way bounded parallel.
Measured 49–59s per full sync locally (was ~8 min sequential). Ended/problem
products drop on their recheck; full catalog rechecks over ~4 hourly runs.
