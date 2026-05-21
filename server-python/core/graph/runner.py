"""Celery task integration - Compile graph and run/resume.

Provides two functions for Celery tasks:
- run_agentic_pipeline() - First run
- resume_agentic_pipeline() - Resume from HITL checkpoint
"""
from __future__ import annotations

import logging

from langgraph.types import Command

from core.graph.builder import build_graph
from core.graph.state import PipelineState, create_initial_state

logger = logging.getLogger(__name__)


def _get_checkpointer():
    """Get RedisSaver checkpointer (production).

    Connects to Redis DB 1 (shared with Celery backend).
    Test environment overrides via build_graph(checkpointer=MemorySaver()).
    """
    from langgraph.checkpoint.redis import RedisSaver
    from core.config import get_redis_config

    config = get_redis_config()
    return RedisSaver.from_conn_string(config.url)


def run_agentic_pipeline(
    record_id: int,
    user_id: int,
    text: str,
    audio_url: str = "",
    dialect: str = "mandarin",
    video_length: int = 20,
) -> dict:
    """First run: execute from START to first interrupt or END."""
    checkpointer = _get_checkpointer()
    graph = build_graph(checkpointer=checkpointer)

    initial_state = create_initial_state(
        record_id=record_id,
        user_id=user_id,
        transcript=text,
        audio_url=audio_url,
        dialect=dialect,
        video_length=video_length,
    )

    result = graph.invoke(
        initial_state,
        config={"configurable": {"thread_id": str(record_id)}},
    )

    logger.info(f"[run_agentic_pipeline] completed | step: {result.get('current_step')}")
    return result


def resume_agentic_pipeline(record_id: int, hitl_response: dict) -> dict:
    """Resume execution from HITL checkpoint."""
    checkpointer = _get_checkpointer()
    graph = build_graph(checkpointer=checkpointer)

    result = graph.invoke(
        Command(resume=hitl_response),
        config={"configurable": {"thread_id": str(record_id)}},
    )

    logger.info(f"[resume_agentic_pipeline] completed | step: {result.get('current_step')}")
    return result
