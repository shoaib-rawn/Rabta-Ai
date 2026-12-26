import json
import os
import re
from datetime import date, timedelta
from app.services.business import current_business
from app.services.product_search import search_catalog
from sqlalchemy.orm import Session
import re

from app.services.orders import (
    OrderError, create_quote, find_store_order, order_status_dict,
    place_order as place_store_order,
)
from app.models import Order
from app.services.rag import search_knowledge

ORDER_ID_PATTERN = re.compile(r"^ORD-\d{4}$")
MAX_QUERY_LENGTH = 300
DAMAGE_REPORT_WINDOW_DAYS = 2   # returns_and_refunds.md: "report it within 48 hours of delivery"
RETURN_WINDOW_DAYS = 7          # returns_and_refunds.md: "returned within 7 days of delivery"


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
def search_products(db: Session, query: str) -> dict:
    query = str(query).strip()
    if not query or len(query) > MAX_QUERY_LENGTH:
        return {"found": False, "error": "Please provide a short product name."}

    business = current_business()
    result = search_catalog(db, business["id"], query)
    if result.get("found"):
        result["price_note"] = business.get("price_note")
    return result
STORE_ORDER_ID_PATTERN = re.compile(r"^NF-[A-Z0-9]{6}$")


def prepare_order(db: Session, context: dict, items: list) -> dict:
    business = current_business()["id"]
    try:
        return create_quote(db, business, context["session_id"], items)
    except OrderError as error:
        return {"error": "The order could not be prepared.", "problems": error.problems}


def place_order(db: Session, context: dict, customer_name: str, phone: str) -> dict:
    business = current_business()["id"]
    try:
        return place_store_order(
            db, business, context["session_id"], None,
            customer_name, phone, context.get("last_user_message", ""),
        )
    except OrderError as error:
        return {"error": "The order was not placed.", "problems": error.problems}


def get_store_order(db: Session, order_id: str) -> dict:
    order_id = str(order_id).strip().upper()
    if not STORE_ORDER_ID_PATTERN.match(order_id):
        return {"found": False, "error": "Order IDs look like NF-7K3Q9A."}

    order = find_store_order(db, current_business()["id"], order_id)
    if order is None:
        return {"found": False, "error": "No order was found with this ID."}
    return order_status_dict(order)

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
        "Search PakShop's official policy documents about returns, refunds, warranty, "
        "shipping, delivery charges and payments. Use this for any question about rules, "
        "policies, time limits, charges or payment methods, especially when the answer "
        "is not in your instructions. Returns the most relevant policy sections with their source file."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": (
                    "A short search query IN ENGLISH describing what the customer wants to know, "
                    "for example 'free delivery threshold' or 'warranty period for electronics'."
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
        "Use this for ANY question about a product or its price. Pass the customer's own words, "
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
PREPARE_ORDER_TOOL = {
    "type": "function",
    "name": "prepare_order",
    "description": (
        "Prepare an order quote. Use ONLY after search_products gave the exact product_id for "
        "each item and the customer told you the quantity. The store calculates the prices and "
        "the total. Nothing is saved as an order yet. Show the returned items and total to the "
        "customer, then ask for their name, Pakistani mobile number and confirmation."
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
                        "quantity": {"type": "integer"}
                    },
                    "required": ["product_id", "quantity"],
                    "additionalProperties": False
                }
            }
        },
        "required": ["items"],
        "additionalProperties": False
    },
    "strict": True
}

PLACE_ORDER_TOOL = {
    "type": "function",
    "name": "place_order",
    "description": (
        "Place the order for the latest quote prepared in this chat. Call it as soon as the "
        "customer has given their name and Pakistani mobile number AND clearly confirmed "
        "(for example 'haan', 'ji', 'confirm'). They may give all three in one message, like "
        "'Bilal 03001234567 haan'. The store remembers the quote; you do not need a quote ID. "
        "If the result has already_placed true, just share the order ID. "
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
        "Look up a Nature's Fresh order by its order ID (like NF-7K3Q9A) to tell the customer "
        "its status. Returns the status, items and total."
    ),
    "parameters": {
        "type": "object",
        "properties": {"order_id": {"type": "string"}},
        "required": ["order_id"],
        "additionalProperties": False
    },
    "strict": True
}
TOOLS = [
    ORDER_STATUS_TOOL, SEARCH_POLICIES_TOOL, SEARCH_PRODUCTS_TOOL,
    PREPARE_ORDER_TOOL, PLACE_ORDER_TOOL, GET_STORE_ORDER_TOOL,
]

TOOL_FUNCTIONS = {
    "get_order_status": get_order_status,
    "search_policies": search_policies,
    "search_products": search_products,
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
        return {"error": "The tool could not be run. Please try again later."}
