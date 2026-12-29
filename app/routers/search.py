from fastapi import APIRouter, Query, HTTPException
from app.services.tmdb import tmdb
from app.models import SearchResponse

router = APIRouter(prefix="/search", tags=["Search"])


@router.get("", response_model=SearchResponse)
async def search_media(
    q: str = Query(..., min_length=1, description="Search query"),
    type: str = Query("movie", pattern="^(movie|tv)$"),
    page: int = Query(1, ge=1, le=50),
):
    if not tmdb.api_key:
        raise HTTPException(status_code=503, detail="TMDB_API_KEY not configured")
    return await tmdb.search(q, media_type=type, page=page)
