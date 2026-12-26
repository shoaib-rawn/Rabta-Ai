from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.business import current_business, public_business_info
from app.services.orders import find_store_order, receipt_dict

router = APIRouter(tags=["Orders"])


@router.get("/orders/{order_id}/receipt")
def get_receipt(
    order_id: str,
    session_id: str = Query(min_length=1, max_length=100),
    db: Session = Depends(get_db),
):
    order = find_store_order(db, current_business()["id"], order_id.strip().upper())
    if order is None or order.session_id != session_id:
        raise HTTPException(status_code=404, detail="Receipt not found")
    return receipt_dict(order, public_business_info())
