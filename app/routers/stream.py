from fastapi import APIRouter, Request, Query, HTTPException
from fastapi.responses import StreamingResponse
from app.services.streamer import get_or_start_download, stream_range

router = APIRouter()

@router.get("/stream")
async def stream_magnet(request: Request, magnet: str = Query(...)):
    entry = await get_or_start_download(magnet)
    if not entry:
        raise HTTPException(404, "Could not start stream")

    size = entry["size"]
    range_header = request.headers.get("range")

    if range_header:
        # bytes=start-end
        try:
            unit, rng = range_header.split("=")
            start_s, end_s = rng.split("-")
            start = int(start_s) if start_s else 0
            end = int(end_s) if end_s else size - 1
        except Exception:
            start, end = 0, size - 1
        end = min(end, size - 1)
        headers = {
            "Content-Range": f"bytes {start}-{end}/{size}",
            "Accept-Ranges": "bytes",
            "Content-Length": str(end - start + 1),
            "Content-Type": "video/mp4",
            "Cache-Control": "no-cache",
        }
        return StreamingResponse(
            stream_range(entry, start, end),
            status_code=206,
            headers=headers,
        )

    headers = {
        "Accept-Ranges": "bytes",
        "Content-Length": str(size),
        "Content-Type": "video/mp4",
        "Cache-Control": "no-cache",
    }
    return StreamingResponse(
        stream_range(entry, 0, size - 1),
        headers=headers,
    )
