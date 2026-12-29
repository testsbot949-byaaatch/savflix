from abc import ABC, abstractmethod
from typing import List, Optional
import httpx
from app.models import TorrentResult
from app.config import get_settings
from app.services.scrapers.proxy import proxy_manager

settings = get_settings()

class BaseScraper(ABC):
    name: str = "base"

    def __init__(self):
        self.timeout = settings.scraper_timeout
        self.max_results = settings.max_results_per_source
        self.headers = {
            "User-Agent": settings.user_agent,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
        }

    async def _get_client(self) -> httpx.AsyncClient:
        """Create a client that optionally uses a rotating free proxy."""
        proxy = await proxy_manager.get_random_proxy()
        kwargs = {
            "timeout": self.timeout,
            "follow_redirects": True,
            "headers": self.headers,
        }
        if proxy:
            kwargs["proxy"] = proxy
        return httpx.AsyncClient(**kwargs)

    @abstractmethod
    async def search(self, query: str) -> List[TorrentResult]:
        pass

    def _guess_quality(self, title: str) -> str:
        t = title.lower()
        if "2160p" in t or "4k" in t or "uhd" in t:
            return "2160p"
        if "1080p" in t:
            return "1080p"
        if "720p" in t:
            return "720p"
        if "480p" in t:
            return "480p"
        if "cam" in t or "hdcam" in t:
            return "CAM"
        if "webrip" in t or "web-dl" in t or "webdl" in t:
            return "WEB"
        if "bluray" in t or "blu-ray" in t or "bdrip" in t:
            return "BluRay"
        return "Unknown"
