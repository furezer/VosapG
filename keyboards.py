from __future__ import annotations

from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def admin_actions_keyboard(user_id: int, is_blocked: bool) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(
        text="🔒 Заблокировать пользователя",
        callback_data=f"admin:block:{user_id}",
    )
    builder.button(
        text="🔓 Разблокировать пользователя",
        callback_data=f"admin:unblock:{user_id}",
    )
    builder.adjust(1)

    markup = builder.as_markup()
    for row in markup.inline_keyboard:
        for button in row:
            if is_blocked and button.callback_data == f"admin:block:{user_id}":
                button.text = "✅ Пользователь заблокирован"
            elif not is_blocked and button.callback_data == f"admin:unblock:{user_id}":
                button.text = "ℹ️ Пользователь не заблокирован"
    return markup
