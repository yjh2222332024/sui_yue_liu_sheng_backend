# -*- coding: utf-8 -*-
"""Client interface definitions - Protocol (typing.Protocol, Python 3.8+)."""
from typing import Protocol, Tuple, Optional


class VideoGeneratorProtocol(Protocol):
    """Video generation client protocol."""

    def generate_video_sync(
        self,
        prompt: str,
        ref_image_url: Optional[str] = None
    ) -> Tuple[Optional[str], Optional[str]]:
        """Generate video.

        Returns:
            (video_url, cover_image_url) - Returns (None, None) on failure.
        """


class TTSClientProtocol(Protocol):
    """TTS client protocol."""

    def generate(
        self,
        text: str,
        dialect: str,
        output_file: str
    ) -> Tuple[bool, float]:
        """Generate speech.

        Returns:
            (success, duration_seconds) - duration is 0.0 when success is False.
        """


class StorageClientProtocol(Protocol):
    """Object storage client protocol."""

    def upload_file(self, local_path: str, remote_key: str) -> str:
        """Upload file.

        Returns:
            File URL.
        """

    def get_presigned_url(self, remote_key: str) -> str:
        """Get presigned URL.

        Returns:
            Presigned URL.
        """