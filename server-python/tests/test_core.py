# -*- coding: utf-8 -*-
"""Core module unit tests."""
import pytest


def test_create_initial_state():
    """Verify PipelineState initial values are correct."""
    from core.graph.state import create_initial_state

    state = create_initial_state(
        record_id=1,
        user_id=100,
        transcript="测试文本",
        audio_url="http://example.com/audio.mp3",
        dialect="mandarin",
        video_length=20,
    )

    assert state["record_id"] == 1
    assert state["user_id"] == 100
    assert state["transcript"] == "测试文本"
    assert state["dialect"] == "mandarin"
    assert state["video_length"] == 20
    assert state["storyboard"] == []
    assert state["progress"] == 0
    assert state["current_step"] == "init"


def test_build_graph():
    """Verify LangGraph graph compiles successfully."""
    from core.graph.builder import build_graph

    graph = build_graph()
    assert graph is not None


def test_extract_tags():
    """Verify tag extraction logic."""
    from domain import extract_tags

    # Family-related content
    tags = extract_tags("奶奶给我讲故事")
    assert isinstance(tags, list)
    assert len(tags) > 0

    # Work-related content
    tags = extract_tags("我在公司加班")
    assert isinstance(tags, list)


def test_config_loading():
    """Verify env config loading."""
    from core.config import get_llm_config, get_redis_config

    # LLM config should load (even if values are empty)
    llm_config = get_llm_config()
    assert hasattr(llm_config, "api_key")
    assert hasattr(llm_config, "base_url")
    assert hasattr(llm_config, "model")

    # Redis config should have defaults
    redis_config = get_redis_config()
    assert redis_config.url == "redis://localhost:6379/0" or "redis://" in redis_config.url


def test_director_prompt_structure():
    """Verify Director prompt contains required structure."""
    from core.director_chain import DIRECTOR_PROMPT

    assert "character_seed" in DIRECTOR_PROMPT
    assert "env_seed" in DIRECTOR_PROMPT
    assert "tags" in DIRECTOR_PROMPT
    assert "refined_story" in DIRECTOR_PROMPT
    assert "JSON" in DIRECTOR_PROMPT
