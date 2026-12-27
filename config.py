import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_IDS = [int(id_str.strip()) for id_str in os.getenv("ADMIN_IDS", "").split(",") if id_str.strip().isdigit()]
ALLOWED_CHATS = [int(id_str.strip()) for id_str in os.getenv("ALLOWED_CHATS", "").split(",") if id_str.strip().lstrip("-").isdigit()]
DB_PATH = os.getenv("DB_PATH", "searching.db")
FORCE_SUB_CHANNEL = os.getenv("FORCE_SUB_CHANNEL", "").strip()