from pydantic import BaseModel, Field
from typing import Optional, List, Any

class MediaItem(BaseModel):
    id: int
    title: str
    original_title: Optional[str] = None
    overview: Optional[str] = None
    release_date: Optional[str] = None
    poster_path: Optional[str] = None
    backdrop_path: Optional[str] = None
    vote_average: Optional[float] = None
    vote_count: Optional[int] = None
    media_type: str = "movie"
    genre_ids: List[int] = []
    popularity: Optional[float] = None

class SearchResponse(BaseModel):
    page: int = 1
    total_results: int = 0
    total_pages: int = 0
    results: List[MediaItem] = []

class Genre(BaseModel):
    id: int
    name: str

class CastMember(BaseModel):
    name: str
    character: Optional[str] = None
    profile_path: Optional[str] = None

class MovieDetails(BaseModel):
    id: int
    title: str
    original_title: Optional[str] = None
    overview: Optional[str] = None
    release_date: Optional[str] = None
    runtime: Optional[int] = None
    poster_path: Optional[str] = None
    backdrop_path: Optional[str] = None
    vote_average: Optional[float] = None
    vote_count: Optional[int] = None
    genres: List[Genre] = []
    status: Optional[str] = None
    tagline: Optional[str] = None
    imdb_id: Optional[str] = None
    budget: Optional[int] = None
    revenue: Optional[int] = None
    homepage: Optional[str] = None
    production_companies: List[Any] = []
    spoken_languages: List[Any] = []
    external_ids: Optional[dict] = None
    omdb: Optional[dict] = None
    trailer_key: Optional[str] = None
    cast: List[CastMember] = []

class TVDetails(BaseModel):
    id: int
    name: str
    original_name: Optional[str] = None
    overview: Optional[str] = None
    first_air_date: Optional[str] = None
    last_air_date: Optional[str] = None
    number_of_seasons: Optional[int] = None
    number_of_episodes: Optional[int] = None
    poster_path: Optional[str] = None
    backdrop_path: Optional[str] = None
    vote_average: Optional[float] = None
    vote_count: Optional[int] = None
    genres: List[Genre] = []
    status: Optional[str] = None
    tagline: Optional[str] = None
    homepage: Optional[str] = None
    external_ids: Optional[dict] = None
    omdb: Optional[dict] = None
    trailer_key: Optional[str] = None
    cast: List[CastMember] = []

class TorrentResult(BaseModel):
    title: str
    magnet: Optional[str] = None
    size: Optional[str] = None
    seeders: Optional[int] = None
    leechers: Optional[int] = None
    source: str
    quality: Optional[str] = None
    type: Optional[str] = None
    info_hash: Optional[str] = None
    url: Optional[str] = None

class ResolveResponse(BaseModel):
    tmdb_id: int
    title: str
    year: Optional[str] = None
    imdb_id: Optional[str] = None
    results: List[TorrentResult] = []
    sources_queried: List[str] = []

class StreamObject(BaseModel):
    name: str
    title: str
    url: str
    quality: Optional[str] = None
    size: Optional[str] = None
    seeders: Optional[int] = None
    source: str
    infoHash: Optional[str] = None
    behaviorHints: Optional[dict] = None

class StreamsResponse(BaseModel):
    tmdb_id: int
    title: str
    year: Optional[str] = None
    imdb_id: Optional[str] = None
    streams: List[StreamObject] = []
    sources_queried: List[str] = []
