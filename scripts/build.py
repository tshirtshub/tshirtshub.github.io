#!/usr/bin/env python3
"""Build the static T-shirts Hub storefront into dist/. Stdlib only."""
import html, json, math, shutil, sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from store_common import ROOT, categorize, is_excluded, load_json, product_slug, slugify

CFG = load_json("config.json", {})
BASE = CFG.get("base_url", "https://tshirtshub.pages.dev").rstrip("/")
BRAND = CFG.get("brand", "T-shirts Hub")
DIST = ROOT / "dist"
PAGE_SIZE = 48

CSS = """
:root{--bg:#0f1115;--panel:#171b22;--card:#1c212b;--text:#f4f6fb;--muted:#a7b0c0;--accent:#ffcf3f;--accent2:#ff5c39;--line:#2a3140;--radius:16px;--pin:#e60023;--space:8px}
*{box-sizing:border-box}body{margin:0;font-family:Inter,system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif;background:var(--bg);color:var(--text);line-height:1.55}
a{color:inherit;text-decoration:none}img{max-width:100%;display:block}
.wrap{width:min(1200px,calc(100% - 32px));margin:0 auto}
header{position:sticky;top:0;z-index:20;background:rgba(15,17,21,.92);backdrop-filter:blur(10px);border-bottom:1px solid var(--line)}
.nav{display:flex;align-items:center;gap:16px;min-height:64px;padding:8px 0}.logo{white-space:nowrap;font-weight:900;font-size:1.35rem;letter-spacing:-.02em}.logo span{color:var(--accent)}
.nav nav{display:flex;gap:18px;margin-left:auto;color:var(--muted);font-weight:600}.nav nav a:hover{color:var(--text)}
.hero{padding:64px 0 40px;background:radial-gradient(700px 320px at 15% 0%,rgba(255,207,63,.16),transparent),radial-gradient(700px 320px at 90% 10%,rgba(255,92,57,.14),transparent)}
.hero h1{font-size:clamp(2.2rem,6vw,4.2rem);line-height:1.02;margin:0 0 14px;letter-spacing:-.03em}.hero p{color:var(--muted);font-size:1.12rem;max-width:680px}
.btn{display:inline-block;background:var(--accent);color:#171300;font-weight:800;padding:12px 20px;border-radius:999px;border:0;cursor:pointer}.btn:hover{background:#ffd95e}
.btn.secondary{background:transparent;color:var(--text);border:1px solid var(--line)}
.toolbar{display:flex;flex-wrap:wrap;gap:10px;margin:26px 0}.toolbar input,.toolbar select{background:var(--panel);border:1px solid var(--line);color:var(--text);border-radius:999px;padding:11px 16px;font:inherit}
.toolbar input{flex:1 1 240px}:focus-visible{outline:3px solid var(--accent);outline-offset:2px}.skip{position:absolute;left:-9999px;top:0;background:var(--accent);color:#171300;padding:10px 16px;z-index:50;font-weight:800}.skip:focus{left:10px;top:10px}@media(prefers-reduced-motion:reduce){*{transition:none!important}}.chips{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0 6px}.chip{border:1px solid var(--line);border-radius:999px;padding:7px 13px;color:var(--muted);font-weight:600;font-size:.92rem}.chip:hover{color:var(--text);border-color:var(--accent)}
.grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px;padding:16px 0 40px}
.card{background:var(--card);border:1px solid var(--line);border-radius:var(--radius);overflow:hidden;display:flex;flex-direction:column;transition:transform .15s,border-color .15s}.card:hover{transform:translateY(-3px);border-color:#3d465c}
.thumb{aspect-ratio:1;background:#fff;display:flex;align-items:center;justify-content:center;overflow:hidden}.thumb img{width:100%;height:100%;object-fit:cover}
.placeholder{width:100%;height:100%;display:flex;flex-direction:column;gap:8px;align-items:center;justify-content:center;background:linear-gradient(145deg,#232a38,#141922);color:var(--accent);font-weight:900;font-size:2rem;text-align:center;padding:18px}.placeholder small{color:var(--muted);font-size:.8rem;font-weight:600}
.card .body{padding:16px;display:flex;flex-direction:column;gap:8px;flex:1}.card h3{margin:0;font-size:1rem;line-height:1.35;min-height:2.7em;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}.cat{color:var(--muted);font-size:.82rem;text-transform:uppercase;letter-spacing:.06em}
.price{font-weight:900;color:var(--accent);font-size:1.08rem;min-height:1.55em}.card .buy{margin-top:auto;text-align:center;width:100%}
section{padding:26px 0}h2{font-size:1.7rem;letter-spacing:-.02em}.muted{color:var(--muted)}
.crumbs{color:var(--muted);font-size:.92rem;padding:20px 0 0}.crumbs a:hover{color:var(--accent)}
.product{display:grid;grid-template-columns:1fr 1fr;gap:36px;padding:26px 0 50px}.product .thumb{border-radius:var(--radius);border:1px solid var(--line)}
.product h1{font-size:clamp(1.7rem,4vw,2.6rem);line-height:1.12;margin:8px 0 14px}.bigprice{font-size:1.6rem;font-weight:900;color:var(--accent)}
.note{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:16px;color:var(--muted)}
.pagination{display:flex;gap:8px;justify-content:center;padding:0 0 44px;flex-wrap:wrap}.pagination a{border:1px solid var(--line);padding:8px 14px;border-radius:999px}.pagination a.current{background:var(--accent);color:#171300;font-weight:800}
footer{border-top:1px solid var(--line);padding:34px 0;color:var(--muted)}footer .cols{display:flex;flex-wrap:wrap;gap:30px;justify-content:space-between}
@media(max-width:980px){.grid{grid-template-columns:repeat(3,minmax(0,1fr))}.hero-grid{grid-template-columns:1fr!important}.cat-grid{grid-template-columns:repeat(3,minmax(0,1fr))!important}}
@media(max-width:760px){.product{grid-template-columns:1fr}.nav{gap:10px}.nav nav{gap:10px;font-size:.88rem}.logo{font-size:1.05rem}.hero{padding-top:40px}.grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.cat-grid{grid-template-columns:repeat(2,minmax(0,1fr))!important}.steps{grid-template-columns:1fr!important}}
@media(max-width:430px){.nav nav a[href="/about/"]{display:none}.card .body{padding:12px}.btn{padding:11px 16px}.splash{padding:8px}.splash-card{padding:16px;max-height:calc(100dvh - 16px)}.splash-card h2{font-size:2rem}.splash-imgs{gap:8px;margin:14px 0}.splash-imgs img{max-height:28dvh}}
.pin-btn{display:inline-flex;align-items:center;gap:8px;background:var(--pin);color:#fff!important;font-weight:900;padding:10px 16px;border-radius:999px;white-space:nowrap}.pin-btn svg{width:18px;height:18px;fill:currentColor;flex:0 0 auto}.pin-btn:hover{filter:brightness(1.12)}
.hero-grid{display:grid;grid-template-columns:minmax(0,1.05fr) minmax(0,.95fr);gap:32px;align-items:center}
.hero-collage{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}.hero-collage a{border-radius:var(--radius);overflow:hidden;border:1px solid var(--line);background:#fff;aspect-ratio:1}.hero-collage img{width:100%;height:100%;object-fit:cover}
.hero-actions{display:flex;flex-wrap:wrap;gap:12px;align-items:center;margin:24px 0}.hero-search{display:flex;gap:8px;max-width:560px}.hero-search input{flex:1;min-width:0;background:var(--panel);border:1px solid var(--line);color:var(--text);border-radius:999px;padding:12px 16px;font:inherit}
.stats{display:flex;flex-wrap:wrap;gap:16px;color:var(--muted);font-weight:700}.stats strong{color:var(--text)}
.section-head{display:flex;align-items:end;justify-content:space-between;gap:16px}.section-head h2{margin:0}.section-head a{color:var(--accent);font-weight:800;white-space:nowrap}
.cat-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px;padding:16px 0 8px}.cat-tile{position:relative;border-radius:var(--radius);overflow:hidden;border:1px solid var(--line);background:var(--card);aspect-ratio:4/3}.cat-tile img{width:100%;height:100%;object-fit:cover}.cat-tile span{position:absolute;left:0;right:0;bottom:0;padding:28px 16px 12px;background:linear-gradient(transparent,rgba(0,0,0,.82));font-weight:900}.cat-tile small{display:block;color:#d7dce8;font-weight:700}
.steps{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}.step{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:20px}.step b{display:grid;place-items:center;width:40px;height:40px;border-radius:50%;background:var(--accent);color:#171300;margin-bottom:12px}
.pin-banner{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:16px;background:linear-gradient(135deg,#3a0a14,#171b22);border:1px solid #6b1224;border-radius:20px;padding:24px}
.splash{position:fixed;inset:0;z-index:100;background:rgba(8,10,14,.94);display:grid;place-items:center;padding:16px}.splash[hidden]{display:none}
.splash-card{width:min(880px,100%);max-height:calc(100dvh - 32px);overflow:auto;background:var(--panel);border:1px solid var(--line);border-radius:24px;padding:24px;text-align:center;box-shadow:0 24px 80px rgba(0,0,0,.5);margin:auto}
.splash-card h2{font-size:clamp(2rem,6vw,3.6rem);line-height:1.02;margin:8px 0}.splash-imgs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:20px 0;align-items:start}.splash-imgs img{width:100%;height:auto;max-height:36dvh;aspect-ratio:1;object-fit:cover;border-radius:16px;background:#fff}
.splash-actions{display:flex;flex-wrap:wrap;justify-content:center;gap:12px}.splash .enter{font-size:1.05rem;padding:14px 28px}
@media(prefers-reduced-motion:reduce){.card:hover{transform:none}}
"""

JS = """
const splash=document.querySelector('#splash');
if(splash){let entered=false;try{entered=localStorage.getItem('tshirtsHubEntered')==='1'}catch(e){}
if(!entered){splash.hidden=false;const enter=splash.querySelector('#enter-shop');if(enter)enter.focus();
const close=()=>{splash.hidden=true;try{localStorage.setItem('tshirtsHubEntered','1')}catch(e){}const h=document.querySelector('h1');if(h){h.tabIndex=-1;h.focus({preventScroll:true});}};
if(enter)enter.addEventListener('click',close);
splash.addEventListener('keydown',e=>{if(e.key==='Escape')close();});}}
const q=document.querySelector('#search'),sort=document.querySelector('#sort'),cat=document.querySelector('#category'),grid=document.querySelector('#grid'),count=document.querySelector('#count');
let index=null;
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function loadIndex(){if(!index){const r=await fetch('/search-index.json');index=await r.json();}return index;}
function card(p){const img=p.image?`<img loading="lazy" decoding="async" width="600" height="600" src="${esc(p.image)}" alt="${esc(p.title)}">`:`<div class="placeholder" aria-hidden="true">TH<small>Design preview on ViralStyle</small></div>`;
return `<article class="card"><a class="thumb" href="${esc(p.path)}">${img}</a><div class="body"><span class="cat">${esc(p.categories[0]||'Graphic Tees')}</span><h3><a href="${esc(p.path)}">${esc(p.title)}</a></h3>${p.price?`<span class="price">$${Number(p.price).toFixed(2)}</span>`:'<span class="price" aria-hidden="true"></span>'}<a class="btn buy" href="${esc(p.url)}" rel="nofollow sponsored noopener" target="_blank">Buy on ViralStyle</a></div></article>`;}
async function apply(){if(!q||!grid)return;const term=q.value.trim().toLowerCase();const data=await loadIndex();
let rows=data.filter(p=>(!term||(p.title+' '+p.categories.join(' ')).toLowerCase().includes(term))&&(!cat||!cat.value||p.categories.includes(cat.value)));
if(sort&&sort.value==='price-low')rows=[...rows].sort((a,b)=>(a.price??1e9)-(b.price??1e9));
if(sort&&sort.value==='price-high')rows=[...rows].sort((a,b)=>(b.price??-1)-(a.price??-1));
if(sort&&sort.value==='title')rows=[...rows].sort((a,b)=>a.title.localeCompare(b.title));
grid.innerHTML=rows.slice(0,96).map(card).join('')||'<div class="note"><strong>No designs match.</strong><br>Try another word or clear the category filter.</div>';
if(count)count.textContent=rows.length+' design'+(rows.length===1?'':'s')+(rows.length>96?' (showing first 96)':'');}
if(q){q.addEventListener('input',apply);const params=new URLSearchParams(location.search);if(params.get('q')){q.value=params.get('q');apply();}}
if(sort)sort.addEventListener('change',apply);
if(cat)cat.addEventListener('change',apply);
"""

def esc(x): return html.escape(str(x or ""), quote=True)

def price_text(p):
    return f"${float(p['price']):.2f}" if p.get("price") else ""

def meta_desc(p):
    d = (p.get("description") or "").strip()
    if len(d) >= 70:
        return d[:157].rsplit(" ", 1)[0] + "…"
    price = f" From {price_text(p)}." if p.get("price") else ""
    return f"Shop the {p['title']} at {BRAND}.{price} Secure checkout, printing and shipping handled by ViralStyle."[:150].rsplit(" ",1)[0] + "…"

PIN_ICON = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2a10 10 0 0 0-3.64 19.32c-.05-.82-.1-2.07.02-2.97l1.17-4.96s-.3-.6-.3-1.48c0-1.39.8-2.42 1.81-2.42.85 0 1.27.64 1.27 1.41 0 .86-.55 2.14-.83 3.33-.24 1 .5 1.81 1.48 1.81 1.78 0 3.14-1.87 3.14-4.57 0-2.39-1.72-4.06-4.17-4.06a4.33 4.33 0 0 0-4.51 4.34c0 .86.33 1.78.75 2.28a.3.3 0 0 1 .07.29l-.28 1.13c-.04.18-.15.22-.34.13-1.25-.58-2.03-2.4-2.03-3.87 0-3.15 2.29-6.04 6.6-6.04 3.46 0 6.16 2.47 6.16 5.77 0 3.45-2.17 6.22-5.19 6.22-1.01 0-1.97-.53-2.29-1.15l-.63 2.38c-.23.87-.84 1.97-1.25 2.64A10 10 0 1 0 12 2Z"/></svg>'
def pin_btn(label="Pinterest"):
    return f'<a class="pin-btn" href="{esc(CFG.get("pinterest_url","https://www.pinterest.com/TshirtsHub212/"))}" target="_blank" rel="noopener">{PIN_ICON}{esc(label)}</a>'

def layout(title, desc, path, body, schema=None, og_image="", robots="index,follow,max-image-preview:large"):
    canon = BASE + path
    schema_html = ""
    if schema:
        schema_html = '<script type="application/ld+json">' + json.dumps(schema, ensure_ascii=False) + "</script>"
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(canon)}"><meta name="robots" content="{robots}">
<meta property="og:type" content="website"><meta property="og:site_name" content="{esc(BRAND)}">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(canon)}">{f'<meta property="og:image" content="{esc(og_image)}">' if og_image else ''}
<meta name="twitter:card" content="summary_large_image"><meta name="theme-color" content="#0f1115">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml"><link rel="manifest" href="/manifest.webmanifest">
<link rel="stylesheet" href="/assets/style.css">{schema_html}</head>
<body><a class="skip" href="#main">Skip to content</a><header><div class="wrap nav"><a class="logo" href="/">T-shirts <span>Hub</span></a>
<nav aria-label="Main"><a href="/shop/">Shop</a><a href="/categories/">Categories</a><a href="/about/">About</a>{pin_btn()}</nav></div></header>
<main id="main">{body}</main>
<footer><div class="wrap cols"><div><strong>{esc(BRAND)}</strong><br>Funny, viral and quote graphic tees.<br>Checkout, printing and shipping are handled securely by ViralStyle.</div>
<div><a href="/shop/">All designs</a><br><a href="/categories/">Categories</a><br><a href="/about/">About &amp; how buying works</a><br><br>{pin_btn("Follow on Pinterest")}</div></div></footer>
<script src="/assets/app.js" defer></script></body></html>"""

def card(p, eager=False):
    img = (f'<img loading="{"eager" if eager else "lazy"}" {"fetchpriority=high " if eager else ""}decoding="async" width="600" height="600" src="{esc(p["image"])}" alt="{esc(p["title"])}">'
           if p.get("image") else '<div class="placeholder">TH<small>Design preview on ViralStyle</small></div>')
    price = f'<span class="price">{price_text(p)}</span>' if p.get("price") else '<span class="price" aria-hidden="true"></span>'
    return f"""<article class="card"><a class="thumb" href="{p['path']}">{img}</a><div class="body">
<span class="cat">{esc(p['categories'][0])}</span><h3><a href="{p['path']}">{esc(p['title'])}</a></h3>{price}
<a class="btn buy" href="{esc(p['url'])}" rel="nofollow sponsored noopener" target="_blank">Buy on ViralStyle</a></div></article>"""

def write_page(path, content):
    target = DIST / path.lstrip("/")
    if path.endswith("/"):
        target = target / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return path

def pagination(base_path, page, total_pages):
    if total_pages <= 1:
        return ""
    links = []
    for n in range(1, total_pages + 1):
        href = base_path if n == 1 else f"{base_path}page/{n}/"
        links.append(f'<a class="{"current" if n == page else ""}" href="{href}">{n}</a>')
    return '<nav class="pagination" aria-label="Pages">' + "".join(links) + "</nav>"

def listing_pages(base_path, title, desc, products, intro, categories=None):
    urls, total = [], max(1, math.ceil(len(products) / PAGE_SIZE))
    for page in range(1, total + 1):
        chunk = products[(page - 1) * PAGE_SIZE: page * PAGE_SIZE]
        path = base_path if page == 1 else f"{base_path}page/{page}/"
        toolbar = """<div class="toolbar"><input id="search" type="search" placeholder="Search designs…" aria-label="Search designs">
<select id="category" aria-label="Filter by category"><option value="">All categories</option>{''.join(f'<option value="{esc(c)}">{esc(c)}</option>' for c in (categories or []))}</select>
<select id="sort" aria-label="Sort designs"><option value="new">Newest first</option><option value="price-low">Price: low to high</option>
<option value="price-high">Price: high to low</option><option value="title">Title A–Z</option></select></div><p id="count" class="muted" role="status" aria-live="polite"></p>""" if base_path == "/shop/" and page == 1 else ""
        body = f"""<div class="wrap"><section><h1>{esc(title)}</h1><p class="muted">{esc(intro)}</p>{toolbar}
<div class="grid" id="grid">{''.join(card(p) for p in chunk)}</div>{pagination(base_path, page, total)}</section></div>"""
        page_title = title if page == 1 else f"{title} – Page {page}"
        page_desc = desc if page == 1 else f"{desc} Page {page} of {total}."
        urls.append(write_page(path, layout(f"{page_title} | {BRAND}", page_desc, path, body)))
    return urls

def main():
    exclusions = load_json("data/exclusions.json", {})
    catalog = load_json("data/products.json", {"products": []})
    products = [p for p in catalog.get("products", []) if not is_excluded(p, exclusions)]
    taken = set()
    for p in products:
        p["slug"] = product_slug(p, taken)
        p["path"] = f"/products/{p['slug']}/"
        p["categories"] = categorize(p)
    if DIST.exists():
        shutil.rmtree(DIST)
    (DIST / "assets").mkdir(parents=True)
    (DIST / "assets/style.css").write_text(CSS, encoding="utf-8")
    (DIST / "assets/app.js").write_text(JS, encoding="utf-8")
    (DIST / "assets/favicon.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#0f1115"/>'
        '<text x="32" y="42" font-family="Arial" font-size="26" font-weight="900" fill="#ffcf3f" text-anchor="middle">TH</text></svg>',
        encoding="utf-8")
    if (ROOT / "assets").exists():
        for f in (ROOT / "assets").iterdir():
            if f.is_file():
                shutil.copy2(f, DIST / "assets" / f.name)
    urls = []
    cats = {}
    for p in products:
        for c in p["categories"]:
            cats.setdefault(c, []).append(p)
    chips = "".join(f'<a class="chip" href="/categories/{slugify(c)}/">{esc(c)} ({len(v)})</a>'
                    for c, v in sorted(cats.items(), key=lambda kv: -len(kv[1])))
    with_images = sorted([p for p in products if p.get("image")], key=lambda p: (0 if "front" in p["image"] else 1, 0 if p.get("price") else 1))
    featured = with_images[:8]
    trending = with_images[8:16] or featured
    latest = products[:24]
    hero_imgs = with_images[:4]
    splash_imgs = with_images[:3]
    cat_tiles = ""
    for c, items in sorted(cats.items(), key=lambda kv: -len(kv[1])):
        img = next((x["image"] for x in items if x.get("image")), "")
        cat_tiles += (f'<a class="cat-tile" href="/categories/{slugify(c)}/">'
                      + (f'<img loading="lazy" decoding="async" width="600" height="450" src="{esc(img)}" alt="{esc(c)} t-shirt designs">' if img else "")
                      + f'<span>{esc(c)}<small>{len(items)} design{"s" if len(items)!=1 else ""}</small></span></a>')
    home_schema = {"@context": "https://schema.org", "@type": "WebSite", "name": BRAND, "url": BASE + "/",
                   "potentialAction": {"@type": "SearchAction", "target": BASE + "/shop/?q={query}", "query-input": "required name=query"}}
    splash = f"""<div class="splash" id="splash" role="dialog" aria-modal="true" aria-labelledby="splash-title" hidden>
<div class="splash-card"><div class="logo">T-shirts <span>Hub</span></div>
<h2 id="splash-title">Graphic tees people actually ask for.</h2>
<p class="muted">Funny, viral, quote and streetwear designs — synced daily, bought securely on ViralStyle.</p>
<div class="splash-imgs">{''.join(f'<img decoding="async" width="600" height="600" src="{esc(x["image"])}" alt="{esc(x["title"])}">' for x in splash_imgs)}</div>
<div class="splash-actions"><button class="btn enter" id="enter-shop" type="button">Enter Shop</button>{pin_btn("Follow on Pinterest")}</div>
</div></div>"""
    home = f"""{splash}<div class="hero"><div class="wrap hero-grid"><div>
<h1>Graphic tees people actually ask for.</h1>
<p>Browse {len(products)} funny, viral, quote and streetwear designs from {BRAND}. Pick a design and complete your secure purchase on ViralStyle.</p>
<form class="hero-search" action="/shop/" method="get" role="search"><input name="q" type="search" placeholder="Search designs…" aria-label="Search designs"><button class="btn" type="submit">Search</button></form>
<div class="hero-actions"><a class="btn" href="/shop/">Shop all designs</a>{pin_btn("Follow on Pinterest")}</div>
<div class="stats"><span><strong>{len(products)}</strong> designs</span><span><strong>{len(cats)}</strong> categories</span><span>Synced <strong>every 24 hours</strong></span></div>
</div><div class="hero-collage">{''.join(f'<a href="{x["path"]}"><img loading="eager" fetchpriority="high" decoding="async" width="600" height="600" src="{esc(x["image"])}" alt="{esc(x["title"])}"></a>' for x in hero_imgs)}</div>
</div></div>
<div class="wrap">
<section><div class="section-head"><h2>Shop by category</h2><a href="/categories/">All categories →</a></div><div class="cat-grid">{cat_tiles}</div></section>
<section><div class="section-head"><h2>Featured designs</h2><a href="/shop/">Shop all →</a></div><div class="grid">{''.join(card(p) for p in featured)}</div></section>
<section><div class="section-head"><h2>Trending now</h2><a href="/shop/">More designs →</a></div><div class="grid">{''.join(card(p) for p in trending)}</div></section>
<section><div class="section-head"><h2>Latest designs</h2><a href="/shop/">See every design →</a></div><div class="grid">{''.join(card(p) for p in latest)}</div></section>
<section><h2>How buying works</h2><div class="steps">
<div class="step"><b>1</b><h3>Pick a design</h3><p class="muted">Search or browse categories here at T-shirts Hub.</p></div>
<div class="step"><b>2</b><h3>Choose size &amp; colour</h3><p class="muted">The Buy button opens the exact design on ViralStyle.</p></div>
<div class="step"><b>3</b><h3>Secure checkout</h3><p class="muted">ViralStyle handles payment, printing, shipping and buyer support.</p></div>
</div></section>
<section><div class="pin-banner"><div><h2>New designs on Pinterest</h2><p class="muted">Follow @TshirtsHub212 for fresh graphic tee ideas and direct design links.</p></div>{pin_btn("Open Pinterest")}</div></section>
</div>"""
    urls.append(write_page("/", layout(f"{BRAND} – Funny & Viral Graphic T-Shirts",
                                       f"Shop {len(products)} funny, viral and quote graphic t-shirt designs at {BRAND}. Secure checkout on ViralStyle.",
                                       "/", home, home_schema, hero_imgs[0]["image"] if hero_imgs else "")))
    urls += listing_pages("/shop/", "All Graphic T-Shirt Designs",
                          f"Browse and search every {BRAND} graphic tee design. Buy securely on ViralStyle.",
                          products, "Search the full collection, sort by price, and buy securely on ViralStyle.", sorted(cats))
    cat_body = f"""<div class="wrap"><section><h1>Design Categories</h1><p class="muted">Find graphic tees by theme — categories follow ViralStyle marketplace groupings where designs support them.</p>
<div class="cat-grid">{cat_tiles}</div></section></div>"""
    urls.append(write_page("/categories/", layout(f"Categories | {BRAND}",
                                                  f"Browse {BRAND} graphic t-shirt categories: animals, family, holidays, occupations, sports, entertainment and funny quotes.",
                                                  "/categories/", cat_body)))
    for cat, items in sorted(cats.items()):
        urls += listing_pages(f"/categories/{slugify(cat)}/", f"{cat} T-Shirts",
                              f"Shop {cat.lower()} graphic t-shirt designs at {BRAND}. Secure checkout on ViralStyle.",
                              items, f"{len(items)} {cat.lower()} design{'s' if len(items) != 1 else ''} in the collection.")
    from collections import Counter
    title_counts = Counter(p["title"].strip().lower() for p in products)
    for p in products:
        p["_seo_title"] = p["title"] if title_counts[p["title"].strip().lower()] == 1 else f"{p['title']} ({p['categories'][0]})"
    # disambiguate remaining identical SEO titles with slug suffix
    seen_titles = set()
    for p in products:
        if p["_seo_title"].lower() in seen_titles:
            p["_seo_title"] = f"{p['_seo_title']} – {p['slug'].rsplit('-',1)[-1]}"
        seen_titles.add(p["_seo_title"].lower())
    seen_desc = set()
    for p in products:
        d = meta_desc(p)
        if d in seen_desc:
            d = (d.rstrip(".") + f" — {p['categories'][0]} design at {BRAND}.")[:157].rsplit(" ",1)[0] + "…"
        seen_desc.add(d)
        p["_desc"] = d
    for p in products:
        related = [x for x in cats.get(p["categories"][0], []) if x is not p][:4]
        if len(related) < 4:
            related += [x for x in products if x is not p and x not in related][:4 - len(related)]
        img = (f'<img decoding="async" width="900" height="900" src="{esc(p["image"])}" alt="{esc(p["title"])}">'
               if p.get("image") else '<div class="placeholder">TH<small>See the full design preview on ViralStyle</small></div>')
        desc = p["_desc"]
        schema = [{"@context": "https://schema.org", "@type": "Product", "name": p["title"],
                   "description": desc, "url": BASE + p["path"], "brand": {"@type": "Brand", "name": BRAND},
                   **({"image": p["image"] if p["image"].startswith("http") else BASE + p["image"]} if p.get("image") else {}),
                   **({"offers": {"@type": "Offer", "url": p["url"], "priceCurrency": p.get("currency", "USD"),
                                  "price": f"{float(p['price']):.2f}"}} if p.get("price") else {})},
                  {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                      {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"},
                      {"@type": "ListItem", "position": 2, "name": p["categories"][0],
                       "item": BASE + f"/categories/{slugify(p['categories'][0])}/"},
                      {"@type": "ListItem", "position": 3, "name": p["title"], "item": BASE + p["path"]}]}]
        body = f"""<div class="wrap"><nav class="crumbs"><a href="/">Home</a> › <a href="/categories/{slugify(p['categories'][0])}/">{esc(p['categories'][0])}</a> › {esc(p['title'])}</nav>
<div class="product"><div class="thumb">{img}</div><div><span class="cat">{esc(p['categories'][0])}</span>
<h1>{esc(p['title'])}</h1>{f'<p class="bigprice">{price_text(p)}</p>' if p.get('price') else ''}
<p class="muted">{esc(p.get('description') or desc)}</p>
<p><a class="btn" href="{esc(p['url'])}" rel="nofollow sponsored noopener" target="_blank">Buy this design on ViralStyle</a></p>
<div class="note">Size, colour and final price are confirmed on ViralStyle before checkout. ViralStyle handles secure payment, printing, shipping and buyer support.</div>
</div></div>{f'<section><h2>You may also like</h2><div class="grid">{"".join(card(x) for x in related)}</div></section>' if related else ''}</div>"""
        og = p["image"] if p.get("image", "").startswith("http") else (BASE + p["image"] if p.get("image") else "")
        urls.append(write_page(p["path"], layout(f"{p['_seo_title']} | {BRAND}", desc, p["path"], body, schema, og)))
    about = f"""<div class="wrap"><section><h1>About {BRAND}</h1>
<p>{BRAND} collects funny, viral, quote and streetwear graphic tee designs in one searchable storefront.</p>
<h2>How buying works</h2><p>Every Buy button opens the design on ViralStyle. There you choose size and colour and complete secure checkout. ViralStyle handles payment, printing, shipping and buyer support.</p>
<h2>New designs</h2><p>The catalog syncs automatically from the public ViralStyle storefront, so new designs appear here without manual listing work.</p>
<p>Follow new designs on <a href="{esc(CFG.get('pinterest_url',''))}" rel="noopener" target="_blank">Pinterest @TshirtsHub212</a>.</p></section></div>"""
    urls.append(write_page("/about/", layout(f"About | {BRAND}", f"About {BRAND} and how buying graphic tees through ViralStyle works.", "/about/", about)))
    write_page("/404.html", layout(f"Page not found | {BRAND}", "This page could not be found.",
                                   "/404.html", '<div class="wrap"><section><h1>Page not found</h1><p class="muted">The design may have ended or moved.</p><p><a class="btn" href="/shop/">Browse all designs</a></p></section></div>', robots="noindex,follow"))
    today = date.today().isoformat()
    sitemap = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    lastmod = {p["path"]: (p.get("last_seen") or today) for p in products}
    for u in urls:
        sitemap.append(f"<url><loc>{esc(BASE + u)}</loc><lastmod>{lastmod.get(u, today)}</lastmod></url>")
    sitemap.append("</urlset>")
    (DIST / "sitemap.xml").write_text("\n".join(sitemap) + "\n", encoding="utf-8")
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    (DIST / "manifest.webmanifest").write_text(json.dumps(
        {"name": BRAND, "short_name": "T-shirts Hub", "start_url": "/", "display": "standalone",
         "background_color": "#0f1115", "theme_color": "#0f1115",
         "icons": [{"src": "/assets/favicon.svg", "sizes": "any", "type": "image/svg+xml"}]}, indent=2), encoding="utf-8")
    (DIST / "search-index.json").write_text(json.dumps(
        [{k: p.get(k) for k in ("title", "url", "image", "price", "path", "categories")} for p in products],
        ensure_ascii=False), encoding="utf-8")
    print(f"products={len(products)} categories={len(cats)} pages={len(urls)} dist={DIST}")

if __name__ == "__main__":
    main()
