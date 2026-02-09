import logging
from fastapi import FastAPI
from dotenv import load_dotenv

from src.api.chat import router as chat_router
from src.api.health import router as health_router
from src.api.stats import router as stats_router
from src.api.websocket import router as websocket_router
from src.api.index import router as indexing_router

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)

logger = logging.getLogger(__name__)

def create_app() -> FastAPI:
    app = FastAPI(
        title="Repository Chat Agent",
        description="Multi-agent system for repository analysis and chat",
        version="0.0.1"
    )

    app.include_router(chat_router, prefix="/api")
    app.include_router(health_router, prefix="/api")
    app.include_router(stats_router, prefix="/api")
    app.include_router(websocket_router, prefix="/api")
    app.include_router(indexing_router, prefix="/api")
    
    logger.info("FastAPI application created successfully")
    
    return app


app = create_app()