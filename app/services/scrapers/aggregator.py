import asyncio
from typing import List, Optional
from app.models import TorrentResult
from app.services.scrapers.torrentio import TorrentioScraper
from app.services.scrapers.torrentfunk import TorrentFunkScraper
from app.services.scrapers.yts import YTSScraper
from app.services.scrapers.piratebay import PirateBayScraper
from app.services.scrapers._1337x import X1337Scraper
from app.config import get_settings

settings = get_settings()

class ScraperAggregator:
    def __init__(self):
        self.torrentio = TorrentioScraper()
        self.torrentfunk = TorrentFunkScraper()
        self.yts = YTSScraper()
        self.others = []
        if settings.enable_piratebay:
            self.others.append(PirateBayScraper())
        if settings.enable_1337x:
            self.others.append(X1337Scraper())

    async def search(self, query: str, imdb_id: Optional[str] = None) -> tuple[List[TorrentResult], List[str]]:
        tasks = []
        scrapers = []

        # Prefer reliable API sources
        if imdb_id:
            tasks.append(self.torrentio.search(query, imdb_id))
            scrapers.append(self.torrentio)
        tasks.append(self.torrentfunk.search(query))
        scrapers.append(self.torrentfunk)
        tasks.append(self.yts.search(query))
        scrapers.append(self.yts)
        for s in self.others:
            tasks.append(s.search(query))
            scrapers.append(s)

        outcomes = await asyncio.gather(*tasks, return_exceptions=True)

        all_results: List[TorrentResult] = []
        sources_ok: List[str] = []

        for scraper, outcome in zip(scrapers, outcomes):
            if isinstance(outcome, Exception):
                continue
            if outcome:
                all_results.extend(outcome)
                sources_ok.append(scraper.name)

        min_s = settings.min_seeders
        if min_s > 0:
            all_results = [r for r in all_results if (r.seeders or 0) >= min_s]

        seen = set()
        unique: List[TorrentResult] = []
        for r in all_results:
            key = r.info_hash or r.title.lower()[:50]
            if key in seen:
                continue
            seen.add(key)
            unique.append(r)

        unique.sort(key=lambda x: (x.seeders or 0), reverse=True)
        return unique, sources_ok

aggregator = ScraperAggregator()
