# -*- coding: utf-8 -*-
"""Callback utility - Notify Go backend to update status."""
import logging

import requests

from core.config import get_go_backend_config

logger = logging.getLogger(__name__)


def callback_go_backend(record_id: int, data: dict) -> None:
    """Callback Go backend to update record status."""
    config = get_go_backend_config()
    payload = {"id": record_id, **data}
    headers = {}

    if config.auth_token:
        headers["Authorization"] = f"Bearer {config.auth_token}"

    try:
        response = requests.post(config.url, json=payload, headers=headers, timeout=10)
        if response.status_code == 200:
            logger.info("callback success | id=%d progress=%s", record_id, data.get('progress'))
        else:
            logger.warning("callback failed | id=%d status=%d", record_id, response.status_code)
    except Exception as e:
        logger.error("callback error | id=%d error=%s", record_id, e)
