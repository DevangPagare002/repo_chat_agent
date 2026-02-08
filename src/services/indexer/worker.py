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

        file_id = f"file:{parsed['module_name']}"
        file_query = """
        MERGE (f:File {id: $file_id})
        SET f.path = $file_path,
            f.module_name = $module_name,
            f.name = $file_name
        """

        file_name = file_path.split('/')[-1] if '/' in file_path else file_path.split('\\')[-1]
        await self.neo4j_client.execute_write(
            file_query, {
                "file_id": file_id,
                "file_path": file_path,
                "module_name": parsed["module_name"],
                "file_name": file_name
            }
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
                    c.end_line = $end_line, c.source_code = $source_code, c.code_length = $code_length,
                    c.decorators = $decorators, c.bases = $bases
                """
            elif entity_type == "Function":
                query = """
                MERGE (f:Function {id: $id})
                SET f.name = $name, f.file_path = $file_path, f.line_number = $line_number,
                    f.end_line = $end_line, f.source_code = $source_code, f.code_length = $code_length,
                    f.is_async = $is_async, f.return_type = $return_type, f.decorators = $decorators
                """
            elif entity_type == "Method":
                query = """
                MERGE (m:Method {id: $id})
                SET m.name = $name, m.file_path = $file_path, m.line_number = $line_number,
                    m.end_line = $end_line, m.source_code = $source_code, m.code_length = $code_length,
                    m.is_async = $is_async, m.return_type = $return_type, m.decorators = $decorators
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
                SET ds.name = $name, ds.content = $content, ds.file_path = $file_path
                """
            elif entity_type == "Import":
                query = """
                MERGE (i:Import {id: $id})
                SET i.name = $name, i.module = $module, i.file_path = $file_path,
                    i.imported_name = $imported_name, i.alias = $alias
                """
            elif entity_type == "ImportedEntity":
                query = """
                MERGE (ie:ImportedEntity {id: $id})
                SET ie.name = $name, ie.source_module = $source_module, ie.external = true
                """
            else:
                continue

            params = {k: v for k, v in entity.items() if k != "type"}
            await self.neo4j_client.execute_write(query, params)

            if entity_type != "Module":
                link_query = """
                MATCH (f:File {id: $file_id})
                MATCH (e {id: $entity_id})
                MERGE (f)-[:CONTAINS]->(e)
                """
                await self.neo4j_client.execute_write(
                    link_query, {"file_id": file_id, "entity_id": entity_id}
                )
        
        for rel in parsed["relationships"]:
            if rel['type'] in ['IMPORTS', 'DEPENDS_ON', 'IMPORTS_FROM'] and rel['to'].startswith('module:'):
                target_module_name = rel['to'].split(':', 1)[1]
                ensure_module_query = """
                MERGE (m:Module {id: $module_id})
                ON CREATE SET m.name = $module_name, m.external = true
                """
                await self.neo4j_client.execute_write(
                    ensure_module_query,
                    {"module_id": rel['to'], "module_name": target_module_name}
                )
            
            elif rel['type'] == 'IMPORTS_FROM' and rel['to'].startswith('imported:'):
                entity_full_name = rel['to'].split(':', 1)[1]
                entity_name = entity_full_name.split('.')[-1]
                source_module = rel.get('source_module', '')
                
                ensure_imported_entity_query = """
                MERGE (ie:ImportedEntity {id: $entity_id})
                ON CREATE SET ie.name = $entity_name, ie.full_name = $entity_full_name, 
                             ie.source_module = $source_module, ie.external = true
                """
                await self.neo4j_client.execute_write(
                    ensure_imported_entity_query,
                    {
                        "entity_id": rel['to'], 
                        "entity_name": entity_name,
                        "entity_full_name": entity_full_name,
                        "source_module": source_module
                    }
                )
            
            elif rel['type'] == 'CALLS' and rel['to'].startswith('callable:'):
                entity_full_name = rel['to'].split(':', 1)[1]
                entity_name = entity_full_name.split('.')[-1]
                
                ensure_callable_query = """
                MERGE (c:Callable {id: $entity_id})
                ON CREATE SET c.name = $entity_name, c.full_name = $entity_full_name, c.external = true
                """
                await self.neo4j_client.execute_write(
                    ensure_callable_query,
                    {
                        "entity_id": rel['to'], 
                        "entity_name": entity_name,
                        "entity_full_name": entity_full_name
                    }
                )
            
            elif rel['type'] in ['DEPENDS_ON'] and (rel['to'].startswith('class:') or rel['to'].startswith('function:')):
                entity_type_prefix, entity_full_name = rel['to'].split(':', 1)
                entity_label = 'Class' if entity_type_prefix == 'class' else 'Function'
                
                ensure_entity_query = f"""
                MERGE (e:{entity_label} {{id: $entity_id}})
                ON CREATE SET e.name = $entity_name, e.external = true
                """
                entity_name = entity_full_name.split('.')[-1]
                await self.neo4j_client.execute_write(
                    ensure_entity_query,
                    {"entity_id": rel['to'], "entity_name": entity_name}
                )
            
            rel_props = {}
            for key, value in rel.items():
                if key not in ['from', 'to', 'type']:
                    rel_props[key] = value
            
            if rel_props:
                props_str = ', '.join([f"r.{k} = ${k}" for k in rel_props.keys()])
                rel_query = f"""
                MATCH (from {{id: $from_id}})
                MATCH (to {{id: $to_id}})
                MERGE (from)-[r:{rel['type']}]->(to)
                SET {props_str}
                """
                params = {"from_id": rel["from"], "to_id": rel["to"], **rel_props}
            else:
                rel_query = f"""
                MATCH (from {{id: $from_id}})
                MATCH (to {{id: $to_id}})
                MERGE (from)-[r:{rel['type']}]->(to)
                """
                params = {"from_id": rel["from"], "to_id": rel["to"]}
            
            await self.neo4j_client.execute_write(rel_query, params)

        return {
            "file_path": file_path,
            "entities_created": len(parsed["entities"]),
            "relationships_created": len(parsed["relationships"]),
        }