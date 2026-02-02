# Technology Stack: Composio Integration

**Project:** nanobot Composio Integration
**Researched:** 2026-02-02
**Overall Confidence:** LOW to MEDIUM (based on training data, not verified with current official docs)

## Recommended Stack

### Core Integration Package

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| composio-core | >=0.3.0 | Core SDK for Composio integration | Main package for accessing Composio tools and actions | LOW - Version needs verification |
| composio-langchain | >=0.3.0 (optional) | LangChain integration helpers | Provides pre-built adapters if using LangChain patterns | LOW - May not be needed for custom integration |

**Installation:**
```bash
pip install composio-core
```

**Rationale:** `composio-core` is the main SDK package. Additional packages like `composio-langchain`, `composio-openai`, etc. are framework-specific wrappers that may not be necessary for a custom async implementation.

**IMPORTANT CAVEAT:** The package name and version information is based on training data from early 2025. The actual current package name, version, and API may have changed. This needs verification with:
- Official PyPI: https://pypi.org/project/composio-core/
- Official docs: https://docs.composio.dev/
- GitHub repo: https://github.com/ComposioHQ/composio

### Supporting Libraries

| Library | Version | Purpose | When to Use | Confidence |
|---------|---------|---------|-------------|------------|
| httpx | >=0.25.0 (already in deps) | Async HTTP client | Already used by nanobot, may be used by Composio SDK | HIGH |
| pydantic | >=2.0.0 (already in deps) | Data validation | Tool parameter validation and response parsing | HIGH |

## Integration Architecture

### 1. SDK Initialization

**Async Context Pattern:**
```python
from composio import Composio

# Initialize client (likely async-compatible or sync with async wrappers)
composio_client = Composio(api_key="your-api-key")

# Or with entity management
composio_client = Composio(
    api_key="your-api-key",
    entity_id="user-specific-id"  # For per-user OAuth
)
```

**Confidence:** LOW - API surface may have changed. The initialization pattern may differ.

**Integration Point in nanobot:**
- Initialize in `AgentLoop.__init__()` similar to other tools
- Store client instance as `self.composio_client`
- Pass to Composio tool wrapper

### 2. Tool Definition Retrieval

**Expected Pattern:**
```python
# Get available tools/actions for specific apps
gmail_tools = composio_client.get_actions(apps=["gmail"])
trello_tools = composio_client.get_actions(apps=["trello"])
slack_tools = composio_client.get_actions(apps=["slack"])
calendar_tools = composio_client.get_actions(apps=["googlecalendar"])

# Convert to OpenAI function calling format
tools_schema = composio_client.get_tools_schema(
    apps=["gmail", "trello", "slack", "googlecalendar"]
)
```

**Confidence:** LOW - Method names are based on training data and may be different.

**Integration Point in nanobot:**
- Create a `ComposioToolWrapper` that extends `Tool` base class
- In `to_schema()`, fetch and return Composio tool definitions
- Cache tool definitions to avoid repeated API calls
- Register individual Composio actions as separate tools, or create a unified tool

### 3. Tool Execution Pattern

**Expected Async Execution:**
```python
# Execute a Composio action
result = await composio_client.execute_action(
    action="GMAIL_SEND_EMAIL",
    params={
        "to": "recipient@example.com",
        "subject": "Test",
        "body": "Hello from nanobot"
    },
    entity_id="user-specific-id"  # For OAuth context
)
```

**Confidence:** LOW - Async support and method signatures need verification.

**Key Questions to Verify:**
1. Does Composio SDK natively support async/await?
2. If not, do we need to wrap sync calls with `asyncio.to_thread()`?
3. What's the actual method name for execution?

**Integration Point in nanobot:**
```python
class ComposioTool(Tool):
    def __init__(self, composio_client, action_name: str, entity_id: str):
        self.client = composio_client
        self.action_name = action_name
        self.entity_id = entity_id

    @property
    def name(self) -> str:
        return self.action_name

    @property
    def description(self) -> str:
        # Fetch from Composio metadata
        return self.client.get_action_description(self.action_name)

    @property
    def parameters(self) -> dict:
        # Convert Composio schema to JSON Schema
        return self.client.get_action_schema(self.action_name)

    async def execute(self, **kwargs) -> str:
        # Execute the Composio action
        if hasattr(self.client, 'execute_action_async'):
            result = await self.client.execute_action_async(
                action=self.action_name,
                params=kwargs,
                entity_id=self.entity_id
            )
        else:
            # Fallback: run sync in thread pool
            import asyncio
            result = await asyncio.to_thread(
                self.client.execute_action,
                action=self.action_name,
                params=kwargs,
                entity_id=self.entity_id
            )

        return str(result)
```

### 4. Authentication Flow

**OAuth Management:**

Composio handles OAuth flows centrally. Expected pattern:

1. **User Connection Setup (One-time):**
   ```python
   # Generate OAuth URL for user
   auth_url = composio_client.get_auth_url(
       app="gmail",
       entity_id="user-123",
       redirect_url="http://yourapp.com/callback"
   )
   # User visits URL, completes OAuth
   # Composio stores tokens
   ```

2. **Entity-Based Execution:**
   ```python
   # All tool executions use entity_id to retrieve stored OAuth tokens
   result = await composio_client.execute_action(
       action="GMAIL_SEND_EMAIL",
       params={...},
       entity_id="user-123"  # Composio retrieves OAuth tokens for this user
   )
   ```

**Confidence:** MEDIUM - This pattern is consistent with Composio's architecture, but details may vary.

**Integration Considerations for nanobot:**
- Map nanobot session keys to Composio entity IDs
- Store entity ID mapping in session metadata
- Provide `/connect` command to initiate OAuth flows
- Handle OAuth callbacks (may require webhook endpoint)

**Authentication Architecture:**
```
User initiates connection
    → nanobot generates unique entity_id (e.g., f"{channel}:{chat_id}")
    → Request OAuth URL from Composio
    → Send URL to user via message tool
    → User completes OAuth flow
    → Composio stores tokens linked to entity_id
    → Future tool calls use entity_id to authenticate
```

### 5. Async Compatibility Assessment

**Critical Uncertainty:** The Composio SDK's async support is UNKNOWN from training data.

**Scenarios:**

| Scenario | Implementation | Performance Impact |
|----------|---------------|-------------------|
| **Native async support** | Use SDK directly with await | Optimal - no blocking |
| **Sync only** | Wrap with `asyncio.to_thread()` | Acceptable - runs in thread pool |
| **Mixed support** | Use async methods where available, wrap others | Good - selective optimization |

**Recommended Discovery Process:**
1. Install SDK and inspect API surface
2. Check for async method variants (e.g., `execute_action` vs `execute_action_async`)
3. Test with simple action to verify behavior
4. If sync only, benchmark with `asyncio.to_thread()` wrapper

### 6. Error Handling

**Expected Error Types:**
- Authentication errors (expired tokens, missing OAuth)
- Rate limiting
- Invalid parameters
- External service errors (Gmail API down, etc.)

**Recommended Pattern:**
```python
async def execute(self, **kwargs) -> str:
    try:
        result = await self.client.execute_action(...)
        return self._format_success(result)
    except ComposioAuthError as e:
        return f"Authentication required. Please reconnect the app: {e}"
    except ComposioRateLimitError as e:
        return f"Rate limit exceeded. Please try again later: {e}"
    except Exception as e:
        logger.error(f"Composio action failed: {e}")
        return f"Action failed: {str(e)}"
```

**Confidence:** MEDIUM - Error handling patterns are likely similar to other API SDKs.

## Implementation Phases

### Phase 1: Core Integration (Spike/POC)
**Goal:** Validate async compatibility and basic execution

1. Install `composio-core`
2. Create minimal test script
3. Test initialization and authentication
4. Execute single action (e.g., Gmail list messages)
5. Document actual API surface

**Success Criteria:**
- SDK initializes successfully
- Can retrieve tool definitions
- Can execute at least one action
- Understand async support level

### Phase 2: Tool Wrapper Implementation
**Goal:** Integrate with nanobot's tool system

1. Create `ComposioTool` class extending `Tool`
2. Implement dynamic tool registration
3. Map entity IDs to session keys
4. Handle tool execution with proper error handling

**Success Criteria:**
- Tools appear in LLM tool definitions
- Agent can invoke Composio actions
- Errors are handled gracefully

### Phase 3: Authentication Flow
**Goal:** Enable users to connect their accounts

1. Create OAuth URL generation
2. Implement connection command
3. Store entity ID mappings
4. Handle token refresh (if needed)

**Success Criteria:**
- Users can connect accounts via chat
- Tokens persist across sessions
- Multiple users can have separate connections

### Phase 4: Production Hardening
**Goal:** Make it reliable and maintainable

1. Add comprehensive error handling
2. Implement rate limiting awareness
3. Add logging and monitoring
4. Document usage patterns
5. Create skill files for common workflows

## Alternatives Considered

| Category | Recommended | Alternative | Why Not |
|----------|-------------|-------------|---------|
| Integration approach | Composio SDK | Direct API integration with Gmail/Trello/etc | Composio abstracts OAuth and provides unified interface |
| Package | composio-core | composio-langchain | Don't need LangChain-specific wrappers for custom tool system |
| Authentication | Composio OAuth management | Self-managed OAuth | Composio handles token storage and refresh |

## Open Questions & Validation Needed

**CRITICAL - Must verify before implementation:**

1. **Package Information**
   - [ ] Current package name on PyPI
   - [ ] Latest stable version
   - [ ] Required dependencies
   - [ ] Python version compatibility (3.11+)

2. **Async Support**
   - [ ] Does SDK natively support async/await?
   - [ ] Are there async method variants?
   - [ ] What's the performance of sync wrappers?

3. **API Surface**
   - [ ] Actual initialization method and parameters
   - [ ] Method names for getting tools and executing actions
   - [ ] Tool schema format and compatibility with OpenAI function calling
   - [ ] Entity management API

4. **Authentication**
   - [ ] OAuth URL generation method
   - [ ] Callback handling requirements
   - [ ] Entity ID to token mapping details
   - [ ] Token refresh behavior

5. **Rate Limiting**
   - [ ] How does Composio handle rate limits?
   - [ ] Are there client-side controls?
   - [ ] What error types are raised?

6. **Tool Definitions**
   - [ ] How many actions per app (Gmail, Trello, Slack, Calendar)?
   - [ ] Can we filter/select specific actions?
   - [ ] Schema format and conversion needs

## Verification Sources

**Required before implementation:**

1. **Official Documentation:** https://docs.composio.dev/
   - Installation guide
   - Python SDK reference
   - Authentication flows
   - Async usage examples

2. **PyPI Package Page:** https://pypi.org/project/composio-core/
   - Current version
   - Dependencies
   - Changelog

3. **GitHub Repository:** https://github.com/ComposioHQ/composio
   - Source code inspection
   - Examples directory
   - Issue tracker for known problems
   - Recent commits for API changes

4. **Community Resources:**
   - Discord/Slack for integration questions
   - Example projects using Composio with async Python

## Confidence Summary

| Area | Confidence | Reason |
|------|-----------|--------|
| Package existence | MEDIUM | Training data confirms composio-core exists |
| Current version | LOW | Training data from Jan 2025, likely outdated |
| Async support | LOW | Not documented in training data |
| API methods | LOW | Method names are inferred, not confirmed |
| Authentication flow | MEDIUM | Pattern is consistent with OAuth best practices |
| Integration feasibility | HIGH | Architecture is compatible with nanobot's design |

## Next Steps

1. **Immediate:** Access official documentation to validate all LOW confidence items
2. **Before coding:** Run Phase 1 POC to confirm async compatibility
3. **During implementation:** Follow nanobot's existing patterns (Tool base class, async execution)
4. **Testing:** Start with single app (Gmail) before adding others

## Notes

- This research is based on training data from January 2025
- API surface, package versions, and best practices may have changed
- ALL technical details should be verified with current official documentation
- The integration architecture is designed to be flexible and adapt to actual API
- Focus on spike/POC first to validate assumptions before full implementation
