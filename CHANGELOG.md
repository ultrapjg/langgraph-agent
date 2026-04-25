# CHANGELOG

## 2026-04-25 — Migration from OpenAI/Google APIs to Internal Ollama Server

### Purpose

All notebooks have been migrated to use an internal Ollama server instead of OpenAI or Google API endpoints. This removes the dependency on external paid API keys and routes all LLM/embedding traffic through the on-premises Ollama instance.

Environment variables (set in `.env` or shell):

| Variable | Default |
|---|---|
| `OLLAMA_BASE_URL` | `http://12.127.197.169:11434` |
| `OLLAMA_MODEL` | `qwen2.5-14b-inst-q4-k-m-rocky` |
| `OLLAMA_EMBED_MODEL` | `nomic-embed-text` |

A config block was added to each notebook's environment setup cell after `load_dotenv()`:

```python
# [Ollama 설정]
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://12.127.197.169:11434")
OLLAMA_MODEL    = os.getenv("OLLAMA_MODEL", "qwen2.5-14b-inst-q4-k-m-rocky")
OLLAMA_EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")
print(f'Ollama 설정: {OLLAMA_MODEL} @ {OLLAMA_BASE_URL}')
```

Original code is preserved as comments with the prefix `# [변경 전 - OpenAI]` or `# [변경 전 - Google Gemini]`. New Ollama code is marked with `# [변경 후 - Ollama]`.

---

### Per-Notebook Changes

#### 01_llm_api_tool_calling.ipynb
- **cell a5**: Added Ollama config block after `load_dotenv()`
- **cell b3**: Commented out `init_chat_model('gpt-5.1')` and added `ChatOllama(model=OLLAMA_MODEL, ...)`. Renamed `gpt` variable to `llm`.
- **cell b6**: Commented out `ChatOpenAI(model="gpt-5.1")` and added `ChatOllama`.

#### 02_react_agent.ipynb
- **cell a5**: Added Ollama config block
- **cell d2**: Commented out `create_agent(..., model='gpt-5.1')` and replaced with `_llm` variable using `ChatOllama`
- **cell f2**: Replaced three `create_agent` calls that used `'gpt-5.1'` with `_llm`
- **cell g2**: Replaced `'gpt-5.1'` string argument with `_llm`

#### 03_mcp_server.ipynb
- **cell a5**: Added Ollama config block
- **cell d4**: Commented out `ChatOpenAI` init and added `ChatOllama`
- **cell f3**: Commented out `create_agent(..., model='gpt-5.1')` and replaced with `_llm`
- **cell kIkZeyfeRYI4**: Commented out `ChatOpenAI` and replaced with `ChatOllama`

#### 03_mcp_server_slack.ipynb
- **cell a5**: Added Ollama config block
- **cell d4**: Commented out `ChatOpenAI` and added `ChatOllama`
- **cell f3**: Commented out `create_agent` with hardcoded model and replaced with `_llm`

#### 04_langgraph_langfuse.ipynb
- **cell a5**: Added Ollama config block
- **cell a6**: Commented out `init_chat_model('gemini-3-flash-preview', model_provider='google_genai')` (and its import) and added `ChatOllama`

#### 05_langgraph_workflows.ipynb
- **cell cell-setup**: Added Ollama config block; commented out `ChatOpenAI` and added `ChatOllama`; commented out `OpenAIEmbeddings` references
- **cell cell-router-nodes**: Replaced `sllm` references with `llm`
- **cell cell-eval-nodes**: Replaced `sllm` references with `llm`

#### 06_corrective_rag.ipynb
- **cell cell-setup**: Added Ollama config block; commented out `ChatOpenAI` and added `ChatOllama`
- **cell b32a72db**: Commented out `OpenAIEmbeddings` and added `OllamaEmbeddings(model=OLLAMA_EMBED_MODEL, base_url=OLLAMA_BASE_URL)`; updated Qdrant `VectorParams(size=3072)` → `VectorParams(size=768)` to match nomic-embed-text output dimensions

#### 07_context_engineering.ipynb
- **cell cell-setup**: Added Ollama config block; replaced `ChatOpenAI` with `ChatOllama`
- **cells cell-baseline, cell-summarization, cell-pii, cell-guardrail, cell-guardrail-test, cell-calllimit, cell-compose**: Replaced all `ChatOpenAI` / `init_chat_model('gpt-5.1')` calls with `ChatOllama`

#### 09_memory.ipynb
- **cell 5602b0af**: Added Ollama config block; replaced `ChatOpenAI` with `ChatOllama`
- **cell 0d7a0b67**: Commented out `OpenAIEmbeddings` and added `OllamaEmbeddings`; updated `InMemoryStore(dims=1536)` → `InMemoryStore(dims=768)` to match nomic-embed-text output dimensions

#### 10_human_in_the_loop.ipynb
- **cell index 3**: Added Ollama config block; replaced `ChatOpenAI` with `ChatOllama`
- **cell index 43**: Replaced `create_agent(..., model="gpt-5.1")` with `ChatOllama`-based `_llm`

#### 11_multi_agent.ipynb
- **cell a5**: Added Ollama config block
- **cell b5**: Replaced `collector_model` and `reporter_model` (hardcoded `ChatOpenAI`) with `ChatOllama`
- **cell c3**: Replaced `supervisor_llm` (`ChatOpenAI`) with `ChatOllama`; updated `create_agent` calls
- **cell d3**: Replaced three `create_agent` calls using `ChatOpenAI` with `ChatOllama`
- **cell e3**: Replaced `main_agent` `ChatOpenAI` with `ChatOllama`

#### 12_ollama_agent.ipynb
- **cell b3**: Replaced hardcoded `init_chat_model(...)` with `ChatOllama(model=OLLAMA_MODEL, base_url=OLLAMA_BASE_URL)` using env vars
- **cell b5**: Replaced hardcoded `ChatOllama(model="qwen2.5:7b")` with env var `OLLAMA_MODEL`
- **cell c4**: Added comment noting that the OpenAI API key is still required for the Responses API call in this cell

---

### Model Recommendations (32GB VRAM GPU)

| 용도 | 모델 | VRAM 소요 | 비고 |
|---|---|---|---|
| 기본 (Basic) | `qwen2.5-14b-inst-q4-k-m-rocky` | ~9GB | 현재 기본값. 속도/품질 균형 |
| 고성능 (High-perf) | `qwen2.5:32b-instruct-q4_K_M` | ~20GB | 32GB VRAM에서 단독 실행 가능 |
| 멀티 에이전트 (Multi-agent) | `qwen2.5:14b` × 2 | ~18GB | 두 에이전트 동시 실행 가능 |
| 임베딩 (Embedding) | `nomic-embed-text` | ~300MB | 768차원 벡터 출력 |

> **Note**: `nomic-embed-text` produces 768-dimensional vectors. Qdrant `VectorParams(size=...)` and `InMemoryStore(dims=...)` were updated from 3072/1536 to 768 accordingly.

---

### Files Updated

- `01_llm_api_tool_calling.ipynb`
- `02_react_agent.ipynb`
- `03_mcp_server.ipynb`
- `03_mcp_server_slack.ipynb`
- `04_langgraph_langfuse.ipynb`
- `05_langgraph_workflows.ipynb`
- `06_corrective_rag.ipynb`
- `07_context_engineering.ipynb`
- `09_memory.ipynb`
- `10_human_in_the_loop.ipynb`
- `11_multi_agent.ipynb`
- `12_ollama_agent.ipynb`
- `requirements.txt` — added `langchain-ollama`
