# T-shirts Hub — zero-cost POD storefront

Professional static storefront for Mohamed's ViralStyle catalog. Products sync
from the public ViralStyle storefront; every Buy button goes directly to the
ViralStyle campaign for secure checkout. Built to run at **$0**: GitHub
Actions (free) + Cloudflare Pages free `*.pages.dev` subdomain.

## How it works

- `scripts/sync.py` — gently crawls the public storefront pagination
  (`/store/nicolasanna/Unique-T-Shirt-Designs-Collection/<page>`), extracts
  campaign URL, title, image and price, and merges into `data/products.json`.
  Incremental and resumable via `data/sync-state.json`: page 1 is re-checked
  every run for new products, backfill continues from the saved cursor
  (12 pages/run, 1.5s between requests). Products are only pruned after two
  complete catalog cycles where they were absent.
- `data/exclusions.json` — never-share campaign IDs (copyright-removed,
  Kill The Klan) plus blocked religious/alcohol/weed terms, filtered by
  title/description at sync and build time.
- `scripts/build.py` — generates `dist/`: home, searchable/sortable shop,
  category pages, one SEO page per product (unique title/meta, canonical,
  Open Graph, Product + Breadcrumb JSON-LD), `sitemap.xml`, `robots.txt`,
  PWA manifest, client-side search index. Mobile-first, no frameworks.
- `.github/workflows/sync-and-build.yml` — runs every 6 hours and on demand:
  tests → sync → build → validate → commit catalog → upload `dist` artifact →
  deploy to Cloudflare Pages if secrets are set.

## Local commands

```bash
python3 -m unittest discover -s tests -v
python3 scripts/sync.py            # live catalog sync (resumable)
python3 scripts/build.py           # generate dist/
python3 scripts/validate.py        # exclusions, pages, sitemap, buy links
python3 -m http.server 8765 --directory dist
```

Change the public URL in `config.json` (`base_url`) when a custom domain is
added later; canonicals, sitemap and schema follow automatically.

## Free deployment (one-time, needs Mohamed's accounts)

1. Create a free GitHub account/repo and push this folder.
2. Create a free Cloudflare account → Workers & Pages → Create → Pages →
   Connect to Git → pick the repo. Build command: `python3 scripts/build.py`,
   output directory: `dist`. You get `https://tshirtshub.pages.dev` free.
   (Or set `CLOUDFLARE_API_TOKEN` + `CLOUDFLARE_ACCOUNT_ID` repo secrets and
   the workflow deploys automatically after each sync.)
3. Google Search Console (free): add the `pages.dev` URL as a URL-prefix
   property, verify with the HTML tag/file method, submit
   `https://tshirtshub.pages.dev/sitemap.xml`.
4. Link the store from Pinterest (@TshirtsHub212) profile and pins, and from
   Threads/Facebook bios, to start earning indexing signals.

## Notes

- No paid services, no API keys required. Python 3 stdlib only.
- Prices/images come only from the public ViralStyle pages; nothing invented.
- See `STATE.md` for exact progress and the next step.
