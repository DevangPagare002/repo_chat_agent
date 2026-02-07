# import asyncio
from src.services.indexer.pydantic_models import IndexJobStatus
from src.services.indexer.job_store import IndexJobStore
from pathlib import Path
from git import Repo
import aiofiles
from typing import Dict, Any
from src.services.indexer.ast_parser import ASTParser
from src.services.graph.neo4j_client import Neo4jClient
from src.shared.utils import force_remove

class IndexerWorker:

    def __init__(self):
        self.ast_parser = ASTParser()
        self.language = "python"
        self.neo4j_client = Neo4jClient()
        self.progress = 0.0

    async def run(self, job_id: str, repo_url: str, mode: str) -> None:
        print("came to indexer worker with params-----------------------", job_id, repo_url, mode)

        try:
            await self.neo4j_client.connect()
            await IndexJobStore.update_job(job_id, status="running", progress=self.progress)

            # for step in range(1, 6):
            #     # Simulate somethig
            #     await asyncio.sleep(10)
            #     print("step===============", step)
            #     progress = step * 20.0
            #     await IndexJobStore.update_job(job_id, progress=progress)

            repo_name = repo_url.split("/")[-1].replace(".git", "")
            print("repo name==---", repo_name)

            repo_path = Path("./repos") / repo_name
            print("repo path==---", repo_path)

            if repo_path.exists():
                import shutil
                shutil.rmtree(repo_path, onerror=force_remove)
            repo = Repo.clone_from(
                repo_url,
                repo_path,
                depth=1
            )

            python_files = list(repo_path.rglob("*.py"))
            print("python files==---", python_files)
            total_files = len(python_files)
            print("total files==---", total_files)

            progress_per_file = 100.0 / total_files

            print("loop over files started----------------")
            for idx, file_path in enumerate(python_files):
                print("file_path inside loop---------------", file_path)
                try:
                    async with aiofiles.open(file_path, "r", encoding="utf-8") as f:
                        code_content = await f.read()
                    
                    await self.index_file(str(file_path.relative_to(repo_path)), code_content)
                    self.progress += progress_per_file
                    await IndexJobStore.update_job(job_id, status="running", progress=self.progress)
                except Exception as e:
                    print(f"Error reading {file_path}: {str(e)}")
                    continue

            await IndexJobStore.update_job(job_id, status="complete", progress=100.0)

        except Exception as e:
            await IndexJobStore.update_job(job_id, status="failed", error=str(e))
        finally:
            await self.neo4j_client.disconnect()

    
    async def index_file(self, file_path: str, code_content: str) -> Dict[str, Any]:

        print("inside index_file")

        parsed = self.ast_parser.parse_file(
            file_path=file_path,
            source_code=code_content,
        )

        print("parsed==---", parsed)

        file_query = """
        MERGE (f:File {path: $file_path})
        SET f.module_name = $module_name
        """

        await self.neo4j_client.execute_write(
            file_query, {"file_path": file_path, "module_name": parsed["module_name"]}
        )

        for entity in parsed["entities"]:
            entity_type = entity["type"]
            entity_id = entity["id"]

            if entity_type == "Module":
                query = """
                MERGE (m:Module {id: $id})
                SET m.name = $name, m.file_path = $file_path
                """
            elif entity_type == "Class":
                query = """
                MERGE (c:Class {id: $id})
                SET c.name = $name, c.file_path = $file_path, c.line_number = $line_number,
                    c.decorators = $decorators, c.bases = $bases
                """
            elif entity_type == "Function":
                query = """
                MERGE (f:Function {id: $id})
                SET f.name = $name, f.file_path = $file_path, f.line_number = $line_number,
                    f.is_async = $is_async, f.decorators = $decorators
                """
            elif entity_type == "Method":
                query = """
                MERGE (m:Method {id: $id})
                SET m.name = $name, m.file_path = $file_path, m.line_number = $line_number,
                    m.is_async = $is_async, m.decorators = $decorators
                """
            elif entity_type == "Parameter":
                query = """
                MERGE (p:Parameter {id: $id})
                SET p.name = $name, p.param_type = $param_type, p.kind = $kind,
                    p.position = $position, p.file_path = $file_path
                """
            elif entity_type == "Decorator":
                query = """
                MERGE (d:Decorator {id: $id})
                SET d.name = $name, d.file_path = $file_path
                """
            elif entity_type == "Docstring":
                query = """
                MERGE (ds:Docstring {id: $id})
                SET ds.content = $content, ds.file_path = $file_path
                """
            elif entity_type == "Import":
                query = """
                MERGE (i:Import {id: $id})
                SET i.name = $name, i.module = $module, i.file_path = $file_path,
                    i.imported_name = $imported_name, i.alias = $alias
                """
            else:
                continue

            params = {k: v for k, v in entity.items() if k != "type"}
            await self.neo4j_client.execute_write(query, params)

            if entity_type != "Module":
                link_query = """
                MATCH (f:File {path: $file_path})
                MATCH (e {id: $entity_id})
                MERGE (f)-[:CONTAINS]->(e)
                """
                await self.neo4j_client.execute_write(
                    link_query, {"file_path": file_path, "entity_id": entity_id}
                )
        
        for rel in parsed["relationships"]:
            rel_query = f"""
            MATCH (from {{id: $from_id}})
            MATCH (to {{id: $to_id}})
            MERGE (from)-[r:{rel['type']}]->(to)
            """
            await self.neo4j_client.execute_write(
                rel_query, {"from_id": rel["from"], "to_id": rel["to"]}
            )

        return {
            "file_path": file_path,
            "entities_created": len(parsed["entities"]),
            "relationships_created": len(parsed["relationships"]),
        }