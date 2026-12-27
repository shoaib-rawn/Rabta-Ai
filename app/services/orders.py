import json
import re
import secrets
import uuid
from datetime import datetime, timedelta

from sqlalchemy.exc import IntegrityError

from app.models import OrderQuote, Product, StoreOrder, StoreOrderItem
from app.services.catalog import size_label
from app.services.delivery import delivery_charge

# ---------- Constants ----------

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
RECEIPT_NOTE = "This is an order confirmation, not a tax invoice."

ORDER_ID_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
PHONE_PATTERN = re.compile(r"^03\d{9}$")
CONFIRM_WORDS = {
    "haan", "han", "haa", "ji", "jee", "yes", "yeah", "confirm", "confirmed",
    "ok", "okay", "theek", "thik", "done", "bilkul", "kardo",
    "ہاں", "جی", "ٹھیک", "کنفرم",
}
NEGATIVE_WORDS = {"nahi", "nahin", "no", "not", "mat", "cancel", "ruko", "wait", "نہیں", "مت"}
# "House No 12" wala "no" inkaar nahi hai
ADDRESS_NO_PATTERN = re.compile(
    r"\b(house|flat|street|plot|shop|gali|makan|ghar|block|road|h|st)\.?\s*no\b"
)


class OrderError(ValueError):
    def __init__(self, problems):
        super().__init__("; ".join(problems))
        self.problems = problems


# ---------- Status ----------

def can_transition(current: str, new: str) -> bool:
    return new in ALLOWED_TRANSITIONS.get(current, set())


# ---------- Customer details ----------

def is_confirmation(message):
    text = ADDRESS_NO_PATTERN.sub(" ", (message or "").lower())
    words = set(re.findall(r"[^\W\d_]+", text))
    if words & NEGATIVE_WORDS:
        return False
    return bool(words & CONFIRM_WORDS) or "kar do" in text


def normalize_phone(raw):
    digits = re.sub(r"\D", "", str(raw or ""))
    if digits.startswith("0092"):
        digits = "0" + digits[4:]
    elif digits.startswith("92"):
        digits = "0" + digits[2:]
    if not PHONE_PATTERN.match(digits):
        raise OrderError(["Phone number must be a Pakistani mobile number like 03001234567."])
    return digits


def clean_name(raw):
    name = " ".join(str(raw or "").split())
    if not 2 <= len(name) <= 80:
        raise OrderError(["Please share a name between 2 and 80 characters."])
    return name


def clean_address(raw):
    address = " ".join(str(raw or "").split())
    if not 10 <= len(address) <= 250:
        raise OrderError(["Please share the full address with house, street and area."])
    return address


def mask_phone(phone):
    return f"{phone[:4]}•••{phone[-4:]}"


# ---------- Quote ----------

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


def create_quote(db, business, session_id, items, address=None):
    address = clean_address(address) if address else None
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

    # Pata diya ho to delivery charge code se. Ilaqa na mile to fee None, andaza nahi
    items_total = sum(line["line_total"] for line in lines)
    delivery = delivery_charge(business, address) if address else None
    fee = delivery["fee"] if delivery else None
    total = items_total + (fee or 0)

    # Sirf aakhri quote zinda: is chat ke purane ADHOORE quotes mita do
    db.query(OrderQuote).filter(
        OrderQuote.business == business,
        OrderQuote.session_id == session_id,
        OrderQuote.order_id.is_(None),
    ).delete(synchronize_session=False)

    quote = OrderQuote(
        id=str(uuid.uuid4()),
        business=business,
        session_id=session_id,
        items=json.dumps(lines),
        total=total,
        address=address,
        delivery_fee=fee,
        expires_at=datetime.utcnow() + timedelta(minutes=QUOTE_MINUTES),
    )
    db.add(quote)
    db.commit()

    return {
        "quote_id": quote.id,
        "items": lines,
        "items_total": items_total,
        "delivery_area": delivery["area"] if delivery else None,
        "delivery_fee": fee,
        "total": total,
        "address_needed": address is None,
        "expires_in_minutes": QUOTE_MINUTES,
        "delivery_note": delivery["note"] if delivery else DELIVERY_NOTE,
    }


def latest_quote(db, business, session_id):
    base = db.query(OrderQuote).filter(
        OrderQuote.business == business,
        OrderQuote.session_id == session_id,
    )

    # Har chat mein zyada se zyada EK adhoora quote hota hai (create_quote baqi mita deta hai)
    open_quote = base.filter(OrderQuote.order_id.is_(None)).first()
    if open_quote is not None:
        return open_quote

    # Koi adhoora nahi: aakhri istemal hua quote ("already placed" batane ke liye)
    return base.order_by(OrderQuote.created_at.desc()).first()


# ---------- Order ----------

def new_order_id(db):
    for _ in range(5):
        order_id = "NF-" + "".join(secrets.choice(ORDER_ID_ALPHABET) for _ in range(6))
        if db.get(StoreOrder, order_id) is None:
            return order_id
    raise RuntimeError("Could not create a unique order ID")


def order_to_dict(order, already_placed=False):
    # Pata yahan jaan boojh kar nahi: ye nateeja AI ko jata hai
    return {
        "order_id": order.id,
        "status": order.status,
        "items": [
            {
                "name": item.name,
                "size": item.size,
                "unit_price": item.unit_price,
                "quantity": item.quantity,
                "line_total": item.line_total,
            }
            for item in order.items
        ],
        "items_total": order.total - (order.delivery_fee or 0),
        "delivery_fee": order.delivery_fee,
        "total": order.total,
        "customer_name": order.customer_name,
        "phone": mask_phone(order.phone),
        "created_at": order.created_at.isoformat() if order.created_at else None,
        "delivery_note": DELIVERY_NOTE if order.delivery_fee is None else None,
        "already_placed": already_placed,
    }


def place_order(db, business, session_id, quote_id, customer_name, phone, last_user_message,
                confirmed_after=None, require_address=False):
    # Quote ID diya ho to wahi, warna is chat ka aakhri quote (server yaad rakhta hai)
    if quote_id:
        quote = db.get(OrderQuote, str(quote_id))
    else:
        quote = latest_quote(db, business, session_id)

    if quote is None or quote.business != business or quote.session_id != session_id:
        raise OrderError(["No order has been prepared in this chat yet. Prepare the order first."])

    if quote.order_id:
        # Wahi quote ID dobara (retry): wahi order wapis (idempotency)
        if quote_id:
            return order_to_dict(db.get(StoreOrder, quote.order_id), already_placed=True)
        # Bina quote ID ke: ye NAYI darkhwast hai, purana order kabhi wapis nahi
        raise OrderError([
            f"Order {quote.order_id} from the last quote is already placed. "
            "Nothing new was ordered. To order more, prepare a new order first."
        ])

    if require_address and not quote.address:
        raise OrderError(["Ask for the full delivery address, then prepare the order again."])

    # Tasdeeq quote ke BAAD aani chahiye: customer ne total dekh kar "haan" kaha ho
    if confirmed_after and quote.created_at >= confirmed_after:
        raise OrderError(["Show this total to the customer first, then ask them to confirm."])

    if not is_confirmation(last_user_message):
        raise OrderError([
            "The customer has not confirmed yet. Show the total and ask them to confirm."
        ])

    if quote.expires_at < datetime.utcnow():
        raise OrderError(["This quote has expired. Prepare the order again to get current prices."])

    name = clean_name(customer_name)
    phone_number = normalize_phone(phone)

    lines = json.loads(quote.items)
    product_ids = [line["product_id"] for line in lines]
    products = {
        product.id: product
        for product in db.query(Product)
        .filter(Product.business == business, Product.id.in_(product_ids))
        .all()
    }
    unavailable = [
        line["name"] for line in lines
        if not (products.get(line["product_id"]) and products[line["product_id"]].in_stock)
    ]
    if unavailable:
        raise OrderError([f"{item}: no longer in stock. Prepare the order again." for item in unavailable])

    order = StoreOrder(
        id=new_order_id(db),
        business=business,
        session_id=session_id,
        quote_id=quote.id,
        customer_name=name,
        phone=phone_number,
        address=quote.address,
        delivery_fee=quote.delivery_fee,
        total=quote.total,
        status="pending",
    )
    order.items = [
        StoreOrderItem(
            product_id=line["product_id"],
            name=line["name"],
            size=line["size"],
            unit_price=line["unit_price"],
            quantity=line["quantity"],
            line_total=line["line_total"],
        )
        for line in lines
    ]
    quote.order_id = order.id
    db.add(order)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = db.query(StoreOrder).filter(StoreOrder.quote_id == quote.id).first()
        if existing is None:
            raise
        return order_to_dict(existing, already_placed=True)

    return order_to_dict(order)


# ---------- Status lookup and receipt ----------

def find_store_order(db, business, order_id):
    order = db.get(StoreOrder, order_id)
    if order is None or order.business != business:
        return None
    return order


def order_status_dict(order):
    return {
        "found": True,
        "order_id": order.id,
        "status": order.status,
        "items": [
            {"name": item.name, "size": item.size, "quantity": item.quantity}
            for item in order.items
        ],
        "total": order.total,
        "created_at": order.created_at.isoformat() if order.created_at else None,
        "updated_at": order.updated_at.isoformat() if order.updated_at else None,
    }


def receipt_dict(order, business):
    data = order_to_dict(order)
    data.pop("already_placed", None)
    data["address"] = order.address   # sirf order wali chat ki receipt mein
    data["store"] = {
        "name": business["display_name"],
        "address": business.get("address"),
        "website": business.get("website"),
    }
    data["note"] = RECEIPT_NOTE
    return data
