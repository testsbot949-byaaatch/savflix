from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import ORJSONResponse

from app.routers import search, media, resolve
from app.config import get_settings

settings = get_settings()

app = FastAPI(
    title="Savflix",
    description=(
        "Savflix — from-scratch movie metadata resolver & torrent scraper API.\n"
        "Supports search, details, torrent resolution, streaming magnets & one-click download."
    ),
    version="1.0.0",
    default_response_class=ORJSONResponse,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(search.router)
app.include_router(media.router)
app.include_router(resolve.router)


@app.get("/", tags=["Health"])
async def root():
    return {
        "status": "ok",
        "service": "savflix",
        "version": "1.0.0",
        "tmdb_configured": bool(settings.tmdb_api_key),
        "omdb_configured": bool(settings.omdb_api_key),
        "scrapers": {
            "piratebay": settings.enable_piratebay,
            "1337x": settings.enable_1337x,
        },
        "docs": "/docs",
        "endpoints": {
            "search": "/search?q=...",
            "movie": "/movie/{tmdb_id}",
            "tv": "/tv/{tmdb_id}",
            "resolve": "/resolve/{tmdb_id}",
            "streams": "/streams/{tmdb_id}",
            "download": "/download/{tmdb_id}",
        },
    }


@app.get("/health", tags=["Health"])
async def health():
    return {"status": "healthy"}
