import logging
from fastapi import APIRouter, HTTPException

from src.services.graph.neo4j_client import Neo4jClient
# from src.services.conversation.store import conversation_store

logger = logging.getLogger(__name__)

router = APIRouter(tags=["stats"])

@router.get("/graph/statistics")
async def get_graph_statistics():

    neo4j_client = Neo4jClient()
    
    try:
        await neo4j_client.connect()
        stats = await neo4j_client.get_statistics()
        logger.info("Retrieved graph statistics")
        return stats
    except Exception as e:
        logger.error(f"Failed to get graph statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await neo4j_client.disconnect()