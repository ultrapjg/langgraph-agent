# GEMINI.md

## Project Overview
This project is an AI Agent development learning and training workspace. It features a structured curriculum (Jupyter notebooks 01-12) that guides users from LLM basics and tool calling to advanced multi-agent systems and RAG (Retrieval-Augmented Generation). The project emphasizes production-ready patterns using **LangGraph** for orchestration, **MCP (Model Context Protocol)** for tool integration, and a modular **Skill System**.

### Core Technologies
- **Orchestration**: LangGraph (state management, nodes, edges)
- **Framework**: LangChain ecosystem (OpenAI, Google GenAI, Tavily)
- **Tooling**: FastMCP (server implementation), langchain-mcp-adapters
- **Observability**: Langfuse (tracing and monitoring)
- **Storage**: SQLite (for agent memory and skill data)
- **UI/UX**: `stream_utils.py` for token-level streaming in terminal and Jupyter

## Directory Structure
- `01-12_*.ipynb`: Sequential curriculum notebooks.
- `skills/`: Modular skill system. Each skill contains:
  - `SKILL.md`: Declarative definition (schema, rules, usage).
  - `*.py`: Implementation scripts (setup, query, logic).
  - `*.db`: SQLite database for the skill.
- `*_server.py`: MCP servers (Code, Slack, Math, Demo) using FastMCP.
- `mcp_client.py`: Standard MCP client for testing servers.
- `stream_utils.py`: Shared utilities for async streaming responses.

## Building and Running

### Environment Setup
1. **Virtual Environment**:
   ```bash
   # Windows
   python -m venv .venv
   .venv\Scripts\activate
   ```
2. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
3. **Environment Variables**: Create a `.env` file with:
   - `OPENAI_API_KEY`, `GOOGLE_API_KEY`, `TAVILY_API_KEY`
   - `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`
   - `SLACK_BOT_TOKEN`, `SLACK_APP_TOKEN`

### Running Components
- **Jupyter Notebooks**: `jupyter notebook`
- **MCP Servers**: Run directly as scripts, e.g., `python code_mcp_server.py`.
- **Skill Initialization**: Run setup scripts to create databases:
  ```bash
  python skills/inventory_management/setup.py
  python skills/sales_analytics/setup.py
  ```

## Development Conventions

### Agent Implementation
- **Orchestration**: Use **LangGraph** for any complex agent logic. Avoid simple linear chains for production-like agents.
- **Streaming**: Always use `stream_utils.stream_print` or `stream_with_markdown` to provide real-time feedback.
- **Tools**: Prefer exposing tools via **MCP servers** or the **Skill System** rather than hardcoding them into the agent.

### MCP Guidelines
- Use **FastMCP** for creating new servers.
- Servers should typically use `streamable-http` transport for web-based tools or `stdio` for local integrations.

### Skill System Guidelines
When adding a new skill to the `skills/` directory:
1. Create a `SKILL.md` defining the purpose, schema, and business logic.
2. Implement a `setup.py` for data initialization (usually SQLite).
3. Provide a `query.py` or similar implementation script for the agent to call.

### Observability
- Ensure **Langfuse** is configured in the `.env` to capture traces. Use `LangfuseConfig` or environment variables to enable automatic tracing.
