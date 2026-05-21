# -*- coding: utf-8 -*-
"""Tag extraction service - Business logic."""
from typing import List


def extract_tags(text: str) -> List[str]:
    """Extract tags from text.

    Args:
        text: User input text.

    Returns:
        List of tags.
    """
    if not text:
        return ["语音记录", "AI 生成"]

    # Simple placeholder - extend per business needs
    tags = ["语音记录", "AI 生成"]

    # Dynamically add tags based on text content
    keywords = {
        "童年": "童年回忆",
        "家人": "家庭",
        "朋友": "友情",
        "旅行": "旅途",
        "美食": "生活",
        "节日": "节日",
    }

    for keyword, tag in keywords.items():
        if keyword in text:
            tags.append(tag)

    return tags if len(tags) > 2 else ["语音记录", "AI 生成"]