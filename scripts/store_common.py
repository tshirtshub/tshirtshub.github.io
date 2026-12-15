"""Shared helpers for the T-shirts Hub storefront. Python stdlib only."""
import json, os, re, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def load_json(path, default):
    p = ROOT / path
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))

def save_json(path, data):
    p = ROOT / path
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, p)  # atomic: a crash never leaves a half-written catalog

def slugify(text, fallback="product"):
    text = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return (slug[:90].strip("-") or fallback)

def campaign_id(url):
    m = re.search(r"viralstyle\.com/c/([A-Za-z0-9]+)", url or "")
    if m:
        return m.group(1)
    m = re.search(r"viralstyle\.com/nicolasanna/([A-Za-z0-9-]+)", url or "")
    return m.group(1) if m else slugify(url)

def is_excluded(product, exclusions):
    url = (product.get("url") or "").lower()
    text = f"{product.get('title','')} {product.get('description','')}".lower()
    if campaign_id(product.get("url", "")) in set(exclusions.get("campaign_ids", [])) or product.get("alt_id") in set(exclusions.get("campaign_ids", [])):
        return True
    if any(frag in url or frag in text for frag in exclusions.get("url_fragments", [])):
        return True
    for term in exclusions.get("blocked_terms", []):
        if re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", text):
            return True
    return False

# Category names mirror ViralStyle marketplace top-level categories where the
# title/description supports them, plus Funny & Quotes for statement designs.
CATEGORY_RULES = [
    ("Animals", ["cat", "snails", "dog", "puppy", "kitten", "horse", "bear", "zebra", "pet", "paw", "squatch"]),
    ("Family & Relationships", ["mom", "mama", "dad", "papa", "grandma", "grandpa", "sister", "brother", "family", "aunt", "aunty", "uncle", "favorite child", "wife", "husband", "girlfriend", "boyfriend", "married", "habibi", "love"]),
    ("Holidays & Events", ["christmas", "santa", "holiday", "halloween", "thanksgiving", "easter", "valentine", "pinkmas", "squatchmas", "elf"]),
    ("Occupations", ["nurse", "teacher", "doctor", "engineer", "driver", "chef", "farmer", "mechanic", "electrician", "plumber", "band mom"]),
    ("Sports", ["football", "basketball", "baseball", "soccer", "hockey", "golf", "fishing", "hunting", "gym", "fitness", "rugby", "wrestling"]),
    ("Entertainment", ["kpop", "k-pop", "stray kids", "lee know", "bts", "music", "song", "band", "rapper", "singer", "pink floyd", "mumford", "gaming", "gamer", "anime", "manga", "video game", "controller", "movie", "r2d2", "azzi"]),
    ("Places", ["texas", "texan", "alabama", "alaska", "canada", "mexico", "ontario", "minneapolis", "states", "america", "american"]),
    ("Awareness & Beliefs", ["vote", "president", "trump", "obama", "kamala", "immigrants", "anti-fascist", "anti trump", "i.c.e", "governor", "senator", "we the people", "women's rights", "abortion", "ossoff", "talarico", "crockett", "eat the rich", "eeat the rich", "grantifa", "anne frank", "palestine", "transgender", "awareness", "adhd", "spondylitis", "aids"]),
    ("Hobbies", ["coffee", "muffin", "biscuits", "fishing", "hunting", "gaming", "reading", "books", "baking", "baker", "gardening"]),
    ("Interests", ["fluorine", "uranium", "potassium", "titanium", "moon", "science", "ancestral intelligence", "vintage", "retro", "80s", "90s", "70s", "classic", "old school", "gen x", "vinyl"]),
    ("Age", ["birthday", "years old", "gen x", "senior", "vintage", "retro", "80s", "90s"]),
    ("Schools & Colleges", ["school", "college", "university", "student", "teacher", "phd", "syllabus"]),
    ("Funny & Quotes", ["funny", "sarcastic", "humor", "sarcasm", "joke", "late", "grillz", "glam", "sorry", "can't", "tolerance", "cry but", "emotional damage", "roll for", "3 dollars", "no balance", "strokin", "forget what", "women dont", "we didn't", "i support", "i want", "i have", "i like", "terrible things", "roses are red", "excuse my", "limited edition", "limited edetion", "when i", "crazy", "awkward", "brianna", "this"]),
]

def categorize(product):
    text = f"{product.get('title','')} {product.get('description','')}".lower()
    cats = [name for name, keys in CATEGORY_RULES if any(k in text for k in keys)]
    return cats[:1] or ["Funny & Quotes"]

def product_slug(product, taken):
    base = slugify(product.get("title", ""), campaign_id(product.get("url", "")))
    slug, n = base, 2
    while slug in taken:
        slug = f"{base}-{campaign_id(product.get('url','')).lower()}" if n == 2 else f"{base}-{n}"
        n += 1
    taken.add(slug)
    return slug

# Product-type categories are based on the campaign's default ViralStyle
# product (API products[].name), not on words in the design title.
PRODUCT_TYPE_ORDER = [
    "T-Shirts", "Hoodies", "Long Sleeve", "Sweatshirts", "Tank Tops",
    "Mugs", "Caps & Hats", "Stickers", "Posters", "Phone Cases",
    "Tote Bags", "Other Products",
]

def product_type_from_name(name, group=""):
    """Map a ViralStyle default-product name to a shopper-facing type."""
    text = f"{name or ''} {group or ''}".lower()
    rules = [
        ("Hoodies", ["hoodie", "hooded sweatshirt"]),
        ("Long Sleeve", ["long sleeve", "long-sleeve"]),
        ("Sweatshirts", ["sweatshirt", "crewneck", "crew neck"]),
        ("Tank Tops", ["tank top", "tank"]),
        ("Mugs", ["mug", "coffee cup"]),
        ("Caps & Hats", ["cap", "hat", "beanie", "snapback", "trucker"]),
        ("Stickers", ["sticker", "decal"]),
        ("Posters", ["poster", "canvas print", "art print"]),
        ("Phone Cases", ["phone case", "iphone case", "samsung case"]),
        ("Tote Bags", ["tote bag", "tote"]),
        ("T-Shirts", ["tee", "t-shirt", "t shirt", "shirt", "v-neck", "v neck", "kids", "youth"]),
    ]
    for label, keys in rules:
        if any(k in text for k in keys):
            return label
    return "Other Products" if str(name or "").strip() else ""

def product_type(product):
    """Stored API type, else Other Products (never guessed from title)."""
    value = str((product or {}).get("product_type") or "").strip()
    return value if value in PRODUCT_TYPE_ORDER else "Other Products"
