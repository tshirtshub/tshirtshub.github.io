import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from sync import parse_storefront_page
from store_common import is_excluded, load_json

FIXTURE = """
<a href="/c/AbC123"><img src="https://cdn.example.com/a.jpg" alt="Funny Cat Shirt"></a><span>$21.99</span>
<a href="https://viralstyle.com/nicolasanna/retro-sunset-tee"><img src="https://cdn.example.com/b.jpg" alt=""></a><span>$24.99</span>
<a href="/c/Ov6Wp5"><img src="https://cdn.example.com/c.jpg" alt="Removed Shirt"></a><span>$21.99</span>
"""

class ParserTest(unittest.TestCase):
    def test_extracts_products(self):
        rows = parse_storefront_page(FIXTURE)
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0]["title"], "Funny Cat Shirt")
        self.assertEqual(rows[0]["price"], 21.99)
        self.assertEqual(rows[1]["title"], "Retro Sunset Tee")

    def test_exclusions(self):
        exclusions = load_json("data/exclusions.json", {})
        rows = parse_storefront_page(FIXTURE)
        self.assertTrue(is_excluded(rows[2], exclusions))
        self.assertTrue(is_excluded({"title": "Jesus Saves", "url": "https://viralstyle.com/c/XyZ999"}, exclusions))
        self.assertFalse(is_excluded(rows[0], exclusions))

if __name__ == "__main__":
    unittest.main()
