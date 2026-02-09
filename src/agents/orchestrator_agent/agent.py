from google.adk.agents.llm_agent import Agent
from google.adk.models.lite_llm import LiteLlm
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters

from src.agents.graph_agent.agent import graph_agent
from src.agents.code_analyst_agent.agent import code_analyst_agent
from src.agents.orchestrator_agent.prompt import ORCHESTRATOR_AGENT_PROMPT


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
                timeout=100000
            )
        )
    ],
    sub_agents=[
        code_analyst_agent,
        graph_agent,
    ]
)