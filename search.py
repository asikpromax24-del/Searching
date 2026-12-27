from db import Database

class SearchEngine:
    def __init__(self, db: Database):
        self.db = db

    async def search(self, query: str, limit: int = 10, offset: int = 0):
        if not query or not query.strip():
            return await self.db.search_files([], limit=limit, offset=offset)

        cleaned_query = query.strip()
        mime_filter = None
        
        # Check for type filter e.g. type:video or type:audio or type:document
        parts = cleaned_query.split()
        filtered_tokens = []
        for part in parts:
            if part.lower().startswith("type:"):
                t = part.split(":", 1)[1].lower()
                if t == "video":
                    mime_filter = "video"
                elif t == "audio":
                    mime_filter = "audio"
                elif t == "doc" or t == "document":
                    mime_filter = "application"
                elif t == "image" or t == "photo":
                    mime_filter = "image"
            else:
                filtered_tokens.append(part)

        results = await self.db.search_files(filtered_tokens, mime_filter=mime_filter, limit=limit, offset=offset)
        return results