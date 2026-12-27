import aiosqlite
import logging

logger = logging.getLogger(__name__)

class Database:
    def __init__(self, db_path: str):
        self.db_path = db_path

    async def init(self):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                CREATE TABLE IF NOT EXISTS files (
                    file_unique_id TEXT PRIMARY KEY,
                    file_id TEXT NOT NULL,
                    file_name TEXT NOT NULL,
                    file_size INTEGER,
                    mime_type TEXT,
                    chat_id INTEGER,
                    message_id INTEGER,
                    date_added INTEGER
                )
            """)
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_file_name ON files(file_name)
            """)
            await db.commit()

    async def add_file(self, file_unique_id: str, file_id: str, file_name: str, file_size: int, mime_type: str, chat_id: int, message_id: int, date_added: int):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT OR REPLACE INTO files 
                (file_unique_id, file_id, file_name, file_size, mime_type, chat_id, message_id, date_added)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (file_unique_id, file_id, file_name, file_size, mime_type, chat_id, message_id, date_added))
            await db.commit()

    async def search_files(self, query: and_query := None, limit: int = 20):
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT * FROM files 
                WHERE file_name LIKE ? 
                ORDER BY date_added DESC 
                LIMIT ?
            """, (f"%{query}%", limit))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def get_file_by_id(self, file_unique_id: str):
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("SELECT * FROM files WHERE file_unique_id = ?", (file_unique_id,))
            row = await cursor.fetchone()
            return dict(row) if row else None