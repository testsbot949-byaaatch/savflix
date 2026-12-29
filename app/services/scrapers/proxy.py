import httpx
import random
import asyncio
from typing import Optional, List

# Simple rotating free proxy manager
class ProxyManager:
    def __init__(self):
        self.proxies: List[str] = []
        self.last_fetch = 0

    async def get_proxies(self) -> List[str]:
        """Fetch fresh free proxies if cache is old or empty."""
        if self.proxies and (asyncio.get_event_loop().time() - self.last_fetch) < 300:
            return self.proxies

        sources = [
            "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt",
            "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/http.txt",
            "https://api.proxyscrape.com/v2/?request=displayproxies&protocol=http&timeout=10000&country=all&ssl=all&anonymity=all",
        ]
        new_proxies = set()
        async with httpx.AsyncClient(timeout=10) as client:
            for url in sources:
                try:
                    r = await client.get(url)
                    if r.status_code == 200:
                        for line in r.text.splitlines():
                            line = line.strip()
                            if line and ":" in line and not line.startswith("#"):
                                # Ensure http:// prefix
                                if not line.startswith("http"):
                                    line = "http://" + line
                                new_proxies.add(line)
                except Exception:
                    continue

        self.proxies = list(new_proxies)
        self.last_fetch = asyncio.get_event_loop().time()
        return self.proxies

    async def get_random_proxy(self) -> Optional[str]:
        proxies = await self.get_proxies()
        if not proxies:
            return None
        return random.choice(proxies)

proxy_manager = ProxyManager()
