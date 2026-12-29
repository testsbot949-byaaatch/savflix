import httpx
from typing import Optional, List, Dict, Any
from app.config import get_settings
from app.models import MediaItem, SearchResponse, MovieDetails, TVDetails, Genre

settings = get_settings()


class TMDBClient:
    def __init__(self):
        self.api_key = settings.tmdb_api_key
        self.base = settings.tmdb_base
        self.image_base = settings.tmdb_image_base

    def _headers(self) -> dict:
        return {"Accept": "application/json"}

    def _params(self, extra: Optional[dict] = None) -> dict:
        p = {"api_key": self.api_key, "language": "en-US"}
        if extra:
            p.update(extra)
        return p

    def _full_poster(self, path: Optional[str], size: str = "w500") -> Optional[str]:
        if not path:
            return None
        return f"{self.image_base}/{size}{path}"

    def _full_backdrop(self, path: Optional[str], size: str = "w1280") -> Optional[str]:
        if not path:
            return None
        return f"{self.image_base}/{size}{path}"

    async def search(self, query: str, media_type: str = "movie", page: int = 1) -> SearchResponse:
        endpoint = "search/movie" if media_type == "movie" else "search/tv"
        async with httpx.AsyncClient(timeout=15) as client:
            r = await client.get(
                f"{self.base}/{endpoint}",
                params=self._params({"query": query, "page": page, "include_adult": False}),
                headers=self._headers(),
            )
            r.raise_for_status()
            data = r.json()

        results = []
        for item in data.get("results", []):
            title = item.get("title") or item.get("name") or ""
            results.append(
                MediaItem(
                    id=item["id"],
                    title=title,
                    original_title=item.get("original_title") or item.get("original_name"),
                    overview=item.get("overview"),
                    release_date=item.get("release_date") or item.get("first_air_date"),
                    poster_path=self._full_poster(item.get("poster_path")),
                    backdrop_path=self._full_backdrop(item.get("backdrop_path")),
                    vote_average=item.get("vote_average"),
                    vote_count=item.get("vote_count"),
                    media_type=media_type,
                    genre_ids=item.get("genre_ids", []),
                    popularity=item.get("popularity"),
                )
            )

        return SearchResponse(
            page=data.get("page", 1),
            total_results=data.get("total_results", 0),
            total_pages=data.get("total_pages", 0),
            results=results,
        )

    async def get_movie(self, tmdb_id: int) -> MovieDetails:
        async with httpx.AsyncClient(timeout=15) as client:
            r = await client.get(
                f"{self.base}/movie/{tmdb_id}",
                params=self._params({"append_to_response": "external_ids,videos,credits"}),
                headers=self._headers(),
            )
            r.raise_for_status()
            data = r.json()

        genres = [Genre(id=g["id"], name=g["name"]) for g in data.get("genres", [])]

        videos = data.get("videos", {}).get("results", [])
        trailer = next((v for v in videos if v.get("site") == "YouTube" and v.get("type") == "Trailer"), None)

        cast = []
        for c in data.get("credits", {}).get("cast", [])[:12]:
            cast.append({
                "name": c.get("name"),
                "character": c.get("character"),
                "profile_path": self._full_poster(c.get("profile_path"), "w185") if c.get("profile_path") else None,
            })

        details = MovieDetails(
            id=data["id"],
            title=data.get("title", ""),
            original_title=data.get("original_title"),
            overview=data.get("overview"),
            release_date=data.get("release_date"),
            runtime=data.get("runtime"),
            poster_path=self._full_poster(data.get("poster_path")),
            backdrop_path=self._full_backdrop(data.get("backdrop_path")),
            vote_average=data.get("vote_average"),
            vote_count=data.get("vote_count"),
            genres=genres,
            status=data.get("status"),
            tagline=data.get("tagline"),
            imdb_id=data.get("imdb_id") or (data.get("external_ids") or {}).get("imdb_id"),
            budget=data.get("budget"),
            revenue=data.get("revenue"),
            homepage=data.get("homepage"),
            production_companies=data.get("production_companies", []),
            spoken_languages=data.get("spoken_languages", []),
            external_ids=data.get("external_ids"),
        )
        details.trailer_key = trailer.get("key") if trailer else None
        details.cast = cast
        return details

    async def get_tv(self, tmdb_id: int) -> TVDetails:
        async with httpx.AsyncClient(timeout=15) as client:
            r = await client.get(
                f"{self.base}/tv/{tmdb_id}",
                params=self._params({"append_to_response": "external_ids,videos,credits"}),
                headers=self._headers(),
            )
            r.raise_for_status()
            data = r.json()

        genres = [Genre(id=g["id"], name=g["name"]) for g in data.get("genres", [])]

        videos = data.get("videos", {}).get("results", [])
        trailer = next((v for v in videos if v.get("site") == "YouTube" and v.get("type") == "Trailer"), None)

        cast = []
        for c in data.get("credits", {}).get("cast", [])[:12]:
            cast.append({
                "name": c.get("name"),
                "character": c.get("character"),
                "profile_path": self._full_poster(c.get("profile_path"), "w185") if c.get("profile_path") else None,
            })

        details = TVDetails(
            id=data["id"],
            name=data.get("name", ""),
            original_name=data.get("original_name"),
            overview=data.get("overview"),
            first_air_date=data.get("first_air_date"),
            last_air_date=data.get("last_air_date"),
            number_of_seasons=data.get("number_of_seasons"),
            number_of_episodes=data.get("number_of_episodes"),
            poster_path=self._full_poster(data.get("poster_path")),
            backdrop_path=self._full_backdrop(data.get("backdrop_path")),
            vote_average=data.get("vote_average"),
            vote_count=data.get("vote_count"),
            genres=genres,
            status=data.get("status"),
            tagline=data.get("tagline"),
            homepage=data.get("homepage"),
            external_ids=data.get("external_ids"),
        )
        details.trailer_key = trailer.get("key") if trailer else None
        details.cast = cast
        return details

    async def trending(self, media_type: str = "movie", time_window: str = "week") -> SearchResponse:
        async with httpx.AsyncClient(timeout=15) as client:
            r = await client.get(
                f"{self.base}/trending/{media_type}/{time_window}",
                params=self._params(),
                headers=self._headers(),
            )
            r.raise_for_status()
            data = r.json()

        results = []
        for item in data.get("results", []):
            title = item.get("title") or item.get("name") or ""
            results.append(
                MediaItem(
                    id=item["id"],
                    title=title,
                    original_title=item.get("original_title") or item.get("original_name"),
                    overview=item.get("overview"),
                    release_date=item.get("release_date") or item.get("first_air_date"),
                    poster_path=self._full_poster(item.get("poster_path")),
                    backdrop_path=self._full_backdrop(item.get("backdrop_path")),
                    vote_average=item.get("vote_average"),
                    vote_count=item.get("vote_count"),
                    media_type=item.get("media_type", media_type),
                    genre_ids=item.get("genre_ids", []),
                    popularity=item.get("popularity"),
                )
            )

        return SearchResponse(
            page=1,
            total_results=len(results),
            total_pages=1,
            results=results,
        )

    async def popular(self, media_type: str = "movie", page: int = 1) -> SearchResponse:
        endpoint = "movie/popular" if media_type == "movie" else "tv/popular"
        async with httpx.AsyncClient(timeout=15) as client:
            r = await client.get(
                f"{self.base}/{endpoint}",
                params=self._params({"page": page}),
                headers=self._headers(),
            )
            r.raise_for_status()
            data = r.json()

        results = []
        for item in data.get("results", []):
            title = item.get("title") or item.get("name") or ""
            results.append(
                MediaItem(
                    id=item["id"],
                    title=title,
                    original_title=item.get("original_title") or item.get("original_name"),
                    overview=item.get("overview"),
                    release_date=item.get("release_date") or item.get("first_air_date"),
                    poster_path=self._full_poster(item.get("poster_path")),
                    backdrop_path=self._full_backdrop(item.get("backdrop_path")),
                    vote_average=item.get("vote_average"),
                    vote_count=item.get("vote_count"),
                    media_type=media_type,
                    genre_ids=item.get("genre_ids", []),
                    popularity=item.get("popularity"),
                )
            )

        return SearchResponse(
            page=data.get("page", 1),
            total_results=data.get("total_results", 0),
            total_pages=data.get("total_pages", 0),
            results=results,
        )


tmdb = TMDBClient()
