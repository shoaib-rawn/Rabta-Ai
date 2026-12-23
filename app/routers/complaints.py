import json
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Job
from app.schemas import ApprovalRequest, ComplaintRequest
from app.services.complaint_service import process_complaint_job

router = APIRouter(tags=["Complaints"])


@router.post("/complaints", status_code=202)
def submit_complaint(
    request: ComplaintRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    job_id = str(uuid4())
    db.add(Job(id=job_id, status="pending"))
    db.commit()

    background_tasks.add_task(process_complaint_job, job_id, request.complaint_text)
    return {"job_id": job_id, "status": "pending"}
@router.post("/complaints/{job_id}/approve")
def approve_complaint_reply(
    job_id: str,
    request: ApprovalRequest,
    db: Session = Depends(get_db),
):
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")

    if job.status != "awaiting_approval":
        raise HTTPException(
            status_code=409,
            detail=f"Job is '{job.status}', not awaiting approval",
        )

    result = json.loads(job.result)
    flags = result.get("review_flags", [])
    if flags and not request.edited_reply and not request.acknowledge_flags:
        raise HTTPException(
            status_code=422,
            detail={
                "message": "This draft has review flags. Edit the reply, "
                           "or set acknowledge_flags to true after reviewing it.",
                "review_flags": flags,
            },
        )
    result["final_reply"] = request.edited_reply or result["draft_reply"]
    result["approved_by"] = request.reviewer_name

    job.result = json.dumps(result, ensure_ascii=False)
    job.status = "approved"
    db.commit()

    return {"job_id": job_id, "status": "approved", "final_reply": result["final_reply"]}
