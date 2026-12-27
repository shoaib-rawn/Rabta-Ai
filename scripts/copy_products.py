from sqlalchemy import create_engine, func, insert, select

from app.database import engine
from app.models import Product

if engine.dialect.name != "postgresql":
    raise SystemExit("DATABASE_URL is not PostgreSQL. Check .env")

table = Product.__table__
with create_engine("sqlite:///./chatbot.db").connect() as source:
    rows = [dict(row) for row in source.execute(select(table)).mappings()]

with engine.begin() as target:
    if target.execute(select(func.count()).select_from(table)).scalar():
        raise SystemExit("Neon already has products. Nothing copied.")
    if rows:
        target.execute(insert(table), rows)

print(f"Copied {len(rows)} products to Neon")
