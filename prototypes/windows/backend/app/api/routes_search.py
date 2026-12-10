from fastapi import APIRouter, File, UploadFile, Form
from pydantic import BaseModel
from typing import Optional, List, Dict, Any

router = APIRouter(prefix="/api/v1")

class SearchStatus(BaseModel):
    job_id: str
    status: str
    results: List[Dict[str, Any]]

@router.post("/search/ground", description="Submit LocateAnything search job")
async def search_ground(
    camera_id: Optional[str] = Form(None),
    event_id: Optional[str] = Form(None),
    image: Optional[UploadFile] = File(None),
    query: str = Form(...)
):
    return {"job_id": "job_123"}

@router.get("/search/jobs/{job_id}", response_model=SearchStatus, description="Get search job status and results")
async def get_search_job(job_id: str):
    return SearchStatus(job_id=job_id, status="completed", results=[])

@router.post("/search/jobs/{job_id}/cancel", description="Cancel running search job")
async def cancel_search_job(job_id: str):
    return {"status": "cancelled"}
