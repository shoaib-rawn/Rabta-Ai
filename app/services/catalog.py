import csv
import io
import re

from sqlalchemy import func, or_

from app.models import Product

REQUIRED_COLUMNS = (
    "product_id", "name", "category", "size_value",
    "size_unit", "price", "in_stock", "aliases",
)
VALID_UNITS = {"ML", "L", "G", "KG"}
PRODUCT_ID_PATTERN = re.compile(r"^[A-Z0-9]+(-[A-Z0-9]+)*$")
MAX_ERRORS_SHOWN = 20


class CatalogError(ValueError):
    pass


# ---------- CSV parsing and import ----------

def _parse_row(raw):
    problems = []
    product_id = (raw.get("product_id") or "").strip().upper()
    name = (raw.get("name") or "").strip()
    category = (raw.get("category") or "").strip()
    size_value_raw = (raw.get("size_value") or "").strip()
    size_unit = (raw.get("size_unit") or "").strip().upper()
    price_raw = (raw.get("price") or "").strip()
    in_stock_raw = (raw.get("in_stock") or "").strip().lower()
    aliases = (raw.get("aliases") or "").strip()

    if not PRODUCT_ID_PATTERN.match(product_id):
        problems.append("product_id must look like TARAMIRA-OIL-250-ML")
    if not name:
        problems.append("name is empty")
    if not category:
        problems.append("category is empty")
    if in_stock_raw not in {"yes", "no"}:
        problems.append("in_stock must be yes or no")
    in_stock = in_stock_raw == "yes"

    price = None
    if price_raw:
        if price_raw.isdigit() and int(price_raw) > 0:
            price = int(price_raw)
        else:
            problems.append("price must be a whole number above 0")
    elif in_stock:
        problems.append("price is required for in-stock products")

    size_value = None
    if size_value_raw or size_unit:
        try:
            size_value = float(size_value_raw)
            if size_value <= 0:
                raise ValueError
        except ValueError:
            problems.append("size_value must be a number above 0")
        if size_unit not in VALID_UNITS:
            problems.append("size_unit must be ML, L, G or KG")

    row = {
        "id": product_id,
        "name": name,
        "category": category,
        "size_value": size_value,
        "size_unit": size_unit or None,
        "price": price,
        "in_stock": in_stock,
        "aliases": aliases,
    }
    return row, problems


def parse_catalog_csv(text):
    text = text.lstrip("\ufeff")
    reader = csv.DictReader(io.StringIO(text))
    missing = [c for c in REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]
    if missing:
        raise CatalogError(f"Missing columns: {', '.join(missing)}")

    rows, errors, seen = [], [], set()
    for line_number, raw in enumerate(reader, start=2):
        row, problems = _parse_row(raw)
        if row["id"] in seen:
            problems.append("duplicate product_id")
        seen.add(row["id"])

        if problems:
            errors.append(f"Line {line_number}: {'; '.join(problems)}")
        else:
            rows.append(row)

    if errors:
        raise CatalogError("\n".join(errors[:MAX_ERRORS_SHOWN]))
    if not rows:
        raise CatalogError("The file has no products.")
    return rows


def import_catalog(db, business, rows):
    try:
        db.query(Product).filter(Product.business == business).delete()
        for row in rows:
            db.add(Product(business=business, **row))
        db.commit()
    except Exception:
        db.rollback()
        raise
    return len(rows)


def catalog_diff(db, business, rows):
    current = {p.id: p for p in db.query(Product).filter(Product.business == business).all()}
    incoming = {row["id"]: row for row in rows}

    added = sorted(set(incoming) - set(current))
    removed = sorted(set(current) - set(incoming))
    price_changes, stock_changes = [], []

    for product_id in sorted(set(incoming) & set(current)):
        old, new = current[product_id], incoming[product_id]
        if old.price != new["price"]:
            price_changes.append({"product_id": product_id, "old": old.price, "new": new["price"]})
        if old.in_stock != new["in_stock"]:
            stock_changes.append({"product_id": product_id, "old": old.in_stock, "new": new["in_stock"]})

    return {
        "summary": {
            "current": len(current), "incoming": len(incoming),
            "added": len(added), "removed": len(removed),
            "price_changes": len(price_changes), "stock_changes": len(stock_changes),
        },
        "added": added,
        "removed": removed,
        "price_changes": price_changes,
        "stock_changes": stock_changes,
    }


# ---------- Listing and browsing ----------

def escape_like(text):
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def size_label(product):
    if product.size_value is None:
        return None
    value = int(product.size_value) if product.size_value.is_integer() else product.size_value
    return f"{value} {product.size_unit}"


def product_to_dict(product):
    return {
        "product_id": product.id,
        "name": product.name,
        "category": product.category,
        "size": size_label(product),
        "price": product.price,
        "in_stock": product.in_stock,
    }


def list_products(db, business, query=None, category=None, limit=200):
    statement = db.query(Product).filter(Product.business == business)

    if category:
        statement = statement.filter(Product.category == category)

    if query and query.strip():
        pattern = f"%{escape_like(query.strip())}%"
        statement = statement.filter(or_(
            Product.name.ilike(pattern, escape="\\"),
            Product.aliases.ilike(pattern, escape="\\"),
            Product.category.ilike(pattern, escape="\\"),
            Product.id.ilike(pattern, escape="\\"),
        ))

    products = (
        statement.order_by(Product.category, Product.name, Product.price)
        .limit(limit)
        .all()
    )
    return [product_to_dict(product) for product in products]


def list_categories(db, business):
    rows = (
        db.query(Product.category)
        .filter(Product.business == business)
        .distinct()
        .order_by(Product.category)
        .all()
    )
    return [row[0] for row in rows]


def category_counts(db, business):
    rows = (
        db.query(Product.category, func.count(Product.id))
        .filter(Product.business == business)
        .group_by(Product.category)
        .order_by(Product.category)
        .all()
    )
    return [{"category": category, "products": count} for category, count in rows]
