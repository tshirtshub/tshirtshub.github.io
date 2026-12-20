import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import sync
from store_common import sort_newest_first
from sync import campaign_page_reason, collection_slugs, merge_products, normalize_image, normalize_url, parse_campaign_api, parse_collection_api, parse_pagination, parse_pinterest_pins, parse_pinterest_products, parse_storefront_page, prune_absent, slug_from_campaign_html
from store_common import categorize, content_blocked, is_excluded, load_json, product_slug, product_type, product_type_from_name, slugify

EXCLUSIONS = load_json("data/exclusions.json", {})

FIXTURE = """
<a href="/c/ZzTest1"><img src="https://cdn.example.com/a.jpg" alt="Funny Cat Shirt"></a><span>$21.99</span>
<a href="https://viralstyle.com/nicolasanna/retro-sunset-tee"><img src="https://cdn.example.com/b.jpg" alt=""></a><span>$24.99</span>
<a href="/c/Ov6Wp5"><img src="https://cdn.example.com/c.jpg" alt="Removed Shirt"></a><span>$21.99</span>
"""

CARDS = """
<div class="card"><a href="/c/Card001/"><img data-src="//cdn.example.com/one.jpg" alt="Nurse Life &amp; Coffee"></a>
<h3>Nurse Life</h3><span class="price">$19.99</span></div>
<div class="card"><a href="/c/Card002"><img srcset="https://cdn.example.com/small.jpg 300w, https://cdn.example.com/big.jpg 900w" alt="Retro Gamer"></a>
<span>$27.50</span></div>
<div class="card"><a href="/c/Card001"><img src="https://cdn.example.com/dup.jpg" alt="Duplicate"></a><span>$99.99</span></div>
<div class="card"><a href="/c/NoPrice1"><img src="https://cdn.example.com/np.jpg" alt="No Price Design"></a></div>
<div class="card"><a href="/c/XraDm5"><img src="https://cdn.example.com/k.jpg" alt="Kill The Klan"></a><span>$39.99</span></div>
<nav><a href="https://viralstyle.com/store/nicolasanna/Unique-T-Shirt-Designs-Collection/2">2</a>
<a href="https://viralstyle.com/store/nicolasanna/Unique-T-Shirt-Designs-Collection/34">34</a></nav>
"""

JSONLD = """
<script type="application/ld+json">{"@context":"https://schema.org","@graph":[
{"@type":"Product","name":"Graph Cat Tee","url":"https://viralstyle.com/c/Graph01/",
 "image":[{"url":"https://cdn.example.com/graph.jpg"}],
 "offers":[{"price":"22.99","priceCurrency":"USD","availability":"https://schema.org/InStock"}]},
{"@type":"Product","name":"Ended Tee","url":"https://viralstyle.com/c/Ended01",
 "offers":{"price":"21.99","availability":"https://schema.org/OutOfStock"}},
{"@type":"ItemList","itemListElement":[{"@type":"ListItem","item":
 {"@type":"Product","name":"Listed Dog Tee","url":"https://viralstyle.com/c/List001",
  "image":"https://cdn.example.com/dog.jpg","offers":{"lowPrice":18.5,"priceCurrency":"USD"}}}]}
]}</script>
"""

class ParserTest(unittest.TestCase):
    def test_extracts_products(self):
        rows = parse_storefront_page(FIXTURE)
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0]["title"], "Funny Cat Shirt")
        self.assertEqual(rows[0]["price"], 21.99)
        self.assertEqual(rows[1]["title"], "Retro Sunset Tee")

    def test_cards_duplicates_prices_images(self):
        rows = parse_storefront_page(CARDS)
        by_id = {r["id"]: r for r in rows}
        self.assertEqual(by_id["Card001"]["image"], "https://cdn.example.com/one.jpg")
        self.assertEqual(by_id["Card001"]["price"], 19.99)  # duplicate $99.99 ignored
        self.assertEqual(by_id["Card002"]["image"], "https://cdn.example.com/big.jpg")
        self.assertIsNone(by_id["NoPrice1"]["price"])
        self.assertEqual(len([r for r in rows if r["id"] == "Card001"]), 1)

    def test_jsonld_graph_and_ended_included(self):
        rows = parse_storefront_page(JSONLD)
        ids = {r["id"] for r in rows}
        self.assertEqual(ids, {"Graph01", "Ended01", "List001"})
        graph = [r for r in rows if r["id"] == "Graph01"][0]
        self.assertEqual(graph["image"], "https://cdn.example.com/graph.jpg")
        self.assertEqual(graph["price"], 22.99)

    def test_prerendered_card_loading_alt_and_foreign_price(self):
        html_doc = """<a href="/nicolasanna/ancestral-intelligence"><img data-src="https://cdn.example.com/x.jpg" alt="loading animation"><div>Ancestral Intelligence</div><div>Rs3,717.87</div></a>"""
        rows = parse_storefront_page(html_doc)
        self.assertEqual(rows[0]["title"], "Ancestral Intelligence")
        self.assertIsNone(rows[0]["price"])  # never relabel a foreign-currency price as USD

    def test_pagination(self):
        self.assertEqual(parse_pagination(CARDS, "https://viralstyle.com/store/nicolasanna/Unique-T-Shirt-Designs-Collection"), [2, 34])

    def test_normalize_url(self):
        self.assertEqual(normalize_url("/c/ZzTest1/?utm=x"), "https://viralstyle.com/c/ZzTest1")
        self.assertEqual(normalize_url("https://evil.example/c/ZzTest1"), "")
        self.assertEqual(normalize_url("https://viralstyle.com/store/x/1"), "")

    def test_exclusions(self):
        rows = parse_storefront_page(FIXTURE)
        self.assertTrue(is_excluded(rows[2], EXCLUSIONS))
        for title in ("Jesus Saves", "Kill The Klan", "Pray More", "Christmas Cat", "Gay Pride"):
            self.assertTrue(is_excluded({"title": title, "url": "https://viralstyle.com/c/ZzTest9"}, EXCLUSIONS), title)
        for cid in ("Ov6Wp5", "e49nz2", "7E9RP7", "W2PywK", "k5GzZL", "XraDm5", "aOyXP4",
                    "1ayn0w", "PKxWre", "vZX3la", "VKEoRW"):
            self.assertTrue(is_excluded({"title": "Fine", "url": f"https://viralstyle.com/c/{cid}"}, EXCLUSIONS), cid)
        self.assertFalse(is_excluded(rows[0], EXCLUSIONS))
        self.assertFalse(is_excluded({"title": "Beer Lover", "url": "https://viralstyle.com/c/ZzTest8"}, EXCLUSIONS))
        self.assertFalse(is_excluded({"title": "Weed Leaf", "url": "https://viralstyle.com/c/ZzTest7"}, EXCLUSIONS))

class MergeTest(unittest.TestCase):
    def test_merge_add_update_exclude(self):
        existing = [{"id": "A1", "title": "Old", "url": "https://viralstyle.com/c/A1", "image": "",
                     "price": 20.0, "source": "viralstyle-sync", "first_seen": "2026-01-01"}]
        found = [
            {"id": "A1", "title": "New Title", "url": "https://viralstyle.com/c/A1/", "image": "https://i/x.jpg", "price": 21.99},
            {"id": "B2", "title": "Brand New", "url": "https://viralstyle.com/c/B2", "image": "", "price": None},
            {"id": "Ov6Wp5", "title": "Removed", "url": "https://viralstyle.com/c/Ov6Wp5", "image": "", "price": 1},
        ]
        products, stats, seen = merge_products(existing, found, EXCLUSIONS, "2026-12-14")
        self.assertEqual((stats["added"], stats["updated"], stats["excluded"]), (1, 1, 1))
        self.assertEqual(len(products), 2)
        a1 = [p for p in products if p["id"] == "A1"][0]
        self.assertEqual(a1["title"], "New Title")
        self.assertEqual(a1["first_seen"], "2026-01-01")

    def test_empty_found_never_wipes(self):
        existing = [{"id": "A1", "title": "Keep", "url": "https://viralstyle.com/c/A1", "source": "verified-seed"}]
        products, stats, seen = merge_products(existing, [], EXCLUSIONS, "2026-12-14")
        self.assertEqual(len(products), 1)

    def test_prune_requires_two_absent_cycles_and_keeps_seed(self):
        products = [
            {"url": "https://viralstyle.com/c/A1", "source": "viralstyle-sync"},
            {"url": "https://viralstyle.com/c/B2", "source": "verified-seed"},
            {"url": "https://viralstyle.com/c/C3", "source": "viralstyle-sync"},
        ]
        kept, streak = prune_absent(products, {"https://viralstyle.com/c/C3"}, {})
        self.assertEqual(len(kept), 3)
        kept, streak = prune_absent(kept, {"https://viralstyle.com/c/C3"}, streak)
        urls = {p["url"] for p in kept}
        self.assertNotIn("https://viralstyle.com/c/A1", urls)
        self.assertIn("https://viralstyle.com/c/B2", urls)

class CommonTest(unittest.TestCase):
    def test_slug_uniqueness(self):
        taken = set()
        a = product_slug({"title": "Funny Cat!", "url": "https://viralstyle.com/c/A1"}, taken)
        b = product_slug({"title": "Funny Cat!", "url": "https://viralstyle.com/c/B2"}, taken)
        self.assertNotEqual(a, b)
        self.assertEqual(slugify("Café ☕ Tee"), "cafe-tee")

    def test_categorize(self):
        self.assertIn("Entertainment", categorize({"title": "Lee Know Stamp Tee"}))
        self.assertIn("Animals", categorize({"title": "Funny Cat Shirt"}))
        self.assertIn("Occupations", categorize({"title": "Nurse Life"}))
        self.assertEqual(categorize({"title": "Plain Abstract Lines"}), ["Interests"])

    def test_categorize_single_primary_theme_no_mixing(self):
        # Exactly one theme, specific beats generic, word boundaries only,
        # and description sales boilerplate never creates a theme.
        cases = [
            ({"title": "Retro Purple Cat Cute Cartoon Tee Design"}, "Animals"),
            ({"title": "Funny Dad T-Shirt"}, "Family & Relationships"),
            ({"title": "Senior Band Mom The Final Season"}, "Family & Relationships"),
            ({"title": "Funny Student Quote My Goal Is to Finish My Education",
              "description": "Perfect for cat lovers and dog moms"}, "Schools & Colleges"),
            ({"title": "Funny Sarcastic Quote Tee",
              "description": "Bold typography. Perfect for funny people, cat lovers, dog moms and family gifts"},
             "Funny & Quotes"),
            ({"title": "I Left My Dog to Be Here Funny Dog Lover Vintage Design"}, "Animals"),
            ({"title": "Free Palestine Go Birds Funny Protest Design"}, "Awareness & Beliefs"),
            ({"title": "Hoodie Cat Mom"}, "Animals"),
        ]
        for product, expected in cases:
            result = categorize(product)
            self.assertEqual(result, [expected], product)

class ApiTest(unittest.TestCase):
    def test_collection_slugs_multiple_collections(self):
        cfg={"viralstyle_store_url":"https://viralstyle.com/store/nicolasanna/Main-Collection",
             "viralstyle_store_urls":["https://viralstyle.com/store/nicolasanna/Extra-Collection/",
                                     "https://viralstyle.com/store/nicolasanna/Main-Collection"]}
        self.assertEqual(collection_slugs(cfg),["Extra-Collection","Main-Collection"])
        self.assertEqual(collection_slugs({}),[])

    def test_collection_api(self):
        payload={"data":{"total_results":1,"_embedded":{"items":[
            {"name":"Cat Tee","uri":"/nicolasanna/cat-tee","preview_image":"https://i/cat.jpg","selling_price":21.99}]}}}
        rows=parse_collection_api(payload)
        self.assertEqual(rows[0]["url"],"https://viralstyle.com/nicolasanna/cat-tee")
        self.assertEqual(rows[0]["price"],21.99)

    def test_campaign_api_online_owner_only(self):
        payload={"data":{"status":"ONLINE","name":"Habibi Tee","url":"/nicolasanna/habibi-tee",
            "alternate_url":"/c/54VEeD","description":"<p>Funny</p>","products":[
            {"name":"Unisex Hoodie","product_group":"Apparel","selling_price":39.99,"default_side":"FRONT","colors":[{"is_default":True,"front_url":"https://i/h.jpg"}]}]}}
        row=parse_campaign_api(payload)
        self.assertEqual(row["alt_id"],"54VEeD");self.assertEqual(row["image"],"https://i/h.jpg")
        self.assertEqual(row["product_type"],"Hoodies");self.assertEqual(row["product_name"],"Unisex Hoodie")
        payload["data"]["status"]="ENDED";self.assertEqual(parse_campaign_api(payload)["status"],"ENDED")
        payload["data"]["status"]="ONLINE";payload["data"]["url"]="/other/tee"
        self.assertIsNone(parse_campaign_api(payload))

    def test_campaign_api_mug_and_cap_variants(self):
        payload={"data":{"status":"ONLINE","name":"Design","url":"/nicolasanna/design",
            "alternate_url":"/c/ZzTest1","description":"","products":[
            {"name":"Unisex Cotton Tee","product_group":"Apparel","selling_price":21.99,"default_side":"FRONT","colors":[{"is_default":True,"front_url":"https://i/tee.jpg"}]},
            {"name":"White Coffee Mug","product_group":"Drinkware","selling_price":14.99,"default_side":"FRONT","colors":[{"is_default":True,"front_url":"https://i/mug.jpg"}]},
            {"name":"Curved Bill Hat","product_group":"Hats","selling_price":25.99,"default_side":"FRONT","colors":[{"is_default":True,"front_url":"https://i/cap.jpg"}]}]}}
        row=parse_campaign_api(payload)
        self.assertEqual(row["product_types"],["T-Shirts","Mugs","Caps & Hats"])
        self.assertEqual(row["images"]["Mugs"],"https://i/mug.jpg")
        self.assertEqual(row["images"]["Caps & Hats"],"https://i/cap.jpg")

    def test_pinterest_pins_candidates(self):
        pins=[{"link":"https://viralstyle.com/c/54VEeD?utm_source=Pinterest&amp;utm_medium=organic"},
              {"link":"https://viralstyle.com/nicolasanna/habibi-tee?utm_source=Pinterest"},
              {"link":"https://viralstyle.com/c/54VEeD"},
              {"link":"https://example.com/c/54VEeD"}]
        self.assertEqual(parse_pinterest_pins(pins),[("id","54VEeD"),("slug","habibi-tee")])

    def test_campaign_page_reason(self):
        self.assertEqual(campaign_page_reason(
            "<h1>Copyright Violation</h1><h5>This campaign has been removed due to "
            "potentially infringing content.</h5>"), "copyright-removed")
        self.assertEqual(campaign_page_reason("<h1>Campaign Ended</h1>"),
                         "broken-or-ended-link")
        self.assertEqual(campaign_page_reason("<button>ADD TO BAG</button>"), "")

    def test_slug_from_campaign_html(self):
        self.assertEqual(slug_from_campaign_html('<a href="/nicolasanna/habibi-tee">x</a>'),"habibi-tee")

if __name__ == "__main__":
    unittest.main()


class ProductTypeTest(unittest.TestCase):
    def test_mapping_from_api_product_name(self):
        cases = {
            "Unisex Cotton Tee": "T-Shirts",
            "Unisex Hoodie": "Hoodies",
            "Long Sleeve Tee": "Long Sleeve",
            "Crewneck Sweatshirt": "Sweatshirts",
            "Women's Tank Top": "Tank Tops",
            "Coffee Mug 11oz": "Mugs",
            "Trucker Cap": "Caps & Hats",
            "Die-Cut Sticker": "Stickers",
            "Poster 12x18": "Posters",
            "iPhone Case": "Phone Cases",
            "Tote Bag": "Tote Bags",
            "Mystery Item": "Other Products",
            "": "",
        }
        for name, expected in cases.items():
            self.assertEqual(product_type_from_name(name), expected, name)
        # API product_group is authoritative for mugs/caps, and every
        # known mug/hat product name maps to its type.
        self.assertEqual(product_type_from_name("White Coffee Mug", "Drinkware"), "Mugs")
        self.assertEqual(product_type_from_name("11oz Ceramic", "Drinkware"), "Mugs")
        self.assertEqual(product_type_from_name("Curved Bill Hat", "Hats"), "Caps & Hats")
        self.assertEqual(product_type_from_name("6-Panel Classic", "Hats"), "Caps & Hats")
        for name in ("Snapback", "Beanie", "Trucker Hat", "Dad Hat", "Visor"):
            self.assertEqual(product_type_from_name(name), "Caps & Hats", name)
        for name in ("Color Changing Mug", "Travel Mug", "Enamel Mug"):
            self.assertEqual(product_type_from_name(name), "Mugs", name)

    def test_unknown_never_guessed_from_title(self):
        self.assertEqual(product_type({"title": "Funny Hoodie Mug Cap"}), "Other Products")
        self.assertEqual(product_type({"product_type": "Mugs"}), "Mugs")


class UppercaseSlugTest(unittest.TestCase):
    def test_uppercase_slug_campaigns_stay_distinct(self):
        from store_common import campaign_id
        self.assertNotEqual(campaign_id("https://viralstyle.com/nicolasanna/tee-fun"),
                            campaign_id("https://viralstyle.com/nicolasanna/tee-funM"))
        self.assertEqual(normalize_url("https://viralstyle.com/nicolasanna/tee-funM"),
                         "https://viralstyle.com/nicolasanna/tee-funM")

    def test_generic_render_image_rejected(self):
        self.assertEqual(normalize_image(
            "https://assets.viralstyle.com/product-images/icon-thumbnails/shirt_render_large.png"), "")

class CleanCatalogTest(unittest.TestCase):
    def _p(self, title, slug, price=21.99, image="https://assets.viralstyle.com/x-front.jpg", typ="T-Shirts"):
        return {"title": title, "url": f"https://viralstyle.com/nicolasanna/{slug}",
                "image": image, "price": price, "product_type": typ, "description": ""}
    def test_final_rules_no_image_duplicates_religion_lgbtq_only(self):
        from store_common import clean_products, content_blocked
        products = [
            self._p("Shirt", "shirt"),
            self._p("Are You Okay Funny", "are-you-okay", image=""),
            self._p("Tuck Frump Political Humor", "tuck-frump-political-humor"),
            self._p("TUCK FRUMP", "tuck-frump", price=25.99),
            self._p("Limited edition", "limited-edition"),
            self._p("Limited edition", "limited-edition-2"),
            self._p("Jesus Saves", "jesus-saves"),
            self._p("Gay Pride", "gay-pride"),
            self._p("FUCK TRUMP Beer Weed", "fuck-trump-beer-weed"),
            self._p("Good Design Quote", "good-design"),
            {**self._p("Ended Design", "ended-design"), "status": "FAILED"},
        ]
        kept, removed = clean_products(products, {})
        self.assertEqual([p["title"] for p in kept],
                         ["Shirt", "Tuck Frump Political Humor", "Limited edition",
                          "FUCK TRUMP Beer Weed", "Good Design Quote"])
        self.assertEqual(sorted(r for _, r in removed),
                         ["broken-or-ended-link", "duplicate-design", "duplicate-design",
                          "no-real-image", "religion-or-lgbtq", "religion-or-lgbtq"])
    def test_pinterest_products_primary_route(self):
        pins=[{"link":"https://viralstyle.com/c/54VEeD?utm_source=Pinterest",
               "title":"Habibi Tee","description":"desc",
               "images":{"736x":{"url":"https://i.pinimg.com/736x/a.jpg"}}},
              {"link":"https://viralstyle.com/nicolasanna/no-image","title":"No Image","images":{}}]
        rows=parse_pinterest_products(pins)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["url"],"https://viralstyle.com/c/54VEeD")
        self.assertEqual(rows[0]["image"],"https://i.pinimg.com/736x/a.jpg")
        self.assertEqual(rows[0]["source"],"pinterest-board")
        self.assertEqual(rows[0]["pin_position"],0)
    def test_newest_synced_first(self):
        existing=[{"id":"A1","title":"Old","url":"https://viralstyle.com/c/A1","image":"https://i/a.jpg","price":20.0,"first_seen":"2026-12-15","sort_at":"2026-12-15T08:00:00+00:00"}]
        found=[{"id":"B2","title":"Aaa New","url":"https://viralstyle.com/c/B2","image":"https://i/b.jpg","price":21.99}]
        products,stats,_=merge_products(existing,found,EXCLUSIONS,"2026-12-15","2026-12-15T17:00:00+00:00")
        self.assertEqual(products[0]["id"],"B2")  # same day, later sync wins over alphabet
        ordered=sort_newest_first([
            {"title":"pin old","sort_at":"2026-12-15T17:00:00+00:00","pin_position":5},
            {"title":"pin new","sort_at":"2026-12-15T17:00:00+00:00","pin_position":0},
            {"title":"older","first_seen":"2026-12-14"}])
        self.assertEqual([p["title"] for p in ordered],["pin new","pin old","older"])
    def test_marketplace_hits_only_nicolasanna(self):
        payload = {"data": {"hits": [
            {"creator_slug": "nicolasanna", "uri": "/nicolasanna/habibi-tee", "campaign_slug": "habibi-tee"},
            {"creator_slug": "other", "uri": "/other/tee", "campaign_slug": "tee"}]}}
        self.assertEqual(sync.parse_marketplace_hits(payload), [("slug", "habibi-tee")])


class ContentFilterTest(unittest.TestCase):
    def test_blocks_only_religion_and_lgbtq(self):
        for title in ["Jesus Saves", "Santa Christmas Tee", "Witch Halloween",
                      "Gay Pride Rainbow", "Transgender Rights"]:
            self.assertTrue(content_blocked({"title": title, "description": "",
                                             "url": "https://viralstyle.com/nicolasanna/x"}), title)
        for title in ["FUCK TRUMP", "Stupid People", "I HATE YOU", "Sexy Man",
                      "Beer Drinking Buddy", "Abolish Ice"]:
            self.assertFalse(content_blocked({"title": title, "description": "",
                                              "url": "https://viralstyle.com/nicolasanna/x"}), title)
    def test_allows_clean(self):
        for title in ["Blue Sky Santa Fe Retro", "Cancer Fighter Pink Ribbon",
                      "Fight AIDS Not People", "Crazy Bestie Quote"]:
            self.assertFalse(content_blocked({"title": title, "description": "",
                                              "url": "https://viralstyle.com/nicolasanna/x"}), title)


class PinOrderingTest(unittest.TestCase):
    def test_board_order_wins_over_stale_sort_at(self):
        # Old shirt with a fresh sort_at (false "new pin" jump) but deep
        # board position must fall behind the genuine newest pin.
        existing = [
            {"title": "Old Political", "url": "https://viralstyle.com/c/AAAAAA",
             "alt_id": "AAAAAA", "image": "https://i.pinimg.com/a.jpg",
             "price": 21.99, "sort_at": "2026-12-20T01:26:37+00:00"},
            {"title": "Newest Pin", "url": "https://viralstyle.com/nicolasanna/newest-pin",
             "alt_id": "BBBBBB", "image": "https://i.pinimg.com/b.jpg",
             "price": 21.99, "sort_at": "2026-12-15T17:46:17+00:00"}]
        pins = [
            {"title": "Newest Pin", "url": "https://viralstyle.com/c/BBBBBB",
             "alt_id": "BBBBBB", "image": "https://i.pinimg.com/b.jpg",
             "source": "pinterest-board", "pin_position": 0},
            {"title": "Old Political", "url": "https://viralstyle.com/c/AAAAAA",
             "alt_id": "AAAAAA", "image": "https://i.pinimg.com/a.jpg",
             "source": "pinterest-board", "pin_position": 400}]
        products, _, _ = sync.merge_products(existing, pins, {},
                                            "2026-12-20", "2026-12-20T06:00:00+00:00")
        self.assertEqual([p["title"] for p in products],
                         ["Newest Pin", "Old Political"])
