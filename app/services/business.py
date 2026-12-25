import json
import os
from functools import lru_cache
from pathlib import Path

BUSINESSES_DIR = Path(__file__).resolve().parent.parent / "businesses"

PUBLIC_FIELDS = (
    "id", "display_name", "tagline", "city", "address",
    "whatsapp", "website", "currency", "price_note", "is_demo",
)


@lru_cache
def load_business(business_id: str) -> dict:
    path = BUSINESSES_DIR / f"{business_id}.json"
    if not path.exists():
        raise FileNotFoundError(f"Business config not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def current_business() -> dict:
    return load_business(os.getenv("BUSINESS_NAME", "pakshop"))


def public_business_info() -> dict:
    business = current_business()
    return {field: business.get(field) for field in PUBLIC_FIELDS}
