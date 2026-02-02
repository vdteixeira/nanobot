# External Integrations

**Analysis Date:** 2026-02-02

## APIs & External Services

**LLM Providers:**
- Anthropic Claude - Default primary model `anthropic/claude-opus-4-5`
  - SDK/Client: `litellm` (abstraction layer in `nanobot/providers/litellm_provider.py`)
  - Auth: `ANTHROPIC_API_KEY` environment variable
  - Models supported: All Claude variants (Opus, Sonnet, Haiku)
  - Interface: LiteLLM's `acompletion()` async API

- OpenAI - ChatGPT and GPT-4 models
  - SDK/Client: `litellm` with OpenAI provider auto-detection
  - Auth: `OPENAI_API_KEY` environment variable
  - Configuration: `nanobot/config/schema.py:ProvidersConfig.openai`

- OpenRouter - Multi-provider aggregation (80+ models)
  - SDK/Client: `litellm` with OpenRouter provider detection (api_key prefix `sk-or-`)
  - Auth: `OPENROUTER_API_KEY` environment variable
  - API Base: `https://openrouter.ai/api/v1` (default)
  - Configuration: `nanobot/config/schema.py:ProvidersConfig.openrouter`
  - Auto-detection: API key prefix matching in `litellm_provider.py:33`

- Google Gemini - Gemini models
  - SDK/Client: `litellm` with Gemini provider auto-detection
  - Auth: `GEMINI_API_KEY` environment variable
  - Auto-prefix: `gemini/` added if not present in model identifier

- Zhipu/Z.ai (Chinese LLM provider)
  - SDK/Client: `litellm` with Zhipu provider support
  - Auth: `ZHIPUAI_API_KEY` environment variable
  - Model patterns: `glm-*`, `zhipu/*` prefixes auto-handled
  - Configuration: `nanobot/config/schema.py:ProvidersConfig.zhipu`

- vLLM/Custom Endpoints - Self-hosted or custom LLM servers
  - SDK/Client: `litellm` with OpenAI-compatible API wrapper
  - Auth: `OPENAI_API_KEY` for custom endpoint
  - Configuration: `api_base` URL required in `ProvidersConfig.vllm`
  - Auto-detection: Custom `api_base` without openrouter triggers vLLM mode

**Search & Content:**
- Brave Search API - Web search and snippets
  - Use case: `web_search` tool in `nanobot/agent/tools/web.py:WebSearchTool`
  - SDK/Client: `httpx` async HTTP client
  - Auth: `BRAVE_API_KEY` environment variable
  - Endpoint: `https://api.search.brave.com/res/v1/web/search`
  - Auth header: `X-Subscription-Token`
  - Parameters: `q` (query), `count` (1-10 results, default 5)
  - Response: JSON with `web.results[]` array (title, url, description)

- Readability/HTML Content Extraction
  - Use case: `web_fetch` tool content extraction in `nanobot/agent/tools/web.py:WebFetchTool`
  - SDK/Client: `readability-lxml` library (`from readability import Document`)
  - Process: Extract article content and convert to markdown/text
  - Output: Markdown formatting with links and structure preserved
  - Max content: Configurable (default 50,000 chars), truncated if exceeded

## Data Storage

**Databases:**
- File-based only - No database server required
- Local filesystem storage at `~/.nanobot/`
  - Workspace: Skills, agent config, bootstrap files
  - Memory: Long-term and daily memory files (Markdown)
  - Data: Session files, cron job store
  - Media: Downloaded Telegram files

**File Storage:**
- Local filesystem only - No cloud storage integration
- Media directory: `~/.nanobot/media/` for Telegram downloads
- Skills directory: `~/.nanobot/workspace/skills/` for extensibility
- Session storage: `~/.nanobot/data/sessions/` (format: JSON per session)

**Caching:**
- In-memory: Python lists/dicts during runtime
- File-based job store: `~/.nanobot/data/cron_jobs.json` for cron scheduling
- LLM token usage cached: Per response in `LLMResponse.usage` dict
- No Redis, Memcached, or distributed caching

## Authentication & Identity

**Auth Provider:**
- Custom implementation (no OAuth/OIDC provider)
- Per-channel allowlisting in config:
  - Telegram: `allow_from` user IDs or usernames
  - WhatsApp: `allow_from` phone numbers
- Implementation: Message filtering at channel layer before agent processing

**Telegram Bot Authentication:**
- Auth type: Bot token (obtained from @BotFather)
- Token format: Stored in `config.json` under `channels.telegram.token`
- Configuration variable: `NANOBOT_CHANNELS__TELEGRAM__TOKEN`
- Library: `python-telegram-bot` handles bot authentication

**WhatsApp Authentication:**
- Auth type: WhatsApp Web QR code (via bridge)
- QR display: Terminal-rendered in bridge process
- Session persistence: Stored at `~/.nanobot/whatsapp-auth/`
- Library: `@whiskeysockets/baileys` (WhatsApp Web protocol)
- Bridge auth flow:
  1. Bridge generates QR code
  2. User scans with phone
  3. Session saved locally
  4. Subsequent restarts auto-authenticate

## Monitoring & Observability

**Error Tracking:**
- Not detected - No external error tracking service (Sentry, Rollbar, etc.)
- Local logging: `loguru` structured logging to console and files

**Logs:**
- Framework: `loguru` for async-safe structured logging
- Output: Console output by default
- Log locations: Configurable via `loguru` config
- Levels: DEBUG, INFO, WARNING, ERROR
- Usage: Every component logs via `from loguru import logger`
- Examples:
  - LLM provider calls: `nanobot/providers/litellm_provider.py`
  - Channel connections: `nanobot/channels/telegram.py`, `whatsapp.py`
  - Message bus events: `nanobot/bus/queue.py`
  - Tool execution: `nanobot/agent/tools/*.py`

## CI/CD & Deployment

**Hosting:**
- Not pre-configured - Self-hosted deployment required
- Target platforms: Linux (Docker), macOS, Windows
- Gateway server: Runs on port 18790 by default
- WhatsApp bridge: Node.js process on port 3001

**CI Pipeline:**
- Not detected - No GitHub Actions, GitLab CI, or other CI configured
- Build system: Hatchling (Python) + TypeScript compiler (bridge)
- Manual commands: `pip install -e .` for development

## Environment Configuration

**Required env vars:**

**LLM Provider (pick one):**
- `ANTHROPIC_API_KEY` - For Anthropic Claude (default model)
- `OPENROUTER_API_KEY` - For OpenRouter multi-provider access
- `OPENAI_API_KEY` - For OpenAI GPT models
- `GEMINI_API_KEY` - For Google Gemini
- `ZHIPUAI_API_KEY` - For Zhipu/Z.ai Chinese models

**Telegram Channel:**
- `NANOBOT_CHANNELS__TELEGRAM__TOKEN` - Bot token from @BotFather
- `NANOBOT_CHANNELS__TELEGRAM__ENABLED` - Set to "true" to enable

**WhatsApp Channel:**
- `NANOBOT_CHANNELS__WHATSAPP__ENABLED` - Set to "true" to enable
- `NANOBOT_CHANNELS__WHATSAPP__BRIDGE_URL` - WebSocket URL (default `ws://localhost:3001`)

**Web Search:**
- `BRAVE_API_KEY` - For `web_search` tool functionality (optional)

**LLM Model Selection:**
- `NANOBOT_AGENTS__DEFAULTS__MODEL` - Model identifier (default `anthropic/claude-opus-4-5`)

**Gateway Configuration:**
- `NANOBOT_GATEWAY__HOST` - Server host (default `0.0.0.0`)
- `NANOBOT_GATEWAY__PORT` - Server port (default `18790`)

**Workspace:**
- `NANOBOT_AGENTS__DEFAULTS__WORKSPACE` - Path to workspace directory (default `~/.nanobot/workspace`)

**Secrets location:**
- Configuration file: `~/.nanobot/config.json` (user-owned, not version-controlled)
- Environment variables: Loaded via Pydantic-Settings with `NANOBOT_` prefix
- Bridge auth: `~/.nanobot/whatsapp-auth/` (session files only)
- Sensitive data: Never stored in `.planning/` or committed to git

## Webhooks & Callbacks

**Incoming:**
- Telegram: Long-polling (no webhook) via `python-telegram-bot` Application
  - Message handler subscribed to TEXT, PHOTO, VOICE, AUDIO, DOCUMENT types
  - Filters exclude commands (`filters.TEXT & ~filters.COMMAND`)
  - Location: `nanobot/channels/telegram.py:TelegramChannel._on_message()`

- WhatsApp: WebSocket connection from bridge
  - Message type: `"message"` JSON objects
  - Content structure: `{type, sender, content, id, timestamp, isGroup}`
  - Handler: `nanobot/channels/whatsapp.py:WhatsAppChannel._handle_bridge_message()`

- CLI: Interactive message input via stdin
  - No webhook, command-line driven

**Outgoing:**
- Telegram: Async send via `Application.bot.send_message()`
  - Conversion: Markdown to Telegram HTML format
  - Location: `nanobot/channels/telegram.py:TelegramChannel.send()`

- WhatsApp: WebSocket send to bridge
  - Message format: `{type: "send", to: phone_jid, text: content}`
  - Protocol: JSON serialized over WebSocket
  - Location: `nanobot/channels/whatsapp.py:WhatsAppChannel.send()`

- Subagent system: Internal message bus routing
  - Type: System messages via `MessageBus.publish()`
  - Format: `OutboundMessage` objects with channel/chat_id targeting
  - Location: `nanobot/bus/queue.py`

## Message Flow & Integration Points

**Inbound Message Flow:**
1. Channel receives message (Telegram, WhatsApp, or CLI)
2. Message forwarded to `MessageBus` via `_handle_message()` call
3. `MessageBus` queues on inbound queue
4. `AgentLoop` consumes from bus, builds context
5. LLM provider (via LiteLLM) called with tools available
6. Tool execution in loop (max 20 iterations)
7. Response sent back through bus to channel

**Tool Execution:**
- `web_search` → Brave Search API → JSON results
- `web_fetch` → httpx HTTP GET → Readability extraction → Markdown output
- `exec` → Local shell command execution
- `message` → Internal message to other channels/users
- `spawn` → Background subagent with limited tool access
- `read_file`, `write_file`, `edit_file`, `list_dir` → Filesystem operations

**LLM Provider Chain:**
- Configuration: Priority order - OpenRouter > Anthropic > OpenAI > Gemini > Zhipu > vLLM
- Model selection: `NANOBOT_AGENTS__DEFAULTS__MODEL` env var or config
- LiteLLM auto-prefixing: Handles model identifier normalization per provider
- Tool calling: OpenAI format tool definitions, LiteLLM normalizes responses

---

*Integration audit: 2026-02-02*
