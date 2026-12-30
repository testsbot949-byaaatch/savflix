import os
import asyncio
import tempfile
import logging
from typing import AsyncIterator, Optional, Dict
import libtorrent as lt

logger = logging.getLogger("savflix.streamer")

_active: Dict[str, dict] = {}
_lock = asyncio.Lock()
_session: Optional[lt.session] = None

def _get_session() -> lt.session:
    global _session
    if _session is None:
        settings = {
            "listen_interfaces": "0.0.0.0:6881",
            "enable_dht": True,
            "enable_lsd": True,
            "enable_upnp": False,
            "enable_natpmp": False,
            "alert_mask": lt.alert.category_t.status_notification | lt.alert.category_t.error_notification,
        }
        _session = lt.session(settings)
        _session.start_dht()
        logger.info("libtorrent session started")
    return _session

def _infohash(magnet: str) -> str:
    if "btih:" in magnet.lower():
        part = magnet.lower().split("btih:")[1]
        return part.split("&")[0][:40]
    return magnet[:40]

async def get_or_start_download(magnet: str) -> Optional[dict]:
    ih = _infohash(magnet)
    async with _lock:
        existing = _active.get(ih)
        if existing and not existing.get("done"):
            return existing

    ses = _get_session()
    tmpdir = tempfile.mkdtemp(prefix="savflix_")

    try:
        params = lt.parse_magnet_uri(magnet)
        params.save_path = tmpdir
        params.storage_mode = lt.storage_mode_t.storage_mode_sparse
        handle = ses.add_torrent(params)
    except Exception as e:
        logger.error(f"Failed to add magnet: {e}")
        return None

    # Wait for metadata
    for _ in range(120):  # up to ~2 min
        if handle.has_metadata():
            break
        await asyncio.sleep(1)
    if not handle.has_metadata():
        logger.error("Timeout waiting for metadata")
        return None

    ti = handle.get_torrent_info()
    video_idx = None
    max_size = 0
    for i in range(ti.num_files()):
        f = ti.files().file_path(i)
        name = os.path.basename(f).lower()
        if any(name.endswith(ext) for ext in (".mp4", ".mkv", ".webm", ".avi", ".mov")):
            sz = ti.files().file_size(i)
            if sz > max_size:
                max_size = sz
                video_idx = i

    if video_idx is None:
        logger.error("No video file in torrent")
        return None

    # Prioritize sequential for streaming
    handle.set_sequential_download(True)
    priorities = [0] * ti.num_files()
    priorities[video_idx] = 1
    handle.prioritize_files(priorities)

    file_path = os.path.join(tmpdir, ti.files().file_path(video_idx))
    entry = {
        "handle": handle,
        "path": file_path,
        "size": max_size,
        "tmpdir": tmpdir,
        "done": False,
    }
    async with _lock:
        _active[ih] = entry
    return entry

async def stream_range(entry: dict, start: int, end: int, chunk: int = 65536) -> AsyncIterator[bytes]:
    path = entry["path"]
    size = entry["size"]
    end = min(end, size - 1)
    pos = start
    waited = 0
    max_wait = 300

    while pos <= end and waited < max_wait:
        if os.path.exists(path):
            try:
                with open(path, "rb") as f:
                    f.seek(pos)
                    data = f.read(min(chunk, end - pos + 1))
                    if data:
                        yield data
                        pos += len(data)
                        waited = 0
                        continue
            except Exception:
                pass

        # Check progress
        status = entry["handle"].status()
        if status.state == lt.torrent_status.seeding or status.progress >= 0.99:
            entry["done"] = True

        await asyncio.sleep(0.3)
        waited += 0.3

    if pos <= end:
        logger.warning("Stream timed out")
