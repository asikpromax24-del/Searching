import asyncio
import logging
import sys
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery

from config import BOT_TOKEN, ADMIN_IDS, ALLOWED_CHATS, DB_PATH
from db import Database
from indexer import process_message_for_indexing
from search import SearchEngine

logging.basicConfig(level=logging.INFO, stream=sys.stdout)
logger = logging.getLogger(__name__)

db = Database(DB_PATH)
search_engine = SearchEngine(db)

async def start_handler(message: Message):
    await message.answer(
        "👋 Welcome to the Search Bot!\n\n"
        "Send me any keyword to search indexed files, or forward files to me to index them."
    )

async def search_handler(message: Message):
    if ALLOWED_CHATS and message.chat.id not in ALLOWED_CHATS:
        if message.from_user.id not in ADMIN_IDS:
            return

    query = message.text
    if message.text.startswith("/search"):
        query = message.text[len("/search"):].strip()

    if not query:
        await message.answer("Please provide a search query. Example: `/search python`", parse_mode="Markdown")
        return

    results = await search_engine.search(query, limit=10)
    if not results:
        await message.answer("❌ No files found matching your query.")
        return

    text = f"🔍 Search results for *{query}*:\n\n"
    keyboard_buttons = []
    
    for idx, file in enumerate(results, 1):
        size_mb = round(file["file_size"] / (1024 * 1024), 2) if file["file_size"] else 0
        text += f"{idx}. {file['file_name']} (`{size_mb} MB`)\n"
        keyboard_buttons.append([
            InlineKeyboardButton(
                text=f"📥 {file['file_name'][:35]}",
                callback_data=f"get_{file['file_unique_id']}"
            )
        ])

    keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
    await message.answer(text, reply_markup=keyboard, parse_mode="Markdown")

async def callback_file_handler(callback: CallbackQuery):
    data = callback.data
    if data.startswith("get_"):
        file_unique_id = data[len("get_"):]
        file_record = await db.get_file_by_id(file_unique_id)
        if file_record:
            await callback.message.answer_document(
                document=file_record["file_id"],
                caption=f"📂 {file_record['file_name']}"
            )
            await callback.answer("File sent successfully!")
        else:
            await callback.answer("File not found in database.", show_alert=True)

async def all_messages_handler(message: Message):
    # Index documents/media if sent to allowed chats or by admin
    if ALLOWED_CHATS and message.chat.id not in ALLOWED_CHATS:
        if message.from_user.id not in ADMIN_IDS:
            return
    await process_message_for_indexing(message, db)

async def main():
    if not BOT_TOKEN:
        logger.error("BOT_TOKEN is not set in environment variables!")
        sys.exit(1)

    await db.init()
    
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()

    dp.message.register(start_handler, Command("start"))
    dp.message.register(search_handler, Command("search"))
    dp.callback_query.register(callback_file_handler, F.data.startswith("get_"))
    dp.message.register(all_messages_handler, F.document | F.video | F.audio | F.animation)
    dp.message.register(search_handler, F.text & ~F.text.startswith("/"))

    logger.info("Starting bot polling...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())