# Domain Pitfalls: Composio Integration

**Domain:** LLM tool integration platform (Composio.dev)
**Researched:** 2026-02-02
**Confidence:** MEDIUM (based on SDK architecture patterns and async Python integration experience)

## Critical Pitfalls

Mistakes that cause rewrites or major issues.

### Pitfall 1: Synchronous SDK in Async Context

**What goes wrong:** Composio Python SDK is primarily synchronous, but nanobot uses `async/await` throughout (MessageBus, AgentLoop, all tools return async). Calling sync Composio methods in async context blocks the event loop, causing:
- Message processing delays (Telegram messages timeout)
- Concurrent tool execution failures
- Subagent coordination breaks
- Poor user experience (bot appears frozen)

**Why it happens:** Composio SDK was designed for traditional script/notebook usage, not async agent architectures. Documentation examples show sync usage.

**Consequences:**
- Complete rewrite of tool execution layer OR
- Event loop blocking affecting all channels simultaneously OR
- Complex threading/multiprocessing workarounds introducing race conditions

**Prevention:**
1. **Wrap ALL Composio calls in `asyncio.to_thread()` or executor**
   ```python
   # BAD - blocks event loop
   result = composio_client.execute_action(...)

   # GOOD - runs in thread pool
   result = await asyncio.to_thread(composio_client.execute_action, ...)
   ```

2. **Test with concurrent operations early:**
   - Send 3+ Telegram messages simultaneously
   - Verify none block while waiting for Composio responses
   - Monitor event loop lag metrics

3. **Consider creating async wrapper layer:**
   ```python
   class AsyncComposioClient:
       def __init__(self, sync_client):
           self._client = sync_client

       async def execute_action(self, **kwargs):
           return await asyncio.to_thread(
               self._client.execute_action, **kwargs
           )
   ```

**Detection:**
- Long response times (>2s) for simple operations
- Other tools/channels frozen during Composio calls
- `RuntimeWarning: coroutine was never awaited`
- Event loop lag spikes in monitoring

**Phase Impact:** Phase 1 (SDK integration) MUST address this. If discovered in Phase 2+, requires refactoring all Composio tool wrappers.

---

### Pitfall 2: OAuth State Management Confusion

**What goes wrong:** Composio manages OAuth tokens internally, but developers confuse:
- Connected Account ID vs Entity ID vs Integration ID
- When tokens are refreshed (automatic vs manual)
- Where tokens are stored (Composio cloud vs local)
- Multi-user scenarios (even for "single user" apps)

This leads to:
- Auth failures with cryptic "Account not connected" errors
- Token refresh loops
- Testing with one account, deploying with different account breaks
- Hardcoded entity IDs that stop working

**Why it happens:** Composio's architecture separates "entities" (users), "connected accounts" (OAuth sessions), and "integrations" (app configs). Documentation focuses on happy path, not state transitions.

**Consequences:**
- User must re-authenticate repeatedly
- Production bot stops working after token expires
- Cannot switch between personal/work accounts
- Emergency fixes require understanding Composio internals

**Prevention:**

1. **Use entity ID from config, NEVER hardcode:**
   ```python
   # BAD
   entity_id = "default"

   # GOOD
   entity_id = config.get("composio_entity_id") or f"nanobot_{user_id}"
   ```

2. **Check connection status before EVERY action:**
   ```python
   async def execute_gmail_action(entity_id, action, params):
       # Verify connection still valid
       connection = await get_connected_account(entity_id, "gmail")
       if not connection or connection.status != "ACTIVE":
           raise AuthenticationError("Gmail not connected. Use /connect gmail")

       # Now execute
       result = await asyncio.to_thread(
           composio.execute_action, entity_id, action, params
       )
   ```

3. **Implement graceful auth failure recovery:**
   - Catch `ComposioAuthError` specifically
   - Send user-friendly message: "Your Gmail connection expired. Use /connect gmail to reconnect"
   - Don't retry automatically (wastes API calls)

4. **Store entity->account mapping locally:**
   ```python
   # ~/.nanobot/data/composio_accounts.json
   {
       "default_entity": "nanobot_user123",
       "connections": {
           "gmail": {"account_id": "acc_xyz", "connected_at": "2026-02-02T10:00:00Z"},
           "trello": {"account_id": "acc_abc", "connected_at": "2026-02-01T15:30:00Z"}
       }
   }
   ```

**Detection:**
- Users report "randomly" losing connection
- Auth works in development, fails in production
- Error messages mention "entity" or "account" without context
- Cannot reproduce auth issues locally

**Phase Impact:** Phase 1 must establish entity ID strategy. Phase 2 (OAuth flow) must implement connection verification. Phase 3 (tool development) must handle auth errors gracefully.

---

### Pitfall 3: Action Schema Mismatch with LLM Tool Definitions

**What goes wrong:** Composio provides action schemas (parameters, descriptions) via API, but:
- Schema may not match what LLM actually needs
- Required parameters aren't marked correctly
- Descriptions are too generic ("Send email") vs specific ("Send email with subject, body, and optional CC/BCC")
- Enum values for parameters aren't exposed
- File/attachment handling parameters are confusing

This causes:
- LLM generates invalid tool calls (missing required params)
- LLM cannot understand which action to use ("send_email" vs "send_email_with_attachment")
- User has to retry 2-3 times for simple operations
- Confirmation previews show incomplete data

**Why it happens:** Composio's action schemas are designed for their UI, not LLM consumption. They optimize for breadth (support 100+ tools) over depth (perfect schema for each).

**Consequences:**
- Poor user experience (lots of "I need more information" back-and-forth)
- High token usage (LLM retries with corrections)
- Some actions effectively unusable via natural language
- Manual schema fixes required for each action

**Prevention:**

1. **Fetch and audit schemas BEFORE implementing each tool:**
   ```python
   # Get schema from Composio
   schema = composio.get_action_schema("GMAIL_SEND_EMAIL")

   # Compare with LLM needs
   # - Are required params actually required?
   # - Is description clear enough for LLM to select it?
   # - Are enum values exposed?
   ```

2. **Override/enhance schemas when registering tools:**
   ```python
   class GmailSendTool(Tool):
       @property
       def parameters(self) -> dict:
           # Start with Composio schema
           composio_schema = self._get_composio_schema()

           # Enhance for LLM
           return {
               "type": "object",
               "properties": {
                   "to": {
                       "type": "string",
                       "description": "Recipient email address (e.g., user@example.com)"
                   },
                   "subject": {
                       "type": "string",
                       "description": "Email subject line"
                   },
                   "body": {
                       "type": "string",
                       "description": "Email body content (plain text or HTML)"
                   },
                   "cc": {
                       "type": "string",
                       "description": "Optional: CC email addresses (comma-separated)"
                   }
               },
               "required": ["to", "subject", "body"]  # Explicit!
           }
   ```

3. **Test with ambiguous user requests:**
   - "Send an email to john about the meeting" (missing body)
   - "Create a card" (missing board, list)
   - "Schedule a meeting tomorrow" (missing time, duration)

4. **Document schema assumptions in TOOLS.md:**
   ```markdown
   ## Gmail Send Email

   **Required parameters:**
   - to: Email address
   - subject: Subject line
   - body: Email content

   **Optional parameters:**
   - cc: Carbon copy recipients
   - bcc: Blind carbon copy recipients

   **LLM guidance:** If user doesn't provide subject or body, ASK before calling tool.
   ```

**Detection:**
- LLM frequently says "I need the subject line" even when user provided it
- Tool calls fail with "Missing required parameter" errors
- Confirmation previews show null/undefined values
- Some actions never get selected by LLM

**Phase Impact:** Phase 3 (individual tool implementation). Each tool requires schema audit and potential override. Budget 30-60 minutes per tool for schema validation.

---

## Moderate Pitfalls

Mistakes that cause delays or technical debt.

### Pitfall 4: Rate Limiting Not Surfaced to User

**What goes wrong:** Composio enforces rate limits (both their API and underlying service APIs like Gmail). When limits hit:
- Actions silently fail or queue
- No user feedback about wait time
- Retry logic can make it worse
- Different limits for different services (Gmail: 250/day send, Trello: varies by plan)

**Why it happens:** Composio abstracts away rate limiting complexity, but doesn't expose retry-after headers or queue depth to SDK users.

**Consequences:**
- User tries to send batch of emails, only 10 go through
- Bot appears broken ("I sent it!" but nothing happens)
- Debugging requires checking Composio dashboard
- Cannot implement smart backoff without visibility

**Prevention:**

1. **Wrap Composio calls with rate limit detection:**
   ```python
   from composio.exceptions import RateLimitError

   try:
       result = await asyncio.to_thread(
           composio.execute_action, entity_id, action, params
       )
   except RateLimitError as e:
       retry_after = getattr(e, 'retry_after', 60)
       raise ToolExecutionError(
           f"Rate limit hit. Try again in {retry_after} seconds."
       )
   ```

2. **Implement per-service rate limit tracking:**
   ```python
   # Track usage locally
   rate_limits = {
       "gmail_send": {"limit": 250, "window": "day", "used": 0},
       "trello_create": {"limit": 100, "window": "10min", "used": 0}
   }
   ```

3. **Warn user proactively:**
   - "You've sent 200/250 emails today. Approaching limit."
   - "Creating 5 Trello cards at once may hit rate limits. Proceed?"

4. **Queue operations locally if needed:**
   - Don't rely on Composio's queueing (not visible)
   - Implement simple queue: "3 emails queued, sending 1 per minute"

**Detection:**
- Actions succeed in small batches, fail in large batches
- Errors mentioning "quota" or "rate limit"
- Composio dashboard shows throttling events
- Intermittent failures without code changes

**Phase Impact:** Phase 3-4. Not critical for MVP, but plan for it before bulk operations.

---

### Pitfall 5: Confirmation Flow State Management

**What goes wrong:** Nanobot requirement: "write operations need confirmation before execution." With Composio:
- LLM generates tool call → need to pause execution
- Show preview to user → wait for response
- User says "yes" → resume execution with same parameters
- But: agent loop continues, context changes, session state unclear

Specific issues:
- Where to store "pending confirmation" state?
- How to handle timeout (user doesn't respond)?
- What if user asks another question while confirmation pending?
- How to prevent LLM from regenerating the same tool call?

**Why it happens:** LLM agent loops assume synchronous tool execution. Confirmation introduces async human-in-the-loop, breaking normal flow.

**Consequences:**
- Confirmation UX is clunky (multiple messages, state lost)
- Timeouts leave partial state
- User confusion ("Did it send or not?")
- Cannot interleave confirmed and unconfirmed actions

**Prevention:**

1. **Use session state to track pending confirmations:**
   ```python
   # In session JSON
   {
       "pending_confirmations": {
           "conf_001": {
               "tool": "gmail_send",
               "params": {"to": "...", "subject": "..."},
               "created_at": "2026-02-02T10:30:00Z",
               "expires_at": "2026-02-02T10:35:00Z"
           }
       }
   }
   ```

2. **Halt agent loop execution when confirmation needed:**
   ```python
   async def execute_tool(tool_name, params):
       if tool_requires_confirmation(tool_name):
           conf_id = create_confirmation(tool_name, params)

           # Send preview to user
           await send_message(
               f"📧 Ready to send email:\n"
               f"To: {params['to']}\n"
               f"Subject: {params['subject']}\n\n"
               f"Reply 'yes' to send, 'no' to cancel."
           )

           # Return special result that tells agent to wait
           return ConfirmationPending(conf_id)

       # Normal execution
       return await tool.execute(**params)
   ```

3. **Handle confirmations as special message type:**
   ```python
   # When user replies "yes"
   if message.lower() == "yes" and session.has_pending_confirmation():
       conf = session.get_latest_confirmation()
       result = await execute_confirmed_action(conf)
       session.clear_confirmation(conf.id)
       return result
   ```

4. **Implement confirmation timeout:**
   - After 5 minutes, auto-cancel
   - Notify user: "Email confirmation expired. Please try again."
   - Clear pending state

5. **Support confirmation IDs for disambiguation:**
   - "yes to conf_001" (when multiple pending)
   - List pending: "You have 2 pending confirmations: ..."

**Detection:**
- User says "yes" but nothing happens
- Multiple confirmations stack up
- Agent regenerates same confirmation after user confirms
- Unclear which action "yes" refers to

**Phase Impact:** Phase 4 (confirmation flow) is high-risk. Prototype the state machine BEFORE implementing multiple tools. Consider using workflow engine (Temporal, Prefect) if complexity grows.

---

### Pitfall 6: Tool Response Format Inconsistency

**What goes wrong:** Composio actions return different response formats:
- Some return JSON objects
- Some return plain strings
- Some return HTML (for web scraping actions)
- Success/error format varies by integration
- Empty results vs null vs missing keys

LLM cannot reliably parse inconsistent formats, leading to:
- "I found your emails: [object Object]"
- Hallucinated data when parsing fails
- Cannot detect empty results ("No emails found" vs error)

**Why it happens:** Composio wraps 100+ services, each with different APIs. They standardize input schemas but not output formats.

**Consequences:**
- Each tool needs custom response parsing
- LLM generates incorrect responses to user
- Testing requires mocking each tool's response format
- Brittle code breaks when Composio updates response format

**Prevention:**

1. **Normalize ALL Composio responses before returning to LLM:**
   ```python
   async def execute(self, **kwargs) -> str:
       raw_result = await asyncio.to_thread(
           self.composio.execute_action, self.action_name, kwargs
       )

       # Normalize to consistent format
       normalized = self._normalize_response(raw_result)

       # Return as formatted string for LLM
       return self._format_for_llm(normalized)

   def _normalize_response(self, raw):
       """Convert any Composio response to standard dict."""
       if isinstance(raw, str):
           return {"result": raw, "success": True}
       if isinstance(raw, dict):
           # Ensure standard keys
           return {
               "success": raw.get("success", True),
               "data": raw.get("data") or raw.get("result"),
               "error": raw.get("error")
           }
       # Handle arrays, nulls, etc.

   def _format_for_llm(self, normalized: dict) -> str:
       """Convert normalized response to readable string."""
       if not normalized["success"]:
           return f"Error: {normalized['error']}"

       data = normalized["data"]
       if not data:
           return "No results found."

       # Format based on data type
       if isinstance(data, list):
           return "\n".join([self._format_item(item) for item in data])
       return str(data)
   ```

2. **Test response parsing with real API responses:**
   - Don't rely on Composio docs examples
   - Capture actual responses in integration tests
   - Handle edge cases (empty lists, null values, HTML entities)

3. **Log raw responses during development:**
   ```python
   logger.debug(f"Raw Composio response for {action}: {raw_result}")
   ```

**Detection:**
- LLM responses contain "[object Object]" or raw JSON
- User reports incorrect data ("You said I have 5 emails but I have 0")
- Frequent "I couldn't parse the response" messages
- Different format for same action across different accounts

**Phase Impact:** Phase 3 (tool implementation). Build normalization layer BEFORE implementing second tool. Refactoring 4 tools later is painful.

---

## Minor Pitfalls

Mistakes that cause annoyance but are fixable.

### Pitfall 7: Overly Verbose Action Names

**What goes wrong:** Composio action names are descriptive but verbose:
- `GMAIL_SEND_EMAIL_V2`
- `TRELLO_CREATE_CARD_WITH_ATTACHMENTS`
- `GOOGLECALENDAR_CREATE_EVENT_WITH_RECURRENCE`

When exposed directly to LLM as tool names:
- LLM gets confused by similar actions (SEND_EMAIL vs SEND_EMAIL_V2)
- Tool selection becomes harder (more tokens to process)
- User-facing error messages are ugly

**Why it happens:** Composio uses verbose names for API clarity and versioning.

**Prevention:**

1. **Map Composio actions to simpler tool names:**
   ```python
   ACTION_MAP = {
       "gmail_send": "GMAIL_SEND_EMAIL_V2",
       "gmail_read": "GMAIL_GET_MESSAGES",
       "trello_create_card": "TRELLO_CREATE_CARD_WITH_ATTACHMENTS"
   }
   ```

2. **Use friendly names in tool definitions:**
   ```python
   @property
   def name(self) -> str:
       return "gmail_send"  # Not "GMAIL_SEND_EMAIL_V2"
   ```

3. **Document mapping in TOOLS.md:**
   ```markdown
   ## Tool Mappings

   | Tool Name | Composio Action | Version |
   |-----------|----------------|---------|
   | gmail_send | GMAIL_SEND_EMAIL_V2 | v2 |
   ```

**Detection:**
- Tool names in LLM responses look like constants
- Similar action names cause selection errors
- User sees "GMAIL_SEND_EMAIL_V2 failed" instead of "Sending email failed"

---

### Pitfall 8: Missing Integration Status Checks

**What goes wrong:** Assuming integration is connected without checking:
- User disconnects Gmail from Composio dashboard
- OAuth token expires during long-running session
- Composio service degrades for specific integration
- Bot tries to use tool, fails with cryptic error

**Prevention:**

1. **Check integration status on tool registration:**
   ```python
   def _register_composio_tools(self):
       entity_id = self.config.get("composio_entity_id")

       for integration in ["gmail", "trello", "slack", "calendar"]:
           if not self._is_connected(entity_id, integration):
               logger.warning(f"{integration} not connected for {entity_id}")
               continue

           self._register_integration_tools(integration)
   ```

2. **Surface connection status in agent context:**
   ```markdown
   ## Connected Integrations

   - ✅ Gmail (connected 2 days ago)
   - ✅ Trello (connected 1 week ago)
   - ❌ Slack (not connected - use /connect slack)
   - ⚠️  Google Calendar (token expires in 3 hours)
   ```

3. **Implement /status command:**
   ```
   User: /status
   Bot:
   Connected integrations:
   ✅ Gmail - Last used 5 minutes ago
   ✅ Trello - Last used 2 hours ago
   ❌ Slack - Not connected
   ⚠️  Google Calendar - Reconnect needed
   ```

**Detection:**
- Errors that don't mention "not connected" but should
- Tools disappear from agent without explanation
- Cannot reproduce "working fine yesterday" issues

---

### Pitfall 9: Local Development OAuth Redirects

**What goes wrong:** OAuth flows require redirect URLs. In development:
- localhost:3000 works for some services, not others (Gmail requires HTTPS)
- Composio dashboard redirect configuration unclear
- Different URL for dev vs production
- Testing auth flow requires exposing local server

**Prevention:**

1. **Use Composio's CLI auth flow for development:**
   ```bash
   composio add gmail --entity-id dev_user
   # Opens browser, completes OAuth, stores tokens
   ```

2. **Document auth setup in README:**
   ```markdown
   ## Development Setup: OAuth

   1. Create Composio account
   2. Add integrations via CLI: `composio add gmail`
   3. Note entity ID (stored in Composio config)
   4. Add to nanobot config.json: "composio_entity_id": "..."
   ```

3. **Separate dev and prod entities:**
   - dev_entity (personal test accounts)
   - prod_entity (real user accounts)

**Detection:**
- OAuth redirects to 404 page
- "Redirect URI mismatch" errors
- Cannot test auth flow locally

---

## Phase-Specific Warnings

| Phase Topic | Likely Pitfall | Mitigation |
|-------------|---------------|------------|
| Phase 1: SDK Integration | Async/sync mismatch (#1) | Wrap all Composio calls in `asyncio.to_thread()` from day 1 |
| Phase 2: OAuth Flow | Entity/account ID confusion (#2) | Establish entity ID strategy before implementing first integration |
| Phase 3: Tool Implementation | Schema mismatch (#3) | Audit and override schemas for each action before exposing to LLM |
| Phase 4: Confirmation Flow | State management complexity (#5) | Prototype confirmation state machine with ONE tool before generalizing |
| Phase 5: Multi-Tool | Response format inconsistency (#6) | Build normalization layer after first tool, before second tool |
| Testing Phase | Rate limiting surprises (#4) | Test with batches (10+ operations) early to discover limits |

---

## Critical Success Factors

To avoid the most damaging pitfalls:

1. **Async-first mindset:** Treat Composio SDK as fundamentally sync. NEVER call directly in async context.

2. **Auth state visibility:** Always know which entity, which accounts connected, when tokens expire. Log aggressively.

3. **Schema validation:** Don't trust Composio schemas. Validate against real LLM usage before deploying tool.

4. **Confirmation state machine:** Design this upfront with explicit state diagram. Test edge cases (timeout, user ignores, multiple pending).

5. **Response normalization:** Build abstraction layer immediately. Composio response formats WILL change.

## Sources

**Confidence Note:** This research is based on:
- MEDIUM confidence: Common async Python integration patterns, OAuth flow challenges, LLM tool integration experience
- LOW confidence: Specific Composio SDK behavior (version-dependent, documentation may have improved since training cutoff)

**Verification needed:**
- Current Composio Python SDK async support status
- Latest action schema formats and versioning
- Rate limit specifics per integration (check Composio docs + underlying service docs)
- OAuth redirect configuration options in Composio dashboard

**Recommendation:** Before Phase 1 implementation, validate Critical Pitfalls #1-3 against current Composio SDK documentation and test in isolated environment.
