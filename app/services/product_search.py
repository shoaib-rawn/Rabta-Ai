import re

from app.models import Product
from app.services.catalog import product_to_dict

UNIT_ALIASES = {
    "ml": "ML",
    "l": "L", "ltr": "L", "liter": "L", "liters": "L", "litre": "L", "litres": "L",
    "g": "G", "gm": "G", "gms": "G", "gram": "G", "grams": "G",
    "kg": "KG", "kilo": "KG", "kilogram": "KG",
}
TO_BASE = {"ML": ("ML", 1), "L": ("ML", 1000), "G": ("G", 1), "KG": ("G", 1000)}

SIZE_PATTERN = re.compile(
    r"(\d+(?:\.\d+)?)\s*(ml|ltr|litres|litre|liters|liter|l|gms|grams|gram|gm|g|kilogram|kilo|kg)\b"
)
WORD_SIZES = {
    "aadha kilo": (500, "G"), "adha kilo": (500, "G"), "half kilo": (500, "G"),
    "aadha litre": (500, "ML"), "adha litre": (500, "ML"), "half litre": (500, "ML"),
    "pao": (250, "G"), "paao": (250, "G"),
    "kilo": (1000, "G"), "litre": (1000, "ML"), "liter": (1000, "ML"),
}
STOP_WORDS = {
    "ka", "ki", "ke", "de", "do", "dein", "dena", "chahiye", "mujhe", "kitne", "kitna",
    "kitni", "hai", "hain", "kya", "aur", "wala", "wali", "ek", "price", "qeemat", "rate",
    "the", "of", "please", "plz", "how", "much", "is",
}


def parse_size(text):
    lowered = text.lower()
    match = SIZE_PATTERN.search(lowered)
    if match:
        value = float(match.group(1))
        base_unit, factor = TO_BASE[UNIT_ALIASES[match.group(2)]]
        rest = lowered[:match.start()] + " " + lowered[match.end():]
        return value * factor, base_unit, rest

    for phrase, (value, base_unit) in WORD_SIZES.items():
        if re.search(rf"\b{re.escape(phrase)}\b", lowered):
            return float(value), base_unit, re.sub(rf"\b{re.escape(phrase)}\b", " ", lowered)

    return None, None, lowered


def product_base_size(product):
    if product.size_value is None:
        return None
    base_unit, factor = TO_BASE[product.size_unit]
    return product.size_value * factor, base_unit


def format_base_size(value, unit):
    if value is None:
        return None
    if value >= 1000 and value % 1000 == 0:
        return f"{int(value // 1000)} {'L' if unit == 'ML' else 'KG'}"
    return f"{int(value) if float(value).is_integer() else value} {unit}"


def tokenize(text):
    words = re.findall(r"[^\W\d_]+", text.lower())
    return [word for word in words if len(word) > 1 and word not in STOP_WORDS]


def search_catalog(db, business, query, limit=10):
    size_value, size_unit, rest = parse_size(query)
    words = tokenize(rest)
    if not words:
        return {"found": False, "message": "Please tell me which product you are looking for."}

    products = db.query(Product).filter(Product.business == business).all()
    scored = []
    for product in products:
        haystack = f"{product.name} {product.aliases} {product.category}".lower()
        score = sum(1 for word in words if word in haystack)
        if score:
            scored.append((score, product))

    if not scored:
        return {"found": False, "message": "This product is not in the current rate list."}

    best = max(score for score, _ in scored)
    candidates = [product for score, product in scored if score == best]

    size_matched = None
    if size_value is not None:
        same_size = [p for p in candidates if product_base_size(p) == (size_value, size_unit)]
        size_matched = bool(same_size)
        if same_size:
            candidates = same_size

    candidates.sort(key=lambda p: (p.name, p.price or 0))
    return {
        "found": True,
        "requested_size": format_base_size(size_value, size_unit),
        "size_matched": size_matched,
        "matches": [product_to_dict(p) for p in candidates[:limit]],
    }
