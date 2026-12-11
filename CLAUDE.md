# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## How to work with me
- Plan first. Show me a short plan and wait for my OK before editing.
- Make small changes, one step at a time. Don't refactor things I didn't ask about.
- Explain in short, plain steps.
- After each task, ask me 2 questions to check I understood the change.
- Don't add new packages without asking me first.
- Everything must be free. No paid services.

## Never do this
- Never edit anything in `mcp_server/`. That's my hand-written learning code.
- Ask before editing `app/main.py`, and explain the change.
- Never add `print()` to a stdio MCP server (stdout is the protocol channel).
- Never commit `toy-data.csv` or `AllServiceRequests_YTD.csv`.

## Gotchas
- MCP SDK is v2: use `MCPServer`, not FastMCP.
- Use `qwen2.5:7b` for tool calling. `qwen2.5-coder` does not return real tool_calls.
- Matching is exact and case-sensitive. Look up real values before filtering.


## Overview
Learning project: a hand-written LLM agent loop that answers questions about Windsor 311 service requests (`toy-data.csv`) by calling tools on a local MCP server, exposed over HTTP with FastAPI. The LLM is a local Ollama model (`qwen2.5:7b`) reached through the OpenAI-compatible API — no hosted LLM provider. 
Goal: grow this into a text-to-SQL agent. Spider is the benchmark, Windsor is the demo. Next: Postgres + pgvector in Docker. Later: LangGraph, RAG, evals, React UI. Dropped on purpose: Alembic, ruff.

## Environment
- Windows, Python 3.10 venv at `.venv` (`.venv\Scripts\python.exe`).
- `pip install -r requirements.txt` — note `fastapi` and `openai` are imported but **not** listed in requirements.txt; install them separately.
- Ollama must be running on `http://localhost:11434` with `qwen2.5:7b` pulled.
- `toy-data.csv` is gitignored and must exist at the repo root (columns: Service Request Description, Department, Block/Address, Street, Ward, Method Received, Created Date; `Ward` values look like `WARD 4`).
- `mcp_server/explore.py` uses `npx @modelcontextprotocol/server-filesystem` against `D:/tts-agent/sandbox`, so Node is needed for that script only.

## Commands
Run everything from the repo root — `llm.py` spawns the MCP server with the relative path `mcp_server/toy-server.py`, and `app/main.py` imports `mcp_server.llm` as a package.
- API server: `uvicorn app.main:app --reload` (endpoints: `GET /health`, `GET /ward/{ward}`, `POST /ask` with `{"que": "..."}` → `{"ans": "..."}`)
- Agent loop alone: `python mcp_server/llm.py`
- MCP server alone (stdio): `python mcp_server/toy-server.py`
- Inspect an MCP server's tools: `python mcp_server/explore.py`

There are no tests, linter, or build configuration.

## Architecture
- `mcp_server/toy-server.py` — MCP server (`MCPServer("windsor-toy")`, mcp 2.x API) that loads the CSV into a pandas DataFrame and exposes tools `get_schema`, `get_row_count`, `filter_data` (exact string match on a column, returns `FilterResult`, raises `ToolError` on bad column), resources `windsor://about` and `windsor://ward/{ward}`, and prompt `analyze_ward`.
- `mcp_server/llm.py` — `run_agent(que)`: starts the MCP server as a stdio subprocess per call, converts MCP tool schemas into OpenAI function-tool format, then runs up to 5 rounds of chat completion → execute tool calls via MCP → append `role: tool` results. Returns the first message with no tool calls. The system prompt encodes data conventions (call `get_schema` first; ward filter is `Ward='WARD N'`).
- `app/main.py` — FastAPI app. `/ask` awaits `run_agent`; `/ward/{ward}` reads the CSV directly with pandas (does not go through the agent).
- `first.py`, `sandbox/` — scratch files.

Changing a tool's name, signature, or the CSV column conventions requires updating the system prompt in `llm.py` (and the `analyze_ward` prompt) to match.
