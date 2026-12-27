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
                CREATE VIRTUAL TABLE IF NOT EXISTS files_fts USING fts5(
                    file_name,
                    file_unique_id UNINDEXED,
                    content='files',
                    content_rowid='rowid'
                )
            """)
            # Triggers to keep FTS synchronized
            await db.execute("""
                CREATE TRIGGER IF NOT EXISTS files_ai AFTER INSERT ON files BEGIN
                    INSERT INTO files_fts(rowid, file_name, file_unique_id) VALUES (new.rowid, new.file_name, new.file_unique_id);
                END;
            """)
            await db.execute("""
                CREATE TRIGGER IF NOT EXISTS files_ad AFTER DELETE ON files BEGIN
                    INSERT INTO files_fts(files_fts, rowid, file_name, file_unique_id) VALUES('delete', old.rowid, old.file_name, old.file_unique_id);
                END;
            """)
            await db.execute("""
                CREATE TRIGGER IF NOT EXISTS files_au AFTER UPDATE ON files BEGIN
                    INSERT INTO files_fts(files_fts, rowid, file_name, file_unique_id) VALUES('delete', old.rowid, old.file_name, old.file_unique_id);
                    INSERT INTO files_fts(rowid, file_name, file_unique_id) VALUES (new.rowid, new.file_name, new.file_unique_id);
                END;
            """)
            
            # Users table for stats / broadcast
            await db.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    first_name TEXT,
                    date_joined INTEGER
                )
            """)
            await db.commit()

    async def add_user(self, user_id: int, username: str, first_name: str, date_joined: int):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT OR IGNORE INTO users (user_id, username, first_name, date_joined)
                VALUES (?, ?, ?, ?)
            """, (user_id, username, first_name, date_joined))
            await db.commit()

    async def get_all_users(self):
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("SELECT user_id FROM users")
            rows = await cursor.fetchall()
            return [row[0] for row in rows]

    async def get_stats(self):
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("SELECT COUNT(*) FROM files")
            total_files = (await cursor.fetchone())[0]
            
            cursor = await db.execute("SELECT COUNT(*) FROM users")
            total_users = (await cursor.fetchone())[0]
            
            cursor = await db.execute("SELECT SUM(file_size) FROM files")
            total_size = (await cursor.fetchone())[0] or 0
            
            return {
                "total_files": total_files,
                "total_users": total_users,
                "total_size": total_size
            }

    async def add_file(self, file_unique_id: str, file_id: str, file_name: str, file_size: int, mime_type: str, chat_id: int, message_id: int, date_added: int):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT OR REPLACE INTO files 
                (file_unique_id, file_id, file_name, file_size, mime_type, chat_id, message_id, date_added)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (file_unique_id, file_id, file_name, file_size, mime_type, chat_id, message_id, date_added))
            await db.commit()

    async def search_files(self, query_tokens: list, mime_filter: str = None, limit: int = 10, offset: int = 0):
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            
            if not query_tokens and not mime_filter:
                cursor = await db.execute("""
                    SELECT * FROM files 
                    ORDER BY date_added DESC 
                    LIMIT ? OFFSET ?
                """, (limit, offset))
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

            # Construct FTS5 query
            fts_query = " AND ".join([f'"{token.replace("'", "")}"*' for token in query_tokens if token])
            
            if fts_query:
                sql = """
                    SELECT f.* FROM files f
                    JOIN files_fts fts ON f.file_unique_id = fts.file_unique_id
                    WHERE files_fts MATCH ?
                """
                params = [fts_query]
            else:
                sql = "SELECT * FROM files WHERE 1=1"
                params = []

            if mime_filter:
                sql += " AND mime_type LIKE ?"
                params.append(f"%{mime_filter}%")

            sql += " ORDER BY f.date_added DESC LIMIT ? OFFSET ?"
            params.extend([limit, offset])

            try:
                cursor = await db.execute(sql, params)
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]
            except Exception as e:
                logger.error(f"FTS Search Error: {e}, falling back to LIKE")
                # Fallback to LIKE if FTS syntax fails
                like_sql = "SELECT * FROM files WHERE file_name LIKE ? "
                like_params = [f"%{' '.join(query_tokens)}%"]
                if mime_filter:
                    like_sql += " AND mime_type LIKE ?"
                    like_params.append(f"%{mime_filter}%")
                like_sql += " ORDER BY date_added DESC LIMIT ? OFFSET ?"
                like_params.extend([limit, offset])
                
                cursor = await db.execute(like_sql, like_params)
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

    async def get_file_by_id(self, file_unique_id: str):
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("SELECT * FROM files WHERE file_unique_id = ?", (file_unique_id,))
            row = await cursor.fetchone()
            return dict(row) if row else None