import httpx
import re
from typing import List
from app.models import TorrentResult
from app.services.scrapers.base import BaseScraper

class TorrentioScraper(BaseScraper):
    name = "torrentio"

    # Public Torrentio Stremio addon endpoints (aggregates many sources)
    BASES = [
        "https://torrentio.strem.fun",
        "https://torrentio.strem.fun/providers=yts,eztv,rarbg,1337x,thepiratebay,kickasstorrents,torrentgalaxy|sort=qualitysize",
    ]

    async def search(self, query: str, imdb_id: str | None = None) -> List[TorrentResult]:
        results: List[TorrentResult] = []
        if not imdb_id:
            return results

        imdb = imdb_id.replace("tt", "") if imdb_id.startswith("tt") else imdb_id
        if not imdb.isdigit() and not imdb.startswith("tt"):
            imdb = imdb_id

        for base in self.BASES:
            try:
                url = f"{base}/stream/movie/{imdb_id}.json"
                async with httpx.AsyncClient(timeout=15, follow_redirects=True) as client:
                    r = await client.get(url)
                    if r.status_code != 200:
                        continue
                    data = r.json()
                    streams = data.get("streams") or []
                    for s in streams:
                        title = s.get("title") or s.get("name") or "Unknown"
                        url_or_info = s.get("url") or s.get("infoHash")
                        if not url_or_info:
                            continue
                        magnet = url_or_info if url_or_info.startswith("magnet:") else None
                        info_hash = None
                        if not magnet and len(url_or_info) >= 40:
                            info_hash = url_or_info.lower()
                            magnet = f"magnet:?xt=urn:btih:{info_hash}&dn={title}"
                        if magnet and not info_hash:
                            m = re.search(r"btih:([a-fA-F0-9]{40})", magnet, re.I)
                            if m:
                                info_hash = m.group(1).lower()

                        quality = self._guess_quality(title)
                        # Parse seeders from title if present
                        seeds = None
                        sm = re.search(r"(\d+)\s*seeds?", title, re.I)
                        if sm:
                            seeds = int(sm.group(1))

                        results.append(
                            TorrentResult(
                                title=title[:200],
                                magnet=magnet,
                                size=None,
                                seeders=seeds,
                                leechers=None,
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
