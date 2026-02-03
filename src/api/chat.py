from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(tags=["chat"])

class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None

class ChatResponse(BaseModel):
    response: str
    session_id: str | None = None

@router.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest) -> ChatResponse:

    return ChatResponse(
        response="This is DEMO response",
        session_id=req.session_id
    )