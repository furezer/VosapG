from __future__ import annotations

import html
import logging
from collections.abc import Awaitable, Callable

from aiogram import BaseMiddleware, F, Router
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.filters import Command, CommandStart
from aiogram.types import CallbackQuery, Message, TelegramObject

from config import Settings
from database import SupportRepository
from keyboards import admin_actions_keyboard
from spam_guard import SpamAction, SpamGuard
from utils import build_forward_header


logger = logging.getLogger(__name__)


class UserAccessMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict], Awaitable[object]],
        event: Message,
        data: dict,
    ) -> object:
        user = event.from_user
        if user is None:
            return await handler(event, data)

        repo: SupportRepository = data["repo"]
        settings: Settings = data["settings"]
        spam_guard: SpamGuard = data["spam_guard"]

        if await repo.is_blocked(user.id):
            await event.answer("❌ Вы были забанены администрацией.")
            return None

        spam_action = spam_guard.register(user.id)
        if spam_action == SpamAction.MUTED:
            await event.answer(
                f"⏳ Слишком много сообщений. Подождите {settings.spam_mute_seconds} сек. и попробуйте снова."
            )
            return None

        if spam_action == SpamAction.ALERT_ADMIN:
            username = f"@{html.escape(user.username)}" if user.username else "—"
            await event.bot.send_message(
                chat_id=settings.admin_id,
                text=(
                    "⚠️ Возможный спам от пользователя\n"
                    f"<b>ID:</b> <code>{user.id}</code>\n"
                    f"<b>Имя:</b> {html.escape(user.full_name)}\n"
                    f"<b>Username:</b> {username}"
                ),
            )

        return await handler(event, data)


def get_admin_router(admin_id: int) -> Router:
    router = Router(name="admin")
    router.message.filter(F.from_user.id == admin_id)
    router.callback_query.filter(F.from_user.id == admin_id)

    @router.message(Command("start"))
    async def admin_start(message: Message) -> None:
        await message.answer(
            "Панель поддержки активна.\n"
            "Отвечайте reply на сообщения пользователей, чтобы бот пересылал ответы обратно."
        )

    @router.callback_query(F.data.startswith("admin:"))
    async def process_admin_action(
        callback: CallbackQuery,
        repo: SupportRepository,
    ) -> None:
        if callback.data is None:
            await callback.answer()
            return

        _, action, raw_user_id = callback.data.split(":")
        user_id = int(raw_user_id)

        if action == "block":
            await repo.block_user(user_id, reason="Blocked by admin")
            text = f"Пользователь <code>{user_id}</code> заблокирован."
        elif action == "unblock":
            await repo.unblock_user(user_id)
            text = f"Пользователь <code>{user_id}</code> разблокирован."
        else:
            await callback.answer("Неизвестное действие", show_alert=True)
            return

        if callback.message is not None:
            await callback.message.edit_reply_markup(
                reply_markup=admin_actions_keyboard(user_id=user_id, is_blocked=action == "block")
            )
            await callback.message.answer(text)

        await callback.answer()

    @router.message(F.reply_to_message)
    async def reply_to_user(
        message: Message,
        repo: SupportRepository,
    ) -> None:
        reply_message = message.reply_to_message
        if reply_message is None:
            return

        user_id = await repo.get_user_id_by_admin_message(reply_message.message_id)
        if user_id is None:
            return

        if await repo.is_blocked(user_id):
            await message.answer("Пользователь заблокирован. Сначала разблокируйте его.")
            return

        try:
            await message.send_copy(chat_id=user_id)
        except TelegramForbiddenError:
            await message.answer("Не удалось доставить сообщение: пользователь закрыл бот или заблокировал его.")
            return
        except TelegramBadRequest as exc:
            logger.exception("Failed to deliver admin reply")
            await message.answer(f"Ошибка отправки пользователю: <code>{html.escape(str(exc))}</code>")
            return

        await message.answer(
            "Ответ отправлен пользователю:\n"
            f"<code>{user_id}</code>"
        )

    return router


def get_user_router(admin_id: int) -> Router:
    router = Router(name="user")
    router.message.filter(F.from_user.id != admin_id)
    router.message.middleware(UserAccessMiddleware())

    @router.message(CommandStart())
    async def start_handler(message: Message) -> None:
        await message.answer(
            "Здравствуйте.\n"
            "Напишите ваш вопрос, и администрация скоро ответит вам."
        )

    @router.message()
    async def forward_to_admin(
        message: Message,
        repo: SupportRepository,
        settings: Settings,
        spam_guard: SpamGuard,
    ) -> None:
        user = message.from_user
        if user is None:
            return

        is_blocked = await repo.is_blocked(user.id)
        meta_message = await message.bot.send_message(
            chat_id=settings.admin_id,
            text=build_forward_header(user=user, message=message),
            reply_markup=admin_actions_keyboard(user_id=user.id, is_blocked=is_blocked),
        )

        copied_message = await message.send_copy(
            chat_id=settings.admin_id,
            reply_to_message_id=meta_message.message_id,
        )

        await repo.save_message_link(meta_message.message_id, user.id)
        await repo.save_message_link(copied_message.message_id, user.id)

        if spam_guard.has_recent_alert(user.id):
            logger.warning("Potential spam detected for user_id=%s", user.id)

    return router
