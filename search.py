import difflib
from db import Database

class SearchEngine:
    def __init__(self, db: Database):
        self.db = db

    async def search(self, query: str, limit: int = 20):
        if not query or not query.strip():
            return []
        
        cleaned_query = query.strip()
        results = await self.db.search_files(query=cleaned_query, limit=limit)
        
        if not results:
            # Fallback to broader token-based or fuzzy if needed
            tokens = cleaned_query.split()
            if tokens:
                results = await self.db.search_files(query=tokens[0], limit=limit)

        return results