import logging
from typing import Dict, Any
import os
from src.shared.llm import call_openrouter
from src.services.conversation.store import conversation_store

BASE_DIR = os.path.dirname(__file__)
LOG_FILE = os.path.join(BASE_DIR, "orchestrator_agent_debug.log")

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

async def analyze_query(query: str) -> Dict[str, Any]:
    """
    Classify query intent and extract key entities using pattern matching.
    
    Args:
        query: User query string to analyze
        
    Returns:
        Dictionary containing:
        - query: Original query
        - intent: Primary intent classification
        - sub_intents: Secondary intents
        - entities: Extracted entities (classes, functions, modules, decorators)
        - keywords: Important keywords
        - complexity: Query complexity level (simple/medium/complex)
        - confidence: Confidence in intent classification
    """

    logger.info("request to analyze_query tool came with query: %s", query)
    try:

        analysis_prompt = f"""
You are an expert query analysis agent for a developer-focused AI system.

Your job is to analyze a user query and extract structured intent and entities.
This system is used for routing and code understanding, so accuracy and clarity matter.

User Query:
{query}

Analyze the query and return a JSON object with the EXACT structure below.
Do not include explanations, markdown, or extra text — return ONLY valid JSON.

JSON Schema:
{{
  "query": "<original query string>",
  "intent": "<primary intent classification>",
  "sub_intents": ["<secondary intent>", "..."],
  "entities": {{
    "classes": ["<ClassName>", "..."],
    "functions": ["<function_name>", "..."],
    "modules": ["<module_name>", "..."],
    "decorators": ["<decorator_name>", "..."]
  }},
  "keywords": ["<important keyword>", "..."],
  "complexity": "simple" | "medium" | "complex",
  "confidence": "high" | "medium" | "low"
}}

Intent Classification Guidelines:
- "entity_lookup": finding classes, functions, modules, decorators
- "dependency_analysis": imports, dependencies, relationships
- "code_analysis": understanding how code works
- "comparison": comparing implementations or approaches
- "pattern_detection": identifying patterns or anti-patterns
- "refactoring": improving or restructuring code
- "general": anything that doesn't clearly fit above

Complexity Guidelines:
- simple: single concept, direct question
- medium: multiple entities or steps
- complex: multi-part reasoning, comparisons, or architecture-level questions

Entity Extraction Rules:
- Only extract explicit entities mentioned in the query
- Do not hallucinate names
- Use empty lists if none are present

Be conservative: if uncertain, lower confidence instead of guessing.
"""

        analysis = await call_openrouter(
            query=analysis_prompt,
            response_format="json"
        )

        logger.info("response from analyze_query tool: %s", analysis)
        
        return {
            "success": True,
            "analysis": analysis
        }
    
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "analysis": {
                "query": query,
                "intent": "general",
                "sub_intents": [],
                "entities": {"classes": [], "functions": [], "modules": [], "decorators": []},
                "keywords": [],
                "complexity": "simple",
                "confidence": "low"
            }
        }
    
async def get_conversation_context(
    session_id: str,
    limit: int = 10
) -> Dict[str, Any]:
    """
    Retrieve relevant conversation history for a session.
    
    Args:
        session_id: Unique session identifier
        limit: Maximum number of recent turns to retrieve (default: 10)
        
    Returns:
        Dictionary containing:
        - session_id: Session identifier
        - conversation_history: List of recent conversation turns
        - context_summary: Summary of entities discussed and topics
    """

    logger.info("request for get_conversation_context tool came with session_id: %s", session_id)
    try:
        history = await conversation_store.get_history(session_id, limit)
        
        entities_discussed = set()
        topics = set()
        
        for turn in history:
            metadata = turn.get("metadata", {})
            
            if "entities" in metadata:
                entities = metadata["entities"]
                if isinstance(entities, dict):
                    for entity_list in entities.values():
                        if isinstance(entity_list, list):
                            entities_discussed.update(entity_list)
            
            if "intent" in metadata:
                topics.add(metadata["intent"])
        
        formatted_history = []
        for turn in history:
            formatted_history.append({
                "turn_id": turn.get("turn_id"),
                "timestamp": turn.get("timestamp"),
                "query": turn.get("query"),
                "intent": turn.get("metadata", {}).get("intent", "unknown"),
                "entities_mentioned": turn.get("metadata", {}).get("entities", {}),
                "response_summary": turn.get("response", "")[:200] + "..." if len(turn.get("response", "")) > 200 else turn.get("response", "")
            })
        
        final_res = {
            "success": True,
            "context": {
                "session_id": session_id,
                "conversation_history": formatted_history,
                "context_summary": {
                    "total_turns": len(history),
                    "entities_discussed": list(entities_discussed),
                    "topics": list(topics)
                }
            }
        }

        logger.info("result of get_conversation_context tool: %s", final_res)

        return final_res
    
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "context": {
                "session_id": session_id,
                "conversation_history": [],
                "context_summary": {
                    "total_turns": 0,
                    "entities_discussed": [],
                    "topics": []
                }
            }
        }

