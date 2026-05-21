"""Synthesize node - FFmpeg merge final video.

Reuses infrastructure.synthesizer.VideoSynthesizer.
"""
from __future__ import annotations

import logging
import os
import tempfile

from core.graph.state import PipelineState

logger = logging.getLogger(__name__)


def synthesize(state: PipelineState) -> dict:
    """FFmpeg merge final video."""
    from infrastructure.synthesizer import VideoSynthesizer

    record_id = state["record_id"]
    storyboard = state["storyboard"]
    audio_url = state["audio_url"]
    mood = state["mood"]

    output_local = os.path.join(tempfile.gettempdir(), f"final_{record_id}.mp4")
    vs = VideoSynthesizer(storyboard, audio_url, output_local, mood)
    final_path, actual_duration = vs.synthesize()

    logger.info(f"[synthesize] completed | duration: {actual_duration:.1f}s")
    return {
        "final_video_url": final_path,
        "actual_duration": actual_duration,
        "current_step": "synthesize",
        "progress": 95,
    }
