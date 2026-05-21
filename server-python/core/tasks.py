# -*- coding: utf-8 -*-
"""Async task definitions - Celery Tasks."""
import json
import logging
import os
import tempfile
import threading
import time

from celery.exceptions import MaxRetriesExceededError
from app.celery_app import app
from core.config import get_redis_config
from utils.callback import callback_go_backend
from core.graph.runner import run_agentic_pipeline, resume_agentic_pipeline
import redis

logger = logging.getLogger(__name__)

DEAD_LETTER_KEY = "dead_letter:tasks"
DEAD_LETTER_MAX = 1000


def _record_dead_letter(record_id: int, error: str, retries: int):
    """Record failed task to Redis dead letter queue."""
    try:
        r = redis.from_url(get_redis_config().url)
        entry = json.dumps({
            "record_id": record_id,
            "error": error,
            "retries": retries,
            "timestamp": time.time(),
        })
        r.lpush(DEAD_LETTER_KEY, entry)
        r.ltrim(DEAD_LETTER_KEY, 0, DEAD_LETTER_MAX - 1)
        logger.info("dead letter recorded | id=%d retries=%d", record_id, retries)
    except Exception as redis_err:
        logger.warning("dead letter save failed (redis unavailable): %s", redis_err)


class ProgressTracker:
    """Progress tracker - Increments progress in a background thread."""

    def __init__(self, record_id: int, start: int = 5, end: int = 48, interval: float = 2.0):
        self.record_id = record_id
        self.start = start
        self.end = end
        self.interval = interval
        self.current = start
        self.running = False
        self.thread = None

    def start_tracking(self):
        self.running = True
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()
        logger.info("progress tracking started | id=%d range=%d-%d", self.record_id, self.start, self.end)

    def stop_tracking(self, jump_to_end: bool = True):
        self.running = False
        if jump_to_end and self.current < self.end:
            self.current = self.end
            callback_go_backend(self.record_id, {"status": "processing", "progress": self.current})
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=1.0)
        logger.info("progress tracking stopped | id=%d final=%d", self.record_id, self.current)

    def _run(self):
        callback_go_backend(self.record_id, {"status": "processing", "progress": self.start})
        while self.running and self.current < self.end:
            time.sleep(self.interval)
            if self.running:
                self.current += 1
                callback_go_backend(self.record_id, {"status": "processing", "progress": self.current})


def _handle_task_error(exc: Exception, record_id: int, task_instance):
    """Handle task exception: retry or record to dead letter queue."""
    try:
        raise task_instance.retry(exc=exc, countdown=30)
    except MaxRetriesExceededError:
        _record_dead_letter(record_id, str(exc), task_instance.request.retries)
        callback_go_backend(record_id, {"status": "failed", "error": f"max retries exceeded: {exc}"})
        raise


# ═══════════════════════════════════════════════
# Agentic Pipeline (v3.0)
# ═══════════════════════════════════════════════

@app.task(name="agentic_pipeline_task", bind=True, max_retries=3)
def agentic_pipeline_task(self, record_id: int, user_id: int, text: str,
                          audio_url: str = "", dialect: str = "mandarin",
                          video_length: int = 20):
    """Agentic pipeline entry point (v3.0 - LangGraph)."""
    logger.info("agentic pipeline started | id=%d", record_id)
    try:
        result = run_agentic_pipeline(record_id, user_id, text, audio_url, dialect, video_length)
        hitl = result.get("hitl_pending")
        if hitl:
            callback_go_backend(record_id, {
                "status": "hitl_pending",
                "hitl_state": {"type": hitl},
                "progress": result.get("progress", 50),
            })
            logger.info("hitl interrupt | type=%s id=%d", hitl, record_id)
        else:
            logger.info("agentic pipeline completed | id=%d", record_id)
        return {"status": "ok", "step": result.get("current_step")}
    except Exception as e:
        logger.error("agentic pipeline failed | id=%d error=%s", record_id, e)
        _handle_task_error(e, record_id, self)


@app.task(name="resume_pipeline_task", bind=True, max_retries=3)
def resume_pipeline_task(self, record_id: int, hitl_response: dict):
    """Resume pipeline from HITL checkpoint."""
    logger.info("resuming pipeline | id=%d", record_id)
    try:
        result = resume_agentic_pipeline(record_id, hitl_response)
        hitl = result.get("hitl_pending")
        if hitl:
            callback_go_backend(record_id, {
                "status": "hitl_pending",
                "hitl_state": {"type": hitl},
                "progress": result.get("progress", 50),
            })
            logger.info("hitl interrupt again | type=%s id=%d", hitl, record_id)
        else:
            logger.info("pipeline resumed and completed | id=%d", record_id)
        return {"status": "ok", "step": result.get("current_step")}
    except Exception as e:
        logger.error("pipeline resume failed | id=%d error=%s", record_id, e)
        _handle_task_error(e, record_id, self)
