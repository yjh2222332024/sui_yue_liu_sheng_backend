"""Transition node - Generate transition clips between adjacent shots.

Phase 2: stub, pass through.
Phase 6: Integrate MiniMax Updream for transitions.
"""
from __future__ import annotations

import logging

from core.graph.state import PipelineState

logger = logging.getLogger(__name__)


def transition_align(state: PipelineState) -> dict:
    """Generate transition clips between shots (Phase 2 stub)."""
    logger.info("[transition_align] Phase 2 stub - no transitions")
    return {
        "transition_clips": [],
        "current_step": "transition_align",
        "progress": 91,
    }
