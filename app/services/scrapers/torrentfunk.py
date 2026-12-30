import httpx
from typing import List
from app.models import TorrentResult
from app.services.scrapers.base import BaseScraper

class TorrentFunkScraper(BaseScraper):
    name = "torrentfunk"

    async def search(self, query: str) -> List[TorrentResult]:
        results: List[TorrentResult] = []
        try:
            url = "https://www.torrentfunk.com/api/search.json"
            params = {"q": query, "category": "movies", "limit": 20, "sort": "seeds"}
            async with httpx.AsyncClient(timeout=12, follow_redirects=True) as client:
                r = await client.get(url, params=params)
                if r.status_code != 200:
                    return results
                data = r.json()
                for item in data.get("results") or []:
                    title = item.get("name") or ""
                    magnet = item.get("magnet")
                    info_hash = item.get("infohash")
                    size = item.get("size")
                    seeds = item.get("seeds") or 0
                    if not magnet and info_hash:
                        magnet = f"magnet:?xt=urn:btih:{info_hash}&dn={title}"
                    if not magnet:
                        continue
                    results.append(
                        TorrentResult(
                            title=title,
                            magnet=magnet,
                            size=size,
                            seeders=seeds,
                            leechers=item.get("peers"),
                            source=self.name,
                            quality=self._guess_quality(title),
                            info_hash=info_hash,
                        )
                    )
                    if len(results) >= self.max_results:
                        break
        except Exception:
            pass
        return results
