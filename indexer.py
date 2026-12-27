import logging
from aiogram.types import Message
from db import Database

logger = logging.getLogger(__name__)

async def process_message_for_indexing(message: Message, db: Database):
    file_obj = None
    mime_type = None
    file_name = None
    file_size = 0

    if message.document:
        file_obj = message.document
        file_name = file_obj.file_name or "unknown_document"
        mime_type = file_obj.mime_type
        file_size = file_obj.file_size or 0
    elif message.video:
        file_obj = message.video
        file_name = file_obj.file_name or f"video_{file_obj.file_unique_id}.mp4"
        mime_type = file_obj.mime_type
        file_size = file_obj.file_size or 0
    elif message.audio:
        file_obj = message.audio
        file_name = file_obj.file_name or f"audio_{file_obj.file_unique_id}.mp3"
        mime_type = file_obj.mime_type
        file_size = file_obj.file_size or 0
    elif message.animation:
        file_obj = message.animation
        file_name = file_obj.file_name or f"animation_{file_obj.file_unique_id}.mp4"
        mime_type = file_obj.mime_type
        file_size = file_obj.file_size or 0
    elif message.photo:
        # Highest resolution photo
        file_obj = message.photo[-1]
        file_name = f"photo_{file_obj.file_unique_id}.jpg"
        mime_type = "image/jpeg"
        file_size = file_obj.file_size or 0

    if file_obj:
        date_val = message.date.timestamp() if hasattr(message.date, "timestamp") else int(message.date)
        await db.add_file(
            file_unique_id=file_obj.file_unique_id,
            file_id=file_obj.file_id,
            file_name=file_name,
            file_size=file_size,
            mime_type=mime_type or "application/octet-stream",
            chat_id=message.chat.id,
            message_id=message.message_id,
            date_added=int(date_val)
        )
        logger.info(f"Indexed file: {file_name} ({file_obj.file_unique_id})")