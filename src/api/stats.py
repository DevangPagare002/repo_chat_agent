from fastapi import APIRouter
from src.services.graph.neo4j_client import Neo4jClient


router = APIRouter(tags=["stats"])

@router.get("/graph/statistics")
async def get_statistics():
    neo4j_client = Neo4jClient()

    await neo4j_client.connect()

    stats = await neo4j_client.get_statistics()
    print(stats)

    await neo4j_client.disconnect()

    return stats