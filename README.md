# Professional Telegram Searching Bot (Pro Edition)

A fully-featured, ultra-fast, professional Telegram Searching Bot built with Python (`aiogram v3`), SQLite `FTS5` (Full Text Search), Pagination, Inline Query support (`@botname`), Force Subscriptions, User Analytics, and Broadcast capabilities.

## 🚀 Pro Features

1. **Advanced Indexing & FTS5 Storage:**
   - Automatically indexes documents, videos, audio, animations, and photos from allowed chats, groups, or channels.
   - Powered by SQLite `FTS5` Virtual Tables for lightning-fast keyword matching and fuzzy search.
   - Built-in user analytics and tracking.

2. **Rich Search & UX:**
   - Inline Search Mode: Type `@botname <query>` in any chat to instantly share files.
   - Advanced filters like `type:video`, `type:audio`, `type:document`.
   - Dynamic Pagination (Next/Prev buttons) for large result sets.
   - Force Subscription support (`FORCE_SUB_CHANNEL`) to grow your community.

3. **Admin & Ops:**
   - `/stats`: View total indexed files, total active users, and storage footprint in MB.
   - `/broadcast`: Send formatted markdown announcements to all bot users.
   - Role-based security via `.env` (`ADMIN_IDS`, `ALLOWED_CHATS`).

## Setup & Deployment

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
   FORCE_SUB_CHANNEL=@your_channel_username
   ```

3. **Run the Bot:**
   ```bash
   python bot.py
   ```