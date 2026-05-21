"""Video node - Batch generate videos (CogVideoX / Seedance).

Reuses core.media_worker.generate_videos_batch().
"""
from __future__ import annotations

import copy
import logging

from core.graph.state import PipelineState

logger = logging.getLogger(__name__)


def video_generate(state: PipelineState) -> dict:
    """Batch generate videos."""
    from core.media_worker import generate_videos_batch

    storyboard = copy.deepcopy(state["storyboard"])
    video_shots = [s for s in storyboard if s.get("type") == "video"]

    if video_shots:
        storyboard = generate_videos_batch(
            storyboard, video_shots, state["record_id"]
        )

    logger.info(f"[video_generate] completed | {len(video_shots)} videos")
    return {
        "storyboard": storyboard,
        "current_step": "video_generate",
        "progress": 90,
    }
