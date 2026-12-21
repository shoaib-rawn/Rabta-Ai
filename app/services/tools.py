import re
import json
from sqlalchemy.orm import Session

from app.models import Order

ORDER_ID_PATTERN = re.compile(r"^ORD-\d{4}$")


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
        result["delivery_days"] = (order.delivered_date - order.order_date).days

    return result
ORDER_STATUS_TOOL = {
    "type": "function",
    "name": "get_order_status",
    "description": (
        "Look up the current status of a PakShop order by its order ID. "
        "Use this whenever the customer asks about a specific order, delivery or shipment. "
        "Returns the product, status, order date, delivered date and delivery days."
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

TOOLS = [ORDER_STATUS_TOOL]
TOOL_FUNCTIONS = {
    "get_order_status": get_order_status,
}


def run_tool(name: str, raw_arguments: str, db: Session) -> dict:
    tool_function = TOOL_FUNCTIONS.get(name)

    if tool_function is None:
        return {"error": f"Unknown tool: {name}"}

    try:
        arguments = json.loads(raw_arguments)
        return tool_function(db, **arguments)
    except Exception:
        return {"error": "The tool could not be run. Please try again later."}
