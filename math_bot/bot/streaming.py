from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import AsyncIterator

from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramBadRequest, TelegramRetryAfter
from aiogram.types import Message

from bot.grok import StreamKind

logger = logging.getLogger(__name__)

TELEGRAM_TEXT_LIMIT = 4096
# Hard floor: never editMessageText more often than once per second.
EDIT_INTERVAL_SEC = 1.0
WAITING_PULSE_SEC = 2.0
WAITING_TEXTS = ("Решаю…", "Считаю…", "Ещё секунду…")
THINKING_TEXTS = ("Думаю…", "Разбираю условие…", "Считаю…")


async def stream_answer_to_message(
    status: Message,
    events: AsyncIterator[tuple[StreamKind, str]],
    *,
    placeholder: str = "Решаю…",
) -> str:
    """Update `status` as Grok tokens arrive; finish with HTML if possible."""
    buffer = ""
    last_sent = ""
    last_edit_at = 0.0
    thinking_index = 0
    pulse = asyncio.create_task(_pulse_waiting(status, WAITING_TEXTS))

    try:
        async for kind, text in events:
            if kind == "thinking":
                await _stop_pulse(pulse)
                now = time.monotonic()
                if (now - last_edit_at) >= EDIT_INTERVAL_SEC:
                    label = THINKING_TEXTS[thinking_index % len(THINKING_TEXTS)]
                    thinking_index += 1
                    if await _safe_edit(status, label, parse_mode=None):
                        last_sent = label
                        last_edit_at = time.monotonic()
                continue

            # First answer token: stop waiting/thinking UI.
            await _stop_pulse(pulse)

            buffer += text
            now = time.monotonic()
            if (now - last_edit_at) < EDIT_INTERVAL_SEC:
                continue

            preview = _clip(buffer) or placeholder
            if preview == last_sent:
                continue

            if await _safe_edit(status, preview, parse_mode=None):
                last_sent = preview
                last_edit_at = time.monotonic()
    finally:
        await _stop_pulse(pulse)

    final_text = buffer.strip()
    if not final_text:
        raise RuntimeError("Пустой ответ после стрима")

    await _wait_edit_slot(last_edit_at)

    clipped = _clip(final_text)
    if not await _safe_edit(status, clipped, parse_mode=ParseMode.HTML):
        if clipped != last_sent:
            await _safe_edit(status, clipped, parse_mode=None)

    return final_text


async def _pulse_waiting(status: Message, texts: tuple[str, ...]) -> None:
    """Keep the chat alive before the first SSE event."""
    index = 0
    while True:
        await asyncio.sleep(WAITING_PULSE_SEC)
        text = texts[index % len(texts)]
        index += 1
        await _safe_edit(status, text, parse_mode=None)


async def _stop_pulse(pulse: asyncio.Task[None]) -> None:
    if pulse.done():
        return
    pulse.cancel()
    try:
        await pulse
    except asyncio.CancelledError:
        pass


async def _wait_edit_slot(last_edit_at: float) -> None:
    if last_edit_at <= 0:
        return
    remaining = EDIT_INTERVAL_SEC - (time.monotonic() - last_edit_at)
    if remaining > 0:
        await asyncio.sleep(remaining)


async def _safe_edit(
    status: Message,
    text: str,
    *,
    parse_mode: str | None,
) -> bool:
    try:
        await status.edit_text(text, parse_mode=parse_mode)
        return True
    except TelegramRetryAfter as exc:
        await asyncio.sleep(float(exc.retry_after) + 0.05)
        try:
            await status.edit_text(text, parse_mode=parse_mode)
            return True
        except TelegramBadRequest:
            return False
    except TelegramBadRequest as exc:
        logger.debug("edit_text skipped: %s", exc)
        return False


def _clip(text: str) -> str:
    if len(text) <= TELEGRAM_TEXT_LIMIT:
        return text
    return text[: TELEGRAM_TEXT_LIMIT - 1] + "…"
