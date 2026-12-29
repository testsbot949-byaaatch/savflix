import httpx
import urllib.parse
from typing import List
from app.models import TorrentResult
from app.services.scrapers.base import BaseScraper

class YTSScraper(BaseScraper):
    name = "yts"

    # Official / mirror APIs that return JSON + magnets/hashes directly
    APIS = [
        "https://yts.mx/api/v2/list_movies.json",
        "https://movies-api.accel.li/api/v2/list_movies.json",
        "https://yts.lt/api/v2/list_movies.json",
    ]

    TRACKERS = [
        "udp://tracker.opentrackr.org:1337/announce",
        "udp://open.demonii.com:1337/announce",
        "udp://tracker.openbittorrent.com:6969/announce",
        "udp://exodus.desync.com:6969/announce",
    ]

    async def search(self, query: str) -> List[TorrentResult]:
        results: List[TorrentResult] = []
        params = {
            "query_term": query,
            "limit": 20,
            "sort_by": "seeds",
            "order_by": "desc",
        }

        for api in self.APIS:
            try:
                async with httpx.AsyncClient(timeout=12, follow_redirects=True) as client:
                    r = await client.get(api, params=params)
                    if r.status_code != 200:
                        continue
                    data = r.json()
                    if data.get("status") != "ok":
                        continue
                    movies = data.get("data", {}).get("movies") or []
                    for movie in movies:
                        title_base = movie.get("title_long") or movie.get("title", "")
                        year = movie.get("year")
                        for t in movie.get("torrents", []):
                            quality = t.get("quality", "Unknown")
                            size = t.get("size", "")
                            seeds = t.get("seeds") or 0
                            peers = t.get("peers") or 0
                            info_hash = t.get("hash", "").lower()
                            if not info_hash:
                                continue
                            dn = urllib.parse.quote(f"{title_base} [{quality}]")
                            tr = "&".join(f"tr={urllib.parse.quote(tr)}" for tr in self.TRACKERS)
                            magnet = f"magnet:?xt=urn:btih:{info_hash}&dn={dn}&{tr}"
                            results.append(
                                TorrentResult(
                                    title=f"{title_base} [{quality}]",
                                    magnet=magnet,
                                    size=size,
                                    seeders=seeds,
                                    leechers=peers,
                                    source=self.name,
                                    quality=quality,
                                    info_hash=info_hash,
                                )
                            )
                            if len(results) >= self.max_results:
                                return results
                    if results:
                        return results
            except Exception:
                continue
        return results
