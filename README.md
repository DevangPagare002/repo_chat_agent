# Repository Chat Agent

A multi-agent system for intelligent repository analysis and conversational interaction with codebases. This project uses AI agents to index, analyze, and answer questions about code repositories through a FastAPI-based REST API.

## 🚀 What is this?

Repository Chat Agent is an intelligent system that:

- **Indexes code repositories** - Parses Python files using AST (Abstract Syntax Tree) analysis
- **Builds knowledge graphs** - Stores code structure and relationships in Neo4j graph database
- **Provides conversational interface** - Chat with your codebase using natural language
- **Multi-agent architecture** - Uses specialized agents (Orchestrator, Graph Agent, Code Analyst) to handle different aspects of code analysis
- **Real-time analysis** - WebSocket support for streaming responses

## 🏗️ Architecture

The system consists of three main agents:

1. **Orchestrator Agent** - Central coordinator that routes queries and synthesizes responses
2. **Graph Agent** - Queries the Neo4j knowledge graph for code structure and relationships
3. **Code Analyst Agent** - Performs detailed code analysis and provides insights

## 📋 Prerequisites

Before you begin, ensure you have the following installed:

- **Python 3.13+** (required)
- **uv** - Fast Python package installer ([installation guide](https://github.com/astral-sh/uv))
- **Neo4j Database** - Graph database for storing code relationships
  - You can use [Neo4j Desktop](https://neo4j.com/download/) or [Neo4j AuraDB](https://neo4j.com/cloud/aura/) (cloud)
- **API Keys**:
  - Google API Key (for Gemini models)
  - OpenRouter API Key (optional, for alternative LLM providers)

## 🛠️ Setup Instructions

### 1. Install uv (if not already installed)

```bash
# On macOS and Linux
curl -LsSf https://astral.sh/uv/install.sh | less

# On Windows
powershell -c "irm https://astral.sh/uv/install.ps1 | more"
```

### 2. Clone the Repository

```bash
git clone https://github.com/DevangPagare002/repo_chat_agent.git
cd repo_chat_agent
```

### 3. Create Virtual Environment and Install Dependencies

Using `uv`, you can create a virtual environment and install all dependencies from `pyproject.toml`:

```bash
# Create virtual environment and install dependencies
uv venv

# Activate the virtual environment
# On Windows:
.venv\Scripts\activate

# On macOS/Linux:
source .venv/bin/activate

# Install dependencies
uv pip install -e .
```

### 4. Set Up Neo4j Database

1. **Install Neo4j Desktop** or create a **Neo4j AuraDB** instance
2. Create a new database
3. Note down the connection details:
   - URI (e.g., `bolt://localhost:7687`)
   - Username (default: `neo4j`)
   - Password (set during database creation)
   - Database name (optional, default is `neo4j`)

### 5. Configure Environment Variables

Create a `.env` file in the project root:

Use the `.env.example` file to understand which Environment variables you will need.

### 6. Run the Application

Start the FastAPI server using uvicorn:

```bash
# Development mode with auto-reload
uvicorn src.main:app --reload

# Production mode
uvicorn src.main:app --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`

## 📚 API Documentation

Once the server is running, you can access:

- **Interactive API docs (Swagger UI)**: http://localhost:8000/docs
- **Alternative API docs (ReDoc)**: http://localhost:8000/redoc

## 🔌 API Endpoints

### Start Repository Indexing
```bash
POST /api/index
{
  "repo_url": "https://github.com/user/repo",
  "mode": "full"
}
```

### Check Indexing Status
```bash
GET /api/index/status/{job_id}
```

### Chat with Repository
```bash
POST /api/chat
{
  "message": "What does the ASTParser class do?",
  "session_id": "optional-session-id",
  "user_id": "optional-user-id"
}
```

### Get Statistics
```bash
GET /api/stats
```

## 📦 Project Structure

```
repo_chat_agent/
├── src/
│   ├── agents/                    # AI agents
│   │   ├── orchestrator_agent/    # Main coordinator agent
│   │   ├── graph_agent/           # Graph query agent
│   │   └── code_analyst_agent/    # Code analysis agent
│   ├── api/                       # FastAPI routes
│   │   ├── chat.py               # Chat endpoint
│   │   ├── index.py              # Indexing endpoints
│   │   ├── stats.py              # Statistics endpoint
│   │   ├── health.py             # Health check
│   │   └── websocket.py          # WebSocket endpoint
│   ├── services/
│   │   ├── indexer/              # Code indexing service
│   │   │   ├── ast_parser.py     # AST parsing logic
│   │   │   ├── worker.py         # Background indexing worker
│   │   │   └── service.py        # Indexing service
│   │   ├── graph/                # Neo4j integration
│   │   │   └── neo4j_client.py   # Database client
│   │   └── conversation/         # Conversation storage
│   │       └── store.py          # Conversation store
│   ├── shared/                   # Shared utilities
│   │   ├── config.py            # Configuration
│   │   ├── llm.py               # LLM utilities
│   │   └── utils.py             # Helper functions
│   └── main.py                  # Application entry point
├── pyproject.toml               # Project dependencies
└── .env                         # Environment variables (create this)
```

## 🙏 Acknowledgments

- Built with [FastAPI](https://fastapi.tiangolo.com/)
- Uses [Google ADK](https://github.com/google/adk) for agent orchestration
- Powered by [Neo4j](https://neo4j.com/) graph database
- Package management with [uv](https://github.com/astral-sh/uv)

---

**Happy Coding! 🚀**