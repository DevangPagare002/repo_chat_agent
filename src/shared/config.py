import os
from typing import Optional


class Config:
    
    APP_NAME: str = "repo_chat_agent"
    
    OPENROUTER_API_KEY: Optional[str] = os.getenv("OPENROUTER_API_KEY")
    GOOGLE_API_KEY: Optional[str] = os.getenv("GOOGLE_API_KEY")
    
    NEO4J_URI: str = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    NEO4J_USER: str = os.getenv("NEO4J_USER", "neo4j")
    NEO4J_PASSWORD: str = os.getenv("NEO4J_PASSWORD", "password")
    
    MAX_SESSIONS: int = int(os.getenv("MAX_SESSIONS", "100"))
    MAX_TURNS_PER_SESSION: int = int(os.getenv("MAX_TURNS_PER_SESSION", "50"))
    
    DEFAULT_USER_ID: str = "this_is_user"
    
    AGENT_TIMEOUT: int = int(os.getenv("AGENT_TIMEOUT", "300"))
    MCP_TIMEOUT: int = int(os.getenv("MCP_TIMEOUT", "100000"))


# Global config instance
config = Config()