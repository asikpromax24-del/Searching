import logging
import sys
import asyncio
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, Message, CallbackQuery, InlineQuery, InlineQueryResultArticle, InputTextMessageContent
from config import config
from db import db
from indexer import index_message
from search import search_engine

logging.basicConfig(level=logging.INFO, stream=sys.stdout)
logger = logging.getLogger(__name__)

if not config.BOT_TOKEN:
    logger.error("BOT_TOKEN is missing in environment variables!")
    sys.exit(1)

bot = Bot(token=config.BOT_TOKEN)
dp = Dispatcher()

@dp.message(Command("start"))
async def cmd_start(message: Message):
    bot_user = await bot.get_me()
    await message.answer(
        "👋 Welcome to the Telegram Searching Bot!\n\n"
        "I can index messages and documents from authorized chats and let you search them instantly.\n\n"
        "Commands:\n"
        "/search <query> - Search indexed messages\n"
        "/type <doc|link|text> - Filter search by media type\n"
        "/stats - Show bot statistics\n"
        "/help - Show help instructions\n\n"
        f"You can also use inline mode: type `@{bot_user.username} <query>` in any chat!"
    )

@dp.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(
        "📖 **Search Help & Syntax:**\n\n"
        "• Standard search: `/search python tutorial`\n"
        "• Exact phrase: `/search \"machine learning\"`\n"
        "• Exclude words: `/search python -django`\n"
        "• Media type filter: `/search type:document pdf`\n"
        "• Inline query: `@botname query`"
    )

@dp.message(Command("stats"))
async def cmd_stats(message: Message):
    stats = await db.get_stats()
    await message.answer(
        f"📊 **Bot Statistics:**\n\n"
        f"• Indexed Messages: {stats['messages']}\n"
        f"• Monitored Chats: {stats['chats']}\n"
        f"• Files/Media Stored: {stats['files']}"
    )

@dp.message(Command("search"))
async def cmd_search(message: Message):
    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        await message.answer("Please provide a search query. Example: `/search python`", parse_mode="Markdown")
        return
    query = args[1]
    results = await search_engine.search(query, limit=5, offset=0)
    if not results:
        await message.answer("❌ No results found.")
        return
    text, markup = format_search_results(query, results, 0)
    await message.answer(text, reply_markup=markup, parse_mode="Markdown", disable_web_page_preview=True)

@dp.callback_query(F.data.startswith("page:"))
async def callback_pagination(callback: CallbackQuery):
    _, query, offset_str = callback.data.split(":")
    offset = int(offset_str)
    results = await search_engine.search(query, limit=5, offset=offset)
    if not results:
        await callback.answer("No more results.", show_alert=True)
        return
    text, markup = format_search_results(query, results, offset)
    await callback.message.edit_text(text, reply_markup=markup, parse_mode="Markdown", disable_web_page_preview=True)
    await callback.answer()

def format_search_results(query: str, results: list, offset: int):
    text_out = f"🔍 **Search Results for:** `{query}`\n\n"
    for i, res in enumerate(results, start=offset + 1):
        snippet = (res.get("text") or res.get("file_name") or "No text")[:150]
        chat_id = res.get("chat_id")
        msg_id = res.get("message_id")
        media_type = res.get("media_type", "text")
        
        link_str = ""
        if str(chat_id).startswith("-100"):
            clean_chat_id = str(chat_id)[4:]
            link_str = f"[Jump to Message](https://t.me/c/{clean_chat_id}/{msg_id})"
        
        text_out += f"{i}. **[{media_type.upper()}]** {snippet}\n"
        if link_str:
            text_out += f"   🔗 {link_str}\n"
        text_out += "\n"

    buttons = []
    if offset > 0:
        buttons.append(InlineKeyboardButton(text="⬅️ Prev", callback_data=f"page:{query}:{max(0, offset - 5)}"))
    if len(results) == 5:
        buttons.append(InlineKeyboardButton(text="Next ➡️", callback_data=f"page:{query}:{offset + 5}"))
    
    markup = InlineKeyboardMarkup(inline_keyboard=[buttons]) if buttons else None
    return text_out, markup

@dp.inline_query()
async def inline_search(inline_query: InlineQuery):
    query = inline_query.query.strip()
    if not query:
        await inline_query.answer([], cache_time=1)
        return
    results = await search_engine.search(query, limit=10, offset=0)
    articles = []
    for res in results:
        snippet = (res.get("text") or res.get("file_name") or "No text")
        chat_id = res.get("chat_id")
        msg_id = res.get("message_id")
        link = f"https://t.me/c/{str(chat_id)[4:]}/{msg_id}" if str(chat_id).startswith("-100") else "https://t.me/"
        articles.append(
            InlineQueryResultArticle(
                id=str(res["id"]),
                title=f"[{res.get('media_type', 'text').upper()}] {snippet[:50]}...",
                description=snippet[:100],
                input_message_content=InputTextMessageContent(message_text=f"🔍 **Search Result:**\n\n{snippet}\n\n🔗 {link}", parse_mode="Markdown")
            )
        )
    await inline_query.answer(articles, cache_time=5)

@dp.message(F.chat.type.in_(["group", "supergroup", "channel"]))
async def handle_group_messages(message: Message):
    await index_message(message)

@dp.edited_message()
async def handle_edited_messages(message: Message):
    await index_message(message)

@dp.message(F.delete_chat_photo | F.left_chat_member)
async def handle_deleted_messages(message: Message):
    await db.soft_delete_message(message.chat.id, message.message_id)

async def main():
    await db.init_db()
    logger.info("Database initialized successfully.")
    logger.info("Starting Telegram Searching Bot...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
