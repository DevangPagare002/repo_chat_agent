from google.adk.agents.llm_agent import Agent
from google.adk.models.lite_llm import LiteLlm
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters
from src.agents.graph_agent.prompt import GRAPH_AGENT_PROMPT
import os


graph_agent = Agent(
    name="graph_agent",
    model=LiteLlm(
        model="gemini/gemini-2.0-flash",
    ),
    description="Specializes agent in knowledge graph traversal and relationship queries.",
    instruction=GRAPH_AGENT_PROMPT,
    tools=[
        McpToolset(
            connection_params=StdioConnectionParams(
                server_params=StdioServerParameters(
                    command="python",
                    args=[
                        "-m",
                        "src.agents.graph_agent.graph_mcp"
                    ],
                    env=None
                ),
                timeout=100
            )
        )
    ]
)