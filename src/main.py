from fastapi import FastAPI
# from typing import Dict, Literal
# from pydantic import BaseModel
from src.api.chat import router as chat_router
from src.api.health import router as health_router
from src.api.stats import router as stats_router
from src.api.websocket import router as websocket_router
from src.api.index import router as indexing_router
# import logging
# from utils.pydantic_models import IndexingResponse

# logging.basicConfig(
#     level=logging.INFO,
#     format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
# )

# logger = logging.getLogger(__name__)

# app = FastAPI()

# class RepoRequest(BaseModel):
#     repo_url: str

# class Status(BaseModel):
#     status: Literal["complete", "started", "error"]

# indexing_job: Dict[int, Status] = {}

# @app.post("/api/chat")
# async def chat_llm(message: str):
#     return {"message": "Hello from the LLM chat endpoint!"}

# @app.post("/api/index", response_model=IndexingResponse)
# async def index_repo(request: RepoRequest) -> IndexingResponse:

#     job_id = len(indexing_job) + 1
#     indexing_job[job_id] = Status(status="started")
#     return {"job_id": job_id, "repo_url": request.repo_url}

# @app.get("/api/index/status/{job_id}")
# async def indexing_status(job_id: int):

#     status = indexing_job.get(job_id)
#     if not status:
#         raise HTTPException(status_code=404, detail="Job ID not found")
    
#     return status

# @app.get("/api/health")
# async def health_check():
#     return {"status": "OK"}

# @app.get("/api/statistics")
# async def statistics():
#     return {"statistics": "No statistics available."}


def create_app() -> FastAPI:
    app = FastAPI()

    app.include_router(chat_router, prefix="/api")
    app.include_router(health_router, prefix="/api")
    app.include_router(stats_router, prefix="/api")
    app.include_router(websocket_router, prefix="/api")
    app.include_router(indexing_router, prefix="/api")

    return app

app = create_app()
