import re
import httpx
from bs4 import BeautifulSoup
from typing import List
from app.models import TorrentResult
from app.services.scrapers.base import BaseScraper


class X1337Scraper(BaseScraper):
    name = "1337x"

    MIRRORS = [
        "https://www.1377x.to",
        "https://1337x.to",
        "https://www.1337x.to",
        "https://1337x.st",
    ]

    async def search(self, query: str) -> List[TorrentResult]:
        results: List[TorrentResult] = []
        clean_q = query.strip().replace(" ", "+")

        for mirror in self.MIRRORS:
            try:
                url = f"{mirror}/search/{clean_q}/1/"
                async with httpx.AsyncClient(
                    timeout=self.timeout, follow_redirects=True, headers=self.headers
                ) as client:
                    r = await client.get(url)
                    if r.status_code != 200:
                        continue

                    soup = BeautifulSoup(r.text, "lxml")
                    rows = soup.select("table.table-list tbody tr")

                    for row in rows:
                        try:
                            name_el = row.select_one("td.name a:nth-of-type(2)") or row.select_one("td.coll-1 a")
                            if not name_el:
                                continue
                            title = name_el.get_text(strip=True)
                            detail_path = name_el.get("href", "")

                            seeders = None
                            leechers = None
                            size = None

                            seeds_el = row.select_one("td.seeds") or row.select_one(".coll-2")
                            leech_el = row.select_one("td.leeches") or row.select_one(".coll-3")
                            size_el = row.select_one("td.size") or row.select_one(".coll-4")

                            if seeds_el:
                                try:
                                    seeders = int(seeds_el.get_text(strip=True).replace(",", ""))
                                except ValueError:
                                    pass
                            if leech_el:
                                try:
                                    leechers = int(leech_el.get_text(strip=True).replace(",", ""))
                                except ValueError:
                                    pass
                            if size_el:
                                size = size_el.get_text(strip=True).split("\n")[0].strip()

                            magnet = None
                            info_hash = None
                            if detail_path and len(results) < 8:
                                try:
                                    detail_url = mirror + detail_path if detail_path.startswith("/") else detail_path
                                    dr = await client.get(detail_url)
                                    if dr.status_code == 200:
                                        dsoup = BeautifulSoup(dr.text, "lxml")
                                        mag = dsoup.select_one('a[href^="magnet:"]')
                                        if mag:
                                            magnet = mag["href"]
                                            hm = re.search(r"btih:([a-fA-F0-9]{40})", magnet)
                                            if hm:
                                                info_hash = hm.group(1).lower()
                                except Exception:
                                    pass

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
                                    url=detail_path,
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
