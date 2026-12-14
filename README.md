# T-shirts Hub — zero-cost POD storefront

Live: https://mohamedfinagui.github.io/

Professional static storefront for Mohamed's ViralStyle campaigns. Every Buy
button goes directly to ViralStyle for secure checkout. Built to run at **$0**
with GitHub Actions + GitHub Pages.

## Why not all ~800 campaigns yet?

ViralStyle does not expose a public "all campaigns by seller" list:

- The public collection `Unique-T-Shirt-Designs-Collection` contains only a
  subset (75 campaigns reported by its public API on 2026-12-14).
- The public marketplace search has no seller/creator filter and only indexes
  a curated subset.
- Pinterest board pages/RSS expose pin images/titles for recent pins, but not
  destination URLs in the unauthenticated public data.
- There is no public sitemap listing Mohamed's campaigns.

So sync combines every legitimate public source available:

1. **Collection API** (`api.customers.viralstyle.com`, public token): exact
   title, USD price, image and campaign URL for the public collection.
2. **Known-campaign verification**: `data/known-campaigns.json` holds campaign
   IDs/slugs from Mohamed's own records. Each daily run verifies a rotating
   batch of 60 candidates; a candidate is added only if the public campaign
   API confirms it is `ONLINE`, owned by `nicolasanna`, and not
   copyright-violating. Exclusions are always enforced.
3. Prerendered storefront HTML remains as fallback if the API fails.

On 2026-12-14 this raised the catalog from **77 to 184 verified products**
(145 known candidates verified, 46 rejected as ended/not his/not found,
19 excluded by the hard rules). To reach all ~800, the remaining route is a
one-time export of campaign URLs from Mohamed's signed-in ViralStyle seller
dashboard (or adding all campaigns to a public ViralStyle collection); new
URLs dropped into `data/known-campaigns.json` are then verified automatically
every 24 hours.

## Site

- Entry splash with real product mockups and an **Enter Shop** button
  (remembered in `localStorage`, keyboard/Esc accessible, content remains
  crawlable and visible without JavaScript).
- Professional landing page: hero collage, search, category tiles,
  Featured / Trending / Latest grids, how-buying-works, Pinterest banner.
- Prominent Pinterest button (header, hero, splash, banner, footer) linking
  to https://www.pinterest.com/TshirtsHub212/ in a new tab.
- Categories mirror ViralStyle marketplace groupings (Animals, Family &
  Relationships, Holidays & Events, Occupations, Sports, Entertainment,
  Places, Awareness & Beliefs, Hobbies, Interests, Age, Schools & Colleges)
  plus Funny & Quotes, assigned only where title/description supports them.
- Strict grid: fixed card/image aspect ratios, aligned titles/prices/buttons,
  no overflow at mobile/tablet/desktop (screenshot-QA'd at 390/768/1440px).
- SEO: unique title/meta per product, canonical, Open Graph, Product +
  Breadcrumb JSON-LD, sitemap with lastmod, robots, search index.

## Automation

`.github/workflows/sync-and-build.yml` runs **exactly once every 24 hours**
(cron `17 3 * * *`, 03:17 UTC ≈ 04:17 Morocco) plus manual trigger:
tests → sync → build → validate → commit catalog → deploy GitHub Pages.
GitHub may delay scheduled runs; configured cadence is 24h.

## Local commands

```bash
python3 -m unittest discover -s tests -v
python3 scripts/sync.py            # daily-size sync (60 known candidates)
python3 scripts/sync.py --known-batch 250   # verify all known candidates
python3 scripts/build.py && python3 scripts/validate.py
python3 -m http.server 8765 --directory dist
```

Next SEO step: submit `https://mohamedfinagui.github.io/sitemap.xml` in
Google Search Console.
