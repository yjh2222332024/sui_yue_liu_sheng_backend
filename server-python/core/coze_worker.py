# -*- coding: utf-8 -*-
"""Storyboard Director - Uses LangChain to replace Coze workflow."""
import logging
from typing import Dict, List

from core.director_chain import call_director
from core.storyboard_chain import call_storyboard

logger = logging.getLogger(__name__)


def call_coze_storyboard(text: str, user_level: int = 1) -> Dict:
    """Call storyboard director workflow and sanitize output.

    Internally uses LangChain to call LLM:
    1. Director Chain - generate character_seed, env_seed, tags, refined_story
    2. Storyboard Chain - generate full storyboard

    Args:
        text: User input text.
        user_level: User level (unused in simplified version).

    Returns:
        {
            "storyboards": List[Dict],
            "mood": str,
            "summary": str,
            "tags": List[str],
            "character_seed": str,
            "env_seed": str,
        }
    """
    try:
        # Step 1: Call Director Chain to generate seeds and tags
        director_result = call_director(text)
        character_seed = director_result["character_seed"]
        env_seed = director_result["env_seed"]
        tags = director_result["tags"]
        refined_story = director_result["refined_story"]

        logger.info(f"[Storyboard] Director completed | tags: {tags}")

        # Step 2: Call Storyboard Chain to generate shots
        storyboard_result = call_storyboard(
            text=text,
            character_seed=character_seed,
            env_seed=env_seed
        )

        storyboards = storyboard_result["storyboards"]
        mood = storyboard_result.get("mood", "peaceful")

        # Validate and format shots
        validated = []
        for i, shot in enumerate(storyboards):
            if isinstance(shot, dict):
                shot["id"] = shot.get("id", i + 1)
                shot["type"] = "image"
                shot["duration"] = float(shot.get("duration", 5.0))
                shot["prompt"] = shot.get("prompt", "Cinematic scene")
                shot["content_desc"] = shot.get("content_desc", shot.get("narration", "Scene"))
                validated.append(shot)

        logger.info(f"[Storyboard] final shot count: {len(validated)}")

        return {
            "storyboards": validated,
            "mood": mood,
            "summary": refined_story,
            "tags": tags,
            "character_seed": character_seed,
            "env_seed": env_seed,
        }

    except Exception as e:
        logger.error(f"[Storyboard] director call failed: {e}")
        raise