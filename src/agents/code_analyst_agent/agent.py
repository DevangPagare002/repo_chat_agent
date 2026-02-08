from google.adk.agents.llm_agent import Agent
from google.adk.models.lite_llm import LiteLlm
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters
from src.agents.code_analyst_agent.prompt import CODE_ANALYST_AGENT_PROMPT


root_agent = Agent(
    name="code_analyst_agent",
    model=LiteLlm(
        model="gemini/gemini-3-flash-preview",
    ),
    description="Specializes agent in providing deep code understanding and pattern analysis.",
    instruction=CODE_ANALYST_AGENT_PROMPT,
    tools=[
        McpToolset(
            connection_params=StdioConnectionParams(
                server_params=StdioServerParameters(
                    command="python",
                    args=[
                        "-m",
                        "src.agents.code_analyst_agent.code_analyst_mcp"
                    ],
                    env=None  # Inherits current environment variables
                ),
                timeout=100
            )
        )
    ],
)