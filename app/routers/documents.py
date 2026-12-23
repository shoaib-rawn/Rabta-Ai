from uuid import uuid4
import json
from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.database import get_db
from app.models import Job
from app.services.document_service import process_document_job, summarize_document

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

    return {"filename": filename, "summary": summary}


@router.post("/jobs", status_code=202)
async def create_job(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    text = await read_validated_text(file)

    job_id = str(uuid4())
    job = Job(id=job_id, status="pending")
    db.add(job)
    db.commit()

    background_tasks.add_task(process_document_job, job_id, text)

    return {"job_id": job_id, "status": "pending"}


@router.get("/jobs/{job_id}")
def get_job(job_id: str, db: Session = Depends(get_db)):
    job = db.get(Job, job_id)

    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")

    try:
        result = json.loads(job.result) if job.result else None
    except json.JSONDecodeError:
        result = job.result

    return {"job_id": job.id, "status": job.status, "result": result}
