import asyncio
import logging
import sys
import time
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import (
    Message,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    CallbackQuery,
    InlineQuery,
    InlineQueryResultCachedDocument,
    InlineQueryResultCachedVideo,
    InlineQueryResultCachedAudio
)

from config import BOT_TOKEN, ADMIN_IDS, ALLOWED_CHATS, DB_PATH, FORCE_SUB_CHANNEL
from db import Database
from indexer import process_message_for_indexing
from search import SearchEngine

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(name)s - %(message)s",
    stream=sys.stdout
)
logger = logging.getLogger(__name__)

db = Database(DB_PATH)
search_engine = SearchEngine(db)

PAGE_SIZE = 8

async def check_force_sub(bot: Bot, user_id: int) -> bool:
    if not FORCE_SUB_CHANNEL:
        return True
    try:
        chat_member = await bot.get_chat_member(chat_id=FORCE_SUB_CHANNEL, user_id=user_id)
        if chat_member.status in ["left", "kicked", "restricted"]:
            return False
        return True
    except Exception as e:
        logger.error(f"Error checking force sub for channel {FORCE_SUB_CHANNEL}: {e}")
        return False

async def get_force_sub_keyboard():
    channel = FORCE_SUB_CHANNEL.strip()
    if channel.startswith("-100"):
        channel_link = f"https://t.me/c/{abs(int(channel)) - 1000000000000}"
    elif channel.startswith("@"):
        channel_link = f"https://t.me/{channel.replace('@', '')}"
    else:
        channel_link = f"https://t.me/{channel}"
        
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📢 Join Channel", url=channel_link)],
        [InlineKeyboardButton(text="🔄 Verify Membership", callback_data="verify_sub")]
    ])

async def start_handler(message: Message):
    user = message.from_user
    await db.add_user(user.id, user.username or "", user.first_name or "", int(time.time()))

    if not await check_force_sub(message.bot, user.id):
        await message.answer(
            "⚠️ **Access Denied!**\n\n"
            "You must join our update channel to use this bot. Please join and click verify.",
            reply_markup=await get_force_sub_keyboard(),
            parse_mode="Markdown"
        )
        return

    await message.answer(
        f"👋 **Welcome, {user.first_name}!**\n\n"
        "🤖 **Professional Advanced Search Bot**\n"
        "Send me any keyword to search indexed files instantly, use inline search (`@botname query`), or forward files to index them.\n\n"
        "📌 **Commands:**\n"
        "• `/search <query>` - Search files\n"
        "• `/stats` - Bot statistics (Admin)\n"
        "• `/broadcast <text>` - Broadcast message (Admin)",
        parse_mode="Markdown"
    )

async def verify_sub_callback(callback: CallbackQuery):
    user_id = callback.from_user.id
    if await check_force_sub(callback.bot, user_id):
        try:
            await callback.message.edit_text(
                "✅ **Verification Successful!**\n\nYou can now use the bot. Send a keyword or click /search.",
                parse_mode="Markdown"
            )
        except Exception:
            await callback.message.answer(
                "✅ **Verification Successful!**\n\nYou can now use the bot. Send a keyword or click /search.",
                parse_mode="Markdown"
            )
        await callback.answer("Verified successfully!")
    else:
        await callback.answer("❌ You have not joined the channel yet! Please join first.", show_alert=True)

async def stats_handler(message: Message):
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("❌ You are not authorized to use this command.")
        return

    stats = await db.get_stats()
    total_size_mb = round(stats["total_size"] / (1024 * 1024), 2)
    
    await message.answer(
        f"📊 **Bot Statistics & Analytics**\n\n"
        f"📁 Total Indexed Files: `{stats['total_files']}`\n"
        f"👥 Total Users: `{stats['total_users']}`\n"
        f"💾 Total Files Size: `{total_size_mb} MB`\n"
        f"🚀 Status: `Operational & Pro`",
        parse_mode="Markdown"
    )

async def broadcast_handler(message: Message):
    if message.from_user.id not in ADMIN_IDS:
        return

    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        await message.answer("Usage: `/broadcast Your message here`", parse_mode="Markdown")
        return

    broadcast_text = parts[1]
    users = await db.get_all_users()
    
    status_msg = await message.answer(f"📢 Starting broadcast to {len(users)} users...")
    success = 0
    failed = 0

    for user_id in users:
        try:
            await message.bot.send_message(user_id, broadcast_text, parse_mode="Markdown")
            success += 1
            await asyncio.sleep(0.05)
        except Exception:
            failed += 1

    await status_msg.edit_text(
        f"📢 **Broadcast Completed!**\n\n"
        f"✅ Success: `{success}`\n"
        f"❌ Failed: `{failed}`",
        parse_mode="Markdown"
    )

async def search_handler(message: Message):
    if ALLOWED_CHATS and message.chat.id not in ALLOWED_CHATS and message.chat.type != "private":
        if message.from_user.id not in ADMIN_IDS:
            return

    if not await check_force_sub(message.bot, message.from_user.id):
        await message.answer(
            "⚠️ Please join our channel first to search files.",
            reply_markup=await get_force_sub_keyboard()
        )
        return

    query = message.text
    if message.text.startswith("/search"):
        query = message.text[len("/search"):].strip()

    if not query:
        await message.answer("Please provide a search query. Example: `/search python`", parse_mode="Markdown")
        return

    results = await search_engine.search(query, limit=PAGE_SIZE, offset=0)
    if not results:
        await message.answer("❌ No files found matching your query.")
        return

    text = f"🔍 Search results for *{query}* (Page 1):\n\n"
    keyboard_buttons = []
    
    for idx, file in enumerate(results, 1):
        size_mb = round(file["file_size"] / (1024 * 1024), 2) if file["file_size"] else 0
        text += f"{idx}. 📁 {file['file_name']} (`{size_mb} MB`)\n"
        keyboard_buttons.append([
            InlineKeyboardButton(
                text=f"📥 {file['file_name'][:32]}",
                callback_data=f"get_{file['file_unique_id']}"
            )
        ])

    nav_buttons = []
    if len(results) == PAGE_SIZE:
        nav_buttons.append(InlineKeyboardButton(text="➡️ Next", callback_data=f"page_{query[:15]}_1"))
    if nav_buttons:
        keyboard_buttons.append(nav_buttons)

    keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
    await message.answer(text, reply_markup=keyboard, parse_mode="Markdown")

async def pagination_callback(callback: CallbackQuery):
    data = callback.data
    if data.startswith("page_"):
        parts = data.split("_")
        query = parts[1]
        page = int(parts[2])
        offset = page * PAGE_SIZE

        results = await search_engine.search(query, limit=PAGE_SIZE, offset=offset)
        if not results:
            await callback.answer("No more files found.", show_alert=True)
            return

        text = f"🔍 Search results for *{query}* (Page {page + 1}):\n\n"
        keyboard_buttons = []

        for idx, file in enumerate(results, 1 + offset):
            size_mb = round(file["file_size"] / (1024 * 1024), 2) if file["file_size"] else 0
            text += f"{idx}. 📁 {file['file_name']} (`{size_mb} MB`)\n"
            keyboard_buttons.append([
                InlineKeyboardButton(
                    text=f"📥 {file['file_name'][:32]}",
                    callback_data=f"get_{file['file_unique_id']}"
                )
            ])

        nav_buttons = []
        if page > 0:
            nav_buttons.append(InlineKeyboardButton(text="⬅️ Prev", callback_data=f"page_{query}_{page - 1}"))
        if len(results) == PAGE_SIZE:
            nav_buttons.append(InlineKeyboardButton(text="➡️ Next", callback_data=f"page_{query}_{page + 1}"))
        
        if nav_buttons:
            keyboard_buttons.append(nav_buttons)

        keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
        try:
            await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="Markdown")
        except Exception:
            pass
        await callback.answer()

async def callback_file_handler(callback: CallbackQuery):
    data = callback.data
    if data.startswith("get_"):
        file_unique_id = data[len("get_"):]
        file_record = await db.get_file_by_id(file_unique_id)
        if file_record:
            try:
                await callback.message.answer_document(
                    document=file_record["file_id"],
                    caption=f"📂 {file_record['file_name']}\n🤖 Provided by Pro Search Bot"
                )
                await callback.answer("File sent successfully!")
            except Exception as e:
                logger.error(f"Error sending file: {e}")
                await callback.answer("Failed to send file. It might be expired or invalid.", show_alert=True)
        else:
            await callback.answer("File not found in database or expired.", show_alert=True)

async def inline_query_handler(inline_query: InlineQuery):
    query = inline_query.query.strip()
    results = await search_engine.search(query, limit=20, offset=0)
    
    inline_results = []
    for file in results:
        size_mb = round(file["file_size"] / (1024 * 1024), 2) if file["file_size"] else 0
        mime = file["mime_type"] or ""
        
        caption = f"📁 {file['file_name']} ({size_mb} MB)"
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📥 Download File", callback_data=f"get_{file['file_unique_id']}")]
        ])

        if "video" in mime:
            inline_results.append(
                InlineQueryResultCachedVideo(
                    id=file["file_unique_id"],
                    video_file_id=file["file_id"],
                    title=file["file_name"],
                    caption=caption,
                    reply_markup=keyboard
                )
            )
        elif "audio" in mime:
            inline_results.append(
                InlineQueryResultCachedAudio(
                    id=file["file_unique_id"],
                    audio_file_id=file["file_id"],
                    caption=caption,
                    reply_markup=keyboard
                )
            )
        else:
            inline_results.append(
                InlineQueryResultCachedDocument(
                    id=file["file_unique_id"],
                    document_file_id=file["file_id"],
                    title=file["file_name"],
                    caption=caption,
                    reply_markup=keyboard
                )
            )

    await inline_query.answer(inline_results, cache_time=1, is_personal=True)

async def all_messages_handler(message: Message):
    user = message.from_user
    if user:
        await db.add_user(user.id, user.username or "", user.first_name or "", int(time.time()))

    if ALLOWED_CHATS and message.chat.id not in ALLOWED_CHATS and message.chat.type != "private":
        if user and user.id not in ADMIN_IDS:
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
    dp.message.register(stats_handler, Command("stats"))
    dp.message.register(broadcast_handler, Command("broadcast"))
    dp.message.register(search_handler, Command("search"))
    
    dp.callback_query.register(verify_sub_callback, F.data == "verify_sub")
    dp.callback_query.register(pagination_callback, F.data.startswith("page_"))
    dp.callback_query.register(callback_file_handler, F.data.startswith("get_"))
    
    dp.inline_query.register(inline_query_handler)
    
    dp.message.register(all_messages_handler, F.document | F.video | F.audio | F.animation | F.photo)
    dp.message.register(search_handler, F.text & ~F.text.startswith("/"))

    logger.info("Starting professional pro bot polling...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())