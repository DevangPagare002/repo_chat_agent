from fastmcp import FastMCP
from src.services.graph.neo4j_client import Neo4jClient
from typing import Optional, Dict, Any
import logging
import os
# import sys
# from pathlib import Path

# # Add the project root to the Python path
# project_root = Path(__file__).resolve().parents[3]
# if str(project_root) not in sys.path:
#     sys.path.insert(0, str(project_root))

# from fastmcp import FastMCP
# from src.services.graph.neo4j_client import Neo4jClient
# from typing import Optional, Dict, Any

BASE_DIR = os.path.dirname(__file__)
LOG_FILE = os.path.join(BASE_DIR, "code_analyst_agent_debug.log")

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

mcp = FastMCP(name="code_analyst_mcp_server")


@mcp.tool
async def analyze_function(
    function_name: str,
    module_name: Optional[str] = None
) -> Dict[str, Any]:
    """
    Deep analysis of a function's logic, including parameters, decorators, calls, and dependencies.
    
    Args:
        function_name: Name of the function to analyze
        module_name: Optional module name to narrow down the search
        
    Returns:
        Comprehensive analysis including function details, parameters, decorators, calls, and dependencies
    """

    logger.info("tool analyze_function called with function_name: %s, module_name: %s", function_name, module_name)
    neo4j_client = Neo4jClient()
    
    try:
        await neo4j_client.connect()
        
        if module_name:
            query = """
            MATCH (f)
            WHERE (f:Function OR f:Method) 
            AND f.name = $function_name 
            AND f.id CONTAINS $module_name
            RETURN f
            LIMIT 1
            """
            params = {"function_name": function_name, "module_name": module_name}
        else:
            query = """
            MATCH (f)
            WHERE (f:Function OR f:Method) AND f.name = $function_name
            RETURN f
            LIMIT 1
            """
            params = {"function_name": function_name}
        
        result = await neo4j_client.execute_read(query, params)
        
        if not result:

            logger.info(f"Function '{function_name}' not found")
            return {
                "error": f"Function '{function_name}' not found",
                "function_name": function_name,
                "module_name": module_name
            }
        
        function = result[0]["f"]
        function_id = function["id"]
        
        params_query = """
        MATCH (f {id: $function_id})-[:HAS_PARAMETER]->(p:Parameter)
        RETURN p
        ORDER BY p.position
        """
        params_result = await neo4j_client.execute_read(params_query, {"function_id": function_id})
        
        calls_query = """
        MATCH (f {id: $function_id})-[:CALLS]->(called)
        RETURN called.id as called_id, called.name as called_name
        LIMIT 20
        """
        calls_result = await neo4j_client.execute_read(calls_query, {"function_id": function_id})
        
        deps_query = """
        MATCH (f {id: $function_id})-[:DEPENDS_ON]->(dep)
        RETURN dep.id as dep_id, dep.name as dep_name, labels(dep) as dep_type
        LIMIT 20
        """
        deps_result = await neo4j_client.execute_read(deps_query, {"function_id": function_id})
        
        docstring_query = """
        MATCH (f {id: $function_id})-[:DOCUMENTED_BY]->(doc:Docstring)
        RETURN doc.content as docstring
        """
        docstring_result = await neo4j_client.execute_read(docstring_query, {"function_id": function_id})
        
        parent_query = """
        MATCH (parent)-[:CONTAINS]->(f {id: $function_id})
        WHERE parent:Class
        RETURN parent.name as class_name, parent.id as class_id
        """
        parent_result = await neo4j_client.execute_read(parent_query, {"function_id": function_id})
        
        decorators_with_args_query = """
        MATCH (f {id: $function_id})-[r:DECORATED_BY]->(d:Decorator)
        RETURN d.name as name, r.arguments as arguments
        """
        decorators_with_args_result = await neo4j_client.execute_read(decorators_with_args_query, {"function_id": function_id})
        
        final_res = {
            "function_id": function_id,
            "name": function.get("name"),
            "type": "Method" if "Method" in function.get("id", "") else "Function",
            "file_path": function.get("file_path"),
            "line_number": function.get("line_number"),
            "end_line": function.get("end_line"),
            "code_length": function.get("code_length"),
            "source_code": function.get("source_code"),
            "return_type": function.get("return_type"),
            "is_async": function.get("is_async", False),
            "parent_class": parent_result[0] if parent_result else None,
            "docstring": docstring_result[0]["docstring"] if docstring_result else None,
            "parameters": [
                {
                    "name": p["p"]["name"],
                    "type": p["p"].get("param_type"),
                    "kind": p["p"].get("kind"),
                    "position": p["p"].get("position")
                }
                for p in params_result
            ],
            "decorators": [
                {
                    "name": d["name"],
                    "arguments": d.get("arguments")
                }
                for d in decorators_with_args_result
            ],
            "calls": [
                {"id": c["called_id"], "name": c["called_name"]}
                for c in calls_result
            ],
            "dependencies": [
                {
                    "id": d["dep_id"],
                    "name": d["dep_name"],
                    "type": d["dep_type"][0] if d["dep_type"] else "Unknown"
                }
                for d in deps_result
            ]
        }

        logger.info(f"result of analyze_function: {final_res}")
        return final_res
        
    except Exception as e:
        return {"error": f"Error analyzing function: {str(e)}"}
    finally:
        await neo4j_client.disconnect()


@mcp.tool
async def analyze_class(
    class_name: str,
    module_name: Optional[str] = None
) -> Dict[str, Any]:
    """
    Comprehensive class analysis including methods, inheritance, decorators, and usage patterns.
    
    Args:
        class_name: Name of the class to analyze
        module_name: Optional module name to narrow down the search
        
    Returns:
        Detailed class analysis including methods, inheritance, decorators, and relationships
    """

    logger.info("tool analyze_class called with class_name: %s, module_name: %s", class_name, module_name)
    neo4j_client = Neo4jClient()
    
    try:
        await neo4j_client.connect()
        
        if module_name:
            query = """
            MATCH (c:Class)
            WHERE c.name = $class_name AND c.id CONTAINS $module_name
            RETURN c
            LIMIT 1
            """
            params = {"class_name": class_name, "module_name": module_name}
        else:
            query = """
            MATCH (c:Class)
            WHERE c.name = $class_name
            RETURN c
            LIMIT 1
            """
            params = {"class_name": class_name}
        
        result = await neo4j_client.execute_read(query, params)
        
        if not result:

            logger.info(f"Class '{class_name}' not found")
            return {
                "error": f"Class '{class_name}' not found",
                "class_name": class_name,
                "module_name": module_name
            }
        
        class_node = result[0]["c"]
        class_id = class_node["id"]
        
        methods_query = """
        MATCH (c {id: $class_id})-[:CONTAINS]->(m:Method)
        RETURN m.name as name, m.id as id, m.line_number as line_number, 
               m.end_line as end_line, m.code_length as code_length,
               m.return_type as return_type, m.is_async as is_async, 
               m.decorators as decorators
        ORDER BY m.line_number
        """
        methods_result = await neo4j_client.execute_read(methods_query, {"class_id": class_id})
        
        inheritance_query = """
        MATCH (c {id: $class_id})-[:INHERITS_FROM]->(base:Class)
        RETURN base.name as name, base.id as id
        """
        inheritance_result = await neo4j_client.execute_read(inheritance_query, {"class_id": class_id})
        
        subclasses_query = """
        MATCH (sub:Class)-[:INHERITS_FROM]->(c {id: $class_id})
        RETURN sub.name as name, sub.id as id
        """
        subclasses_result = await neo4j_client.execute_read(subclasses_query, {"class_id": class_id})
        
        decorators_with_args_query = """
        MATCH (c {id: $class_id})-[r:DECORATED_BY]->(d:Decorator)
        RETURN d.name as name, r.arguments as arguments
        """
        decorators_with_args_result = await neo4j_client.execute_read(decorators_with_args_query, {"class_id": class_id})
        
        docstring_query = """
        MATCH (c {id: $class_id})-[:DOCUMENTED_BY]->(doc:Docstring)
        RETURN doc.content as docstring
        """
        docstring_result = await neo4j_client.execute_read(docstring_query, {"class_id": class_id})
        
        deps_query = """
        MATCH (c {id: $class_id})-[:DEPENDS_ON]->(dep)
        RETURN dep.id as dep_id, dep.name as dep_name, labels(dep) as dep_type
        LIMIT 20
        """
        deps_result = await neo4j_client.execute_read(deps_query, {"class_id": class_id})
        
        usage_query = """
        MATCH (other)-[:DEPENDS_ON]->(c {id: $class_id})
        RETURN count(other) as usage_count
        """
        usage_result = await neo4j_client.execute_read(usage_query, {"class_id": class_id})
        
        final_res = {
            "class_id": class_id,
            "name": class_node.get("name"),
            "file_path": class_node.get("file_path"),
            "line_number": class_node.get("line_number"),
            "end_line": class_node.get("end_line"),
            "code_length": class_node.get("code_length"),
            "source_code": class_node.get("source_code"),
            "docstring": docstring_result[0]["docstring"] if docstring_result else None,
            "decorators": [
                {
                    "name": d["name"],
                    "arguments": d.get("arguments")
                }
                for d in decorators_with_args_result
            ],
            "base_classes": class_node.get("bases", []),
            "inherits_from": [
                {"name": b["name"], "id": b["id"]}
                for b in inheritance_result
            ],
            "subclasses": [
                {"name": s["name"], "id": s["id"]}
                for s in subclasses_result
            ],
            "methods": [
                {
                    "name": m["name"],
                    "id": m["id"],
                    "line_number": m["line_number"],
                    "end_line": m.get("end_line"),
                    "code_length": m.get("code_length"),
                    "return_type": m.get("return_type"),
                    "is_async": m.get("is_async", False),
                    "decorators": m.get("decorators", [])
                }
                for m in methods_result
            ],
            "dependencies": [
                {
                    "id": d["dep_id"],
                    "name": d["dep_name"],
                    "type": d["dep_type"][0] if d["dep_type"] else "Unknown"
                }
                for d in deps_result
            ],
            "usage_count": usage_result[0]["usage_count"] if usage_result else 0
        }

        logger.info(f"result of analyze_class: {final_res}")
        
        return final_res
        
    except Exception as e:
        return {"error": f"Error analyzing class: {str(e)}"}
    finally:
        await neo4j_client.disconnect()


@mcp.tool
async def find_patterns(
    pattern_type: str = "decorator",
    pattern_value: Optional[str] = None,
    limit: int = 20
) -> Dict[str, Any]:
    """
    Detect design patterns and code patterns in the codebase.
    
    Args:
        pattern_type: Type of pattern to find (decorator, inheritance, singleton, factory, async, etc.)
        pattern_value: Optional specific value to search for (e.g., specific decorator name)
        limit: Maximum number of results to return
        
    Returns:
        List of entities matching the pattern with context
    """

    logger.info("tool find patterns called with pattern_type: %s, pattern_value: %s, limit: %s", pattern_type, pattern_value, limit)
    neo4j_client = Neo4jClient()
    
    try:
        await neo4j_client.connect()
        
        results = []
        
        if pattern_type == "decorator":
            if pattern_value:
                query = """
                MATCH (entity)-[:DECORATED_BY]->(d:Decorator)
                WHERE d.name = $pattern_value OR d.name CONTAINS $pattern_value
                RETURN entity.id as entity_id, entity.name as entity_name, 
                       labels(entity) as entity_type, d.name as decorator_name,
                       entity.file_path as file_path, entity.line_number as line_number
                LIMIT $limit
                """
                params = {"pattern_value": pattern_value, "limit": limit}
            else:
                query = """
                MATCH (entity)-[:DECORATED_BY]->(d:Decorator)
                RETURN entity.id as entity_id, entity.name as entity_name, 
                       labels(entity) as entity_type, d.name as decorator_name,
                       entity.file_path as file_path, entity.line_number as line_number
                LIMIT $limit
                """
                params = {"limit": limit}
            
            result = await neo4j_client.execute_read(query, params)
            results = [
                {
                    "entity_id": r["entity_id"],
                    "entity_name": r["entity_name"],
                    "entity_type": r["entity_type"][0] if r["entity_type"] else "Unknown",
                    "decorator": r["decorator_name"],
                    "file_path": r["file_path"],
                    "line_number": r.get("line_number")
                }
                for r in result
            ]
            
        elif pattern_type == "inheritance":
            if pattern_value:
                query = """
                MATCH (child:Class)-[:INHERITS_FROM]->(parent:Class)
                WHERE parent.name = $pattern_value OR parent.name CONTAINS $pattern_value
                RETURN child.id as child_id, child.name as child_name,
                       parent.id as parent_id, parent.name as parent_name,
                       child.file_path as file_path, child.line_number as line_number
                LIMIT $limit
                """
                params = {"pattern_value": pattern_value, "limit": limit}
            else:
                query = """
                MATCH (child:Class)-[:INHERITS_FROM]->(parent:Class)
                RETURN child.id as child_id, child.name as child_name,
                       parent.id as parent_id, parent.name as parent_name,
                       child.file_path as file_path, child.line_number as line_number
                LIMIT $limit
                """
                params = {"limit": limit}
            
            result = await neo4j_client.execute_read(query, params)
            results = [
                {
                    "child_class": r["child_name"],
                    "child_id": r["child_id"],
                    "parent_class": r["parent_name"],
                    "parent_id": r["parent_id"],
                    "file_path": r["file_path"],
                    "line_number": r.get("line_number")
                }
                for r in result
            ]
            
        elif pattern_type == "async":
            query = """
            MATCH (f)
            WHERE (f:Function OR f:Method) AND f.is_async = true
            RETURN f.id as id, f.name as name, labels(f) as type,
                   f.file_path as file_path, f.line_number as line_number
            LIMIT $limit
            """
            result = await neo4j_client.execute_read(query, {"limit": limit})
            results = [
                {
                    "id": r["id"],
                    "name": r["name"],
                    "type": r["type"][0] if r["type"] else "Unknown",
                    "file_path": r["file_path"],
                    "line_number": r.get("line_number")
                }
                for r in result
            ]
            
        elif pattern_type == "singleton":
            query = """
            MATCH (c:Class)-[:CONTAINS]->(m:Method)
            WHERE m.name IN ['__new__', '__init__']
            WITH c, collect(m.name) as methods
            WHERE '__new__' IN methods
            RETURN c.id as class_id, c.name as class_name, 
                   c.file_path as file_path, c.line_number as line_number,
                   methods
            LIMIT $limit
            """
            result = await neo4j_client.execute_read(query, {"limit": limit})
            results = [
                {
                    "class_id": r["class_id"],
                    "class_name": r["class_name"],
                    "file_path": r["file_path"],
                    "line_number": r.get("line_number"),
                    "methods": r["methods"],
                    "pattern": "Potential Singleton (has __new__)"
                }
                for r in result
            ]
            
        elif pattern_type == "factory":
            query = """
            MATCH (c:Class)-[:CONTAINS]->(m:Method)
            WHERE m.name CONTAINS 'create' OR m.name CONTAINS 'factory' OR m.name CONTAINS 'build'
            RETURN c.name as class_name, m.name as method_name, m.id as method_id,
                   m.file_path as file_path, m.line_number as line_number
            LIMIT $limit
            """
            result = await neo4j_client.execute_read(query, {"limit": limit})
            results = [
                {
                    "class_name": r["class_name"],
                    "method_name": r["method_name"],
                    "method_id": r["method_id"],
                    "file_path": r["file_path"],
                    "line_number": r.get("line_number"),
                    "pattern": "Potential Factory Method"
                }
                for r in result
            ]
            
        else:

            logger.info("Unknown pattern type: %s", pattern_type)
            return {
                "error": f"Unknown pattern type: {pattern_type}",
                "supported_patterns": ["decorator", "inheritance", "async", "singleton", "factory"]
            }
        
        final_res = {
            "pattern_type": pattern_type,
            "pattern_value": pattern_value,
            "count": len(results),
            "results": results
        }
        
        logger.info("result of find_patterns: %s", final_res)

        return final_res

    except Exception as e:
        return {"error": f"Error finding patterns: {str(e)}"}
    finally:
        await neo4j_client.disconnect()


@mcp.tool
async def get_code_snippet(
    entity_id: str,
) -> Dict[str, Any]:
    """
    Extract code snippet for an entity with surrounding context.
    Now returns actual source code stored in the graph database.
    
    Args:
        entity_id: ID of the entity (e.g., "function:module.function_name", "class:module.ClassName")
        
    Returns:
        Code snippet with file path, line numbers, source code, and metadata
    """

    logger.info("get_code_snippet tool called with entity_id: %s", entity_id)
    neo4j_client = Neo4jClient()
    
    try:
        await neo4j_client.connect()
        
        query = """
        MATCH (e {id: $entity_id})
        RETURN e.file_path as file_path, 
               e.line_number as line_number,
               e.end_line as end_line,
               e.source_code as source_code,
               e.code_length as code_length,
               e.name as name, 
               labels(e) as type
        """
        result = await neo4j_client.execute_read(query, {"entity_id": entity_id})
        
        if not result:

            logger.info("Entity with id '%s' not found", entity_id)
            return {
                "error": f"Entity with id '{entity_id}' not found",
                "entity_id": entity_id
            }
        
        entity = result[0]
        file_path = entity.get("file_path")
        line_number = entity.get("line_number")
        end_line = entity.get("end_line")
        source_code = entity.get("source_code")
        code_length = entity.get("code_length")
        name = entity.get("name")
        entity_type = entity["type"][0] if entity["type"] else "Unknown"
        
        if not file_path or not line_number:

            logger.info("Entity does not have file_path or line_number information")
            return {
                "error": "Entity does not have file_path or line_number information",
                "entity_id": entity_id,
                "name": name,
                "type": entity_type
            }
        
        docstring_query = """
        MATCH (e {id: $entity_id})-[:DOCUMENTED_BY]->(doc:Docstring)
        RETURN doc.content as docstring
        """
        docstring_result = await neo4j_client.execute_read(docstring_query, {"entity_id": entity_id})
        
        parent_query = """
        MATCH (parent)-[:CONTAINS]->(e {id: $entity_id})
        RETURN parent.name as parent_name, parent.line_number as parent_line
        """
        parent_result = await neo4j_client.execute_read(parent_query, {"entity_id": entity_id})
        
        response = {
            "entity_id": entity_id,
            "name": name,
            "type": entity_type,
            "file_path": file_path,
            "line_number": line_number,
            "end_line": end_line,
            "code_length": code_length,
            "source_code": source_code,
            "docstring": docstring_result[0]["docstring"] if docstring_result else None,
            "parent": parent_result[0] if parent_result else None
        }
        
        if not source_code:
            response["note"] = "Source code not available for this entity (may be external or not indexed with source code)"
        
        logger.info("result of get_code_snippet: %s", response)
        return response
        
    except Exception as e:
        return {"error": f"Error getting code snippet: {str(e)}"}
    finally:
        await neo4j_client.disconnect()


@mcp.tool
async def explain_implementation(
    entity_id: str,
    depth: int = 2
) -> Dict[str, Any]:
    """
    Generate explanation of how code works by analyzing implementation details and relationships.
    
    Args:
        entity_id: ID of the entity to explain
        depth: Depth of relationship traversal for context
        
    Returns:
        Structured explanation including purpose, dependencies, usage, and implementation details
    """

    logger.info("explain_implementation tool called with entity_id: %s, depth: %s", entity_id, depth)
    neo4j_client = Neo4jClient()
    
    try:
        await neo4j_client.connect()
        
        entity_query = """
        MATCH (e {id: $entity_id})
        RETURN e, labels(e) as type
        """
        entity_result = await neo4j_client.execute_read(entity_query, {"entity_id": entity_id})
        
        if not entity_result:

            logger.info("Entity with id '%s' not found", entity_id)
            return {
                "error": f"Entity with id '{entity_id}' not found",
                "entity_id": entity_id
            }
        
        entity = entity_result[0]["e"]
        entity_type = entity_result[0]["type"][0] if entity_result[0]["type"] else "Unknown"
        
        docstring_query = """
        MATCH (e {id: $entity_id})-[:DOCUMENTED_BY]->(doc:Docstring)
        RETURN doc.content as docstring
        """
        docstring_result = await neo4j_client.execute_read(docstring_query, {"entity_id": entity_id})
        
        dependencies_query = """
        MATCH (e {id: $entity_id})-[:DEPENDS_ON]->(dep)
        RETURN dep.id as id, dep.name as name, labels(dep) as type
        LIMIT 20
        """
        deps_result = await neo4j_client.execute_read(dependencies_query, {"entity_id": entity_id})
        
        dependents_query = """
        MATCH (dependent)-[:DEPENDS_ON]->(e {id: $entity_id})
        RETURN dependent.id as id, dependent.name as name, labels(dependent) as type
        LIMIT 20
        """
        dependents_result = await neo4j_client.execute_read(dependents_query, {"entity_id": entity_id})
        
        calls_query = """
        MATCH (e {id: $entity_id})-[:CALLS]->(called)
        RETURN called.id as id, called.name as name, labels(called) as type
        LIMIT 20
        """
        calls_result = await neo4j_client.execute_read(calls_query, {"entity_id": entity_id})
        
        params_query = """
        MATCH (e {id: $entity_id})-[:HAS_PARAMETER]->(p:Parameter)
        RETURN p.name as name, p.param_type as type, p.kind as kind, p.position as position
        ORDER BY p.position
        """
        params_result = await neo4j_client.execute_read(params_query, {"entity_id": entity_id})
        
        decorators_query = """
        MATCH (e {id: $entity_id})-[:DECORATED_BY]->(d:Decorator)
        RETURN d.name as name
        """
        decorators_result = await neo4j_client.execute_read(decorators_query, {"entity_id": entity_id})
        
        methods_query = """
        MATCH (e {id: $entity_id})-[:CONTAINS]->(m:Method)
        RETURN m.name as name, m.id as id, m.is_async as is_async
        ORDER BY m.line_number
        LIMIT 20
        """
        methods_result = await neo4j_client.execute_read(methods_query, {"entity_id": entity_id})
        
        inheritance_query = """
        MATCH (e {id: $entity_id})-[:INHERITS_FROM]->(base)
        RETURN base.name as name, base.id as id
        """
        inheritance_result = await neo4j_client.execute_read(inheritance_query, {"entity_id": entity_id})
        
        explanation = {
            "entity_id": entity_id,
            "name": entity.get("name"),
            "type": entity_type,
            "file_path": entity.get("file_path"),
            "line_number": entity.get("line_number"),
            "docstring": docstring_result[0]["docstring"] if docstring_result else None,
            "decorators": [d["name"] for d in decorators_result],
        }
        
        if entity_type in ["Function", "Method"]:
            explanation["is_async"] = entity.get("is_async", False)
            explanation["parameters"] = [
                {
                    "name": p["name"],
                    "type": p.get("type"),
                    "kind": p.get("kind"),
                    "position": p.get("position")
                }
                for p in params_result
            ]
            explanation["calls"] = [
                {"id": c["id"], "name": c["name"], "type": c["type"][0] if c["type"] else "Unknown"}
                for c in calls_result
            ]
        
        if entity_type == "Class":
            explanation["methods"] = [
                {"name": m["name"], "id": m["id"], "is_async": m.get("is_async", False)}
                for m in methods_result
            ]
            explanation["inherits_from"] = [
                {"name": i["name"], "id": i["id"]}
                for i in inheritance_result
            ]
        
        explanation["dependencies"] = [
            {"id": d["id"], "name": d["name"], "type": d["type"][0] if d["type"] else "Unknown"}
            for d in deps_result
        ]
        
        explanation["used_by"] = [
            {"id": d["id"], "name": d["name"], "type": d["type"][0] if d["type"] else "Unknown"}
            for d in dependents_result
        ]

        logger.info("result of explain_implementation: %s", explanation)
        
        return explanation
        
    except Exception as e:
        return {"error": f"Error explaining implementation: {str(e)}"}
    finally:
        await neo4j_client.disconnect()


@mcp.tool
async def compare_implementations(
    entity_id_1: str,
    entity_id_2: str
) -> Dict[str, Any]:
    """
    Compare two code entities to identify similarities and differences.
    
    Args:
        entity_id_1: ID of the first entity
        entity_id_2: ID of the second entity
        
    Returns:
        Comparison showing similarities, differences, and relationships between entities
    """

    logger.info("tool compare_implementations called with entity_id_1: %s, entity_id_2: %s", entity_id_1, entity_id_2)
    neo4j_client = Neo4jClient()
    
    try:
        await neo4j_client.connect()
        
        async def get_entity_details(entity_id: str) -> Dict[str, Any]:
            query = """
            MATCH (e {id: $entity_id})
            RETURN e, labels(e) as type
            """
            result = await neo4j_client.execute_read(query, {"entity_id": entity_id})
            
            if not result:

                logger.info("No entity found with id: %s", entity_id)
                return None
            
            entity = result[0]["e"]
            entity_type = result[0]["type"][0] if result[0]["type"] else "Unknown"
            
            params_query = """
            MATCH (e {id: $entity_id})-[:HAS_PARAMETER]->(p:Parameter)
            RETURN p.name as name, p.param_type as type, p.position as position
            ORDER BY p.position
            """
            params = await neo4j_client.execute_read(params_query, {"entity_id": entity_id})
            
            decorators_query = """
            MATCH (e {id: $entity_id})-[:DECORATED_BY]->(d:Decorator)
            RETURN d.name as name
            """
            decorators = await neo4j_client.execute_read(decorators_query, {"entity_id": entity_id})
            
            deps_query = """
            MATCH (e {id: $entity_id})-[:DEPENDS_ON]->(dep)
            RETURN dep.id as id, dep.name as name
            LIMIT 20
            """
            deps = await neo4j_client.execute_read(deps_query, {"entity_id": entity_id})
            
            methods_query = """
            MATCH (e {id: $entity_id})-[:CONTAINS]->(m:Method)
            RETURN m.name as name
            ORDER BY m.line_number
            """
            methods = await neo4j_client.execute_read(methods_query, {"entity_id": entity_id})
            
            docstring_query = """
            MATCH (e {id: $entity_id})-[:DOCUMENTED_BY]->(doc:Docstring)
            RETURN doc.content as docstring
            """
            docstring = await neo4j_client.execute_read(docstring_query, {"entity_id": entity_id})
            
            return {
                "id": entity_id,
                "name": entity.get("name"),
                "type": entity_type,
                "file_path": entity.get("file_path"),
                "line_number": entity.get("line_number"),
                "is_async": entity.get("is_async", False),
                "docstring": docstring[0]["docstring"] if docstring else None,
                "parameters": [{"name": p["name"], "type": p.get("type")} for p in params],
                "decorators": [d["name"] for d in decorators],
                "dependencies": [{"id": d["id"], "name": d["name"]} for d in deps],
                "methods": [m["name"] for m in methods]
            }
        
        entity1 = await get_entity_details(entity_id_1)
        entity2 = await get_entity_details(entity_id_2)

        logger.info("entity1: %s, entity2: %s", entity1, entity2)
        
        if not entity1:
            logger.info("No entity found with id: %s", entity_id_1)
            return {"error": f"Entity '{entity_id_1}' not found"}
        
        if not entity2:
            logger.info("No entity found with id: %s", entity_id_2)
            return {"error": f"Entity '{entity_id_2}' not found"}
        
        relationship_query = """
        MATCH (e1 {id: $entity_id_1})-[r]-(e2 {id: $entity_id_2})
        RETURN type(r) as relationship_type,
               startNode(r).id = $entity_id_1 as is_outgoing
        """
        relationship_result = await neo4j_client.execute_read(
            relationship_query,
            {"entity_id_1": entity_id_1, "entity_id_2": entity_id_2}
        )
        
        common_deps_query = """
        MATCH (e1 {id: $entity_id_1})-[:DEPENDS_ON]->(dep)<-[:DEPENDS_ON]-(e2 {id: $entity_id_2})
        RETURN dep.id as id, dep.name as name
        LIMIT 10
        """
        common_deps = await neo4j_client.execute_read(
            common_deps_query,
            {"entity_id_1": entity_id_1, "entity_id_2": entity_id_2}
        )
        
        param_comparison = None
        if entity1["type"] in ["Function", "Method"] and entity2["type"] in ["Function", "Method"]:
            params1 = set(p["name"] for p in entity1["parameters"])
            params2 = set(p["name"] for p in entity2["parameters"])
            param_comparison = {
                "common_parameters": list(params1 & params2),
                "unique_to_entity1": list(params1 - params2),
                "unique_to_entity2": list(params2 - params1),
                "entity1_count": len(params1),
                "entity2_count": len(params2)
            }
        
        decorators1 = set(entity1["decorators"])
        decorators2 = set(entity2["decorators"])
        decorator_comparison = {
            "common_decorators": list(decorators1 & decorators2),
            "unique_to_entity1": list(decorators1 - decorators2),
            "unique_to_entity2": list(decorators2 - decorators1)
        }
        
        deps1 = set(d["id"] for d in entity1["dependencies"])
        deps2 = set(d["id"] for d in entity2["dependencies"])
        dependency_comparison = {
            "common_dependencies_count": len(deps1 & deps2),
            "unique_to_entity1_count": len(deps1 - deps2),
            "unique_to_entity2_count": len(deps2 - deps1)
        }
        
        method_comparison = None
        if entity1["type"] == "Class" and entity2["type"] == "Class":
            methods1 = set(entity1["methods"])
            methods2 = set(entity2["methods"])
            method_comparison = {
                "common_methods": list(methods1 & methods2),
                "unique_to_entity1": list(methods1 - methods2),
                "unique_to_entity2": list(methods2 - methods1),
                "entity1_count": len(methods1),
                "entity2_count": len(methods2)
            }
        
        final_res = {
            "entity1": {
                "id": entity1["id"],
                "name": entity1["name"],
                "type": entity1["type"],
                "file_path": entity1["file_path"]
            },
            "entity2": {
                "id": entity2["id"],
                "name": entity2["name"],
                "type": entity2["type"],
                "file_path": entity2["file_path"]
            },
            "type_match": entity1["type"] == entity2["type"],
            "direct_relationships": [
                {
                    "type": r["relationship_type"],
                    "direction": "outgoing" if r["is_outgoing"] else "incoming"
                }
                for r in relationship_result
            ],
            "common_dependencies": [
                {"id": d["id"], "name": d["name"]}
                for d in common_deps
            ],
            "parameter_comparison": param_comparison,
            "decorator_comparison": decorator_comparison,
            "dependency_comparison": dependency_comparison,
            "method_comparison": method_comparison,
            "similarity_score": calculate_similarity(entity1, entity2, decorator_comparison, dependency_comparison)
        }

        logger.info("result of compare_implementations: %s", final_res)

        return final_res
        
    except Exception as e:
        return {"error": f"Error comparing implementations: {str(e)}"}
    finally:
        await neo4j_client.disconnect()


def calculate_similarity(entity1: Dict[str, Any], entity2: Dict[str, Any],
                        decorator_comp: Dict[str, Any], dep_comp: Dict[str, Any]) -> float:
    """Calculate a simple similarity score between two entities."""
    logger.info("calculate_similarity called with entity1: %s, entity2: %s", entity1, entity2)
    score = 0.0
    
    if entity1["type"] == entity2["type"]:
        score += 0.3
    
    if decorator_comp["common_decorators"]:
        total_decorators = len(decorator_comp["common_decorators"]) + \
                          len(decorator_comp["unique_to_entity1"]) + \
                          len(decorator_comp["unique_to_entity2"])
        if total_decorators > 0:
            score += 0.2 * (len(decorator_comp["common_decorators"]) / total_decorators)
    
    if dep_comp["common_dependencies_count"] > 0:
        total_deps = dep_comp["common_dependencies_count"] + \
                    dep_comp["unique_to_entity1_count"] + \
                    dep_comp["unique_to_entity2_count"]
        if total_deps > 0:
            score += 0.3 * (dep_comp["common_dependencies_count"] / total_deps)
    
    if entity1.get("is_async") == entity2.get("is_async"):
        score += 0.1
    
    if entity1.get("file_path") == entity2.get("file_path"):
        score += 0.1
    
    final_res = round(score, 2)

    logger.info("calculate_similarity: %s", final_res)
    return final_res


if __name__ == "__main__":
    mcp.run()