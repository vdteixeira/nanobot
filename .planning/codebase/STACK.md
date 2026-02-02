# Technology Stack

**Analysis Date:** 2026-02-02

## Languages

**Primary:**
- Python 3.11+ - Core agent framework, CLI, channels, tools
- TypeScript 5.4+ - WhatsApp bridge Node.js component
- Markdown - Skills system and configuration

**Secondary:**
- JSON - Configuration serialization, API communication
- Bash - Build and deployment scripts in bridge

## Runtime

**Environment:**
- Python 3.11 (minimum), 3.12 supported - Defined in `pyproject.toml` requires-python
- Node.js 20.0.0+ - For WhatsApp bridge compilation and execution

**Package Managers:**
- pip - Python dependency management
- npm - Node.js dependency management for bridge
- Lockfiles: Not detected (using version pinning in pyproject.toml and package.json)

## Frameworks

**Core:**
- Typer 0.9.0+ - CLI framework for command interface in `nanobot/cli/commands.py`
- Pydantic 2.0.0+ - Data validation and settings in `nanobot/config/schema.py`
- Pydantic-Settings 2.0.0+ - Environment-based configuration loading

**Async/Concurrency:**
- asyncio - Native Python async runtime throughout (agent loop, channels, message bus)
- websockets 12.0+ - WebSocket client for WhatsApp bridge communication in `nanobot/channels/whatsapp.py`
- websocket-client 1.6.0+ - Alternative WebSocket client library

**Testing:**
- pytest 7.0.0+ - Test runner (dev dependency)
- pytest-asyncio 0.21.0+ - Async test support (dev dependency)

**Code Quality:**
- ruff 0.1.0+ - Linter and formatter (dev dependency) with line-length=100, target=py311
- TypeScript 5.4.0+ - Type checking for bridge (dev dependency)

**Logging:**
- loguru 0.7.0+ - Structured logging throughout codebase (`from loguru import logger`)

**UI/Output:**
- rich 13.0.0+ - Rich terminal output for CLI in `nanobot/cli/commands.py`

## Key Dependencies

**Critical:**
- litellm 1.0.0+ - Multi-provider LLM abstraction layer in `nanobot/providers/litellm_provider.py`
  - Provides unified interface to Anthropic, OpenAI, OpenRouter, Gemini, Zhipu, vLLM, and others
  - Core to agent reasoning loop in `nanobot/agent/loop.py`

- python-telegram-bot 21.0+ - Telegram Bot API client in `nanobot/channels/telegram.py`
  - Long-polling based bot implementation
  - Message handler with text, photo, voice, audio, document support
  - Async message processing with filters

**Infrastructure:**
- httpx 0.25.0+ - Async HTTP client used in web tools and tool execution
  - Brave Search API calls in `nanobot/agent/tools/web.py`
  - Content fetching for web_fetch tool

- readability-lxml 0.8.0+ - HTML content extraction and markdown conversion
  - Used in web_fetch tool to extract article content from web pages
  - Part of `nanobot/agent/tools/web.py`

**Scheduling:**
- croniter 2.0.0+ - Cron expression parsing and next-run calculation
  - Powers cron job scheduling in `nanobot/cron/service.py`
  - Supports "cron" schedule kind with standard cron expressions

**Node.js Bridge Dependencies:**
- @whiskeysockets/baileys 7.0.0-rc.9 - WhatsApp Web protocol implementation
  - Handles WhatsApp Web client connection and message automation
  - Provides authentication and message sending in `bridge/src/whatsapp.ts`

- ws 8.17.0+ - WebSocket server for bridge communication
  - Enables Python ↔ Node.js IPC via WebSocket on port 3001

- qrcode-terminal 0.12.0+ - QR code rendering for WhatsApp authentication
  - Displays QR for WhatsApp Web login in bridge terminal

- pino 9.0.0+ - Node.js logging library
  - Structured logging in bridge components

## Configuration

**Environment:**
- Config file location: `~/.nanobot/config.json`
- Config class: `nanobot/config/schema.py:Config` with Pydantic BaseSettings
- Environment prefix: `NANOBOT_` for config variables
- Nested delimiter: `__` (e.g., `NANOBOT_PROVIDERS__ANTHROPIC__API_KEY`)

**Key Configuration Sections:**
- `agents` - Agent defaults (workspace, model, max_tokens, temperature, max_tool_iterations)
- `channels` - Channel config (Telegram token, WhatsApp bridge URL)
- `providers` - LLM provider API keys (anthropic, openai, openrouter, zhipu, vllm, gemini)
- `gateway` - Server config (host=0.0.0.0, port=18790)
- `tools` - Tool-specific config (Brave Search API key, max results)

**Build:**
- `pyproject.toml` - Python project metadata and dependencies
- `bridge/tsconfig.json` - TypeScript compilation config (ES2022 target, ESNext modules)
- `bridge/package.json` - Node.js build scripts (tsc build, node execution)
- Build backend: hatchling (setuptools alternative)
- Wheel sources: `nanobot/` directory
- Package includes: Python files, skill markdown files (.md), shell scripts (.sh)

**Development Config:**
- Line length: 100 characters (ruff config)
- Python target: 3.11+ (ruff config)
- Lint rules enabled: E, F, I, N, W (errors, flake8, import sorting, naming, warnings)
- Lint rules ignored: E501 (line too long, managed by formatter)
- Async mode: auto (pytest-asyncio)

## Platform Requirements

**Development:**
- Python 3.11 or 3.12
- Node.js 20.0.0+ (for WhatsApp bridge only)
- pip and npm package managers
- POSIX-compatible shell for development scripts

**Production:**
- Deployment target: Linux (Docker-compatible), macOS, or Windows with Python
- Gateway runs on configured port (default 18790)
- WhatsApp bridge runs as separate Node.js process (port 3001 default via WebSocket)
- Requires internet connectivity for:
  - LLM provider APIs (Anthropic, OpenAI, OpenRouter, etc.)
  - Brave Search API
  - Telegram Bot API
  - WhatsApp Web (via bridge)

**Storage:**
- Workspace filesystem: `~/.nanobot/workspace/` for skills, agents, memory
- Data directory: `~/.nanobot/data/` for sessions and cron jobs
- Media directory: `~/.nanobot/media/` for downloaded Telegram media
- WhatsApp auth cache: `~/.nanobot/whatsapp-auth/` for session persistence

---

*Stack analysis: 2026-02-02*
