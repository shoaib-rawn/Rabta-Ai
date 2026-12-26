from app.database import SessionLocal
from app.services.orders import OrderError, create_quote

db = SessionLocal()
try:
    quote = create_quote(db, "naturesfresh", "manual-check", [
        {"product_id": "TARAMIRA-OIL-250-ML", "quantity": 2},
        {"product_id": "DESI-GHEE-500-G", "quantity": 1},
    ])
    for line in quote["items"]:
        print(f'{line["name"]} {line["size"]} x {line["quantity"]} = Rs {line["line_total"]}')
    print(f'Total: Rs {quote["total"]}')

    create_quote(db, "naturesfresh", "manual-check", [{"product_id": "HERBAL-SHAMPOO", "quantity": 1}])
except OrderError as error:
    print("Problems:", error.problems)
finally:
    db.close()
