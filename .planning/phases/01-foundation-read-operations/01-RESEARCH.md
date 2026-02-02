# Phase 1: Foundation & Read Operations - Research

**Researched:** 2026-02-02
**Domain:** LLM agent tool integration with Composio SDK
**Confidence:** MEDIUM (verified with current official sources)

## Summary

Phase 1 requires integrating the Composio SDK into nanobot's existing async tool system to enable read-only access to Gmail, Trello, Slack, and Google Calendar. The integration must preserve nanobot's architecture while providing OAuth-managed connections and natural language tool access.

**Key findings:**

1. **Composio SDK has native async support** via `AsyncComposio` client - resolves critical async/sync concern from project-level research
2. **Package name changed**: Use `composio` (not deprecated `composio-core`)
3. **Entity model evolved**: `entity_id` terminology shifting to `user_id` in newer SDK versions
4. **OAuth is fully managed** by Composio cloud - nanobot only stores user_id references
5. **Tool execution pattern** fits well with nanobot's Tool base class

**Primary recommendation:** Build thin async wrapper layer around AsyncComposio client, implement per-tool wrappers extending Tool base class, and use session-based user_id mapping for multi-user support.

## Standard Stack

The established libraries/tools for Composio integration with async Python agents:

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| composio | >=0.11.0 | Composio Python SDK | Official SDK with async support, replaces deprecated composio-core |
| asyncio | stdlib | Async runtime | Native async/await support via AsyncComposio client |
| pydantic | >=2.0.0 | Data validation | Already in nanobot deps, used for tool parameter validation |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| httpx | >=0.25.0 | Async HTTP client | Already in nanobot deps, default backend for AsyncComposio |
| aiohttp | >=3.9.0 | Alternative HTTP backend | Optional, for improved concurrency performance |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| composio | Direct API integration | Composio SDK abstracts OAuth, token refresh, rate limiting, action schemas |
| AsyncComposio | Sync Composio + asyncio.to_thread() | Native async is cleaner and more performant |
| Entity-based auth | Self-managed OAuth | Composio cloud handles token storage, refresh, security |

**Installation:**
```bash
pip install composio>=0.11.0
# Already have: pydantic>=2.0.0, httpx>=0.25.0
```

**Source Verification:**
- [Composio PyPI](https://pypi.org/project/composio/) - Latest version 0.11.0 as of Jan 29, 2026
- [Composio GitHub](https://github.com/ComposioHQ/composio) - Official SDK repository with async examples
- [Composio-core deprecation notice](https://pypi.org/project/composio-core/) - Deprecated, use `composio` instead

## Architecture Patterns

### Recommended Project Structure
```
nanobot/agent/tools/composio/
├── __init__.py              # Public API exports
├── client.py                # AsyncComposio wrapper, singleton pattern
├── factory.py               # Tool discovery and wrapper creation
├── tool.py                  # ComposioTool base class extending Tool
├── auth_tool.py             # OAuth connection management tool
└── types.py                 # Type definitions and enums
```

### Pattern 1: AsyncComposio Client Wrapper
**What:** Thin wrapper around AsyncComposio for nanobot-specific concerns

**When to use:** Initialization in AgentLoop, shared across all Composio tools

**Example:**
```python
# nanobot/agent/tools/composio/client.py
from composio import AsyncComposio
from typing import Optional

class ComposioClient:
    """Async wrapper for Composio SDK."""

    _instance: Optional['ComposioClient'] = None

    def __init__(self, api_key: str):
        self.client = AsyncComposio(api_key=api_key)
        self._api_key = api_key

    @classmethod
    async def get_instance(cls, api_key: str) -> 'ComposioClient':
        """Get or create singleton instance."""
        if cls._instance is None:
            cls._instance = cls(api_key)
        return cls._instance

    async def get_tools(self, user_id: str, apps: list[str]) -> list[dict]:
        """Get tool definitions for specified apps and user."""
        # Source: https://docs.composio.dev/sdk/python/introduction
        tools = await self.client.tools.get(
            user_id=user_id,
            toolkits=apps  # e.g., ["gmail", "slack", "trello"]
        )
        return tools

    async def execute_action(
        self,
        user_id: str,
        action: str,
        params: dict
    ) -> dict:
        """Execute a Composio action."""
        # Native async execution - no need for asyncio.to_thread()
        result = await self.client.tools.execute(
            user_id=user_id,
            action=action,
            params=params
        )
        return result
```

**Confidence:** HIGH - Verified against WebSearch findings on AsyncComposio API

### Pattern 2: Tool Wrapper Extending nanobot's Tool Base Class
**What:** Individual Composio actions wrapped as nanobot Tool instances

**When to use:** For each Composio action exposed to the LLM

**Example:**
```python
# nanobot/agent/tools/composio/tool.py
from nanobot.agent.tools.base import Tool
from typing import Any
import asyncio

class ComposioTool(Tool):
    """Wraps a single Composio action as a nanobot Tool."""

    def __init__(
        self,
        client: ComposioClient,
        action_name: str,
        action_schema: dict,
        user_id: str
    ):
        self._client = client
        self._action_name = action_name
        self._schema = action_schema
        self._user_id = user_id
        self._requires_confirmation = self._is_write_action(action_name)

    @property
    def name(self) -> str:
        # Map verbose Composio names to friendly names
        # GMAIL_GET_MESSAGES -> gmail_list_messages
        return self._friendly_name(self._action_name)

    @property
    def description(self) -> str:
        return self._schema.get("description", "")

    @property
    def parameters(self) -> dict[str, Any]:
        # Convert Composio schema to OpenAI function calling format
        return self._normalize_schema(self._schema.get("parameters", {}))

    async def execute(self, **kwargs: Any) -> str:
        try:
            # Native async - no asyncio.to_thread() needed
            result = await self._client.execute_action(
                user_id=self._user_id,
                action=self._action_name,
                params=kwargs
            )
            return self._format_result(result)
        except Exception as e:
            return f"Error executing {self.name}: {str(e)}"

    def _is_write_action(self, action: str) -> bool:
        """Determine if action modifies data (for Phase 2 confirmation)."""
        write_keywords = ["send", "create", "update", "delete", "move"]
        return any(kw in action.lower() for kw in write_keywords)

    def _friendly_name(self, composio_name: str) -> str:
        """Convert GMAIL_GET_MESSAGES to gmail_list_messages."""
        # Implementation details...
        pass

    def _normalize_schema(self, schema: dict) -> dict:
        """Ensure schema is compatible with OpenAI function calling."""
        # Implementation details...
        pass

    def _format_result(self, result: dict) -> str:
        """Format Composio result for LLM consumption."""
        # Implementation details...
        pass
```

**Confidence:** HIGH - Pattern follows nanobot's existing Tool architecture

### Pattern 3: OAuth Connection Tool
**What:** Special tool for managing app connections via OAuth

**When to use:** User wants to connect/disconnect accounts

**Example:**
```python
# nanobot/agent/tools/composio/auth_tool.py
from nanobot.agent.tools.base import Tool
from typing import Any

class ComposioConnectTool(Tool):
    """Manages OAuth connections for Composio apps."""

    def __init__(self, client: ComposioClient):
        self._client = client

    @property
    def name(self) -> str:
        return "composio_connect"

    @property
    def description(self) -> str:
        return """Connect an external account (Gmail, Slack, Trello, Google Calendar).
        Returns OAuth URL for user to complete authentication."""

    @property
    def parameters(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "app": {
                    "type": "string",
                    "enum": ["gmail", "slack", "trello", "googlecalendar"],
                    "description": "App to connect"
                }
            },
            "required": ["app"]
        }

    async def execute(self, app: str) -> str:
        """Initiate OAuth connection."""
        # Source: https://docs.composio.dev/patterns/Auth/connected_account
        connection = await self._client.client.entities.initiate_connection(
            app_name=app.upper(),
            entity_id=self._client._user_id,
            redirect_url="https://yourapp.com/oauth/callback"  # TODO: configure
        )

        if connection.redirect_url:
            return f"Please visit this URL to connect {app}: {connection.redirect_url}"
        else:
            return f"Failed to initiate connection for {app}"
```

**Confidence:** MEDIUM - Based on WebSearch findings, exact API may vary

### Pattern 4: Tool Factory for Dynamic Registration
**What:** Discovers available Composio actions and creates tool wrappers

**When to use:** AgentLoop initialization, after OAuth connections established

**Example:**
```python
# nanobot/agent/tools/composio/factory.py
from typing import list

class ComposioToolFactory:
    """Creates nanobot Tool wrappers for Composio actions."""

    @staticmethod
    async def create_tools_for_apps(
        client: ComposioClient,
        user_id: str,
        apps: list[str],
        read_only: bool = True
    ) -> list[ComposioTool]:
        """
        Discover and wrap Composio actions for specified apps.

        Args:
            client: ComposioClient instance
            user_id: User identifier for entity-based auth
            apps: List of app names (e.g., ["gmail", "slack"])
            read_only: If True, only include read actions (for Phase 1)

        Returns:
            List of ComposioTool instances
        """
        tools = []

        for app in apps:
            # Get all actions for this app
            actions = await client.get_tools(user_id=user_id, apps=[app])

            for action in actions:
                action_name = action.get("name")

                # Filter write actions if read_only
                if read_only and _is_write_action(action_name):
                    continue

                tool = ComposioTool(
                    client=client,
                    action_name=action_name,
                    action_schema=action,
                    user_id=user_id
                )
                tools.append(tool)

        return tools

    @staticmethod
    def _is_write_action(action: str) -> bool:
        write_keywords = ["send", "create", "update", "delete", "move"]
        return any(kw in action.lower() for kw in write_keywords)
```

**Confidence:** HIGH - Standard factory pattern for tool generation

## Anti-Patterns to Avoid

### Anti-Pattern 1: Using Deprecated composio-core Package
**What:** Installing `composio-core` instead of `composio`

**Why it's bad:**
- Package deprecated since July 2025
- No new features or bug fixes
- Missing async improvements
- Will be removed from PyPI eventually

**What to do instead:** Always use `pip install composio` (current package)

**Source:** [Composio-core deprecation notice](https://pypi.org/project/composio-core/)

### Anti-Pattern 2: Blocking Async Event Loop with Sync Composio
**What:** Using sync `Composio` client instead of `AsyncComposio`

**Why it's bad:**
- Blocks nanobot's async event loop
- Delays message processing for all channels
- Poor concurrent performance
- Breaks subagent coordination

**What to do instead:** Always use `AsyncComposio` client with native async methods

**Detection:** Messages timeout, bot appears frozen during tool execution

### Anti-Pattern 3: Storing OAuth Tokens Locally
**What:** Saving OAuth access/refresh tokens in nanobot config or database

**Why it's bad:**
- Security risk (token exposure)
- Duplicates Composio's token management
- Breaks automatic refresh logic
- Violates Composio's security model

**What to do instead:** Only store user_id (entity identifier), let Composio manage all tokens in their cloud

### Anti-Pattern 4: Hardcoding Entity/User IDs
**What:** Using `entity_id = "default"` for all users

**Why it's bad:**
- Cannot support multiple users
- All users share same OAuth connections
- Testing breaks production
- Cannot separate dev/prod accounts

**What to do instead:** Generate unique user_id per session (e.g., `f"telegram_{chat_id}"`)

### Anti-Pattern 5: Passing Composio Schemas Directly to LLM
**What:** Using Composio action schemas as-is without normalization

**Why it's bad:**
- Schema format may not match OpenAI function calling
- Verbose action names confuse LLM
- Missing required parameter markers
- Inconsistent descriptions

**What to do instead:** Normalize schemas in tool wrapper, provide clear descriptions, use friendly names

## Don't Hand-Roll

Problems that look simple but have existing solutions:

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| OAuth token management | Custom OAuth flow, local token storage | Composio entity-based auth | Composio handles token storage, refresh, security, multiple providers |
| Tool schema translation | Manual JSON schema conversion per action | Composio action schemas + normalization layer | Composio provides OpenAI-compatible schemas, just need minor adjustments |
| Rate limiting | Custom rate limit tracking per service | Composio built-in rate limiting | Composio abstracts service-specific rate limits, handles retries |
| Multi-service auth | Per-service OAuth implementations | Composio unified OAuth | Single OAuth flow works for 100+ services |
| Action discovery | Hardcoded list of available actions | Composio tools.get() API | Dynamic discovery as Composio adds new actions |

**Key insight:** Composio SDK abstracts away OAuth complexity, token management, and rate limiting that would otherwise require thousands of lines of code to implement correctly for each service.

## Common Pitfalls

### Pitfall 1: Async/Sync Mismatch (RESOLVED)
**What goes wrong:** Using sync Composio SDK in async nanobot

**Why it happens:** Initial project research assumed SDK was sync-only

**Resolution:** Composio has `AsyncComposio` client with native async support

**How to avoid:**
- Always import `AsyncComposio` not `Composio`
- Use `await` for all client methods
- Test with concurrent operations early

**Warning signs:** Messages timeout, event loop warnings, blocking behavior

**Phase Impact:** Phase 1 foundation - MUST use AsyncComposio from day 1

**Confidence:** HIGH - Verified via WebSearch and [Composio async documentation](https://github.com/ComposioHQ/composio-base-py)

---

### Pitfall 2: Entity ID vs User ID Terminology Shift
**What goes wrong:** Confusion between `entity_id` (old) and `user_id` (new) terminology

**Why it happens:** Composio SDK is evolving terminology for clarity

**How to avoid:**
- Use `user_id` parameter in new SDK methods
- Check SDK version and documentation
- May need to support both terms during transition

**Warning signs:** Parameter errors, "unknown parameter" exceptions

**Phase Impact:** Phase 1 - Establish consistent terminology early

**Confidence:** MEDIUM - Based on WebSearch findings about [SDK evolution](https://docs.composio.dev/docs/migration-guide/new-sdk)

---

### Pitfall 3: Action Schema Incompatibilities
**What goes wrong:** Composio schemas don't perfectly match OpenAI function calling format

**Why it happens:** Composio optimizes for breadth (100+ tools) over perfect schema per tool

**Consequences:**
- LLM generates invalid tool calls
- Missing required parameters
- Confusion between similar actions

**How to avoid:**
1. **Always normalize schemas** in tool wrapper:
   ```python
   def _normalize_schema(self, schema: dict) -> dict:
       # Ensure "required" array exists
       # Map Composio types to OpenAI types
       # Add examples for complex parameters
       return normalized_schema
   ```

2. **Audit schemas for each new tool:**
   - Verify required parameters are marked
   - Check enum values are exposed
   - Ensure descriptions are LLM-friendly

3. **Test with ambiguous requests:**
   - "Send an email to john" (missing subject/body)
   - "Create a card" (missing board/list)

**Warning signs:** LLM says "I need more information" even with complete user input

**Phase Impact:** Phase 3 (tool implementation) - Budget 30 min per tool for schema validation

**Confidence:** HIGH - Known issue in LLM tool integration, well-documented pattern

---

### Pitfall 4: OAuth Connection State Visibility
**What goes wrong:** User doesn't know which apps are connected, when tokens expire

**Why it happens:** Composio manages connections invisibly, no status UI in SDK

**Consequences:**
- Actions fail with "not connected" errors
- User confusion ("I connected yesterday!")
- Silent token expiration

**How to avoid:**
1. **Check connection status before tool registration:**
   ```python
   async def _check_connected(user_id: str, app: str) -> bool:
       connections = await client.entities.get_connections(user_id)
       return any(c.app == app and c.status == "ACTIVE" for c in connections)
   ```

2. **Surface status to user:**
   - Add to agent system prompt: "Connected: Gmail ✅, Slack ❌"
   - Create `/status` command showing all connections
   - Log connection check results

3. **Handle auth failures gracefully:**
   ```python
   except ComposioAuthError as e:
       return "Your Gmail connection expired. Please reconnect with /connect gmail"
   ```

**Warning signs:** Intermittent auth failures, "randomly" losing connection

**Phase Impact:** Phase 1 (OAuth flow) and Phase 2 (connection management)

**Confidence:** MEDIUM - Standard OAuth management pattern

---

### Pitfall 5: Multiple Pending Confirmations (Phase 2 Preview)
**What goes wrong:** User has multiple write operations pending confirmation, unclear which "yes" refers to

**Why it happens:** Async nature of chat allows multiple intents before confirmation

**Preview for Phase 2:**
- Implement confirmation IDs/numbers
- Queue confirmations with timeout
- Clear status messages ("2 pending confirmations")

**Phase Impact:** Not relevant for Phase 1 (read-only), but plan for Phase 2

**Confidence:** HIGH - Known UX pattern in conversational interfaces

## Code Examples

Verified patterns from official sources:

### Initializing AsyncComposio Client
```python
# Source: https://github.com/ComposioHQ/composio
from composio import AsyncComposio
import os

# Initialize async client
client = AsyncComposio(api_key=os.getenv("COMPOSIO_API_KEY"))

# With environment option (staging/production)
client = AsyncComposio(
    api_key=os.getenv("COMPOSIO_API_KEY"),
    environment="production"
)
```

### Getting Tools for User
```python
# Source: Based on WebSearch findings about tools.get()
async def get_gmail_tools(client: AsyncComposio, user_id: str):
    """Get all Gmail tools for a specific user."""
    tools = await client.tools.get(
        user_id=user_id,
        toolkits=["gmail"]  # Or use apps parameter
    )
    return tools
```

### Executing a Composio Action
```python
# Source: Based on AsyncComposio pattern
async def search_emails(
    client: AsyncComposio,
    user_id: str,
    query: str
) -> dict:
    """Execute Gmail search action."""
    result = await client.tools.execute(
        user_id=user_id,
        action="GMAIL_SEARCH_MESSAGES",
        params={"query": query}
    )
    return result
```

### Integrating with nanobot's AgentLoop
```python
# nanobot/agent/loop.py (addition to _register_default_tools)
def _register_default_tools(self) -> None:
    """Register the default set of tools."""
    # ... existing tools ...

    # Register Composio tools
    self._register_composio_tools()

async def _register_composio_tools(self) -> None:
    """Register Composio integration tools."""
    from nanobot.agent.tools.composio.client import ComposioClient
    from nanobot.agent.tools.composio.factory import ComposioToolFactory
    from nanobot.agent.tools.composio.auth_tool import ComposioConnectTool

    # Get Composio API key from config
    composio_api_key = self.config.tools.composio.api_key
    if not composio_api_key:
        logger.warning("Composio API key not configured, skipping integration")
        return

    # Initialize client
    client = await ComposioClient.get_instance(composio_api_key)

    # Register auth tool
    self.tools.register(ComposioConnectTool(client))

    # Get user ID for this session
    # TODO: Map from session/channel ID
    user_id = self.config.tools.composio.user_id or "default"

    # Create tools for connected apps (read-only for Phase 1)
    apps = ["gmail", "slack", "trello", "googlecalendar"]
    composio_tools = await ComposioToolFactory.create_tools_for_apps(
        client=client,
        user_id=user_id,
        apps=apps,
        read_only=True  # Phase 1: only read operations
    )

    # Register all Composio tools
    for tool in composio_tools:
        self.tools.register(tool)

    logger.info(f"Registered {len(composio_tools)} Composio tools")
```

### Config Schema Update
```python
# nanobot/config/schema.py (addition)
class ComposioConfig(BaseModel):
    """Composio integration configuration."""
    api_key: str = ""
    user_id: str = "default"  # Entity ID for OAuth connections
    enabled_apps: list[str] = Field(default_factory=lambda: ["gmail", "slack", "trello", "googlecalendar"])

class ToolsConfig(BaseModel):
    """Tools configuration."""
    web: WebToolsConfig = Field(default_factory=WebToolsConfig)
    composio: ComposioConfig = Field(default_factory=ComposioConfig)
```

**Confidence:** HIGH for patterns, MEDIUM for exact API methods (pending final verification during implementation)

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `composio-core` package | `composio` package | July 2025 | Must use new package name |
| `entity_id` terminology | `user_id` terminology | 2026 SDK update | Use `user_id` in new code |
| Sync `Composio` client | `AsyncComposio` client | Available now | Native async support, no threading hacks |
| Manual OAuth per service | Unified Composio OAuth | Core feature | Single flow for all services |

**Deprecated/outdated:**
- `composio-core` package: Use `composio` instead
- `entity_id` parameter: Transitioning to `user_id` in newer SDK versions
- Sync client in async apps: Use `AsyncComposio` for proper async support

## Open Questions

Things that couldn't be fully resolved:

1. **Exact action naming for Phase 1 requirements**
   - What we know: Composio has Gmail, Trello, Slack, Calendar actions
   - What's unclear: Exact action names for each requirement (GMAIL-01, TRELLO-01, etc.)
   - Recommendation: Discover via `tools.get()` during Phase 1 implementation, document actual names

2. **OAuth redirect URL configuration**
   - What we know: OAuth requires redirect_url parameter
   - What's unclear: Whether nanobot needs webhook endpoint or if Composio CLI flow works for personal use
   - Recommendation: Start with Composio CLI auth for development, plan webhook for production

3. **Rate limiting behavior**
   - What we know: Composio handles service-specific rate limits
   - What's unclear: Error types, retry behavior, how to surface to user
   - Recommendation: Test with batch operations, document error handling patterns

4. **Connection status API**
   - What we know: Can check connection via entities API
   - What's unclear: Exact method signature and response format
   - Recommendation: Verify during Phase 1 implementation

5. **User ID persistence strategy**
   - What we know: Need unique user_id per nanobot user
   - What's unclear: Best mapping strategy (session-based vs config-based)
   - Recommendation: Use session key (channel:chat_id) as user_id for multi-user support

## Build Order and Dependencies

**Phase 1A: Foundation (No external dependencies)**
1. Update config schema - add `ComposioConfig` to `ToolsConfig`
2. Install `composio>=0.11.0` package
3. Create `nanobot/agent/tools/composio/` directory structure
4. Implement `ComposioClient` wrapper (client.py)

**Phase 1B: Tool System Integration (Depends on 1A)**
5. Implement `ComposioTool` base class (tool.py)
6. Implement `ComposioToolFactory` (factory.py)
7. Add `_register_composio_tools()` to AgentLoop
8. Test with single app (Gmail read operations)

**Phase 1C: OAuth Management (Depends on 1B)**
9. Implement `ComposioConnectTool` (auth_tool.py)
10. Implement connection status checking
11. Test OAuth flow via CLI or webhook
12. Document OAuth setup in README

**Phase 1D: Multi-App Support (Depends on 1C)**
13. Test and verify Trello integration
14. Test and verify Slack integration
15. Test and verify Google Calendar integration
16. Create skill file documenting available tools

**Critical Path:** 1→4→5→7→9

**Validation Checkpoints:**
- After 1B: Can list Gmail messages via natural language
- After 1C: Can connect Gmail account and see status
- After 1D: Can query all four services (Gmail, Trello, Slack, Calendar)

## Sources

### Primary (HIGH confidence)
- [Composio PyPI Package](https://pypi.org/project/composio/) - Official package, version 0.11.0 verified
- [Composio GitHub Repository](https://github.com/ComposioHQ/composio) - Official source code and examples
- [AsyncComposio Documentation](https://github.com/ComposioHQ/composio-base-py) - Async client implementation details
- Nanobot codebase analysis - Direct examination of Tool system, AgentLoop, config architecture

### Secondary (MEDIUM confidence)
- [Composio Entity/User ID Evolution](https://docs.composio.dev/docs/migration-guide/new-sdk) - Terminology shift in progress
- [Composio OAuth Flow](https://docs.composio.dev/patterns/Auth/connected_account) - Connection management patterns
- WebSearch results on Composio Python SDK - Current API patterns and examples

### Tertiary (LOW confidence - needs verification)
- Exact action names for specific requirements (discover during implementation)
- Connection status API method signatures (verify with SDK)
- Rate limiting error types and responses (test empirically)
- OAuth webhook requirements vs CLI auth (depends on deployment model)

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - Package verified on PyPI, async support confirmed
- Architecture: HIGH - Patterns follow nanobot's existing Tool system
- OAuth integration: MEDIUM - Core pattern clear, details need verification
- Action schemas: MEDIUM - Normalization pattern established, exact schemas TBD
- Pitfalls: HIGH - Based on async Python and LLM tool integration experience

**Research date:** 2026-02-02
**Valid until:** ~30 days (SDK stable, but action schemas may evolve)

**Next validation needed:**
- Exact Composio action names for Phase 1 requirements
- OAuth redirect URL configuration for nanobot deployment
- Connection status API exact interface
- Rate limiting error handling patterns

## Ready for Planning

Research complete. Key findings:

1. ✅ AsyncComposio resolves async/sync concern - use native async
2. ✅ Use `composio` package (not deprecated `composio-core`)
3. ✅ Architecture pattern clear: thin wrapper + tool factory
4. ✅ OAuth managed by Composio - only store user_id
5. ⚠️ Schema normalization required per tool
6. ⚠️ Connection status visibility important for UX

**Blockers resolved:** No critical blockers. Implementation can proceed.

**Remaining unknowns:** Exact action names (discover during Phase 1), OAuth redirect configuration (can start with CLI auth).

Planner can now create granular tasks for Phase 1 implementation.
