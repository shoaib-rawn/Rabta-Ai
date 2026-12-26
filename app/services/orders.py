import json
import uuid
from datetime import datetime, timedelta

from app.models import OrderQuote, Product
from app.services.catalog import size_label

ORDER_STATUSES = ("pending", "confirmed", "shipped", "delivered", "cancelled")

ALLOWED_TRANSITIONS = {
    "pending": {"confirmed", "cancelled"},
    "confirmed": {"shipped", "cancelled"},
    "shipped": {"delivered"},
    "delivered": set(),
    "cancelled": set(),
}

MAX_ITEMS = 10
MAX_QUANTITY = 20
QUOTE_MINUTES = 15
DELIVERY_NOTE = "Delivery charges, if any, will be confirmed by the store on WhatsApp."


class OrderError(ValueError):
    def __init__(self, problems):
        super().__init__("; ".join(problems))
        self.problems = problems


def can_transition(current: str, new: str) -> bool:
    return new in ALLOWED_TRANSITIONS.get(current, set())


def _merge_items(items):
    if not isinstance(items, list) or not items:
        raise OrderError(["Add at least one product to the order."])

    merged = {}
    for item in items:
        if not isinstance(item, dict):
            raise OrderError(["Each item needs a product_id and a quantity."])

        product_id = str(item.get("product_id", "")).strip().upper()
        quantity = item.get("quantity")

        if not product_id:
            raise OrderError(["Each item needs a product_id."])
        if not isinstance(quantity, int) or isinstance(quantity, bool):
            raise OrderError([f"{product_id}: quantity must be a whole number."])

        merged[product_id] = merged.get(product_id, 0) + quantity

    if len(merged) > MAX_ITEMS:
        raise OrderError([f"An order can have at most {MAX_ITEMS} different products."])
    return merged


def create_quote(db, business, session_id, items):
    merged = _merge_items(items)
    products = {
        product.id: product
        for product in db.query(Product)
        .filter(Product.business == business, Product.id.in_(list(merged)))
        .all()
    }

    problems, lines = [], []
    for product_id, quantity in merged.items():
        product = products.get(product_id)
        if product is None:
            problems.append(f"{product_id}: not in the current rate list.")
            continue
        if not product.in_stock or product.price is None:
            problems.append(f"{product.name} ({size_label(product) or 'no size'}): out of stock.")
            continue
        if not 1 <= quantity <= MAX_QUANTITY:
            problems.append(f"{product.name}: quantity must be between 1 and {MAX_QUANTITY}.")
            continue

        lines.append({
            "product_id": product.id,
            "name": product.name,
            "size": size_label(product),
            "unit_price": product.price,
            "quantity": quantity,
            "line_total": product.price * quantity,
        })

    if problems:
        raise OrderError(problems)

    total = sum(line["line_total"] for line in lines)
    quote = OrderQuote(
        id=str(uuid.uuid4()),
        business=business,
        session_id=session_id,
        items=json.dumps(lines),
        total=total,
        expires_at=datetime.utcnow() + timedelta(minutes=QUOTE_MINUTES),
    )
    db.add(quote)
    db.commit()

    return {
        "quote_id": quote.id,
        "items": lines,
        "total": total,
        "expires_in_minutes": QUOTE_MINUTES,
        "delivery_note": DELIVERY_NOTE,
    }
