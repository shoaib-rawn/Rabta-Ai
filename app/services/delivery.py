import json
import re
from functools import lru_cache
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
SECTOR_PATTERN = re.compile(r"\b([a-i])\s*-?\s*(\d{1,2})(?!\d)")
ASK_STORE = "The store will confirm the delivery charge for this area on WhatsApp."

ALIASES = {
    "Bahria Town": ["bahria"],
    "DHA": ["dha", "defence"],
    "ISB Expressway": ["expressway"],
    "Commercial Market Saddar": ["commercial market", "saddar"],
    "Bhara Kahu": ["bhara kahu", "bara kahu", "barakahu"],
}
# "DHA Lahore" ko Islamabad wala DHA na samjho
OTHER_CITIES = {
    "lahore", "karachi", "faisalabad", "multan", "peshawar", "quetta", "sialkot",
    "gujranwala", "sargodha", "hyderabad", "bahawalpur", "abbottabad",
}


@lru_cache
def load_delivery(business):
    path = DATA_DIR / f"{business}_delivery.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def delivery_charge(business, address):
    data = load_delivery(business)
    text = " ".join(address.lower().split())
    if data is None:
        return {"fee": None, "area": None, "note": ASK_STORE}
    if set(re.findall(r"[a-z]+", text)) & OTHER_CITIES:
        return {"fee": None, "area": None, "note": data["other_cities"]}

    sectors = {f"{letter.upper()}-{int(number)}" for letter, number in SECTOR_PATTERN.findall(text)}
    matches = {}
    for zone in data["zones"]:
        for area in zone["areas"]:
            names = ALIASES.get(area, [area.lower()])
            if area in sectors or any(re.search(rf"\b{re.escape(name)}\b", text) for name in names):
                matches[area] = zone["fee"]

    # Kuch na mila, ya do alag charges mile: andaza nahi, dukaan se poochho
    if len(set(matches.values())) != 1:
        return {"fee": None, "area": None, "note": ASK_STORE}
    area, fee = next(iter(matches.items()))
    return {"fee": fee, "area": area, "note": None}
