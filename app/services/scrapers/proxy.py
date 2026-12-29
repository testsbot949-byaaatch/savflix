import httpx
import random
import asyncio
import time
from typing import Optional, List

class ProxyManager:
    def __init__(self):
        self.proxies: List[str] = []
        self.last_fetch = 0.0

    async def get_proxies(self) -> List[str]:
        now = time.time()
        if self.proxies and (now - self.last_fetch) < 180:
            return self.proxies

        # Prefer ProxyScrape
        sources = [
            "https://api.proxyscrape.com/v2/?request=displayproxies&protocol=http&timeout=5000&country=all&ssl=all&anonymity=all",
            "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt",
        ]
        new_proxies = set()
        async with httpx.AsyncClient(timeout=8) as client:
            for url in sources:
                try:
                    r = await client.get(url)
                    if r.status_code == 200:
                        for line in r.text.splitlines():
                            line = line.strip()
                            if line and ":" in line and not line.startswith("#") and len(line) < 50:
                                if not line.startswith("http"):
                                    line = "http://" + line
                                new_proxies.add(line)
                except Exception:
                    continue

        self.proxies = list(new_proxies)[:200]  # limit
        self.last_fetch = now
        return self.proxies

    async def get_random_proxy(self) -> Optional[str]:
        try:
            proxies = await asyncio.wait_for(self.get_proxies(), timeout=5)
            if not proxies:
                return None
            return random.choice(proxies)
        except Exception:
            return None

proxy_manager = ProxyManager()
