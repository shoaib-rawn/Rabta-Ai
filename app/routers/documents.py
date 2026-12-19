from fastapi import APIRouter, UploadFile, File, HTTPException
from starlette.concurrency import run_in_threadpool

from app.services.document_service import summarize_document

router = APIRouter(tags=["Documents"])

MAX_FILE_SIZE = 100 * 1024


async def read_validated_text(file):
    try:
        filename = file.filename or ""

        if not filename.lower().endswith(".txt"):
            raise HTTPException(status_code=400, detail="Only TXT files are allowed")

        content = await file.read(MAX_FILE_SIZE + 1)

        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(status_code=413, detail="File exceeds 100 KB")

        try:
            text = content.decode("utf-8")
        except UnicodeDecodeError:
            raise HTTPException(status_code=400, detail="File must contain UTF-8 text")

        if not text.strip():
            raise HTTPException(status_code=400, detail="File is empty")

        return text
    finally:
        await file.close()


@router.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    filename = file.filename
    text = await read_validated_text(file)

    summary = await run_in_threadpool(summarize_document, text)

    return {
        "filename": filename,
        "summary": summary
    }
