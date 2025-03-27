from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from backend.utils.youtube import get_youtube_embed_url

router = APIRouter()

class SearchRequest(BaseModel):
    band_name: str
    album_name: str

@router.post("/search")
async def search_youtube_video(request: SearchRequest):
    try:
        embed_url = get_youtube_embed_url(request.band_name, request.album_name)
        if embed_url:
            return {
                "success": True,
                "embed_url": embed_url
            }
        return {
            "success": False,
            "error": "No video found"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) 