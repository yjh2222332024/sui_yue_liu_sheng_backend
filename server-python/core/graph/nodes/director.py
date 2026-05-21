"""Director node - Call LLM to generate character seed, env seed and storyboard.

Reuses core.coze_worker.call_coze_storyboard().
"""
from __future__ import annotations

import logging

from core.graph.state import PipelineState

logger = logging.getLogger(__name__)


def director_storyboard(state: PipelineState) -> dict:
    """Call Director + Storyboard LLM to generate shots."""
    from core.coze_worker import call_coze_storyboard
    from domain import extract_tags

    text = state["transcript"]
    logger.info("[director_storyboard] starting storyboard generation")

    sb_result = call_coze_storyboard(text, user_level=0)

    tags = sb_result.get("tags") or extract_tags(text)

    return {
        "character_seed": sb_result.get("character_seed", ""),
        "env_seed": sb_result.get("env_seed", ""),
        "tags": tags,
        "refined_story": sb_result.get("summary", ""),
        "storyboard": sb_result["storyboards"],
        "mood": sb_result.get("mood", "peaceful"),
        "current_step": "director_storyboard",
        "progress": 48,
    }
