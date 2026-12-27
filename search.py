import aiosqlite
from config import DB_PATH

async def search_files(query:-str, limit:int=10):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT file_id, file_name, file_size, mime_type FROM files WHERE file_name LIKE ? LIMIT ?",
            (f"%{query}%", limit)
        ) as cursor:
            return await cursor.fetchall()