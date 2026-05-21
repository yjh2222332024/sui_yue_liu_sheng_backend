# -*- coding: utf-8 -*-
"""Domain layer - 业务逻辑，无外部依赖"""
from domain.tag_service import extract_tags
from domain.title_service import generate_title

__all__ = ["extract_tags", "generate_title"]