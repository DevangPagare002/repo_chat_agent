import uuid
import asyncio

from src.services.indexer.job_store import IndexJobStore
from src.services.indexer.worker import IndexerWorker
from src.services.indexer.pydantic_models import IndexJobStatus



class IndexerService:

    @staticmethod
    async def start_indexing(repo_url: str, mode: str) -> str:
        print("came in start indexing with repo_url", repo_url, mode)
        job_id = str(uuid.uuid4())
        print("job_id", job_id)

        await IndexJobStore.create_job(job_id)

        print("creating the worker task")
        asyncio.create_task(
            IndexerWorker().run(
                job_id=job_id,
                repo_url=repo_url,
                mode=mode,
            )
        )

        return job_id

    @staticmethod
    async def get_indexing_status(job_id: str) -> IndexJobStatus | None:
        return await IndexJobStore.get_job(job_id)