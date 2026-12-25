import sys
from pathlib import Path

from app.database import Base, SessionLocal, engine
from app.services.catalog import CatalogError, import_catalog, parse_catalog_csv


def main():
    business = sys.argv[1] if len(sys.argv) > 1 else "naturesfresh"
    path = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(f"data/{business}_products.csv")

    Base.metadata.create_all(bind=engine)

    try:
        rows = parse_catalog_csv(path.read_text(encoding="utf-8"))
    except CatalogError as error:
        print(f"Import failed:\n{error}")
        sys.exit(1)

    db = SessionLocal()
    try:
        count = import_catalog(db, business, rows)
    finally:
        db.close()

    print(f"Imported {count} products for {business}")


if __name__ == "__main__":
    main()
