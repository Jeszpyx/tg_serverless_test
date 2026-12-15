from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    bot_token: str = Field(..., min_length=20, description="Telegram Bot API token")
    xai_api_key: str = Field(..., min_length=10, description="xAI / Grok API key")
    xai_base_url: str = Field(
        default="https://api.x.ai/v1",
        description="xAI API base URL",
    )
    # Non-reasoning: ответ за секунды. grok-4.7 точнее, но часто 30–90с thinking.
    grok_model: str = Field(
        default="grok-4.20-non-reasoning",
        min_length=3,
        description="Grok model with vision",
    )
    grok_reasoning_effort: str = Field(
        default="low",
        description="Used only by reasoning models: low | medium | high | xhigh | none",
    )
    grok_image_detail: str = Field(
        default="auto",
        description="Vision detail: auto | low | high",
    )
    grok_timeout_sec: float = Field(
        default=45.0,
        ge=15.0,
        le=300.0,
        description="Hard wall-clock timeout for the whole Grok request",
    )
    grok_first_token_sec: float = Field(
        default=20.0,
        ge=5.0,
        le=180.0,
        description="Max wait for first answer token if reasoning SSE has not started",
    )

    @field_validator("bot_token")
    @classmethod
    def validate_bot_token(cls, value: str) -> str:
        token = value.strip()
        if ":" not in token:
            raise ValueError("BOT_TOKEN must look like <bot_id>:<secret>")
        bot_id, secret = token.split(":", 1)
        if not bot_id.isdigit() or not secret:
            raise ValueError("BOT_TOKEN must look like <bot_id>:<secret>")
        return token

    @field_validator("xai_api_key")
    @classmethod
    def validate_xai_api_key(cls, value: str) -> str:
        key = value.strip()
        if not key:
            raise ValueError("XAI_API_KEY must not be empty")
        return key

    @field_validator("xai_base_url")
    @classmethod
    def validate_xai_base_url(cls, value: str) -> str:
        url = value.strip().rstrip("/")
        if not url.startswith("https://"):
            raise ValueError("XAI_BASE_URL must start with https://")
        return url

    @field_validator("grok_model")
    @classmethod
    def validate_grok_model(cls, value: str) -> str:
        model = value.strip()
        if not model:
            raise ValueError("GROK_MODEL must not be empty")
        return model

    @field_validator("grok_reasoning_effort")
    @classmethod
    def validate_reasoning_effort(cls, value: str) -> str:
        effort = value.strip().lower()
        allowed = {"low", "medium", "high", "xhigh", "none"}
        if effort not in allowed:
            raise ValueError(
                "GROK_REASONING_EFFORT must be one of: low, medium, high, xhigh, none"
            )
        return effort

    @field_validator("grok_image_detail")
    @classmethod
    def validate_image_detail(cls, value: str) -> str:
        detail = value.strip().lower()
        allowed = {"auto", "low", "high"}
        if detail not in allowed:
            raise ValueError(f"GROK_IMAGE_DETAIL must be one of: {', '.join(sorted(allowed))}")
        return detail


@lru_cache
def get_settings() -> Settings:
    return Settings()
