from google.adk.agents.llm_agent import Agent
from google.adk.models.lite_llm import LiteLlm
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters

import sys
import os
from pathlib import Path

# Add the project root to the Python path
project_root = Path(__file__).resolve().parents[3]
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from src.agents.graph_agent.prompt import GRAPH_AGENT_PROMPT

graph_MCP_path = Path(__file__).resolve().parent / "graph_mcp.py"

mcp_env = os.environ.copy()
mcp_env["PYTHONPATH"] = str(project_root)

graph_agent = Agent(
    name="graph_agent",
    model=LiteLlm(
        model="gemini/gemini-3-flash-preview",
    ),
    description="Specializes agent in knowledge graph traversal and relationship queries.",
    instruction=GRAPH_AGENT_PROMPT,
    tools=[
        McpToolset(
            connection_params=StdioConnectionParams(
                server_params=StdioServerParameters(
                    command="python",
                    args=[
                        str(graph_MCP_path)
                    ],
                    env=mcp_env,
                    cwd=str(project_root)
                ),
                timeout=120
            )
        )
    ]
)