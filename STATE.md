# STATE — T-shirts Hub storefront (resumable)

Last updated: 2026-12-14 (build run 2 — best local version pass)

## Done
- [x] Project scaffolded at `files/tshirts-hub-store/` (GitHub-repo-ready),
      local git commits per milestone.
- [x] `scripts/sync.py`: incremental/resumable public-storefront sync via
      prerendered HTML (`?_escaped_fragment_=`; normal SPA shell has no
      products), up to 90 pages/run, 1.5s delay, 60s timeout, cursor in
      `data/sync-state.json`. Fetch failure never wipes catalog and never
      advances cursor; prune only after 2 complete absent cycles; atomic
      JSON writes. Foreign-currency prices are never stored as USD.
- [x] LIVE SYNC DONE 2026-12-14: collection has 7 pages; catalog now
      **77 products** (70 with real ViralStyle mockup images, 6 with verified
      USD prices, rest price-on-ViralStyle), 3 excluded during sync,
      cycle_complete=true. This collection is a subset of the ~800 seller
      campaigns — only campaigns in this public collection sync.
- [x] `scripts/build.py`: static site — home, shop (search + category
      filter + sort, aria-live count, empty state), 13 categories,
      product pages (unique title/meta even for duplicate titles, canonical,
      OG/Twitter, Product+Breadcrumb JSON-LD, related products), sitemap
      with per-product lastmod, robots, manifest, search index, skip link,
      focus styles, reduced-motion, eager hero images, mobile nav fix.
      404 is noindex.
- [x] `scripts/validate.py`: exclusions, duplicate URLs/titles/descriptions,
      canonicals, JSON-LD parse, broken internal links, sitemap targets,
      robots sitemap line, search-index count, buy links + schema.
- [x] `tests/test_parser.py`: **12 tests passing** — cards, duplicates,
      srcset/data-src images, missing/foreign prices, JSON-LD @graph +
      out-of-stock skip, pagination, URL normalization, all excluded IDs
      and blocked terms, merge add/update/exclude, empty-found never wipes,
      prune rules, slug uniqueness, categorization.
- [x] `.github/workflows/sync-and-build.yml`: **exactly once every
      24 hours** — cron `17 3 * * *` (03:17 UTC ≈ 04:17 Morocco UTC+1;
      03:17 during Ramadan UTC+0) + manual trigger. GitHub may delay
      scheduled runs; configured cadence is 24h. No 6-hour schedule remains.
- [x] Exclusions enforced: c/Ov6Wp5, c/e49nz2, c/7E9RP7, c/W2PywK,
      c/k5GzZL, Kill The Klan c/XraDm5 + c/aOyXP4, and
      Jesus/prophet/cross/religion/alcohol/weed terms by title/description.
- [x] Verified 2026-12-14: build 77 products / 13 categories / 95 sitemap
      URLs / 96 HTML pages; validate OK (2,257 internal links, 0 broken,
      0 excluded, 0 duplicate titles/descriptions); local HTTP 200 for /,
      /shop/, /categories/, /about/, product page, sitemap, robots,
      search-index; desktop + mobile screenshots reviewed (logo wrap and
      lazy-image issues fixed).

## Blocker / not done yet
- [ ] Deployment: NOT deployed, NOT indexed. Needs Mohamed's free GitHub
      repo + free Cloudflare Pages project (steps in README.md), then
      Search Console sitemap submission. First GitHub Actions run will
      re-sync daily; if ViralStyle markup changes, parser tests/fixtures
      show where to adjust (`parse_storefront_page`).
- [ ] Prices: prerender localizes currency (Rs seen from this network), so
      synced products have no stored price. Buy buttons still go to
      ViralStyle where final USD price is confirmed. If a USD-priced
      prerender becomes available, parser already stores $ prices.
- [ ] `base_url` placeholder is https://tshirtshub.pages.dev — update in
      `config.json` if the Pages project name/domain differs.
- [ ] Catalog scope: only the public collection (~72 campaigns) syncs, not
      all ~800 seller campaigns. Adding more collections = add their URLs
      to sync config later if Mohamed creates/uses them.

## Resume commands
```bash
cd files/tshirts-hub-store
python3 -m unittest discover -s tests -v
python3 scripts/sync.py && python3 scripts/build.py && python3 scripts/validate.py
python3 -m http.server 8765 --directory dist
```

## Rules preserved
$0 only, no signups/spending by agent, no fake accounts, buy links go to
ViralStyle, never share excluded campaigns, do not invent product facts,
sync exactly every 24 hours.

## Deployment update 2026-12-14
- Repository renamed to MOHAMEDFINAGUI/MOHAMEDFINAGUI.github.io.
- GitHub Pages workflow deployment succeeded; Pages status: built.
- Live URL: https://mohamedfinagui.github.io/
- Daily sync remains 03:17 UTC every 24 hours.
- Next: submit https://mohamedfinagui.github.io/sitemap.xml in Google Search Console.

## Catalog expansion + redesign 2026-12-14
- Reason catalog was 77: public collection is only a subset (API total 75);
  marketplace has no seller filter; Pinterest public data hides destinations;
  no public seller sitemap. Evidence in README.
- Sync v2: public collection API (exact USD price/image) + rotating known-
  campaign verification from data/known-campaigns.json (191 candidates from
  Mohamed's records; 60/day, 1s delay). Only ONLINE nicolasanna campaigns,
  exclusions enforced, dedupe by alternate campaign ID.
- First full verification: before=77 discovered=217 verified_known=145
  rejected=46 excluded=19 total=184. All 184 have image + USD price.
- Remaining ~600 campaigns need a one-time seller-dashboard URL export or
  adding them to a public ViralStyle collection; then daily sync verifies.
- Homepage redesigned: entry splash (localStorage, Esc/keyboard, crawlable),
  hero collage/search/stats, ViralStyle-like category tiles, Featured/
  Trending/Latest, how-buying-works, Pinterest banner; prominent Pinterest
  buttons header/hero/splash/banner/footer. Strict aligned grid, screenshot
  QA 390/768/1440 (external mockup images do not load in headless QA, boxes
  verified aligned). 15 tests pass; build 184 products/12 categories;
  validate OK, 0 warnings.
