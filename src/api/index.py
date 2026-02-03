from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Literal

from src.services.indexer.service import IndexerService

router = APIRouter(tags=["index"])

class IndexerRequest(BaseModel):
    repo_url: str
    mode: Literal["full", "incremental"] = "full"

class IndexerResponse(BaseModel):
    job_id: str


class IndexingStatusReponse(BaseModel):
    job_id: str
    status: Literal["complete", "started", "error", "pending", "running", "failed"]
    progress: float | None = None   
    error: str | None = None

@router.post("/index", response_model=IndexerResponse)
async def index_repository(request: IndexerRequest) -> IndexerResponse:
    try:
        job_id = await IndexerService.start_indexing(
            repo_url=request.repo_url,
            mode=request.mode,
        )

        return IndexerResponse(job_id=job_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/index/status/{job_id}", response_model=IndexingStatusReponse)
async def get_indexing_status(job_id: str) -> IndexingStatusReponse:

    status = await IndexerService.get_indexing_status(job_id)
    if status is None:
        raise HTTPException(status_code=404, detail="Job ID not found")
    
    return IndexingStatusReponse(
        job_id=job_id,
        status=status.status,
        progress=status.progress,
        error=status.error
    )