from google.adk.agents.llm_agent import Agent
from google.adk.models.lite_llm import LiteLlm
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters
from google.adk.tools import agent_tool

## Use below sys and pathlib imports when you run orchestrator agent in adk web UI.
# import sys
# from pathlib import Path

# # Add the project root to the Python path
# project_root = Path(__file__).resolve().parents[3]
# if str(project_root) not in sys.path:
#     sys.path.insert(0, str(project_root))

from src.agents.graph_agent.agent import graph_agent
from src.agents.code_analyst_agent.agent import code_analyst_agent
from src.agents.orchestrator_agent.prompt import ORCHESTRATOR_AGENT_PROMPT
from src.agents.orchestrator_agent.orchestrator_tools import analyze_query, get_conversation_context

graph_agent_tool = agent_tool.AgentTool(graph_agent)
code_analyst_agent_tool = agent_tool.AgentTool(code_analyst_agent)

orchestrator_agent = Agent(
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
                        "-m",
                        "src.agents.orchestrator_agent.orchestrator_mcp"
                    ],
                    env=None
                ),
                timeout=120
            )
        ),
        graph_agent_tool,
        code_analyst_agent_tool,
    ],
    # sub_agents=[
    #     code_analyst_agent,
    #     graph_agent,
    # ]
)