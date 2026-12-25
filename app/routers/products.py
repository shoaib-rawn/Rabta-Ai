from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.business import current_business
from app.services.catalog import list_categories, list_products

router = APIRouter(tags=["Catalog"])


@router.get("/products")
def get_products(
    q: str | None = Query(default=None, max_length=100),
    category: str | None = Query(default=None, max_length=80),
    db: Session = Depends(get_db),
):
    business = current_business()["id"]
    return {
        "products": list_products(db, business, q, category),
        "categories": list_categories(db, business),
    }
