# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is an AI agent development learning and training project. It contains a structured curriculum (Jupyter notebooks 01-12) progressing from LLM basics to advanced multi-agent systems, alongside production-ready MCP servers and a skill system.

## Running Code

**Environment setup:**
```bash
# Activate the virtual environment
source .venv/Scripts/activate   # Windows/Git Bash
# or
.venv\Scripts\activate          # Windows CMD/PowerShell

# Install dependencies
pip install -r requirements.txt
```

**Jupyter notebooks:**
```bash
jupyter notebook
```

**MCP servers (run directly as Python scripts):**
```bash
python code_mcp_server.py    # File analysis server on port 8091
python slack_mcp_server.py   # Slack integration server on port 8084
python math_server.py
python mcp_demo_server.py
```

**MCP client (STDIO transport):**
```bash
python mcp_client.py
```

**Skill setup scripts (initialize SQLite databases):**
```bash
python skills/inventory_management/setup.py
python skills/sales_analytics/setup.py
```

## Architecture

### Curriculum Notebooks (01–12)
Sequential learning path — each notebook builds on prior concepts:
- `01` — LLM API basics, tool calling
- `02` — ReAct pattern agents
- `03` / `03_slack` — MCP server creation (standard and Slack variant)
- `04` — LangGraph + Langfuse observability
- `05` — LangGraph workflow orchestration and control flow
- `06` — Corrective RAG (retrieval-augmented generation with self-healing)
- `07` — Context/prompt engineering (largest notebook, 700KB)
- `08` — Skill system abstraction
- `09` — Agent memory patterns
- `10` — Human-in-the-loop approval flows
- `11` — Multi-agent coordination
- `12` — Local LLM (Ollama) agents

### MCP Servers
Built with **FastMCP** using `streamable-http` transport. Each server exposes tools:
- `code_mcp_server.py` — `list_files`, `read_file`, `search_in_files`, `analyze_python_code`, `run_python_snippet`
- `slack_mcp_server.py` — `get_channel_info`, `get_channel_messages`, `post_message`, `add_reaction`, `reply_to_thread`

### Skill System (`skills/`)
Each skill follows a three-part pattern:
1. `SKILL.md` — declarative definition: purpose, schema, business rules, usage guidelines
2. `*.py` scripts — implementation (SQL queries, calculations, report generation)
3. `*.db` files — SQLite databases with sample data

Skills: `customer_report`, `inventory_management`, `sales_analytics`, `marketing_analytics`

### Shared Utilities
- `stream_utils.py` — async token-level streaming with Jupyter markdown rendering support

### Data / Knowledge Base
- `data/markdowns/` and `data/pdfs/` — Korean AI industry reports (SPRi, Google, Samsung) used as RAG source material
- `data/evaluation/` — RAG evaluation datasets

## Key Dependencies
- **LangGraph** — graph-based agent orchestration (nodes, edges, state management)
- **LangChain** ecosystem — OpenAI, Google GenAI, community integrations
- **FastMCP** — MCP server implementation
- **langchain-mcp-adapters** — bridge between LangChain agents and MCP tools
- **Langfuse** — LLM observability and tracing
- **Tavily** — web search API for agents

## Environment Variables (`.env`)
Required keys: `OPENAI_API_KEY`, `TAVILY_API_KEY`, `GOOGLE_API_KEY`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `SLACK_BOT_TOKEN`, `SLACK_APP_TOKEN`
