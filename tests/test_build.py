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
        self.assertIn("Hoodies · Animals", html)
        self.assertIn('loading="lazy"', html)
        self.assertIn('width="600" height="600"', html)

    def test_card_without_image_or_price_keeps_alignment_hooks(self):
        html = build.card({**PRODUCT, "image": "", "price": None})
        self.assertIn("placeholder", html)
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
                       ".pagination[hidden]{display:none}", "prefers-reduced-motion"):
            self.assertIn(needle, build.CSS)

    def test_js_splash_trap_and_filters_no_search(self):
        for needle in ("tshirtsHubEntered", "Escape", "'Tab'", "originalGrid",
                       "catalog-data", "product-type"):
            self.assertIn(needle, build.JS)
        for bad in ("search-index.json", "#search", "SearchAction"):
            self.assertNotIn(bad, build.JS)
        self.assertNotIn("hero-search", build.CSS)


if __name__ == "__main__":
    unittest.main()


class RedesignTest(unittest.TestCase):
    def test_splash_versioned_key_and_force_param(self):
        self.assertIn("tshirtsHubEnteredV2", build.JS)
        self.assertIn("forceSplash", build.JS)

    def test_generic_render_image_becomes_title_placeholder(self):
        html = build.card({**PRODUCT, "image": "https://assets.viralstyle.com/product-images/icon-thumbnails/shirt_render_large.png"})
        self.assertIn("placeholder", html)
        self.assertIn("ph-title", html)
        self.assertNotIn("shirt_render", html)

    def test_image_error_fallback_js(self):
        self.assertIn("dataset.fallback", build.JS)
