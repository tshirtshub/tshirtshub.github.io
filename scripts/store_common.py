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

def sort_newest_first(products):
    """Newest synced/pinned first. sort_at is an ISO timestamp set when a
    product is first discovered or newly pinned; pin_position (board feed
    order, 0 = newest pin) breaks ties. Falls back to first_seen date."""
    def key(prod):
        sort_at = str(prod.get("sort_at") or prod.get("first_seen") or "")
        if len(sort_at) == 10:
            sort_at += "T00:00:00+00:00"
        pos = prod.get("pin_position")
        return (sort_at, -(pos if isinstance(pos, int) else 10**9))
    return sorted(products, key=key, reverse=True)

def campaign_id(url):
    m = re.search(r"viralstyle\.com/c/([A-Za-z0-9]+)", url or "")
    if m:
        return m.group(1)
    m = re.search(r"viralstyle\.com/nicolasanna/([A-Za-z0-9-]+)", url or "")
    return m.group(1) if m else slugify(url)

def is_excluded(product, exclusions):
    url = (product.get("url") or "").lower()
    text = f"{product.get('title','')} {product.get('description','')}".lower().replace("santa fe","").replace("cross-stitch","").replace("cross stitch","")
    if campaign_id(product.get("url", "")) in set(exclusions.get("campaign_ids", [])) or product.get("alt_id") in set(exclusions.get("campaign_ids", [])):
        return True
    if any(frag in url or frag in text for frag in exclusions.get("url_fragments", [])):
        return True
    for term in exclusions.get("blocked_terms", []):
        if re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", text):
            return True
    return False

# Exactly ONE primary design theme per product. Scoring is deterministic:
# title keywords weigh far more than description keywords, matching is
# word-boundary only (so "cat" never matches "education"), description
# sales boilerplate ("Perfect for ... lovers") is stripped before scoring
# (so generic "lovers" never makes a design Family), and ties break by the
# rule order below (specific themes before generic Funny & Quotes).
CATEGORY_RULES = [
    ("Animals", ["cat", "cats", "kitten", "kitty", "dog", "dogs", "puppy", "pup", "bulldog", "heeler", "horse", "bear", "zebra", "snail", "snails", "frog", "raccoon", "opossum", "dinosaur", "t-rex", "trex", "turtle", "chicken", "camel", "duck", "spider", "bee", "bumblebee", "mouse", "alligator", "alligators", "tiger", "dragon", "squatch", "bigfoot", "paw", "pet", "pets", "animal", "animals", "fish", "shark", "owl", "fox", "wolf", "lion", "elephant", "penguin", "koala", "panda", "monkey", "giraffe", "pig", "cow", "goat", "sheep", "rabbit", "bunny", "butterfly", "octopus", "whale", "dolphin", "snake", "lizard", "insect", "isopod", "pill bug", "donkey", "turtle", "dinosaur", "raptor", "deer", "turkey", "crow", "snoopy", "ankylosaurus", "pachycephalosaurus"]),
    ("Family & Relationships", ["mom", "mama", "mum", "mother", "dad", "daddy", "papa", "father", "grandma", "grandmother", "grandpa", "grandfather", "grandbaby", "sister", "brother", "family", "aunt", "aunty", "uncle", "favorite child", "favourite child", "wife", "husband", "girlfriend", "boyfriend", "married", "marriage", "couples", "couple", "habibi", "daughter", "son", "kids", "children", "baby", "parent", "parents", "sibling", "siblings", "wedding", "anniversary", "valentine", "in love", "love is", "unmarried", "friendship", "bestie", "friend", "friends"]),
    ("Holidays & Events", ["christmas", "santa", "holiday", "halloween", "thanksgiving", "easter", "pinkmas", "squatchmas", "elf", "new year", "fourth of july", "independence day"]),
    ("Occupations", ["nurse", "teacher", "doctor", "engineer", "driver", "chef", "farmer", "mechanic", "electrician", "plumber", "librarian", "firefighter", "police", "officer", "worker", "office", "boss", "employee", "supervisor", "manager", "workplace", "job", "career", "baker", "artist", "writer", "author"]),
    ("Sports", ["football", "basketball", "baseball", "soccer", "hockey", "golf", "gym", "fitness", "rugby", "wrestling", "bowling", "boxing", "marathon", "running", "runner", "skateboarding", "tennis", "volleyball", "swimming", "cycling", "racing", "speedometer", "athlete", "sports", "player", "team", "champion", "victory", "legends", "all stars", "nfl", "champions", "weights", "gridiron", "squad", "rivalry", "dance"]),
    ("Entertainment", ["kpop", "k-pop", "stray kids", "lee know", "bts", "hyunjin", "music", "song", "band", "rapper", "hip hop", "singer", "pink floyd", "mumford", "mumford & sons", "gaming", "gamer", "anime", "manga", "video game", "controller", "movie", "r2d2", "azzi", "metal", "rock", "concert", "fanfic", "fanfiction", "kaiju", "monster", "horror", "skeleton", "puppet", "clown", "chucky", "grillz", "glam", "sneaker", "sneakers", "punk", "tour", "dance", "guitar", "acoustic", "bebop", "cowboy", "true crime", "detective", "murder", "thriller", "reaper", "ghost", "salem", "witchy"]),
    ("Places", ["texas", "texan", "alabama", "alaska", "canada", "canadian", "mexico", "mexican", "ontario", "minneapolis", "cincinnati", "portugal", "korea", "brazilian", "brazil", "italian", "dutch", "australian", "florida", "california", "new york", "u.s. states", "states", "america", "american", "usa", "gulf of mexico", "santa fe", "southwestern", "desert", "mountain", "beach", "ocean", "sea", "nature"]),
    ("Awareness & Beliefs", ["vote", "voting", "president", "trump", "obama", "kamala", "immigrants", "anti-fascist", "anti fascist", "anti trump", "i.c.e", "governor", "senator", "we the people", "women's rights", "abortion", "ossoff", "talarico", "crockett", "eat the rich", "eeat the rich", "grantifa", "anne frank", "palestine", "awareness", "adhd", "spondylitis", "aids", "political", "politics", "protest", "government", "rights", "equality", "diversity", "kindness", "empowerment", "feminist", "cancer", "therapy", "mental health", "believe", "beliefs", "war crimes", "reagan", "democracy", "freedom", "justice", "peace", "compassion", "empathy", "inclusion", "unity", "elect", "agenda", "radical", "fascist", "nazi", "immigration", "abolish", "woke", "socialist", "matriarchy", "veteran", "epilepsy", "paralympics", "racism", "racist", "illegal", "wall", "senator", "election", "voted", "activist", "patriotic", "patriotism"]),
    ("Hobbies", ["coffee", "muffin", "biscuits", "fishing", "fisherman", "hunting", "reading", "books", "book", "library", "baking", "gardening", "potting", "plant", "plants", "cooking", "foodie", "tacos", "taco", "cheese", "beer", "drinking", "wine", "potato", "pickle", "sweet potato", "motorcycle", "vinyl", "records", "hiking", "camping", "outdoor", "travel", "vacation", "library"]),
    ("Schools & Colleges", ["school", "college", "university", "student", "phd", "syllabus", "education", "graduate", "graduates", "classroom", "reunion", "hillman"]),
    ("Age", ["birthday", "years old", "senior", "getting old", "old age", "25 twice", "milestone", "anniversary years"]),
    ("Interests", ["fluorine", "uranium", "potassium", "titanium", "moon", "science", "ancestral intelligence", "vintage", "retro", "80s", "90s", "70s", "classic", "old school", "gen x", "aesthetic", "collage", "abstract", "meme", "viral", "pop art", "streetwear", "fashion", "japanese", "gothic", "skull", "rainbow", "kawaii", "cartoon", "fantasy", "sci fi", "superhero", "comic", "graffiti", "minimalist"]),
    ("Funny & Quotes", ["funny", "sarcastic", "humor", "humour", "sarcasm", "joke", "sorry", "can't", "tolerance", "cry but", "emotional damage", "roll for", "3 dollars", "no balance", "strokin", "forget what", "women dont", "we didn't", "terrible things", "roses are red", "excuse my", "limited edition", "limited edetion", "crazy", "awkward", "brianna", "grumpy", "rude", "sassy", "savage", "exhausted", "confused", "flirting", "anxiety", "introvert", "people", "offended", "honesty", "honest", "argue", "eye roll", "laid back", "threat", "identify as", "dont care", "don't care", "didn't ask", "flatter", "short", "woman", "women", "girl", "girls", "man", "men", "guy", "guys"]),
]

_DESC_BOILERPLATE = re.compile(
    r"\b(perfect|great|ideal|best)\b[^.]*$|\bfor (anyone|men|women|him|her|them)\b[^.]*$",
    re.I)

def _norm_theme_text(text):
    return " " + re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip() + " "

def _theme_hits(norm_text, words, keys):
    hits = 0
    for key in keys:
        norm_key = re.sub(r"[^a-z0-9]+", " ", key.lower()).strip()
        if " " in norm_key:
            if f" {norm_key} " in norm_text or f" {norm_key}s " in norm_text:
                hits += 2
        elif norm_key in words or norm_key + "s" in words or norm_key + "es" in words:
            hits += 1
    return hits

# Specific themes always beat generic style/mood words: a "Retro Purple
# Cat" is Animals, a "Funny Dad" is Family, never Interests/Funny just
# because generic words stack up in the title.
_GENERIC_THEMES = {"Interests", "Funny & Quotes"}

def categorize(product):
    """Return [one primary theme] — never a mixed list."""
    title = (product.get("title", "") or "").lower()
    desc = (product.get("description", "") or "").lower()
    # Keep only the descriptive lead of the description; drop the
    # "Perfect for X lovers / gift for ..." sales tail entirely.
    desc = _DESC_BOILERPLATE.sub("", desc)
    desc = desc.split(". perfect")[0].split(". great")[0]
    title_norm, desc_norm = _norm_theme_text(title), _norm_theme_text(desc)
    title_words, desc_words = set(title_norm.split()), set(desc_norm.split())
    scored = []
    for order, (name, keys) in enumerate(CATEGORY_RULES):
        title_hits = _theme_hits(title_norm, title_words, keys)
        desc_hits = _theme_hits(desc_norm, desc_words, keys)
        scored.append((name, order, title_hits, desc_hits,
                       3 * title_hits + desc_hits))
    specific_title = [x for x in scored
                      if x[0] not in _GENERIC_THEMES and x[2] > 0]
    if specific_title:
        return [max(specific_title, key=lambda x: (x[4], -x[1]))[0]]
    specific_desc = [x for x in scored
                     if x[0] not in _GENERIC_THEMES and x[3] >= 2]
    if specific_desc:
        return [max(specific_desc, key=lambda x: (x[4], -x[1]))[0]]
    best = max(scored, key=lambda x: (x[4], -x[1]))
    return [best[0]] if best[4] > 0 else ["Funny & Quotes"]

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
    """Map a ViralStyle product name/group to a shopper-facing type.

    The API product_group is authoritative for non-apparel (Drinkware is
    always a mug, Hats is always a cap/hat) even when a future product
    name omits the words mug/hat. Name matching uses word boundaries so
    e.g. "cap" inside another word cannot create a false cap.
    """
    group_text = str(group or "").strip().lower()
    if group_text in ("drinkware", "mugs", "cups"):
        return "Mugs"
    if group_text in ("hats", "caps", "headwear"):
        return "Caps & Hats"
    text = f"{name or ''} {group or ''}".lower()
    rules = [
        ("Mugs", ["mug", "mugs", "coffee cup", "ceramic cup", "travel cup",
                  "tumbler", "drinkware"]),
        ("Caps & Hats", ["cap", "caps", "hat", "hats", "beanie", "snapback",
                         "trucker", "visor", "dad hat", "bucket hat",
                         "curved bill", "flat bill", "headwear"]),
        ("Hoodies", ["hoodie", "hooded sweatshirt"]),
        ("Long Sleeve", ["long sleeve", "long-sleeve"]),
        ("Sweatshirts", ["sweatshirt", "crewneck", "crew neck"]),
        ("Tank Tops", ["tank top", "tank"]),
        ("Stickers", ["sticker", "decal"]),
        ("Posters", ["poster", "canvas print", "art print"]),
        ("Phone Cases", ["phone case", "iphone case", "samsung case"]),
        ("Tote Bags", ["tote bag", "tote"]),
        ("T-Shirts", ["tee", "t-shirt", "t shirt", "shirt", "v-neck", "v neck", "kids", "youth"]),
    ]
    for label, keys in rules:
        if any(re.search(rf"(?<![a-z0-9]){re.escape(k)}(?![a-z0-9])", text) for k in keys):
            return label
    return "Other Products" if str(name or "").strip() else ""

def product_type(product):
    """Stored API default type, else Other Products (never guessed from title)."""
    value = str((product or {}).get("product_type") or "").strip()
    return value if value in PRODUCT_TYPE_ORDER else "Other Products"

def real_image_url(url):
    url=str(url or "").strip()
    low=url.lower()
    return url if url.startswith("https://") and not any(x in low for x in (
        "shirt_render","icon-thumbnails","placeholder","blank","c70e68423d5764448692ce57d5146f67")) and not ("pinimg.com" in low and low.split("?")[0].endswith(".gif")) else ""

def product_image(product):
    """Main real image, falling back to a real per-type mockup."""
    image=real_image_url((product or {}).get("image"))
    if image: return image
    for value in ((product or {}).get("images") or {}).values():
        image=real_image_url(value)
        if image: return image
    return ""

def product_types(product):
    """Available types with a matching mockup, default type first.

    A type is only advertised/filterable when its own mockup image exists,
    so Hoodies/Mugs/Caps filters never show another product's image.
    Pinterest-only products have one pin image and stay Other Products
    until ViralStyle API data supplies the real type(s).
    """
    images=(product or {}).get("images") or {}
    values=[]
    for value in [product_type(product)] + list((product or {}).get("product_types") or []):
        if value not in PRODUCT_TYPE_ORDER or value in values:
            continue
        if images:
            if real_image_url(images.get(value)):
                values.append(value)
        elif value==product_type(product) and product_image(product):
            values.append(value)
    return values or ["Other Products"]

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
    "statement", "couples", "the",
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

# --- Inclusion filter (2026-12-15 final rules) ---------------------------
# Include everything ONLINE with a real image (generic, profanity,
# politics, alcohol/weed) EXCEPT religion, LGBTQ themes, copyright IDs,
# broken/ended links, no-image products and duplicates.
CONTENT_BLOCKED = {
    # religion / occult / religious holidays and symbols
    "jesus", "christ", "christian", "church", "cross", "bible", "god",
    "allah", "muhammad", "prophet", "quran", "mosque", "synagogue",
    "torah", "rabbi", "pope", "pray", "prayer", "satan", "demon",
    "witch", "occult", "ouija", "halloween", "christmas", "santa", "easter",
    "heaven", "hell", "angel", "faith", "religion", "religious",
    "fallopians", "swastika", "klan",
    # LGBTQ themes
    "lgbt", "lgbtq", "gay", "lesbian", "bisexual", "transgender",
    "trans", "queer", "nonbinary", "non-binary", "genderqueer",
    "pansexual", "homosexual", "pride month", "rainbow pride",
    "gay pride", "trans pride",
}
def content_blocked(product):
    text = f"{product.get('title','')} {product.get('description','')}".lower()
    text = text.replace("santa fe", "").replace("cross-stitch", "").replace("cross stitch", "")
    return any(re.search(rf"(?<![a-z0-9]){re.escape(t)}(?![a-z0-9])", text)
               for t in CONTENT_BLOCKED)

def quality_reason(product, exclusions):
    """Return '' if included, else the final-rule exclusion reason."""
    if is_excluded(product, exclusions):
        return "excluded"
    if product_slug_from_url(product.get("url", "")) in set(exclusions.get("excluded_slugs", [])):
        return "excluded"
    if content_blocked(product):
        return "religion-or-lgbtq"
    if str(product.get("status") or "ONLINE").upper() != "ONLINE":
        return "broken-or-ended-link"
    if not product_image(product):
        return "no-real-image"
    return ""

def _keep_rank(product):
    status_rank={"ONLINE":0,"FAILED":1,"ENDED":2}.get(str(product.get("status") or "ONLINE").upper(),1)
    type_rank = PRODUCT_TYPE_ORDER.index(product_type(product)) if product_type(product) in PRODUCT_TYPE_ORDER else 99
    return (status_rank,
            0 if "front" in str(product_image(product)) else 1,
            -len(product_types(product)),
            -len([v for v in (product.get("images") or {}).values() if real_image_url(v)]),
            type_rank, float(product.get("price") or 999),
            -len(normalize_title(product.get("title", ""))))

def clean_products(products, exclusions):
    """Apply final rules and remove duplicate designs.

    Kept: every ONLINE product with a real image, including generic-title,
    offensive, political, alcohol and weed designs. Removed: religion,
    LGBTQ, copyright/excluded slugs, broken/ended links, no-real-image,
    and duplicate designs (identical core tokens or >=0.8 Jaccard /
    >=0.9 containment for meaningful titles). Generic titles such as
    "Nice shirt" are not treated as duplicates of each other because the
    campaigns carry different designs; blank/LGBTQ image cases are slug-
    excluded after visual audit.
    """
    removed, candidates = [], []
    seen_urls=set()
    for raw in products:
        p=dict(raw)
        p["image"]=product_image(p)
        reason = quality_reason(p, exclusions)
        url=str(p.get("url") or "")
        if not reason and url in seen_urls:
            reason="duplicate-url"
        if reason:
            removed.append((p, reason))
        else:
            seen_urls.add(url); candidates.append(p)
    parent=list(range(len(candidates)))
    def find(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]];i=parent[i]
        return i
    def union(i,j):
        ri,rj=find(i),find(j)
        if ri!=rj:parent[rj]=ri
    def types_overlap(i,j):
        a,b=set(product_types(candidates[i])),set(product_types(candidates[j]))
        return bool(a & b) or "Other Products" in a or "Other Products" in b
    token_sets=[design_tokens(p) for p in candidates]
    meaningful=[normalize_title(p.get("title","")) not in GENERIC_TITLES and len(tokens)>=2
                for p,tokens in zip(candidates,token_sets)]
    by_core={}
    for i,tokens in enumerate(token_sets):
        if meaningful[i]:by_core.setdefault(tuple(sorted(tokens)),[]).append(i)
    by_title={}
    for i,p in enumerate(candidates):
        by_title.setdefault(normalize_title(p.get("title","")),[]).append(i)
    for group in by_title.values():
        if len(group)>1 and any(candidates[i].get("source")!="pinterest-board" for i in group):
            for j in group[1:]:union(group[0],j)
    for group in by_core.values():
        for j in group[1:]:
            if types_overlap(group[0],j):union(group[0],j)
    index={}
    for i,tokens in enumerate(token_sets):
        if meaningful[i]:
            for t in tokens:index.setdefault(t,[]).append(i)
    compared=set()
    for ids in index.values():
        if len(ids)>60:continue
        for a_pos in range(len(ids)):
            for b_pos in range(a_pos+1,len(ids)):
                i,j=ids[a_pos],ids[b_pos]
                if (i,j) in compared or find(i)==find(j):continue
                compared.add((i,j))
                a,b=token_sets[i],token_sets[j]
                if min(len(a),len(b))<3 or not types_overlap(i,j):continue
                inter=len(a&b)
                if inter and (inter/len(a|b)>=0.8 or inter/min(len(a),len(b))>=0.9):
                    union(i,j)
    groups={}
    for i in range(len(candidates)):groups.setdefault(find(i),[]).append(i)
    kept=[]
    for group in groups.values():
        group.sort(key=lambda i:_keep_rank(candidates[i]))
        kept.append((group[0],candidates[group[0]]))
        for i in group[1:]:removed.append((candidates[i],"duplicate-design"))
    return [p for _,p in sorted(kept)], removed
