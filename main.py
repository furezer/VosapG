from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from config import load_settings
from database import SupportRepository
from handlers import get_admin_router, get_user_router
from spam_guard import SpamGuard
from keep_alive import keep_alive
keep_alive()

async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )

    settings = load_settings()
    repository = SupportRepository(settings.db_path)
    await repository.connect()
    await repository.init_schema()

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dispatcher = Dispatcher()
    spam_guard = SpamGuard(
        limit=settings.spam_limit,
        interval_seconds=settings.spam_window_seconds,
        mute_seconds=settings.spam_mute_seconds,
    )

    dispatcher["settings"] = settings
    dispatcher["repo"] = repository
    dispatcher["spam_guard"] = spam_guard

    dispatcher.include_router(get_admin_router(settings.admin_id))
    dispatcher.include_router(get_user_router(settings.admin_id))

    try:
        await bot.delete_webhook(drop_pending_updates=True)
        await dispatcher.start_polling(bot)
    finally:
        await repository.close()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
