from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import RedirectResponse
from app.services.tmdb import tmdb
from app.services.scrapers.aggregator import aggregator
from app.models import ResolveResponse, StreamsResponse, StreamObject, TorrentResult
from app.config import get_settings
from typing import List
import urllib.parse

router = APIRouter(tags=["Resolve & Streams"])
settings = get_settings()


def _build_query(title: str, year: str | None) -> str:
    return f"{title} {year}" if year else title


def _to_streams(results: List[TorrentResult]) -> List[StreamObject]:
    streams = []
    for r in results:
        if not r.magnet and not r.info_hash:
            continue

        url = r.magnet
        if not url and r.info_hash:
            url = f"magnet:?xt=urn:btih:{r.info_hash}&dn={urllib.parse.quote(r.title)}"

        label_parts = []
        if r.quality and r.quality != "Unknown":
            label_parts.append(r.quality)
        if r.size:
            label_parts.append(r.size)
        if r.seeders is not None:
            label_parts.append(f"{r.seeders} seeds")
        label_parts.append(r.source)

        name = " • ".join(label_parts)

        streams.append(
            StreamObject(
                name=name,
                title=r.title,
                url=url,
                quality=r.quality,
                size=r.size,
                seeders=r.seeders,
                source=r.source,
                infoHash=r.info_hash,
                behaviorHints={
                    "bingeGroup": f"savflix-{r.quality or 'any'}",
                    "notWebReady": True,
                },
            )
        )
    return streams


@router.get("/resolve/{tmdb_id}", response_model=ResolveResponse)
async def resolve_torrents(
    tmdb_id: int,
    type: str = Query("movie", pattern="^(movie|tv)$"),
):
    if not tmdb.api_key:
        raise HTTPException(status_code=503, detail="TMDB_API_KEY not configured")

    try:
        if type == "movie":
            media = await tmdb.get_movie(tmdb_id)
            title = media.title
            year = (media.release_date or "")[:4] or None
            imdb_id = media.imdb_id
        else:
            media = await tmdb.get_tv(tmdb_id)
            title = media.name
            year = (media.first_air_date or "")[:4] or None
            imdb_id = (media.external_ids or {}).get("imdb_id")
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Media not found: {e}")

    query = _build_query(title, year)
    results, sources = await aggregator.search(query)

    return ResolveResponse(
        tmdb_id=tmdb_id,
        title=title,
        year=year,
        imdb_id=imdb_id,
        results=results,
        sources_queried=sources,
    )


@router.get("/streams/{tmdb_id}", response_model=StreamsResponse)
async def get_streams(
    tmdb_id: int,
    type: str = Query("movie", pattern="^(movie|tv)$"),
):
    if not tmdb.api_key:
        raise HTTPException(status_code=503, detail="TMDB_API_KEY not configured")

    try:
        if type == "movie":
            media = await tmdb.get_movie(tmdb_id)
            title = media.title
            year = (media.release_date or "")[:4] or None
            imdb_id = media.imdb_id
        else:
            media = await tmdb.get_tv(tmdb_id)
            title = media.name
            year = (media.first_air_date or "")[:4] or None
            imdb_id = (media.external_ids or {}).get("imdb_id")
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Media not found: {e}")

    query = _build_query(title, year)
    results, sources = await aggregator.search(query)
    streams = _to_streams(results)

    return StreamsResponse(
        tmdb_id=tmdb_id,
        title=title,
        year=year,
        imdb_id=imdb_id,
        streams=streams,
        sources_queried=sources,
    )


@router.get("/download/{tmdb_id}")
async def download_best(
    tmdb_id: int,
    type: str = Query("movie", pattern="^(movie|tv)$"),
    quality: str = Query(None, description="Prefer quality e.g. 1080p, 720p, 2160p"),
):
    if not tmdb.api_key:
        raise HTTPException(status_code=503, detail="TMDB_API_KEY not configured")

    try:
        if type == "movie":
            media = await tmdb.get_movie(tmdb_id)
            title = media.title
            year = (media.release_date or "")[:4] or None
        else:
            media = await tmdb.get_tv(tmdb_id)
            title = media.name
            year = (media.first_air_date or "")[:4] or None
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Media not found: {e}")

    query = _build_query(title, year)
    results, _ = await aggregator.search(query)

    if not results:
        raise HTTPException(status_code=404, detail="No torrents found")

    candidates = results
    if quality:
        q = quality.lower()
        filtered = [r for r in results if r.quality and q in r.quality.lower()]
        if filtered:
            candidates = filtered

    best = max(candidates, key=lambda r: r.seeders or 0)

    magnet = best.magnet
    if not magnet and best.info_hash:
        magnet = f"magnet:?xt=urn:btih:{best.info_hash}&dn={urllib.parse.quote(best.title)}"

    if not magnet:
        raise HTTPException(status_code=404, detail="No magnet available for best result")

    return RedirectResponse(url=magnet, status_code=302)


@router.get("/magnet/{info_hash}")
async def magnet_by_hash(info_hash: str, dn: str = Query("download")):
    magnet = f"magnet:?xt=urn:btih:{info_hash}&dn={urllib.parse.quote(dn)}"
    return RedirectResponse(url=magnet, status_code=302)
