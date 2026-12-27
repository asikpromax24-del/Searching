import sqlite3
import asyncio
from typing import List, Dict, Any, Optional
from config import config

class Database:
    def __init__(self, db_path: str = config.DB_PATH):
        self.db_path = db_path

    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    async def init_db(self):
        def _init():
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS messages (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        chat_id INTEGER,
                        message_id INTEGER,
                        user_id INTEGER,
                        username TEXT,
                        full_name TEXT,
                        text TEXT,
                        media_type TEXT,
                        file_id TEXT,
                        file_name TEXT,
                        date INTEGER,
                        is_deleted INTEGER DEFAULT 0,
                        UNIQUE(chat_id, message_id)
                    )
                """)
                cursor.execute("""
                    CREATE VIRTUAL TABLE IF NOT EXISTS messages_fts USING fts5(
                        text,
                        file_name,
                        content='messages',
                        content_rowid='id'
                    )
                """)
                cursor.execute("""
                    CREATE TRIGGER IF NOT EXISTS messages_ai AFTER INSERT ON messages BEGIN
                        INSERT INTO messages_fts(rowid, text, file_name) VALUES (new.id, new.text, new.file_name);
                    END;
                """)
                cursor.execute("""
                    CREATE TRIGGER IF NOT EXISTS messages_ad AFTER DELETE ON messages BEGIN
                        INSERT INTO messages_fts(messages_fts, rowid, text, file_name) VALUES('delete', old.id, old.text, old.file_name);
                    END;
                """)
                cursor.execute("""
                    CREATE TRIGGER IF NOT EXISTS messages_au AFTER UPDATE ON messages BEGIN
                        INSERT INTO messages_fts(messages_fts, rowid, text, file_name) VALUES('delete', old.id, old.text, old.file_name);
                        INSERT INTO messages_fts(rowid, text, file_name) VALUES (new.id, new.text, new.file_name);
                    END;
                """)
                conn.commit()
        await asyncio.to_thread(_init)

    async def upsert_message(self, data: Dict[str, Any]):
        def _upsert():
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO messages (chat_id, message_id, user_id, username, full_name, text, media_type, file_id, file_name, date, is_deleted)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
                    ON CONFLICT(chat_id, message_id) DO UPDATE SET
                        text=excluded.text,
                        media_type=excluded.media_type,
                        file_id=excluded.file_id,
                        file_name=excluded.file_name,
                        date=excluded.date,
                        is_deleted=0
                """, (
                    data.get("chat_id"),
                    data.get("message_id"),
                    data.get("user_id"),
                    data.get("username"),
                    data.get("full_name"),
                    data.get("text"),
                    data.get("media_type"),
                    data.get("file_id"),
                    data.get("file_name"),
                    data.get("date")
                ))
                conn.commit()
        await asyncio.to_thread(_upsert)

    async def soft_delete_message(self, chat_id: int, message_id: int):
        def _delete():
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("UPDATE messages SET is_deleted = 1 WHERE chat_id = ? AND message_id = ?", (chat_id, message_id))
                conn.commit()
        await asyncio.to_thread(_delete)

    async def get_stats(self) -> Dict[str, int]:
        def _stats():
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM messages WHERE is_deleted = 0")
                total_msgs = cursor.fetchone()[0]
                cursor.execute("SELECT COUNT(DISTINCT chat_id) FROM messages WHERE is_deleted = 0")
                total_chats = cursor.fetchone()[0]
                cursor.execute("SELECT COUNT(*) FROM messages WHERE media_type != 'text' AND is_deleted = 0")
                total_files = cursor.fetchone()[0]
                return {"messages": total_msgs, "chats": total_chats, "files": total_files}
        return await asyncio.to_thread(_stats)

db = Database()
