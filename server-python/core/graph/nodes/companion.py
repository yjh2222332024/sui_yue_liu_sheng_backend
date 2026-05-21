"""Companion node - Extract structured assets from oral narration.

Phase 2: stub, skip asset extraction.
Phase 5: Implement LLM extraction + Go Asset Vault query.
"""
from __future__ import annotations

import logging

from core.graph.state import PipelineState

logger = logging.getLogger(__name__)


def companion_extract(state: PipelineState) -> dict:
    """Extract structured assets from oral narration (Phase 2 stub)."""
    logger.info("[companion_extract] Phase 2 stub - skipping asset extraction")
    return {
        "extracted_assets": {},
        "missing_assets": [],
        "current_step": "companion_extract",
        "progress": 5,
    }


def route_asset_check(state: PipelineState) -> str:
    """Conditional edge router: check if assets are complete.

    Returns "missing" -> hitl_assets node
    Returns "complete" -> director_storyboard node
    """
    if state.get("missing_assets"):
        return "missing"
    return "complete"
