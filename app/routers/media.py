from fastapi import APIRouter, HTTPException, Query
from app.services.tmdb import tmdb
from app.services.omdb import enrich_with_omdb
from app.models import MovieDetails, TVDetails, SearchResponse

router = APIRouter(tags=["Media"])


@router.get("/movie/{tmdb_id}", response_model=MovieDetails)
async def get_movie(tmdb_id: int):
    if not tmdb.api_key:
        raise HTTPException(status_code=503, detail="TMDB_API_KEY not configured")
    try:
        movie = await tmdb.get_movie(tmdb_id)
        movie.omdb = await enrich_with_omdb(movie.imdb_id)
        return movie
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Movie not found: {e}")


@router.get("/tv/{tmdb_id}", response_model=TVDetails)
async def get_tv(tmdb_id: int):
    if not tmdb.api_key:
        raise HTTPException(status_code=503, detail="TMDB_API_KEY not configured")
    try:
        show = await tmdb.get_tv(tmdb_id)
        imdb = (show.external_ids or {}).get("imdb_id")
        show.omdb = await enrich_with_omdb(imdb)
        return show
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"TV show not found: {e}")


@router.get("/trending", response_model=SearchResponse)
async def trending(
    type: str = Query("movie", pattern="^(movie|tv)$"),
    window: str = Query("week", pattern="^(day|week)$"),
):
    if not tmdb.api_key:
        raise HTTPException(status_code=503, detail="TMDB_API_KEY not configured")
    return await tmdb.trending(media_type=type, time_window=window)


@router.get("/popular", response_model=SearchResponse)
async def popular(
    type: str = Query("movie", pattern="^(movie|tv)$"),
    page: int = Query(1, ge=1, le=50),
):
    if not tmdb.api_key:
        raise HTTPException(status_code=503, detail="TMDB_API_KEY not configured")
    return await tmdb.popular(media_type=type, page=page)
