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