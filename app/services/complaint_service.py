import json
import time
import traceback

from app.database import SessionLocal
from app.models import Job
from app.services.crew_service import build_complaint_crew, detect_reply_language
from app.services.guardrails import review_draft

STAGES_AFTER_TASK = ["checking_policy", "writing_reply"]


def set_job_status(job_id, status, result=None):
    db = SessionLocal()
    try:
        job = db.get(Job, job_id)
        if job is None:
            return
        job.status = status
        if result is not None:
            job.result = result
        db.commit()
    finally:
        db.close()


def process_complaint_job(job_id, complaint_text):
    completed_tasks = []

    def on_task_done(task_output):
        completed_tasks.append(task_output)
        if len(completed_tasks) <= len(STAGES_AFTER_TASK):
            set_job_status(job_id, STAGES_AFTER_TASK[len(completed_tasks) - 1])

    try:
        set_job_status(job_id, "analyzing")
        reply_language = detect_reply_language(complaint_text)
        crew = build_complaint_crew(task_callback=on_task_done)

        started = time.perf_counter()
        output = crew.kickoff(inputs={
            "complaint_text": complaint_text,
            "reply_language": reply_language,
        })
        seconds = round(time.perf_counter() - started, 1)

        analysis, policy_check, draft = [task.raw for task in output.tasks_output]

        result = {
            "reply_language": reply_language,
            "analysis": analysis,
            "policy_check": policy_check,
            "draft_reply": draft,
            "review_flags": review_draft(draft),
            "final_reply": None,
            "seconds": seconds,
            "total_tokens": output.token_usage.total_tokens,
            "llm_requests": output.token_usage.successful_requests,
        }
        set_job_status(job_id, "awaiting_approval", json.dumps(result, ensure_ascii=False))

    except Exception as error:
        traceback.print_exc()
        set_job_status(job_id, "failed", json.dumps({"error": type(error).__name__}))
