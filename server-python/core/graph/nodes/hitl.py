"""HITL interrupt nodes - 3 human review checkpoints.

Uses LangGraph's interrupt() mechanism:
- interrupt(value) pauses graph execution; value is review data for the user
- graph.invoke() returns with interrupt info
- Resume with graph.invoke(Command(resume=response), config)
"""
from __future__ import annotations

import logging

from langgraph.types import interrupt

from core.graph.state import PipelineState

logger = logging.getLogger(__name__)


def hitl_assets(state: PipelineState) -> dict:
    """Asset confirmation HITL - Pause and wait for user to confirm missing assets."""
    logger.info(f"[hitl_assets] interrupt | missing_assets: {state.get('missing_assets')}")

    result = interrupt({
        "type": "assets",
        "missing": state.get("missing_assets", []),
    })

    logger.info(f"[hitl_assets] resumed | user response: {result}")
    return {
        "asset_confirmations": result if isinstance(result, dict) else {},
        "hitl_pending": None,
        "current_step": "hitl_assets_resumed",
    }


def hitl_storyboard(state: PipelineState) -> dict:
    """Storyboard confirmation HITL - Pause and wait for user to review storyboard."""
    logger.info(f"[hitl_storyboard] interrupt | shot_count: {len(state.get('storyboard', []))}")

    result = interrupt({
        "type": "storyboard",
        "storyboard": state.get("storyboard", []),
        "mood": state.get("mood", "peaceful"),
    })

    approved = True
    if isinstance(result, dict):
        approved = result.get("approved", True)
        if "storyboard" in result:
            return {
                "storyboard": result["storyboard"],
                "storyboard_confirmed": approved,
                "hitl_pending": None,
                "current_step": "hitl_storyboard_resumed",
            }

    return {
        "storyboard_confirmed": approved,
        "hitl_pending": None,
        "current_step": "hitl_storyboard_resumed",
    }


def hitl_final(state: PipelineState) -> dict:
    """Final review HITL - Pause and wait for user to confirm the final video."""
    logger.info(f"[hitl_final] interrupt | video: {state.get('final_video_url', '')[:80]}")

    result = interrupt({
        "type": "final_review",
        "video_url": state.get("final_video_url", ""),
        "cover_url": state.get("cover_url", ""),
    })

    logger.info(f"[hitl_final] resumed | user response: {result}")
    return {
        "hitl_pending": None,
        "current_step": "hitl_final_resumed",
    }
