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

from src.agents.code_analyst_agent.prompt import CODE_ANALYST_AGENT_PROMPT
from src.agents.code_analyst_agent.code_analyst_tools import compare_implementations, explain_implementation, get_code_snippet, find_patterns, analyze_class, analyze_function


code_analyst_agent = Agent(
    name="code_analyst_agent",
    model=LiteLlm(
        model="gemini/gemini-3-flash-preview",
    ),
    description="Specializes agent in providing deep code understanding and pattern analysis.",
    instruction=CODE_ANALYST_AGENT_PROMPT,
    tools=[
        analyze_function,
        analyze_class,
        find_patterns,
        get_code_snippet,
        explain_implementation,
        compare_implementations
    ],
)