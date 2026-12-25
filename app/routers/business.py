from fastapi import APIRouter

from app.services.business import public_business_info

router = APIRouter(tags=["Business"])


@router.get("/business")
def get_business():
    return public_business_info()
