from fastmcp import FastMCP, Context
from src.services.graph.neo4j_client import Neo4jClient
from typing import Optional, List, Dict, Any
import re
import os
import logging

## below imports are used when I wanna use fastmcp inspector in dev mode

# import sys
# from pathlib import Path

# # Add the project root to the Python path
# project_root = Path(__file__).resolve().parents[3]
# if str(project_root) not in sys.path:
#     sys.path.insert(0, str(project_root))

# from fastmcp import FastMCP, Context
# from src.services.graph.neo4j_client import Neo4jClient
# from typing import Optional, List, Dict, Any
# import logging
# import re
# import os

BASE_DIR = os.path.dirname(__file__)
LOG_FILE = os.path.join(BASE_DIR, "graph_agent_debug.log")

logging.basicConfig(
    level=logging.WARNING,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(),
    ],
)

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)


mcp = FastMCP(name="graph_mcp_server")

@mcp.tool
async def find_entity(entity: str) -> Dict[str, Any]:
    """Locate a class, function, module, or file by name. Searches across all indexed entities."""
    client = Neo4jClient()
    logger.debug("find_entity called with entity: %s", entity)
    
    try:
        await client.connect()
        
        cypher_query = """
        MATCH (n)
        WHERE (n:Class OR n:Function OR n:Method OR n:Module OR n:File)
        AND (n.name CONTAINS $entity OR n.id CONTAINS $entity OR n.path CONTAINS $entity)
        RETURN
            labels(n) as type,
            n.id as id,
            n.name as name,
            n.file_path as file_path,
            n.path as path,
            n.module_name as module_name,
            n.line_number as line_number,
            n.end_line as end_line,
            n.code_length as code_length,
            n.return_type as return_type,
            n.decorators as decorators,
            n.is_async as is_async,
            n.external as external
        LIMIT 50
        """
        
        results = await client.execute_read(cypher_query, {"entity": entity})

        logger.debug("find_entity results: %s", results)
        
        if not results:
            return {
                "success": False,
                "message": f"No entities found matching '{entity}'",
                "entities": []
            }
        
        entities = []
        for record in results:
            entity_data = {
                "type": record["type"][0] if record["type"] else "Unknown",
                "id": record["id"],
                "name": record["name"],
            }
            
            if record.get("file_path"):
                entity_data["file_path"] = record["file_path"]
            if record.get("path"):
                entity_data["path"] = record["path"]
            if record.get("module_name"):
                entity_data["module_name"] = record["module_name"]
            if record.get("line_number"):
                entity_data["line_number"] = record["line_number"]
            if record.get("end_line"):
                entity_data["end_line"] = record["end_line"]
            if record.get("code_length"):
                entity_data["code_length"] = record["code_length"]
            if record.get("return_type"):
                entity_data["return_type"] = record["return_type"]
            if record.get("decorators"):
                entity_data["decorators"] = record["decorators"]
            if record.get("is_async") is not None:
                entity_data["is_async"] = record["is_async"]
            if record.get("external"):
                entity_data["external"] = record["external"]
                
            entities.append(entity_data)
        
        return {
            "success": True,
            "message": f"Found {len(entities)} entities matching '{entity}'",
            "entities": entities
        }
        
    except Exception as e:
        return {
            "success": False,
            "message": f"Error searching for entity: {str(e)}",
            "entities": []
        }
    finally:
        await client.disconnect()


@mcp.tool
async def get_dependencies(entity_id: str) -> Dict[str, Any]:
    """Find what an entity depends on, including imports and other dependencies.
    
    Returns dependency information with relationship metadata such as:
    - dependency_type: 'import', 'import_from', etc.
    - imported_module: module being imported
    - imported_name: specific item imported (for from imports)
    - external: whether the dependency is external to the codebase
    
    Args:
        entity_id: Entity ID (e.g., 'function:poc_1.agent_smith', 'module:src.services.indexer.worker')
    """

    logger.debug("get_dependencies called with entity_id: %s", entity_id)
    client = Neo4jClient()
    
    try:
        await client.connect()
        
        cypher_query = """
        MATCH (source {id: $entity_id})-[r:DEPENDS_ON]->(target)
        RETURN
            labels(target) as type,
            target.id as id,
            target.name as name,
            target.file_path as file_path,
            target.path as path,
            target.external as external,
            type(r) as relationship_type,
            properties(r) as relationship_properties
        """
        
        results = await client.execute_read(cypher_query, {"entity_id": entity_id})

        logger.debug("get_dependencies results: %s", results)
        
        if not results:
            return {
                "success": True,
                "message": f"Entity '{entity_id}' has no dependencies",
                "entity_id": entity_id,
                "dependencies": []
            }
        
        dependencies = []
        for record in results:
            dep = {
                "type": record["type"][0] if record["type"] else "Unknown",
                "id": record["id"],
                "name": record["name"],
                "relationship": record["relationship_type"]
            }
            
            if record.get("file_path"):
                dep["file_path"] = record["file_path"]
            if record.get("path"):
                dep["path"] = record["path"]
            if record.get("external"):
                dep["external"] = record["external"]
            if record.get("relationship_properties"):
                dep["relationship_properties"] = record["relationship_properties"]
                
            dependencies.append(dep)
        
        return {
            "success": True,
            "message": f"Found {len(dependencies)} dependencies for '{entity_id}'",
            "entity_id": entity_id,
            "dependencies": dependencies
        }
        
    except Exception as e:
        return {
            "success": False,
            "message": f"Error getting dependencies: {str(e)}",
            "entity_id": entity_id,
            "dependencies": []
        }
    finally:
        await client.disconnect()


@mcp.tool
async def get_dependents(entity_id: str) -> Dict[str, Any]:
    """Find what entities depend on a given entity (reverse dependencies).
    
    Returns information about entities that import or depend on the target entity,
    including relationship metadata such as:
    - dependency_type: 'import', 'import_from', etc.
    - imported_module: module being imported
    - imported_name: specific item imported (for from imports)
    
    Args:
        entity_id: Entity ID (e.g., 'function:poc_1.agent_smith', 'module:src.services.indexer.worker')
    """

    logger.debug("get_dependents called with entity_id: %s", entity_id)
    client = Neo4jClient()
    
    try:
        await client.connect()
        
        cypher_query = """
        MATCH (source)-[r:DEPENDS_ON]->(target {id: $entity_id})
        RETURN
            labels(source) as type,
            source.id as id,
            source.name as name,
            source.file_path as file_path,
            source.path as path,
            source.external as external,
            type(r) as relationship_type,
            properties(r) as relationship_properties
        """
        
        results = await client.execute_read(cypher_query, {"entity_id": entity_id})

        logger.debug("get_dependents results: %s", results)
        
        if not results:
            return {
                "success": True,
                "message": f"No entities depend on '{entity_id}'",
                "entity_id": entity_id,
                "dependents": []
            }
        
        dependents = []
        for record in results:
            dep = {
                "type": record["type"][0] if record["type"] else "Unknown",
                "id": record["id"],
                "name": record["name"],
                "relationship": record["relationship_type"]
            }
            
            if record.get("file_path"):
                dep["file_path"] = record["file_path"]
            if record.get("path"):
                dep["path"] = record["path"]
            if record.get("external"):
                dep["external"] = record["external"]
            if record.get("relationship_properties"):
                dep["relationship_properties"] = record["relationship_properties"]
                
            dependents.append(dep)
        
        return {
            "success": True,
            "message": f"Found {len(dependents)} dependents for '{entity_id}'",
            "entity_id": entity_id,
            "dependents": dependents
        }
        
    except Exception as e:
        return {
            "success": False,
            "message": f"Error getting dependents: {str(e)}",
            "entity_id": entity_id,
            "dependents": []
        }
    finally:
        await client.disconnect()


@mcp.tool
async def trace_imports(module_name: str, max_depth: int = 5) -> Dict[str, Any]:
    """Trace import chains for a module, showing both direct and transitive imports.
    
    Returns detailed import information including:
    - external: whether imported modules are external to the codebase
    - imported_module: the module being imported
    - imported_name: specific items imported (for from imports)
    - relationship properties with import metadata
    
    Args:
        module_name: Name of the module to trace imports for (Eg. 'poc_1', 'sys', 'os', 'dotenv', 'prompts.general_prompt', etc.)
        max_depth: Maximum depth to traverse (default: 5)
        
    Returns:
        Dictionary containing the import chain and dependency tree with metadata
    """

    logger.debug("trace_imports called with module_name: %s", module_name)
    client = Neo4jClient()
    
    try:
        await client.connect()
        
        cypher_query = """
        MATCH path = (source:Module {name: $module_name})-[:IMPORTS*1..%d]->(target:Module)
        RETURN
            [node in nodes(path) | {
                id: node.id,
                name: node.name,
                file_path: node.file_path,
                external: node.external
            }] as import_chain,
            [rel in relationships(path) | properties(rel)] as relationship_properties,
            length(path) as depth
        ORDER BY depth
        """ % max_depth
        
        results = await client.execute_read(cypher_query, {"module_name": module_name})

        logger.debug("trace_imports results: %s", results)
        
        direct_imports_query = """
        MATCH (source:Module {name: $module_name})-[r:IMPORTS]->(target:Module)
        RETURN
            target.id as id,
            target.name as name,
            target.file_path as file_path,
            target.external as external,
            properties(r) as relationship_properties
        """
        
        direct_imports = await client.execute_read(direct_imports_query, {"module_name": module_name})

        logger.debug("trace_imports direct_imports: %s", direct_imports)
        
        if not results and not direct_imports:
            return {
                "success": True,
                "message": f"Module '{module_name}' has no imports",
                "module_name": module_name,
                "direct_imports": [],
                "import_chains": []
            }
        
        import_chains = []
        for record in results:
            import_chains.append({
                "chain": record["import_chain"],
                "relationship_properties": record.get("relationship_properties", []),
                "depth": record["depth"]
            })
        
        return {
            "success": True,
            "message": f"Found {len(direct_imports)} direct imports and {len(import_chains)} import chains for '{module_name}'",
            "module_name": module_name,
            "direct_imports": direct_imports,
            "import_chains": import_chains
        }
        
    except Exception as e:
        return {
            "success": False,
            "message": f"Error tracing imports: {str(e)}",
            "module_name": module_name,
            "direct_imports": [],
            "import_chains": []
        }
    finally:
        await client.disconnect()


@mcp.tool
async def find_related(
    entity_id: str,
    relationship_type: str,
    direction: str = "outgoing"
) -> Dict[str, Any]:
    """Find entities related by a specified relationship type. Works with all entity types including Files.
    
    Supports all relationship types including:
    - CONTAINS: Parent-child containment (File→Module, Module→Class, etc.)
    - IMPORTS: Module imports (with imported_module property)
    - IMPORTS_FROM: Specific item imports (with imported_name property)
    - DEPENDS_ON: Dependencies (with dependency_type property)
    - CALLS: Function/method calls
    - INHERITS_FROM: Class inheritance
    - DECORATED_BY: Decorator usage
    - DOCUMENTED_BY: Documentation
    - HAS_PARAMETER: Function/method parameters
    
    Returns relationship properties such as:
    - imported_module: module being imported
    - imported_name: specific item imported
    - dependency_type: type of dependency ('import', 'import_from', etc.)
    - external: whether the related entity is external to the codebase
    
    Args:
        entity_id: The ID of the entity (e.g., 'file:module.name', 'class:module.ClassName', 'function:module.func_name')
        relationship_type: Type of relationship (e.g., 'CONTAINS', 'CALLS', 'INHERITS_FROM', 'IMPORTS', 'IMPORTS_FROM', 'DEPENDS_ON')
        direction: Direction of relationship - 'outgoing', 'incoming', or 'both' (default: 'outgoing')
        
    Returns:
        Dictionary containing related entities with their properties and relationship metadata
    """

    logger.debug("find_related called with entity_id: %s, relationship_type: %s, direction: %s", entity_id, relationship_type, direction)
    client = Neo4jClient()
    
    try:
        await client.connect()
        
        if direction == "outgoing":
            cypher_query = f"""
            MATCH (source {{id: $entity_id}})-[r:{relationship_type}]->(target)
            RETURN
                labels(target) as type,
                target.id as id,
                target.name as name,
                target.file_path as file_path,
                target.path as path,
                target.module_name as module_name,
                target.external as external,
                type(r) as relationship_type,
                properties(r) as relationship_properties,
                'outgoing' as direction
            """
        elif direction == "incoming":
            cypher_query = f"""
            MATCH (source)-[r:{relationship_type}]->(target {{id: $entity_id}})
            RETURN
                labels(source) as type,
                source.id as id,
                source.name as name,
                source.file_path as file_path,
                source.path as path,
                source.module_name as module_name,
                source.external as external,
                type(r) as relationship_type,
                properties(r) as relationship_properties,
                'incoming' as direction
            """
        else:
            cypher_query = f"""
            MATCH (source {{id: $entity_id}})-[r:{relationship_type}]->(target)
            RETURN
                labels(target) as type,
                target.id as id,
                target.name as name,
                target.file_path as file_path,
                target.path as path,
                target.module_name as module_name,
                target.external as external,
                type(r) as relationship_type,
                properties(r) as relationship_properties,
                'outgoing' as direction
            UNION
            MATCH (source)-[r:{relationship_type}]->(target {{id: $entity_id}})
            RETURN
                labels(source) as type,
                source.id as id,
                source.name as name,
                source.file_path as file_path,
                source.path as path,
                source.module_name as module_name,
                source.external as external,
                type(r) as relationship_type,
                properties(r) as relationship_properties,
                'incoming' as direction
            """
        
        results = await client.execute_read(cypher_query, {"entity_id": entity_id})

        logger.debug("find_related results: %s", results)
        
        if not results:
            return {
                "success": True,
                "message": f"No {direction} '{relationship_type}' relationships found for '{entity_id}'",
                "entity_id": entity_id,
                "relationship_type": relationship_type,
                "direction": direction,
                "related_entities": []
            }
        
        related_entities = []
        for record in results:
            entity = {
                "type": record["type"][0] if record["type"] else "Unknown",
                "id": record["id"],
                "name": record["name"],
                "relationship": record["relationship_type"],
                "direction": record["direction"]
            }
            
            if record.get("file_path"):
                entity["file_path"] = record["file_path"]
            if record.get("path"):
                entity["path"] = record["path"]
            if record.get("module_name"):
                entity["module_name"] = record["module_name"]
            if record.get("external"):
                entity["external"] = record["external"]
            if record.get("relationship_properties"):
                entity["relationship_properties"] = record["relationship_properties"]
                
            related_entities.append(entity)
        
        return {
            "success": True,
            "message": f"Found {len(related_entities)} related entities",
            "entity_id": entity_id,
            "relationship_type": relationship_type,
            "direction": direction,
            "related_entities": related_entities
        }
        
    except Exception as e:
        return {
            "success": False,
            "message": f"Error finding related entities: {str(e)}",
            "entity_id": entity_id,
            "relationship_type": relationship_type,
            "direction": direction,
            "related_entities": []
        }
    finally:
        await client.disconnect()


@mcp.tool
async def execute_query(cypher_query: str, parameters: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Use this tool when you want to run custom Cypher query (with safety constraints)
    
    Args:
        cypher_query: The Cypher query to execute
        ctx: FastMCP context
        parameters: Optional parameters for the query
        
    Returns:
        Dictionary containing query results
    """

    logger.debug("execute_query called with cypher_query: %s and parameters: %s", cypher_query, parameters)
    client = Neo4jClient()
    
    try:
        dangerous_keywords = [
            r'\bDELETE\b',
            r'\bDETACH\s+DELETE\b',
            r'\bREMOVE\b',
            r'\bDROP\b',
            r'\bCREATE\s+CONSTRAINT\b',
            r'\bDROP\s+CONSTRAINT\b',
            r'\bCREATE\s+INDEX\b',
            r'\bDROP\s+INDEX\b'
        ]
        
        query_upper = cypher_query.upper()
        for pattern in dangerous_keywords:
            if re.search(pattern, query_upper):
                return {
                    "success": False,
                    "message": f"Query contains forbidden operation: {pattern}. Only read operations are allowed.",
                    "results": []
                }
        
        if not re.search(r'\bMATCH\b', query_upper) and not re.search(r'\bRETURN\b', query_upper):
            return {
                "success": False,
                "message": "Query must contain MATCH and/or RETURN clauses",
                "results": []
            }
        
        await client.connect()
        
        results = await client.execute_read(cypher_query, parameters or {})

        logger.debug("execute_query results: %s", results)
        
        return {
            "success": True,
            "message": f"Query executed successfully. Returned {len(results)} results.",
            "query": cypher_query,
            "results": results
        }
        
    except Exception as e:
        return {
            "success": False,
            "message": f"Error executing query: {str(e)}",
            "query": cypher_query,
            "results": []
        }
    finally:
        await client.disconnect()


if __name__ == "__main__":
    mcp.run()