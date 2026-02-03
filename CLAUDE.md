# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Development Commands

```bash
# Install for development
pip install -e .

# Install with dev dependencies
pip install -e ".[dev]"

# Run linter
ruff check nanobot/

# Run linter with auto-fix
ruff check --fix nanobot/

# Run tests (tests directory not yet created)
pytest tests/

# Run the agent CLI
nanobot agent -m "Hello"
nanobot agent  # Interactive mode

# Start the gateway (with channels, cron, heartbeat)
nanobot gateway
```

## Architecture Overview

nanobot is an ultra-lightweight personal AI assistant (~4,000 lines). The architecture follows a message-driven design with clear separation between channels, agent core, and tools.

### Core Data Flow

```
Channels (Telegram/WhatsApp/CLI)
    → MessageBus (async queues)
    → AgentLoop (LLM ↔ tool execution)
    → MessageBus
    → Channels
```

### Key Components

**MessageBus** (`bus/queue.py`): Async pub/sub system decoupling channels from agent. Uses two `asyncio.Queue`s - inbound (from channels) and outbound (to channels). Channels subscribe to outbound messages filtered by channel name.

**AgentLoop** (`agent/loop.py`): Core processing engine. Receives messages from bus, builds context via `ContextBuilder`, calls LLM through provider, executes tool calls in a loop (max 20 iterations), and sends responses back. Handles both regular messages and system messages (subagent announcements).

**ContextBuilder** (`agent/context.py`): Assembles system prompts from:
- Bootstrap files (AGENTS.md, SOUL.md, USER.md, TOOLS.md from workspace)
- Memory context (memory/MEMORY.md)
- Skills (always-loaded + available summary)

**Tool System** (`agent/tools/`): Tools extend `Tool` base class with `name`, `description`, `parameters` (JSON Schema), and async `execute()`. Registered in `ToolRegistry`. Built-in tools: `read_file`, `write_file`, `edit_file`, `list_dir`, `exec`, `web_search`, `web_fetch`, `message`, `spawn`.

**Skills System** (`agent/skills.py`): Markdown-based capability extensions. Skills are `SKILL.md` files with YAML frontmatter. Two loading modes:
- Always-loaded: Full content in system prompt
- On-demand: Summary shown, agent uses `read_file` to load when needed

**Subagents** (`agent/subagent.py`): Background task executors spawned via `spawn` tool. Isolated context, limited tools (no message/spawn), announce results back through bus as system messages.

**LLM Provider** (`providers/litellm_provider.py`): Uses LiteLLM for multi-provider support (OpenRouter, Anthropic, OpenAI, Gemini, vLLM). Auto-detects provider from API key prefix or base URL.

### Configuration

- Config file: `~/.nanobot/config.json`
- Workspace: `~/.nanobot/workspace/`
- Data (sessions, cron): `~/.nanobot/data/`

### Adding a New Tool

1. Create class extending `Tool` in `agent/tools/`
2. Implement `name`, `description`, `parameters`, `execute()`
3. Register in `AgentLoop._register_default_tools()`

### Adding a New Skill

Create `nanobot/skills/{skill-name}/SKILL.md` with:
```yaml
---
name: skill-name
description: What it does
metadata: '{"nanobot": {"requires": {"bins": ["cli-tool"]}}}'
---

# Instructions for the agent
```

### WhatsApp Bridge

TypeScript app in `bridge/` using whatsapp-web.js. Built on first `nanobot channels login`. Communicates with Python via WebSocket on port 18790.
