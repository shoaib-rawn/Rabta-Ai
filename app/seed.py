from datetime import date

from app.database import Base, SessionLocal, engine
from app.models import Order

SAMPLE_ORDERS = [
    Order(id="ORD-1001", customer_name="Ahmed", product="Wireless Keyboard",
          status="delivered", order_date=date(2026, 12, 1), delivered_date=date(2026, 12, 9)),
    Order(id="ORD-1002", customer_name="Sara", product="Bluetooth Headphones",
          status="shipped", order_date=date(2026, 12, 15), delivered_date=None),
    Order(id="ORD-1003", customer_name="Bilal", product="USB-C Charger",
          status="pending", order_date=date(2026, 12, 20), delivered_date=None),
    Order(id="ORD-1004", customer_name="Ayesha", product="Laptop Stand",
          status="cancelled", order_date=date(2026, 12, 10), delivered_date=None),
]


def seed_orders():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        added = 0
        for order in SAMPLE_ORDERS:
            if db.get(Order, order.id) is None:
                db.add(order)
                added += 1
        db.commit()
        print(f"Seed complete: {added} new orders added.")
    finally:
        db.close()


if __name__ == "__main__":
    seed_orders()
