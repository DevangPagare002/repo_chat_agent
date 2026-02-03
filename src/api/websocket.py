from fastapi import APIRouter, WebSocket

router = APIRouter()

@router.websocket("/ws/chat")
async def websocket_chat(ws: WebSocket):
    await ws.accept()

    