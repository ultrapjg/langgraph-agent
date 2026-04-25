# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

A collection of Jupyter notebooks teaching LLM agent development patterns using LangChain and LangGraph, accompanied by standalone MCP server implementations.

## Setup

```bash
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and populate with real API keys:
- `OPENAI_API_KEY` — OpenAI (GPT models)
- `GOOGLE_API_KEY` — Google Gemini
- `TAVILY_API_KEY` — Tavily web search
- `LANGFUSE_SECRET_KEY` / `LANGFUSE_PUBLIC_KEY` / `LANGFUSE_BASE_URL` — LangFuse tracing

## Running Notebooks

Open in Jupyter with `ipykernel`. Each notebook is self-contained and numbered sequentially by topic.

## Running MCP Servers

```bash
python mcp_demo_server.py       # Basic demo (add, multiply, greeting)
python slack_mcp_server.py      # Slack integration
python code_mcp_server.py       # Code analysis + sandboxed execution
```

All servers use FastMCP with `streamable-http` transport on port 8090 by default. Connect via `MultiServerMCPClient` in notebooks.

## Architecture

### Notebook Progression

| Notebook | Concept |
|---|---|
| `01_llm_api_tool_calling` | Tool binding, structured output, chain composition (`prompt \| llm \| parser`) |
| `02_react_agent` | ReAct agent via `create_agent()`, multi-turn memory with `InMemorySaver` |
| `03_mcp_server*` | MCP client/server with `FastMCP` + `MultiServerMCPClient` |
| `04_langgraph_langfuse` | StateGraph basics, conditional edges, LangFuse tracing |
| `05_langgraph_workflows` | Router, Fan-out/in, Map-Reduce (`Send()`), Evaluator-Optimizer patterns |
| `06_corrective_rag` | CRAG with Qdrant vector store, LLM-as-judge relevance, Tavily fallback |
| `07_context_engineering` | Middleware stack: PII masking, summarization, context injection, guardrails |
| `09_memory` | Dual-layer memory: `SqliteSaver` (checkpoint) + `InMemoryStore` (long-term) |
| `10_human_in_the_loop` | `interrupt()` / `Command(resume=)` approval gates, `HumanInTheLoopMiddleware` |
| `11_multi_agent` | Handoff (P2P via `Command`), Supervisor (hub), Subagents (agent-as-tool) |
| `12_ollama_agent` | Open-source models via Ollama (`init_chat_model("ollama:qwen3.5:27b")`) |

### Core Patterns

**State in LangGraph**: Define state as `TypedDict` with `Annotated[list, add_messages]` for message accumulation. Nodes receive state and return a dict of updated fields.

**Tool calling loop**: `bind_tools()` → LLM emits `AIMessage.tool_calls` → execute tools → return `ToolMessage` → LLM continues.

**MCP tools**: Defined with `@mcp.tool()` decorator in server files, loaded into agents via `MultiServerMCPClient` which converts them to LangChain tools.

**Streaming**: `stream_utils.py` provides `stream_print()` (terminal) and `stream_with_markdown()` (Jupyter) using `astream_events(version="v2")`.

**Multi-agent control flow**:
- Handoff: agents call `transfer_to_<agent>()` which returns `Command(goto=..., graph=Command.PARENT)`
- Supervisor: central node with structured output routes to worker nodes
- Subagent-as-tool: wrap an agent as `@tool`, no `StateGraph` needed

### LLM Providers

All notebooks use `init_chat_model()` for provider-agnostic initialization. Default provider is OpenAI GPT. Google Gemini is used in notebook 04; Ollama in notebook 12.
