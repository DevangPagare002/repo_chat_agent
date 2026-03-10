from google.adk.agents.llm_agent import Agent
from google.adk.models.lite_llm import LiteLlm
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters
from google.adk.agents.callback_context import CallbackContext
from google.adk.models import LlmResponse, LlmRequest
from google.genai import types
from typing import Optional
from google.adk.tools import agent_tool

import sys
import os
from pathlib import Path

# Add the project root to the Python path
project_root = Path(__file__).resolve().parents[3]
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from .prompt import ORCHESTRATOR_AGENT_PROMPT
from src.agents.graph_agent.agent import graph_agent
from src.agents.code_analyst_agent.agent import code_analyst_agent

# Get the absolute path to the orchestrator_mcp script
orchestrator_mcp_path = Path(__file__).resolve().parent / "orchestrator_mcp.py"

# Create environment with PYTHONPATH set to project root
mcp_env = os.environ.copy()
mcp_env["PYTHONPATH"] = str(project_root)

graph_agent_tool = agent_tool.AgentTool(agent=graph_agent)

code_analyst_agent_tool = agent_tool.AgentTool(agent=code_analyst_agent)

root_agent = Agent(
    name="orchestrator_agent",
    model=LiteLlm(
        model="gemini/gemini-3-flash-preview",
    ),
    description="The central coordinator that routes queries and synthesizes responses.",
    instruction=ORCHESTRATOR_AGENT_PROMPT,
    tools=[
        McpToolset(
            connection_params=StdioConnectionParams(
                server_params=StdioServerParameters(
                    command="python",
                    args=[
                        str(orchestrator_mcp_path)
                    ],
                    env=mcp_env,
                    cwd=str(project_root)
                ),
                timeout=120
            )
        ),
        graph_agent_tool,
        code_analyst_agent_tool
    ],
    # sub_agents=[
    #     code_analyst_agent,
    #     graph_agent,
    # ]
)