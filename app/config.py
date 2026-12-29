from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Keys — hardcoded so it just works on deploy
    tmdb_api_key: str = "ff704eaa848a2652d45ae4d456dfb662"
    omdb_api_key: str = ""

    # Public URL of this service (for generating absolute stream links)
    base_url: str = ""

    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False

    # Scrapers
    enable_piratebay: bool = True
    enable_1337x: bool = True
    scraper_timeout: int = 12
    max_results_per_source: int = 20
    user_agent: str = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
    min_seeders: int = 1

    # TMDB
    tmdb_base: str = "https://api.themoviedb.org/3"
    tmdb_image_base: str = "https://image.tmdb.org/t/p"


@lru_cache
def get_settings() -> Settings:
    return Settings()
