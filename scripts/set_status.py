import sys

from app.database import SessionLocal
from app.models import StoreOrder
from app.services.orders import can_transition

order_id, new_status = sys.argv[1].upper(), sys.argv[2].lower()

db = SessionLocal()
try:
    order = db.get(StoreOrder, order_id)
    if order is None:
        print(f"{order_id}: not found")
    elif not can_transition(order.status, new_status):
        print(f"Not allowed: {order.status} -> {new_status}")
    else:
        order.status = new_status
        db.commit()
        print(f"{order_id}: {new_status}")
finally:
    db.close()
