from __future__ import annotations

import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from pydantic import ValidationError

from bot.config import get_settings
from bot.grok import GrokClient
from bot.handlers import setup_routers


def _setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
        stream=sys.stdout,
    )


async def main() -> None:
    _setup_logging()
    logger = logging.getLogger("bot")

    try:
        settings = get_settings()
    except ValidationError as exc:
        logger.error("Невалидные переменные окружения:\n%s", exc)
        raise SystemExit(1) from exc

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    grok = GrokClient(settings)
    dp = Dispatcher()
    dp["grok"] = grok
    dp.include_router(setup_routers())

    if settings.grok_reasoning_effort in {"high", "xhigh"}:
        logger.warning(
            "GROK_REASONING_EFFORT=%s — ответы могут быть долгими. Для бота лучше low.",
            settings.grok_reasoning_effort,
        )

    logger.info(
        "Бот запущен. Модель: %s, effort=%s, detail=%s, first_token≤%.0fs",
        settings.grok_model,
        settings.grok_reasoning_effort,
        settings.grok_image_detail,
        settings.grok_first_token_sec,
    )
    try:
        await dp.start_polling(bot)
    finally:
        await grok.aclose()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
