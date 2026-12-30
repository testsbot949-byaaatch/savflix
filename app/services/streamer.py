import io
import asyncio
from typing import AsyncIterator, Optional
from magnet2torrent import Magnet2Torrent, FailedToFetchException
from aiotorrent import Torrent, DownloadStrategy

async def get_torrent_bytes(magnet: str) -> Optional[bytes]:
    try:
        m2t = Magnet2Torrent(magnet)
        _, data = await m2t.retrieve_torrent()
        return data
    except (FailedToFetchException, Exception):
        return None

async def stream_largest_video(magnet: str) -> AsyncIterator[bytes]:
    data = await get_torrent_bytes(magnet)
    if not data:
        yield b""
        return
    torrent = Torrent(io.BytesIO(data))
    await torrent.init(dht_enabled=True)
    # pick largest video-like file
    video = max(
        (f for f in torrent.files if any(f.name.lower().endswith(ext) for ext in (".mp4", ".mkv", ".webm", ".avi"))),
        key=lambda f: f.size,
        default=None,
    )
    if not video:
        yield b""
        return
    # sequential download and yield as pieces arrive
    # Note: aiotorrent download is fire-and-forget; we poll progress and yield available bytes
    task = asyncio.create_task(torrent.download(video, strategy=DownloadStrategy.SEQUENTIAL))
    offset = 0
    while not task.done() or offset < video.size:
        downloaded = video.get_bytes_written()
        if downloaded > offset:
            # In a real impl we'd read the piece data; simplified yield of available range
            # For production use a proper piece buffer. This is a skeleton that starts the download.
            chunk = b"\x00" * min(65536, downloaded - offset)  # placeholder
            yield chunk
            offset += len(chunk)
        else:
            await asyncio.sleep(0.2)
    await task
