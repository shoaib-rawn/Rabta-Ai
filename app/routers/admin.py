from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from app.database import get_db
from app.security import require_admin
from app.services.business import current_business
from app.services.catalog import CatalogError, import_catalog, parse_catalog_csv

router = APIRouter(prefix="/admin", tags=["Admin"], dependencies=[Depends(require_admin)])

MAX_CATALOG_BYTES = 500_000


@router.get("/check")
def check_admin():
    return {"ok": True}


@router.post("/catalog")
async def upload_catalog(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not (file.filename or "").lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files are allowed")

    content = await file.read(MAX_CATALOG_BYTES + 1)
    if len(content) > MAX_CATALOG_BYTES:
        raise HTTPException(status_code=413, detail="File is too large (max 500 KB)")

    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=400,
            detail="File must be UTF-8. In Excel, save it as 'CSV UTF-8'.",
        )

    try:
        rows = parse_catalog_csv(text)
    except CatalogError as error:
        raise HTTPException(
            status_code=422,
            detail={"message": "The catalog has errors", "errors": str(error).splitlines()},
        )

    business = current_business()["id"]
    count = await run_in_threadpool(import_catalog, db, business, rows)
    return {"business": business, "imported": count}
