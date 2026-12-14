# STATE — T-shirts Hub storefront (resumable)

Last updated: 2026-12-14 (build run 1)

## Done
- [x] Project scaffolded at `files/tshirts-hub-store/` (GitHub-repo-ready).
- [x] `scripts/sync.py`: incremental/resumable public-storefront sync,
      12 pages/run, 1.5s delay, cursor in `data/sync-state.json`,
      prune only after 2 complete absent cycles.
- [x] `scripts/build.py`: static site generator (home, shop w/ search+sort,
      categories, product pages, sitemap, robots, manifest, search index,
      Product/Breadcrumb/WebSite JSON-LD, OG/Twitter meta, canonicals).
- [x] `scripts/validate.py` + `tests/test_parser.py` (2 tests passing).
- [x] `.github/workflows/sync-and-build.yml`: cron every 6h + manual;
      tests → sync → build → validate → commit catalog → artifact →
      optional Cloudflare Pages deploy when secrets exist.
- [x] Exclusions enforced: c/Ov6Wp5, c/e49nz2, c/7E9RP7, c/W2PywK,
      c/k5GzZL, Kill The Klan c/XraDm5 + c/aOyXP4, and
      Jesus/prophet/cross/religion/alcohol/weed terms by title/description.
- [x] Seed catalog: 8 verified products (LK Know, Favorite Child, Grillz,
      Always Late, Habibi Call Me Senator, LIMITED EDETION,
      "are you okay…", CANADA'S ALREADY GREAT). LK uses the local verified
      preview image; others show a branded placeholder until sync fills
      real mockups.
- [x] Build verified: 8 products, 4 categories, 16 sitemap URLs,
      17 HTML files, 248K dist, 0 missing internal links, 0 excluded IDs,
      local HTTP smoke test 200 for /, /shop/, product page, sitemap.

## Blocker / not done yet
- [ ] First LIVE catalog sync (~800 campaigns): the public storefront page
      could not be fetched from this environment on 2026-12-14, so the
      catalog is seed-only for now. The sync script is tested against a
      fixture; the first GitHub Actions run (or any machine with normal
      web access running `python3 scripts/sync.py`) imports the catalog
      incrementally — page 1 first for newest, then backfill by cursor
      across runs until a full cycle completes. Verify parser output on
      that first run; if ViralStyle markup differs, adjust regexes in
      `parse_storefront_page` (JSON-LD path is tried first).
- [ ] Deployment: NOT deployed, NOT indexed. Needs Mohamed's free GitHub
      repo + free Cloudflare Pages project (steps in README.md), then
      Search Console sitemap submission.
- [ ] `base_url` placeholder is https://tshirtshub.pages.dev — update in
      `config.json` if the Pages project name/domain differs.

## Resume commands
```bash
cd files/tshirts-hub-store
python3 -m unittest discover -s tests -v
python3 scripts/sync.py && python3 scripts/build.py && python3 scripts/validate.py
```

## Rules preserved
$0 only, no signups/spending by agent, no fake accounts, buy links go to
ViralStyle, never share excluded campaigns, do not invent product facts.
