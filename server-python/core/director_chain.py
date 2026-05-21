# -*- coding: utf-8 -*-
"""Director Chain - Generate character seed, env seed, tags and story outline."""
import json
import logging
from typing import Dict, Any

import requests

from core.config import get_llm_config

logger = logging.getLogger(__name__)

DIRECTOR_PROMPT = """# Role
你是屡获国际大奖的资深人文纪录片编剧兼导演，同时是精通AI绘画的美术指导。
你只做视觉转译，不抒情、不抽象、不发挥，严格按规则执行。

# Task（唯一任务，必须完成两项）
1. 根据用户讲述的内容，生成：
   - 一段 200–400 字 **诗意视觉叙事大纲（refined_story）**
2. 直接生成两个可锁定画风的 AI 视觉锚点：
   - character_seed（主角物理特征，50-80字）
   - env_seed（环境光影胶片风格，50-80字）
3.请根据用户讲述的内容，从以下 8 个标签中选择 1 个最匹配的存入tags数组，格式为 ["家庭"]：
- 求学：学业经历、考试、求学路上的故事
- 工作：职业生涯、工作经历、创业故事
- 家庭：家人团聚、亲情故事、家庭生活
- 旅行：旅游经历、探索世界、在路上
- 友情：朋友情谊、同窗情谊、挚友相伴
- 爱情：恋爱故事、婚姻生活、浪漫回忆
- 成长：个人蜕变、人生感悟、自我提升
- 其他：无法归类的生活点滴

标签选择原则：如果内容跨越多个主题，优先选择情感色彩最强的

# Hard Rules（违反即错误）
1. 基调：克制、诗意。
2. 叙事：多用名词、动词，少用形容词。
3. 所有锚点必须**纯物理化、无抽象情绪词**，可直接作为 AI 生图前缀。
4. character_seed：50–80 字，只写年龄、面部、穿搭、体态、手持物。
5. env_seed：50–80 字，只写时代、地域、色调，光线、胶片质感。

# Output Format（必须严格输出 JSON，不许加任何解释）
{
  "refined_story": "200-400字电影感视觉叙事大纲",
  "character_seed": "50-80字主角物理描述",
  "env_seed": "50-80字环境光影胶片描述",
  "tags": ["家庭"]
}
"""


def call_director(text: str) -> Dict[str, Any]:
    """Call Director Chain to generate seeds and tags.

    Args:
        text: User input text.

    Returns:
        {
            "character_seed": str,
            "env_seed": str,
            "tags": List[str],
            "refined_story": str
        }
    """
    config = get_llm_config()

    headers = {
        "Authorization": f"Bearer {config.api_key}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": config.model,
        "messages": [
            {"role": "system", "content": DIRECTOR_PROMPT},
            {"role": "user", "content": text},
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

        logger.info(f"[Director] generation succeeded | tags: {parsed.get('tags')}")

        return {
            "character_seed": parsed.get("character_seed", ""),
            "env_seed": parsed.get("env_seed", ""),
            "tags": parsed.get("tags", []),
            "refined_story": parsed.get("refined_story", ""),
        }

    except Exception as e:
        logger.error(f"[Director] generation failed: {e}")
        raise