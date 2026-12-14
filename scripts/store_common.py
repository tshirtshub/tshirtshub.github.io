"""Shared helpers for the T-shirts Hub storefront. Python stdlib only."""
import json, re, unicodedata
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
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def slugify(text, fallback="product"):
    text = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return (slug[:90].strip("-") or fallback)

def campaign_id(url):
    m = re.search(r"viralstyle\.com/c/([A-Za-z0-9]+)", url or "")
    if m:
        return m.group(1)
    m = re.search(r"viralstyle\.com/nicolasanna/([a-z0-9-]+)", url or "")
    return m.group(1) if m else slugify(url)

def is_excluded(product, exclusions):
    url = (product.get("url") or "").lower()
    text = f"{product.get('title','')} {product.get('description','')}".lower()
    if campaign_id(product.get("url", "")) in set(exclusions.get("campaign_ids", [])):
        return True
    if any(frag in url or frag in text for frag in exclusions.get("url_fragments", [])):
        return True
    for term in exclusions.get("blocked_terms", []):
        if re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", text):
            return True
    return False

CATEGORY_RULES = [
    ("K-Pop & Music", ["kpop", "k-pop", "stray kids", "lee know", "bts", "music", "song", "band", "rapper", "singer"]),
    ("Christmas & Holidays", ["christmas", "santa", "holiday", "halloween", "thanksgiving", "easter", "valentine"]),
    ("Family", ["mom", "mama", "dad", "papa", "grandma", "grandpa", "sister", "brother", "family", "aunt", "uncle", "favorite child"]),
    ("Animals & Pets", ["cat", "dog", "puppy", "kitten", "horse", "bear", "zebra", "pet", "paw"]),
    ("Sports", ["football", "basketball", "baseball", "soccer", "hockey", "golf", "fishing", "hunting", "gym", "fitness"]),
    ("Jobs & Professions", ["nurse", "teacher", "doctor", "engineer", "driver", "chef", "farmer", "mechanic", "electrician", "plumber"]),
    ("Gaming & Anime", ["gaming", "gamer", "anime", "manga", "video game", "controller"]),
    ("Vintage & Retro", ["vintage", "retro", "80s", "90s", "70s", "classic", "old school"]),
    ("Love & Relationships", ["love", "wife", "husband", "girlfriend", "boyfriend", "married", "habibi"]),
    ("Funny & Sarcastic", ["funny", "sarcastic", "humor", "sarcasm", "joke", "late", "grillz", "glam"]),
]

def categorize(product):
    text = f"{product.get('title','')} {product.get('description','')}".lower()
    cats = [name for name, keys in CATEGORY_RULES if any(k in text for k in keys)]
    return cats or ["Graphic Tees"]

def product_slug(product, taken):
    base = slugify(product.get("title", ""), campaign_id(product.get("url", "")))
    slug, n = base, 2
    while slug in taken:
        slug = f"{base}-{campaign_id(product.get('url','')).lower()}" if n == 2 else f"{base}-{n}"
        n += 1
    taken.add(slug)
    return slug
