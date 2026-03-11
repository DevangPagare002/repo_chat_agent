from google.adk.agents.llm_agent import Agent
from google.adk.models.lite_llm import LiteLlm
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters

## Use below sys and pathlib imports when you run orchestrator agent in adk web UI.
# import sys
# from pathlib import Path

# # Add the project root to the Python path
# project_root = Path(__file__).resolve().parents[3]
# if str(project_root) not in sys.path:
#     sys.path.insert(0, str(project_root))

from src.agents.graph_agent.prompt import GRAPH_AGENT_PROMPT
from src.agents.graph_agent.graph_tools import find_entity, get_dependencies, get_dependents, trace_imports, find_related, execute_query


graph_agent = Agent(
    name="graph_agent",
    model=LiteLlm(
        model="gemini/gemini-3-flash-preview",
    ),
    description="Specializes agent in knowledge graph traversal and relationship queries.",
    instruction=GRAPH_AGENT_PROMPT,
    tools=[
        find_entity,
        get_dependencies,
        get_dependents,
        trace_imports,
        find_related,
        execute_query
    ]
)