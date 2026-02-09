# import sys
# from pathlib import Path

# # Add the project root to the Python path
# project_root = Path(__file__).resolve().parents[3]
# if str(project_root) not in sys.path:
#     sys.path.insert(0, str(project_root))

import json
from src.services.conversation.store import conversation_store
from src.shared.llm import call_openrouter

from fastmcp import FastMCP
from typing import Optional, Dict, Any
from src.shared.config import config
import logging
import os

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

mcp = FastMCP(name="orchestrator_mcp_server")


@mcp.tool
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

        analysis = call_openrouter(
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


@mcp.tool
async def route_to_agents(
    query: str,
    analysis: str
) -> Dict[str, Any]:
    """
    Determine which agent should handle the query using LLM-based intelligent routing.
    
    Args:
        query: Original user query
        analysis: JSON string of query analysis from analyze_query tool
        
    Returns:
        Dictionary containing:
        - agent: Selected agent name (graph_agent or code_analyst_agent)
        - reasoning: LLM's explanation for routing decision
        - suggested_tools: List of tools the agent should use
        - parameters: Suggested parameters extracted from entities
        - confidence: Routing confidence level
    """

    logger.info("request from route_to_agents tool came with query: %s", query)
    try:
        if isinstance(analysis, str):
            try:
                analysis_dict = json.loads(analysis)
            except json.JSONDecodeError:
                analysis_dict = {"raw": analysis}
        else:
            analysis_dict = analysis
        
        routing_prompt = f"""You are a routing agent for a code analysis system. Given a user query and analysis, determine which agent should handle it.

Available Agents:
1. **graph_agent** - For finding entities, relationships, dependencies, imports, and entity lookups
   - Tools: find_entity, get_dependencies, get_dependents, trace_imports, find_related
   - Use when: User wants to find entities, explore relationships, trace dependencies

2. **code_analyst_agent** - For analyzing code, finding patterns, explaining implementations, comparing code
   - Tools: analyze_function, analyze_class, find_patterns, get_code_snippet, explain_implementation, compare_implementations
   - Use when: User wants to understand how code works, find patterns, compare implementations

User Query: {query}

Analysis: {json.dumps(analysis_dict, indent=2)}

Based on the query and analysis, decide which single agent should handle this query.

Return your response as a JSON object with this exact structure:
{{
    "agent": "graph_agent" or "code_analyst_agent",
    "reasoning": "brief explanation of why this agent is best suited",
    "suggested_tools": ["tool1", "tool2"],
    "parameters": {{"param_name": "value"}},
    "confidence": "high" or "medium" or "low"
}}

Return ONLY the JSON object, no additional text."""

        llm_response = call_openrouter(
            query=routing_prompt,
            response_format="json"
        )

        logger.info("response of llm request in route_to_agents tool: %s", llm_response)
        
        if isinstance(llm_response, dict) and "error" not in llm_response:
            if llm_response.get("agent") not in ["graph_agent", "code_analyst_agent"]:
                llm_response["agent"] = "graph_agent"
                llm_response["reasoning"] = "Defaulted to graph_agent due to invalid agent selection"
                llm_response["confidence"] = "low"
            
            return {
                "success": True,
                "routing": llm_response
            }
        else:
            intent = analysis_dict.get("intent", "general") if isinstance(analysis_dict, dict) else "general"
            
            if intent in ["code_analysis", "comparison", "pattern_detection"]:
                agent = "code_analyst_agent"
            else:
                agent = "graph_agent"
            
            return {
                "success": True,
                "routing": {
                    "agent": agent,
                    "reasoning": f"Fallback routing based on intent: {intent}",
                    "suggested_tools": [],
                    "parameters": {},
                    "confidence": "low"
                }
            }
    
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "routing": {
                "agent": "graph_agent",
                "reasoning": f"Error during routing: {str(e)}. Defaulting to graph_agent.",
                "suggested_tools": [],
                "parameters": {},
                "confidence": "low"
            }
        }


@mcp.tool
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


@mcp.tool
async def synthesize_response(
    query: str,
    agent_responses: str,
    conversation_context: Optional[str] = None
) -> Dict[str, Any]:
    """
    Combine agent outputs into a coherent response using LLM synthesis.
    
    Args:
        query: Original user query
        agent_responses: JSON string of agent responses (list of dicts)
        conversation_context: Optional JSON string of conversation context
        
    Returns:
        Dictionary containing:
        - response: Final synthesized markdown response
        - sources: List of sources (agents/tools) that contributed
        - confidence: Overall confidence in the response
        - suggestions: Follow-up question suggestions
        - metadata: Additional metadata about synthesis
    """

    logger.info("request for synthesize_response tool came with query: %s", query)
    try:
        if isinstance(agent_responses, str):
            try:
                agent_responses_list = json.loads(agent_responses)
            except json.JSONDecodeError:
                agent_responses_list = [{"raw": agent_responses}]
        else:
            agent_responses_list = agent_responses if isinstance(agent_responses, list) else [agent_responses]
        
        context_dict = None
        if conversation_context:
            try:
                context_dict = json.loads(conversation_context) if isinstance(conversation_context, str) else conversation_context
            except json.JSONDecodeError:
                context_dict = None
        
        has_errors = any(
            resp.get("success") is False or "error" in resp 
            for resp in agent_responses_list
        )
        
        synthesis_prompt = f"""You are a response synthesizer for a code analysis system. Create a clear, helpful response to the user's query.

User Query: {query}

Agent Responses:
{json.dumps(agent_responses_list, indent=2)}

{f"Conversation Context: {json.dumps(context_dict, indent=2)}" if context_dict else ""}

Create a well-formatted markdown response that:
1. Directly answers the user's question
2. Includes relevant code snippets if available (use markdown code blocks)
3. Provides context and explanations
4. If the agent encountered errors, provide a helpful message
5. Suggests 2-3 related follow-up questions

Format your response as follows:
- Start with the main answer
- Use markdown formatting (headers, code blocks, lists)
- End with a "### Follow-up Questions" section with 2-3 suggestions

Return your response as a JSON object:
{{
    "response": "your markdown formatted response here",
    "confidence": "high" or "medium" or "low",
    "suggestions": ["question 1", "question 2", "question 3"]
}}

Return ONLY the JSON object."""

        llm_response = call_openrouter(
            query=synthesis_prompt,
            max_tokens=2000,
            temperature=0.3,
            response_format="json"
        )

        logger.info("response of llm for synthesize_response tool: %s", llm_response)
        
        sources = []
        agents_used = set()
        total_results = 0
        
        for resp in agent_responses_list:
            if isinstance(resp, dict):
                agent = resp.get("agent", "unknown")
                tool = resp.get("tool", "unknown")
                agents_used.add(agent)
                
                sources.append({
                    "agent": agent,
                    "tool": tool,
                    "contribution": "Provided data" if resp.get("success") else "Failed"
                })
                
                if resp.get("success"):
                    total_results += 1
        
        if isinstance(llm_response, dict) and "error" not in llm_response:
            response_text = llm_response.get("response", "")
            confidence = llm_response.get("confidence", "medium")
            suggestions = llm_response.get("suggestions", [])
        else:
            if has_errors:
                response_text = f"I encountered an issue while processing your query: '{query}'. Please try rephrasing or check if the entities exist in the codebase."
            else:
                response_text = f"Here are the results for your query: '{query}'.\n\n{json.dumps(agent_responses_list, indent=2)}"
            confidence = "low"
            suggestions = ["Try a different query", "Check entity names", "Explore related entities"]
        
        return {
            "success": True,
            "synthesis": {
                "response": response_text,
                "sources": sources,
                "confidence": confidence,
                "suggestions": suggestions,
                "metadata": {
                    "agents_used": list(agents_used),
                    "total_results": total_results,
                    "synthesis_method": "llm",
                    "has_errors": has_errors
                }
            }
        }
    
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "synthesis": {
                "response": f"Error synthesizing response: {str(e)}",
                "sources": [],
                "confidence": "low",
                "suggestions": [],
                "metadata": {
                    "agents_used": [],
                    "total_results": 0,
                    "synthesis_method": "error_fallback",
                    "has_errors": True
                }
            }
        }


if __name__ == "__main__":
    mcp.run()
