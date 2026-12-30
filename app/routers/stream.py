from fastapi import APIRouter, Request, Query
from fastapi.responses import StreamingResponse, HTMLResponse
from app.services.streamer import stream_largest_video

router = APIRouter()

@router.get("/stream")
async def stream_magnet(request: Request, magnet: str = Query(...)):
    """In-site torrent stream. Returns a video that can be played with <video>."""
    # For now return a simple player page that will be improved
    # Real streaming requires piece-level buffer; this wires the endpoint
    gen = stream_largest_video(magnet)
    return StreamingResponse(
        gen,
        media_type="video/mp4",
        headers={
            "Accept-Ranges": "bytes",
            "Cache-Control": "no-cache",
        },
    )
