# Architecture Patterns: Composio Integration

**Domain:** LLM agent tool system integration
**Researched:** 2026-02-02
**Confidence:** MEDIUM (based on training data and nanobot codebase analysis)

## Recommended Architecture

### Integration Pattern: Wrapper with Confirmation Layer

**Decision: Wrap Composio tools as nanobot Tool instances**

Composio tools should be wrapped as nanobot `Tool` subclasses rather than passed directly to the LLM. This provides:

1. **Consistent interface** - All tools follow nanobot's `Tool` base class
2. **Confirmation flow control** - Wrapper can intercept write operations
3. **Error handling** - Unified error handling across all tools
4. **Future flexibility** - Easy to add middleware, logging, rate limiting

```
Nanobot Tool System (Existing)
    ├── Tool base class (name, description, parameters, execute)
    ├── ToolRegistry (register, execute, get_definitions)
    └── Native tools (filesystem, shell, web, message, spawn)

Composio Integration Layer (New)
    ├── ComposioClient (SDK wrapper, auth state manager)
    ├── ComposioToolFactory (discovers and wraps Composio actions)
    ├── ComposioTool (wrapper extending Tool base class)
    │   ├── Wraps single Composio action
    │   ├── Translates parameters to Composio format
    │   ├── Implements confirmation flow for write ops
    │   └── Returns results in nanobot format
    └── ComposioAuthTool (OAuth flow management)
```

### Component Boundaries

| Component | Responsibility | Changes Required | Communicates With |
|-----------|---------------|------------------|-------------------|
| **AgentLoop** | Register Composio tools at init | Add `_register_composio_tools()` method | ComposioToolFactory, ToolRegistry |
| **ToolRegistry** | No changes needed | None - existing API sufficient | ComposioTool instances |
| **ComposioClient** (new) | SDK wrapper, entity management, auth state | New module: `nanobot/agent/tools/composio/client.py` | Composio SDK, config system |
| **ComposioToolFactory** (new) | Tool discovery and wrapping | New module: `nanobot/agent/tools/composio/factory.py` | ComposioClient, ComposioTool |
| **ComposioTool** (new) | Individual tool wrapper | New module: `nanobot/agent/tools/composio/tool.py` | Tool base class, ComposioClient, MessageBus |
| **ComposioAuthTool** (new) | OAuth connection management | New module: `nanobot/agent/tools/composio/auth.py` | Tool base class, ComposioClient |
| **Config system** | Store Composio API key, entity ID | Add fields to `~/.nanobot/config.json` | ComposioClient |

### Data Flow

#### 1. Tool Registration Flow (Startup)

```
AgentLoop.__init__()
    → _register_composio_tools()
    → ComposioClient(api_key, entity_id)
    → ComposioToolFactory.create_tools(client, apps=["gmail", "slack", "trello", "googlecalendar"])
    → For each app:
        → client.get_actions_for_app(app)
        → Filter actions (read vs write)
        → Create ComposioTool wrapper for each action
        → Return list[ComposioTool]
    → Registry.register(tool) for each tool
```

#### 2. Tool Execution Flow (Read Operation)

```
LLM requests: gmail_get_message(message_id="...")
    → AgentLoop receives tool call
    → ToolRegistry.execute("gmail_get_message", params)
    → ComposioTool.execute(**params)
        → Translate params to Composio format
        → ComposioClient.execute_action(action_id, entity_id, params)
        → Composio SDK executes API call
        → Return formatted result
    → Result added to conversation
```

#### 3. Tool Execution Flow (Write Operation with Confirmation)

```
LLM requests: gmail_send_message(to="...", subject="...", body="...")
    → AgentLoop receives tool call
    → ToolRegistry.execute("gmail_send_message", params)
    → ComposioTool.execute(**params)
        → Check if action requires confirmation (self.requires_confirmation)
        → Format preview message
        → Use MessageTool to send preview to user
        → Return "CONFIRMATION_REQUESTED" status with preview_id
    → Result added to conversation
    → LLM sees confirmation request, waits for user response

User replies: "yes" / "ok" / "confirm"
    → AgentLoop processes user message
    → LLM calls: confirm_composio_action(preview_id="...")
    → ComposioTool retrieves stored params from preview_id
    → ComposioClient.execute_action(action_id, entity_id, params)
    → Return actual result
```

#### 4. OAuth Connection Flow

```
User: "connect my Gmail account"
    → LLM calls: composio_connect(app="gmail")
    → ComposioAuthTool.execute(app="gmail")
    → ComposioClient.initiate_connection(app, entity_id)
    → Composio returns OAuth URL
    → Send URL to user via MessageTool
    → User completes OAuth in browser
    → Composio webhook notifies (future: webhook handler)
    → OR: User can check status with composio_check_connection(app="gmail")
```

### Authentication Architecture

**Entity-Based Authentication Model**

Composio uses "entities" to represent users. For nanobot (personal use), we use a single entity per user.

```
Config (~/.nanobot/config.json)
├── composio_api_key: "zai_..."
└── composio_entity_id: "user_{telegram_id}" or "user_default"

Entity State (Managed by Composio)
├── Connected Apps
│   ├── gmail → OAuth tokens, refresh tokens
│   ├── slack → OAuth tokens, refresh tokens
│   ├── trello → API keys
│   └── googlecalendar → OAuth tokens, refresh tokens
└── Token Management (handled by Composio SDK)
    ├── Auto-refresh on expiry
    ├── Rate limiting
    └── Retry logic
```

**Where auth state lives:**
- **Composio cloud** - OAuth tokens, refresh tokens, API keys
- **Nanobot config** - Composio API key, entity ID (just identifiers)
- **ComposioClient** - In-memory SDK client instance (stateless)

### Confirmation System Architecture

**Stateful Confirmation Flow**

Since tool execution is stateless, confirmations require storing pending actions.

```
Pending Actions Store
├── Location: ~/.nanobot/data/composio_pending.json
├── Structure:
│   {
│     "preview_12345": {
│       "action": "gmail_send_message",
│       "params": {"to": "...", "subject": "...", "body": "..."},
│       "entity_id": "user_default",
│       "timestamp": "2026-02-02T10:30:00Z",
│       "expires_at": "2026-02-02T10:40:00Z"
│     }
│   }
└── Cleanup: Auto-delete after 10 minutes or on confirmation

Write Actions Classification
├── Read-only (execute immediately):
│   ├── gmail_get_*
│   ├── slack_get_*
│   ├── trello_get_*
│   └── googlecalendar_get_*
├── Write (require confirmation):
│   ├── gmail_send_*, gmail_create_*, gmail_update_*, gmail_delete_*
│   ├── slack_send_*, slack_create_*, slack_update_*, slack_delete_*
│   ├── trello_create_*, trello_update_*, trello_delete_*, trello_move_*
│   └── googlecalendar_create_*, googlecalendar_update_*, googlecalendar_delete_*
└── Classification: Action name pattern matching (contains "send", "create", "update", "delete", "move")
```

**Alternative: Simpler Inline Confirmation**

Instead of preview IDs, use LLM's natural language understanding:

```
1. Tool returns: "Preview: Would send email to alice@example.com with subject 'Meeting tomorrow'. Reply 'confirm' to proceed."
2. User replies: "confirm" (or "yes", "ok", "do it")
3. LLM sees confirmation in next message, calls tool again with original params
4. Tool detects second call within time window, executes
```

This is simpler but less robust (relies on LLM maintaining state).

### Build Order and Dependencies

**Phase 1: Foundation (No external dependencies)**
1. Create `nanobot/agent/tools/composio/` directory structure
2. Implement `ComposioClient` wrapper (thin layer over SDK)
3. Add config fields for `composio_api_key`, `composio_entity_id`
4. Add `composio-core` to dependencies

**Phase 2: Tool Wrapping (Depends on Phase 1)**
5. Implement `ComposioTool` base wrapper extending `Tool`
6. Implement action classification (read vs write)
7. Implement `ComposioToolFactory` for dynamic tool creation
8. Add unit tests for tool wrapping

**Phase 3: Core Integration (Depends on Phase 2)**
9. Add `_register_composio_tools()` to `AgentLoop`
10. Implement OAuth connection tool (`ComposioAuthTool`)
11. Test end-to-end with Gmail read operations
12. Test OAuth flow with Telegram

**Phase 4: Confirmation Flow (Depends on Phase 3)**
13. Implement pending actions store (JSON file)
14. Implement confirmation flow for write operations
15. Add confirmation tool or pattern
16. Test end-to-end with Gmail send

**Phase 5: Additional Apps (Parallel after Phase 4)**
17. Enable and test Slack integration
18. Enable and test Trello integration
19. Enable and test Google Calendar integration
20. Documentation and examples

**Critical Path:** 1→2→5→6→9→13→14
**Parallel Tracks:** OAuth (10) can be developed alongside confirmation (13-15)

## Patterns to Follow

### Pattern 1: SDK Client as Singleton

**What:** Single `ComposioClient` instance shared across all tools

**When:** At `AgentLoop` initialization

**Example:**
```python
class ComposioClient:
    _instance = None

    def __init__(self, api_key: str, entity_id: str):
        from composio import Composio
        self.client = Composio(api_key=api_key)
        self.entity_id = entity_id
        self.entity = self.client.get_entity(entity_id)

    @classmethod
    def get_instance(cls, api_key: str, entity_id: str):
        if cls._instance is None:
            cls._instance = cls(api_key, entity_id)
        return cls._instance
```

### Pattern 2: Tool Definition Translation

**What:** Convert Composio action schema to OpenAI tool format

**When:** Tool factory creates wrapper instances

**Example:**
```python
class ComposioToolFactory:
    @staticmethod
    def create_tool(client: ComposioClient, action: ComposioAction) -> ComposioTool:
        # Composio action has: name, description, parameters, metadata
        # Need to map to: Tool.name, Tool.description, Tool.parameters

        requires_confirmation = any(
            keyword in action.name.lower()
            for keyword in ["send", "create", "update", "delete", "move"]
        )

        return ComposioTool(
            client=client,
            action=action,
            requires_confirmation=requires_confirmation
        )
```

### Pattern 3: Async Wrapper for Sync SDK

**What:** Composio SDK might be sync, but nanobot is async

**When:** Tool execution

**Example:**
```python
class ComposioTool(Tool):
    async def execute(self, **kwargs) -> str:
        import asyncio

        # Run sync Composio call in executor
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None,
            self._execute_sync,
            kwargs
        )
        return result

    def _execute_sync(self, params: dict) -> str:
        # Sync call to Composio SDK
        response = self.client.execute_action(
            action=self.action.name,
            entity_id=self.client.entity_id,
            params=params
        )
        return self._format_response(response)
```

### Pattern 4: Progressive Tool Loading

**What:** Load tools on-demand instead of all at once

**When:** First access or explicitly requested

**Why:** Reduces startup time, allows selective app enabling

**Example:**
```python
class ComposioToolFactory:
    def __init__(self, client: ComposioClient):
        self.client = client
        self._loaded_apps = set()
        self._tools_cache = {}

    def load_app_tools(self, app_name: str, registry: ToolRegistry):
        if app_name in self._loaded_apps:
            return

        actions = self.client.get_actions_for_app(app_name)
        for action in actions:
            tool = self.create_tool(self.client, action)
            registry.register(tool)
            self._tools_cache[tool.name] = tool

        self._loaded_apps.add(app_name)
```

## Anti-Patterns to Avoid

### Anti-Pattern 1: Direct SDK Calls in Loop

**What:** Calling Composio SDK directly in `AgentLoop` instead of through tools

**Why bad:** Breaks abstraction, makes testing difficult, bypasses confirmation flow

**Instead:** Always go through `ToolRegistry` and `ComposioTool` wrappers

### Anti-Pattern 2: Storing OAuth Tokens Locally

**What:** Saving OAuth tokens in nanobot's config or database

**Why bad:** Security risk, duplicates Composio's token management, breaks refresh logic

**Instead:** Let Composio manage all tokens, only store entity ID

### Anti-Pattern 3: Synchronous Blocking Calls

**What:** Using sync Composio SDK calls directly in async methods

**Why bad:** Blocks event loop, degrades performance, can cause timeouts

**Instead:** Use `run_in_executor` or async wrapper

### Anti-Pattern 4: Hard-Coded Action Names

**What:** Manually listing all Composio actions in code

**Why bad:** Brittle, breaks when Composio adds/changes actions, high maintenance

**Instead:** Dynamically discover actions from SDK at runtime

### Anti-Pattern 5: Confirmation State in Memory

**What:** Storing pending confirmations in class attributes or module variables

**Why bad:** Lost on restart, doesn't work with multiple workers, race conditions

**Instead:** Use persistent storage (JSON file, SQLite) with TTL

## Scalability Considerations

| Concern | At 1 User | At 10 Users | At 1000 Users |
|---------|-----------|-------------|---------------|
| **Entity management** | Single entity ID in config | One entity per user, ID = telegram_id | Same, Composio handles scale |
| **Tool registration** | All tools loaded at startup | Progressive loading per user's connected apps | Lazy loading, cache tool definitions |
| **Confirmation storage** | JSON file with 10 min TTL | Same, indexed by user ID | Move to SQLite or Redis |
| **OAuth tokens** | Managed by Composio cloud | Same | Same - Composio scales this |
| **Rate limiting** | Composio handles per-app | Same | Need to add per-user quotas |
| **Cost** | ~$0.01/day for API calls | ~$0.10/day | Need usage analytics and limits |

**V1 (Personal Use) Focus:**
- Single user, single entity
- JSON file for confirmations
- All apps loaded at startup
- No custom rate limiting (trust Composio)

**Future Multi-User Considerations:**
- Entity ID per user: `f"telegram_{chat_id}"`
- Per-user tool registry or filtering
- Database for confirmation state
- Usage tracking and quotas

## Integration with Existing Nanobot Components

### MessageBus Integration

**Confirmation messages must go through MessageBus:**

```python
class ComposioTool(Tool):
    def __init__(self, client, action, requires_confirmation, bus: MessageBus):
        self.bus = bus
        # ...

    async def execute(self, **kwargs) -> str:
        if self.requires_confirmation:
            preview = self._format_preview(kwargs)

            # Send preview via MessageBus (not MessageTool to avoid recursion)
            await self.bus.publish_outbound(OutboundMessage(
                channel=self._current_channel,
                chat_id=self._current_chat_id,
                content=f"⚠️ Confirmation required:\n{preview}\n\nReply 'confirm' to proceed."
            ))

            return "CONFIRMATION_PENDING"
```

**Challenge:** How does tool know current channel/chat_id?

**Solution:** Same pattern as `MessageTool.set_context()`:

```python
class ComposioTool(Tool):
    def set_context(self, channel: str, chat_id: str):
        self._current_channel = channel
        self._current_chat_id = chat_id
```

Called in `AgentLoop._process_message()` before tool execution.

### Session System Integration

**Confirmations should be session-aware:**

```python
# Store pending action with session key
pending_action = {
    "session_key": f"{channel}:{chat_id}",
    "action": action_name,
    "params": params,
    # ...
}
```

This ensures confirmations only work for the user who initiated them.

### Skills System Integration

**Composio tools could be documented as a skill:**

```yaml
---
name: composio-tools
description: External tool integrations (Gmail, Slack, Trello, Calendar)
mode: always-loaded
---

# Composio Tools

You have access to external tools via Composio:

## Gmail
- Read: `gmail_get_message`, `gmail_search_messages`
- Write: `gmail_send_message` (requires confirmation)

## Slack
- Read: `slack_get_messages`, `slack_list_channels`
- Write: `slack_send_message` (requires confirmation)

## Trello
- Read: `trello_get_board`, `trello_get_cards`
- Write: `trello_create_card`, `trello_move_card` (require confirmation)

## Google Calendar
- Read: `calendar_get_events`
- Write: `calendar_create_event`, `calendar_update_event` (require confirmation)

**All write operations require user confirmation before execution.**
```

This documents available tools for the LLM without polluting `TOOLS.md`.

### Subagent System Integration

**Subagents should NOT have access to Composio write tools:**

```python
class SubagentManager:
    def _get_restricted_tools(self, registry: ToolRegistry) -> list[Tool]:
        tools = []
        for tool in registry._tools.values():
            # Exclude message, spawn, and Composio write tools
            if tool.name in ["message", "spawn"]:
                continue
            if isinstance(tool, ComposioTool) and tool.requires_confirmation:
                continue
            tools.append(tool)
        return tools
```

This prevents subagents from triggering confirmation flows.

## Sources

**Sources used for this architecture research:**

**HIGH confidence:**
- Nanobot codebase analysis - direct examination of existing tool system, AgentLoop, ToolRegistry
- Python async/await patterns - standard library documentation
- Tool registration patterns - observed in `loop.py` and tool implementations

**MEDIUM confidence:**
- Composio SDK architecture - based on training data (pre-January 2025)
- Entity-based authentication model - standard pattern for multi-tenant SaaS tools
- OAuth flow patterns - industry standard practices

**LOW confidence (needs verification during implementation):**
- Exact Composio SDK API methods - may have changed post-training
- Action schema format - need to verify actual structure from SDK
- Webhook support - unclear if Composio supports webhooks for connection status

**Gaps requiring verification:**
- Composio Python SDK exact API for getting actions, executing actions
- Whether SDK is sync or async
- Exact action naming conventions (get vs retrieve, send vs create)
- Rate limiting behavior and error responses
- Cost structure per API call

**Recommendation:** Start with Phase 1 (client wrapper) to validate assumptions against real SDK before proceeding with full integration.
