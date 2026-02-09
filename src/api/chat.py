import logging
import uuid
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from src.agents.orchestrator_agent.runner import run_orchestrator
from src.services.conversation.store import conversation_store
from src.shared.config import config

logger = logging.getLogger(__name__)

router = APIRouter(tags=["chat"])

class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None
    user_id: str | None = None


class ChatResponse(BaseModel):
    response: str
    session_id: str
    error: str | None = None


@router.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest) -> ChatResponse:

    session_id = req.session_id or str(uuid.uuid4())
    user_id = req.user_id or config.DEFAULT_USER_ID
    
    logger.info(f"Chat request - session={session_id}, user={user_id}, message='{req.message[:100]}...'")
    
    try:
        response_text = await run_orchestrator(
            query=req.message,
            user_id=user_id,
            session_id=session_id
        )

        logger.info(f"Response - session={session_id}, response_length={len(response_text)}")
        
        await conversation_store.add_turn(
            session_id=session_id,
            query=req.message,
            response=response_text,
            metadata={
                "user_id": user_id,
                "message_length": len(req.message),
                "response_length": len(response_text)
            }
        )
        
        logger.info(f"Chat completed - session={session_id}, response_length={len(response_text)}")
        
        return ChatResponse(
            response=response_text,
            session_id=session_id,
            error=None
        )
        
    except Exception as e:
        error_msg = f"Failed to process chat message: {str(e)}"
        logger.error(f"Chat error - session={session_id}: {error_msg}", exc_info=True)
        
        error_response = "I apologize, but I encountered an error processing your request. Please try again or rephrase your question."
        
        try:
            await conversation_store.add_turn(
                session_id=session_id,
                query=req.message,
                response=error_response,
                metadata={
                    "user_id": user_id,
                    "error": str(e),
                    "error_type": type(e).__name__
                }
            )
        except Exception as store_error:
            logger.error(f"Failed to store error conversation: {store_error}")
        
        return ChatResponse(
            response=error_response,
            session_id=session_id,
            error=str(e)
        )