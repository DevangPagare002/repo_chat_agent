import asyncio
from typing import Dict, Optional

from src.services.indexer.pydantic_models import IndexJobStatus


class IndexJobStore:
    _jobs: Dict[str, IndexJobStatus] = {}
    _lock = asyncio.Lock()

    @classmethod
    async def create_job(cls, job_id: str) -> None:
        async with cls._lock:
            cls._jobs[job_id] = IndexJobStatus(
                job_id=job_id,
                status="pending",
                progress=0.0,
            )
        print("jobssssss", cls._jobs)

    @classmethod
    async def update_job(
        cls,
        job_id: str,
        *,
        status: Optional[str] = None,
        progress: Optional[float] = None,
        error: Optional[str] = None,
    ) -> None:
        async with cls._lock:
            job = cls._jobs[job_id]
            if status is not None:
                job.status = status
            if progress is not None:
                job.progress = progress
            if error is not None:
                job.error = error
        print("jobs updated-------------------", cls._jobs)

    @classmethod
    async def get_job(cls, job_id: str) -> Optional[IndexJobStatus]:
        async with cls._lock:
            return cls._jobs.get(job_id)
