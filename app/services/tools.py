import json
import os
import re
import traceback
from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.models import Order
from app.services.business import current_business
from app.services.catalog import category_counts, list_categories, list_products
from app.services.delivery import delivery_charge, load_delivery
from app.services.orders import (
    OrderError, create_quote, find_store_order, is_confirmation, latest_quote,
    order_status_dict,
    place_order as place_store_order,
)
from app.services.product_search import search_catalog
from app.services.rag import search_knowledge

ORDER_ID_PATTERN = re.compile(r"^ORD-\d{4}$")
STORE_ORDER_ID_PATTERN = re.compile(r"^NF-[A-Z0-9]{6}$")
MAX_QUERY_LENGTH = 300
DAMAGE_REPORT_WINDOW_DAYS = 2   # returns_and_refunds.md: "report it within 48 hours of delivery"
RETURN_WINDOW_DAYS = 7          # returns_and_refunds.md: "returned within 7 days of delivery"
MAX_BROWSE_ITEMS = 40
RATE_LIST_TIP = (
    "The full rate list with prices is in 'Browse the rate list' in the menu "
    "(the menu button on mobile), and it can be downloaded there."
)


# ---------- PakShop order tool (Day 3) ----------

def count_working_days(start, end):
    """Counts Monday to Friday days after start, up to and including end.
    Public holidays are not excluded."""
    days = 0
    current = start
    while current < end:
        current += timedelta(days=1)
        if current.weekday() < 5:
            days += 1
    return days


def normalize_order_id(raw_order_id: str) -> str:
    order_id = str(raw_order_id).strip().upper()
    if order_id.isdigit():
        order_id = f"ORD-{order_id}"
    return order_id


def get_order_status(db: Session, order_id: str) -> dict:
    normalized_id = normalize_order_id(order_id)

    if not ORDER_ID_PATTERN.match(normalized_id):
        return {
            "found": False,
            "error": "Invalid order ID format. Expected format: ORD-1234."
        }

    order = db.get(Order, normalized_id)

    if order is None:
        return {
            "found": False,
            "error": f"No order found with ID {normalized_id}."
        }

    result = {
        "found": True,
        "order_id": order.id,
        "product": order.product,
        "status": order.status,
        "order_date": order.order_date.isoformat(),
        "delivered_date": order.delivered_date.isoformat() if order.delivered_date else None,
    }

    if order.delivered_date:
        days_since = (date.today() - order.delivered_date).days
        result["days_from_order_to_delivery"] = (order.delivered_date - order.order_date).days
        result["working_days_from_order_to_delivery"] = count_working_days(
            order.order_date, order.delivered_date
        )
        result["days_since_delivery"] = days_since
        result["damage_report_window_open"] = days_since <= DAMAGE_REPORT_WINDOW_DAYS
        result["return_window_open"] = days_since <= RETURN_WINDOW_DAYS

    return result


# ---------- Policies (Day 4) ----------

def search_policies(db: Session, query: str) -> dict:
    query = str(query).strip()
    if not query or len(query) > MAX_QUERY_LENGTH:
        return {"found": False, "error": "Please provide a short search query."}

    business = os.getenv("BUSINESS_NAME", "pakshop")
    results = search_knowledge(db, business, query)

    if not results:
        return {"found": False, "message": "No relevant policy found for this question."}

    return {
        "found": True,
        "results": [
            {
                "source": item["source"],
                "heading": item["heading"],
                "text": item["text"],
                "score": item["score"],
            }
            for item in results
        ],
    }


# ---------- Catalog (Day 7, 8) ----------

def search_products(db: Session, query: str) -> dict:
    query = str(query).strip()
    if not query or len(query) > MAX_QUERY_LENGTH:
        return {"found": False, "error": "Please provide a short product name."}

    business = current_business()
    result = search_catalog(db, business["id"], query)
    if result.get("found"):
        result["price_note"] = business.get("price_note")
    return result


def browse_catalog(db: Session, category: str) -> dict:
    business = current_business()
    wanted = str(category or "").strip().lower()

    if not wanted:
        return {"categories": category_counts(db, business["id"]), "tip": RATE_LIST_TIP}

    names = list_categories(db, business["id"])
    match = next((name for name in names if name.lower() == wanted), None)
    if match is None:
        match = next((name for name in names if wanted in name.lower()), None)
    if match is None:
        return {"found": False, "categories": names, "tip": RATE_LIST_TIP}

    products = list_products(db, business["id"], category=match)
    return {
        "found": True,
        "category": match,
        "products": products[:MAX_BROWSE_ITEMS],
        "shortened": len(products) > MAX_BROWSE_ITEMS,
        "price_note": business.get("price_note"),
        "tip": RATE_LIST_TIP,
    }


# ---------- Delivery (Day 9) ----------

def get_delivery_charge(db: Session, area: str) -> dict:
    business = current_business()["id"]
    area = str(area or "").strip()[:250]
    if area:
        return delivery_charge(business, area)

    data = load_delivery(business)
    if data is None:
        return {"found": False, "message": "The store confirms delivery charges on WhatsApp."}
    return {"zones": data["zones"], "other_cities": data["other_cities"]}


# ---------- Store orders (Day 8, 9) ----------

def fix_do_quantity(items, message):
    """'taramira oil 250 ml do': aakhri 'do' = dena, 2 nahi."""
    words = re.findall(r"\d+|[a-z]+", (message or "").lower())
    means_give = bool(words) and words[-1] == "do" and words.count("do") == 1
    if not means_give or {"2", "two"} & set(words):
        return items
    if isinstance(items, list) and len(items) == 1 and isinstance(items[0], dict):
        if items[0].get("quantity") == 2:
            return [{**items[0], "quantity": 1}]
    return items


def already_confirmed(db, business, context, items):
    """Customer ne isi quote par 'haan' keh diya: naya quote nahi, order banao."""
    message = context.get("last_user_message", "")
    started = context.get("turn_started_at")
    quote = latest_quote(db, business, context["session_id"])
    if not started or quote is None or quote.order_id or not quote.address:
        return False
    if quote.created_at >= started or quote.expires_at < started:
        return False
    if len(message) > 40 or not is_confirmation(message):
        return False

    saved = {line["product_id"]: line["quantity"] for line in json.loads(quote.items)}
    asked = {
        str(item.get("product_id", "")).upper(): item.get("quantity")
        for item in items if isinstance(item, dict)
    }
    return saved == asked


def prepare_order(db: Session, context: dict, items: list, address: str = "") -> dict:
    business = current_business()["id"]
    items = fix_do_quantity(items, context.get("last_user_message", ""))
    if already_confirmed(db, business, context, items):
        return {
            "already_confirmed": True,
            "next_step": "The customer confirmed this quote. Call place_order now.",
        }
    try:
        return create_quote(db, business, context["session_id"], items, address=address or None)
    except OrderError as error:
        return {"error": "The order could not be prepared.", "problems": error.problems}


def place_order(db: Session, context: dict, customer_name: str, phone: str) -> dict:
    business = current_business()["id"]
    try:
        return place_store_order(
            db, business, context["session_id"], None,
            customer_name, phone, context.get("last_user_message", ""),
            confirmed_after=context.get("turn_started_at"),
            require_address=True,
        )
    except OrderError as error:
        return {"error": "The order was not placed.", "problems": error.problems}


def get_store_order(db: Session, order_id: str) -> dict:
    order_id = str(order_id).strip().upper()
    if not STORE_ORDER_ID_PATTERN.match(order_id):
        return {
            "found": False,
            "error": "Order IDs start with NF- followed by 6 letters or numbers.",
        }

    order = find_store_order(db, current_business()["id"], order_id)
    if order is None:
        return {"found": False, "error": "No order was found with this ID."}
    return order_status_dict(order)


# ---------- Tool schemas ----------

ORDER_STATUS_TOOL = {
    "type": "function",
    "name": "get_order_status",
    "description": (
        "Look up the current status of a PakShop order by its order ID. "
        "Use this whenever the customer asks about a specific order, delivery or shipment. "
        "Returns the product, status, order date, delivered date, "
        "days_from_order_to_delivery, working_days_from_order_to_delivery, "
        "days_since_delivery, damage_report_window_open and return_window_open."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "order_id": {
                "type": "string",
                "description": "The order ID given by the customer, for example ORD-1001."
            }
        },
        "required": ["order_id"],
        "additionalProperties": False
    },
    "strict": True
}

SEARCH_POLICIES_TOOL = {
    "type": "function",
    "name": "search_policies",
    "description": (
        "Search the store's official policy and information documents, for example returns, "
        "refunds, warranty, payments, grinding charges or how products are made. Use this for "
        "questions about rules or time limits when the answer is not in your instructions. "
        "Returns the most relevant sections with their source file."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": (
                    "A short search query IN ENGLISH describing what the customer wants to know, "
                    "for example 'return policy' or 'grinding charges'."
                )
            }
        },
        "required": ["query"],
        "additionalProperties": False
    },
    "strict": True
}

SEARCH_PRODUCTS_TOOL = {
    "type": "function",
    "name": "search_products",
    "description": (
        "Search the store's current rate list for products, sizes, prices and stock. "
        "Use this for ANY question about one product or its price. Pass the customer's own words, "
        "including the size if they gave one, for example 'taramira oil 250 ml', "
        "'sarson ka tel 1 litre' or 'aadha kilo desi ghee'. Returns matching products with "
        "product_id, size, price and in_stock, whether the requested size was found, and a price note."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "The customer's product words, with the size if given."
            }
        },
        "required": ["query"],
        "additionalProperties": False
    },
    "strict": True
}

BROWSE_CATALOG_TOOL = {
    "type": "function",
    "name": "browse_catalog",
    "description": (
        "List the store's product categories, or the products in one category. Use it when the "
        "customer asks for the whole rate list, all products, all prices, all stock, or a category "
        "like 'spices', 'oils' or 'dry fruits'. Use an empty category to get all categories with "
        "their product counts."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "category": {
                "type": "string",
                "description": "A category name, or an empty string for all categories."
            }
        },
        "required": ["category"],
        "additionalProperties": False
    },
    "strict": True
}

DELIVERY_CHARGE_TOOL = {
    "type": "function",
    "name": "get_delivery_charge",
    "description": (
        "Get the delivery charge for an area or address. Use an empty area for the full list. "
        "If fee is null, tell the customer what the note says."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "area": {
                "type": "string",
                "description": "Area or address, for example 'G-9/4', or an empty string."
            }
        },
        "required": ["area"],
        "additionalProperties": False
    },
    "strict": True
}

PREPARE_ORDER_TOOL = {
    "type": "function",
    "name": "prepare_order",
    "description": (
        "Prepare an order quote. Use ONLY after search_products gave the exact product_id for "
        "each item. The store calculates prices, delivery and the total. Nothing is ordered yet. "
        "When the customer gives their address, call it again with the same items and the address."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "items": {
                "type": "array",
                "description": "Products and quantities, for example [{\"product_id\": \"TARAMIRA-OIL-250-ML\", \"quantity\": 2}].",
                "items": {
                    "type": "object",
                    "properties": {
                        "product_id": {"type": "string"},
                        "quantity": {
                            "type": "integer",
                            "description": (
                                "The number the customer clearly asked for. Use 1 if they did not "
                                "give a number. In Roman Urdu, 'do' or 'de do' at the END of a "
                                "request means 'give', not 2."
                            )
                        }
                    },
                    "required": ["product_id", "quantity"],
                    "additionalProperties": False
                }
            },
            "address": {
                "type": "string",
                "description": (
                    "Full delivery address in the customer's own words, or an empty string "
                    "if they have not given it yet."
                )
            }
        },
        "required": ["items", "address"],
        "additionalProperties": False
    },
    "strict": True
}

PLACE_ORDER_TOOL = {
    "type": "function",
    "name": "place_order",
    "description": (
        "Place the order for the latest quote in this chat. Call it only when the customer has "
        "seen the final total and then clearly confirmed ('haan', 'ji', 'confirm'). Use the name "
        "and mobile number they gave earlier in the chat. You do not need a quote ID. "
        "If the result has problems, explain them to the customer."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "customer_name": {"type": "string"},
            "phone": {"type": "string", "description": "Pakistani mobile number, like 03001234567."}
        },
        "required": ["customer_name", "phone"],
        "additionalProperties": False
    },
    "strict": True
}

GET_STORE_ORDER_TOOL = {
    "type": "function",
    "name": "get_store_order",
    "description": (
        "Look up a Nature's Fresh order by its order ID (NF- followed by 6 letters or numbers) "
        "to tell the customer its status. Returns the status, items and total."
    ),
    "parameters": {
        "type": "object",
        "properties": {"order_id": {"type": "string"}},
        "required": ["order_id"],
        "additionalProperties": False
    },
    "strict": True
}


# ---------- Registry ----------

TOOLS = [
    ORDER_STATUS_TOOL, SEARCH_POLICIES_TOOL, SEARCH_PRODUCTS_TOOL, BROWSE_CATALOG_TOOL,
    DELIVERY_CHARGE_TOOL, PREPARE_ORDER_TOOL, PLACE_ORDER_TOOL, GET_STORE_ORDER_TOOL,
]

TOOL_FUNCTIONS = {
    "get_order_status": get_order_status,
    "search_policies": search_policies,
    "search_products": search_products,
    "browse_catalog": browse_catalog,
    "get_delivery_charge": get_delivery_charge,
    "prepare_order": prepare_order,
    "place_order": place_order,
    "get_store_order": get_store_order,
}

CONTEXT_TOOLS = {"prepare_order", "place_order"}


def business_tools():
    allowed = set(current_business().get("tools", []))
    return [tool for tool in TOOLS if tool["name"] in allowed]


def run_tool(name: str, raw_arguments: str, db: Session, context: dict | None = None) -> dict:
    allowed = {tool["name"] for tool in business_tools()}
    tool_function = TOOL_FUNCTIONS.get(name)

    if tool_function is None or name not in allowed:
        return {"error": f"Unknown tool: {name}"}

    try:
        arguments = json.loads(raw_arguments)
        if name in CONTEXT_TOOLS:
            if not context or not context.get("session_id"):
                return {"error": "This tool needs a chat session."}
            return tool_function(db, context, **arguments)
        return tool_function(db, **arguments)
    except Exception:
        # Poori tafseel sirf server ke log mein, AI ko sirf aam paigham
        print(f"[TOOL ERROR] {name} failed:")
        traceback.print_exc()
        return {"error": "The tool could not be run. Please try again later."}
