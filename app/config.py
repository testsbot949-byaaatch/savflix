from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    tmdb_api_key: str = "ff704eaa848a2652d45ae4d456dfb662"
    omdb_api_key: str = ""

    database_url: str = "postgres://b00b9569a0276189645c88c6a9037b6b5ab98741a6fd09a44b64533d0a550a09:sk_llofAnth2j2bdTX48fRXp@db.prisma.io:5432/postgres?sslmode=require"

    base_url: str = ""
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False

    # Self-hosted Webtor base URL (e.g. https://webtor-production.up.railway.app)
    # When set, Play uses this instead of the internal streamer.
    webtor_url: str = ""

    enable_piratebay: bool = True
    enable_1337x: bool = True
    scraper_timeout: int = 15
    max_results_per_source: int = 25
    user_agent: str = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    )
    min_seeders: int = 0

    tmdb_base: str = "https://api.themoviedb.org/3"
    tmdb_image_base: str = "https://image.tmdb.org/t/p"


@lru_cache
def get_settings() -> Settings:
    return Settings()
