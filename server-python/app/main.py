# -*- coding: utf-8 -*-
"""FastAPI entry point - AI backend API."""
import logging
import os

from fastapi import FastAPI
from pydantic import BaseModel

from core.tasks import agentic_pipeline_task, resume_pipeline_task

logger = logging.getLogger(__name__)

app = FastAPI(title="Xiangyinben AI API")


class TaskRequest(BaseModel):
    record_id: int
    text: str
    audio_url: str = ""
    duration: int = 20


class ResumeRequest(BaseModel):
    record_id: int
    approved: bool = True
    response: dict = {}


@app.get("/")
def read_root():
    return {"status": "ok", "message": "Xiangyinben AI Service V3.0 is running"}


@app.post("/trigger_analysis")
def trigger_analysis(req: TaskRequest):
    """Trigger Agentic pipeline."""
    logger.info("received request | id=%d duration=%d", req.record_id, req.duration)
    try:
        task = agentic_pipeline_task.delay(
            req.record_id,
            user_id=0,
            text=req.text,
            audio_url=req.audio_url,
            video_length=req.duration,
        )
        return {"task_id": task.id, "status": "queued", "pipeline": "v3.0"}
    except Exception as e:
        logger.error("task submission failed | id=%d error=%s", req.record_id, e)
        return {"status": "error", "message": str(e)}


@app.post("/resume_pipeline")
def resume_pipeline(req: ResumeRequest):
    """Go backend call: resume pipeline after user completes HITL review."""
    task = resume_pipeline_task.delay(
        req.record_id,
        {"approved": req.approved, "response": req.response},
    )
    return {"task_id": task.id, "status": "resuming"}


@app.get("/admin/queue_status")
def queue_status():
    """Queue monitoring."""
    import redis as redis_lib
    from core.config import get_redis_config
    from app.celery_app import app as celery_app

    r = redis_lib.from_url(get_redis_config().url)

    queues = {}
    for q_name in ["default", "video_generation"]:
        queues[q_name] = r.llen(q_name)

    inspector = celery_app.control.inspect()
    active_workers = inspector.active() or {}
    registered_tasks = inspector.registered() or {}

    dead_letter_key = "dead_letter:tasks"
    dead_letter_size = r.llen(dead_letter_key)

    return {
        "queues": queues,
        "active_workers": {k: len(v) for k, v in active_workers.items()},
        "registered_workers": list(registered_tasks.keys()) if registered_tasks else [],
        "dead_letter": {"total": dead_letter_size},
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
