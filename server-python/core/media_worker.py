# -*- coding: utf-8 -*-
"""Media generation Worker - Batch image and video generation."""
import logging
import os

import requests

from integrations.zhipu_client import ZhipuVideoClient
from integrations.seedance_client import SeedanceClient
from utils.callback import callback_go_backend

logger = logging.getLogger(__name__)

ZHIPU_IMAGE_API_KEY = os.getenv("ZHIPU_AI_API_KEY")
AI_ENGINE = os.getenv("AI_ENGINE", "zhipu")


def generate_images_batch(storyboard, image_shots, record_id, progress_start=40, progress_end=80):
    total = len(image_shots)
    if total == 0:
        return storyboard

    per_step = (progress_end - progress_start) // total
    for i, shot in enumerate(image_shots):
        logger.info("generating image %d/%d", i + 1, total)
        url = _generate_single_image(shot["prompt"])
        if url:
            shot["image_url"] = url
            shot["generation_status"] = "completed"

        callback_go_backend(record_id, {
            "status": "processing",
            "progress": progress_start + (i + 1) * per_step,
            "storyboard": storyboard
        })
    return storyboard


def generate_videos_batch(storyboard, video_shots, record_id):
    total = len(video_shots)
    if total == 0:
        return storyboard

    client = ZhipuVideoClient() if AI_ENGINE == "zhipu" else SeedanceClient()
    for i, shot in enumerate(video_shots):
        logger.info("generating video %d/%d", i + 1, total)
        video_url, _ = client.generate_video_sync(shot["prompt"])
        if video_url:
            shot["video_url"] = video_url
            shot["generation_status"] = "completed"

        callback_go_backend(record_id, {
            "status": "processing",
            "progress": 80 + (i + 1) * 5,
            "storyboard": storyboard
        })
    return storyboard


def _generate_single_image(prompt: str) -> str:
    if not ZHIPU_IMAGE_API_KEY:
        return None
    try:
        url = "https://open.bigmodel.cn/api/paas/v4/images/generations"
        headers = {"Authorization": f"Bearer {ZHIPU_IMAGE_API_KEY}"}
        res = requests.post(url, headers=headers, json={"model": "cogview-4", "prompt": prompt, "size": "1280x720"}, timeout=60)
        data = res.json()
        return data["data"][0]["url"] if "data" in data else None
    except Exception as e:
        logger.error("image generation failed: %s", e)
        return None
