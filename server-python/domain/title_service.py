# -*- coding: utf-8 -*-
"""Title generation service - Business logic."""
from typing import List, Dict


def generate_title(text: str, storyboard: List[Dict]) -> str:
    """Generate title from text and storyboard.

    Args:
        text: User input text.
        storyboard: AI-generated shot list.

    Returns:
        Generated title.
    """
    if not text and not storyboard:
        return "一段珍贵的记忆"

    # If text exists, use first 20 chars as title
    if text:
        title = text[:20] if len(text) > 20 else text
        return title if title else "一段珍贵的记忆"

    # If no text but storyboard exists, extract keywords from shots
    if storyboard:
        # Try extracting keywords from shot descriptions
        for shot in storyboard[:3]:
            prompt = shot.get("prompt", "")
            if prompt and len(prompt) > 3:
                # Use first 15 chars of prompt
                return prompt[:15] + "..." if len(prompt) > 15 else prompt

    return "一段珍贵的记忆"