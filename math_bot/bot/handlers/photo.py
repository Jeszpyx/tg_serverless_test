from __future__ import annotations

import logging

from aiogram import Bot, F, Router
from aiogram.types import Message

from bot.grok import GrokClient, GrokError
from bot.streaming import stream_answer_to_message

logger = logging.getLogger(__name__)

router = Router(name="photo")

MAX_IMAGE_BYTES = 18 * 1024 * 1024  # keep under Grok's ~20 MiB limit
SILENT = {"disable_notification": True}


@router.message(F.photo)
async def handle_photo(message: Message, bot: Bot, grok: GrokClient) -> None:
    photo = message.photo[-1]
    status = await message.answer("Смотрю задачу…", **SILENT)

    try:
        file = await bot.get_file(photo.file_id)
        if file.file_path is None:
            await status.edit_text("Не удалось получить файл фото.")
            return

        image = await bot.download_file(file.file_path)
        image_bytes = image.read()
        if not image_bytes:
            await status.edit_text("Пустое фото — пришли ещё раз.")
            return
        if len(image_bytes) > MAX_IMAGE_BYTES:
            await status.edit_text("Фото слишком большое. Пришли снимок поменьше.")
            return

        await _solve_streamed(
            status,
            grok,
            image_bytes=image_bytes,
            mime_type="image/jpeg",
            caption=message.caption,
        )
    except GrokError as exc:
        logger.warning("Grok failed: %s", exc)
        await status.edit_text(f"Не смог решить: {exc}")
    except Exception:
        logger.exception("Unexpected error while solving photo")
        await status.edit_text("Что-то сломалось при обработке фото. Попробуй ещё раз.")


@router.message(F.document)
async def handle_image_document(message: Message, bot: Bot, grok: GrokClient) -> None:
    document = message.document
    if document is None or not (document.mime_type or "").startswith("image/"):
        return

    status = await message.answer("Смотрю задачу…", **SILENT)

    try:
        if document.file_size and document.file_size > MAX_IMAGE_BYTES:
            await status.edit_text("Файл слишком большой. Пришли снимок поменьше.")
            return

        file = await bot.get_file(document.file_id)
        if file.file_path is None:
            await status.edit_text("Не удалось получить файл.")
            return

        image = await bot.download_file(file.file_path)
        image_bytes = image.read()
        mime_type = document.mime_type or "image/jpeg"

        await _solve_streamed(
            status,
            grok,
            image_bytes=image_bytes,
            mime_type=mime_type,
            caption=message.caption,
        )
    except GrokError as exc:
        logger.warning("Grok failed: %s", exc)
        await status.edit_text(f"Не смог решить: {exc}")
    except Exception:
        logger.exception("Unexpected error while solving document image")
        await status.edit_text("Что-то сломалось при обработке файла. Попробуй ещё раз.")


async def _solve_streamed(
    status: Message,
    grok: GrokClient,
    *,
    image_bytes: bytes,
    mime_type: str,
    caption: str | None,
) -> None:
    await status.edit_text("Решаю…")
    deltas = grok.stream_solve_from_image(
        image_bytes=image_bytes,
        mime_type=mime_type,
        caption=caption,
    )
    await stream_answer_to_message(status, deltas)
