from fastapi import FastAPI
from typing import Dict, Literal
from pydantic import BaseModel

app = FastAPI()

class RepoRequest(BaseModel):
    repo_url: str

class Status(BaseModel):
    status: Literal["complete", "started", "error"]

indexing_job: Dict[int, Status] = {}

@app.post("/chat")
async def chat_llm(message: str):
    return {"message": "Hello from the LLM chat endpoint!"}

@app.post("/index")
async def index_repo(request: RepoRequest):

    job_id = len(indexing_job) + 1
    indexing_job[job_id] = Status(status="started")
    return {"job_id": job_id, "repo_url": request.repo_url}

@app.get("/index/status/{job_id}")
async def indexing_status(job_id: int):

    status = indexing_job.get(job_id)
    if not status:
        return {"error": "Job ID not found."}
    
    return status

@app.get("/health")
async def health_check():
    return {"status": "OK"}

@app.get("/statistics")
async def statistics():
    return {"statistics": "No statistics available."}