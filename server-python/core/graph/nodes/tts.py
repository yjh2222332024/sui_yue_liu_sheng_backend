"""TTS node - Generate narration audio for each shot.

Reuses integrations.volc_tts.VolcTTSClient and
infrastructure.synthesizer.VideoSynthesizer.trim_audio_silence().
"""
from __future__ import annotations

import copy
import logging
import os
import tempfile

from core.graph.state import PipelineState

logger = logging.getLogger(__name__)


def tts_generate(state: PipelineState) -> dict:
    """Generate TTS narration audio for each shot."""
    from integrations.volc_tts import VolcTTSClient
    from infrastructure.synthesizer import VideoSynthesizer

    record_id = state["record_id"]
    dialect = state["dialect"]
    storyboard = copy.deepcopy(state["storyboard"])
    tts_client = VolcTTSClient()

    for i, shot in enumerate(storyboard):
        narration = shot.get("narration") or shot.get("content_desc", "")
        if not narration:
            continue

        raw_path = os.path.join(tempfile.gettempdir(), f"raw_{record_id}_{i}.mp3")
        success, _ = tts_client.generate(narration, dialect, raw_path)
        if not success:
            logger.warning(f"[tts_generate] shot {i} TTS failed")
            continue

        trimmed_path = raw_path.replace("raw_", "trim_")
        actual_dur = VideoSynthesizer.trim_audio_silence(raw_path, trimmed_path)
        if actual_dur > 0:
            shot["audio_path"] = trimmed_path
            shot["duration"] = actual_dur + 0.5
        else:
            shot["audio_path"] = raw_path

    logger.info(f"[tts_generate] completed | {len(storyboard)} shots")
    return {
        "storyboard": storyboard,
        "current_step": "tts_generate",
        "progress": 55,
    }
