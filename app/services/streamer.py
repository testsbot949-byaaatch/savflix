import io
import os
import asyncio
import tempfile
from typing import AsyncIterator, Optional, Dict
from magnet2torrent import Magnet2Torrent, FailedToFetchException
from aiotorrent import Torrent, DownloadStrategy

# Cache active torrents by infohash so multiple Range requests share one download
_active: Dict[str, dict] = {}
_lock = asyncio.Lock()

async def _fetch_torrent_bytes(magnet: str) -> Optional[bytes]:
    try:
        m2t = Magnet2Torrent(magnet)
        _, data = await m2t.retrieve_torrent()
        return data
    except Exception:
        return None

def _infohash(magnet: str) -> str:
    # crude extract
    if "btih:" in magnet:
        return magnet.split("btih:")[1].split("&")[0].lower()[:40]
    return magnet[:40]

async def get_or_start_download(magnet: str) -> Optional[dict]:
    ih = _infohash(magnet)
    async with _lock:
        if ih in _active and _active[ih]["task"] and not _active[ih]["task"].done():
            return _active[ih]

    data = await _fetch_torrent_bytes(magnet)
    if not data:
        return None

    torrent = Torrent(io.BytesIO(data))
    await torrent.init(dht_enabled=True)

    video = max(
        (f for f in torrent.files if any(f.name.lower().endswith(ext) for ext in (".mp4", ".mkv", ".webm", ".avi", ".mov"))),
        key=lambda f: getattr(f, "size", 0),
        default=None,
    )
    if not video:
        return None

    tmpdir = tempfile.mkdtemp(prefix="savflix_")
    # Force download path
    video.path = os.path.join(tmpdir, os.path.basename(video.name))

    async def _dl():
        try:
            await torrent.download(video, strategy=DownloadStrategy.SEQUENTIAL)
        except Exception:
            pass

    task = asyncio.create_task(_dl())
    entry = {
        "torrent": torrent,
        "file": video,
        "path": video.path,
        "size": video.size,
        "task": task,
        "tmpdir": tmpdir,
    }
    async with _lock:
        _active[ih] = entry
    return entry

async def stream_range(entry: dict, start: int, end: int, chunk: int = 65536) -> AsyncIterator[bytes]:
    path = entry["path"]
    size = entry["size"]
    end = min(end, size - 1)
    pos = start
    while pos <= end:
        # wait until enough data is written
        while True:
            written = entry["file"].get_bytes_written()
            if written > pos or (entry["task"].done() and os.path.exists(path)):
                break
            await asyncio.sleep(0.15)
        if not os.path.exists(path):
            break
        with open(path, "rb") as f:
            f.seek(pos)
            to_read = min(chunk, end - pos + 1, max(0, written - pos))
            data = f.read(to_read)
            if not data:
                await asyncio.sleep(0.1)
                continue
            yield data
            pos += len(data)
