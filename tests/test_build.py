"""Unit tests for build.py rendering helpers (no catalog/dist mutation)."""
import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
spec = importlib.util.spec_from_file_location("store_build", ROOT / "scripts" / "build.py")
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)

PRODUCT = {
    "title": 'Funny "Cat" <Tee> & Friends',
    "url": "https://viralstyle.com/c/AbC123",
    "image": "https://assets.viralstyle.com/example/front.png",
    "price": 21.99,
    "path": "/products/funny-cat-tee/",
    "categories": ["Animals"],
    "product_type": "Hoodies",
    "description": "",
}


class ConfigTest(unittest.TestCase):
    def test_base_and_pinterest_urls(self):
        self.assertEqual(build.BASE, "https://tshirtshub.github.io")
        self.assertEqual(build.PIN_URL, "https://www.pinterest.com/TshirtsHub212/_created/")

    def test_pin_btn_created_tab_new_tab(self):
        html = build.pin_btn("My Pins")
        self.assertIn("https://www.pinterest.com/TshirtsHub212/_created/", html)
        self.assertIn('target="_blank"', html)
        self.assertIn('rel="noopener"', html)
        self.assertIn("My Pins", html)


class RenderTest(unittest.TestCase):
    def test_card_escapes_and_buy_link(self):
        html = build.card(PRODUCT)
        self.assertNotIn("<Tee>", html)
        self.assertIn("&lt;Tee&gt;", html)
        self.assertIn('href="https://viralstyle.com/c/AbC123"', html)
        self.assertIn('rel="nofollow sponsored noopener"', html)
        self.assertIn("$21.99", html)
        self.assertIn("Animals · Hoodies", html)
        self.assertIn('loading="lazy"', html)
        self.assertIn('width="600" height="600"', html)

    def test_card_without_price_keeps_alignment_hooks(self):
        html = build.card({**PRODUCT, "price": None})
        self.assertIn('<span class="price" aria-hidden="true"></span>', html)

    def test_price_and_meta_desc(self):
        self.assertEqual(build.price_text(PRODUCT), "$21.99")
        self.assertEqual(build.price_text({"price": None}), "")
        desc = build.meta_desc(PRODUCT)
        self.assertIn("ViralStyle", desc)
        self.assertLessEqual(len(desc), 170)

    def test_layout_canonical_og_and_current_nav(self):
        html = build.layout("Shop | T-shirts Hub", "Browse designs.", "/shop/", "<h1>Shop</h1>")
        self.assertIn('<link rel="canonical" href="https://tshirtshub.github.io/shop/">', html)
        self.assertIn('property="og:url" content="https://tshirtshub.github.io/shop/"', html)
        self.assertIn('<a href="/shop/" aria-current="page">Shop</a>', html)
        self.assertIn("My Pins", html)  # footer
        self.assertNotIn("every 24 hours", html)

    def test_homepage_google_site_verification_meta(self):
        html = build.layout("T-shirts Hub", "Browse designs.", "/", "<h1>Home</h1>")
        self.assertIn('<meta name="google-site-verification" content="q_SFIfp62-L9HQzFBlmZscmMb-O5lP3gYyWcNALelv0" />',
                      html.split("</head>", 1)[0])
        shop = build.layout("Shop", "Browse designs.", "/shop/", "<h1>Shop</h1>")
        self.assertNotIn("google-site-verification", shop)

    def test_brand_alt_names_and_og_site_name(self):
        self.assertIn("tshirtshub.github.io", build.ALT_NAMES)
        html = build.layout("Tshirt Hub", "Browse.", "/shop/", "<h1>Shop</h1>")
        self.assertIn('property="og:site_name" content="Tshirt Hub"', html)
        self.assertNotIn("p:domain_verify", html)  # empty claim code emits nothing

    def test_ga4_snippet_all_pages_and_buy_click(self):
        self.assertEqual(build.GA4_MEASUREMENT_ID, "G-M3GRN91VV4")
        for path in ("/", "/shop/"):
            html = build.layout("Tshirt Hub", "Browse.", path, "<h1>Home</h1>")
            head = html.split("</head>", 1)[0]
            self.assertIn("googletagmanager.com/gtag/js?id=G-M3GRN91VV4", head)
            self.assertIn("gtag('config','G-M3GRN91VV4')", head)
        self.assertIn("buy_click", build.JS)
        self.assertIn("viralstyle.com", build.JS)

    def test_eager_card_and_contact_nav(self):
        self.assertIn('loading="eager"', build.card(PRODUCT, eager=True))
        html = build.layout("Contact | T-shirts Hub", "Contact.", "/contact/", "<h1>Contact</h1>")
        self.assertIn('<a href="/contact/" aria-current="page">Contact</a>', html)

    def test_sitemap_alternates_same_urls(self):
        import xml.etree.ElementTree as ET
        files = build.sitemap_files(["/", "/products/a-b/"], {"/products/a-b/": "2026-12-15"}, "2026-12-15")
        self.assertEqual(set(files), {"sitemap.xml", "sitemap-pages.xml", "sitemap-products.xml", "sitemap-images.xml", "sitemap.txt", "feed.xml"})
        ET.fromstring(files["sitemap.xml"])
        ET.fromstring(files["sitemap-pages.xml"])
        ET.fromstring(files["sitemap-products.xml"])
        self.assertIn("<sitemapindex", files["sitemap.xml"])
        self.assertIn("sitemap-products.xml", files["sitemap.xml"])
        ET.fromstring(files["feed.xml"])
        self.assertEqual(files["sitemap.txt"].splitlines(),
                         ["https://tshirtshub.github.io/", "https://tshirtshub.github.io/products/a-b/"])
        self.assertIn("<loc>https://tshirtshub.github.io/products/a-b/</loc>", files["sitemap-products.xml"])
        self.assertIn("<loc>https://tshirtshub.github.io/</loc>", files["sitemap-pages.xml"])
        self.assertIn('<link href="https://tshirtshub.github.io/products/a-b/" rel="alternate"/>', files["feed.xml"])

    def test_layout_404_has_no_canonical(self):
        html = build.layout("Not found", "Missing.", "/404.html", "<h1>404</h1>",
                            robots="noindex,follow", canonical=False)
        self.assertNotIn('rel="canonical"', html)
        self.assertIn("noindex", html)

    def test_pagination_current_page(self):
        html = build.pagination("/shop/", 2, 4)
        self.assertIn('id="pagination"', html)
        self.assertIn('href="/shop/" aria-label="Page 1"', html)
        self.assertIn('class="current" aria-current="page" href="/shop/page/2/"', html)
        self.assertEqual(build.pagination("/shop/", 1, 1), "")

    def test_css_mobile_nav_and_card_consistency_hooks(self):
        for needle in ("@media(max-width:640px)", ".nav nav{order:3",
                       "text-overflow:ellipsis", ".card .buy{margin-top:auto",
                       ".pagination[hidden]{display:none}", "prefers-reduced-motion", "background.jpg", ".dd-menu", "border:1px solid var(--line);border-radius:999px"):
            self.assertIn(needle, build.CSS)

    def test_js_splash_trap_and_filters_no_search(self):
        for needle in ("showSplash", "Escape", "'Tab'", "originalGrid",
                       "catalog.json", "ensureCatalog", "filterDropdowns", "dd-menu"):
            self.assertIn(needle, build.JS)
        for bad in ("search-index.json", "#search", "SearchAction"):
            self.assertNotIn(bad, build.JS)
        self.assertNotIn("hero-search", build.CSS)


if __name__ == "__main__":
    unittest.main()


class RedesignTest(unittest.TestCase):
    def test_splash_once_per_session_no_home_nav(self):
        self.assertIn("showSplash()", build.JS)
        self.assertIn("pageshow", build.JS)
        self.assertIn("sessionStorage", build.JS)
        self.assertIn("th-splash-seen", build.JS)
        # splash flag is session-only; localStorage is only favorites/recent
        self.assertIn("th-favorites", build.JS)
        self.assertIn("th-recent", build.JS)
        html = build.layout("T", "D", "/", "<h1>x</h1>")
        self.assertIn('id="splash"', html)
        self.assertIn("Enter Shop", html)
        contact = build.layout("T", "D", "/contact/", "<h1>x</h1>")
        self.assertIn('id="splash"', contact)
        self.assertLess(contact.find('id="splash"'), contact.find("<header>"))
        self.assertNotIn(">Home</a>", contact)
        nav = contact.split('<nav aria-label="Main">')[1].split("</nav>")[0]
        self.assertLess(nav.find(">Shop</a>"), nav.find(">Categories</a>"))
        self.assertLess(nav.find(">Categories</a>"), nav.find(">Contact</a>"))
        self.assertLess(nav.find(">Contact</a>"), nav.find(">About</a>"))
        self.assertIn("/assets/app.js?v=", html)
        self.assertIn("/assets/style.css?v=", html)

    def test_no_placeholder_cards_and_type_filter(self):
        self.assertNotIn("no-image", build.CSS)
        self.assertNotIn("no-image", build.JS)
        self.assertIn(".includes(typeVal)", build.JS)
        self.assertIn("product_types", build.JS)

    def test_image_error_fallback_js(self):
        self.assertIn("dataset.fallback", build.JS)
        self.assertIn("/assets/og-image.jpg", build.JS)

    def test_default_og_banner_meta(self):
        html = build.layout("Shop | T-shirts Hub", "Browse.", "/shop/", "<h1>Shop</h1>")
        self.assertIn('property="og:image" content="https://tshirtshub.github.io/assets/og-image.jpg"', html)
        self.assertIn('property="og:image:width" content="1200"', html)
        self.assertIn('property="og:image:height" content="630"', html)
        self.assertIn('name="twitter:image:alt"', html)
        self.assertIn('rel="apple-touch-icon"', html)

    def test_catalog_toolbar_full_catalog(self):
        products=[{"title":"A","url":"https://viralstyle.com/c/A1","image":"https://i/a.jpg",
                   "price":21.99,"path":"/products/a/","categories":["Funny & Quotes"],
                   "product_type":"Hoodies","product_types":["Hoodies"],"status":"ONLINE",
                   "images":{"Hoodies":"https://i/h.jpg"}}]
        html=build.catalog_toolbar(products,["Funny & Quotes"],["Hoodies","Mugs"],products,1)
        for needle in ('id="product-type"','data-value="Hoodies">Hoodies</button>','data-value="Mugs">Mugs</button>','id="category"','dd-menu','aria-haspopup="true"',
                       'All designs'):
            self.assertIn(needle,html)

    def test_shop_load_more_and_reset_js(self):
        for needle in ("load-more", "reset-filters", "shownCount+=48", "Matching designs"):
            self.assertIn(needle, build.JS)
        self.assertNotIn("showing first 96", build.JS)


class SeoTest(unittest.TestCase):
    def test_layout_og_locale_and_footer_internal_links(self):
        html = build.layout("Funny T-Shirts | T-shirts Hub", "Shop funny tees.", "/", "<h1>Funny</h1>")
        self.assertIn('property="og:locale" content="en_US"', html)
        self.assertIn('href="/types/t-shirts/"', html)
        self.assertIn("Graphic t-shirts", html)

    def test_card_alt_includes_product_type(self):
        self.assertIn("graphic hoodies design", build.card(PRODUCT))


class DeepQaTest(unittest.TestCase):
    def test_404_has_no_splash_and_home_is_light(self):
        html = build.layout("T", "D", "/404.html", "<h1>x</h1>", splash=False)
        self.assertNotIn('id="splash"', html)
        self.assertIn("data-src=", build.splash_html("/", [{"image": "https://i/a.jpg", "title": "A"}]))
        self.assertNotIn("catalog-data", build.JS)
        self.assertIn("ensureCatalog", build.JS)
        self.assertIn("filtering=false", build.JS)


class AiReviewRoundTest(unittest.TestCase):
    def test_meta_desc_complete_sentence_no_ellipsis(self):
        p = dict(PRODUCT, description="Limited edition", categories=["Funny & Quotes"],
                 product_types=["T-Shirts", "Hoodies"], price=21.99)
        d = build.meta_desc(p)
        self.assertLessEqual(len(d), 155)
        self.assertFalse(d.endswith("…"))
        self.assertIn("design from Tshirt Hub", build.body_desc(p))
        self.assertNotEqual(build.body_desc(p), "Limited edition")

    def test_display_title_typo_fix(self):
        self.assertEqual(build.display_title({"title": "Eeat the Rich"}), "Eat the Rich")

    def test_filter_race_and_a11y_hooks(self):
        self.assertIn("applySeq", build.JS)
        self.assertIn("seq!==applySeq", build.JS)
        html = build.catalog_toolbar([], ["Funny & Quotes"], ["Hoodies"], [], 1)
        self.assertIn('aria-labelledby="product-type-label product-type-value"', html)
        self.assertIn('aria-controls="product-type-menu"', html)


class RenameGameTest(unittest.TestCase):
    def test_brand_renamed_with_alternates(self):
        self.assertEqual(build.BRAND, "Tshirt Hub")
        html = build.layout("T", "D", "/", "<h1>x</h1>")
        self.assertIn("Tshirt&nbsp;<span>Hub</span>", html)
        self.assertIn('content="Tshirt Hub"', html)
        self.assertNotIn("Welcome to <span class=\"grad\">T-shirts Hub", html)

    def test_game_in_filter_toolbar(self):
        html = build.catalog_toolbar([], ["Funny & Quotes"], ["Hoodies"], [], 1)
        self.assertIn('href="/find-my-shirt/"', html)
        self.assertIn('id="surprise-me"', html)
        self.assertIn("Find My Shirt", build.JS)
        self.assertIn("quiz-share", build.JS)


class GiftGuideTest(unittest.TestCase):
    def test_guides_pick_keyword_products_only(self):
        products = [
            {"title": "Funny Cat Design", "categories": ["Animals"]},
            {"title": "Coffee Chaos Tee", "categories": ["Hobbies"]},
            {"title": "Random Quote", "categories": ["Animals"]},
        ]
        cats = {"Animals": [products[0], products[2]]}
        picks = build.guide_picks(build.GIFT_GUIDES[0], products, cats)
        self.assertIn(products[0], picks)
        self.assertNotIn(products[1], picks)
        self.assertEqual(len(build.GIFT_GUIDES), 12)
        html = build.layout("T", "D", "/", "<h1>x</h1>")
        self.assertIn('href="/gift-guides/"', html)  # footer link, nav unchanged
        self.assertNotIn('>Gift guides</a></nav>', html)


class ImageSitemapTest(unittest.TestCase):
    def test_image_entries_valid_xml(self):
        import xml.etree.ElementTree as ET
        files = build.sitemap_files(["/products/a-b/"], {}, "2026-12-22",
            {"/products/a-b/": ("https://assets.viralstyle.com/x.jpg", "A & B")})
        ET.fromstring(files["sitemap.xml"])
        ET.fromstring(files["sitemap-products.xml"])
        self.assertIn("<image:loc>https://assets.viralstyle.com/x.jpg</image:loc>", files["sitemap-images.xml"])
        self.assertIn("A &amp; B", files["sitemap-images.xml"])
        self.assertNotIn("<image:loc>", files["sitemap-products.xml"])


class Batch3Test(unittest.TestCase):
    def test_favorites_recent_share_zoom_sticky(self):
        for needle in ("th-favorites", "th-recent", "share-product", "zoom-dialog", "fav-btn"):
            self.assertIn(needle, build.JS + build.CSS)
        html = build.layout("T", "D", "/", "<h1>x</h1>")
        for href in ('href="/favorites/"', 'href="/size-guide/"', 'href="/shipping-returns/"'):
            self.assertIn(href, html)  # footer only, nav unchanged
        nav = html.split('<nav aria-label="Main">')[1].split("</nav>")[0]
        self.assertNotIn("favorites", nav)


class SeoBatch4Test(unittest.TestCase):
    def test_head_directives_and_brand_section(self):
        html = build.layout("T", "D", "/", "<h1>x</h1>")
        self.assertIn("max-snippet:-1", html)
        self.assertIn('hreflang="en"', html)
        self.assertIn('type="application/atom+xml"', html)
        self.assertIn('href="/types/long-sleeve/"', html)  # footer, nav unchanged
        nav = html.split('<nav aria-label="Main">')[1].split("</nav>")[0]
        self.assertEqual(nav.count("<a "), 4)

    def test_new_guides_have_real_picks(self):
        import json as _json
        from store_common import clean_products, load_json
        ex = load_json("data/exclusions.json", {})
        prods, _ = clean_products(load_json("data/products.json", {"products": []})["products"], ex)
        cats = {}
        for p in prods:
            from store_common import categorize
            for c in categorize(p):
                cats.setdefault(c, []).append(p)
        for g in build.GIFT_GUIDES:
            self.assertGreaterEqual(len(build.guide_picks(g, prods, cats)), 4, g["slug"])
