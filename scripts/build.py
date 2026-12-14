#!/usr/bin/env python3
"""Build the static T-shirts Hub storefront into dist/. Stdlib only."""
import html, json, math, shutil, sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from store_common import PRODUCT_TYPE_ORDER, ROOT, categorize, is_excluded, load_json, product_slug, product_type, slugify

CFG = load_json("config.json", {})
BASE = CFG.get("base_url", "https://tshirtshub.github.io").rstrip("/")
PIN_URL = CFG.get("pinterest_url", "https://www.pinterest.com/TshirtsHub212/_created/")
BRAND = CFG.get("brand", "T-shirts Hub")
DIST = ROOT / "dist"
PAGE_SIZE = 48

CSS = r"""
:root{--bg:#0f1115;--panel:#171b22;--card:#1c212b;--text:#f4f6fb;--muted:#aeb8c8;--accent:#ffcf3f;--accent2:#ff5c39;--line:#2a3140;--radius:16px;--pin:#d60020;color-scheme:dark}
*{box-sizing:border-box}
html{scroll-behavior:smooth;scroll-padding-top:84px}
body{margin:0;font-family:Inter,system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;background:var(--bg);color:var(--text);line-height:1.55;overflow-x:clip;-webkit-font-smoothing:antialiased}
body.locked{overflow:hidden}
a{color:inherit;text-decoration:none}
img{max-width:100%;display:block;color:#3c4454;font-size:.85rem;line-height:1.35}
h1{font-size:clamp(1.9rem,4.5vw,2.7rem);line-height:1.12;letter-spacing:-.025em;margin:0 0 12px}
h2{font-size:clamp(1.35rem,3vw,1.7rem);line-height:1.2;letter-spacing:-.02em;margin:0 0 12px}
h3{line-height:1.3}
p{margin:0 0 14px}
[tabindex="-1"]:focus{outline:none}
:focus-visible{outline:3px solid var(--accent);outline-offset:2px;border-radius:4px}
::selection{background:var(--accent);color:#171300}
.wrap{width:min(1200px,calc(100% - 32px));margin:0 auto}
.prose{max-width:760px}
.muted{color:var(--muted)}
.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.skip{position:fixed;left:10px;top:10px;transform:translateY(-300%);background:var(--accent);color:#171300;padding:10px 16px;z-index:200;font-weight:800;border-radius:999px}
.skip:focus{transform:none}
header{position:sticky;top:0;z-index:20;background:rgba(15,17,21,.94);backdrop-filter:blur(10px);border-bottom:1px solid var(--line)}
.nav{display:flex;align-items:center;gap:18px;min-height:64px;padding:8px 0}
.logo{white-space:nowrap;font-weight:900;font-size:1.35rem;letter-spacing:-.02em;line-height:1}
.logo span{color:var(--accent)}
.nav nav{display:flex;align-items:center;gap:6px;margin-left:auto;color:var(--muted);font-weight:600}
.nav nav a{padding:9px 12px;border-radius:999px;line-height:1}
.nav nav a:hover{color:var(--text);background:var(--panel)}
.nav nav a[aria-current="page"]{color:var(--accent)}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;background:var(--accent);color:#171300;font-weight:800;padding:12px 20px;border-radius:999px;border:1px solid transparent;cursor:pointer;font:inherit;line-height:1.2;text-align:center}
.btn:hover{background:#ffd95e}
.btn.secondary{background:transparent;color:var(--text);border-color:var(--line)}
.btn.secondary:hover{border-color:var(--accent);color:var(--accent)}
.pin-btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;background:var(--pin);color:#fff;font-weight:900;padding:10px 16px;border-radius:999px;white-space:nowrap;line-height:1.2}
.pin-btn svg{width:18px;height:18px;fill:currentColor;flex:0 0 auto}
.pin-btn:hover{background:#f00028}
.hero{padding:64px 0 48px;background:radial-gradient(700px 320px at 15% 0%,rgba(255,207,63,.16),transparent),radial-gradient(700px 320px at 90% 10%,rgba(255,92,57,.14),transparent)}
.hero h1{font-size:clamp(2.2rem,6vw,4.2rem);line-height:1.02;margin:0 0 16px;letter-spacing:-.03em}
.hero .lead{color:var(--muted);font-size:1.12rem;max-width:680px;margin:0 0 24px}
.hero-grid{display:grid;grid-template-columns:minmax(0,1.05fr) minmax(0,.95fr);gap:36px;align-items:center}
.hero-collage{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
.hero-collage a{border-radius:var(--radius);overflow:hidden;border:1px solid var(--line);background:#f4f4f5;aspect-ratio:1}
.hero-collage img{width:100%;height:100%;object-fit:cover}
.hero-actions{display:flex;flex-wrap:wrap;gap:12px;align-items:center;margin:20px 0 24px}
.stats{display:flex;flex-wrap:wrap;gap:10px 22px;color:var(--muted);font-weight:700;border-top:1px solid var(--line);padding-top:18px}
.stats strong{color:var(--text)}
section{padding:34px 0}
.section-head{display:flex;align-items:end;justify-content:space-between;gap:16px;margin-bottom:4px}
.section-head h2{margin:0}
.section-head a{color:var(--accent);font-weight:800;white-space:nowrap;padding:4px 0}
.toolbar{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:24px 0 8px}
.toolbar select{background:var(--panel);border:1px solid var(--line);color:var(--text);border-radius:999px;padding:11px 16px;font:inherit;min-width:0;min-height:48px}
#count{margin:8px 0 0;min-height:1.55em}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:16px 0 4px}
.chip{display:inline-flex;align-items:center;min-height:38px;border:1px solid var(--line);border-radius:999px;padding:7px 14px;color:var(--muted);font-weight:600;font-size:.92rem}
.chip:hover{color:var(--text);border-color:var(--accent)}
.grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px;padding:16px 0 8px}
.card{background:var(--card);border:1px solid var(--line);border-radius:var(--radius);overflow:hidden;display:flex;flex-direction:column;transition:transform .15s,border-color .15s}
.card:hover{transform:translateY(-3px);border-color:#3d465c}
.thumb{aspect-ratio:1;background:#f4f4f5;display:flex;align-items:center;justify-content:center;overflow:hidden}
.thumb img{width:100%;height:100%;object-fit:cover}
.placeholder{width:100%;height:100%;display:flex;flex-direction:column;gap:8px;align-items:center;justify-content:center;background:linear-gradient(145deg,#232a38,#141922);color:var(--accent);font-weight:900;font-size:2rem;text-align:center;padding:18px}
.placeholder small{color:var(--muted);font-size:.8rem;font-weight:600}
.card .body{padding:16px;display:flex;flex-direction:column;gap:8px;flex:1}
.card h3{margin:0;font-size:1rem;line-height:1.35;height:2.7em;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;overflow-wrap:anywhere}
.cat{color:var(--muted);font-size:.78rem;font-weight:700;text-transform:uppercase;letter-spacing:.07em;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;line-height:1.4}
.price{font-weight:900;color:var(--accent);font-size:1.08rem;line-height:1.4;min-height:1.4em}
.card .buy{margin-top:auto;width:100%;white-space:nowrap;padding:12px 10px}
.crumbs{color:var(--muted);font-size:.92rem;padding:22px 0 0;line-height:1.6;overflow-wrap:anywhere}
.crumbs a:hover{color:var(--accent)}
.product{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:40px;padding:24px 0 16px;align-items:start}
.product .thumb{border-radius:var(--radius);border:1px solid var(--line)}
.product h1{font-size:clamp(1.7rem,4vw,2.6rem);margin:10px 0 14px;overflow-wrap:anywhere}
.bigprice{font-size:1.6rem;font-weight:900;color:var(--accent);margin:0 0 16px;line-height:1.2}
.buy-row{display:flex;flex-wrap:wrap;gap:12px;margin:20px 0}
.details{list-style:none;margin:0 0 20px;padding:16px 18px;background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);color:var(--muted);display:grid;gap:8px}
.details li{padding-left:24px;position:relative}
.details li::before{content:"✓";position:absolute;left:0;color:var(--accent);font-weight:900}
.note{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:16px 18px;color:var(--muted)}
.pagination{display:flex;gap:8px;justify-content:center;padding:22px 0 14px;flex-wrap:wrap}
.pagination a{border:1px solid var(--line);min-width:44px;min-height:44px;display:inline-flex;align-items:center;justify-content:center;padding:8px 14px;border-radius:999px;font-weight:700}
.pagination a:hover{border-color:var(--accent)}
.pagination a.current{background:var(--accent);color:#171300;font-weight:900;border-color:transparent}
.cat-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px;padding:16px 0 8px}
.cat-tile{position:relative;border-radius:var(--radius);overflow:hidden;border:1px solid var(--line);background:var(--card);aspect-ratio:4/3}
.cat-tile img{width:100%;height:100%;object-fit:cover}
.cat-tile span{position:absolute;left:0;right:0;bottom:0;padding:32px 16px 14px;background:linear-gradient(transparent,rgba(0,0,0,.85));font-weight:900;line-height:1.3}
.cat-tile small{display:block;color:#d7dce8;font-weight:700;margin-top:2px}
.cat-tile:hover{border-color:#3d465c}
.steps{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(250px,100%),1fr));gap:16px;margin-top:16px}
.step{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:22px}
.step b{display:grid;place-items:center;width:40px;height:40px;border-radius:50%;background:var(--accent);color:#171300;margin-bottom:14px}
.step h3{margin:0 0 8px}
.step p{margin:0}
.pin-banner{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:18px;background:linear-gradient(135deg,#3a0a14,#171b22);border:1px solid #6b1224;border-radius:20px;padding:26px}
.pin-banner h2{margin:0 0 6px}
.pin-banner p{margin:0}
footer{border-top:1px solid var(--line);padding:42px 0 0;color:var(--muted);margin-top:26px}
footer .cols{display:grid;grid-template-columns:minmax(0,1.4fr) minmax(0,.7fr) minmax(0,.9fr);gap:34px;padding-bottom:34px}
footer h2{font-size:1rem;color:var(--text);margin:0 0 12px;letter-spacing:0}
footer .foot-links{display:grid;gap:4px;justify-items:start}
footer .foot-links a{padding:5px 0;line-height:1.4}
footer .foot-links a:hover{color:var(--accent)}
.foot-bottom{border-top:1px solid var(--line);padding:18px 0 24px;display:flex;flex-wrap:wrap;gap:8px 24px;justify-content:space-between;font-size:.9rem}
.splash{position:fixed;inset:0;z-index:100;background:rgba(8,10,14,.95);display:grid;place-items:center;padding:16px}
.splash[hidden]{display:none}
.splash-card{width:min(880px,100%);max-height:calc(100dvh - 32px);overflow:auto;background:var(--panel);border:1px solid var(--line);border-radius:24px;padding:28px;text-align:center;box-shadow:0 24px 80px rgba(0,0,0,.5);margin:auto}
.splash-card h2{font-size:clamp(2rem,6vw,3.6rem);line-height:1.04;margin:10px 0 12px;letter-spacing:-.025em}
.splash-card .logo{font-size:1.15rem}
.splash-imgs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:22px 0}
.splash-imgs img{width:100%;height:100%;aspect-ratio:1;object-fit:cover;border-radius:16px;background:#f4f4f5}
.splash-actions{display:flex;flex-wrap:wrap;justify-content:center;gap:12px}
.splash .enter{font-size:1.05rem;padding:14px 30px}
@media(max-width:980px){
.grid{grid-template-columns:repeat(3,minmax(0,1fr))}
.hero-grid{grid-template-columns:minmax(0,1fr)}
.cat-grid{grid-template-columns:repeat(3,minmax(0,1fr))}
footer .cols{grid-template-columns:1fr 1fr}
}
@media(max-width:760px){
html{scroll-padding-top:118px}
.product{grid-template-columns:1fr;gap:24px}
.hero{padding:40px 0 36px}
.grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.cat-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
section{padding:26px 0}
.toolbar{grid-template-columns:minmax(0,1fr)}
.toolbar select{width:100%}
.card .body{padding:12px;gap:6px}
.card .buy{font-size:.86rem;padding:11px 6px}
.cat{font-size:.68rem;letter-spacing:.03em}
.buy-row .btn,.buy-row .pin-btn{flex:1 1 100%}
.pin-banner{padding:22px}
footer .cols{grid-template-columns:1fr;gap:26px}
}
@media(max-width:640px){
.nav{flex-wrap:wrap;gap:8px 12px;min-height:0;padding:10px 0 6px}
.logo{font-size:1.18rem}
.nav .pin-btn{margin-left:auto;padding:9px 14px;font-size:.92rem}
.nav nav{order:3;flex:1 1 100%;margin-left:0;justify-content:space-between;border-top:1px solid var(--line);padding-top:4px}
.nav nav a{padding:10px 8px}
}
@media(max-width:430px){
.wrap{width:calc(100% - 24px)}
.hero-actions .btn,.hero-actions .pin-btn{flex:1 1 auto}
.splash{padding:10px}
.splash-card{padding:20px 16px;max-height:calc(100dvh - 20px)}
.splash-imgs{gap:8px;margin:16px 0}
.splash-actions .btn,.splash-actions .pin-btn{flex:1 1 100%}
.stats{gap:8px 16px}
.section-head a{white-space:normal;text-align:right}
}
@media(prefers-reduced-motion:reduce){
html{scroll-behavior:auto}
*,*::before,*::after{transition:none!important;animation:none!important}
.card:hover{transform:none}
}
.pagination[hidden]{display:none}
"""

JS = r"""
const splash=document.querySelector('#splash');
if(splash){let entered=false;try{entered=localStorage.getItem('tshirtsHubEntered')==='1'}catch(e){}
if(!entered){splash.hidden=false;document.body.classList.add('locked');
const enter=splash.querySelector('#enter-shop');if(enter)enter.focus();
const close=()=>{splash.hidden=true;document.body.classList.remove('locked');
try{localStorage.setItem('tshirtsHubEntered','1')}catch(e){}
const h=document.querySelector('h1');if(h){h.tabIndex=-1;h.focus({preventScroll:true});}};
if(enter)enter.addEventListener('click',close);
splash.addEventListener('keydown',e=>{
if(e.key==='Escape'){close();return;}
if(e.key!=='Tab')return;
const f=[...splash.querySelectorAll('a[href],button:not([disabled])')];
if(!f.length)return;
const first=f[0],last=f[f.length-1];
if(e.shiftKey&&document.activeElement===first){e.preventDefault();last.focus();}
else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first.focus();}});}}
const sort=document.querySelector('#sort'),cat=document.querySelector('#category'),typeSel=document.querySelector('#product-type'),
grid=document.querySelector('#grid'),count=document.querySelector('#count'),pager=document.querySelector('#pagination'),
catalogEl=document.querySelector('#catalog-data');
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let catalog=[];
try{catalog=catalogEl?JSON.parse(catalogEl.textContent):[]}catch(e){catalog=[]}
function card(p){const img=p.image?`<img loading="lazy" decoding="async" width="600" height="600" src="${esc(p.image)}" alt="${esc(p.title)}">`:`<div class="placeholder" aria-hidden="true">TH<small>Design preview on ViralStyle</small></div>`;
return `<article class="card"><a class="thumb" href="${esc(p.path)}">${img}</a><div class="body"><span class="cat">${esc(p.product_type)} · ${esc(p.categories[0]||'Graphic Designs')}</span><h3><a href="${esc(p.path)}">${esc(p.title)}</a></h3>${p.price?`<span class="price">$${Number(p.price).toFixed(2)}</span>`:'<span class="price" aria-hidden="true"></span>'}<a class="btn buy" href="${esc(p.url)}" rel="nofollow sponsored noopener" target="_blank">Buy on ViralStyle</a></div></article>`;}
const originalGrid=grid?grid.innerHTML:'',originalCount=count?count.textContent:'';
function apply(){if(!grid||!catalog.length)return;
const catVal=cat?cat.value:'',typeVal=typeSel?typeSel.value:'',sortVal=sort?sort.value:'new';
if(!catVal&&!typeVal&&sortVal==='new'){grid.innerHTML=originalGrid;
if(count)count.textContent=originalCount;if(pager)pager.hidden=false;return;}
let rows=catalog.filter(p=>(!catVal||p.categories.includes(catVal))&&(!typeVal||p.product_type===typeVal));
if(sortVal==='price-low')rows=[...rows].sort((a,b)=>(a.price??1e9)-(b.price??1e9));
if(sortVal==='price-high')rows=[...rows].sort((a,b)=>(b.price??-1)-(a.price??-1));
if(sortVal==='title')rows=[...rows].sort((a,b)=>a.title.localeCompare(b.title));
grid.innerHTML=rows.slice(0,96).map(card).join('')||
'<div class="note"><strong>No designs match.</strong><br>Try another product type or category.</div>';
if(pager)pager.hidden=true;
if(count)count.textContent=rows.length+' design'+(rows.length===1?'':'s')+(rows.length>96?' (showing first 96)':'');}
if(sort)sort.addEventListener('change',apply);
if(cat)cat.addEventListener('change',apply);
if(typeSel)typeSel.addEventListener('change',apply);
"""

def esc(x): return html.escape(str(x or ""), quote=True)

def price_text(p):
    return f"${float(p['price']):.2f}" if p.get("price") else ""

def meta_desc(p):
    d = (p.get("description") or "").strip().replace(chr(34), "’").replace(chr(39), "’")
    if len(d) >= 70:
        return d[:157].rsplit(" ", 1)[0] + "…"
    price = f" From {price_text(p)}." if p.get("price") else ""
    desc = f"Shop the {p['title']} at {BRAND}.{price} Secure checkout, printing and shipping handled by ViralStyle."
    if len(desc) <= 158:
        return desc
    title = p["title"][:58].rsplit(" ", 1)[0] + "…"
    return f"{title} Shop at {BRAND}.{price} Secure checkout on ViralStyle."[:158]

PIN_ICON = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2a10 10 0 0 0-3.64 19.32c-.05-.82-.1-2.07.02-2.97l1.17-4.96s-.3-.6-.3-1.48c0-1.39.8-2.42 1.81-2.42.85 0 1.27.64 1.27 1.41 0 .86-.55 2.14-.83 3.33-.24 1 .5 1.81 1.48 1.81 1.78 0 3.14-1.87 3.14-4.57 0-2.39-1.72-4.06-4.17-4.06a4.33 4.33 0 0 0-4.51 4.34c0 .86.33 1.78.75 2.28a.3.3 0 0 1 .07.29l-.28 1.13c-.04.18-.15.22-.34.13-1.25-.58-2.03-2.4-2.03-3.87 0-3.15 2.29-6.04 6.6-6.04 3.46 0 6.16 2.47 6.16 5.77 0 3.45-2.17 6.22-5.19 6.22-1.01 0-1.97-.53-2.29-1.15l-.63 2.38c-.23.87-.84 1.97-1.25 2.64A10 10 0 1 0 12 2Z"/></svg>'
def pin_btn(label="Pinterest"):
    return (f'<a class="pin-btn" href="{esc(PIN_URL)}" target="_blank" rel="noopener" '
            f'aria-label="{esc(label)} (opens in a new tab)">{PIN_ICON}{esc(label)}</a>')

def layout(title, desc, path, body, schema=None, og_image="", robots="index,follow,max-image-preview:large",
           og_type="website", canonical=True, extra_head=""):
    canon = BASE + path
    schema_html = ""
    if schema:
        schema_html = '<script type="application/ld+json">' + json.dumps(schema, ensure_ascii=False) + "</script>"
    def current(prefix):
        return ' aria-current="page"' if path.startswith(prefix) else ""
    year = date.today().year
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}">
{f'<link rel="canonical" href="{esc(canon)}">' if canonical else ''}<meta name="robots" content="{robots}">
<meta property="og:type" content="{og_type}"><meta property="og:site_name" content="{esc(BRAND)}">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(canon)}">{f'<meta property="og:image" content="{esc(og_image)}"><meta property="og:image:alt" content="{esc(title)}">' if og_image else ''}
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">{f'<meta name="twitter:image" content="{esc(og_image)}">' if og_image else ''}
<meta name="theme-color" content="#0f1115"><meta name="color-scheme" content="dark">
<link rel="preconnect" href="https://assets.viralstyle.com" crossorigin>
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml"><link rel="manifest" href="/manifest.webmanifest">
<link rel="stylesheet" href="/assets/style.css">{extra_head}{schema_html}</head>
<body><a class="skip" href="#main">Skip to content</a><header><div class="wrap nav"><a class="logo" href="/" aria-label="{esc(BRAND)} home">T-shirts <span>Hub</span></a>
<nav aria-label="Main"><a href="/shop/"{current("/shop/")}>Shop</a><a href="/categories/"{current("/categories/")}>Categories</a><a href="/about/"{current("/about/")}>About</a></nav>{pin_btn()}</div></header>
<main id="main">{body}</main>
<footer><div class="wrap"><div class="cols">
<div><a class="logo" href="/">T-shirts <span>Hub</span></a>
<p class="muted" style="margin:14px 0 18px;max-width:420px">Funny, viral and quote graphic tees, updated hourly. Checkout, printing and shipping are handled securely by ViralStyle.</p>
{pin_btn("My Pins")}</div>
<div><h2>Shop</h2><div class="foot-links"><a href="/shop/">All designs</a><a href="/categories/">Categories</a><a href="/categories/funny-quotes/">Funny designs</a><a href="/about/">About &amp; how buying works</a></div></div>
<div><h2>How buying works</h2><p class="muted">Pick a design here, then choose size and colour and check out securely on ViralStyle. Prices are in USD and confirmed before payment.</p></div>
</div><div class="foot-bottom"><span>© {year} {esc(BRAND)}</span><span>Designs sold and fulfilled via ViralStyle</span></div></div></footer>
<script src="/assets/app.js" defer></script></body></html>"""

def card(p, eager=False):
    img = (f'<img loading="{"eager" if eager else "lazy"}" {"fetchpriority=high " if eager else ""}decoding="async" width="600" height="600" src="{esc(p["image"])}" alt="{esc(p["title"])}">'
           if p.get("image") else '<div class="placeholder">TH<small>Design preview on ViralStyle</small></div>')
    price = f'<span class="price">{price_text(p)}</span>' if p.get("price") else '<span class="price" aria-hidden="true"></span>'
    return f"""<article class="card"><a class="thumb" href="{p['path']}">{img}</a><div class="body">
<span class="cat">{esc(p['product_type'])} · {esc(p['categories'][0])}</span><h3><a href="{p['path']}">{esc(p['title'])}</a></h3>{price}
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
        cur = ' class="current" aria-current="page"' if n == page else ""
        links.append(f'<a{cur} href="{href}" aria-label="Page {n}">{n}</a>')
    return '<nav class="pagination" id="pagination" aria-label="Pages">' + "".join(links) + "</nav>"

def listing_pages(base_path, title, desc, products, intro, categories=None, types=None, catalog=None):
    urls, total = [], max(1, math.ceil(len(products) / PAGE_SIZE))
    for page in range(1, total + 1):
        chunk = products[(page - 1) * PAGE_SIZE: page * PAGE_SIZE]
        path = base_path if page == 1 else f"{base_path}page/{page}/"
        toolbar = ""
        if base_path == "/shop/" and page == 1:
            options = "".join(f'<option value="{esc(c)}">{esc(c)}</option>' for c in (categories or []))
            type_options = "".join(f'<option value="{esc(t)}">{esc(t)}</option>' for t in (types or []))
            catalog_json = json.dumps([{k: x.get(k) for k in ("title", "url", "image", "price", "path", "categories", "product_type")} for x in (catalog or [])], ensure_ascii=False).replace("</", "<\\/")
            toolbar = f"""<div class="toolbar"><select id="product-type" aria-label="Filter by product type"><option value="">All product types</option>{type_options}</select>
<select id="category" aria-label="Filter by category"><option value="">All categories</option>{options}</select>
<select id="sort" aria-label="Sort designs"><option value="new">Newest first</option><option value="price-low">Price: low to high</option>
<option value="price-high">Price: high to low</option><option value="title">Title A–Z</option></select></div>
<p id="count" class="muted" role="status" aria-live="polite">{len(products)} designs</p>
<script type="application/json" id="catalog-data">{catalog_json}</script>"""
        body = f"""<div class="wrap"><section><h1>{esc(title)}</h1><p class="muted prose">{esc(intro)}</p>{toolbar}
<div class="grid" id="grid">{''.join(card(p) for p in chunk)}</div>{pagination(base_path, page, total)}</section></div>"""
        page_title = title if page == 1 else f"{title} – Page {page}"
        page_desc = desc if page == 1 else f"{desc} Page {page} of {total}."
        schema = None
        if page == 1:
            schema = {"@context": "https://schema.org", "@type": "CollectionPage", "name": page_title,
                      "description": page_desc, "url": BASE + path,
                      "mainEntity": {"@type": "ItemList", "numberOfItems": len(products),
                                     "itemListElement": [{"@type": "ListItem", "position": i + 1,
                                                          "url": BASE + p["path"], "name": p["title"]}
                                                         for i, p in enumerate(chunk)]}}
        extra = ""
        if page > 1:
            prev = base_path if page == 2 else f"{base_path}page/{page - 1}/"
            extra += f'<link rel="prev" href="{esc(BASE + prev)}">'
        if page < total:
            extra += f'<link rel="next" href="{esc(BASE + base_path + "page/" + str(page + 1) + "/")}">'
        og = next((p["image"] for p in chunk if p.get("image")), "")
        urls.append(write_page(path, layout(f"{page_title} | {BRAND}", page_desc, path, body, schema, og, extra_head=extra)))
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
        p["product_type"] = product_type(p)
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
    types = {}
    for p in products:
        types.setdefault(p["product_type"], []).append(p)
    ordered_types = [(t, types[t]) for t in PRODUCT_TYPE_ORDER if t in types]
    chips = "".join(f'<a class="chip" href="/categories/{slugify(c)}/">{esc(c)} ({len(v)})</a>'
                    for c, v in sorted(cats.items(), key=lambda kv: -len(kv[1])))
    type_chips = "".join(f'<a class="chip" href="/types/{slugify(t)}/">{esc(t)} ({len(v)})</a>'
                         for t, v in ordered_types)
    with_images = sorted([p for p in products if p.get("image")], key=lambda p: (0 if "front" in p["image"] else 1, 0 if p.get("price") else 1))
    featured = with_images[:8]
    trending = with_images[8:16] or featured
    shown = {id(x) for x in featured + trending}
    latest = [x for x in products if id(x) not in shown][:12] or products[:12]
    hero_imgs = with_images[:4]
    splash_imgs = with_images[:3]
    def cat_tiles(limit=None):
        tiles = ""
        ranked = sorted(cats.items(), key=lambda kv: -len(kv[1]))
        for c, items in (ranked[:limit] if limit else ranked):
            img = next((x["image"] for x in items if x.get("image")), "")
            tiles += (f'<a class="cat-tile" href="/categories/{slugify(c)}/">'
                      + (f'<img loading="lazy" decoding="async" width="600" height="450" src="{esc(img)}" alt="{esc(c)} t-shirt designs">' if img else "")
                      + f'<span>{esc(c)}<small>{len(items)} design{"s" if len(items)!=1 else ""}</small></span></a>')
        return tiles
    def type_tiles(limit=None):
        tiles = ""
        for t, items in (ordered_types[:limit] if limit else ordered_types):
            img = next((x["image"] for x in items if x.get("image")), "")
            tiles += (f'<a class="cat-tile" href="/types/{slugify(t)}/">'
                      + (f'<img loading="lazy" decoding="async" width="600" height="450" src="{esc(img)}" alt="{esc(t)} designs">' if img else "")
                      + f'<span>{esc(t)}<small>{len(items)} design{"s" if len(items)!=1 else ""}</small></span></a>')
        return tiles
    home_schema = {"@context": "https://schema.org", "@graph": [
        {"@type": "Organization", "name": BRAND, "url": BASE + "/",
         "logo": BASE + "/assets/favicon.svg",
         "sameAs": [PIN_URL] + ([CFG["viralstyle_store_url"]] if CFG.get("viralstyle_store_url") else [])},
        {"@type": "WebSite", "name": BRAND, "url": BASE + "/",
         "publisher": {"@type": "Organization", "name": BRAND}}]}
    splash = f"""<div class="splash" id="splash" role="dialog" aria-modal="true" aria-labelledby="splash-title" aria-describedby="splash-desc" hidden>
<div class="splash-card"><div class="logo">T-shirts <span>Hub</span></div>
<h2 id="splash-title">Graphic tees people actually ask for.</h2>
<p class="muted" id="splash-desc">Funny, viral, quote and streetwear designs — updated hourly, bought securely on ViralStyle.</p>
<div class="splash-imgs">{''.join(f'<img loading="lazy" decoding="async" width="600" height="600" src="{esc(x["image"])}" alt="{esc(x["title"])}">' for x in splash_imgs)}</div>
<div class="splash-actions"><button class="btn enter" id="enter-shop" type="button">Enter Shop</button>{pin_btn("My Pins")}</div>
</div></div>"""
    home = f"""{splash}<div class="hero"><div class="wrap hero-grid"><div>
<h1>Graphic tees people actually ask for.</h1>
<p class="lead">Browse {len(products)} funny, viral, quote and streetwear designs from {BRAND}. Pick a design and complete your secure purchase on ViralStyle.</p>
<div class="hero-actions"><a class="btn" href="/shop/">Shop all designs</a>{pin_btn("My Pins")}</div>
<div class="stats"><span><strong>{len(products)}</strong> designs</span><span><strong>{len(ordered_types)}</strong> product types</span><span><strong>{len(cats)}</strong> categories</span><span>Updated <strong>hourly</strong></span><span>Secure checkout on <strong>ViralStyle</strong></span></div>
</div><div class="hero-collage">{''.join(f'<a href="{x["path"]}"><img loading="{"eager" if i == 0 else "lazy"}" {"fetchpriority=high " if i == 0 else ""}decoding="async" width="600" height="600" src="{esc(x["image"])}" alt="{esc(x["title"])}"></a>' for i, x in enumerate(hero_imgs))}</div>
</div></div>
<div class="wrap">
<section><div class="section-head"><h2>Shop by product type</h2><a href="/categories/">All types &amp; categories →</a></div><div class="cat-grid">{type_tiles(8)}</div></section>
<section><div class="section-head"><h2>Shop by category</h2><a href="/categories/">All categories →</a></div><div class="cat-grid">{cat_tiles(8)}</div></section>
<section><div class="section-head"><h2>Featured designs</h2><a href="/shop/">Shop all →</a></div><div class="grid">{''.join(card(p) for p in featured)}</div></section>
<section><div class="section-head"><h2>Trending now</h2><a href="/shop/">More designs →</a></div><div class="grid">{''.join(card(p) for p in trending)}</div></section>
<section><div class="section-head"><h2>Latest designs</h2><a href="/shop/">See every design →</a></div><div class="grid">{''.join(card(p) for p in latest)}</div></section>
<section><h2>How buying works</h2><div class="steps">
<div class="step"><b>1</b><h3>Pick a design</h3><p class="muted">Browse product types and categories here at T-shirts Hub.</p></div>
<div class="step"><b>2</b><h3>Choose size &amp; colour</h3><p class="muted">The Buy button opens the exact design on ViralStyle.</p></div>
<div class="step"><b>3</b><h3>Secure checkout</h3><p class="muted">ViralStyle handles payment, printing, shipping and buyer support.</p></div>
</div></section>
<section><div class="pin-banner"><div><h2>My Pins</h2><p class="muted">See the latest @TshirtsHub212 pins for fresh graphic tee ideas and direct design links.</p></div>{pin_btn("My Pins")}</div></section>
</div>"""
    urls.append(write_page("/", layout(f"{BRAND} – Funny & Viral Graphic T-Shirts",
                                       f"Shop {len(products)} funny, viral and quote graphic t-shirt designs at {BRAND}. Secure checkout on ViralStyle.",
                                       "/", home, home_schema, hero_imgs[0]["image"] if hero_imgs else "")))
    urls += listing_pages("/shop/", "All Graphic Designs",
                          f"Browse every {BRAND} design by product type and category. Buy securely on ViralStyle.",
                          products, "Filter by product type or category, sort by price, and buy securely on ViralStyle.",
                          sorted(cats), [t for t, _ in ordered_types], products)
    cat_body = f"""<div class="wrap"><section><h1>Product Types &amp; Categories</h1><p class="muted prose">Shop by the actual product — hoodies, mugs, caps and more where available — or by design theme.</p>
<h2>Shop by product type</h2><div class="cat-grid">{type_tiles()}</div></section>
<section><h2>Shop by category</h2><div class="cat-grid">{cat_tiles()}</div></section></div>"""
    urls.append(write_page("/categories/", layout(f"Categories | {BRAND}",
                                                  f"Browse {BRAND} product types and categories, from t-shirts and hoodies to mugs and caps where available.",
                                                  "/categories/", cat_body)))
    for cat, items in sorted(cats.items()):
        urls += listing_pages(f"/categories/{slugify(cat)}/", f"{cat} T-Shirts",
                              f"Shop {cat.lower()} graphic t-shirt designs at {BRAND}. Secure checkout on ViralStyle.",
                              items, f"{len(items)} {cat.lower()} design{'s' if len(items) != 1 else ''} in the collection.")
    for typ, items in ordered_types:
        urls += listing_pages(f"/types/{slugify(typ)}/", typ,
                              f"Shop {typ.lower()} designs at {BRAND}. Secure checkout on ViralStyle.",
                              items, f"{len(items)} {typ.lower()} design{'s' if len(items) != 1 else ''} in the collection.")
    from collections import Counter
    title_counts = Counter(p["title"].strip().lower() for p in products)
    for p in products:
        p["_seo_title"] = p["title"] if title_counts[p["title"].strip().lower()] == 1 else f"{p['title']} ({p['categories'][0]})"
    # disambiguate remaining identical SEO titles with slug suffix
    seen_titles = set()
    for p in products:
        if p["_seo_title"].lower() in seen_titles:
            p["_seo_title"] = f"{p['_seo_title']} – {p.get('alt_id') or p['id']}"
        seen_titles.add(p["_seo_title"].lower())
    seen_desc = set()
    for p in products:
        d = meta_desc(p)
        if d in seen_desc:
            tag = f" Design {p.get('alt_id') or p['id']}."
            d = d[:158 - len(tag)].rsplit(" ", 1)[0].rstrip(".…") + "." + tag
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
                   "category": p["product_type"],
                   **({"offers": {"@type": "Offer", "url": p["url"], "priceCurrency": p.get("currency", "USD"),
                                  "price": f"{float(p['price']):.2f}",
                                  "availability": "https://schema.org/InStock",
                                  "itemCondition": "https://schema.org/NewCondition"}} if p.get("price") else {})},
                  {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                      {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"},
                      {"@type": "ListItem", "position": 2, "name": p["product_type"],
                       "item": BASE + f"/types/{slugify(p['product_type'])}/"},
                      {"@type": "ListItem", "position": 3, "name": p["title"], "item": BASE + p["path"]}]}]
        body_desc = (p.get("description") or "").strip() or (
            f"The {p['title']} from {BRAND}. Choose your size and colour on ViralStyle, "
            "where secure checkout, printing and shipping are handled for you.")
        body = f"""<div class="wrap"><nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a> › <a href="/types/{slugify(p['product_type'])}/">{esc(p['product_type'])}</a> › <a href="/categories/{slugify(p['categories'][0])}/">{esc(p['categories'][0])}</a> › <span aria-current="page">{esc(p['title'])}</span></nav>
<div class="product"><div class="thumb">{img}</div><div><a class="cat" href="/types/{slugify(p['product_type'])}/">{esc(p['product_type'])}</a> · <a class="cat" href="/categories/{slugify(p['categories'][0])}/">{esc(p['categories'][0])}</a>
<h1>{esc(p['title'])}</h1>{f'<p class="bigprice">{price_text(p)}</p>' if p.get('price') else ''}
<p class="muted">{esc(body_desc)}</p>
<div class="buy-row"><a class="btn" href="{esc(p['url'])}" rel="nofollow sponsored noopener" target="_blank">Buy this design on ViralStyle</a>{pin_btn("My Pins")}</div>
<ul class="details"><li>Size, colour and final USD price confirmed on ViralStyle before checkout</li>
<li>Secure payment, printing, shipping and buyer support by ViralStyle</li>
<li>Printed to order — see the ViralStyle page for delivery estimates</li></ul>
</div></div>{f'<section><div class="section-head"><h2>You may also like</h2><a href="/categories/{slugify(p["categories"][0])}/">More {esc(p["categories"][0])} →</a></div><div class="grid">{"".join(card(x) for x in related)}</div></section>' if related else ''}</div>"""
        og = p["image"] if p.get("image", "").startswith("http") else (BASE + p["image"] if p.get("image") else "")
        extra = (f'<meta property="product:price:amount" content="{float(p["price"]):.2f}">'
                 f'<meta property="product:price:currency" content="{esc(p.get("currency", "USD"))}">') if p.get("price") else ""
        urls.append(write_page(p["path"], layout(f"{p['_seo_title']} | {BRAND}", desc, p["path"], body, schema, og,
                                                 og_type="product", extra_head=extra)))
    about = f"""<div class="wrap"><section><div class="prose"><h1>About {BRAND}</h1>
<p class="muted">{BRAND} collects funny, viral, quote and streetwear graphic tee designs in one organised storefront, updated hourly from the public ViralStyle catalog.</p>
<h2>How buying works</h2><p class="muted">Every Buy button opens the exact design on ViralStyle. There you choose size and colour and complete secure checkout. ViralStyle handles payment, printing, shipping and buyer support, and confirms the final USD price before you pay.</p>
<h2>New designs</h2><p class="muted">The catalog syncs automatically every hour, so new and relaunched designs appear here without manual listing work. Ended or removed designs drop out of the shop.</p></div>
<div class="steps">
<div class="step"><b>1</b><h3>Pick a design</h3><p class="muted">Browse product types and categories here at {BRAND}.</p></div>
<div class="step"><b>2</b><h3>Choose size &amp; colour</h3><p class="muted">The Buy button opens the exact design on ViralStyle.</p></div>
<div class="step"><b>3</b><h3>Secure checkout</h3><p class="muted">ViralStyle handles payment, printing, shipping and buyer support.</p></div>
</div>
<section style="padding-bottom:0"><div class="pin-banner"><div><h2>My Pins</h2><p class="muted">See the latest @TshirtsHub212 pins and jump straight to a design.</p></div>{pin_btn("My Pins")}</div></section>
<p style="margin-top:26px"><a class="btn" href="/shop/">Shop all {len(products)} designs</a></p></section></div>"""
    urls.append(write_page("/about/", layout(f"About | {BRAND}", f"About {BRAND} and how buying graphic tees through ViralStyle works.", "/about/", about)))
    not_found = f"""<div class="wrap"><section><h1>Page not found</h1>
<p class="muted prose">That design may have ended or moved. Browse product types or categories instead.</p>
<div class="chips">{type_chips}</div><div class="chips">{chips}</div>
<p style="margin-top:22px"><a class="btn" href="/shop/">Browse all designs</a></p></section></div>"""
    write_page("/404.html", layout(f"Page not found | {BRAND}", "This page could not be found at T-shirts Hub. Browse product types and categories in the current collection instead.",
                                   "/404.html", not_found, robots="noindex,follow", canonical=False))
    today = date.today().isoformat()
    catalog_fresh = max(((p.get("last_seen") or "")[:10] for p in products), default="") or today
    sitemap = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    lastmod = {p["path"]: ((p.get("last_seen") or catalog_fresh)[:10]) for p in products}
    for u in urls:
        sitemap.append(f"<url><loc>{esc(BASE + u)}</loc><lastmod>{lastmod.get(u, catalog_fresh)}</lastmod></url>")
    sitemap.append("</urlset>")
    (DIST / "sitemap.xml").write_text("\n".join(sitemap) + "\n", encoding="utf-8")
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    (DIST / "manifest.webmanifest").write_text(json.dumps(
        {"name": BRAND, "short_name": "T-shirts Hub", "id": "/", "scope": "/", "lang": "en",
         "description": CFG.get("tagline", "Funny, viral and quote graphic tees"),
         "categories": ["shopping", "fashion"], "start_url": "/", "display": "standalone",
         "background_color": "#0f1115", "theme_color": "#0f1115",
         "icons": [{"src": "/assets/favicon.svg", "sizes": "any", "type": "image/svg+xml"}]}, indent=2), encoding="utf-8")
    print(f"products={len(products)} types={len(ordered_types)} categories={len(cats)} pages={len(urls)} dist={DIST}")

if __name__ == "__main__":
    main()
