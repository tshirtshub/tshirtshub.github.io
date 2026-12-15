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

# --- Clean-catalog rules (2026-12-15) -------------------------------------
# Only clean, sellable products may enter the catalog/site: real mockup
# image, proper non-generic title, USD price, known product type, working
# nicolasanna buy link, not excluded, and no duplicate design/title.
GENERIC_TITLES = {
    "shirt", "t shirt", "tee", "hoodie", "sweatshirt", "mug", "cap", "hat",
    "nice shirt", "nice shirt2", "my shirt", "good shirt", "my best shirt",
    "shirt of today", "limited edition", "limited edetion", "limited",
    "design", "graphic design", "new design", "product", "untitled",
}
TITLE_FILLER = {
    "funny", "quote", "tee", "t", "shirt", "design", "graphic", "humor",
    "humour", "vintage", "retro", "sarcastic", "sarcasm", "gift", "hoodie",
    "sweatshirt", "mug", "tank", "top", "long", "sleeve", "unisex",
    "cotton", "premium", "classic", "style", "apparel", "wear", "political",
    "statement", "couples", "his", "hers", "the",
    "a", "an", "and", "for", "with", "of", "to", "in", "on",
}

def normalize_title(text):
    text = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", text).strip()

def design_tokens(product):
    return {t for t in normalize_title(product.get("title", "")).split()
            if t not in TITLE_FILLER}

def product_slug_from_url(url):
    m = re.search(r"viralstyle\.com/nicolasanna/([A-Za-z0-9-]+)", url or "")
    return m.group(1) if m else ""

# --- Content filter (2026-12-15) ------------------------------------------
# Only inoffensive products: no profanity, insults, hate/violence, sexual
# content, alcohol/weed, religion/occult symbols, or divisive/questionable
# themes. Checked on title+description in sync, build and validate.
CONTENT_BLOCKED = {
    # profanity
    "fuck", "fucking", "fuckin", "fck", "f*ck", "f*cking", "shit", "sh*t",
    "bitch", "ass", "tuck frump",
    "asshole", "damn", "crap", "bastard", "whore", "slut", "dick", "pussy",
    "cock", "piss",
    # insults
    "stupid", "idiot", "moron", "dumb", "ugly", "loser", "shut up", "fat",
    # hate / violence / divisive
    "hate", "nazi", "klan", "racist", "fascist", "antifascist",
    "anti-fascist", "kill", "murder", "corpse", "cannibal", "war crimes",
    "abort", "abortion", "trump", "zionism", "zionist", "palestine",
    "anne frank", "abolish ice", "illegal immigration", "dead", "died",
    "death",
    # sexual
    "sex", "sexy", "porn", "nude", "naked", "boob", "boobs", "horny",
    "erotic", "lick it", "gagging",
    # religion / occult / holiday symbols
    "christmas", "santa", "halloween", "witch", "demon", "easter",
    "heaven", "hell",
}
def content_blocked(product):
    text = f"{product.get('title','')} {product.get('description','')}".lower()
    text = text.replace("santa fe", "")  # place name, not Santa Claus
    return any(re.search(rf"(?<![a-z0-9]){re.escape(t)}(?![a-z0-9])", text)
               for t in CONTENT_BLOCKED)

def quality_reason(product, exclusions):
    """Return '' if clean/sellable, else the removal reason."""
    if content_blocked(product):
        return "content-filter"
    if is_excluded(product, exclusions):
        return "excluded"
    if product_slug_from_url(product.get("url", "")) in set(exclusions.get("excluded_slugs", [])):
        return "excluded-image-or-blank"
    title = normalize_title(product.get("title", ""))
    if len(title) < 3 or title in GENERIC_TITLES or not design_tokens(product):
        return "generic-title"
    image = str(product.get("image") or "")
    if not image.startswith("https://") or "shirt_render" in image or "icon-thumbnails" in image or "placeholder" in image.lower():
        return "no-real-image"
    try:
        if not product.get("price") or float(product["price"]) <= 0:
            return "no-price"
    except (TypeError, ValueError):
        return "no-price"
    if product_type(product) == "Other Products":
        return "unknown-product-type"
    if not product_slug_from_url(product.get("url", "")):
        return "bad-buy-link"
    return ""

def _keep_rank(product):
    type_rank = PRODUCT_TYPE_ORDER.index(product_type(product)) if product_type(product) in PRODUCT_TYPE_ORDER else 99
    return (type_rank, float(product.get("price") or 999),
            0 if "front" in str(product.get("image", "")) else 1,
            -len(normalize_title(product.get("title", ""))))

def clean_products(products, exclusions):
    """Filter problem products and dedupe same design/title.

    Returns (kept, removed) where removed is [(product, reason), ...].
    Duplicate detection: identical core design tokens, or token
    Jaccard/containment >= 0.8 for titles with >=3 core tokens.
    """
    removed, candidates = [], []
    for p in products:
        reason = quality_reason(p, exclusions)
        if reason:
            removed.append((p, reason))
        else:
            candidates.append(p)
    parent = list(range(len(candidates)))
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    def union(i, j):
        ri, rj = find(i), find(j)
        if ri != rj:
            parent[rj] = ri
    token_sets = [design_tokens(p) for p in candidates]
    by_core = {}
    for i, tokens in enumerate(token_sets):
        by_core.setdefault(tuple(sorted(tokens)), []).append(i)
    for group in by_core.values():
        for j in group[1:]:
            union(group[0], j)
    # Fuzzy pass only within a shared-token index to stay fast.
    index = {}
    for i, tokens in enumerate(token_sets):
        for t in tokens:
            index.setdefault(t, []).append(i)
    compared = set()
    for ids in index.values():
        if len(ids) > 60:
            continue
        for a_pos in range(len(ids)):
            for b_pos in range(a_pos + 1, len(ids)):
                i, j = ids[a_pos], ids[b_pos]
                if (i, j) in compared or find(i) == find(j):
                    continue
                compared.add((i, j))
                a, b = token_sets[i], token_sets[j]
                if min(len(a), len(b)) < 3:
                    continue
                inter = len(a & b)
                if inter and (inter / len(a | b) >= 0.8 or inter / min(len(a), len(b)) >= 0.9):
                    union(i, j)
    groups = {}
    for i in range(len(candidates)):
        groups.setdefault(find(i), []).append(i)
    kept = []
    for group in groups.values():
        group.sort(key=lambda i: _keep_rank(candidates[i]))
        kept.append(candidates[group[0]])
        for i in group[1:]:
            removed.append((candidates[i], "duplicate-design"))
    order = {id(p): n for n, p in enumerate(products)}
    kept.sort(key=lambda p: order.get(id(p), 0))
    return kept, removed
