# Codebase Structure

**Analysis Date:** 2026-02-02

## Directory Layout

```
nanobot/
├── nanobot/                   # Main Python package
│   ├── __main__.py            # Entry point for python -m nanobot
│   ├── __init__.py            # Package initialization
│   ├── agent/                 # Core agent processing
│   │   ├── loop.py            # AgentLoop - main processing engine
│   │   ├── context.py         # ContextBuilder - system prompt assembly
│   │   ├── skills.py          # SkillsLoader - skill/capability management
│   │   ├── memory.py          # MemoryStore - long-term memory
│   │   ├── subagent.py        # SubagentManager - background task execution
│   │   └── tools/             # Tool implementations
│   │       ├── base.py        # Tool abstract base class
│   │       ├── registry.py    # ToolRegistry - tool registration/execution
│   │       ├── filesystem.py  # File operations (read, write, edit, list)
│   │       ├── shell.py       # Shell execution (exec tool)
│   │       ├── web.py         # Web tools (search, fetch)
│   │       ├── message.py     # Message sending tool
│   │       └── spawn.py       # Subagent spawning tool
│   ├── bus/                   # Message bus for async communication
│   │   ├── queue.py           # MessageBus - pub/sub queue system
│   │   └── events.py          # Message event types (InboundMessage, OutboundMessage)
│   ├── channels/              # Chat platform integrations
│   │   ├── base.py            # BaseChannel abstract interface
│   │   ├── manager.py         # ChannelManager - channel coordination
│   │   ├── telegram.py        # Telegram channel implementation
│   │   └── whatsapp.py        # WhatsApp channel implementation
│   ├── session/               # Session/conversation management
│   │   └── manager.py         # SessionManager - session persistence
│   ├── config/                # Configuration management
│   │   ├── loader.py          # Config file loading
│   │   └── schema.py          # Config schema and validation
│   ├── providers/             # LLM provider integrations
│   │   ├── base.py            # LLMProvider abstract base class
│   │   └── litellm_provider.py # LiteLLM provider (OpenRouter, Anthropic, etc.)
│   ├── cron/                  # Scheduled task execution
│   │   ├── service.py         # CronService - job scheduling
│   │   └── types.py           # Cron job types
│   ├── heartbeat/             # Periodic agent invocation
│   │   └── service.py         # HeartbeatService - scheduled prompts
│   ├── cli/                   # Command-line interface
│   │   └── commands.py        # CLI commands (agent, gateway, onboard)
│   ├── skills/                # Built-in skills directory
│   │   ├── github/            # GitHub integration skill
│   │   ├── skill-creator/     # Skill creation helper
│   │   ├── summarize/         # Document summarization
│   │   ├── tmux/              # Tmux terminal multiplexer
│   │   └── weather/           # Weather information skill
│   └── utils/                 # Utility functions
│       └── helpers.py         # Path helpers, filename safety
├── workspace/                 # User workspace (default location)
│   ├── memory/                # Long-term memory storage
│   │   └── MEMORY.md          # Persistent memory file
│   ├── AGENTS.md              # Agent instructions template
│   ├── SOUL.md                # Agent personality/values
│   ├── USER.md                # User preferences/info
│   ├── TOOLS.md               # Tool descriptions
│   └── IDENTITY.md            # Identity/custom instructions
├── bridge/                    # TypeScript WhatsApp bridge
│   └── src/                   # Bridge source code (Node.js/whatsapp-web.js)
├── case/                      # Case studies/examples
├── pyproject.toml             # Python project metadata
├── CLAUDE.md                  # Development guide (this repo)
├── README.md                  # Main documentation
└── LICENSE                    # License file
```

## Directory Purposes

**nanobot/**
- Purpose: Main Python package containing all application code
- Contains: Agent core, channels, tools, config, providers
- Key files: `__main__.py` (entry point), `__init__.py` (package metadata)

**nanobot/agent/**
- Purpose: Core agent processing and decision making
- Contains: Message loop, context assembly, tool execution, subagent management
- Key files: `loop.py` (main processing), `context.py` (prompt building)

**nanobot/agent/tools/**
- Purpose: Executable capabilities agent can invoke
- Contains: File ops, shell, web, messaging, subagent spawning
- Key files: `base.py` (Tool interface), `registry.py` (tool orchestration)

**nanobot/bus/**
- Purpose: Async message queue decoupling channels from agent
- Contains: Inbound/outbound queues, pub/sub dispatcher
- Key files: `queue.py` (MessageBus), `events.py` (message types)

**nanobot/channels/**
- Purpose: Chat platform integrations (Telegram, WhatsApp, CLI)
- Contains: Base interface, channel implementations, manager
- Key files: `base.py` (interface), `telegram.py`, `whatsapp.py` (implementations)

**nanobot/session/**
- Purpose: Persist conversation history across messages
- Contains: Session storage, JSONL-based persistence
- Key files: `manager.py` (SessionManager class)

**nanobot/config/**
- Purpose: Load and manage application configuration
- Contains: Config file loading, schema validation
- Key files: `loader.py` (loading logic), `schema.py` (config structure)

**nanobot/providers/**
- Purpose: Unified interface to LLM providers
- Contains: Base interface, LiteLLM implementation
- Key files: `base.py` (interface), `litellm_provider.py` (implementation)

**nanobot/cron/** & **nanobot/heartbeat/**
- Purpose: Scheduled task execution and periodic agent invocation
- Contains: Job scheduling, heartbeat polling
- Key files: `cron/service.py`, `heartbeat/service.py`

**nanobot/cli/**
- Purpose: Command-line interface entry points
- Contains: Agent, gateway, onboard commands
- Key files: `commands.py` (all CLI commands)

**nanobot/skills/**
- Purpose: Built-in skill extensions (optional, lazy-loaded)
- Contains: Markdown-based skill definitions with YAML frontmatter
- Key files: Each skill has `SKILL.md` with instructions

**workspace/**
- Purpose: Default user workspace containing personalization files
- Contains: Bootstrap templates, memory, custom skills
- Key files: `AGENTS.md`, `SOUL.md`, `USER.md`, `memory/MEMORY.md`

## Key File Locations

**Entry Points:**
- `nanobot/__main__.py`: Python module entry point (python -m nanobot)
- `nanobot/cli/commands.py`: CLI command definitions (agent, gateway, onboard)

**Configuration:**
- `~/.nanobot/config.json`: Runtime config (API keys, model settings, channel config)
- `nanobot/config/schema.py`: Config schema validation
- `nanobot/config/loader.py`: Config file loading logic

**Core Logic:**
- `nanobot/agent/loop.py`: AgentLoop class (main processing engine)
- `nanobot/bus/queue.py`: MessageBus class (async message routing)
- `nanobot/session/manager.py`: SessionManager class (conversation persistence)

**Testing:**
- Not yet created (tests/ directory mentioned as "not yet created" in CLAUDE.md)

## Naming Conventions

**Files:**
- Service/manager classes: `{service_name}_service.py` or `{manager_name}_manager.py` (e.g., `cron_service.py`)
- Data classes/models: `{model_name}.py` or in `{domain}/types.py` (e.g., `cron/types.py`)
- Implementations: `{name}_impl.py` or `{provider_name}.py` (e.g., `litellm_provider.py`)
- Tools: Tool name matches property name (e.g., `ReadFileTool` in `filesystem.py`, invoked as `read_file`)

**Directories:**
- Agent subsystems: `agent/{subsystem}/` (e.g., `agent/tools/`)
- Channel implementations: `channels/` with provider-specific files
- Supporting systems: Noun-based names (`bus`, `config`, `session`, `cron`)

**Classes:**
- Abstract bases: `Base{Name}` (e.g., `BaseChannel`, `Tool`)
- Concrete implementations: `{Name}` or `{Provider}{Name}` (e.g., `TelegramChannel`, `LiteLLMProvider`)
- Managers/Services: `{Name}Manager` or `{Name}Service` (e.g., `SessionManager`, `CronService`)

**Functions/Methods:**
- Async operations: `async def {operation}()` (e.g., `async def run()`)
- Private/internal: Leading underscore (e.g., `_process_message()`, `_handle_message()`)
- Properties: No prefix, used with `@property` decorator
- Tools: Tool names use snake_case, class names use PascalCase (e.g., `read_file` → `ReadFileTool`)

## Where to Add New Code

**New Tool:**
1. Create class extending `Tool` in `nanobot/agent/tools/{domain}.py` (or new file)
2. Implement: `name`, `description`, `parameters` (JSON Schema), `async execute()`
3. Register in `AgentLoop._register_default_tools()` via `self.tools.register(NewTool())`
4. Example: `ReadFileTool` in `filesystem.py`, registered at line 69 of `loop.py`

**New Channel/Platform:**
1. Create class extending `BaseChannel` in `nanobot/channels/{platform}.py`
2. Implement: `start()` (long-running listener), `stop()`, `send(OutboundMessage)`, call `_handle_message()` for incoming
3. Register in `ChannelManager._init_channels()` with config check and try/except
4. Example: `TelegramChannel` in `telegram.py`, registered at line 36-44 of `manager.py`

**New Command:**
1. Add command function to `nanobot/cli/commands.py` with `@app.command()` decorator
2. Use typer.Option/Argument for parameters
3. Example: `agent()` at line 277, `gateway()` at line 155

**New Built-in Skill:**
1. Create `nanobot/skills/{skill-name}/SKILL.md`
2. Add YAML frontmatter with name, description, metadata
3. Include instructions for agent in Markdown body
4. Auto-discovered by SkillsLoader, loaded on-demand via read_file tool

**New Service:**
1. Create `nanobot/{service_name}/{service_name}_service.py`
2. Initialize from gateway command or CLI
3. Integrate with MessageBus for async communication
4. Example: `CronService` initialized in `gateway()` command at line 224

**Utilities:**
- Shared helpers: `nanobot/utils/helpers.py`
- Path utilities, filename safety, workspace path resolution
- Example: `ensure_dir()`, `safe_filename()` used throughout codebase

## Special Directories

**~/.nanobot/:**
- Purpose: User data directory (config, sessions, cron jobs)
- Generated: Yes (created by onboard command)
- Committed: No

**~/.nanobot/sessions/:**
- Purpose: Conversation history storage (JSONL format)
- Generated: Yes (created on first message per channel:chat_id)
- Committed: No

**~/.nanobot/data/**
- Purpose: Persistent data (cron jobs, heartbeat state)
- Generated: Yes (created by services)
- Committed: No

**workspace/**
- Purpose: Development workspace with templates and skills
- Generated: Partially (templates created by onboard)
- Committed: Yes (included in repo)

**bridge/**
- Purpose: TypeScript WhatsApp WebSocket bridge (separate from core)
- Generated: Built from source on first gateway start
- Committed: Yes (source code)

---

*Structure analysis: 2026-02-02*
