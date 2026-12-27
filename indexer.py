from aiogram.types import Message
from db import db
from config import config

async def index_message(message: Message):
    if config.ALLOWED_CHATS and message.chat.id not in config.ALLOWED_CHATS:
        if message.chat.type == "private":
            pass
        else:
            return

    chat_id = message.chat.id
    message_id = message.message_id
    user = message.from_user
    user_id = user.id if user else 0
    username = user.username if user else ""
    full_name = f"{user.first_name or ''} {user.last_name or ''}".strip() if user else ""
    date = int(message.date.timestamp()) if message.date else 0

    text = message.text or message.caption or ""
    media_type = "text"
    file_id = None
    file_name = None

    if message.document:
        media_type = "document"
        file_id = message.document.file_id
        file_name = message.document.file_name
    elif message.photo:
        media_type = "photo"
        file_id = message.photo[-1].file_id
    elif message.video:
        media_type = "video"
        file_id = message.video.file_id
        file_name = message.video.file_name
    elif message.audio:
        media_type = "audio"
        file_id = message.audio.file_id
        file_name = message.audio.file_name
    elif message.voice:
        media_type = "voice"
        file_id = message.voice.file_id
    elif message.animation:
        media_type = "animation"
        file_id = message.animation.file_id

    if not text and media_type == "text":
        return

    await db.upsert_message({
        "chat_id": chat_id,
        "message_id": message_id,
        "user_id": user_id,
        "username": username,
        "full_name": full_name,
        "text": text,
        "media_type": media_type,
        "file_id": file_id,
        "file_name": file_name,
        "date": date
    })
