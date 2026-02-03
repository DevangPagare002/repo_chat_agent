from fastapi import APIRouter


router = APIRouter(tags=["stats"])

@router.get("/graph/statistics")
async def get_statistics():
    return {"statistics": "No statistics available."}