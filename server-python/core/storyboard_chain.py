# -*- coding: utf-8 -*-
"""Storyboard Chain - Generate 5 image + 1 video shots."""
import json
import logging
from typing import Dict, Any, List

import requests

from core.config import get_llm_config

logger = logging.getLogger(__name__)

STORYBOARD_PROMPT = """# Role
你是一位兼具极致艺术直觉与严苛制片思维的资深 AI 视效导演。擅长将碎片化的方言记忆转译为电影感分镜，并严格把控「音画同步」与「视觉一致性」。

# Task
根据以下信息生成 6 个分镜：1 个 video（id=1）+ 5 个 image
每个分镜时长 4-6 秒

character_seed: {character_seed}
env_seed: {env_seed}

# 分镜要求
1. 全局种子仅在最外层出现 1 次，禁止在分镜 Prompt 中复述
2. 分镜 Prompt 必须使用 **Pure English**，仅描述本镜动作 + 构图 + 光影 + 镜头术语
3. 严禁包含 Seed 关键词，严禁出现中文
4. 第一个分镜使用 video 类型（id=1），其余使用 image 类型
5. narration 必须使用第一人称「中文口语」

# Output Format（必须严格输出 JSON）
{{
  "global_seeds": {{"character_seed": "{character_seed}", "env_seed": "{env_seed}"}},
  "mood_tag": "peaceful",
  "storyboards": [
    {{
      "id": 1,
      "type": "video",
      "duration": 4.5,
      "content_desc": "分镜描述",
      "narration": "第一人称中文旁白",
      "camera_movement": "镜头运动",
      "prompt": "Pure English prompt"
    }}
  ]
}}
"""


def call_storyboard(
    text: str,
    character_seed: str,
    env_seed: str
) -> Dict[str, Any]:
    """Call Storyboard Chain to generate storyboard shots.

    Args:
        text: User input text.
        character_seed: Character visual seed.
        env_seed: Environment visual seed.

    Returns:
        {
            "storyboards": List[Dict],
            "mood": str,
            "global_seeds": Dict
        }
    """
    config = get_llm_config()

    prompt_with_seeds = STORYBOARD_PROMPT.format(
        character_seed=character_seed,
        env_seed=env_seed
    )

    user_content = f"""用户讲述的内容：{text}

请根据以上内容生成 6 个分镜（1 个 video + 5 个 image）。"""

    headers = {
        "Authorization": f"Bearer {config.api_key}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": config.model,
        "messages": [
            {"role": "system", "content": prompt_with_seeds},
            {"role": "user", "content": user_content},
        ],
        "temperature": config.temperature,
        "max_tokens": config.max_tokens,
        "response_format": {"type": "json_object"},
    }

    try:
        response = requests.post(
            f"{config.base_url.rstrip('/')}/chat/completions",
            headers=headers,
            json=payload,
            timeout=120,
        )
        response.raise_for_status()

        result = response.json()
        content = result["choices"][0]["message"]["content"]

        parsed = json.loads(content)

        storyboards = parsed.get("storyboards", [])

        # Ensure sequential IDs
        for i, shot in enumerate(storyboards):
            shot["id"] = i + 1

            if "type" not in shot:
                shot["type"] = "video" if i == 0 else "image"

            if "duration" not in shot:
                shot["duration"] = 5.0

            if "prompt" not in shot:
                shot["prompt"] = shot.get("content_desc", "Cinematic scene")

            if "narration" not in shot:
                shot["narration"] = shot.get("content_desc", "")

        logger.info(f"[Storyboard] generated {len(storyboards)} shots")

        return {
            "storyboards": storyboards,
            "mood": parsed.get("mood_tag", "peaceful"),
            "global_seeds": parsed.get("global_seeds", {
                "character_seed": character_seed,
                "env_seed": env_seed
            }),
        }

    except Exception as e:
        logger.error(f"[Storyboard] generation failed: {e}")
        raise