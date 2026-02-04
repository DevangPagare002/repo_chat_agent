from dotenv import load_dotenv
from pathlib import Path
import os
from neo4j import AsyncGraphDatabase, AsyncDriver
from typing import Optional, Dict, Any, List

env_path = Path(__file__).resolve().parents[3] / ".env"
load_dotenv(dotenv_path=env_path)

class Neo4jClient:
    def __init__(self):

        self.uri = os.getenv("NEO4J_URI")
        self.user = os.getenv("NEO4J_USER")
        self.password = os.getenv("NEO4J_PASSWORD")
        self.driver: Optional[AsyncDriver] = None
        self.database = os.getenv("NEO4J_DATABASE")

    async def connect(self) -> None:
        try:

            self.driver = AsyncGraphDatabase.driver(
                self.uri,
                auth=(self.user, self.password),
                max_connection_lifetime=3600,
                max_connection_pool_size=10,
            )

            await self.driver.verify_connectivity()
            print("Successfully connected to Neo4j")
        except Exception as e:
            print(f"Error connecting to Neo4j: {str(e)}")

    async def disconnect(self) -> None:
        if self.driver:
            await self.driver.close()
            print("Disconnected from Neo4j")

    # async def execute_query(self, query: str, parameters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    #     if not self.driver:
    #         raise ConnectionError("Neo4j driver is not connected.")
        
    #     try:
    #         async with self.driver.session(database=self.database) as session:
    #             result = await session.run(query, parameters or {})
    #             records = await result.data()
    #             return records
    #     except Exception as e:
    #         ## will probably need to raise an error here
    #         print(f"Error executing query: {str(e)}")
    #         return []
    
    async def execute_read(
        self,
        query: str,
        parameters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:

        if not self.driver:
            raise ConnectionError("Neo4j driver is not connected.")

        async def _read_tx(tx):
            result = await tx.run(query, parameters or {})
            records = await result.data()
            return records

        async with self.driver.session(database=self.database) as session:
            return await session.execute_read(_read_tx)


        
    # async def execute_write(self, query: str, parameters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    #     if not self.driver:
    #         raise ConnectionError("Neo4j driver not initialized. Call connect() first.")

    #     try:
    #         async with self.driver.session(database=self.database) as session:
    #             result = await session.execute_write(
    #                 lambda tx: tx.run(query, parameters or {})
    #             )
    #             records = await result.data()
    #             return records
    #     except Exception as e:
    #         print(f"Error executing query: {str(e)}")
    #         return []

    async def execute_write(
        self,
        query: str,
        parameters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:

        if not self.driver:
            raise ConnectionError("Neo4j driver not initialized. Call connect() first.")

        async def _write_tx(tx):
            result = await tx.run(query, parameters or {})
            records = await result.data()
            return records

        async with self.driver.session(database=self.database) as session:
            return await session.execute_write(_write_tx)
    
    async def get_statistics(self) -> Dict[str, Any]:
        stats_query = """
        MATCH (n)
        WITH labels(n) as labels, count(n) as count
        UNWIND labels as label
        WITH label, sum(count) as total
        RETURN label, total as count
        ORDER BY total DESC
        """
        rel_stats_query = """
        MATCH ()-[r]->()
        WITH type(r) as relType, count(r) as count
        RETURN relType, count
        ORDER BY count DESC
        """
        node_count_query = "MATCH (n) RETURN count(n) as total_nodes"
        rel_count_query = "MATCH ()-[r]->() RETURN count(r) as total_relationships"

        try:
            node_counts = await self.execute_read(stats_query)
            rel_counts = await self.execute_read(rel_stats_query)
            total_nodes = await self.execute_read(node_count_query)
            total_rels = await self.execute_read(rel_count_query)

            print("node_counts", node_counts)
            print("rel_counts", rel_counts)
            print("total_nodes", total_nodes)
            print("total_rels", total_rels)

            return {
                "total_nodes": total_nodes[0]["total_nodes"] if total_nodes else 0,
                "total_relationships": total_rels[0]["total_relationships"] if total_rels else 0,
                "nodes_by_type": {item["label"]: item["count"] for item in node_counts},
                "relationships_by_type": {item["relType"]: item["count"] for item in rel_counts},
            }
        except Exception as e:
            print("Error getting statistics:", str(e))
            return {
                "total_nodes": 0,
                "total_relationships": 0,
                "nodes_by_type": {},
                "relationships_by_type": {},
            }