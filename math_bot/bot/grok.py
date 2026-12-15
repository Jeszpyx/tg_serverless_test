from __future__ import annotations

import base64
import json
import logging
import time
from collections.abc import AsyncIterator
from typing import Any, Literal

import httpx

from bot.config import Settings
from bot.prompts import SYSTEM_PROMPT, USER_PROMPT

logger = logging.getLogger(__name__)

StreamKind = Literal["thinking", "content"]


class GrokError(RuntimeError):
    """Raised when the Grok API call fails."""


class GrokClient:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        # Reasoning models may pause between SSE chunks; keep the socket open longer.
        timeout = httpx.Timeout(
            settings.grok_timeout_sec,
            connect=10.0,
            read=settings.grok_timeout_sec,
            write=30.0,
            pool=10.0,
        )
        self._client = httpx.AsyncClient(
            base_url=settings.xai_base_url,
            headers={
                "Authorization": f"Bearer {settings.xai_api_key}",
                "Content-Type": "application/json",
            },
            timeout=timeout,
        )

    async def aclose(self) -> None:
        await self._client.aclose()

    async def stream_solve_from_image(
        self,
        image_bytes: bytes,
        mime_type: str = "image/jpeg",
        caption: str | None = None,
    ) -> AsyncIterator[tuple[StreamKind, str]]:
        """Yield (`thinking`, '') while reasoning, then (`content`, delta)."""
        data_url = _to_data_url(image_bytes, mime_type)
        user_text = USER_PROMPT
        if caption and caption.strip():
            user_text = f"{USER_PROMPT}\n\nУточнение от пользователя: {caption.strip()}"

        payload: dict[str, Any] = {
            "model": self._settings.grok_model,
            "temperature": 0,
            "max_tokens": 700,
            "stream": True,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": data_url,
                                "detail": self._settings.grok_image_detail,
                            },
                        },
                        {"type": "text", "text": user_text},
                    ],
                },
            ],
        }
        # Only send for reasoning models; non-reasoning may 400 on this field.
        model_l = self._settings.grok_model.lower()
        if "non-reasoning" not in model_l and self._settings.grok_reasoning_effort:
            payload["reasoning_effort"] = self._settings.grok_reasoning_effort

        started = time.monotonic()
        last_activity = started
        last_thinking_yield = 0.0
        got_content = False
        seen_reasoning = False
        # Until reasoning starts, fail if answer text is too late.
        # After reasoning SSE begins, wait until the hard deadline instead.
        first_content_deadline = started + self._settings.grok_first_token_sec
        hard_deadline = started + self._settings.grok_timeout_sec

        try:
            async with self._client.stream(
                "POST",
                "/chat/completions",
                json=payload,
            ) as response:
                if response.status_code >= 400:
                    detail = await _safe_stream_error_detail(response)
                    logger.error("Grok API error %s: %s", response.status_code, detail)
                    raise GrokError(f"Grok API вернул {response.status_code}: {detail}")

                async for line in response.aiter_lines():
                    now = time.monotonic()
                    if now > hard_deadline:
                        raise GrokError("Grok API не уложился в общий таймаут")
                    if (
                        not got_content
                        and not seen_reasoning
                        and now > first_content_deadline
                    ):
                        raise GrokError(
                            "Модель слишком долго молчит до ответа. Попробуй ещё раз."
                        )

                    if not line or not line.startswith("data:"):
                        continue

                    data = line[5:].strip()
                    if not data:
                        continue
                    if data == "[DONE]":
                        break

                    try:
                        chunk = json.loads(data)
                    except json.JSONDecodeError:
                        logger.debug("Skip non-JSON SSE chunk: %s", data[:120])
                        continue

                    last_activity = now
                    reasoning, content = _extract_deltas(chunk)

                    if reasoning and not got_content:
                        if not seen_reasoning:
                            seen_reasoning = True
                            logger.info(
                                "Grok reasoning started after %.1fs (%s, effort=%s)",
                                now - started,
                                self._settings.grok_model,
                                self._settings.grok_reasoning_effort,
                            )
                        # Throttle thinking heartbeats for Telegram UI.
                        if now - last_thinking_yield >= 1.0:
                            last_thinking_yield = now
                            yield ("thinking", "")

                    if content:
                        if not got_content:
                            logger.info(
                                "Grok first answer token in %.1fs (%s)",
                                now - started,
                                self._settings.grok_model,
                            )
                        got_content = True
                        yield ("content", content)

                if not got_content:
                    idle = time.monotonic() - last_activity
                    raise GrokError(
                        f"Grok API вернул пустой ответ (тишина {idle:.0f} с после старта)"
                    )
        except GrokError:
            raise
        except httpx.TimeoutException as exc:
            raise GrokError("Grok API не ответил вовремя") from exc
        except httpx.HTTPError as exc:
            raise GrokError(f"Сеть: не удалось достучаться до Grok API ({exc})") from exc


def _extract_deltas(chunk: dict[str, Any]) -> tuple[str | None, str | None]:
    choices = chunk.get("choices")
    if not isinstance(choices, list) or not choices:
        return None, None
    choice = choices[0]
    if not isinstance(choice, dict):
        return None, None
    delta = choice.get("delta")
    if not isinstance(delta, dict):
        return None, None

    reasoning = delta.get("reasoning_content")
    content = delta.get("content")
    reasoning_text = reasoning if isinstance(reasoning, str) and reasoning else None
    content_text = content if isinstance(content, str) and content else None
    return reasoning_text, content_text


def _to_data_url(image_bytes: bytes, mime_type: str) -> str:
    encoded = base64.b64encode(image_bytes).decode("ascii")
    return f"data:{mime_type};base64,{encoded}"


async def _safe_stream_error_detail(response: httpx.Response) -> str:
    try:
        raw = (await response.aread()).decode("utf-8", errors="replace").strip()
    except Exception:
        return "без деталей"

    if not raw:
        return "без деталей"

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return raw[:300]

    if isinstance(payload, dict):
        error = payload.get("error")
        if isinstance(error, dict):
            message = error.get("message") or error.get("code")
            if message:
                return str(message)[:300]
        message = payload.get("message")
        if message:
            return str(message)[:300]

    return str(payload)[:300]
