from fastapi import APIRouter

router = APIRouter(tags=["health"])

@router.get("/agent/health")
async def health_check():
    return {"status": "OK"}