# -*- coding: utf-8 -*-
import os

from celery import Celery

# Config loaded centrally via core.config
from core.config import get_redis_config

redis_config = get_redis_config()

# Broker and Backend separation: use different Redis DBs to avoid contention
# Broker (DB 0): Message delivery - frequent reads/writes, small payloads
# Backend (DB 1): Result storage - write once read once, large payloads
# Note: REDIS_URL may be used by LangGraph checkpoint (DB 1),
# so Broker must explicitly use DB 0, not REDIS_URL directly.
_base_url = redis_config.url.rsplit("/", 1)[0]  # "redis://host:6379"
_default_broker = os.getenv("CELERY_BROKER_URL", f"{_base_url}/0")
_default_backend = os.getenv("CELERY_BACKEND_URL", f"{_base_url}/1")

app = Celery(
    "xiangyinben",
    broker=_default_broker,
    backend=_default_backend,
    include=["core.tasks"]
)

app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Shanghai",
    enable_utc=True,
    worker_concurrency=int(os.getenv("CELERY_CONCURRENCY", "1")),
    # Queue separation: heavy and light tasks use different queues
    task_default_queue="default",
    task_routes={
        "analyze_voice_task": {"queue": "video_generation"},
    },
    # Results auto-expire after 1 hour to prevent Redis bloat
    result_expires=3600,
    # Reliability: ACK only after task completion, no task loss on worker crash
    task_acks_late=True,
    task_reject_on_worker_lost=True,
)

if __name__ == "__main__":
    app.start()
