import asyncio
from src.services.indexer.pydantic_models import IndexJobStatus
from src.services.indexer.status_store import IndexJobStore

class IndexerWorker:

    @staticmethod
    async def run(job_id: str, repo_url: str, mode: str) -> None:

        try:
            print("abc")
            await IndexJobStore.update_job(job_id, status="running")

            for step in range(1, 6):
                # Simulate somethig
                await asyncio.sleep(10)
                print("step===============", step)
                progress = step * 20.0
                await IndexJobStore.update_job(job_id, progress=progress)
        except Exception as e:
            await IndexJobStore.update_job(job_id, status="failed", error=str(e))