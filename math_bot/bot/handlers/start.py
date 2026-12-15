from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message

router = Router(name="start")


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    await message.answer(
        "Пришли фото задачи по математике — решу по шагам (каждое важное преобразование).\n"
        "Можно добавить подпись к фото, если нужно уточнение.",
        disable_notification=True,
    )
