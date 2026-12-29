import httpx
from typing import Optional, Dict, Any
from app.config import get_settings

settings = get_settings()


async def enrich_with_omdb(imdb_id: Optional[str]) -> Optional[Dict[str, Any]]:
    if not settings.omdb_api_key or not imdb_id:
        return None

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(
                "https://www.omdbapi.com/",
                params={"apikey": settings.omdb_api_key, "i": imdb_id, "plot": "short"},
            )
            data = r.json()
            if data.get("Response") == "True":
                return {
                    "imdb_rating": data.get("imdbRating"),
                    "imdb_votes": data.get("imdbVotes"),
                    "metascore": data.get("Metascore"),
                    "rated": data.get("Rated"),
                    "awards": data.get("Awards"),
                    "box_office": data.get("BoxOffice"),
                    "director": data.get("Director"),
                    "writer": data.get("Writer"),
                    "actors": data.get("Actors"),
                    "plot": data.get("Plot"),
                }
    except Exception:
        pass
    return None
