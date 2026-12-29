import asyncio
from typing import List
from app.models import TorrentResult
from app.services.scrapers.piratebay import PirateBayScraper
from app.services.scrapers._1337x import X1337Scraper
from app.services.scrapers.yts import YTSScraper
from app.config import get_settings

settings = get_settings()

class ScraperAggregator:
    def __init__(self):
        self.scrapers = []
        # Prefer reliable API sources first
        self.scrapers.append(YTSScraper())
        if settings.enable_piratebay:
            self.scrapers.append(PirateBayScraper())
        if settings.enable_1337x:
            self.scrapers.append(X1337Scraper())

    async def search(self, query: str) -> tuple[List[TorrentResult], List[str]]:
        if not self.scrapers:
            return [], []

        tasks = [s.search(query) for s in self.scrapers]
        outcomes = await asyncio.gather(*tasks, return_exceptions=True)

        all_results: List[TorrentResult] = []
        sources_ok: List[str] = []

        for scraper, outcome in zip(self.scrapers, outcomes):
            if isinstance(outcome, Exception):
                continue
            if outcome:
                all_results.extend(outcome)
                sources_ok.append(scraper.name)

        min_s = settings.min_seeders
        if min_s > 0:
            all_results = [r for r in all_results if (r.seeders or 0) >= min_s]

        seen_hashes = set()
        unique: List[TorrentResult] = []

        for r in all_results:
            key = r.info_hash or r.title.lower()[:60]
            if key in seen_hashes:
                continue
            seen_hashes.add(key)
            unique.append(r)

        unique.sort(key=lambda x: (x.seeders or 0), reverse=True)

        return unique, sources_ok

aggregator = ScraperAggregator()
