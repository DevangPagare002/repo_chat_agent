from pydantic import BaseModel
from typing import Literal, Optional


class IndexJobStatus(BaseModel):
    job_id: str
    status: Literal["pending", "running", "complete", "failed"]
    progress: float = 0.0
    error: Optional[str] = None