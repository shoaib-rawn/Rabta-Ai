from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from app.database import get_db
from app.security import require_admin
from app.services.business import current_business
from app.services.catalog import CatalogError, catalog_diff, import_catalog, parse_catalog_csv

router = APIRouter(prefix="/admin", tags=["Admin"], dependencies=[Depends(require_admin)])

MAX_CATALOG_BYTES = 500_000


@router.get("/check")
def check_admin():
    return {"ok": True}


async def read_catalog_file(file: UploadFile):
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
        return parse_catalog_csv(text)
    except CatalogError as error:
        raise HTTPException(
            status_code=422,
            detail={"message": "The catalog has errors", "errors": str(error).splitlines()},
        )


@router.post("/catalog")
async def upload_catalog(
    file: UploadFile = File(...),
    dry_run: bool = Query(default=False),
    confirm_removals: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    rows = await read_catalog_file(file)
    business = current_business()["id"]
    diff = await run_in_threadpool(catalog_diff, db, business, rows)

    if dry_run:
        return {"business": business, "applied": False, **diff}

    if diff["removed"] and not confirm_removals:
        raise HTTPException(
            status_code=409,
            detail={
                "message": (
                    f"This upload would remove {len(diff['removed'])} products. "
                    "Check the preview, then upload again with confirm_removals=true."
                ),
                **diff,
            },
        )

    count = await run_in_threadpool(import_catalog, db, business, rows)
    return {"business": business, "applied": True, "imported": count, **diff}
