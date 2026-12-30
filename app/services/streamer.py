import io
import os
import asyncio
import tempfile
import logging
from typing import AsyncIterator, Optional, Dict
from magnet2torrent import Magnet2Torrent
from aiotorrent import Torrent, DownloadStrategy

logger = logging.getLogger("savflix.streamer")

# Cache active torrents by infohash so multiple Range requests share one download
_active: Dict[str, dict] = {}
_lock = asyncio.Lock()

async def _fetch_torrent_bytes(magnet: str) -> Optional[bytes]:
    try:
        m2t = Magnet2Torrent(magnet, timeout=90)
        _, data = await asyncio.wait_for(m2t.retrieve_torrent(), timeout=100)
        if data and len(data) > 100:
            return data
    except Exception as e:
        logger.warning(f"magnet2torrent failed: {e}")
    return None

def _infohash(magnet: str) -> str:
    if "btih:" in magnet.lower():
        part = magnet.lower().split("btih:")[1]
        return part.split("&")[0][:40]
    return magnet[:40]

async def get_or_start_download(magnet: str) -> Optional[dict]:
    ih = _infohash(magnet)
    async with _lock:
        existing = _active.get(ih)
        if existing and existing.get("task") and not existing["task"].done():
            return existing

    data = await _fetch_torrent_bytes(magnet)
    if not data:
        logger.error("Could not retrieve .torrent metadata")
        return None

    try:
        torrent = Torrent(io.BytesIO(data))
        await asyncio.wait_for(torrent.init(dht_enabled=True), timeout=60)
    except Exception as e:
        logger.error(f"Torrent init failed: {e}")
        return None

    video = None
    candidates = [f for f in torrent.files if any(str(f.name).lower().endswith(ext) for ext in (".mp4", ".mkv", ".webm", ".avi", ".mov"))]
    if candidates:
        video = max(candidates, key=lambda f: getattr(f, "size", 0))
    if not video:
        logger.error("No video file found in torrent")
        return None

    tmpdir = tempfile.mkdtemp(prefix="savflix_")
    safe_name = os.path.basename(str(video.name)).replace("/", "_") or "video.mp4"
    video.path = os.path.join(tmpdir, safe_name)

    async def _dl():
        try:
            logger.info(f"Starting sequential download of {video.name} ({video.size} bytes)")
            await torrent.download(video, strategy=DownloadStrategy.SEQUENTIAL)
            logger.info("Download finished")
        except Exception as e:
            logger.error(f"Download error: {e}")

    task = asyncio.create_task(_dl())
    entry = {
        "torrent": torrent,
        "file": video,
        "path": video.path,
        "size": getattr(video, "size", 0),
        "task": task,
        "tmpdir": tmpdir,
    }
    async with _lock:
        _active[ih] = entry
    return entry

async def stream_range(entry: dict, start: int, end: int, chunk: int = 65536) -> AsyncIterator[bytes]:
    path = entry["path"]
    size = entry["size"]
    end = min(end, max(size - 1, 0))
    pos = start
    waited = 0
    max_wait = 300  # 5 minutes

    while pos <= end and waited < max_wait:
        written = 0
        try:
            written = entry["file"].get_bytes_written() or 0
        except Exception:
            written = 0

        if written > pos or (os.path.exists(path) and os.path.getsize(path) > pos):
            try:
                with open(path, "rb") as f:
                    f.seek(pos)
                    to_read = min(chunk, end - pos + 1, max(0, written - pos if written else os.path.getsize(path) - pos))
                    data = f.read(to_read)
                    if data:
                        yield data
                        pos += len(data)
                        waited = 0
                        continue
            except Exception as e:
                logger.debug(f"Read error: {e}")

        await asyncio.sleep(0.25)
        waited += 0.25

    if pos <= end:
        logger.warning("Stream timed out waiting for more data")
