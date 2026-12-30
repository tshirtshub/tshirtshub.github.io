# STATE — Tshirt Hub storefront (resumable)

## Update 2026-12-30 — SEO batch 4 (Mohamed: improve search, rank first; supersedes batch-3 cap)
- Sync health verified via gh: scheduled runs succeeding (latest 30 Dec
  02:14 UTC success); intermittent failures are GitHub Pages artifact
  glitches, not sync. Catalog 561 (12 pins from 28 Dec entered).
- Sitemap split: sitemap.xml is now a 444-byte sitemap INDEX ->
  sitemap-pages.xml (37 URLs), sitemap-products.xml (561, no images),
  sitemap-images.xml (image entries). Was one 212 KB file GSC could
  not fetch. robots.txt still advertises only sitemap.xml.
- 3 new gift guides (sarcastic quotes, skeleton graphics, cat lovers)
  = 12 guides; homepage "Why shop at Tshirt Hub?" brand section;
  unique product-type intros; footer long-sleeve/sweatshirt/mug links.
- Head: max-snippet/max-video-preview, hreflang en + x-default, Atom
  feed autodiscovery. Schema: Organization logo ImageObject + image,
  product Offer shippingDetails (US, transit 7-14 days after printing).
- 65 tests pass, validate 0 warnings, 640 HTML pages, sitemap 598 URLs,
  34,782 internal links 0 broken. $0. Rules kept (splash/nav/filters/
  My Pins/exclusions). Ranking #1 not guaranteeable; Google recrawl +
  sitemap read still needed; site name "GitHub" is a github.io limit.

## Update 2026-12-22 — Batch 3 (Mohamed: don't stop, be better than everyone)
- Favorites (heart on every card + product page, localStorage th-favorites,
  /favorites/ noindex page, no account), recently viewed (th-recent,
  homepage section, max 4 shown), product share + copy link, image zoom
  dialog, mobile sticky buy bar, related products scored by shared title
  words + product types instead of rotation.
- New honest help pages in sitemap: /size-guide/ (exact chart on ViralStyle,
  no invented measurements) and /shipping-returns/ (printed to order,
  US 7-14 days after printing, ViralStyle seller/shipper, FAQ schema).
  Footer links only; nav Shop/Categories/Contact/About unchanged.
- 63 tests pass, validate 0 warnings, 625 HTML pages, sitemap 583 URLs,
  31,348 internal links 0 broken. GA4/buy_click/Pinterest claim/splash/
  filters/My Pins/exclusions kept. $0.

## Update 2026-12-22 — Guides batch 2 + image sitemap (Mohamed: keep developing)
- 6 new gift guides (retro/vintage 8, music 8, work/teacher 7, gamer 4,
  mom 4, dad 4 picks; nurses skipped: only 1 real pick) = 9 guides total,
  auto-picked, profanity/alcohol filtered, FAQPage schema added to guides,
  guide chips on /categories/, product pages link back to their guide.
- Image sitemap entries in sitemap.xml: 558 image entries (549 products
  + 9 guides), valid XML, honest lastmod unchanged.
- 62 tests pass, validate 0 warnings, 622 HTML pages, sitemap 581 URLs,
  27,743 internal links 0 broken. GA4/buy_click/Pinterest claim kept.

## Update 2026-12-22 — Gift guides (Mohamed: improve search + develop store)
- New /gift-guides/ index + 3 long-tail guides (cat/dog lovers 8 picks,
  milestone birthday 5, coffee lovers 5), Article+Breadcrumb+ItemList
  schema, footer + homepage section links (nav unchanged), featured
  product pages link back to their guide. Picks auto-selected by title
  keywords each build, so hourly sync keeps guides current; no invented
  reviews/ratings/sales. Sitemap 571 -> 575 URLs, honest lastmod.
- 61 tests pass, validate 0 warnings, 616 HTML pages, 27,383 internal
  links 0 broken. GA4/buy_click/Pinterest claim/splash/nav/filters kept.

## Update 2026-12-22 — SEO patch (Mohamed approved)
- Brand H1 + intro on homepage, Organization/WebSite JSON-LD @id anchors
  + description + inLanguage, sameAs Pinterest profile URL, About
  spelling-variants sentence with category/type links, unique category
  intros, removed invented priceValidUntil (seller = ViralStyle).
- robots.txt keeps ONLY sitemap.xml by design (validate-enforced;
  txt/feed muddy Search Console fetch status).
- Catalog 549 products (2026-12-21), Pinterest board 1,009 pins,
  hourly sync :17/:47 UTC, splash once/session, nav
  Shop/Categories/Contact/About, only type+theme filters, My Pins.
- Google 2026-12-22: domain + quoted brand #1, unquoted brand not in
  first 17, 6-day-old cache (old title/GitHub/globe). Search Console
  recheck from 2026-12-23 as rolsnik601@gmail.com.
- Older sections below are historical build log, not current state.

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

## Polish pass 2026-12-14 (supersedes daily/base_url notes above)
- Live base is https://tshirtshub.github.io; Pinterest buttons link to the
  Created tab https://www.pinterest.com/TshirtsHub212/_created/ and are
  labelled "Created on Pinterest" (header keeps short "Pinterest").
- Sync cadence is HOURLY at minute 17 UTC (workflow cron `17 * * * *`);
  all site copy says "updated hourly" — validate.py now fails on stale
  "every 24 hours"/"synced daily" copy.
- BUG FIXED: shop category filter rendered literal Python (missing f-string)
  so no category options existed; options now populate and validate/tests
  guard it.
- Mobile header is two rows (logo + Pinterest, then Shop/Categories/About
  spread full width, aria-current highlighted) — About no longer hidden.
  Nav links vertically centred at all widths.
- Cards strictly even: single-line ellipsis category, fixed 2-line title,
  nowrap buy button, equal row heights verified at 390/768/1440.
- Splash: equal-height tiles, Tab focus trap, Esc close, scroll lock,
  lazy images so returning visitors do not download them.
- Search: debounced multi-word accent-folded match over
  title/category/description, pagination hides while filtering and the
  original grid/count restore on clear; fetch failure keeps server grid.
- SEO/schema: og:type=product + price meta, Twitter title/desc/image,
  Organization/WebSite @graph (sameAs Pinterest Created + ViralStyle store),
  CollectionPage/ItemList on shop/category page 1, Product offers gain
  availability/condition, rel prev/next on paginated listings, 404 is
  noindex with NO canonical, sitemap lastmod = catalog freshness (no hourly
  build-date churn), meta descriptions never truncate mid-phrase.
- Performance: homepage images 59 -> ~43 (top-8 category tiles, Latest 12
  deduplicated vs Featured/Trending), one fetchpriority=high, preconnect to
  assets.viralstyle.com, alt/dimensions on every img enforced by validate.
- About/404/footer rebuilt: prose measure, steps, Created banner, 3-column
  footer with bottom bar; 404 has search + category chips.
- tests/test_build.py added (10 tests: URLs, pin button, card escaping/buy
  rel, layout canonical/og/aria-current, pagination, CSS/JS hooks).
- QA 2026-12-14: headless Chromium screenshots + DOM metrics at 390/768/1440
  for home (+splash), shop, categories, category, product, about, 404 —
  zero horizontal overflow, even card rows, splash trap/Esc verified,
  search/filter/sort/?q verified live. External mockup images blocked in QA;
  boxes/alignment verified, alt text readable as fallback.
- NOT committed/pushed/deployed in this pass — parent integrates the
  Pinterest-discovery catalog expansion, then commits/pushes/deploys once.
  Untouched in this pass: data/products.json, data/known-campaigns.json,
  scripts/sync.py, config.json (already correct), workflow.

## All-products expansion — 2026-12-14

- Pinterest board destinations are now discovered hourly from the public board feed (board 860820984966191853) and merged with `data/known-campaigns.json` (531 campaign IDs + 328 slugs = 859 candidates from Pinterest, local records, public collection, and search).
- Full verification run 2026-12-14: collection API 72 products (total_results=75); Pinterest feed 860 pins / 625 unique ViralStyle destinations; before=184, verified_known=777, rejected_known=82, added=337, excluded=23, **total=521 products**, all with image + USD price. Build 521 products / 13 categories / 554 sitemap URLs; validate OK, 0 warnings; 26 tests pass.
- Why not 822: the seller dashboard total includes ended, excluded, and duplicate campaigns. Public routes checked: collection API caps at its 75-campaign collection; no public seller/all-campaigns endpoint (404/422); marketplace has no seller filter (creator filters HTTP 500) and sampled searches returned 0 nicolasanna hits; no usable sitemap. Remaining undiscovered campaigns are those never pinned/recorded publicly.
- Smallest user step to close the gap: add all campaigns to a public ViralStyle collection, or paste/export campaign URLs from the signed-in seller dashboard into `data/known-campaigns.json`; hourly sync then verifies owner + ONLINE and publishes automatically.
- Hourly sync verifies a rotating batch of 180 candidates plus fresh Pinterest destinations and the collection API.

## Product types + search removal — 2026-12-14
- Product-type categories added from each campaign's default ViralStyle API
  product (`products[].name` -> `product_type`/`product_name` in catalog);
  never guessed from design titles. Hourly sync prioritises products missing
  a type, then rotating known/Pinterest candidates.
- Backfill via GitHub Actions runs 49414959347, 49415452155, 49416098039,
  49416705607: catalog grew 521 -> 527 during backfill. Counts after run
  49416705607: T-Shirts 487, Hoodies 24, Long Sleeve 6, Sweatshirts 4,
  Mugs 2, Tank Tops 1, 3 newest not yet typed (shown as Other Products
  until next hourly sync). No Caps/Hats, Stickers, Posters, Phone Cases or
  Tote Bags are present in the verified catalog, so no such categories show;
  mapping supports them automatically if they appear.
- Type pages at /types/<type>/, type tiles on home + categories page,
  product-type filter in shop alongside category filter + sort.
- Search removed entirely: hero/shop/404 inputs, SearchAction schema,
  search-index.json generation and JS; validate fails on search remnants.
- My Pins button kept, linking Pinterest Created tab. 28 tests pass;
  screenshot QA 390/1440 home/shop/categories/hoodies aligned, no overflow
  (external mockups blocked in headless QA, boxes verified).

## Redesign + catalog/image fix 2026-12-15
- Splash restored for returning visitors: localStorage key versioned to
  `tshirtsHubEnteredV2` (old key hid it forever after first Enter);
  `?splash=1` forces it for testing. Enter Shop + My Pins (Created tab).
- Catalog 540 -> 543 verified ONLINE nicolasanna products. Re-verified all
  859 Pinterest/known candidates not in catalog: rest are excluded
  (religion/alcohol/copyright), FAILED/ended, 404/410, or duplicates.
  Remaining ~822 dashboard total is not publicly discoverable (see README).
- Fluctuation bug fixed: slugs differing only by an uppercase suffix
  (…-fun vs …-funM) collided in campaign_id and overwrote each other.
- Image audit: 533/540 real mockups HTTP 200; 7 old campaigns expose only
  a generic shirt_render icon (403) in API + Pinterest. Those now render a
  designed title placeholder; sync rejects generic renders and searches all
  products/colours for a real mockup; browser image-error fallback too.
- Professional redesign: topbar, logo mark, gradient hero + stat cards,
  marquee, section kickers, richer cards/tiles/footer, diverse hero picks.
- 33 tests pass; build 543 products / 593 sitemap URLs; validate OK.
  Screenshot QA 390/768/1440 (headless cannot load ViralStyle mockups
  through the sandbox proxy; layout/placeholder/alignment verified).

## Clean catalog + share preview — 2026-12-15
- User screenshots showed blank white hoodie "Shirt", duplicate
  "are you okay…" placeholder cards, confusing shop counts.
- Image audit: all 536 image URLs HTTP 200; 7 no-image; visual contact-sheet
  audit of all 543 found blank Shirt + blank CANADA'S ALREADY GREAT hoodie,
  weed (I like dogs), alcohol (Gods Drunkest Driver, Drinking Buddy),
  Jesus-figure PENDEJOS, swastika-figure Anti Fascist, Pope-quote Woke,
  Fallopians fake-verse — all excluded by slug/term.
- `clean_products` in store_common enforces every sync/build/validate:
  real image, proper non-generic title, price, known type, nicolasanna link,
  exclusions, duplicate design/title dedupe (core-token + fuzzy).
  Sync also drops verified-ended (not ONLINE/404) and scans marketplace
  newest + rotating page hourly (0 nicolasanna found on scanned pages;
  creator filters return HTTP 500, no seller endpoint).
- Sync 2026-12-15: before=543, clean removed 48 + final 8 duplicates,
  added 15, verified_known=153, rejected=27, **total=495 clean**
  (T-Shirts 467, Hoodies 17, Long Sleeve 6, Sweatshirts 2, Mugs 2,
  Tank Tops 1; no caps etc. in clean catalog).
- Shop simplified: labelled filters, Reset filters, "Showing 48 of 495 —
  page 1 of 11", Load more while filtering, no placeholder cards
  (image-error fallback = store banner). Homepage marquee/trending removed.
- Share preview: assets/og-image.jpg 1200×630 logo+shirts banner, default
  og/twitter image with type/dimensions/alt; product pages use mockup;
  icon-192/512 + apple-touch-icon + manifest icons.
- 37 tests pass; build 495 products/543 sitemap URLs; validate OK.
  Screenshot QA 390/1440 home splash/shop/categories/hoodies aligned
  (external mockups blocked in headless QA, branded fallback shown;
  image URLs verified by HTTP audit).
- Remaining gap to 822: ended/excluded/duplicate/generic/no-image plus
  never-pinned/recorded campaigns are not publicly discoverable. Close it
  via public collection with all campaigns or dashboard URL export.

## Content filter + fast sync — 2026-12-15
- Content filter (store_common CONTENT_BLOCKED, title+description):
  profanity/insults/hate/violence/sexual/alcohol/weed/religion-occult-
  holiday symbols/divisive-questionable. Removed 64 from 495.
- Fast sync: 7-day candidate verification cache in sync-state, diff
  discovery, new-first + stalest slice 120/hour, 8 parallel workers,
  ratelimit-safe (no cache poisoning). Two measured runs: 59s and 49s
  total incl. Pinterest/collection/marketplace discovery; verify step
  32s/22s for 120 checks. Catalog after: 431 clean (T-Shirts 406,
  Hoodies 16, Long Sleeve 6, Sweatshirts 2, Tank Tops 1; mugs filtered).
- 39 tests pass, build/validate OK.

## Everything-included revision 2026-12-15
- Supersedes clean/content removal: include ended/FAILED, no-image
  (designed placeholder), generic, duplicate, profanity/politics/alcohol/
  weed. Exclude only religion, LGBTQ themes, and copyright IDs
  c/Ov6Wp5 c/e49nz2 c/7E9RP7 c/W2PywK c/k5GzZL (plus Kill The Klan
  cross-badge c/XraDm5/c/aOyXP4).
- Product types use every API product available on a campaign, with
  per-type mockup images so Hoodies/Mugs filters show matching images.
- Full re-verification: 538 products. Gap to 822 dashboard campaigns is
  undiscovered (never pinned/recorded publicly; no public seller endpoint)
  plus religion/LGBTQ/copyright exclusions. Caps: none discovered.

## Final rules + Pinterest-primary — 2026-12-15
- Mohamed clarified: no-image and duplicates OUT; everything else with a
  real image IN (old/ended/generic/offensive/political/alcohol/weed);
  exclude only religion, LGBTQ/mithliya and copyright-removed IDs.
- Pinterest is primary: 860 pins -> 625 pin products (pin image/title,
  Buy -> exact ViralStyle destination), merged/enriched by campaign API,
  collection, known campaigns and marketplace. Pin product remains if API
  returns no data. Pinterest loading-GIF images are rejected as no-image.
- Blank-image visual audit excluded slugs shirt, canadas-already-great,
  fluorine-uranium-carbon-potassium-titani (blank) and my-shirt (LGBTQ
  image under generic title).
- Duplicate-design dedupe (core-token/fuzzy, type-overlap aware; generic
  titles with different designs kept). Type filter only advertises types
  with matching mockup image; per-type images search all API colours.
- Full sync: checked 1,089 candidates; final catalog 504 (available-as
  T-Shirts 487, Hoodies 193, Long Sleeve 149, Sweatshirts 94, Other 22,
  Tank Tops 3, Mugs 1, Caps & Hats 0 discovered). 40 tests pass;
  build/validate OK. Gap to 822 = exclusions/no-image/duplicates plus
  never-pinned/recorded campaigns (no public seller endpoint).
- Mug/cap exhaustive audit 2026-12-15: all 860 board pins (625 unique
  destinations), Pinterest Created/UserPins (859), collection API (75),
  1,096 known/Pinterest candidates API-checked (573 unique campaigns,
  every product name/group/colour), full marketplace scan (~4,300 hits,
  0 nicolasanna), and all ViralStyle links in memory/workspace records.
  Only mug/cap campaigns publicly discoverable: Shit Show Supervisor mug
  c/pG9ElA (listed, /types/mugs/), Better a Witch Than a Nazi mug c/BAL3Lo
  (witch = religion/occult exclusion), Jesus Saves I Spend Curved Bill
  Hat c/8LbPpo (Jesus = religion exclusion). No other mug/cap variant
  exists in any discovered campaign. Sync now maps API product_group
  Drinkware->Mugs and Hats->Caps & Hats (plus snapback/beanie/trucker/
  visor/tumbler names) so future mugs/caps auto-import with matching
  mockup; Pinterest feed page_size raised to 250. Remaining gap to 822
  needs seller-dashboard URL export or public collection with all
  campaigns; any mug/cap in that undiscovered set will import then.

- Copyright/broken-link audit 2026-12-15: checked all 497 catalog buy links
  (page + campaign API status/owner/copyright/title/image/price; images
  HTTP-checked). Removed 6: Texas Eagle Emblem (API 410), No Mood For Love
  c/1ayn0w (no campaign slug/product), Eco Recycling Shield c/PKxWre
  (Copyright Violation page), Related chivalry, I'm So Old Bathroom and
  I AM A RAT (FAILED / Campaign Ended, cannot buy). Known copyright IDs
  Ov6Wp5/e49nz2/7E9RP7/W2PywK/k5GzZL were already absent. Sync now drops and
  blacklists copyright/404/410/ended/FAILED/no-image campaigns in
  data/exclusions.json (workflow commits it), rechecks catalog links daily
  stalest-first at 240/hour. Homepage now shows full All designs catalog
  after splash (48 + Load more/pagination + type/category filters), not
  Featured/Latest. Final catalog 491 ONLINE (T-Shirts 479, Hoodies 188,
  Long Sleeve 144, Sweatshirts 93, Other 18, Tank Tops 3, Mugs 1, Caps 0).

## Audit 2026-12-15 ~07:05 UTC
- Live https://tshirtshub.github.io/ ; catalog 500 after sync discovery.
- Homepage: splash every load (no localStorage), clear t-shirt-rack photo
  background, bordered Shop/Categories/About, My Pins, filters Product
  type + Design theme only (no Price/search/visible counts), one primary
  theme per product, all designs below + Load more.
- 44 tests pass, build 500, validate OK 0 warnings (19,624 internal
  links, 0 broken; all 4,506 imgs have alt, 4,003 lazy).
- SEO: canonical/OG/Twitter/JSON-LD/sitemap(554)/robots/manifest/404
  noindex present. Homepage 396KB raw / ~72KB gzip.
- Sync: hourly cron 17 * * * * UTC, workflow active; discovery via
  Pinterest board (primary), collection, marketplace newest scan, known
  campaigns. New shirt needs pin/public discovery to appear.
- Gaps: sitemap not yet submitted to Search Console; catalog 500 of 822
  dashboard campaigns (undiscovered set needs dashboard URL export or
  public collection); Caps & Hats 0 publishable; Holidays theme thin.

## Sync schedule fix — 2026-12-15 ~15:45 UTC
- GitHub schedule finally fired on its own: run 49565789653, event
  `schedule`, created 14:40:23 UTC, success, committed catalog sync
  1a40b48 (500 products). Earlier :17 slots were dropped/delayed by
  GitHub (new repo/workflow registration lag), not a config error:
  default branch master, workflow on master, Actions enabled, workflow
  active, cron syntax valid.
- Added backup cron `47 * * * *` in the same workflow (no external
  service/account/token): a dropped :17 slot is caught 30 min later.
  Incremental sync ~1 min, concurrency group prevents overlap.
- Proven: schedule event fires and succeeds. Waiting: confirm both
  :17 and :47 slots fire over the next hours; GitHub may still delay.

## Newest-first ordering — 2026-12-15 ~17:53 UTC
- Pinterest board feed order is newest pin first (no created_at exposed).
  Sync stores pin_position + sort_at (discovery/new-pin timestamp);
  homepage/shop/category grids sort newest synced/pinned first. A product
  newly pinned since last sync (seen_pin_urls diff) jumps to the front.
- Verified live: first cards = newest board pins in order (Gridiron
  Bound, Crazy Bestie, Toni Centered, Every Time You Punch a Nazi,
  Everyone's Reality Is Different Giraffe). Catalog 511 after sync.
- How Mohamed can tell sync worked: new pin appears as first card on
  homepage within the next hourly sync (:17/:47 UTC, GitHub may delay);
  scheduled run proven 2026-12-15 14:40 UTC success.

## Direct ViralStyle sync investigation — 2026-12-15 ~19:40 UTC
- Mohamed asked for direct ViralStyle sync. Probed unauthenticated public
  routes only (no credentials, $0): /public/clients/nicolasanna -> 422,
  /public/clients/nicolasanna/collections -> 404,
  /public/clients/nicolasanna/stores -> 404, marketplace has no creator
  filter (creator filters 500 in earlier audit), viralstyle.com/robots.txt
  and /sitemap.xml return the SPA shell (no seller sitemap/feed), web
  search found no ViralStyle seller catalog API / Shopping-feed URL /
  dashboard export. "Show on Shopping Feeds" only surfaces campaigns in
  the public marketplace, which sync already scans hourly (newest +
  rotating page, creator_slug=nicolasanna filter client-side).
- Conclusion: no direct all-campaigns sync exists without seller login.
  Closest direct route = public collection campaigns API
  (/public/clients/nicolasanna/stores/<slug>/campaigns), already used.
- Improvement shipped: sync now iterates ALL collections in config
  (viralstyle_store_urls + viralstyle_store_url) with pagination, so
  adding campaigns to a listed public collection — or adding a new
  collection URL to config — imports them on the next hourly sync,
  exclusions unchanged. Catalog 511 at investigation time; manual sync
  run 49629260736 succeeded (earlier 49627547618 failed only on GitHub
  Pages artifact glitch, rerun fixed it).
- To close 511->822 gap: Mohamed adds all campaigns to a public
  collection (then it syncs directly, no pinning needed) or exports
  dashboard campaign URLs into data/known-campaigns.json.

- 2026-12-15 22:27 Mohamed order supersedes splash-every-page: welcome
  splash shows ONLY on first entry per session (sessionStorage
  th-splash-seen set on Enter/Esc; internal nav/reloads/bfcache within
  session do not reshow; new session shows again). Top nav: Shop /
  Categories / Contact / About — Home button removed, About last
  (footer About last too). Logo still links home.

## Sync ordering fix + SEO — 2026-12-20
- Mohamed reported pinned shirts never appeared. Audit: scheduled syncs
  were succeeding hourly (catalog 510, down from 516 on 15 Dec as ended/
  duplicate/excluded churned out); newest board pins (Eeat the Rich,
  Imagine Fumbling, Siempre Antifascista, Raiders Boston, KNGDM, Retro
  8Bit, I Will Succeed, Got Any Grapes) WERE in the catalog but buried:
  pin URL (/c/<id>) vs catalog URL (/nicolasanna/<slug>) mismatch made
  old pins look "newly pinned" every run and jump to the front.
- Fix: sort_at re-derived from pin_position on every merge (board order =
  newest first); new-pin detection by campaign identity, diagnostic only.
  Regression test added (52 tests pass). Verified run 50590865388 success;
  homepage first cards now = newest pins in board order.
- Pinterest feed returns 890 pins / 653 unique destinations (board count
  higher; feed is the public subset). Chicago Bears still excluded.
- SEO: homepage FAQ section + FAQPage schema, IndexNow key file +
  post-deploy URL submission to Bing each sync. Sitemap 565 URLs live.
  Google impressions began 15 Dec (Search Console email); sitemap fetch
  status still unverified (browser account without property access),
  recheck was due 19 Dec and did not run (tokens stopped 18-20 Dec).

## Splash/favicon/brand audit — 2026-12-20
- Friends reported splash image cut on PC+phone, globe favicon in Google,
  site not found by name. Causes: splash card too tall (scrolled, bottom
  cut), splash imgs object-fit:cover + rotation, NO /favicon.ico at root
  (Google fell back to globe), homepage title started with keywords.
- Fixes deployed (run 50592071473 success): splash imgs/banner
  object-fit:contain, rotation removed, card padding/imgs capped so whole
  card fits 390x844 and 1440x900 (screenshot-verified); favicon.ico
  (16/32/48) at site root + icon-16/32/48.png linked in every head,
  manifest OK, live 200 image/vnd.microsoft.icon; homepage title now
  "T-shirts Hub | ...", Organization/WebSite alternateName tshirtshub.
  Google favicon/brand ranking update only after recrawl (days).
- 52 tests pass, build 510 products/565 pages, validate 0 warnings,
  24,526 internal links 0 broken.

## Deep adversarial QA — 2026-12-20
- Catalog 512 (sync commit dd29450); newest first = Eeat the Rich.
- HIGH perf: homepage/shop embedded 346KB catalog JSON inline (400KB HTML).
  Catalog now lazy /assets/catalog.json fetched on first filter/load-more
  (prefetch on dropdown open, failure keeps server grid + message).
  Homepage 52KB, shop 56KB. Validate fails if homepage >150KB again.
- Splash images were eager on every page even when session-seen (hidden
  downloads); now data-src swapped only when splash actually shows.
  My Pins click from splash now marks session seen (back button no reshow).
- 404 no longer gated by splash. Load-more unfiltered no longer sets
  "Matching designs"/hides shop pager (filtering flag). fetchpriority=high
  only on first card (was 8). Dropdown a11y: aria-pressed/group instead of
  invalid button role=option/listbox. JS card alt includes product type.
  Product SEO titles truncated >62 chars (210 were >65).
- Verified: 53 tests, validate 0 warnings, 24,694 internal links 0 broken,
  537 JSON-LD blocks parse, all 91 type×theme combos simulated (36 empty
  combos show empty-state note, 0 mismatches, every type has matching
  mockup), no excluded IDs/religion/LGBTQ/Chicago Bears leak (cross/pride
  hits = cross-stitch/mum pride false positives), nav/splash/My Pins rules
  intact. Google favicon/brand ranking still need recrawl time.

## AI tester round — 2026-12-20
- Three independent AI reviewers (phone buyer, Google crawler/SEO, PC/a11y/perf)
  tried the site read-only; real findings fixed in one batch:
- SEO: product titles capped so total incl. brand suffix <=60, no ellipsis in
  titles/metas (was 187 titles >65, 345 metas truncated mid-sentence);
  154 "Limited edition" boilerplate descriptions replaced with generated
  unique visible descriptions matching meta/schema; sitemap drops 31
  pagination URLs + thin collections (<8 products, noindex), lastmod from
  first_seen (no hourly churn), robots advertises only sitemap.xml
  (sitemap.txt/feed.xml files kept for existing GSC submissions);
  breadcrumb schema includes category; priceValidUntil added; og:image
  prefers front mockup; short titles gain type descriptor; related
  products rotate per product instead of same 4 per category.
- Buyer trust: card/product prices labelled "From $X" when multiple types
  (hoodie filter no longer shows tee price unlabelled); US delivery 7-14
  days + returns/order-help lines on product pages and Contact; display
  typo fixes (Eeat->Eat the Rich, Westrrn->Western Strong); My Pins removed
  from product buy-row (stays nav/footer/splash), splash Enter dominant;
  filter loading state, URL filter state (?type=&theme=), Clear disabled
  when inactive, themes with <5 products hidden from dropdown (types kept,
  incl. 1 mug); "added hourly" -> "added regularly", US spelling in site
  copy, ended-designs warning removed from About; card category line puts
  theme first; footer tap targets enlarged; mobile bg animation off.
- A11y/perf: inline splash Enter/Esc handler (no lockout if app.js slow),
  inert background while splash open, filter race sequence token, Load More
  appends instead of re-rendering + focus kept, dropdown accessible name
  includes current value + aria-controls, Buy links labelled with product
  name/new-tab, thumb links removed from tab order, eager images 8->4,
  product image fetchpriority=high, catalog.json URL versioned by hash,
  forced-colors gradient fix, dropdown focus outline, 360px nav/buy wrap,
  noscript hides dead toolbar, scroll-padding raised, splash heading demoted
  from h2 to p (crawler sees h1 first).
- 56 tests pass, validate OK 0 warnings, sitemap 533 URLs, catalog 512,
  newest first = Eat the Rich. Honest limits unchanged: Google favicon/
  brand ranking need recrawl; #1 generic "t-shirt" not guaranteeable;
  Merchant shipping/returns schema not added (would invent policy details);
  per-type exact prices need sync data (labelled "From" instead).

## Rename + Find My Shirt game — 2026-12-20
- Mohamed order: rename display brand T-shirts Hub -> Tshirt Hub (singular,
  differentiate from tshirthub.gr competitor) + unique game/feature, placed
  in the filter area. URL unchanged (tshirtshub.github.io).
- Brand renamed in config/title/meta/schema/og:site_name/splash/logo/footer/
  about/contact/manifest; alternateName keeps T-shirts Hub, T-Shirts Hub,
  tshirtshub, TshirtHub, Tshirts Hub for search continuity.
- Find My Shirt: /find-my-shirt/ 4-tap mood/vibe/who/style quiz scoring
  catalog by theme + title keywords, 6 matches, shuffle, share (Web Share/
  copy link with ?r= answers), restart, no signup/discounts. Entry points:
  filter toolbar row on home+shop (Find My Shirt + Surprise me random
  design) and homepage game banner. Nav order unchanged.
- 58 tests pass, build 532 products/554 sitemap URLs, validate 0 warnings.
