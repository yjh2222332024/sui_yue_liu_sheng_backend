"""Upload node - Upload video and cover to COS, callback Go backend.

Reuses integrations.cos_uploader, utils.callback, domain.title_service.
"""
from __future__ import annotations

import logging
import os
import tempfile

from core.graph.state import PipelineState

logger = logging.getLogger(__name__)


def upload_complete(state: PipelineState) -> dict:
    """Upload video and cover to COS, callback Go backend."""
    import requests as http_requests
    from integrations.cos_uploader import get_cos_uploader
    from utils.callback import callback_go_backend
    from domain import generate_title

    record_id = state["record_id"]
    storyboard = state["storyboard"]
    final_video_path = state["final_video_url"]

    uploader = get_cos_uploader()

    # Upload video
    remote_key = f"videos/final_record_{record_id}.mp4"
    final_video_url = uploader.upload_file(final_video_path, remote_key)

    # Upload cover (first image)
    cover_url = ""
    first_image = next(
        (s.get("image_url") for s in storyboard
         if s.get("type") == "image" and s.get("image_url")),
        None,
    )
    if first_image:
        cover_local = os.path.join(tempfile.gettempdir(), f"cover_{record_id}.jpg")
        try:
            resp = http_requests.get(first_image, timeout=30)
            with open(cover_local, "wb") as f:
                f.write(resp.content)
            cover_key = f"covers/cover_record_{record_id}.jpg"
            cover_url = uploader.upload_file(cover_local, cover_key)
        except Exception as exc:
            logger.warning(f"[upload_complete] cover upload failed: {exc}")

    # Callback Go backend
    callback_go_backend(record_id, {
        "status": "completed",
        "progress": 100,
        "title": generate_title(state["transcript"], storyboard),
        "summary": state.get("refined_story", ""),
        "video_url": final_video_url,
        "cover_url": cover_url,
        "storyboard": storyboard,
        "tags": state.get("tags", []),
        "duration": int(state.get("actual_duration", 0)),
    })

    logger.info(f"[upload_complete] completed | video: {final_video_url}")
    return {
        "final_video_url": final_video_url,
        "cover_url": cover_url,
        "current_step": "upload_complete",
        "progress": 100,
    }
