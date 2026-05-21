# -*- coding: utf-8 -*-
"""Infrastructure layer - External API clients."""
from infrastructure.clients.base import VideoGeneratorProtocol, TTSClientProtocol, StorageClientProtocol

__all__ = ["VideoGeneratorProtocol", "TTSClientProtocol", "StorageClientProtocol"]