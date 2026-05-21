"""Image node - Batch generate images (CogView-4).

Reuses core.media_worker.generate_images_batch().
"""
from __future__ import annotations

import copy
import logging

from core.graph.state import PipelineState

logger = logging.getLogger(__name__)


def image_generate(state: PipelineState) -> dict:
    """Batch generate images."""
    from core.media_worker import generate_images_batch

    storyboard = copy.deepcopy(state["storyboard"])
    image_shots = [s for s in storyboard if s.get("type") == "image"]

    if image_shots:
        storyboard = generate_images_batch(
            storyboard, image_shots, state["record_id"],
            progress_start=55, progress_end=75,
        )

    logger.info(f"[image_generate] completed | {len(image_shots)} images")
    return {
        "storyboard": storyboard,
        "current_step": "image_generate",
        "progress": 75,
    }
