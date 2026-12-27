import asyncio
import re
from typing import List, Dict, Any, Optional
from db import db

class SearchEngine:
    def parse_query(self, raw_query: str) -> Dict[str, Any]:
        media_type = None
        exact_phrases = re.findall(r'"([^"]+)"', raw_query)
        cleaned = re.sub(r'"[^"]+"', '', raw_query)
        
        exclusions = re.findall(r'-(\w+)', cleaned)
        cleaned = re.sub(r'-\w+', '', cleaned)
        
        words = cleaned.strip().split()
        fts_tokens = []
        for word in words:
            if word.lower().startswith("type:"):
                media_type = word.split(":", 1)[1].lower()
            else:
                fts_tokens.append(word)
                
        for phrase in exact_phrases:
            fts_tokens.append(f'"{phrase}"')
            
        fts_query = " ".join(fts_tokens)
        return {
            "fts_query": fts_query,
            "media_type": media_type,
            "exclusions": exclusions
        }

    async def search(self, raw_query: str, limit: int = 5, offset: int = 0) -> List[Dict[str, Any]]:
        parsed = self.parse_query(raw_query)
        fts_query = parsed["fts_query"]
        media_type = parsed["media_type"]
        exclusions = parsed["exclusions"]

        def _search():
            with db.get_connection() as conn:
                cursor = conn.cursor()
                if not fts_query.strip():
                    query = "SELECT m.* FROM messages m WHERE m.is_deleted = 0"
                    params: list = []
                    if media_type:
                        query += " AND m.media_type = ?"
                        params.append(media_type)
                    query += " ORDER BY m.date DESC LIMIT ? OFFSET ?"
                    params.extend([limit, offset])
                    cursor.execute(query, params)
                else:
                    query = """
                        SELECT m.* FROM messages m
                        JOIN messages_fts f ON m.id = f.rowid
                        WHERE messages_fts MATCH ? AND m.is_deleted = 0
                    """
                    params = [fts_query]
                    if media_type:
                        query += " AND m.media_type = ?"
                        params.append(media_type)
                    query += " ORDER BY m.date DESC LIMIT ? OFFSET ?"
                    params.extend([limit, offset])
                    cursor.execute(query, params)
                
                rows = [dict(row) for row in cursor.fetchall()]
                
                if exclusions:
                    filtered = []
                    for row in rows:
                        text = (row.get("text") or "").lower()
                        if not any(exc.lower() in text for exc in exclusions):
                            filtered.append(row)
                    return filtered
                return rows

        return await asyncio.to_thread(_search)

search_engine = SearchEngine()
