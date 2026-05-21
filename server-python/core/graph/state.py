"""PipelineState - LangGraph pipeline state definition.

All fields use TypedDict's default value semantics: nodes only return fields
that need updating, and LangGraph auto-merges into current state.
"""
from __future__ import annotations

from typing import Optional, Literal, TypedDict


class PipelineState(TypedDict, total=False):
    """Full state of the Agentic pipeline.

    total=False means all fields are optional; nodes only return changed fields.
    LangGraph StateGraph auto-merges node return values into existing state.
    """

    # -- Input (required on first invoke) --
    record_id: int
    user_id: int
    transcript: str          # User oral narration text
    audio_url: str           # Original recording URL
    dialect: str             # Dialect: mandarin/cantonese/sichuan/northeast
    video_length: int        # Target video duration (seconds)

    # -- Companion (Phase 5 impl, Phase 2 stub) --
    extracted_assets: dict   # LLM-extracted structured assets
    companion_messages: list # Multi-turn dialogue history
    missing_assets: list     # Missing asset list
    asset_confirmations: dict # User confirmation results

    # -- Asset Vault --
    character_id: Optional[int]  # Go backend Character table ID
    character_seed: str          # Character visual seed (Director-generated)
    env_seed: str                # Environment visual seed (Director-generated)

    # -- Director / Storyboard --
    refined_story: str       # LLM-refined story (200-400 chars)
    tags: list[str]          # Tags
    mood: str                # Mood: peaceful/joyful/nostalgic/melancholy
    storyboard: list[dict]   # Shot list
    storyboard_confirmed: bool  # Whether user confirmed storyboard

    # -- Media generation results --
    tts_results: dict        # TTS audio paths
    image_results: dict      # Image URLs
    video_results: dict      # Video URLs
    transition_clips: list[dict]  # Transition clips (Phase 6)

    # -- Output --
    final_video_url: str     # Final video COS URL
    cover_url: str           # Cover image COS URL
    actual_duration: float   # Actual video duration (seconds)

    # -- HITL --
    hitl_pending: Optional[Literal["assets", "storyboard", "final_review"]]
    hitl_response: Optional[dict]

    # -- Progress --
    current_step: str        # Current execution step name
    progress: int            # Progress percentage 0-100


def create_initial_state(
    record_id: int,
    user_id: int,
    transcript: str,
    audio_url: str = "",
    dialect: str = "mandarin",
    video_length: int = 20,
) -> PipelineState:
    """Create initial pipeline state with defaults for non-input fields."""
    return PipelineState(
        # Input
        record_id=record_id,
        user_id=user_id,
        transcript=transcript,
        audio_url=audio_url,
        dialect=dialect,
        video_length=video_length,
        # Companion (Phase 2 stub)
        extracted_assets={},
        companion_messages=[],
        missing_assets=[],
        asset_confirmations={},
        # Asset Vault
        character_id=None,
        character_seed="",
        env_seed="",
        # Director / Storyboard
        refined_story="",
        tags=[],
        mood="peaceful",
        storyboard=[],
        storyboard_confirmed=False,
        # Media
        tts_results={},
        image_results={},
        video_results={},
        transition_clips=[],
        # Output
        final_video_url="",
        cover_url="",
        actual_duration=0.0,
        # HITL
        hitl_pending=None,
        hitl_response=None,
        # Progress
        current_step="init",
        progress=0,
    )
