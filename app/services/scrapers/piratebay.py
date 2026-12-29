import re
import httpx
from bs4 import BeautifulSoup
from typing import List
from app.models import TorrentResult
from app.services.scrapers.base import BaseScraper


class PirateBayScraper(BaseScraper):
    name = "piratebay"

    MIRRORS = [
        "https://thepiratebay.org",
        "https://tpb.party",
        "https://piratebay.party",
        "https://thepiratebay10.org",
    ]

    async def search(self, query: str) -> List[TorrentResult]:
        results: List[TorrentResult] = []
        clean_q = query.strip().replace(" ", "%20")

        for mirror in self.MIRRORS:
            try:
                url = f"{mirror}/search/{clean_q}/1/99/0"
                async with httpx.AsyncClient(
                    timeout=self.timeout, follow_redirects=True, headers=self.headers
                ) as client:
                    r = await client.get(url)
                    if r.status_code != 200:
                        continue

                    soup = BeautifulSoup(r.text, "lxml")
                    rows = soup.select("#searchResult tr") or soup.select("table#searchResult tr")

                    for row in rows[1:]:
                        try:
                            name_el = row.select_one("a.detLink") or row.select_one(".detName a")
                            if not name_el:
                                continue
                            title = name_el.get_text(strip=True)

                            magnet_el = row.select_one('a[href^="magnet:"]')
                            magnet = magnet_el["href"] if magnet_el else None

                            tds = row.select("td")
                            seeders = leechers = None
                            if len(tds) >= 6:
                                try:
                                    seeders = int(tds[-2].get_text(strip=True))
                                    leechers = int(tds[-1].get_text(strip=True))
                                except ValueError:
                                    pass

                            size = None
                            desc = row.select_one(".detDesc")
                            if desc:
                                m = re.search(r"Size\s+([\d.]+\s*[KMG]i?B)", desc.get_text(), re.I)
                                if m:
                                    size = m.group(1)

                            info_hash = None
                            if magnet:
                                hm = re.search(r"btih:([a-fA-F0-9]{40})", magnet)
                                if hm:
                                    info_hash = hm.group(1).lower()

                            results.append(
                                TorrentResult(
                                    title=title,
                                    magnet=magnet,
                                    size=size,
                                    seeders=seeders,
                                    leechers=leechers,
                                    source=self.name,
                                    quality=self._guess_quality(title),
                                    info_hash=info_hash,
                                    url=name_el.get("href"),
                                )
                            )

                            if len(results) >= self.max_results:
                                return results
                        except Exception:
                            continue

                    if results:
                        break
            except Exception:
                continue

        return results
