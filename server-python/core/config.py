# -*- coding: utf-8 -*-
"""Centralized config management - load_dotenv is called only here."""
from dataclasses import dataclass, field
from typing import Optional
import os

# load_dotenv is called only here
from dotenv import load_dotenv
load_dotenv()


@dataclass(frozen=True)
class VolcTTSConfig:
    app_id: str
    access_token: str


@dataclass(frozen=True)
class ZhipuConfig:
    api_key: str


@dataclass(frozen=True)
class SeedanceConfig:
    api_key: str
    endpoint_id: str


@dataclass(frozen=True)
class CozeConfig:
    token: str
    workflow_id: str


@dataclass(frozen=True)
class GoBackendConfig:
    url: str
    auth_token: Optional[str] = None


@dataclass(frozen=True)
class COSConfig:
    secret_id: str
    secret_key: str
    region: str
    bucket: str


@dataclass(frozen=True)
class RedisConfig:
    url: str


@dataclass(frozen=True)
class LLMConfig:
    api_key: str
    base_url: str
    model: str
    temperature: float = 0.7
    max_tokens: int = 4000


# Lazy-loaded module-level singletons (avoid circular imports)
_volc_tts_config: Optional[VolcTTSConfig] = None
_zhipu_config: Optional[ZhipuConfig] = None
_seedance_config: Optional[SeedanceConfig] = None
_coze_config: Optional[CozeConfig] = None
_go_backend_config: Optional[GoBackendConfig] = None
_cos_config: Optional[COSConfig] = None
_redis_config: Optional[RedisConfig] = None
_llm_config: Optional[LLMConfig] = None


def get_volc_tts_config() -> VolcTTSConfig:
    global _volc_tts_config
    if _volc_tts_config is None:
        _volc_tts_config = VolcTTSConfig(
            app_id=os.getenv("VOLC_APP_ID", ""),
            access_token=os.getenv("VOLC_ACCESS_TOKEN", ""),
        )
    return _volc_tts_config


def get_zhipu_config() -> ZhipuConfig:
    global _zhipu_config
    if _zhipu_config is None:
        api_key = os.getenv("ZHIPU_API_KEY") or os.getenv("ZHIPU_AI_API_KEY", "")
        _zhipu_config = ZhipuConfig(api_key=api_key)
    return _zhipu_config


def get_seedance_config() -> SeedanceConfig:
    global _seedance_config
    if _seedance_config is None:
        _seedance_config = SeedanceConfig(
            api_key=os.getenv("ARK_API_KEY", ""),
            endpoint_id=os.getenv("ARK_ENDPOINT_ID", ""),
        )
    return _seedance_config


def get_coze_config() -> CozeConfig:
    global _coze_config
    if _coze_config is None:
        _coze_config = CozeConfig(
            token=os.getenv("COZE_API_TOKEN", ""),
            workflow_id=os.getenv("COZE_WORKFLOW_ID", ""),
        )
    return _coze_config


def get_go_backend_config() -> GoBackendConfig:
    global _go_backend_config
    if _go_backend_config is None:
        _go_backend_config = GoBackendConfig(
            url=os.getenv("GO_BACKEND_URL", "http://localhost:8081/api/v1/internal/callback"),
            auth_token=os.getenv("DEV_MASTER_TOKEN", "") or None,
        )
    return _go_backend_config


def get_cos_config() -> COSConfig:
    global _cos_config
    if _cos_config is None:
        _cos_config = COSConfig(
            secret_id=os.getenv("COS_SECRET_ID", ""),
            secret_key=os.getenv("COS_SECRET_KEY", ""),
            region=os.getenv("COS_REGION", "ap-guangzhou"),
            bucket=os.getenv("COS_BUCKET", ""),
        )
    return _cos_config


def get_redis_config() -> RedisConfig:
    global _redis_config
    if _redis_config is None:
        _redis_config = RedisConfig(
            url=os.getenv("REDIS_URL", "redis://localhost:6379/0"),
        )
    return _redis_config


def get_llm_config() -> LLMConfig:
    global _llm_config
    if _llm_config is None:
        _llm_config = LLMConfig(
            api_key=os.getenv("OPENAI_API_KEY", ""),
            base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
            model=os.getenv("OPENAI_MODEL", "gpt-4o"),
            temperature=float(os.getenv("LLM_TEMPERATURE", "0.7")),
            max_tokens=int(os.getenv("LLM_MAX_TOKENS", "4000")),
        )
    return _llm_config