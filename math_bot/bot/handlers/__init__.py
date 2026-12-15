from aiogram import Router

from bot.handlers.photo import router as photo_router
from bot.handlers.start import router as start_router


def setup_routers() -> Router:
    root = Router()
    root.include_router(start_router)
    root.include_router(photo_router)
    return root
