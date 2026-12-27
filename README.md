# Telegram Searching Bot

A production-ready Telegram Searching Bot built with Python (`aiogram v3`), SQLite `FTS5`, and structured modular architecture.

## Core Features

1. **Indexing & Storage:**
   - Automatically indexes messages, files, documents, captions, and links from authorized chats/channels/groups.
   - Robust SQLite metadata storage with FTS5 Full-Text Search.
   - Deduplication by `(chat_id, message_id)` and soft-delete/edit handling.

2. **Search & UX:**
   - Private commands: `/start`, `/search <query>`, `/stats`, `/help`.
   - Inline queries (`@botname query`) for instant results anywhere.
   - Advanced filters: exact phrases (`"..."`), word exclusions (`-word`), and type filters (`type:document`).
   - Paginated results with inline buttons and deep links to source messages.

3. **Access Control & Ops:**
   - Role-based configuration via `.env`.
   - Structured logging and asynchronous execution.

## Setup Instructions

1. **Clone & Install Dependencies:**
   ```bash
   git clone https://github.com/asikpromax24-del/Searching.git
   cd Searching
   pip install -r requirements.txt
   ```

2. **Configure Environment Variables:**
   Copy `.env.example` to `.env` and fill in your details:
   ```bash
   cp .env.example .env
   ```
   Edit `.env`:
   ```env
   BOT_TOKEN=your_telegram_bot_token
   ADMIN_IDS=123456789
   ALLOWED_CHATS=-1001234567890
   DB_PATH=searching.db
   ```

3. **Run the Bot:**
   ```bash
   python bot.py
   ```

## Deployment (Docker / Render)
- Create a Dockerfile or deploy directly to Render as a Background Worker using `python bot.py`.
