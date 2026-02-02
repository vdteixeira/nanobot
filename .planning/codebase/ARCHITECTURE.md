# Architecture

**Analysis Date:** 2026-02-02

## Pattern Overview

**Overall:** Message-driven event bus architecture with decoupled channels, core agent processing, and pluggable tools.

**Key Characteristics:**
- Async-first design using Python asyncio
- Publisher-subscriber pattern via MessageBus for channel-agent decoupling
- Tool-based capability system with JSON Schema definitions
- Session-persistent conversation state
- Subagent system for background task execution
- Skills-based knowledge extension via Markdown files

## Layers

**Message Channel Layer:**
- Purpose: Handle integration with external chat platforms (Telegram, WhatsApp, CLI)
- Location: `nanobot/channels/`
- Contains: BaseChannel interface, channel implementations (TelegramChannel, WhatsAppChannel), ChannelManager
- Depends on: MessageBus (for pub/sub), Config
- Used by: Gateway command for multi-channel support

**Message Bus Layer:**
- Purpose: Async message queue decoupling channels from agent core
- Location: `nanobot/bus/`
- Contains: MessageBus (inbound/outbound queues), InboundMessage/OutboundMessage event types
- Depends on: asyncio
- Used by: All other layers for message routing

**Agent Core Layer:**
- Purpose: Main processing engine orchestrating LLM calls, tool execution, and conversation flow
- Location: `nanobot/agent/loop.py` (AgentLoop class)
- Contains: Message processing loop (max 20 iterations), tool call handling, session management
- Depends on: MessageBus, LLMProvider, ToolRegistry, SessionManager, ContextBuilder, SubagentManager
- Used by: CLI commands and gateway entry points

**Context Assembly Layer:**
- Purpose: Build system prompts and message lists for LLM input
- Location: `nanobot/agent/context.py` (ContextBuilder class)
- Contains: Bootstrap file loading (AGENTS.md, SOUL.md, USER.md, TOOLS.md, IDENTITY.md), memory context, skills loading
- Depends on: MemoryStore, SkillsLoader
- Used by: AgentLoop for prompt building

**Tool System Layer:**
- Purpose: Capabilities that agent can invoke for file/shell/web/messaging operations
- Location: `nanobot/agent/tools/`
- Contains: Tool base class, ToolRegistry, implementations (read_file, write_file, edit_file, list_dir, exec, web_search, web_fetch, message, spawn)
- Depends on: JSON Schema definitions via parameters property
- Used by: AgentLoop for tool execution and LLM tool definitions

**Session Management Layer:**
- Purpose: Persist conversation history across messages
- Location: `nanobot/session/manager.py` (SessionManager, Session classes)
- Contains: JSONL-based session storage, conversation history tracking
- Depends on: Filesystem for persistence, loguru for logging
- Used by: AgentLoop to maintain context across messages

**Skills Extension Layer:**
- Purpose: Markdown-based knowledge extensions and capability documentation
- Location: `nanobot/agent/skills.py` (SkillsLoader class), `nanobot/skills/` (built-in skills)
- Contains: Always-loaded skills (full content in system prompt), on-demand skills (summary + lazy loading)
- Depends on: YAML frontmatter parsing, Markdown file reading
- Used by: ContextBuilder for system prompt assembly

**Subagent Execution Layer:**
- Purpose: Background task execution with isolated context
- Location: `nanobot/agent/subagent.py` (SubagentManager class)
- Contains: Task spawning, isolated tool registry (no message/spawn tools), result announcement via system messages
- Depends on: LLMProvider, ToolRegistry, MessageBus
- Used by: AgentLoop via spawn tool for background operations

**LLM Provider Layer:**
- Purpose: Unified interface to multiple LLM providers
- Location: `nanobot/providers/`
- Contains: LLMProvider base class, LiteLLMProvider implementation (supports OpenRouter, Anthropic, OpenAI, Gemini)
- Depends on: litellm library for provider abstraction
- Used by: AgentLoop and SubagentManager for chat completions

**Memory System Layer:**
- Purpose: Persistent long-term memory across sessions
- Location: `nanobot/agent/memory.py` (MemoryStore class)
- Contains: MEMORY.md file-based storage, memory context inclusion
- Depends on: Workspace filesystem structure
- Used by: ContextBuilder for memory context assembly

**Configuration Layer:**
- Purpose: Load and manage application configuration
- Location: `nanobot/config/`
- Contains: ConfigLoader, schema validation, API key management
- Depends on: JSON config file at ~/.nanobot/config.json
- Used by: CLI commands and gateway initialization

**Cron & Heartbeat Layers:**
- Purpose: Scheduled task execution and periodic agent invocation
- Location: `nanobot/cron/`, `nanobot/heartbeat/`
- Contains: CronService (job scheduling), HeartbeatService (periodic prompts)
- Depends on: MessageBus for result delivery
- Used by: Gateway command for scheduled operations

## Data Flow

**User Message Flow:**

1. User sends message via channel (Telegram, WhatsApp, CLI)
2. Channel invokes `_handle_message()` → validates permissions → publishes InboundMessage to bus
3. AgentLoop consumes InboundMessage from bus.inbound queue
4. SessionManager retrieves or creates session for channel:chat_id
5. ContextBuilder assembles system prompt + conversation history + current message
6. AgentLoop calls LLMProvider.chat() with messages + tool definitions
7. LLM returns response with optional tool calls
8. For each tool call: ToolRegistry.execute() → invokes tool → adds result to message list
9. Loop continues until: LLM returns no tool calls OR max_iterations reached
10. Final response saved to session → OutboundMessage published to bus.outbound
11. ChannelManager dispatches OutboundMessage via channel.send()
12. Response delivered to user

**Subagent Flow (Background Tasks):**

1. AgentLoop executes spawn tool with task description
2. SpawnTool calls SubagentManager.spawn()
3. SubagentManager creates asyncio task and returns immediately
4. Background task: builds isolated tool registry (no message/spawn), calls LLM in loop
5. On completion: publishes InboundMessage with channel="system" to bus
6. AgentLoop processes system message → routes back to original channel:chat_id
7. User receives notification of task completion

**State Management:**

- **Session State:** InMemory cache + JSONL persistence (channel:chat_id → messages list)
- **Memory State:** MEMORY.md file in workspace
- **Skill State:** Read-only from filesystem (workspace/skills/ or built-in)
- **Config State:** JSON file at ~/.nanobot/config.json, loaded at startup

## Key Abstractions

**BaseChannel:**
- Purpose: Common interface for chat platforms
- Examples: `nanobot/channels/telegram.py`, `nanobot/channels/whatsapp.py`
- Pattern: Subclasses implement start(), stop(), send(), override _handle_message() for platform-specific logic

**Tool:**
- Purpose: Executable agent capabilities
- Examples: `nanobot/agent/tools/filesystem.py` (ReadFileTool), `nanobot/agent/tools/shell.py` (ExecTool)
- Pattern: Abstract base with name, description, parameters (JSON Schema), execute()**kwargs

**InboundMessage/OutboundMessage:**
- Purpose: Type-safe message envelopes with channel routing
- Properties: channel, chat_id, content, media, metadata
- Pattern: Dataclass with session_key property for session lookup

**Session:**
- Purpose: Conversation state container
- Properties: key (channel:chat_id), messages list, created_at, updated_at, metadata
- Pattern: JSONL serialization with metadata header, LLM-format history conversion

## Entry Points

**CLI Agent Command:**
- Location: `nanobot/cli/commands.py:agent()`
- Triggers: `nanobot agent -m "message"` or interactive mode
- Responsibilities: Load config, create isolated AgentLoop, process message directly via process_direct()

**Gateway Command:**
- Location: `nanobot/cli/commands.py:gateway()`
- Triggers: `nanobot gateway --port 18790`
- Responsibilities: Initialize all components (MessageBus, AgentLoop, Channels, CronService, HeartbeatService), run async event loop

**Onboard Command:**
- Location: `nanobot/cli/commands.py:onboard()`
- Triggers: `nanobot onboard`
- Responsibilities: Create config, workspace, bootstrap template files

## Error Handling

**Strategy:** Try-catch with logging, error messages returned to user via OutboundMessage

**Patterns:**
- `AgentLoop._process_message()`: Catch exceptions, send error response to user
- Tool execution: Individual tools catch exceptions, return error strings as results
- Channel initialization: Log warnings, continue without channel if import fails
- Session loading: Return None on parse failure, create new session
- API communication: LiteLLM handles retries; exceptions propagate up

## Cross-Cutting Concerns

**Logging:** Loguru with module-level logger for structured logging across all layers

**Validation:**
- InboundMessage validation in BaseChannel._handle_message() (permission checks)
- Tool parameter validation via JSON Schema in ToolRegistry
- API key validation in gateway startup

**Authentication:**
- Channel-level whitelist via BaseChannel.is_allowed() (allow_from config list)
- No per-user authentication in core (delegated to channels)

---

*Architecture analysis: 2026-02-02*
