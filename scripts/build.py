#!/usr/bin/env python3
"""Build the static Tshirt Hub storefront into dist/. Stdlib only."""
import hashlib, html, json, math, re, shutil, sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from store_common import PRODUCT_TYPE_ORDER, ROOT, categorize, clean_products, load_json, product_slug, product_type, product_types, slugify, sort_newest_first

CFG = load_json("config.json", {})
BASE = CFG.get("base_url", "https://tshirtshub.github.io").rstrip("/")
PIN_URL = CFG.get("pinterest_url", "https://www.pinterest.com/TshirtsHub212/_created/")
PIN_PROFILE = "https://www.pinterest.com/TshirtsHub212/"
BRAND = CFG.get("brand", "Tshirt Hub")
GOOGLE_SITE_VERIFICATION = CFG.get("google_site_verification", "")
# Pinterest website-claim code (Settings > Claimed accounts > Websites gives
# a p:domain_verify meta value). Empty until Mohamed completes that flow;
# never invent a value.
PINTEREST_CLAIM_CODE = CFG.get("pinterest_claim_code", "")
ADMITAD_VERIFICATION = CFG.get("admitad_verification", "")
MITGO_VERIFICATION = CFG.get("mitgo_verification", "")
# GA4 measurement ID (Mohamed approved free GA4 22 Dec 2026). Empty = no
# analytics snippet emitted. No personal data is sent; buy_click carries
# only the public product title and ViralStyle URL.
GA4_MEASUREMENT_ID = CFG.get("ga4_measurement_id", "")
ALT_NAMES = ["T-shirts Hub", "T-Shirts Hub", "tshirtshub", "TshirtHub",
             "Tshirts Hub", "tshirtshub.github.io"]
# Last significant edit to static page copy (About/Contact/game). Bump by
# hand when that copy changes; sitemap lastmod must stay honest.
CONTENT_UPDATED = "2026-12-30"
DIST = ROOT / "dist"
PAGE_SIZE = 48
CATALOG_V = "dev"

CSS = r"""
:root{--bg:#0a0c11;--bg2:#0e1119;--panel:#141926;--card:#171d2b;--text:#f5f7fc;--muted:#b6c0d4;--accent:#ffc933;--accent2:#ff5c39;--violet:#ff7a59;--line:#2f3a55;--radius:18px;--pin:#d60020;color-scheme:dark}
*{box-sizing:border-box}
html{scroll-behavior:smooth;scroll-padding-top:116px}
body{margin:0;font-family:Inter,system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;background:var(--bg);color:var(--text);line-height:1.55;overflow-x:clip;-webkit-font-smoothing:antialiased}
body::before{content:"";position:fixed;inset:-4%;z-index:-2;pointer-events:none;background:url("/assets/background.jpg") center/cover no-repeat;animation:bg-zoom 36s ease-in-out infinite alternate;will-change:transform}
body::after{content:"";position:fixed;inset:0;z-index:-1;pointer-events:none;background:linear-gradient(180deg,rgba(7,9,14,.66),rgba(7,9,14,.82) 46%,rgba(7,9,14,.92)),radial-gradient(900px 520px at 8% -6%,rgba(255,201,51,.14),transparent 60%),radial-gradient(900px 560px at 96% 2%,rgba(255,122,89,.16),transparent 60%)}
@keyframes bg-zoom{from{transform:scale(1) translate3d(0,0,0)}to{transform:scale(1.07) translate3d(0,-1.2%,0)}}
body.locked{overflow:hidden}
a{color:inherit;text-decoration:none}
img{max-width:100%;display:block;color:#3c4454;font-size:.85rem;line-height:1.35}
h1{font-size:clamp(1.9rem,4.5vw,2.7rem);line-height:1.1;letter-spacing:-.03em;margin:0 0 12px;font-weight:900}
h2{font-size:clamp(1.4rem,3vw,1.85rem);line-height:1.15;letter-spacing:-.025em;margin:0 0 12px;font-weight:900}
h3{line-height:1.3}
p{margin:0 0 14px}
[tabindex="-1"]:focus{outline:none}
:focus-visible{outline:3px solid var(--accent);outline-offset:2px;border-radius:4px}
::selection{background:var(--accent);color:#171300}
.wrap{width:min(1240px,calc(100% - 40px));margin:0 auto}
.prose{max-width:760px}
.muted{color:var(--muted)}
.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.skip{position:fixed;left:10px;top:10px;transform:translateY(-300%);background:var(--accent);color:#171300;padding:10px 16px;z-index:200;font-weight:800;border-radius:999px}
.skip:focus{transform:none}
.topbar{background:linear-gradient(90deg,var(--accent),var(--accent2));color:#1a1200;font-weight:800;font-size:.86rem;text-align:center;padding:7px 16px;letter-spacing:.01em}
header{position:sticky;top:0;z-index:20;background:rgba(10,12,17,.9);backdrop-filter:blur(14px);border-bottom:1px solid var(--line)}
.nav{display:flex;align-items:center;gap:20px;min-height:68px;padding:8px 0}
.logo{display:inline-flex;align-items:center;gap:10px;white-space:nowrap;font-weight:900;font-size:1.32rem;letter-spacing:-.02em;line-height:1}
.logo-mark{display:grid;place-items:center;width:38px;height:38px;border-radius:11px;background:linear-gradient(135deg,var(--accent),var(--accent2));color:#1a1200;font-size:.92rem;font-weight:900;box-shadow:0 8px 22px rgba(255,92,57,.35)}
.logo span{color:var(--accent)}
.nav nav{display:flex;align-items:center;gap:4px;margin-left:auto;color:var(--muted);font-weight:700}
.nav nav a,.nav nav a:link,.nav nav a:visited{display:inline-flex;align-items:center;justify-content:center;opacity:1;visibility:visible;padding:10px 18px;min-height:44px;min-width:104px;border:1.5px solid rgba(255,201,51,.55);border-radius:999px;line-height:1;background:rgba(13,17,28,.92);color:#f5f7fc;box-shadow:0 6px 18px rgba(0,0,0,.45),inset 0 0 0 1px rgba(255,255,255,.08);transition:border-color .15s,background .15s,color .15s}
.nav nav a:hover,.nav nav a:focus,.nav nav a:focus-visible,.nav nav a:active{opacity:1;visibility:visible;color:#171300;background:var(--accent);border-color:#ffe08a}
.nav nav a[aria-current="page"],.nav nav a[aria-current="page"]:link,.nav nav a[aria-current="page"]:visited,.nav nav a[aria-current="page"]:hover,.nav nav a[aria-current="page"]:focus,.nav nav a[aria-current="page"]:active{opacity:1;visibility:visible;color:#171300;background:linear-gradient(135deg,var(--accent),#ffb02e);border:2px solid #ffe08a;box-shadow:0 8px 22px rgba(255,176,46,.35)}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;background:linear-gradient(135deg,var(--accent),#ffb02e);color:#171300;font-weight:900;padding:13px 24px;border-radius:999px;border:1px solid transparent;cursor:pointer;font:inherit;line-height:1.2;text-align:center;box-shadow:0 10px 26px rgba(255,176,46,.25);transition:transform .15s,box-shadow .15s}
.btn:hover{transform:translateY(-1px);box-shadow:0 14px 32px rgba(255,176,46,.35)}
.btn.secondary{background:transparent;color:var(--text);border-color:var(--line);box-shadow:none}
.pin-btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;background:var(--pin);color:#fff;font-weight:900;padding:11px 18px;border-radius:999px;white-space:nowrap;line-height:1.2;box-shadow:0 10px 26px rgba(214,0,32,.3);transition:transform .15s,background .15s}
.pin-btn svg{width:18px;height:18px;fill:currentColor;flex:0 0 auto}
.pin-btn:hover{background:#f00028;transform:translateY(-1px)}
.hero{position:relative;padding:72px 0 56px;background:radial-gradient(820px 420px at 8% -10%,rgba(255,201,51,.22),transparent 60%),radial-gradient(820px 460px at 96% 0%,rgba(255,122,89,.24),transparent 60%),radial-gradient(700px 420px at 55% 115%,rgba(255,92,57,.16),transparent 60%),linear-gradient(180deg,var(--bg2),var(--bg));border-bottom:1px solid var(--line);overflow:hidden}
.eyebrow{display:inline-flex;align-items:center;gap:8px;border:1px solid var(--line);background:rgba(20,25,38,.75);color:var(--muted);font-weight:800;font-size:.82rem;letter-spacing:.06em;text-transform:uppercase;padding:8px 14px;border-radius:999px;margin-bottom:20px}
.eyebrow i{width:8px;height:8px;border-radius:50%;background:#2ee66b;box-shadow:0 0 0 4px rgba(46,230,107,.18)}
.hero h1{font-size:clamp(2.5rem,6.4vw,4.6rem);line-height:.98;margin:0 0 18px;letter-spacing:-.04em}
.grad{background:linear-gradient(92deg,var(--accent),var(--accent2) 55%,var(--violet));-webkit-background-clip:text;background-clip:text;color:transparent}
.hero .lead{color:var(--muted);font-size:1.14rem;max-width:640px;margin:0 0 26px}
.hero-grid{display:grid;grid-template-columns:minmax(0,1.02fr) minmax(0,.98fr);gap:44px;align-items:center}
.hero-collage{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
.hero-collage a{border-radius:20px;overflow:hidden;border:1px solid var(--line);background:#f4f4f5;aspect-ratio:1;box-shadow:0 24px 50px rgba(0,0,0,.45);transition:transform .2s}
.hero-collage a:nth-child(1){transform:rotate(-2deg)}
.hero-collage a:nth-child(2){transform:rotate(1.6deg) translateY(14px)}
.hero-collage a:nth-child(3){transform:rotate(1.4deg)}
.hero-collage a:nth-child(4){transform:rotate(-1.6deg) translateY(14px)}
.hero-collage a:hover{transform:rotate(0) scale(1.02)}
.hero-collage img{width:100%;height:100%;object-fit:cover}
.hero-actions{display:flex;flex-wrap:wrap;gap:12px;align-items:center;margin:0 0 30px}
.hero-actions .btn{font-size:1.05rem;padding:15px 30px}
.stats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;max-width:640px}
.stat{background:rgba(20,25,38,.72);border:1px solid var(--line);border-radius:16px;padding:14px 16px}
.stat strong{display:block;font-size:1.45rem;line-height:1.1;letter-spacing:-.02em}
.stat span{color:var(--muted);font-size:.82rem;font-weight:700}
section{padding:40px 0}
.section-head{display:flex;align-items:end;justify-content:space-between;gap:16px;margin-bottom:8px}
.section-head h2{margin:0}
.section-head .kicker{display:block;color:var(--accent);font-size:.78rem;font-weight:900;letter-spacing:.16em;text-transform:uppercase;margin-bottom:6px}
.section-head a{color:var(--accent);font-weight:900;white-space:nowrap;padding:4px 0}
.toolbar{display:grid;grid-template-columns:repeat(2,minmax(0,1fr)) auto;gap:12px;align-items:end;margin:20px 0 8px;padding:16px;background:linear-gradient(180deg,rgba(26,33,50,.96),rgba(17,22,36,.96));border:1px solid var(--line);border-radius:20px;box-shadow:0 18px 44px rgba(0,0,0,.28)}
.toolbar .field{display:grid;gap:7px}
.toolbar .field-label{font-size:.82rem;font-weight:900;letter-spacing:.06em;text-transform:uppercase;color:var(--muted)}
.dd{position:relative}
.dd-btn{width:100%;min-height:52px;display:flex;align-items:center;justify-content:space-between;gap:10px;border:1px solid #3d4c70;border-radius:999px;background:#0f1422;color:var(--text);font:inherit;font-size:1rem;font-weight:800;padding:12px 18px;cursor:pointer;touch-action:manipulation;text-align:left;transition:border-color .15s}
.dd-btn:hover,.dd.open .dd-btn{border-color:var(--accent)}
.dd-btn:focus-visible,.toolbar .reset:focus-visible{outline:3px solid var(--accent);outline-offset:2px}
.dd-chev{color:var(--accent);font-size:.85rem;transition:transform .18s;flex:0 0 auto}
.dd.open .dd-chev{transform:rotate(180deg)}
.dd-menu{position:absolute;left:0;right:0;top:calc(100% + 8px);z-index:30;max-height:min(330px,60dvh);overflow:auto;padding:8px;background:linear-gradient(180deg,#1a2132,#11172a);border:1px solid #3d4c70;border-radius:18px;box-shadow:0 26px 60px rgba(0,0,0,.55);animation:dd-in .16s ease both}
.dd-menu[hidden]{display:none}
@keyframes dd-in{from{opacity:0;transform:translateY(-6px)}to{opacity:1;transform:none}}
.dd-option{display:flex;align-items:center;justify-content:space-between;gap:10px;width:100%;min-height:46px;padding:10px 14px;border:0;border-radius:12px;background:transparent;color:var(--muted);font:inherit;font-weight:700;text-align:left;cursor:pointer;touch-action:manipulation}
.dd-option:hover{background:var(--panel);color:var(--text)}
.dd-option:focus-visible{background:var(--panel);color:var(--text);outline:3px solid var(--accent);outline-offset:-3px}
.dd-option[aria-pressed="true"]{background:linear-gradient(135deg,var(--accent),#ffb02e);color:#171300;font-weight:900}
.filter-actions{display:flex;align-items:center;justify-content:space-between;gap:12px;margin:8px 0 2px}
.toolbar .reset{min-height:52px;padding:12px 22px;border-radius:999px;touch-action:manipulation}
.load-more{display:flex;justify-content:center;padding:20px 0 8px}
.load-more[hidden]{display:none}
#count{margin:0;min-height:1.55em;font-weight:800;color:var(--text)}
.grid.filtering .card{animation:card-in .34s ease both;animation-delay:calc(var(--i,0)*18ms)}
@keyframes card-in{from{opacity:0;transform:translateY(14px) scale(.985)}to{opacity:1;transform:none}}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:16px 0 4px}
.chip{display:inline-flex;align-items:center;min-height:38px;border:1px solid var(--line);border-radius:999px;padding:7px 14px;color:var(--muted);font-weight:700;font-size:.92rem}
.chip:hover{color:var(--text);border-color:var(--accent)}
.grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:18px;padding:18px 0 8px}
.card{background:linear-gradient(180deg,#1a2132,var(--card));border:1px solid var(--line);border-radius:var(--radius);overflow:hidden;display:flex;flex-direction:column;transition:transform .18s,border-color .18s,box-shadow .18s}
.card:hover{transform:translateY(-5px);border-color:#46536f;box-shadow:0 22px 44px rgba(0,0,0,.45)}
.thumb{aspect-ratio:1;background:linear-gradient(110deg,#e8e8ec 8%,#f7f7f9 18%,#e8e8ec 33%);background-size:200% 100%;animation:thumb-shimmer 1.4s linear infinite;display:flex;align-items:center;justify-content:center;overflow:hidden;position:relative}
@keyframes thumb-shimmer{to{background-position-x:-200%}}
.thumb.loaded{animation:none;background:#f4f4f5}
.thumb img{width:100%;height:100%;object-fit:cover;opacity:1;transition:transform .3s,opacity .25s}
.status{display:inline-flex;align-self:flex-start;border:1px solid var(--line);border-radius:999px;padding:3px 9px;color:var(--muted);font-size:.72rem;font-weight:900;letter-spacing:.06em;text-transform:uppercase}
.status.ended{color:#ffb02e;border-color:#6b4a12}
.card:hover .thumb img{transform:scale(1.045)}
.card .body{padding:16px;display:flex;flex-direction:column;gap:8px;flex:1}
.card h3{margin:0;font-size:1rem;line-height:1.35;height:2.7em;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;overflow-wrap:anywhere}
.cat{color:var(--muted);font-size:.74rem;font-weight:800;text-transform:uppercase;letter-spacing:.08em;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;line-height:1.4}
.price{font-weight:900;color:var(--accent);font-size:1.12rem;line-height:1.4;min-height:1.4em}
.card .buy{margin-top:auto;width:100%;white-space:nowrap;padding:12px 10px;box-shadow:none}
.crumbs{color:var(--muted);font-size:.92rem;padding:22px 0 0;line-height:1.6;overflow-wrap:anywhere}
.crumbs a:hover{color:var(--accent)}
.product{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:44px;padding:24px 0 16px;align-items:start}
.product .thumb{border-radius:24px;border:1px solid var(--line);box-shadow:0 30px 60px rgba(0,0,0,.45)}
.product h1{font-size:clamp(1.8rem,4vw,2.7rem);margin:10px 0 14px;overflow-wrap:anywhere}
.bigprice{font-size:1.8rem;font-weight:900;color:var(--accent);margin:0 0 16px;line-height:1.2}
.buy-row{display:flex;flex-wrap:wrap;gap:12px;margin:22px 0}
.buy-row .btn{font-size:1.02rem;padding:15px 28px}
.details{list-style:none;margin:0 0 20px;padding:18px 20px;background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);color:var(--muted);display:grid;gap:10px}
.details li{padding-left:26px;position:relative}
.details li::before{content:"✓";position:absolute;left:0;color:var(--accent);font-weight:900}
.note{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:16px 18px;color:var(--muted)}
.pagination{display:flex;gap:8px;justify-content:center;padding:22px 0 14px;flex-wrap:wrap}
.pagination a{border:1px solid var(--line);min-width:44px;min-height:44px;display:inline-flex;align-items:center;justify-content:center;padding:8px 14px;border-radius:999px;font-weight:800}
.pagination a:hover{border-color:var(--accent)}
.pagination a.current{background:var(--accent);color:#171300;font-weight:900;border-color:transparent}
.pagination[hidden]{display:none}
.cat-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:18px;padding:18px 0 8px}
.cat-tile{position:relative;border-radius:var(--radius);overflow:hidden;border:1px solid var(--line);background:var(--card);aspect-ratio:4/3;transition:transform .18s,border-color .18s}
.cat-tile img{width:100%;height:100%;object-fit:cover;transition:transform .3s}
.cat-tile:hover{transform:translateY(-4px);border-color:#46536f}
.cat-tile:hover img{transform:scale(1.05)}
.cat-tile span{position:absolute;left:0;right:0;bottom:0;padding:38px 16px 14px;background:linear-gradient(transparent,rgba(0,0,0,.88));font-weight:900;line-height:1.3;font-size:1.05rem}
.cat-tile small{display:block;color:var(--accent);font-weight:800;margin-top:2px;font-size:.85rem}
.steps{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(250px,100%),1fr));gap:16px;margin-top:18px}
.step{background:linear-gradient(180deg,#171e2e,var(--panel));border:1px solid var(--line);border-radius:var(--radius);padding:24px}
.step b{display:grid;place-items:center;width:42px;height:42px;border-radius:13px;background:linear-gradient(135deg,var(--accent),var(--accent2));color:#171300;margin-bottom:14px;font-size:1.05rem}
.step h3{margin:0 0 8px}
.step p{margin:0}
.pin-banner{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:18px;background:radial-gradient(520px 240px at 0% 0%,rgba(214,0,32,.35),transparent 60%),linear-gradient(135deg,#2a0d18,#141926);border:1px solid #6b1224;border-radius:22px;padding:30px}
.pin-banner h2{margin:0 0 6px}
.pin-banner p{margin:0}
footer{border-top:1px solid var(--line);padding:46px 0 0;color:var(--muted);margin-top:30px;background:rgba(10,13,20,.88);backdrop-filter:blur(8px)}
footer .cols{display:grid;grid-template-columns:minmax(0,1.4fr) minmax(0,.7fr) minmax(0,.9fr);gap:34px;padding-bottom:34px}
footer h2{font-size:1rem;color:var(--text);margin:0 0 12px;letter-spacing:0}
footer .foot-links{display:grid;gap:4px;justify-items:start}
footer .foot-links a{padding:9px 0;line-height:1.4;min-height:40px;display:inline-flex;align-items:center}
footer .foot-links a:hover{color:var(--accent)}
.foot-bottom{border-top:1px solid var(--line);padding:18px 0 24px;display:flex;flex-wrap:wrap;gap:8px 24px;justify-content:space-between;font-size:.9rem}
.splash{position:fixed;inset:0;z-index:100;background:linear-gradient(180deg,rgba(7,9,14,.42),rgba(7,9,14,.78)),url("/assets/background.jpg") center/cover no-repeat;display:grid;place-items:center;padding:18px;overflow:auto}
.splash[hidden]{display:none}
.splash-card{width:min(860px,100%);max-height:calc(100dvh - 36px);overflow:auto;background:rgba(13,17,28,.88);backdrop-filter:blur(10px);border:1px solid #3d4c70;border-radius:28px;padding:28px 36px;text-align:center;box-shadow:0 34px 100px rgba(0,0,0,.65);margin:auto}
.splash-card h2,.splash-title{font-size:clamp(2.2rem,6.4vw,4rem);line-height:1;margin:14px 0 14px;letter-spacing:-.04em}
.splash-card .logo{font-size:1.2rem}
.splash-sub{color:var(--muted);font-size:1.06rem;max-width:600px;margin:0 auto}
.splash-imgs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin:20px auto;max-width:min(600px,100%)}
.splash-imgs img{width:100%;height:100%;aspect-ratio:1;object-fit:contain;object-position:center;border-radius:18px;background:#f4f4f5;border:1px solid var(--line);box-shadow:0 20px 44px rgba(0,0,0,.5)}
.splash-actions{display:flex;flex-wrap:wrap;justify-content:center;gap:12px}
.splash .enter{font-size:1.12rem;padding:16px 38px}
.splash .pin-btn{padding:16px 26px;font-size:1.02rem}
.splash-note{margin:18px 0 0;color:var(--muted);font-size:.88rem;font-weight:700}
@media(max-width:980px){
.grid{grid-template-columns:repeat(3,minmax(0,1fr))}
.hero-grid{grid-template-columns:minmax(0,1fr)}
.cat-grid{grid-template-columns:repeat(3,minmax(0,1fr))}
footer .cols{grid-template-columns:1fr 1fr}
}
@media(max-width:760px){
body::before{background-image:url("/assets/background-mobile.jpg")}
.splash{background-image:linear-gradient(180deg,rgba(7,9,14,.42),rgba(7,9,14,.78)),url("/assets/background-mobile.jpg")}
html{scroll-padding-top:150px}
.product{grid-template-columns:1fr;gap:24px}
.hero{padding:44px 0 40px}
.grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.cat-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
section{padding:28px 0}
.toolbar{grid-template-columns:minmax(0,1fr);padding:14px}.filter-actions{align-items:center}.toolbar .reset{width:100%}
.card .body{padding:12px;gap:6px}
.card .buy{font-size:.86rem;padding:11px 6px}
.cat{font-size:.68rem;letter-spacing:.03em}
.buy-row .btn,.buy-row .pin-btn{flex:1 1 100%}
.pin-banner{padding:22px}
footer .cols{grid-template-columns:1fr;gap:26px}
.stats{grid-template-columns:repeat(2,minmax(0,1fr))}
.hero-collage a:nth-child(2),.hero-collage a:nth-child(4){transform:rotate(1.6deg)}
}
@media(max-width:640px){
.nav{flex-wrap:wrap;gap:8px 12px;min-height:0;padding:10px 0 6px}
.logo{font-size:1.18rem}
.logo-mark{width:34px;height:34px}
.nav .pin-btn{margin-left:auto;padding:9px 14px;font-size:.92rem}
.nav nav{order:3;flex:1 1 100%;margin-left:0;justify-content:space-between;gap:8px;padding-top:6px}
.nav nav a{flex:1;text-align:center;padding:11px 8px;min-width:0}
}
@media(max-width:430px){
.wrap{width:calc(100% - 24px)}
.hero-actions .btn,.hero-actions .pin-btn{flex:1 1 auto}
.splash{padding:10px}
.splash-card{padding:24px 16px;max-height:calc(100dvh - 20px)}
.splash-imgs{gap:8px;margin:18px 0}
.splash-actions .btn,.splash-actions .pin-btn{flex:1 1 100%}
.section-head a{white-space:normal;text-align:right}
.topbar{font-size:.78rem}
}
.kicker{display:block;color:var(--accent);font-size:.78rem;font-weight:900;letter-spacing:.16em;text-transform:uppercase}
.prose h2{margin-top:30px}
.prose p:last-child{margin-bottom:0}
.nav nav{gap:8px}
.nav nav a{min-height:44px}
.topbar{line-height:1.45}
.card h3 a{transition:color .15s}
.card h3 a:hover{color:var(--accent)}
.card:focus-within{border-color:#46536f;box-shadow:0 18px 40px rgba(0,0,0,.4)}
.grid>.note{grid-column:1/-1;text-align:center;padding:34px 20px;font-size:1.02rem}
.dd-option[aria-pressed="true"]::after{content:"✓";font-weight:900;margin-left:12px}
.dd-menu{scrollbar-width:thin;scrollbar-color:#3a4767 transparent}
.dd-menu::-webkit-scrollbar{width:8px}
.dd-menu::-webkit-scrollbar-thumb{background:#3a4767;border-radius:99px}
.load-more .btn{min-width:min(320px,100%);padding:15px 30px}
#count{display:inline-flex;align-items:center;gap:9px}
#count::before{content:"";width:8px;height:8px;border-radius:50%;background:#2ee66b;box-shadow:0 0 0 4px rgba(46,230,107,.16);flex:0 0 auto}
.crumbs a{font-weight:700}
.product .cat{display:inline-block;padding:2px 0}
.product .cat:hover{color:var(--accent)}
.cat-tile:focus-visible{outline-offset:3px}
footer .logo{font-size:1.24rem}
.foot-bottom span:first-child{color:var(--text);font-weight:800}
.splash-card .logo{justify-content:center}
.chips .chip{background:rgba(20,25,38,.72)}
@media(max-width:760px){.card h3{font-size:.95rem}.filter-actions{margin-top:12px}}
@media(max-width:430px){.topbar{padding:6px 10px}.nav nav a{font-size:.94rem}.card .body{padding:11px}}
.contact-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(280px,100%),1fr));gap:16px;margin:22px 0}
.contact-card{background:linear-gradient(180deg,#171e2e,var(--panel));border:1px solid var(--line);border-radius:var(--radius);padding:26px}
.contact-card h2,.contact-card h3{margin:0 0 8px}.contact-card p{margin:0 0 18px}
.rules{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(260px,100%),1fr));gap:16px;margin-top:18px}
.rule{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:22px}.rule h3{margin:0 0 8px}.rule p{margin:0}
.spec{display:inline-flex;border:1px solid rgba(255,201,51,.7);background:rgba(255,201,51,.12);color:var(--accent);border-radius:999px;padding:8px 14px;font-weight:900;margin:6px 6px 0 0}
.nav{gap:14px}.nav nav{gap:8px}.nav nav a{padding:10px 15px;min-height:44px}
.splash-banner{width:100%;max-width:min(600px,100%);height:auto;aspect-ratio:1200/630;object-fit:contain;object-position:center;background:#0d111c;border-radius:18px;border:1px solid var(--line);margin:24px 0;box-shadow:0 20px 44px rgba(0,0,0,.5)}
.splash-actions .btn,.splash-actions .pin-btn{min-width:min(220px,100%);min-height:54px}
.contact-card{display:flex;flex-direction:column}.contact-card .btn{margin-top:auto;width:100%;min-height:50px}
.chips{justify-content:flex-start}.chip{min-height:42px;padding:9px 16px}
.toolbar .reset{min-width:112px}
@media(max-width:760px){.nav nav{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:6px}.nav nav a{padding:10px 3px;font-size:.84rem}.splash-actions .btn,.splash-actions .pin-btn{flex:1 1 100%}}
@media(forced-colors:active){.grad{color:CanvasText;background:none;-webkit-text-fill-color:CanvasText}}
@media(max-width:760px){body::before{animation:none}}
@media(max-width:360px){.nav nav a{font-size:.76rem;padding:10px 1px}.card .buy{white-space:normal}}
.splash-actions .enter{flex:1 1 260px}
.toolbar .reset[disabled]{opacity:.45;cursor:default}

.game-banner{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:16px;background:radial-gradient(520px 240px at 0% 0%,rgba(255,201,51,.28),transparent 60%),linear-gradient(135deg,#241a08,#141926);border:1px solid #6b4a12;border-radius:22px;padding:26px}
.game-banner h2{margin:0 0 6px}.game-banner p{margin:0}
.toolbar-game{grid-column:1/-1;display:flex;flex-wrap:wrap;align-items:center;gap:10px;border-top:1px solid var(--line);padding-top:14px}
.toolbar-game .game-label{font-weight:900;margin-right:auto}
.toolbar-game .btn,.toolbar-game .btn.secondary{min-height:48px;padding:12px 20px}
.quiz{max-width:820px;margin:0 auto}
.quiz-progress{height:10px;background:#0f1422;border:1px solid var(--line);border-radius:999px;overflow:hidden;margin:18px 0}
.quiz-progress i{display:block;height:100%;width:0;background:linear-gradient(90deg,var(--accent),var(--accent2));transition:width .3s}
.quiz-opts{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin:18px 0}
.quiz-opt{min-height:72px;border:1px solid #3d4c70;border-radius:18px;background:linear-gradient(180deg,#1a2132,var(--panel));color:var(--text);font:inherit;font-weight:900;font-size:1.02rem;padding:16px;cursor:pointer;text-align:left;touch-action:manipulation}
.quiz-opt:hover,.quiz-opt:focus-visible{border-color:var(--accent);transform:translateY(-2px)}
.quiz-opt small{display:block;color:var(--muted);font-weight:700;margin-top:4px}
.quiz-actions{display:flex;flex-wrap:wrap;gap:12px;margin:18px 0}
@media(max-width:640px){.quiz-opts{grid-template-columns:1fr}.toolbar-game .btn{flex:1 1 auto}.toolbar-game .game-label{flex:1 1 100%}}
.card{position:relative}.fav-btn{position:absolute;top:10px;right:10px;z-index:3;width:44px;height:44px;border-radius:50%;border:1px solid var(--line);background:rgba(10,13,20,.82);color:#fff;font-size:1.25rem;line-height:1;cursor:pointer;display:grid;place-items:center}
.fav-btn[aria-pressed="true"]{color:#ff5c7a;border-color:#ff5c7a}
.fav-btn:hover,.fav-btn:focus-visible{border-color:var(--accent);outline:2px solid var(--accent);outline-offset:2px}
a:focus-visible,button:focus-visible{outline:2px solid var(--accent);outline-offset:3px}
.product-actions{display:flex;flex-wrap:wrap;gap:10px;margin:0 0 20px}
.product-actions .btn{min-height:48px}
.zoom-btn{display:block;width:100%;padding:0;border:0;background:none;cursor:zoom-in;border-radius:24px}
.zoom-hint{color:var(--muted);font-size:.88rem;font-weight:700;margin:10px 2px 0}
#zoom-dialog{border:1px solid var(--line);border-radius:22px;background:#0d111c;color:var(--text);padding:14px;max-width:min(94vw,860px);width:100%}
#zoom-dialog::backdrop{background:rgba(0,0,0,.82)}
#zoom-dialog img{width:100%;height:auto;border-radius:14px}
.sticky-buy{display:none}
@media(max-width:760px){.sticky-buy{position:fixed;left:10px;right:10px;bottom:10px;z-index:40;display:flex;align-items:center;gap:12px;background:rgba(13,17,28,.96);border:1px solid #3d4c70;border-radius:18px;padding:10px 12px;box-shadow:0 18px 44px rgba(0,0,0,.55)}
.sticky-buy .sb-price{font-weight:900;color:var(--accent);white-space:nowrap}
.sticky-buy .btn{flex:1;min-height:50px;padding:12px 10px}
body{padding-bottom:78px}}
@media(prefers-reduced-motion:reduce){
html{scroll-behavior:auto}
*,*::before,*::after{transition:none!important;animation:none!important}
.card:hover,.cat-tile:hover,.hero-collage a:hover{transform:none}
}
"""

JS = r"""
const splash=document.querySelector('#splash');
if(splash){
const enter=splash.querySelector('#enter-shop');
const seen=()=>{try{return sessionStorage.getItem('th-splash-seen')==='1';}catch(e){return false;}};
const setInert=v=>{document.querySelectorAll('header,main,footer,.topbar').forEach(el=>{el.inert=v;});};
const showSplash=()=>{setInert(true);splash.querySelectorAll('img[data-src]').forEach(i=>{i.src=i.dataset.src;delete i.dataset.src;});splash.hidden=false;document.body.classList.add('locked');};
const hideSplash=()=>{splash.hidden=true;document.body.classList.remove('locked');setInert(false);};
const close=()=>{try{sessionStorage.setItem('th-splash-seen','1');}catch(e){}
hideSplash();
const h=document.querySelector('h1');if(h){h.tabIndex=-1;h.focus({preventScroll:true});}};
if(seen()){hideSplash();}else{showSplash();if(enter){enter.focus();enter.scrollIntoView({block:'nearest'});}}
if(enter)enter.addEventListener('click',close);
splash.querySelectorAll('a[href]').forEach(a=>a.addEventListener('click',()=>{try{sessionStorage.setItem('th-splash-seen','1');}catch(e){}}));
window.addEventListener('pageshow',e=>{if(e.persisted){if(seen())hideSplash();else showSplash();}});
splash.addEventListener('keydown',e=>{
if(e.key==='Escape'){close();return;}
if(e.key!=='Tab')return;
const f=[...splash.querySelectorAll('a[href],button:not([disabled])')];
if(!f.length)return;
const first=f[0],last=f[f.length-1];
if(e.shiftKey&&document.activeElement===first){e.preventDefault();last.focus();}
else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first.focus();}});}
const markLoaded=img=>{const t=img.closest('.thumb');if(t)t.classList.add('loaded');};
document.addEventListener('load',e=>{if(e.target&&e.target.tagName==='IMG')markLoaded(e.target);},true);
document.querySelectorAll('.thumb img').forEach(img=>{if(img.complete&&img.naturalWidth)markLoaded(img);});
document.addEventListener('error',e=>{const img=e.target;
if(!img||img.tagName!=='IMG'||img.dataset.fallback)return;img.dataset.fallback='1';
img.src='/assets/og-image.jpg';},true);
const state={category:'',type:''},
grid=document.querySelector('#grid'),count=document.querySelector('#count'),pager=document.querySelector('#pagination'),loadMore=document.querySelector('#load-more'),resetBtn=document.querySelector('#reset-filters'),
catalogSrc=(grid&&grid.dataset.catalogSrc)||'/assets/catalog.json';
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let catalog=[],catalogPromise=null;
function ensureCatalog(){if(catalog.length)return Promise.resolve(catalog);
if(!catalogPromise)catalogPromise=fetch(catalogSrc).then(r=>{if(!r.ok)throw new Error(r.status);return r.json();}).then(d=>{catalog=d;return d;}).catch(()=>{catalogPromise=null;if(count)count.textContent='Filters unavailable right now — all designs are shown below.';return [];});
return catalogPromise;}
function card(p,index=0){const types=p.product_types&&p.product_types.length?p.product_types:[p.product_type];
const wanted=state.type;const pref=wanted&&types.includes(wanted)?wanted:(types.includes('T-Shirts')?'T-Shirts':null);const displayTypes=pref?[pref,...types.filter(t=>t!==pref)]:types;const shownImage=(wanted&&p.images&&p.images[wanted])||(p.images&&p.images['T-Shirts'])||p.image;
const media=`<img loading="${index<4?'eager':'lazy'}" decoding="async" width="600" height="600" src="${esc(shownImage)}" alt="${esc(p.title+' graphic '+(displayTypes[0]||'t-shirt').toLowerCase()+' design')}">`;
const ended=p.status&&p.status!=='ONLINE';
return `<article class="card" style="--i:${Math.min(window.__cardIndex++||0,15)}"><button type="button" class="fav-btn" aria-pressed="false" aria-label="Save ${esc(p.title)} to favorites" data-path="${esc(p.path)}" data-title="${esc(p.title)}" data-image="${esc(shownImage)}" data-url="${esc(p.url)}" data-price="${p.price||''}" data-category="${esc(p.categories[0]||'')}" data-type="${esc(displayTypes[0]||'')}" data-types="${esc(types.join('|'))}" data-status="${esc(p.status||'ONLINE')}">\u2661</button><a class="thumb" href="${esc(p.path)}" tabindex="-1" aria-hidden="true">${media}</a><div class="body"><span class="cat">${esc(p.categories[0]||'Graphic Designs')} · ${esc(displayTypes.join(' · '))}</span>${ended?`<span class="status ended">${esc(p.status)}</span>`:''}<h3><a href="${esc(p.path)}">${esc(p.title)}</a></h3>${p.price?`<span class="price">${types.length>1?'From ':''}$${Number(p.price).toFixed(2)}</span>`:'<span class="price" aria-hidden="true"></span>'}<a class="btn buy" href="${esc(p.url)}" rel="nofollow sponsored noopener" target="_blank" aria-label="${ended?'View':'Buy'} ${esc(p.title)} on ViralStyle (opens in a new tab)">${ended?'View on ViralStyle':'Buy on ViralStyle'}</a></div></article>`;}
const originalGrid=grid?grid.innerHTML:'',originalCount=count?count.textContent:'';
let filteredRows=[],shownCount=48,filtering=false,applySeq=0,renderedCount=0;
function renderFiltered(append=false){window.__cardIndex=append?renderedCount:0;
if(append&&renderedCount>0){grid.insertAdjacentHTML('beforeend',filteredRows.slice(renderedCount,shownCount).map((p,i)=>card(p,renderedCount+i)).join(''));}
else{grid.classList.remove('filtering');void grid.offsetWidth;grid.classList.add('filtering');grid.innerHTML=filteredRows.slice(0,shownCount).map((p,i)=>card(p,i)).join('')||
'<div class="note"><strong>No designs match.</strong><br>Use Clear to see every design again.</div>';}
renderedCount=Math.min(shownCount,filteredRows.length);
if(pager)pager.hidden=filtering;
if(loadMore)loadMore.hidden=filteredRows.length<=shownCount;
if(count)count.textContent=!filtering?originalCount:(filteredRows.length?'Matching designs':'No matching designs');}
function syncFilterUI(){if(resetBtn)resetBtn.disabled=!(state.category||state.type);
try{const u=new URL(location.href);state.type?u.searchParams.set('type',state.type):u.searchParams.delete('type');
state.category?u.searchParams.set('theme',state.category):u.searchParams.delete('theme');
history.replaceState(null,'',u);}catch(e){}}
async function apply(){if(!grid)return;
const seq=++applySeq,catVal=state.category,typeVal=state.type;syncFilterUI();
if(!catVal&&!typeVal){filtering=false;grid.innerHTML=originalGrid;renderedCount=0;
if(count)count.textContent=originalCount;if(pager)pager.hidden=false;if(loadMore)loadMore.hidden=false;filteredRows=[];shownCount=48;return;}
if(count&&!catalog.length)count.textContent='Loading designs…';
await ensureCatalog();if(seq!==applySeq||!catalog.length)return;
filtering=true;
filteredRows=catalog.filter(p=>(!catVal||p.categories[0]===catVal)&&(!typeVal||(p.product_types&&p.product_types.length?p.product_types:[p.product_type]).includes(typeVal)));
shownCount=48;renderFiltered();}
const loadMoreBtn=loadMore?loadMore.querySelector('button'):null;
if(loadMore){loadMore.hidden=false;let loadingMore=false;(loadMoreBtn||loadMore).addEventListener('click',async()=>{if(loadingMore)return;loadingMore=true;
try{await ensureCatalog();if(!catalog.length)return;if(!filteredRows.length){filteredRows=catalog;renderedCount=48;}
shownCount+=48;renderFiltered(true);
if(loadMore.hidden&&count)count.focus&&count.setAttribute('tabindex','-1'),count.focus({preventScroll:true});}finally{loadingMore=false;}});}
const filterDropdowns=[...document.querySelectorAll('.dd[data-group]')];
function closeDropdown(dd){dd.classList.remove('open');const m=dd.querySelector('.dd-menu'),b=dd.querySelector('.dd-btn');if(m)m.hidden=true;if(b)b.setAttribute('aria-expanded','false');}
function openDropdown(dd){ensureCatalog();filterDropdowns.forEach(o=>{if(o!==dd)closeDropdown(o);});dd.classList.add('open');const m=dd.querySelector('.dd-menu'),b=dd.querySelector('.dd-btn');if(m)m.hidden=false;if(b)b.setAttribute('aria-expanded','true');}
function setDropdown(dd,value,label){state[dd.dataset.group]=value;const v=dd.querySelector('.dd-value');if(v)v.textContent=label;dd.querySelectorAll('.dd-option').forEach(o=>o.setAttribute('aria-pressed',o.dataset.value===value?'true':'false'));}
filterDropdowns.forEach(dd=>{const btn=dd.querySelector('.dd-btn'),menu=dd.querySelector('.dd-menu'),options=[...dd.querySelectorAll('.dd-option')];
btn.addEventListener('click',()=>{dd.classList.contains('open')?closeDropdown(dd):openDropdown(dd);});
btn.addEventListener('keydown',e=>{if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();openDropdown(dd);const sel=options.find(o=>o.getAttribute('aria-pressed')==='true')||options[0];if(sel)sel.focus();}});
options.forEach((opt,i)=>{opt.addEventListener('click',()=>{setDropdown(dd,opt.dataset.value,opt.textContent.trim());closeDropdown(dd);btn.focus();apply();});
opt.addEventListener('keydown',e=>{if(e.key==='ArrowDown'){e.preventDefault();(options[i+1]||options[0]).focus();}
else if(e.key==='ArrowUp'){e.preventDefault();(options[i-1]||options[options.length-1]).focus();}
else if(e.key==='Home'){e.preventDefault();options[0].focus();}
else if(e.key==='End'){e.preventDefault();options[options.length-1].focus();}
else if(e.key==='Escape'){closeDropdown(dd);btn.focus();}
else if(e.key==='Tab'){closeDropdown(dd);}});});
dd.addEventListener('keydown',e=>{if(e.key==='Escape'&&dd.classList.contains('open')){closeDropdown(dd);btn.focus();}});});
document.addEventListener('click',e=>{filterDropdowns.forEach(dd=>{if(!dd.contains(e.target))closeDropdown(dd);});});
try{const q=new URLSearchParams(location.search),qt=q.get('type'),qc=q.get('theme');
let restored=false;filterDropdowns.forEach(dd=>{const want=dd.dataset.group==='type'?qt:qc;
if(want){const opt=[...dd.querySelectorAll('.dd-option')].find(o=>o.dataset.value===want);
if(opt){setDropdown(dd,want,opt.textContent.trim());restored=true;}}});
if(restored)apply();else syncFilterUI();}catch(e){}
if(resetBtn)resetBtn.addEventListener('click',()=>{filterDropdowns.forEach(dd=>{const first=dd.querySelector('.dd-option');setDropdown(dd,'',first?first.textContent.trim():'All');closeDropdown(dd);});apply();});

const surpriseBtn=document.querySelector('#surprise-me');
if(surpriseBtn)surpriseBtn.addEventListener('click',async()=>{surpriseBtn.disabled=true;surpriseBtn.textContent='Picking…';
await ensureCatalog();surpriseBtn.disabled=false;surpriseBtn.textContent='🎲 Surprise me';
if(!catalog.length)return;const p=catalog[Math.floor(Math.random()*catalog.length)];location.href=p.path;});
const quiz=document.querySelector('#quiz');
if(quiz){
const QUESTIONS=[
{q:'What is your mood today?',opts:[['😂 Make me laugh','funny'],['😎 Cool & confident','cool'],['🥰 Warm & kind','warm'],['🤯 Weird & wild','weird']]},
{q:'Pick a vibe',opts:[['🐾 Animals & nature','animals'],['🎮 Games & movies','entertainment'],['🏆 Sports & gym','sports'],['💬 Bold quote','quote']]},
{q:'Who is it for?',opts:[['🙋 Just me','me'],['👨‍👩‍👧 Family','family'],['🎁 A gift','gift'],['💼 Work / job','work']]},
{q:'Your style?',opts:[['🌈 Colorful & fun','colorful'],['🖤 Dark & edgy','dark'],['🕰️ Retro vintage','retro'],['✨ Simple & clean','simple']]}];
const SCORE={funny:{'Funny & Quotes':5},cool:{'Sports':3,'Interests':3},warm:{'Family & Relationships':5,'Animals':2},weird:{'Funny & Quotes':3,'Entertainment':3},
animals:{'Animals':6},entertainment:{'Entertainment':6,'Interests':2},sports:{'Sports':6,'Hobbies':2},quote:{'Funny & Quotes':5,'Awareness & Beliefs':3},
me:{},family:{'Family & Relationships':6},gift:{'Funny & Quotes':2,'Holidays & Events':3,'Family & Relationships':2},work:{'Occupations':6},
colorful:{'Animals':2,'Entertainment':2},dark:{'Entertainment':2,'Awareness & Beliefs':2},retro:{'Places':3,'Interests':3},simple:{'Funny & Quotes':2}};
const WORDS={funny:['funny','lol','sarcastic'],cool:['retro','streetwear','vintage'],warm:['love','family','mom','dad'],weird:['weird','crazy','mad'],
animals:['cat','dog','bear','frog','duck','animal'],entertainment:['game','movie','music','pixel'],sports:['gym','football','sport','fitness'],quote:['quote','said','words'],
family:['family','mom','dad','grandma','grandpa'],gift:['gift','birthday','christmas'],work:['nurse','teacher','job','work','supervisor'],
colorful:['color','rainbow','bright'],dark:['dark','skull','black','skeleton'],retro:['retro','vintage','1978','classic'],simple:['simple','minimal']};
let step=0;const answers=[];
const qEl=quiz.querySelector('#quiz-q'),optsEl=quiz.querySelector('#quiz-opts'),bar=quiz.querySelector('#quiz-bar'),
resEl=quiz.querySelector('#quiz-results'),headEl=quiz.querySelector('#quiz-head');
async function showResults(){
headEl.hidden=true;optsEl.innerHTML='';qEl.textContent='Finding your shirt…';
await ensureCatalog();
const scores={};answers.forEach(a=>{Object.entries(SCORE[a]||{}).forEach(([c,v])=>scores[c]=(scores[c]||0)+v);});
const words=answers.flatMap(a=>WORDS[a]||[]);
const ranked=catalog.map(p=>{let sc=(scores[p.categories[0]]||0)*10;const t=p.title.toLowerCase();
words.forEach(w=>{if(t.includes(w))sc+=4;});sc+=Math.random()*3;return{p,sc};}).sort((a,b)=>b.sc-a.sc);
const picks=[];const seen=new Set();
for(const r of ranked){const k=r.p.title.toLowerCase().slice(0,30);if(seen.has(k))continue;seen.add(k);picks.push(r.p);if(picks.length>=6)break;}
qEl.textContent='🎉 Your shirt match is ready!';
resEl.hidden=false;
resEl.innerHTML='<div class="grid">'+picks.map((p,i)=>card(p,i)).join('')+'</div>'+
'<div class="quiz-actions"><button class="btn" id="quiz-again" type="button">🔀 Shuffle again</button>'+
'<button class="btn secondary" id="quiz-share" type="button">📤 Share my result</button>'+
'<button class="btn secondary" id="quiz-restart" type="button">↺ Play again</button></div>'+
'<p class="muted" id="quiz-msg" role="status"></p>';
try{const u=new URL(location.href);u.searchParams.set('r',answers.join('-'));history.replaceState(null,'',u);}catch(e){}
document.querySelector('#quiz-again').addEventListener('click',showResults);
document.querySelector('#quiz-restart').addEventListener('click',()=>{step=0;answers.length=0;resEl.hidden=true;headEl.hidden=false;render();});
document.querySelector('#quiz-share').addEventListener('click',async()=>{
const data={title:'Find My Shirt — Tshirt Hub',text:'I found my shirt match on Tshirt Hub! Try the 4-tap game:',url:location.href};
try{if(navigator.share){await navigator.share(data);}else{await navigator.clipboard.writeText(data.text+' '+data.url);
document.querySelector('#quiz-msg').textContent='Link copied — paste it anywhere to share.';}}catch(e){}});}
function render(){const cur=QUESTIONS[step];bar.style.width=(step/QUESTIONS.length*100)+'%';
qEl.textContent=(step+1)+' / '+QUESTIONS.length+' — '+cur.q;
optsEl.innerHTML=cur.opts.map(([label,val])=>`<button type="button" class="quiz-opt" data-val="${val}">${label}</button>`).join('');
optsEl.querySelectorAll('.quiz-opt').forEach(b=>b.addEventListener('click',()=>{answers.push(b.dataset.val);step++;
if(step>=QUESTIONS.length){bar.style.width='100%';showResults();}else render();}));}
try{const r=new URLSearchParams(location.search).get('r');
if(r){const parts=r.split('-').filter(Boolean);const valid=QUESTIONS.flatMap(q=>q.opts.map(o=>o[1]));
if(parts.length&&parts.every(x=>valid.includes(x))){answers.push(...parts);step=QUESTIONS.length;bar.style.width='100%';showResults();}else render();}
else render();}catch(e){render();}}

const storeGet=k=>{try{return JSON.parse(localStorage.getItem(k)||'[]');}catch(e){return[];}};
const storeSet=(k,v)=>{try{localStorage.setItem(k,JSON.stringify(v));}catch(e){}};
const favData=el=>({path:el.dataset.path,title:el.dataset.title,image:el.dataset.image,url:el.dataset.url,price:el.dataset.price?Number(el.dataset.price):null,categories:[el.dataset.category||'Graphic Designs'],product_type:el.dataset.type||'T-Shirts',product_types:(el.dataset.types||el.dataset.type||'T-Shirts').split('|'),status:el.dataset.status||'ONLINE'});
function paintFavs(){const favs=storeGet('th-favorites');const paths=new Set(favs.map(x=>x.path));
document.querySelectorAll('.fav-btn').forEach(b=>{const on=paths.has(b.dataset.path);b.setAttribute('aria-pressed',on?'true':'false');const label=(on?'\u2665':'\u2661')+(b.style.position==='static'?(on?' Saved':' Save'):'');if(b.textContent!==label)b.textContent=label;b.setAttribute('aria-label',(on?'Remove ':'Save ')+b.dataset.title+(on?' from':' to')+' favorites');});}
document.addEventListener('click',e=>{const b=e.target.closest?e.target.closest('.fav-btn'):null;if(!b)return;
let favs=storeGet('th-favorites');const d=favData(b);
favs=favs.some(x=>x.path===d.path)?favs.filter(x=>x.path!==d.path):[d,...favs].slice(0,60);
storeSet('th-favorites',favs);paintFavs();renderFavs();});
function renderFavs(){const g=document.querySelector('#favorites-grid');if(!g)return;const favs=storeGet('th-favorites');
const empty=document.querySelector('#favorites-empty');if(empty)empty.hidden=favs.length>0;
g.innerHTML=favs.map((x,i)=>card(x,i)).join('');paintFavs();}
const prodEl=document.querySelector('.product[data-path]');
if(prodEl){const d=favData(prodEl);let recent=storeGet('th-recent').filter(x=>x.path!==d.path);
recent=[d,...recent].slice(0,12);storeSet('th-recent',recent);}
const recentSec=document.querySelector('#recently-viewed');
if(recentSec){const recent=storeGet('th-recent').slice(0,4);
if(recent.length){recentSec.hidden=false;recentSec.querySelector('.grid').innerHTML=recent.map((x,i)=>card(x,i)).join('');}}
paintFavs();renderFavs();
new MutationObserver(()=>paintFavs()).observe(document.body,{childList:true,subtree:true});
const shareBtn=document.querySelector('#share-product'),copyBtn=document.querySelector('#copy-link'),shareMsg=document.querySelector('#share-msg');
async function shareProduct(){const data={title:document.title,text:'Check out this design on Tshirt Hub:',url:location.href};
try{if(navigator.share){await navigator.share(data);}else{await navigator.clipboard.writeText(data.text+' '+data.url);if(shareMsg)shareMsg.textContent='Link copied — paste it anywhere to share.';}}catch(e){}}
if(shareBtn)shareBtn.addEventListener('click',shareProduct);
if(copyBtn)copyBtn.addEventListener('click',async()=>{try{await navigator.clipboard.writeText(location.href);if(shareMsg)shareMsg.textContent='Link copied.';}catch(e){if(shareMsg)shareMsg.textContent=location.href;}});
const zoomBtn=document.querySelector('.zoom-btn'),zoomDlg=document.querySelector('#zoom-dialog');
if(zoomBtn&&zoomDlg){zoomBtn.addEventListener('click',()=>{if(zoomDlg.showModal)zoomDlg.showModal();});
zoomDlg.addEventListener('click',e=>{if(e.target===zoomDlg)zoomDlg.close();});
const zc=zoomDlg.querySelector('#zoom-close');if(zc)zc.addEventListener('click',()=>zoomDlg.close());}
document.addEventListener('click',e=>{
const a=e.target&&e.target.closest?e.target.closest('a[href]'):null;
if(!a||typeof window.gtag!=='function')return;
let u;try{u=new URL(a.href);}catch(err){return;}
if(u.hostname!=='viralstyle.com'&&!u.hostname.endsWith('.viralstyle.com'))return;
const card=a.closest('.card');
const titleEl=(card&&card.querySelector('h3'))||document.querySelector('h1');
const title=titleEl?titleEl.textContent.trim().slice(0,200):'';
window.gtag('event','buy_click',{product_title:title,link_url:a.href,page_path:location.pathname});});
"""

CSS_V=hashlib.sha256(CSS.encode()).hexdigest()[:10]
JS_V=hashlib.sha256(JS.encode()).hexdigest()[:10]

def esc(x): return html.escape(str(x or ""), quote=True)

def sitemap_files(paths, lastmod, catalog_fresh, images=None):
    """Sitemap index + child sitemaps, plus text/Atom alternates.

    Search Console reported "Couldn't fetch" for the single valid XML
    sitemap on this github.io host (212 KB with 570 image entries), so
    sitemap.xml is now a small sitemap INDEX pointing at two children:
    sitemap-pages.xml (store/category/type/guide pages),
    sitemap-products.xml (product pages) and sitemap-images.xml
    (image entries only). Smaller
    files fetch reliably and Google reports each child separately.
    The same URL set is also published as sitemap.txt and feed.xml.
    """
    def urlset(subset, with_images=True):
        xml = ['<?xml version="1.0" encoding="UTF-8"?>',
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
               'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">']
        for u in subset:
            img = (images or {}).get(u) if with_images else None
            img_xml = (f"<image:image><image:loc>{esc(img[0])}</image:loc>"
                       f"<image:title>{esc(img[1])}</image:title></image:image>") if img else ""
            xml.append(f"<url><loc>{esc(BASE + u)}</loc><lastmod>{lastmod.get(u, catalog_fresh)}</lastmod>{img_xml}</url>")
        xml.append("</urlset>")
        return "\n".join(xml) + "\n"
    pages = [u for u in paths if not u.startswith("/products/")]
    products = [u for u in paths if u.startswith("/products/")]
    ordered = pages + products  # txt/feed match index child order
    absolute = [BASE + u for u in ordered]
    def child_lastmod(subset):
        return max((lastmod.get(u, catalog_fresh) for u in subset), default=catalog_fresh)
    index = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
             f"<sitemap><loc>{esc(BASE)}/sitemap-pages.xml</loc><lastmod>{child_lastmod(pages)}</lastmod></sitemap>",
             f"<sitemap><loc>{esc(BASE)}/sitemap-products.xml</loc><lastmod>{child_lastmod(products)}</lastmod></sitemap>",
             f"<sitemap><loc>{esc(BASE)}/sitemap-images.xml</loc><lastmod>{child_lastmod(products)}</lastmod></sitemap>",
             "</sitemapindex>"]
    atom = ['<?xml version="1.0" encoding="UTF-8"?>',
            '<feed xmlns="http://www.w3.org/2005/Atom">',
            f"<title>{esc(BRAND)}</title>",
            f'<link href="{esc(BASE)}/" rel="alternate"/>',
            f'<link href="{esc(BASE)}/feed.xml" rel="self"/>',
            f"<id>{esc(BASE)}/</id>",
            f"<updated>{catalog_fresh}T00:00:00Z</updated>"]
    for u in ordered:
        title = u.strip("/").rsplit("/", 1)[-1].replace("-", " ").title() or BRAND
        atom.append("<entry>"
                    f"<title>{esc(title)}</title>"
                    f'<link href="{esc(BASE + u)}" rel="alternate"/>'
                    f"<id>{esc(BASE + u)}</id>"
                    f"<updated>{lastmod.get(u, catalog_fresh)}T00:00:00Z</updated>"
                    "</entry>")
    atom.append("</feed>")
    return {"sitemap.xml": "\n".join(index) + "\n",
            "sitemap-pages.xml": urlset(pages),
            "sitemap-products.xml": urlset(products, with_images=False),
            "sitemap-images.xml": urlset([u for u in ordered if (images or {}).get(u)]),
            "sitemap.txt": "\n".join(absolute) + "\n",
            "feed.xml": "\n".join(atom) + "\n"}

def price_text(p):
    return f"${float(p['price']):.2f}" if p.get("price") else ""

TITLE_FIXES = {"Eeat the Rich": "Eat the Rich", "Westrrn strong": "Western Strong"}
def display_title(p):
    return TITLE_FIXES.get(p["title"].strip(), p["title"])

BOILERPLATE_DESC = {"limited edition", "limted edition", "lmited edition", "limited edetion"}
def rich_desc(p):
    types = ", ".join(product_types(p)).lower()
    theme = (p.get("categories") or ["graphic designs"])[0].lower()
    price = f" From {price_text(p)}." if p.get("price") else ""
    article = "an" if theme[:1] in "aeiou" else "a"
    return (f"The {display_title(p)} design from {BRAND} — {article} {theme} graphic "
            f"available as {types}.{price} Choose your size and color on "
            "ViralStyle, where secure checkout, printing and shipping are handled for you.")

def body_desc(p):
    d = (p.get("description") or "").strip()
    if len(d) < 70 or d.lower().rstrip(".!") in BOILERPLATE_DESC:
        return rich_desc(p)
    return d

def meta_desc(p):
    d = (p.get("description") or "").strip().replace(chr(34), "’").replace(chr(39), "’")
    if len(d) >= 70 and d.lower().rstrip(".!") not in BOILERPLATE_DESC:
        if len(d) <= 155:
            return d
        cut = d[:155]
        for sep in (". ", "! ", "? "):
            i = cut.rfind(sep)
            if i >= 80:
                return cut[:i + 1]
        return rich_desc(p)[:155].rsplit(" ", 1)[0].rstrip(",;:") + "."
    price = f" From {price_text(p)}." if p.get("price") else ""
    theme = ((p.get("categories") or ["graphic"])[0]).lower()
    desc = f"Shop the {display_title(p)} {theme} design at {BRAND}.{price} Secure checkout, printing and shipping handled by ViralStyle."
    if len(desc) <= 155:
        return desc
    title = display_title(p)[:52].rsplit(" ", 1)[0]
    return f"Shop the {title} design at {BRAND}.{price} Secure checkout on ViralStyle."

PIN_ICON = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2a10 10 0 0 0-3.64 19.32c-.05-.82-.1-2.07.02-2.97l1.17-4.96s-.3-.6-.3-1.48c0-1.39.8-2.42 1.81-2.42.85 0 1.27.64 1.27 1.41 0 .86-.55 2.14-.83 3.33-.24 1 .5 1.81 1.48 1.81 1.78 0 3.14-1.87 3.14-4.57 0-2.39-1.72-4.06-4.17-4.06a4.33 4.33 0 0 0-4.51 4.34c0 .86.33 1.78.75 2.28a.3.3 0 0 1 .07.29l-.28 1.13c-.04.18-.15.22-.34.13-1.25-.58-2.03-2.4-2.03-3.87 0-3.15 2.29-6.04 6.6-6.04 3.46 0 6.16 2.47 6.16 5.77 0 3.45-2.17 6.22-5.19 6.22-1.01 0-1.97-.53-2.29-1.15l-.63 2.38c-.23.87-.84 1.97-1.25 2.64A10 10 0 1 0 12 2Z"/></svg>'
def pin_btn(label="Pinterest"):
    return (f'<a class="pin-btn" href="{esc(PIN_URL)}" target="_blank" rel="noopener" '
            f'aria-label="{esc(label)} (opens in a new tab)">{PIN_ICON}{esc(label)}</a>')


def splash_html(path, images=None):
    enter_label = "Enter Shop \u2192" if path == "/" else "Enter \u2192"
    if images:
        media = '<div class="splash-imgs">' + ''.join(
            f'<img loading="lazy" decoding="async" width="600" height="600" data-src="{esc(x["image"])}" alt="{esc(x["title"])}">'
            for x in images) + '</div>'
    else:
        media = f'<img class="splash-banner" loading="lazy" decoding="async" width="1200" height="630" data-src="/assets/og-image.jpg" alt="{esc(BRAND)} graphic t-shirt designs">'
    return f"""<div class="splash" id="splash" role="dialog" aria-modal="true" aria-labelledby="splash-title" aria-describedby="splash-desc"><noscript><style>.splash{{display:none!important}}</style></noscript>
<div class="splash-card"><div class="logo"><span class="logo-mark" aria-hidden="true">TH</span>Tshirt&nbsp;<span>Hub</span></div>
<p class="splash-title" id="splash-title" style="font-weight:900">Welcome to <span class="grad">Tshirt Hub.</span></p>
<p class="splash-sub" id="splash-desc">Funny, viral, quote and streetwear designs \u2014 tees, hoodies, mugs and more. Choose your favorite and buy securely on ViralStyle.</p>
{media}
<div class="splash-actions"><button class="btn enter" id="enter-shop" type="button">{enter_label}</button>{pin_btn("My Pins")}</div>
<p class="splash-note">Secure checkout, printing &amp; shipping by ViralStyle</p><script>(function(){{var sp=document.getElementById('splash');try{{if(sessionStorage.getItem('th-splash-seen')==='1'){{sp.hidden=true;return;}}}}catch(e){{}}
sp.querySelectorAll('img[data-src]').forEach(function(i){{i.src=i.dataset.src;delete i.dataset.src;}});
function done(){{try{{sessionStorage.setItem('th-splash-seen','1');}}catch(e){{}}sp.hidden=true;document.body.classList.remove('locked');}}
var en=document.getElementById('enter-shop');if(en)en.addEventListener('click',done);
sp.addEventListener('keydown',function(e){{if(e.key==='Escape')done();}});}})();</script>
</div></div>"""

def layout(title, desc, path, body, schema=None, og_image="", robots="index,follow,max-image-preview:large,max-snippet:-1,max-video-preview:-1",
           og_type="website", canonical=True, extra_head="", splash_images=None, splash=True):
    canon = BASE + path
    og_image = og_image or (BASE + "/assets/og-image.jpg")
    is_banner = og_image.endswith("/assets/og-image.jpg")
    schema_html = ""
    if schema:
        schema_html = '<script type="application/ld+json">' + json.dumps(schema, ensure_ascii=False) + "</script>"
    def current(prefix):
        return ' aria-current="page"' if path.startswith(prefix) else ""
    year = date.today().year
    google_verification = (f'<meta name="google-site-verification" content="{esc(GOOGLE_SITE_VERIFICATION)}" />'
                           if path == "/" and GOOGLE_SITE_VERIFICATION else "")
    if path == "/" and PINTEREST_CLAIM_CODE:
        google_verification += f'<meta name="p:domain_verify" content="{esc(PINTEREST_CLAIM_CODE)}" />'
    if path == "/" and ADMITAD_VERIFICATION:
        google_verification += f'<meta name="verify-admitad" content="{esc(ADMITAD_VERIFICATION)}" />'
    if path == "/" and MITGO_VERIFICATION:
        google_verification += f'<meta name="mitgo-verification" content="{esc(MITGO_VERIFICATION)}" />'
    ga4 = ""
    if GA4_MEASUREMENT_ID:
        gid = esc(GA4_MEASUREMENT_ID)
        ga4 = (f'<script async src="https://www.googletagmanager.com/gtag/js?id={gid}"></script>'
               f"<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}"
               f"gtag('js',new Date());gtag('config','{gid}');</script>")
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">{google_verification}{ga4}
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}">
{f'<link rel="canonical" href="{esc(canon)}"><link rel="alternate" hreflang="en" href="{esc(canon)}"><link rel="alternate" hreflang="x-default" href="{esc(canon)}">' if canonical else ''}<meta name="robots" content="{robots}">
<link rel="alternate" type="application/atom+xml" title="{esc(BRAND)} new designs" href="/feed.xml">
<meta property="og:locale" content="en_US"><meta property="og:type" content="{og_type}"><meta property="og:site_name" content="{esc(BRAND)}">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(canon)}"><meta property="og:image" content="{esc(og_image)}">
<meta property="og:image:alt" content="{esc(BRAND + ' store banner with graphic t-shirts' if is_banner else title)}">
{f'<meta property="og:image:type" content="image/jpeg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">' if is_banner else ''}
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}"><meta name="twitter:image" content="{esc(og_image)}">
<meta name="twitter:image:alt" content="{esc(BRAND + ' store banner with graphic t-shirts' if is_banner else title)}">
<meta name="theme-color" content="#0f1115"><meta name="color-scheme" content="dark">
<link rel="preconnect" href="https://assets.viralstyle.com" crossorigin>
<link rel="icon" href="/favicon.ico" sizes="16x16 32x32 48x48"><link rel="icon" href="/assets/icon-48.png" sizes="48x48" type="image/png"><link rel="icon" href="/assets/icon-32.png" sizes="32x32" type="image/png"><link rel="icon" href="/assets/icon-192.png" sizes="192x192" type="image/png"><link rel="icon" href="/assets/favicon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/assets/apple-touch-icon.png" sizes="180x180"><link rel="manifest" href="/manifest.webmanifest">
<link rel="stylesheet" href="/assets/style.css?v={CSS_V}">{extra_head}{schema_html}</head>
<body>{splash_html(path, splash_images) if splash else ''}<a class="skip" href="#main">Skip to content</a><div class="topbar">New designs added regularly &nbsp;•&nbsp; Secure checkout on ViralStyle &nbsp;•&nbsp; Tees, hoodies, mugs &amp; more</div><header><div class="wrap nav"><a class="logo" href="/" aria-label="{esc(BRAND)} home"><span class="logo-mark" aria-hidden="true">TH</span>Tshirt&nbsp;<span>Hub</span></a>
<nav aria-label="Main"><a href="/shop/"{current("/shop/")}>Shop</a><a href="/categories/"{current("/categories/")}>Categories</a><a href="/contact/"{current("/contact/")}>Contact</a><a href="/about/"{current("/about/")}>About</a></nav>{pin_btn("My Pins")}</div></header>
<main id="main">{body}</main>
<footer><div class="wrap"><div class="cols">
<div><a class="logo" href="/"><span class="logo-mark" aria-hidden="true">TH</span>Tshirt&nbsp;<span>Hub</span></a>
<p class="muted" style="margin:14px 0 18px;max-width:420px">Funny, viral and quote graphic tees, updated regularly. Checkout, printing and shipping are handled securely by ViralStyle.</p>
{pin_btn("My Pins")}</div>
<div><h2>Shop</h2><div class="foot-links"><a href="/shop/">All graphic designs</a><a href="/types/t-shirts/">Graphic t-shirts</a><a href="/types/hoodies/">Graphic hoodies</a><a href="/categories/">Categories</a><a href="/categories/funny-quotes/">Funny t-shirts</a><a href="/types/long-sleeve/">Long sleeve tees</a><a href="/types/sweatshirts/">Sweatshirts</a><a href="/types/mugs/">Graphic mugs</a><a href="/gift-guides/">Gift guides</a><a href="/favorites/">My favorites</a><a href="/size-guide/">Size guide</a><a href="/shipping-returns/">Shipping &amp; returns</a><a href="/contact/">Contact &amp; custom designs</a><a href="/about/">About &amp; how buying works</a></div></div>
<div><h2>How buying works</h2><p class="muted">Pick a design here, then choose size and color and check out securely on ViralStyle. Prices are in USD and confirmed before payment.</p></div>
</div><div class="foot-bottom"><span>© {year} {esc(BRAND)}</span><span>Designs sold and fulfilled via ViralStyle</span></div></div></footer>
<script src="/assets/app.js?v={JS_V}" defer></script></body></html>"""

def real_image(p):
    img = p.get("image") or ""
    return "" if ("icon-thumbnails" in img or "shirt_render" in img) else img

def card(p, eager=False, image_type="", priority=False):
    image = (p.get("images") or {}).get(image_type) or (p.get("images") or {}).get("T-Shirts") or real_image(p)
    types = product_types(p)
    pref = image_type if image_type in types else ("T-Shirts" if "T-Shirts" in types else "")
    if pref:
        types = [pref] + [t for t in types if t != pref]
    media = f'<img loading="{"eager" if eager else "lazy"}" {"fetchpriority=high " if priority else ""}decoding="async" width="600" height="600" src="{esc(image)}" alt="{esc(display_title(p) + " graphic " + types[0].lower() + " design")}">' 
    price = f'<span class="price">{"From " if len(types) > 1 else ""}{price_text(p)}</span>' if p.get("price") else '<span class="price" aria-hidden="true"></span>'
    ended = str(p.get("status") or "ONLINE").upper() != "ONLINE"
    status = f'<span class="status ended">{esc(p.get("status"))}</span>' if ended else ""
    fav = (f'<button type="button" class="fav-btn" aria-pressed="false" aria-label="Save {esc(display_title(p))} to favorites" '
           f'data-path="{esc(p["path"])}" data-title="{esc(display_title(p))}" data-image="{esc(image)}" data-url="{esc(p["url"])}" '
           f'data-price="{p.get("price") or ""}" data-category="{esc(p["categories"][0])}" data-type="{esc(types[0])}" '
           f'data-types="{esc("|".join(types))}" data-status="{esc(p.get("status") or "ONLINE")}">\u2661</button>')
    return f"""<article class="card">{fav}<a class="thumb" href="{p['path']}" tabindex="-1" aria-hidden="true">{media}</a><div class="body">
<span class="cat">{esc(p['categories'][0])} · {esc(" · ".join(types))}</span>{status}<h3><a href="{p['path']}">{esc(display_title(p))}</a></h3>{price}
<a class="btn buy" href="{esc(p['url'])}" rel="nofollow sponsored noopener" target="_blank" aria-label="{'View' if ended else 'Buy'} {esc(display_title(p))} on ViralStyle (opens in a new tab)">{"View on ViralStyle" if ended else "Buy on ViralStyle"}</a></div></article>"""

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

def catalog_toolbar(products, categories, types, catalog, total_pages):
    catalog = catalog or []
    def dropdown(dd_id, group, label, items):
        opts = "".join(
            f'<button type="button" class="dd-option" aria-pressed="{"true" if i == 0 else "false"}" data-value="{esc(value)}">{esc(text)}</button>'
            for i, (text, value) in enumerate(items))
        return (f'<div class="field"><span class="field-label" id="{dd_id}-label">{label}</span>'
                f'<div class="dd" id="{dd_id}" data-group="{group}">'
                f'<button type="button" class="dd-btn" aria-haspopup="true" aria-expanded="false" aria-controls="{dd_id}-menu" aria-labelledby="{dd_id}-label {dd_id}-value">'
                f'<span class="dd-value" id="{dd_id}-value">{esc(items[0][0])}</span><span class="dd-chev" aria-hidden="true">▾</span></button>'
                f'<div class="dd-menu" id="{dd_id}-menu" role="group" aria-labelledby="{dd_id}-label" hidden>{opts}</div></div></div>')
    return f"""<div class="toolbar" aria-label="Design filters">
{dropdown("product-type", "type", "Product type", [("All products", "")] + [(t, t) for t in (types or [])])}
{dropdown("category", "category", "Design theme", [("All themes", "")] + [(c, c) for c in (categories or [])])}
<button class="btn secondary reset" id="reset-filters" type="button" disabled>Clear</button><div class="toolbar-game"><span class="game-label">🎮 Can\u2019t decide? Play Find My Shirt</span><a class="btn" href="/find-my-shirt/">▶ Find My Shirt</a><button class="btn secondary" id="surprise-me" type="button">🎲 Surprise me</button></div></div><noscript><style>.toolbar{{display:none}}</style></noscript>
<div class="filter-actions"><p id="count" role="status" aria-live="polite">All designs</p></div>
"""

CATEGORY_INTROS = {
    "Funny & Quotes": "Sarcastic one-liners, savage comebacks and quote tees that say it so you do not have to. These funny graphic t-shirts and hoodies make easy gifts for anyone with a sharp sense of humor.",
    "Animals": "Cats, dogs, raccoons, frogs and other creatures with big personalities, printed on graphic tees and hoodies. A go-to gift for pet lovers and animal people of every kind.",
    "Family & Relationships": "Mom, dad, grandma, auntie, couples and favorite-child designs made for family photos, reunions and thoughtful gifts. Matching and milestone tees for the people closest to you.",
    "Holidays & Events": "Christmas, Halloween, Thanksgiving and celebration designs that arrive ready for the season. Festive graphic tees and hoodies for parties, photos and holiday gifts.",
    "Occupations": "Nurses, teachers, drivers, mechanics and other hard-working professions, celebrated with pride and a little humor. Work-life graphic tees that make great coworker gifts.",
    "Sports": "Football, boxing, gym and game-day energy on graphic tees and hoodies. Designs for players, fans and anyone who lives for the next match.",
    "Entertainment": "Music, gaming, anime, movies and pop-culture inspired graphics for fans. Bold statement tees and hoodies that start conversations.",
    "Places": "City, state and hometown pride designs, from Texas to New York and beyond. Souvenir-style graphic tees for locals, travelers and anyone missing home.",
    "Awareness & Beliefs": "Designs that speak up: rights, kindness, mental health and causes people care about. Wear the message on a graphic tee or hoodie.",
    "Hobbies": "Coffee, fishing, reading, cooking and the pastimes that make weekends better. Hobby graphic tees and hoodies for enthusiasts and gift-givers.",
    "Schools & Colleges": "Student life, graduation and classroom humor on graphic tees and hoodies. Gifts for students, teachers and proud graduates.",
    "Age": "Birthday milestones and getting-older jokes, worn with pride. Funny age graphic tees for milestone birthdays and senior humor.",
    "Interests": "Retro, vintage, streetwear, science and aesthetic graphics with a distinct style. Statement designs for people who dress like themselves.",
}

# Gift guides: long-tail landing pages that link real catalog products.
# Picks are selected from the live catalog by title keywords (fallback:
# theme category), so hourly sync keeps them current without hand edits.
# No invented reviews, ratings, sales claims or prices: card prices come
# from the catalog and checkout stays on ViralStyle.
GIFT_GUIDES = [
    {"slug": "funny-cat-and-dog-lover-gifts",
     "title": "Funny Cat & Dog Lover Gift Shirts",
     "desc": "Funny cat and dog lover t-shirts and hoodies that make easy gifts for pet people. Real designs from Tshirt Hub, secure checkout on ViralStyle.",
     "keywords": ["cat", "dog", "kitten", "puppy", "bulldog", "raccoon", "frog"],
     "category": "Animals",
     "intro": "Pet people are easy to buy for when the design actually sounds like their animal. These funny cat, dog and critter shirts lean into the chaos, attitude and devotion that pet owners recognise instantly, so the gift feels personal without needing a custom print.",
     "tips": ["Match the animal first: cat people and dog people rarely swap loyalties, so start with the pet they actually live with.",
              "Funny beats generic: a design about the pet's behaviour (the stare, the chaos, the coffee) lands better than a plain paw print.",
              "Hoodies work well for dog walkers and anyone outdoors early; tees suit everyday wear and warmer climates."]},
    {"slug": "funny-milestone-birthday-shirts",
     "title": "Funny Milestone Birthday Shirts & Gifts",
     "desc": "Funny milestone birthday t-shirts for 25th, 40th and big-number birthdays. Gift-ready designs from Tshirt Hub, secure checkout on ViralStyle.",
     "keywords": ["birthday", "40th"],
     "category": "Age",
     "intro": "A milestone birthday shirt does two jobs at once: it is the joke at the party and the photo everyone keeps. These designs play on the number itself, which makes them easy to choose when you know the age but not the person's size in anything else.",
     "tips": ["Check the number in the design matches the birthday being celebrated; milestone humour only works when the age is right.",
              "Order early: designs are printed to order and US delivery typically takes 7-14 days after printing, so do not leave it to the last week.",
              "When in doubt on size, a hoodie in their usual size is more forgiving than a fitted tee."]},
    {"slug": "funny-coffee-lover-gifts",
     "title": "Funny Coffee Lover Gift Shirts",
     "desc": "Funny coffee lover t-shirts and hoodies for people who run on caffeine. Gift-ready designs from Tshirt Hub, secure checkout on ViralStyle.",
     "keywords": ["coffee", "caffeine", "espresso"],
     "category": "Hobbies",
     "intro": "Coffee humour is a safe gift for coworkers, teachers, nurses on night shifts and anyone who is not fully awake until the first cup. These designs say what coffee drinkers already think every morning, which is exactly why they get worn.",
     "tips": ["Coworker-safe: keep it about coffee itself rather than anything personal, and it works for Secret Santa and office gifts.",
              "Pair it with their usual order or a bag of beans if you want the gift to feel bigger without spending much more.",
              "Mugs exist for some designs too: open the product page to see every available product type before you buy."]},

    {"slug": "retro-vintage-graphic-shirts",
     "title": "Retro & Vintage Graphic Shirt Gifts",
     "desc": "Retro and vintage graphic t-shirts and hoodies with old-school style. Gift-ready designs from Tshirt Hub, secure checkout on ViralStyle.",
     "keywords": ["retro", "vintage"],
     "category": "Interests",
     "intro": "Retro and vintage graphics work as gifts because the style does the talking: faded ink, old-school lettering and throwback artwork suit almost anyone, whatever their age. These designs lean into that worn-in look on purpose, so they pair easily with jeans and everyday outfits.",
     "tips": ["Vintage-style prints are meant to look slightly faded; that distressed finish is part of the design, not a printing fault.",
              "Match the era to the person: 80s arcade and varsity styles read playful, while vintage typography reads more classic.",
              "A hoodie version makes a strong gift for cooler months; open the design to see every product type it comes in."]},
    {"slug": "funny-gamer-gift-shirts",
     "title": "Funny Gamer Gift Shirts",
     "desc": "Funny gamer t-shirts and hoodies for video game and arcade fans. Gift-ready designs from Tshirt Hub, secure checkout on ViralStyle.",
     "keywords": ["gamer", "gaming", "arcade", "pixel"],
     "category": "Entertainment",
     "intro": "Gamers wear their hobby proudly, and a funny gaming shirt is an easy win for birthdays and holidays. These designs nod to arcade classics, pixel art and the phrases every player recognises, without needing to know which exact game they are playing this month.",
     "tips": ["Retro arcade and pixel-art designs suit older gamers; bold gamer slogans suit younger players and streamers.",
              "Check the wording: inside jokes land best when they match the games they actually play.",
              "Hoodies are the classic gaming uniform for long sessions and cold rooms."]},
    {"slug": "funny-mom-gift-shirts",
     "title": "Funny Mom Gift Shirts",
     "desc": "Funny mom t-shirts and hoodies for Mother's Day, birthdays and family photos. Gift-ready designs from Tshirt Hub, secure checkout on ViralStyle.",
     "keywords": ["mom", "mama", "mother"],
     "category": "Family & Relationships",
     "intro": "A funny mom shirt says the quiet part out loud: the rules, the wooden spoon, the final season of school runs. These designs make warm, funny gifts for Mother's Day, birthdays and family photos, and they get worn long after the occasion.",
     "tips": ["Pick the joke that sounds like her: strict-mom humour, proud-mom designs and grandma-adjacent jokes each suit a different mother.",
              "Order early for Mother's Day: designs are printed to order and US delivery typically takes 7-14 days after printing.",
              "Matching family designs photograph well if you are buying for a reunion or holiday picture."]},
    {"slug": "funny-dad-gift-shirts",
     "title": "Funny Dad Gift Shirts",
     "desc": "Funny dad t-shirts and hoodies for Father's Day and birthdays. Gift-ready designs from Tshirt Hub, secure checkout on ViralStyle.",
     "keywords": ["dad", "father"],
     "category": "Family & Relationships",
     "intro": "Dad humour is its own genre, and a funny dad shirt is the safest Father's Day and birthday gift there is. These designs cover proud dads, girl dads, skeleton-dad jokes and the classic dad moves everyone recognises.",
     "tips": ["Match the joke to his style: proud and sentimental, dry and sarcastic, or full dad-joke energy.",
              "Order early for Father's Day: printed to order, with US delivery typically 7-14 days after printing.",
              "When unsure on size, a hoodie in his usual size is more forgiving than a fitted tee."]},
    {"slug": "funny-work-and-teacher-gift-shirts",
     "title": "Funny Work & Teacher Gift Shirts",
     "desc": "Funny work, office and teacher t-shirts and hoodies for coworkers and educators. Gift-ready designs from Tshirt Hub, secure checkout on ViralStyle.",
     "keywords": ["teacher", "teaching", "office", "work", "job"],
     "category": "Occupations",
     "intro": "Work humour is the gift coworkers actually wear: meeting jokes, office truths and teacher designs that say what the staff room is thinking. These shirts work for Secret Santa, teacher appreciation, retirements and anyone surviving another work week.",
     "tips": ["Keep coworker gifts about the job itself, not the person, so the joke stays friendly in the office.",
              "Teacher designs make easy appreciation and end-of-school-year gifts; check the wording fits their classroom.",
              "For retirements, pair the shirt with a card from the whole team for a bigger effect."]},
    {"slug": "music-lover-gift-shirts",
     "title": "Music Lover Gift Shirts",
     "desc": "Music lover t-shirts and hoodies: rock, band and retro music graphics. Gift-ready designs from Tshirt Hub, secure checkout on ViralStyle.",
     "keywords": ["music", "rock", "band", "guitar"],
     "category": "Entertainment",
     "intro": "Music fans collect shirts the way they collect songs. These rock, band and retro music graphics suit concert-goers, marching-band families and anyone whose personality is at least partly a playlist.",
     "tips": ["Vintage rock graphics suit classic-rock fans; marching-band designs are made for band parents and students.",
              "A hoodie version works for outdoor concerts and evening gigs.",
              "Open the design to see every product type and colour before you buy."]},
    {"slug": "funny-sarcastic-quote-shirts",
     "title": "Funny Sarcastic Quote Shirts",
     "desc": "Funny sarcastic quote t-shirts and hoodies that say it so you do not have to. Gift-ready designs from Tshirt Hub, secure checkout on ViralStyle.",
     "keywords": ["sarcastic", "sarcasm"],
     "category": "Funny & Quotes",
     "intro": "Sarcasm is a love language, and a sarcastic quote shirt does the talking before you even open your mouth. These designs suit coworkers, siblings and friends whose humour runs dry, and they make easy gifts because the joke is the whole point.",
     "tips": ["Match the tone to the person: dry one-liners for quiet sarcasm, bold typography for people who say it out loud.",
              "For coworkers, keep the joke about life in general rather than about the boss.",
              "A hoodie version works well for anyone who lives in layers all winter."]},
    {"slug": "funny-skeleton-graphic-shirts",
     "title": "Funny Skeleton Graphic Shirts",
     "desc": "Funny skeleton graphic t-shirts and hoodies: dancing skeletons, dark humour and vintage bone art. Gift-ready designs from Tshirt Hub, checkout on ViralStyle.",
     "keywords": ["skeleton", "skull"],
     "category": "Entertainment",
     "intro": "Skeleton graphics are funny because they are honest: dancing bones, tired bones and bones that have seen things. These designs suit Halloween, dark-humour fans and anyone whose style leans vintage, gothic or just a little bit spooky all year round.",
     "tips": ["Dancing and cartoon skeletons read playful; detailed vintage bone art reads more gothic.",
              "Dark humour lands best when you know the person's taste — when in doubt, pick the sillier design.",
              "Order early for Halloween: designs are printed to order and US delivery typically takes 7-14 days after printing."]},
    {"slug": "funny-cat-lover-gift-shirts",
     "title": "Funny Cat Lover Gift Shirts",
     "desc": "Funny cat lover t-shirts and hoodies for people ruled by their cat. Gift-ready designs from Tshirt Hub, secure checkout on ViralStyle.",
     "keywords": ["cat", "kitten"],
     "category": "Animals",
     "intro": "Cat people do not own cats; they serve them. These funny cat shirts capture the stare, the attitude and the total devotion of living with a tiny furry landlord, which makes them easy, personal gifts for any cat lover.",
     "tips": ["Match the cat's personality: judgemental, chaotic, cuddly or all three before breakfast.",
              "Retro and cartoon cat art suits most ages; quote designs suit owners with a sense of humour about being staff.",
              "A hoodie is the classic cat-owner uniform — warm, and already covered in fur anyway."]},
]
GUIDE_BLOCKED = ("fuck", "shit", "bitch", "damn", "hell", "ass ", "sexy", "drunk", "beer", "weed", "dong", "kill", "fight")
def guide_picks(guide, products, cats, limit=8):
    import re as _re
    def clean(p):
        t = p["title"].lower()
        return not any(b in t for b in GUIDE_BLOCKED)
    picks, seen = [], set()
    for p in products:
        t = p["title"].lower()
        if clean(p) and any(_re.search(r"\b" + _re.escape(k) + r"\b", t) for k in guide["keywords"]):
            key = t[:40]
            if key not in seen:
                seen.add(key); picks.append(p)
        if len(picks) >= limit:
            return picks
    for p in cats.get(guide["category"], []) if len(picks) < 4 else []:
        if clean(p) and p not in picks and p["title"].lower()[:40] not in seen:
            seen.add(p["title"].lower()[:40]); picks.append(p)
        if len(picks) >= 4:
            break
    return picks


def listing_pages(base_path, title, desc, products, intro, categories=None, types=None, catalog=None, image_type="", sitemap_urls=None):
    urls, total = [], max(1, math.ceil(len(products) / PAGE_SIZE))
    for page in range(1, total + 1):
        chunk = products[(page - 1) * PAGE_SIZE: page * PAGE_SIZE]
        path = base_path if page == 1 else f"{base_path}page/{page}/"
        toolbar = ""
        if base_path == "/shop/" and page == 1:
            toolbar = catalog_toolbar(products, categories, types, catalog, total)
        count_line = ""
        load_more = '<div class="load-more" id="load-more" hidden><button class="btn" type="button">Load more designs</button></div>' if base_path == "/shop/" and page == 1 else ""
        body = f"""<div class="wrap"><section><h1>{esc(title)}</h1><p class="muted prose">{esc(intro)}</p>{toolbar}{count_line}
<div class="grid" id="grid" data-catalog-src="/assets/catalog.json?v={CATALOG_V}">{''.join(card(p, eager=i<4, image_type=image_type, priority=i==0) for i,p in enumerate(chunk))}</div>{load_more}{pagination(base_path, page, total)}</section></div>"""
        page_title = title if page == 1 else f"{title} – Page {page}"
        page_desc = desc if page == 1 else f"{desc} Page {page} of {total}."
        schema = None
        if page == 1:
            schema = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": page_title,
                      "description": page_desc, "url": BASE + path,
                      "isPartOf": {"@type": "WebSite", "name": BRAND, "url": BASE + "/"},
                      "mainEntity": {"@type": "ItemList", "numberOfItems": len(products),
                                     "itemListElement": [{"@type": "ListItem", "position": i + 1,
                                                          "url": BASE + p["path"], "name": p["title"]}
                                                         for i, p in enumerate(chunk)]}},
                      {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                          {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"},
                          {"@type": "ListItem", "position": 2, "name": title, "item": BASE + base_path}]}]
        extra = ""
        if page > 1:
            prev = base_path if page == 2 else f"{base_path}page/{page - 1}/"
            extra += f'<link rel="prev" href="{esc(BASE + prev)}">'
        if page < total:
            extra += f'<link rel="next" href="{esc(BASE + base_path + "page/" + str(page + 1) + "/")}">'
        thin = len(products) < 8 and base_path != "/shop/"
        write_page(path, layout(f"{page_title} | {BRAND}", page_desc, path, body, schema, "",
                                robots="noindex,follow" if thin else "index,follow,max-image-preview:large,max-snippet:-1,max-video-preview:-1",
                                extra_head=extra))
        if page == 1 and not thin:
            urls.append(path)
    return urls

def main():
    exclusions = load_json("data/exclusions.json", {})
    catalog = load_json("data/products.json", {"products": []})
    products, _removed = clean_products(catalog.get("products", []), exclusions)
    products = sort_newest_first(products)  # newest synced/pinned first
    taken = set()
    for p in products:
        p["slug"] = product_slug(p, taken)
        p["path"] = f"/products/{p['slug']}/"
        p["categories"] = categorize(p)
        p["product_types"] = product_types(p)
        p["product_type"] = p["product_types"][0]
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
    if (ROOT / "assets/favicon.ico").exists():
        shutil.copy2(ROOT / "assets/favicon.ico", DIST / "favicon.ico")
    catalog_json = json.dumps(
        [{**{k: x.get(k) for k in ("url", "image", "price", "path", "categories", "product_type", "product_types", "status", "images")},
          "title": display_title(x)} for x in products],
        ensure_ascii=False)
    (DIST / "assets/catalog.json").write_text(catalog_json, encoding="utf-8")
    globals()["CATALOG_V"] = hashlib.sha256(catalog_json.encode()).hexdigest()[:10]
    urls = []
    cats = {}
    for p in products:
        for c in p["categories"]:
            cats.setdefault(c, []).append(p)
    types = {}
    for p in products:
        for typ in p["product_types"]:
            types.setdefault(typ, []).append(p)
    ordered_types = [(t, types[t]) for t in PRODUCT_TYPE_ORDER if t in types]
    guides = [(g, guide_picks(g, products, cats)) for g in GIFT_GUIDES]
    guides = [(g, picks) for g, picks in guides if len(picks) >= 4]
    guide_of = {}
    for g, picks in guides:
        for x in picks:
            guide_of.setdefault(id(x), g)
    chips = "".join(f'<a class="chip" href="/categories/{slugify(c)}/">{esc(c)}</a>'
                    for c, v in sorted(cats.items(), key=lambda kv: -len(kv[1])))
    type_chips = "".join(f'<a class="chip" href="/types/{slugify(t)}/">{esc(t)}</a>'
                         for t, v in ordered_types)
    ranked = sorted([p for p in products if real_image(p)],
                    key=lambda p: (0 if "front" in p["image"] else 1, 0 if p.get("price") else 1))
    with_images, seen_titles = [], set()
    for p in ranked:  # diverse hero/featured picks: no near-duplicate titles
        key = p["title"].strip().lower()[:42]
        if key in seen_titles:
            continue
        seen_titles.add(key)
        with_images.append(p)
    featured = with_images[:8]
    trending = with_images[8:16] or featured
    shown = {id(x) for x in featured + trending}
    latest = [x for x in products if id(x) not in shown][:8] or products[:8]
    hero_imgs = with_images[:4]
    splash_imgs = with_images[:3]
    def cat_tiles(limit=None):
        tiles = ""
        ranked = sorted(cats.items(), key=lambda kv: -len(kv[1]))
        for c, items in (ranked[:limit] if limit else ranked):
            img = next((x["image"] for x in items if x.get("image")), "")
            tiles += (f'<a class="cat-tile" href="/categories/{slugify(c)}/">'
                      + (f'<img loading="lazy" decoding="async" width="600" height="450" src="{esc(img)}" alt="{esc(c)} t-shirt designs">' if img else "")
                      + f'<span>{esc(c)}</span></a>')
        return tiles
    def type_tiles(limit=None):
        tiles = ""
        for t, items in (ordered_types[:limit] if limit else ordered_types):
            img = next(((x.get("images") or {}).get(t) for x in items if (x.get("images") or {}).get(t)),
                       next((x["image"] for x in items if x.get("image")), ""))
            tiles += (f'<a class="cat-tile" href="/types/{slugify(t)}/">'
                      + (f'<img loading="lazy" decoding="async" width="600" height="450" src="{esc(img)}" alt="{esc(t)} designs">' if img else "")
                      + f'<span>{esc(t)}</span></a>')
        return tiles
    home_schema = {"@context": "https://schema.org", "@graph": [
        {"@type": "Organization", "@id": BASE + "/#organization", "name": BRAND, "alternateName": ALT_NAMES, "url": BASE + "/",
         "logo": {"@type": "ImageObject", "url": BASE + "/assets/icon-512.png", "width": 512, "height": 512}, "image": BASE + "/assets/og-image.jpg",
         "description": "Tshirt Hub is an online storefront for funny, viral and quote graphic t-shirts, hoodies, sweatshirts, mugs and gifts, printed to order by ViralStyle.",
         "sameAs": [PIN_PROFILE, "https://www.threads.com/@pod.creator.hub", "https://www.instagram.com/pod.creator.hub212/"] + ([CFG["viralstyle_store_url"]] if CFG.get("viralstyle_store_url") else [])},
        {"@type": "WebSite", "@id": BASE + "/#website", "name": BRAND, "alternateName": ALT_NAMES, "url": BASE + "/",
         "description": "Shop funny graphic t-shirts, hoodies and unique gifts at Tshirt Hub. New designs are added hourly.",
         "inLanguage": "en", "publisher": {"@id": BASE + "/#organization"}},
        {"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": "Where can I buy these t-shirts?",
             "acceptedAnswer": {"@type": "Answer", "text": "Each design links to its ViralStyle product page, where you choose size and color and pay securely. Printing and shipping are handled by ViralStyle."}},
            {"@type": "Question", "name": "Are the designs available as hoodies?",
             "acceptedAnswer": {"@type": "Answer", "text": "Many designs are also available as hoodies, sweatshirts, long-sleeve tees and mugs. Use the product-type filter to see only hoodies or only t-shirts."}},
            {"@type": "Question", "name": "How often are new designs added?",
             "acceptedAnswer": {"@type": "Answer", "text": "The catalog syncs hourly with new designs, and the newest designs are shown first."}}]}]}
    home = f"""<div class="wrap">
<section id="all-designs" style="padding-top:28px"><span class="kicker">Updated hourly</span>
<h1 style="margin:8px 0 6px">Tshirt Hub — Funny &amp; Viral Graphic T-Shirts</h1>
<p class="muted prose" style="margin:0">Welcome to Tshirt Hub, where all designs live in one place: unique funny t-shirts, quote tees, streetwear graphics, hoodies, sweatshirts, mugs and more. Choose a product type and a design theme — the designs below update instantly. Buy securely on ViralStyle.</p>
{catalog_toolbar(products, sorted(c for c, v in cats.items() if len(v) >= 5), [t for t, _ in ordered_types], products, max(1, math.ceil(len(products) / PAGE_SIZE)))}
<div class="grid" id="grid" data-catalog-src="/assets/catalog.json?v={CATALOG_V}">{''.join(card(p, eager=i<4, priority=i==0) for i,p in enumerate(products[:PAGE_SIZE]))}</div>
<div class="load-more" id="load-more" hidden><button class="btn" type="button">Load more designs</button></div>
</section>
<section id="recently-viewed" style="padding-top:8px" hidden><div class="section-head"><h2>Recently viewed</h2><a href="/favorites/">My favorites \u2192</a></div><div class="grid"></div></section>
<section style="padding-top:8px"><div class="game-banner"><div><h2>🎮 Find My Shirt</h2><p class="muted">Answer 4 fun taps and we match you with designs from the store. No signup — just play.</p></div><a class="btn" href="/find-my-shirt/">▶ Play now</a></div></section>
<section style="padding-top:8px"><div class="section-head"><h2>Gift guides</h2><a href="/gift-guides/">All gift guides →</a></div>
<p class="muted prose">Not sure what to buy? Start with a person, not a product: our gift guides collect real designs for pet lovers, moms, dads, gamers, music fans and more.</p>
<div class="chips">{''.join(f'<a class="chip" href="/gift-guides/{g["slug"]}/">{esc(g["title"])}</a>' for g, _ in guides)}</div></section>
<section style="padding-top:8px"><h2>Shop graphic tees by product &amp; theme</h2>
<p class="muted prose">Looking for a funny gift tee, a bold quote shirt, a retro graphic or a streetwear design? Start with a product type, then narrow by theme. New designs are added hourly and every design checks out securely on ViralStyle, where you choose size and colour.</p>
<div class="chips">{type_chips}</div><div class="chips">{chips}</div></section>
<section style="padding-top:8px"><h2>Funny t-shirts, quote tees &amp; unique gifts</h2>
<p class="muted prose">Tshirt Hub collects funny graphic t-shirts, viral quote tees, retro designs, streetwear graphics, hoodies, sweatshirts and mugs in one place. Every design is printed to order by ViralStyle: pick a shirt, hoodie or mug, choose your size and color, and check out securely there. New t-shirt designs are added hourly, so the newest pins always appear first above.</p>
<h3>Where can I buy these t-shirts?</h3><p class="muted prose">Each design links to its ViralStyle product page, where you choose size and colour and pay securely. Printing and shipping are handled by ViralStyle.</p>
<h3>Are the designs available as hoodies?</h3><p class="muted prose">Many designs are also available as hoodies, sweatshirts, long-sleeve tees and mugs. Use the product-type filter above to see only hoodies or only t-shirts.</p>
<h3>How often are new designs added?</h3><p class="muted prose">The catalog syncs hourly with new designs, and the newest designs are shown first on this page.</p></section>
<section style="padding-top:8px"><h2>Why shop at Tshirt Hub?</h2>
<p class="muted prose">Tshirt Hub (also searched as T-shirts Hub or Tshirts Hub) is one organized storefront for funny graphic t-shirts, hoodies, sweatshirts, long sleeve tees and mugs. Instead of hunting across hundreds of separate campaign pages, you browse every design in one place, filter by product type and design theme, save favorites, and play <a href="/find-my-shirt/" style="color:var(--accent);font-weight:800">Find My Shirt</a> when you cannot decide. Buying for someone else? Start with our <a href="/gift-guides/" style="color:var(--accent);font-weight:800">gift guides</a> for pet lovers, moms, dads, gamers and more.</p>
<p class="muted prose">Checkout is handled by ViralStyle, the seller and shipper: you choose size and colour there, the final USD price is confirmed before payment, and US delivery typically takes 7–14 days after printing. See the <a href="/size-guide/" style="color:var(--accent);font-weight:800">size guide</a> and <a href="/shipping-returns/" style="color:var(--accent);font-weight:800">shipping &amp; returns</a> pages for honest details before you order.</p></section></div>"""
    urls.append(write_page("/", layout(f"{BRAND} | Funny Graphic T-Shirts, Hoodies & Gifts",
                                       f"Shop unique funny t-shirts, viral quote tees, streetwear graphics, hoodies and mugs at {BRAND}. New designs added regularly, secure checkout on ViralStyle.",
                                       "/", home, home_schema, "", splash_images=splash_imgs)))
    urls += listing_pages("/shop/", "Graphic T-Shirts, Hoodies & Unique Gifts",
                          f"Browse funny graphic t-shirts, hoodies, sweatshirts and unique gift designs at {BRAND}. Filter by product and theme, buy securely on ViralStyle.",
                          products, "Every design in the store: funny tees, quote shirts, retro and streetwear graphics. Filter by product type or design theme, then buy securely on ViralStyle.",
                          sorted(c for c, v in cats.items() if len(v) >= 5), [t for t, _ in ordered_types], products)
    cat_body = f"""<div class="wrap"><section><h1>Product Types &amp; Categories</h1><p class="muted prose">Shop by the actual product — hoodies, mugs, caps and more where available — or by design theme.</p>
<h2>Shop by product type</h2><div class="cat-grid">{type_tiles()}</div></section>
<section style="padding-top:8px"><h2>Shop by category</h2><div class="cat-grid">{cat_tiles()}</div></section>
<section style="padding-top:8px"><h2>Gift guides</h2><p class="muted prose">Buying for someone else? Start with a person: our gift guides collect real designs with honest buying tips.</p><div class="chips">{''.join(f'<a class="chip" href="/gift-guides/{g["slug"]}/">{esc(g["title"])}</a>' for g, _ in guides)}</div></section></div>"""
    cat_schema = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": "T-Shirt Categories & Product Types",
                   "description": f"Browse {BRAND} graphic t-shirt categories and product types.", "url": BASE + "/categories/"},
                  {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                      {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"},
                      {"@type": "ListItem", "position": 2, "name": "Categories", "item": BASE + "/categories/"}]}]
    urls.append(write_page("/categories/", layout(f"T-Shirt Categories & Product Types | {BRAND}",
                                                  f"Browse {BRAND} product types and categories, from t-shirts and hoodies to mugs and caps where available.",
                                                  "/categories/", cat_body, cat_schema)))
    for cat, items in sorted(cats.items()):
        urls += listing_pages(f"/categories/{slugify(cat)}/", f"{cat} T-Shirts",
                              f"Shop {cat.lower()} graphic t-shirts and hoodies at {BRAND}. Unique prints, secure checkout on ViralStyle.",
                              items, CATEGORY_INTROS.get(cat, f"Browse {cat.lower()} t-shirt and hoodie designs — funny, bold and gift-ready graphics, updated hourly."))
    TYPE_INTROS = {
        "T-Shirts": "The classic graphic tee, done properly: funny quote shirts, viral designs, retro artwork and streetwear graphics, refreshed hourly. Every design is printed to order, so pick the joke, the art or the statement that sounds like you.",
        "Hoodies": "Graphic hoodies for cold rooms, late nights and long gaming sessions. Funny, retro and statement designs printed to order — the hoodie version of a favourite tee is often the one that gets worn most.",
        "Long Sleeve": "Long sleeve graphic tees for in-between weather: the same funny, viral and retro designs with extra coverage. A smart gift when a short-sleeve tee feels too light and a hoodie feels too much.",
        "Sweatshirts": "Graphic sweatshirts with funny quotes, retro art and bold statements. Cozy without the hood, printed to order and easy to gift for birthdays, holidays and coworker exchanges.",
        "Tank Tops": "Graphic tank tops for summer, the gym and warm-weather humour. Bold designs printed to order — check the size chart on ViralStyle for the fit you like.",
        "Mugs": "Graphic coffee mugs for people who run on caffeine and sarcasm. Every mug design here is currently listed and printed to order by ViralStyle.",
        "Caps & Hats": "Graphic caps and hats with statement designs, printed to order. Open a design to see colours and details on ViralStyle.",
        "Other Products": "More graphic designs in other product types, printed to order. Open any design to see exactly what it is available as on ViralStyle.",
    }
    for typ, items in ordered_types:
        urls += listing_pages(f"/types/{slugify(typ)}/", f"Graphic {typ}",
                              f"Shop graphic {typ.lower()} with funny, viral and quote designs at {BRAND}. Secure checkout on ViralStyle.",
                              items, TYPE_INTROS.get(typ, f"Browse graphic {typ.lower()}: funny, viral, retro and streetwear designs, updated hourly."), image_type=typ)
    from collections import Counter
    title_counts = Counter(p["title"].strip().lower() for p in products)
    for p in products:
        base_title = display_title(p)
        if len(base_title) < 25:
            base_title = f"{base_title} Graphic {p['product_type'][:-1] if p['product_type'].endswith('s') else p['product_type']}"
        p["_seo_title"] = base_title if title_counts[p["title"].strip().lower()] == 1 else f"{base_title} ({p['categories'][0]})"
        if len(p["_seo_title"]) > 44:  # + " | Tshirt Hub" stays <= 60
            p["_seo_title"] = p["_seo_title"][:44].rsplit(" ", 1)[0].rstrip(",;:")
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
    for idx, p in enumerate(products):
        pool = [x for x in cats.get(p["categories"][0], []) if x is not p]
        words = {w for w in re.findall(r"[a-z0-9]+", display_title(p).lower()) if len(w) > 3}
        def rel_score(x):
            xw = {w for w in re.findall(r"[a-z0-9]+", display_title(x).lower()) if len(w) > 3}
            return (len(words & xw) * 3 + len(set(p["product_types"]) & set(x["product_types"]))
                    + (1 if x.get("price") else 0))
        related = sorted(pool, key=lambda x: (-rel_score(x), pool.index(x)))[:4]
        if len(related) < 4:
            related += [x for x in products if x is not p and x not in related][:4 - len(related)]
        image = real_image(p)
        img = f'<img fetchpriority="high" decoding="async" width="900" height="900" src="{esc(image)}" alt="{esc(display_title(p) + " graphic " + p["product_type"].lower() + " design")}">' 
        desc = p["_desc"]
        schema = [{"@context": "https://schema.org", "@type": "Product", "name": display_title(p),
                   "description": desc, "url": BASE + p["path"], "brand": {"@type": "Brand", "name": BRAND},
                   **({"image": p["image"] if p["image"].startswith("http") else BASE + p["image"]} if p.get("image") else {}),
                   "category": p["product_type"], "sku": str(p.get("alt_id") or p["id"]),
                   **({"offers": {"@type": "Offer", "url": p["url"], "priceCurrency": p.get("currency", "USD"),
                                  "price": f"{float(p['price']):.2f}",
                                  "availability": "https://schema.org/InStock" if str(p.get("status") or "ONLINE").upper() == "ONLINE" else "https://schema.org/OutOfStock",
                                  "itemCondition": "https://schema.org/NewCondition", "seller": {"@type": "Organization", "name": "ViralStyle", "url": "https://viralstyle.com"}, "shippingDetails": {"@type": "OfferShippingDetails", "shippingDestination": {"@type": "DefinedRegion", "addressCountry": "US"}, "deliveryTime": {"@type": "ShippingDeliveryTime", "transitTime": {"@type": "QuantitativeValue", "minValue": 7, "maxValue": 14, "unitCode": "DAY"}}}}} if p.get("price") else {})},
                  {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                      {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"},
                      {"@type": "ListItem", "position": 2, "name": p["product_type"],
                       "item": BASE + f"/types/{slugify(p['product_type'])}/"},
                      {"@type": "ListItem", "position": 3, "name": p["categories"][0],
                       "item": BASE + f"/categories/{slugify(p['categories'][0])}/"},
                      {"@type": "ListItem", "position": 4, "name": display_title(p), "item": BASE + p["path"]}]}]
        body_desc_text = body_desc(p)
        body = f"""<div class="wrap"><nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a> › <a href="/types/{slugify(p['product_type'])}/">{esc(p['product_type'])}</a> › <a href="/categories/{slugify(p['categories'][0])}/">{esc(p['categories'][0])}</a> › <span aria-current="page">{esc(display_title(p))}</span></nav>
<div class="product" data-path="{esc(p['path'])}" data-title="{esc(display_title(p))}" data-image="{esc(image)}" data-url="{esc(p['url'])}" data-price="{p.get('price') or ''}" data-category="{esc(p['categories'][0])}" data-type="{esc(p['product_type'])}" data-types="{esc('|'.join(p['product_types']))}" data-status="{esc(p.get('status') or 'ONLINE')}"><div><button type="button" class="zoom-btn" aria-label="Zoom image of {esc(display_title(p))}"><span class="thumb" style="display:flex">{img}</span></button><p class="zoom-hint">Tap the image to zoom</p><dialog id="zoom-dialog" aria-label="Large image of {esc(display_title(p))}"><img width="900" height="900" src="{esc(image)}" alt="{esc(display_title(p))} large view"><p style="text-align:right;margin:12px 0 0"><button type="button" class="btn secondary" id="zoom-close">Close</button></p></dialog></div><div><a class="cat" href="/types/{slugify(p['product_type'])}/">{esc(p['product_type'])}</a> · <a class="cat" href="/categories/{slugify(p['categories'][0])}/">{esc(p['categories'][0])}</a>
<h1>{esc(display_title(p))}</h1>{f'<p><span class="status ended">{esc(p.get("status"))}</span></p>' if str(p.get("status") or "ONLINE").upper() != "ONLINE" else ''}{f'<p class="bigprice">{"From " if len(p["product_types"]) > 1 else ""}{price_text(p)}</p>' if p.get('price') else ''}<p class="muted"><strong>Available as:</strong> {esc(", ".join(p["product_types"]))}</p>
<p class="muted">{esc(body_desc_text)}</p>
<div class="buy-row"><a class="btn" href="{esc(p['url'])}" rel="nofollow sponsored noopener" target="_blank" aria-label="Buy {esc(display_title(p))} on ViralStyle (opens in a new tab)">Buy this design on ViralStyle</a></div>
<div class="product-actions"><button type="button" class="btn secondary fav-btn" style="position:static;width:auto;height:auto;border-radius:999px;padding:12px 20px;font-size:1rem" aria-pressed="false" aria-label="Save {esc(display_title(p))} to favorites" data-path="{esc(p['path'])}" data-title="{esc(display_title(p))}" data-image="{esc(image)}" data-url="{esc(p['url'])}" data-price="{p.get('price') or ''}" data-category="{esc(p['categories'][0])}" data-type="{esc(p['product_type'])}" data-types="{esc('|'.join(p['product_types']))}" data-status="{esc(p.get('status') or 'ONLINE')}">\u2661</button><button type="button" class="btn secondary" id="share-product">Share</button><button type="button" class="btn secondary" id="copy-link">Copy link</button></div>
<p class="muted" id="share-msg" role="status"></p>
<p class="muted"><a href="/size-guide/" style="color:var(--accent);font-weight:800">Size guide</a> \u00b7 <a href="/shipping-returns/" style="color:var(--accent);font-weight:800">Shipping &amp; returns</a> \u00b7 <a href="/favorites/" style="color:var(--accent);font-weight:800">My favorites</a></p>
<div class="sticky-buy"><span class="sb-price">{price_text(p)}</span><a class="btn" href="{esc(p['url'])}" rel="nofollow sponsored noopener" target="_blank" aria-label="Buy {esc(display_title(p))} on ViralStyle (opens in a new tab)">Buy on ViralStyle</a></div>
<ul class="details"><li>Size, colour and final USD price confirmed on ViralStyle before checkout</li>
<li>Secure payment, printing, shipping and buyer support by ViralStyle</li>
<li>Printed to order; US delivery typically 7–14 days after printing — exact estimate on ViralStyle</li>
<li>Returns and order help are handled by ViralStyle, the seller and shipper</li></ul>
{f'<p class="muted">This design is featured in our <a href="/gift-guides/{guide_of[id(p)]["slug"]}/" style="color:var(--accent);font-weight:800">{esc(guide_of[id(p)]["title"])}</a> gift guide.</p>' if id(p) in guide_of else ''}
</div></div>{f'<section><div class="section-head"><h2>You may also like</h2><a href="/categories/{slugify(p["categories"][0])}/">More {esc(p["categories"][0])} →</a></div><div class="grid">{"".join(card(x) for x in related)}</div></section>' if related else ''}</div>"""
        og_src = p.get("image") or ""
        if "back" in og_src:
            front = next((v for v in (p.get("images") or {}).values() if v and "back" not in v), "")
            og_src = front or og_src
        og = og_src if og_src.startswith("http") else (BASE + og_src if og_src else "")
        extra = (f'<meta property="product:price:amount" content="{float(p["price"]):.2f}">'
                 f'<meta property="product:price:currency" content="{esc(p.get("currency", "USD"))}">') if p.get("price") else ""
        urls.append(write_page(p["path"], layout(f"{p['_seo_title']} | {BRAND}", desc, p["path"], body, schema, og,
                                                 og_type="product", extra_head=extra)))

    guide_cards = "".join(
        f'<div class="step"><h3><a href="/gift-guides/{g["slug"]}/">{esc(g["title"])}</a></h3>'
        f'<p class="muted">{esc(g["intro"][:180].rsplit(" ", 1)[0])}…</p>'
        f'<p style="margin-top:14px"><a class="btn secondary" href="/gift-guides/{g["slug"]}/">Read the guide</a></p></div>'
        for g, _ in guides)
    guides_index = f"""<div class="wrap"><section><nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a> › <span aria-current="page">Gift guides</span></nav>
<span class="kicker">{esc(BRAND)} gift guides</span><h1>Gift Guides: Funny Shirts for Every Person</h1>
<p class="muted prose">Buying a graphic tee for someone else is easier when you start with who they are. Each guide below collects real, currently listed designs from the store, explains how to choose between them, and links straight to the exact product pages. Checkout, printing and shipping are handled securely by ViralStyle.</p>
<div class="steps">{guide_cards}</div>
<p class="muted prose" style="margin-top:22px">Still stuck? Play <a href="/find-my-shirt/" style="color:var(--accent);font-weight:800">Find My Shirt</a>, browse <a href="/categories/" style="color:var(--accent);font-weight:800">design categories</a>, or see the newest <a href="/shop/" style="color:var(--accent);font-weight:800">graphic t-shirts and hoodies</a>.</p>
</section></div>"""
    guides_schema = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": f"Gift Guides | {BRAND}",
                      "description": "Gift guides collecting funny graphic t-shirts and hoodies for pet lovers, moms, dads, gamers, music fans, retro style and more.",
                      "url": BASE + "/gift-guides/",
                      "mainEntity": {"@type": "ItemList", "itemListElement": [
                          {"@type": "ListItem", "position": i + 1, "url": BASE + f"/gift-guides/{g['slug']}/", "name": g["title"]}
                          for i, (g, _) in enumerate(guides)]}},
                     {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                         {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"},
                         {"@type": "ListItem", "position": 2, "name": "Gift guides", "item": BASE + "/gift-guides/"}]}]
    urls.append(write_page("/gift-guides/", layout(f"Gift Guides – Funny Shirts for Every Person | {BRAND}",
                                                   "Gift guides from Tshirt Hub: funny graphic t-shirts and hoodies for pet lovers, moms, dads, gamers, music fans and retro style, with honest buying tips.",
                                                   "/gift-guides/", guides_index, guides_schema)))
    for g, picks in guides:
        tips = "".join(f"<li>{esc(t)}</li>" for t in g["tips"])
        other = "".join(f'<a class="chip" href="/gift-guides/{o["slug"]}/">{esc(o["title"])}</a>' for o, _ in guides if o is not g)
        body = f"""<div class="wrap"><section><nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a> › <a href="/gift-guides/">Gift guides</a> › <span aria-current="page">{esc(g["title"])}</span></nav>
<span class="kicker">{esc(BRAND)} gift guide</span><h1>{esc(g["title"])}</h1>
<p class="muted prose">{esc(g["intro"])}</p>
<h2>How to choose</h2><ul class="details prose">{tips}</ul>
<h2>Designs in this guide</h2>
<p class="muted prose">Every design below is currently listed in the store. Open a design to see its available product types, then choose size and colour and check out securely on ViralStyle, where the final USD price is confirmed before payment.</p>
<div class="grid">{''.join(card(x, eager=i < 4, priority=i == 0) for i, x in enumerate(picks))}</div>
<h2>Before you order</h2>
<p class="muted prose">Designs are printed to order by ViralStyle, the seller and shipper. US delivery typically takes 7–14 days after printing, and returns or order help are handled by ViralStyle. If the person is hard to buy for, browse the full <a href="/categories/{slugify(g["category"])}/" style="color:var(--accent);font-weight:800">{esc(g["category"])}</a> category or play <a href="/find-my-shirt/" style="color:var(--accent);font-weight:800">Find My Shirt</a> for more matches.</p>
<h2>More gift guides</h2><div class="chips">{other}</div>
</section></div>"""
        schema = [{"@context": "https://schema.org", "@type": "Article", "headline": g["title"],
                   "description": g["desc"], "url": BASE + f"/gift-guides/{g['slug']}/",
                   "datePublished": CONTENT_UPDATED, "dateModified": CONTENT_UPDATED,
                   "author": {"@type": "Organization", "name": BRAND, "url": BASE + "/"},
                   "publisher": {"@id": BASE + "/#organization"},
                   "image": (picks[0]["image"] if picks and picks[0].get("image", "").startswith("http") else BASE + "/assets/og-image.jpg"),
                   "mainEntityOfPage": BASE + f"/gift-guides/{g['slug']}/",
                   "about": {"@type": "ItemList", "itemListElement": [
                       {"@type": "ListItem", "position": i + 1, "url": BASE + x["path"], "name": display_title(x)}
                       for i, x in enumerate(picks)]}},
                  {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                      {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"},
                      {"@type": "ListItem", "position": 2, "name": "Gift guides", "item": BASE + "/gift-guides/"},
                      {"@type": "ListItem", "position": 3, "name": g["title"], "item": BASE + f"/gift-guides/{g['slug']}/"}]},
                  {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
                      {"@type": "Question", "name": "Where do I buy these designs?",
                       "acceptedAnswer": {"@type": "Answer", "text": "Each design links to its ViralStyle product page, where you choose size and colour and pay securely. ViralStyle handles printing, shipping and buyer support."}},
                      {"@type": "Question", "name": "How long does delivery take?",
                       "acceptedAnswer": {"@type": "Answer", "text": "Designs are printed to order. US delivery typically takes 7-14 days after printing; the exact estimate is shown on ViralStyle before checkout."}}]}]
        og = picks[0]["image"] if picks and picks[0].get("image", "").startswith("http") else ""
        urls.append(write_page(f"/gift-guides/{g['slug']}/",
                               layout(f"{g['title']} | {BRAND}", g["desc"], f"/gift-guides/{g['slug']}/",
                                      body, schema, og, og_type="article")))

    quiz_body = f"""<div class="wrap"><section><div class="quiz">
<span class="kicker">The {esc(BRAND)} game</span>
<h1>🎮 Find My Shirt</h1>
<p class="muted prose">Four quick taps about your mood and style, and we match you with graphic t-shirts, hoodies and gifts from the store. Shuffle for new matches, share your result with friends — no signup, no spam.</p>
<div id="quiz" data-catalog-src="/assets/catalog.json?v={CATALOG_V}">
<div id="quiz-head"><div class="quiz-progress" aria-hidden="true"><i id="quiz-bar"></i></div>
<h2 id="quiz-q" aria-live="polite">Loading…</h2><div class="quiz-opts" id="quiz-opts"></div></div>
<div id="quiz-results" hidden></div></div>
<noscript><p class="note">This game needs JavaScript. Browse <a href="/shop/" style="color:var(--accent);font-weight:800">all designs</a> instead.</p></noscript>
<p class="muted">Every match links to its exact design on ViralStyle, where you choose size and color and check out securely.</p>
</div></section></div>"""
    quiz_schema = {"@context": "https://schema.org", "@type": "WebPage", "name": f"Find My Shirt Game | {BRAND}",
                   "description": f"Play Find My Shirt at {BRAND}: answer 4 fun questions and get matched with funny graphic t-shirts, hoodies and gifts.",
                   "url": BASE + "/find-my-shirt/",
                   "isPartOf": {"@type": "WebSite", "name": BRAND, "alternateName": ALT_NAMES, "url": BASE + "/"}}
    urls.append(write_page("/find-my-shirt/", layout(f"Find My Shirt Game – Match Your Graphic Tee | {BRAND}",
                                                     f"Play the Find My Shirt game at {BRAND}: 4 taps about your mood and style match you with funny graphic t-shirts, hoodies and unique gifts. No signup.",
                                                     "/find-my-shirt/", quiz_body, quiz_schema)))
    about = f"""<div class="wrap"><section><div class="prose"><h1>About {BRAND}</h1>
<p class="muted">{BRAND} collects funny, viral, quote and streetwear graphic tee designs in one organized storefront, updated hourly from the public ViralStyle catalog.</p>
<h2>How buying works</h2><p class="muted">Every Buy button opens the exact design on ViralStyle. There you choose size and color and complete secure checkout. ViralStyle handles payment, printing, shipping and buyer support, and confirms the final USD price before you pay.</p>
<h2>One store, a few spellings</h2><p class="muted">People also search for us as T-shirts Hub or Tshirts Hub — it is the same {BRAND} store. Start with our <a href="/categories/" style="color:var(--accent);font-weight:800">design categories</a> or browse by <a href="/types/t-shirts/" style="color:var(--accent);font-weight:800">graphic t-shirts</a> and <a href="/types/hoodies/" style="color:var(--accent);font-weight:800">hoodies</a>.</p>
<h2>New designs</h2><p class="muted">The catalog syncs automatically every hour, so new and relaunched designs appear here without manual listing work. </p></div>
<div class="steps">
<div class="step"><b>1</b><h3>Pick a design</h3><p class="muted">Browse product types and categories here at {BRAND}.</p></div>
<div class="step"><b>2</b><h3>Choose size &amp; color</h3><p class="muted">The Buy button opens the exact design on ViralStyle.</p></div>
<div class="step"><b>3</b><h3>Secure checkout</h3><p class="muted">ViralStyle handles payment, printing, shipping and buyer support.</p></div>
</div>
<section style="padding-bottom:0"><div class="pin-banner"><div><h2>My Pins</h2><p class="muted">See the latest @TshirtsHub212 pins and jump straight to a design.</p></div>{pin_btn("My Pins")}</div></section>
<p style="margin-top:26px"><a class="btn" href="/shop/">Shop all designs</a></p></section></div>"""
    about_schema = {"@context": "https://schema.org", "@type": "AboutPage", "name": f"About {BRAND}", "url": BASE + "/about/",
                    "mainEntity": {"@type": "Organization", "name": BRAND, "alternateName": ALT_NAMES, "url": BASE + "/",
                                   "sameAs": ["https://www.threads.com/@pod.creator.hub", "https://www.instagram.com/pod.creator.hub212/", PIN_PROFILE]}}
    urls.append(write_page("/about/", layout(f"About {BRAND} – Graphic Tee Store", f"About {BRAND}, the funny and viral graphic t-shirt store, and how buying tees and hoodies through ViralStyle works.", "/about/", about, about_schema)))

    contact = f"""<div class="wrap"><section><div class="prose"><span class="kicker">Custom design requests</span>
<h1>Contact {BRAND}</h1>
<div class="note" style="margin-bottom:22px"><strong>Order help:</strong> orders are printed, shipped and supported by ViralStyle. For delivery, returns or a wrong size, check your ViralStyle order email first, then contact ViralStyle support via <a href="https://viralstyle.com" target="_blank" rel="noopener" style="color:var(--accent);font-weight:800">viralstyle.com</a>. US delivery typically takes 7–14 days after printing.</div>
<p class="muted">Want your own design on a t-shirt, hoodie, cap, mug or another product? Message us on Threads or Instagram and send your artwork. We will check it and let you know the next step.</p>
<p><span class="spec">Transparent PNG</span><span class="spec">1000 × 1000 px</span><span class="spec">High quality</span></p></div>
<div class="contact-grid">
<div class="contact-card"><h2>Threads</h2><p class="muted">Message <strong>@pod.creator.hub</strong> with your design and the product you want it on.</p><a class="btn" href="https://www.threads.com/@pod.creator.hub" target="_blank" rel="noopener">Contact on Threads</a></div>
<div class="contact-card"><h2>Instagram</h2><p class="muted">Message <strong>@pod.creator.hub212</strong> with your design and the product you want it on.</p><a class="btn" href="https://www.instagram.com/pod.creator.hub212/" target="_blank" rel="noopener">Contact on Instagram</a></div>
</div>
<h2>Design rules — please read before sending</h2>
<p class="muted prose">These rules follow ViralStyle print requirements and help your design print cleanly.</p>
<div class="rules">
<div class="rule"><h3>File format</h3><p class="muted">Send a high-quality <strong>PNG, 1000 × 1000 px</strong>, with a transparent background. No screenshots, blurry, stretched or pixelated images.</p></div>
<div class="rule"><h3>Layout</h3><p class="muted">Keep the design centered with safe margins around the edges. Important text or details must not touch the edge of the file.</p></div>
<div class="rule"><h3>Text</h3><p class="muted">Text must be large, readable and spelled exactly as you want it printed. Check spelling before sending.</p></div>
<div class="rule"><h3>Colors</h3><p class="muted">Use colors that contrast with the garment. White artwork will not show on a white shirt, and black artwork will not show on a black shirt.</p></div>
<div class="rule"><h3>Products</h3><p class="muted">Tell us the product you want — t-shirt, hoodie, cap, mug or another item. Some products have a smaller print area, so very detailed designs may need simplifying.</p></div>
<div class="rule"><h3>Copyright</h3><p class="muted">Only send artwork you own or have permission to use. We cannot print copyrighted logos, brands, artwork or celebrity likenesses without the rights to use them.</p></div>
</div>
<p class="note" style="margin-top:22px">Send the PNG file itself, not a photo of a screen. If the file does not meet these rules, we may ask you to fix it before it can be printed.</p>
</section></div>"""
    contact_schema = {"@context": "https://schema.org", "@type": "ContactPage", "name": f"Contact {BRAND}",
                      "url": BASE + "/contact/",
                      "sameAs": ["https://www.threads.com/@pod.creator.hub",
                                 "https://www.instagram.com/pod.creator.hub212/"]}
    urls.append(write_page("/contact/", layout(f"Contact | {BRAND}",
                                               f"Contact {BRAND} on Threads or Instagram to request a custom design on a t-shirt, hoodie, cap or mug.",
                                               "/contact/", contact, contact_schema)))

    size_body = f"""<div class="wrap"><section><nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a> › <span aria-current="page">Size guide</span></nav>
<span class="kicker">{esc(BRAND)} help</span><h1>T-Shirt &amp; Hoodie Size Guide</h1>
<p class="muted prose">Every design at {BRAND} is printed to order by ViralStyle, and exact sizes, fits and measurements differ by product type and style. The size chart on the ViralStyle product page is the one to trust — open any design, choose your product type, and check its chart before you pay.</p>
<h2>How to choose your size</h2>
<ul class="details prose"><li>Measure a shirt or hoodie you already like: lay it flat and note the chest width and body length, then compare with the chart on ViralStyle.</li>
<li>Between two sizes? For a relaxed fit or a gift, most people prefer sizing up — especially for hoodies and sweatshirts worn over other layers.</li>
<li>For a fitted look, choose your usual size and check the chart's chest measurement against your own.</li>
<li>Buying a gift and unsure? A hoodie in their usual size is more forgiving than a fitted tee.</li>
<li>Size, colour and the final USD price are always confirmed on ViralStyle before checkout — nothing is charged here.</li></ul>
<h2>Wrong size after delivery?</h2>
<p class="muted prose">Orders are printed, shipped and supported by ViralStyle, the seller and shipper. For size exchanges, returns or order help, check your ViralStyle order email first, then contact ViralStyle support via <a href="https://viralstyle.com" target="_blank" rel="noopener" style="color:var(--accent);font-weight:800">viralstyle.com</a>. See also <a href="/shipping-returns/" style="color:var(--accent);font-weight:800">shipping &amp; returns</a>.</p>
<p style="margin-top:22px"><a class="btn" href="/shop/">Shop all designs</a></p></section></div>"""
    size_schema = [{"@context": "https://schema.org", "@type": "WebPage", "name": f"Size Guide | {BRAND}",
                    "description": "How to choose t-shirt and hoodie sizes at Tshirt Hub: exact charts are on each ViralStyle product page, with honest tips for gifts and between-size choices.",
                    "url": BASE + "/size-guide/"},
                   {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                       {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"},
                       {"@type": "ListItem", "position": 2, "name": "Size guide", "item": BASE + "/size-guide/"}]}]
    urls.append(write_page("/size-guide/", layout(f"T-Shirt & Hoodie Size Guide | {BRAND}",
                                                  "Tshirt Hub size guide: how to pick t-shirt and hoodie sizes, where to find the exact chart on ViralStyle, and tips for gifts and between-size choices.",
                                                  "/size-guide/", size_body, size_schema)))
    ship_body = f"""<div class="wrap"><section><nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a> › <span aria-current="page">Shipping &amp; returns</span></nav>
<span class="kicker">{esc(BRAND)} help</span><h1>Shipping, Delivery &amp; Returns</h1>
<p class="muted prose">{BRAND} is the storefront; every design is sold, printed, shipped and supported by <strong>ViralStyle</strong>. That keeps checkout secure and means one place handles your payment, printing, delivery and buyer support.</p>
<h2>How ordering works</h2>
<ul class="details prose"><li>Pick a design here and press Buy — the exact design opens on ViralStyle.</li>
<li>Choose product type, size and colour there; the final USD price, including shipping, is confirmed before you pay.</li>
<li>Designs are printed to order, so printing happens after your order, then your item ships.</li></ul>
<h2>Delivery times</h2>
<p class="muted prose">US delivery typically takes <strong>7–14 days after printing</strong>. The exact delivery estimate for your address and product is shown on ViralStyle before checkout, and your ViralStyle order email is the source for tracking and updates. Ordering for a birthday or holiday? Order early to allow for printing plus shipping.</p>
<h2>Returns, wrong size &amp; order help</h2>
<p class="muted prose">Returns, exchanges and order problems are handled by ViralStyle, the seller and shipper. Check your ViralStyle order email first for your order details, then contact ViralStyle support via <a href="https://viralstyle.com" target="_blank" rel="noopener" style="color:var(--accent);font-weight:800">viralstyle.com</a>. Before ordering, see our <a href="/size-guide/" style="color:var(--accent);font-weight:800">size guide</a> to pick the right size first time.</p>
<h2>Questions about a design?</h2>
<p class="muted prose">For custom design requests, message us via the <a href="/contact/" style="color:var(--accent);font-weight:800">contact page</a>. For an order you already placed, ViralStyle support is always the fastest route.</p>
<p style="margin-top:22px"><a class="btn" href="/shop/">Shop all designs</a></p></section></div>"""
    ship_schema = [{"@context": "https://schema.org", "@type": "WebPage", "name": f"Shipping & Returns | {BRAND}",
                    "description": "Shipping, delivery and returns at Tshirt Hub: printed to order by ViralStyle, US delivery typically 7-14 days after printing, returns handled by ViralStyle.",
                    "url": BASE + "/shipping-returns/"},
                   {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                       {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"},
                       {"@type": "ListItem", "position": 2, "name": "Shipping & returns", "item": BASE + "/shipping-returns/"}]},
                   {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
                       {"@type": "Question", "name": "How long does delivery take?",
                        "acceptedAnswer": {"@type": "Answer", "text": "Designs are printed to order by ViralStyle. US delivery typically takes 7-14 days after printing; the exact estimate is shown on ViralStyle before checkout."}},
                       {"@type": "Question", "name": "Who handles returns?",
                        "acceptedAnswer": {"@type": "Answer", "text": "ViralStyle is the seller and shipper and handles returns, exchanges and order support. Check your ViralStyle order email, then contact ViralStyle support."}}]}]
    urls.append(write_page("/shipping-returns/", layout(f"Shipping, Delivery & Returns | {BRAND}",
                                                        "Shipping and returns at Tshirt Hub: designs printed to order by ViralStyle, US delivery typically 7-14 days after printing, returns handled by ViralStyle.",
                                                        "/shipping-returns/", ship_body, ship_schema)))
    fav_body = f"""<div class="wrap"><section><nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a> › <span aria-current="page">My favorites</span></nav>
<span class="kicker">{esc(BRAND)}</span><h1>My Favorite Designs</h1>
<p class="muted prose">Designs you saved with the heart button, kept on this device — no account needed. Tap a heart again to remove a design.</p>
<div class="note" id="favorites-empty" hidden><strong>No favorites yet.</strong><br>Tap the heart on any design to save it here.<p style="margin-top:16px"><a class="btn" href="/shop/">Browse designs</a></p></div>
<div class="grid" id="favorites-grid"></div>
<noscript><p class="note">Favorites need JavaScript. Browse <a href="/shop/" style="color:var(--accent);font-weight:800">all designs</a> instead.</p></noscript>
</section></div>"""
    write_page("/favorites/", layout(f"My Favorite Designs | {BRAND}",
                                     "Your saved favorite graphic t-shirt and hoodie designs at Tshirt Hub, kept on this device with no account needed.",
                                     "/favorites/", fav_body, robots="noindex,follow"))
    not_found = f"""<div class="wrap"><section><h1>Page not found</h1>
<p class="muted prose">That design may have ended or moved. Browse product types or categories instead.</p>
<div class="chips">{type_chips}</div><div class="chips">{chips}</div>
<p style="margin-top:22px"><a class="btn" href="/shop/">Browse all designs</a></p></section></div>"""
    write_page("/404.html", layout(f"Page not found | {BRAND}", "This page could not be found at Tshirt Hub. Browse product types and categories in the current collection instead.",
                                   "/404.html", not_found, robots="noindex,follow", canonical=False, splash=False))
    # Honest lastmod: a page's date changes only when its content does.
    # Products use first_seen; catalog listings use the newest product that
    # entered them; static copy uses CONTENT_UPDATED. Hourly sync touching
    # last_seen must not restamp every URL (Google distrusts that).
    def newest(items):
        return max(((x.get("first_seen") or "")[:10] for x in items), default="") or CONTENT_UPDATED
    catalog_fresh = newest(products)
    lastmod = {p["path"]: ((p.get("first_seen") or catalog_fresh)[:10]) for p in products}
    for u in ("/", "/shop/", "/categories/"):
        lastmod[u] = catalog_fresh
    for cat, items in cats.items():
        lastmod[f"/categories/{slugify(cat)}/"] = newest(items)
    for typ, items in ordered_types:
        lastmod[f"/types/{slugify(typ)}/"] = newest(items)
    for u in ("/about/", "/contact/", "/find-my-shirt/", "/gift-guides/", "/size-guide/", "/shipping-returns/"):
        lastmod[u] = CONTENT_UPDATED
    for g, picks in guides:
        lastmod[f"/gift-guides/{g['slug']}/"] = max(CONTENT_UPDATED, newest(picks))
    sitemap_images = {p["path"]: (p["image"], display_title(p)) for p in products
                      if (p.get("image") or "").startswith("http")}
    for g, picks in guides:
        if picks and (picks[0].get("image") or "").startswith("http"):
            sitemap_images[f"/gift-guides/{g['slug']}/"] = (picks[0]["image"], g["title"])
    for name, content in sitemap_files(urls, lastmod, catalog_fresh, sitemap_images).items():
        (DIST / name).write_text(content, encoding="utf-8")
    # IndexNow (Bing/Yandex): key file + workflow submits the sitemap URL
    # list after deploy so new product pages are discovered fast.
    (DIST / "90a8d160a4355e0f38d43ca75787f947.txt").write_text("90a8d160a4355e0f38d43ca75787f947\n", encoding="utf-8")
    (DIST / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    (DIST / "manifest.webmanifest").write_text(json.dumps(
        {"name": BRAND, "short_name": "Tshirt Hub", "id": "/", "scope": "/", "lang": "en",
         "description": CFG.get("tagline", "Funny, viral and quote graphic tees"),
         "categories": ["shopping", "fashion"], "start_url": "/", "display": "standalone",
         "background_color": "#0f1115", "theme_color": "#0f1115",
         "icons": [{"src": "/assets/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any maskable"}, {"src": "/assets/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}, {"src": "/assets/favicon.svg", "sizes": "any", "type": "image/svg+xml"}]}, indent=2), encoding="utf-8")
    print(f"products={len(products)} types={len(ordered_types)} categories={len(cats)} pages={len(urls)} dist={DIST}")

if __name__ == "__main__":
    main()
