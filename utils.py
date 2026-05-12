from __future__ import annotations

import html

from aiogram.types import Message, User


def build_forward_header(user: User, message: Message) -> str:
    username = f"@{html.escape(user.username)}" if user.username else "—"
    full_name = html.escape(user.full_name)
    content_type = html.escape(message.content_type)

    return (
        "📨 <b>Новое сообщение в поддержку</b>\n"
        f"<b>Имя:</b> {full_name}\n"
        f"<b>Username:</b> {username}\n"
        f"<b>User ID:</b> <code>{user.id}</code>\n"
        f"<b>Тип сообщения:</b> <code>{content_type}</code>\n"
        "Ответьте reply на это сообщение или на вложение ниже."
    )
