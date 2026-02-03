# Phase 2: Write Operations & Confirmation Flow - Research

**Researched:** 2026-02-03
**Domain:** Conversational AI confirmation flows and write action safety patterns
**Confidence:** HIGH

## Summary

Phase 2 requires implementing a safe confirmation flow for write operations in Composio-integrated tools (Gmail, Trello, Slack, Google Calendar). Users must see a clear preview of what will happen before any write action executes, with the ability to approve, reject, or modify the proposed action.

**Key findings:**

1. **Confirmation flows are a standard pattern in 2026 agentic AI** - Human-in-the-loop oversight is critical for write operations
2. **Preview generation requires extracting intent from tool call parameters** - Convert structured JSON back to human-readable summaries
3. **State management for pending confirmations** - Need session-based tracking with timeouts
4. **Composio tools already classified as read/write** - Phase 1 infrastructure provides foundation
5. **Conversational UX principles** - Clear, brief confirmations with explicit action buttons/keywords
6. **Timeout and expiration patterns** - Pending confirmations should expire after reasonable duration (5-15 minutes)

**Primary recommendation:** Implement a ConfirmationManager that intercepts write tool calls, generates human-readable previews, stores pending confirmations with timeout, and provides approve/reject interface through natural language or explicit keywords.

## Standard Stack

The established libraries/tools for confirmation flow implementation in async Python agents:

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| asyncio | stdlib | Async runtime | Native async/await for non-blocking confirmation waiting |
| python-statemachine | >=2.5.0 | State management | Async-native state machine for confirmation lifecycle (pending → approved/rejected/expired) |
| dataclasses | stdlib | Confirmation objects | Type-safe confirmation state with minimal overhead |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| asyncio.timeout | stdlib (3.11+) | Timeout context manager | Clean timeout handling for pending confirmations |
| typing | stdlib | Type hints | Type safety for confirmation state and preview generation |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| python-statemachine | transitions library | More complex API, less async-native |
| State machine | Manual dict-based state | Less type-safe, harder to reason about lifecycle |
| asyncio.timeout | asyncio.wait_for | Slightly more verbose but works in Python 3.10 |

**Installation:**
```bash
pip install python-statemachine>=2.5.0
# Already have: asyncio (stdlib), dataclasses (stdlib)
```

**Source Verification:**
- [python-statemachine PyPI](https://pypi.org/project/python-statemachine/) - Latest version 2.5.0, async support confirmed
- [python-statemachine async docs](https://python-statemachine.readthedocs.io/en/latest/async.html) - Full async state machine patterns

## Architecture Patterns

### Recommended Project Structure
```
nanobot/agent/tools/composio/
├── confirmation.py          # ConfirmationManager and state classes
├── preview.py              # Preview generation utilities
└── types.py                # Enhanced with confirmation-related types

nanobot/agent/
├── loop.py                 # Enhanced with confirmation interception
└── context.py             # No changes needed
```

### Pattern 1: Confirmation Interception in AgentLoop
**What:** Intercept tool calls for write operations before execution

**When to use:** Every tool call in AgentLoop execution loop

**Example:**
```python
# nanobot/agent/loop.py (_process_message modification)
async def _process_message(self, msg: InboundMessage) -> OutboundMessage | None:
    # ... existing code ...

    # Handle tool calls
    if response.has_tool_calls:
        # Add assistant message with tool calls
        messages = self.context.add_assistant_message(
            messages, response.content, tool_call_dicts
        )

        # Execute tools (WITH CONFIRMATION CHECK)
        for tool_call in response.tool_calls:
            tool = self.tools.get(tool_call.name)

            # Check if tool requires confirmation
            if hasattr(tool, 'requires_confirmation') and tool.requires_confirmation:
                # Generate preview and request confirmation
                confirmation_id = await self.confirmation_manager.create_confirmation(
                    tool_name=tool_call.name,
                    arguments=tool_call.arguments,
                    channel=msg.channel,
                    chat_id=msg.chat_id,
                    tool_instance=tool
                )

                # Send preview to user
                preview = await self.confirmation_manager.generate_preview(confirmation_id)
                await self.bus.publish_outbound(OutboundMessage(
                    channel=msg.channel,
                    chat_id=msg.chat_id,
                    content=preview
                ))

                # Wait for confirmation (this returns immediately, actual execution deferred)
                result = f"Confirmation pending (ID: {confirmation_id}). Reply 'yes' to proceed or 'no' to cancel."
            else:
                # Execute directly (read operations)
                result = await self.tools.execute(tool_call.name, tool_call.arguments)

            messages = self.context.add_tool_result(
                messages, tool_call.id, tool_call.name, result
            )
```

**Confidence:** HIGH - Follows standard tool execution interception pattern

---

### Pattern 2: ConfirmationManager State Management
**What:** Manages lifecycle of pending confirmations with timeout

**When to use:** Created once in AgentLoop initialization

**Example:**
```python
# nanobot/agent/tools/composio/confirmation.py
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Callable, Awaitable
import asyncio
from uuid import uuid4

@dataclass
class PendingConfirmation:
    """Represents a confirmation awaiting user approval."""
    id: str
    tool_name: str
    arguments: dict[str, Any]
    channel: str
    chat_id: str
    created_at: datetime = field(default_factory=datetime.now)
    expires_at: datetime = field(init=False)
    tool_instance: Any = None  # Reference to actual tool for execution

    def __post_init__(self):
        # Default 10 minute expiration
        self.expires_at = self.created_at + timedelta(minutes=10)

    @property
    def is_expired(self) -> bool:
        return datetime.now() > self.expires_at

    @property
    def session_key(self) -> str:
        return f"{self.channel}:{self.chat_id}"


class ConfirmationManager:
    """
    Manages pending confirmations for write operations.

    Handles:
    - Creating confirmations with unique IDs
    - Storing pending confirmations with timeout
    - Generating human-readable previews
    - Approving/rejecting confirmations
    - Expiring old confirmations
    """

    def __init__(self, preview_generator: 'PreviewGenerator'):
        self._pending: dict[str, PendingConfirmation] = {}
        self._preview_generator = preview_generator
        self._cleanup_task: asyncio.Task | None = None

    async def start(self):
        """Start background cleanup task."""
        if self._cleanup_task is None:
            self._cleanup_task = asyncio.create_task(self._cleanup_loop())

    async def stop(self):
        """Stop background cleanup task."""
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass

    async def create_confirmation(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        channel: str,
        chat_id: str,
        tool_instance: Any
    ) -> str:
        """
        Create a new pending confirmation.

        Returns:
            Confirmation ID for user reference.
        """
        confirmation_id = str(uuid4())[:8]  # Short ID for UX

        confirmation = PendingConfirmation(
            id=confirmation_id,
            tool_name=tool_name,
            arguments=arguments,
            channel=channel,
            chat_id=chat_id,
            tool_instance=tool_instance
        )

        self._pending[confirmation_id] = confirmation
        return confirmation_id

    async def generate_preview(self, confirmation_id: str) -> str:
        """
        Generate human-readable preview of pending action.

        Returns:
            Formatted preview message for user.
        """
        confirmation = self._pending.get(confirmation_id)
        if not confirmation:
            return "Error: Confirmation not found"

        if confirmation.is_expired:
            del self._pending[confirmation_id]
            return "Error: Confirmation expired"

        # Generate preview using tool-specific logic
        preview = await self._preview_generator.generate(
            tool_name=confirmation.tool_name,
            arguments=confirmation.arguments
        )

        # Format with confirmation instructions
        return f"""
{preview}

**Confirmation Required**
Reply with:
- 'yes' or 'confirm' to proceed
- 'no' or 'cancel' to abort
- 'modify' to change details

(Confirmation ID: {confirmation_id}, expires in {self._format_timeout(confirmation)})
""".strip()

    async def approve(self, confirmation_id: str) -> dict[str, Any]:
        """
        Approve and execute a pending confirmation.

        Returns:
            Execution result from tool.
        """
        confirmation = self._pending.get(confirmation_id)
        if not confirmation:
            return {"error": "Confirmation not found or already processed"}

        if confirmation.is_expired:
            del self._pending[confirmation_id]
            return {"error": "Confirmation expired"}

        # Execute the tool
        try:
            result = await confirmation.tool_instance.execute(**confirmation.arguments)
            del self._pending[confirmation_id]
            return {"success": True, "result": result}
        except Exception as e:
            del self._pending[confirmation_id]
            return {"error": str(e)}

    async def reject(self, confirmation_id: str) -> dict[str, Any]:
        """
        Reject and discard a pending confirmation.

        Returns:
            Confirmation of rejection.
        """
        confirmation = self._pending.get(confirmation_id)
        if not confirmation:
            return {"error": "Confirmation not found"}

        del self._pending[confirmation_id]
        return {"success": True, "message": "Action cancelled"}

    def get_pending_for_session(self, session_key: str) -> list[PendingConfirmation]:
        """Get all pending confirmations for a session."""
        return [
            c for c in self._pending.values()
            if c.session_key == session_key and not c.is_expired
        ]

    async def _cleanup_loop(self):
        """Background task to clean up expired confirmations."""
        while True:
            try:
                await asyncio.sleep(60)  # Check every minute
                now = datetime.now()
                expired_ids = [
                    conf_id for conf_id, conf in self._pending.items()
                    if conf.is_expired
                ]
                for conf_id in expired_ids:
                    del self._pending[conf_id]
            except asyncio.CancelledError:
                break

    def _format_timeout(self, confirmation: PendingConfirmation) -> str:
        """Format time remaining until expiration."""
        remaining = confirmation.expires_at - datetime.now()
        minutes = int(remaining.total_seconds() / 60)
        return f"{minutes} minutes"
```

**Confidence:** HIGH - Standard async state management pattern

---

### Pattern 3: Preview Generation by Tool Type
**What:** Convert tool call parameters to human-readable action descriptions

**When to use:** Before showing confirmation to user

**Example:**
```python
# nanobot/agent/tools/composio/preview.py
from typing import Any

class PreviewGenerator:
    """
    Generates human-readable previews of tool actions.

    Uses tool-specific formatting logic to create clear,
    concise descriptions of what will happen.
    """

    async def generate(self, tool_name: str, arguments: dict[str, Any]) -> str:
        """
        Generate preview for a tool action.

        Args:
            tool_name: Name of the tool to execute.
            arguments: Tool execution arguments.

        Returns:
            Human-readable preview text.
        """
        # Route to tool-specific preview generator
        preview_method = getattr(self, f"_preview_{tool_name}", None)
        if preview_method:
            return await preview_method(arguments)

        # Fallback: generic preview
        return self._generic_preview(tool_name, arguments)

    async def _preview_gmail_send_message(self, args: dict[str, Any]) -> str:
        """Preview for sending Gmail."""
        to = args.get("to", "unknown")
        subject = args.get("subject", "No subject")
        body_preview = args.get("body", "")[:100]

        return f"""
**Send Email via Gmail**
To: {to}
Subject: {subject}
Body: {body_preview}{"..." if len(args.get("body", "")) > 100 else ""}
""".strip()

    async def _preview_trello_create_card(self, args: dict[str, Any]) -> str:
        """Preview for creating Trello card."""
        name = args.get("name", "Untitled")
        list_id = args.get("idList", "unknown list")
        desc = args.get("desc", "")

        return f"""
**Create Trello Card**
Name: {name}
List: {list_id}
{f"Description: {desc[:100]}..." if desc else "No description"}
""".strip()

    async def _preview_slack_send_message(self, args: dict[str, Any]) -> str:
        """Preview for sending Slack message."""
        channel = args.get("channel", "unknown")
        text = args.get("text", "")[:200]

        return f"""
**Send Slack Message**
Channel: #{channel}
Message: {text}{"..." if len(args.get("text", "")) > 200 else ""}
""".strip()

    async def _preview_googlecalendar_create_event(self, args: dict[str, Any]) -> str:
        """Preview for creating calendar event."""
        summary = args.get("summary", "Untitled event")
        start = args.get("start", {}).get("dateTime", "unknown time")
        end = args.get("end", {}).get("dateTime", "unknown time")

        return f"""
**Create Calendar Event**
Title: {summary}
Start: {start}
End: {end}
""".strip()

    def _generic_preview(self, tool_name: str, arguments: dict[str, Any]) -> str:
        """Generic preview for unknown tools."""
        # Format arguments nicely
        args_preview = "\n".join(
            f"  {key}: {str(value)[:50]}{'...' if len(str(value)) > 50 else ''}"
            for key, value in arguments.items()
        )

        return f"""
**Execute: {tool_name}**
Arguments:
{args_preview}
""".strip()
```

**Confidence:** HIGH - Standard preview formatting pattern

---

### Pattern 4: Confirmation Detection in Message Processing
**What:** Detect user confirmation/rejection in natural language

**When to use:** Every user message when pending confirmations exist

**Example:**
```python
# nanobot/agent/loop.py (addition to _process_message)
async def _process_message(self, msg: InboundMessage) -> OutboundMessage | None:
    # Check for pending confirmations FIRST
    pending = self.confirmation_manager.get_pending_for_session(msg.session_key)

    if pending:
        # Check if message is a confirmation response
        content_lower = msg.content.lower().strip()

        # Look for explicit confirmation keywords
        if content_lower in ['yes', 'confirm', 'approve', 'ok', 'proceed']:
            # Get most recent confirmation
            latest = pending[-1]
            result = await self.confirmation_manager.approve(latest.id)

            if result.get("success"):
                return OutboundMessage(
                    channel=msg.channel,
                    chat_id=msg.chat_id,
                    content=f"✅ Action completed!\n\n{result.get('result', '')}"
                )
            else:
                return OutboundMessage(
                    channel=msg.channel,
                    chat_id=msg.chat_id,
                    content=f"❌ Error: {result.get('error')}"
                )

        elif content_lower in ['no', 'cancel', 'abort', 'reject']:
            latest = pending[-1]
            await self.confirmation_manager.reject(latest.id)
            return OutboundMessage(
                channel=msg.channel,
                chat_id=msg.chat_id,
                content="❌ Action cancelled."
            )

        elif 'confirm' in content_lower or 'confirmation' in content_lower:
            # User asking about confirmation status
            pending_list = "\n".join(
                f"- {c.id}: {c.tool_name} ({self.confirmation_manager._format_timeout(c)} remaining)"
                for c in pending
            )
            return OutboundMessage(
                channel=msg.channel,
                chat_id=msg.chat_id,
                content=f"You have {len(pending)} pending confirmation(s):\n{pending_list}"
            )

    # Continue with normal message processing...
```

**Confidence:** HIGH - Standard intent detection pattern

---

### Anti-Patterns to Avoid

**Anti-Pattern 1: Executing Write Actions Without Confirmation**
- **What:** Bypassing confirmation flow for convenience
- **Why it's bad:** Security risk, accidental data modification, user trust violation
- **What to do instead:** ALWAYS require confirmation for write actions, no exceptions

**Anti-Pattern 2: Complex Confirmation UI in Chat**
- **What:** Multi-step forms, detailed fields, complex options
- **Why it's bad:** Chat is linear, complex flows break conversational UX
- **What to do instead:** Simple yes/no/modify with fallback to re-phrase request

**Anti-Pattern 3: No Timeout on Pending Confirmations**
- **What:** Confirmations remain pending indefinitely
- **Why it's bad:** State leak, user confusion ("what was I confirming?"), memory buildup
- **What to do instead:** 5-15 minute timeout, clear expiration messages

**Anti-Pattern 4: Confirmation Fatigue**
- **What:** Requiring confirmation for every minor action
- **Why it's bad:** Users develop "yes muscle memory", defeats safety purpose
- **What to do instead:** Classify actions by risk (send email: high, set status: medium), consider batch approvals for future

**Anti-Pattern 5: Cryptic Previews**
- **What:** Showing raw JSON or technical parameter names
- **Why it's bad:** User cannot meaningfully evaluate what will happen
- **What to do instead:** Human-readable descriptions with actual values ("Send email to john@example.com")

## Don't Hand-Roll

Problems that look simple but have existing solutions:

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| State machine for confirmation lifecycle | Manual if/else state tracking | python-statemachine | Async-native, type-safe, well-tested state transitions |
| Timeout management | Manual datetime checks | asyncio.timeout or asyncio.wait_for | Built-in, exception-based, composable |
| UUID generation | Manual string generation | uuid.uuid4() | Cryptographically secure, standards-compliant |
| Natural language intent detection for yes/no | Complex LLM call | Simple keyword matching | Over-engineering, adds latency for trivial task |

**Key insight:** Confirmation flows are stateful but simple - use lightweight state machines, not complex orchestrators. The complexity is in UX (clear previews), not state management.

## Common Pitfalls

### Pitfall 1: Multiple Concurrent Confirmations
**What goes wrong:** User has 3 pending confirmations, says "yes", which one executes?

**Why it happens:** Async nature of chat allows queuing multiple requests before confirming first

**How to avoid:**
1. **FIFO ordering:** Always process oldest confirmation first
2. **Numbered confirmations:** "Reply 'yes 1' or 'yes 2' to specify"
3. **Context awareness:** If user provides context ("yes send the email"), match by tool type
4. **Limit pending:** Warn if >2 confirmations pending, suggest clearing backlog

**Warning signs:** User confusion ("I said yes, why didn't it send?"), wrong action executing

**Phase Impact:** Phase 2 core UX - MUST handle gracefully

---

### Pitfall 2: Expired Confirmation Confusion
**What goes wrong:** User says "yes" but confirmation expired 5 minutes ago

**Why it happens:** User got distracted, confirmation timeout too short

**How to avoid:**
1. **Clear expiration messages:** "Confirmation 'abc123' expired. Please re-run the command."
2. **Reasonable timeout:** 10 minutes default (not 1 minute)
3. **Reminder before expiry:** "Confirmation expires in 2 minutes" (nice-to-have)
4. **Easy re-trigger:** User can repeat original request without hassle

**Warning signs:** "Why didn't it work?" messages after delays

---

### Pitfall 3: Preview Generation Failure
**What goes wrong:** Tool parameters missing or malformed, preview shows "Error"

**Why it happens:** Composio action schemas inconsistent, LLM provides invalid params

**How to avoid:**
1. **Graceful degradation:** If preview fails, show generic "Execute {tool_name}" with raw params
2. **Parameter validation:** Check required fields before creating confirmation
3. **Fallback previews:** Generic preview better than no preview
4. **Logging:** Track which tools have preview failures for refinement

**Warning signs:** Users approving without understanding, "What will this do?" questions

---

### Pitfall 4: Confirmation State Leak
**What goes wrong:** Pending confirmations accumulate in memory, never cleaned up

**Why it happens:** No background cleanup task, expired confirmations stay in dict

**How to avoid:**
1. **Background cleanup loop:** Runs every 60 seconds, removes expired
2. **Cleanup on start/stop:** Clear all pending on agent restart
3. **Memory limits:** Track total pending, warn if >100 (indicates leak)

**Warning signs:** Growing memory usage, old confirmation IDs still showing up

---

### Pitfall 5: Write Action Detection Gaps
**What goes wrong:** Some write actions slip through without confirmation

**Why it happens:** Action name doesn't match WRITE_KEYWORDS, new Composio actions added

**How to avoid:**
1. **Comprehensive keyword list:** "send", "create", "update", "delete", "move", "post", "add", "remove", "modify", "edit", "set"
2. **Whitelist safe writes:** Some "updates" might be harmless (e.g., mark as read)
3. **Periodic audit:** Log all tool calls, review for missed write actions
4. **Conservative default:** If uncertain, require confirmation

**Warning signs:** Unexpected actions executing without preview

## Code Examples

Verified patterns from architecture analysis:

### Minimal Integration in AgentLoop
```python
# nanobot/agent/loop.py (initialization)
from nanobot.agent.tools.composio.confirmation import ConfirmationManager
from nanobot.agent.tools.composio.preview import PreviewGenerator

def __init__(self, ...):
    # ... existing initialization ...

    # Initialize confirmation system
    self.preview_generator = PreviewGenerator()
    self.confirmation_manager = ConfirmationManager(self.preview_generator)

async def run(self) -> None:
    """Run the agent loop."""
    await self._register_composio_tools()

    # Start confirmation manager
    await self.confirmation_manager.start()

    self._running = True
    logger.info("Agent loop started")

    # ... existing loop ...

def stop(self) -> None:
    """Stop the agent loop."""
    self._running = False

    # Stop confirmation manager
    if hasattr(self, 'confirmation_manager'):
        asyncio.create_task(self.confirmation_manager.stop())

    logger.info("Agent loop stopping")
```

### Testing Confirmation Flow (CLI)
```python
# Example interaction:

User: Send an email to john@example.com with subject "Meeting tomorrow"

Agent: [Creates preview]
**Send Email via Gmail**
To: john@example.com
Subject: Meeting tomorrow
Body: [No body provided]

**Confirmation Required**
Reply with:
- 'yes' or 'confirm' to proceed
- 'no' or 'cancel' to abort

(Confirmation ID: a1b2c3d4, expires in 10 minutes)

User: yes

Agent: ✅ Action completed!
Email sent successfully.
```

### Phase 1 to Phase 2 Migration
```python
# nanobot/config/schema.py (update)
class ComposioConfig(BaseModel):
    """Composio integration configuration."""
    api_key: str = ""
    user_id: str = "default"
    enabled_apps: list[str] = Field(
        default_factory=lambda: ["gmail", "slack", "trello", "googlecalendar"]
    )
    read_only: bool = True  # Phase 1: True, Phase 2: False ← KEY CHANGE
    confirmation_timeout_minutes: int = 10  # NEW: Configurable timeout
```

### Tool Property Check Pattern
```python
# Check if tool requires confirmation (already implemented in ComposioTool)
if hasattr(tool, 'requires_confirmation') and tool.requires_confirmation:
    # This tool is a write operation, needs confirmation
    pass
else:
    # Safe to execute directly (read operation)
    pass
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Execute-then-confirm | Preview-then-confirm | 2024-2025 shift | User trust, fewer errors |
| Modal dialogs in chat | Inline confirmation keywords | 2025-2026 | Better conversational flow |
| Indefinite pending state | Timeout-based expiration | Standard pattern | Prevents state leak |
| Complex multi-step forms | Simple yes/no with re-try | 2026 best practice | Reduced friction |
| LLM-based intent detection for yes/no | Keyword matching | Performance optimization | Faster, more reliable |

**Deprecated/outdated:**
- Executing write actions without preview in conversational AI (2024-)
- Using complex FSM libraries for simple confirmation state (overkill)
- No timeout on pending actions (state leak anti-pattern)

## Open Questions

Things that couldn't be fully resolved:

1. **Batch confirmation UX**
   - What we know: Multiple pending confirmations is common use case
   - What's unclear: Best UX for "approve all" vs individual confirmations
   - Recommendation: Start with individual confirmations, add batch in Phase 3 if needed

2. **Modify/edit flow**
   - What we know: User might want to change details before confirming
   - What's unclear: How to implement "modify" - re-prompt LLM? Manual field edit?
   - Recommendation: Phase 2 MVP: "modify" = reject + ask user to rephrase request

3. **Confirmation persistence across restarts**
   - What we know: In-memory confirmations lost on restart
   - What's unclear: Should confirmations survive restarts? Probably not for v1
   - Recommendation: Ephemeral confirmations for Phase 2, revisit if user feedback indicates need

4. **Action preview accuracy**
   - What we know: Preview depends on parameter completeness from LLM
   - What's unclear: What if LLM provides partial parameters?
   - Recommendation: Validate parameters, show "incomplete action" preview, let user decide

5. **Undo/rollback after confirmation**
   - What we know: Some actions irreversible (email sent)
   - What's unclear: Should we track executed actions for rollback? Phase 3 feature?
   - Recommendation: Out of scope for Phase 2, document as v2 feature (ADV-03)

## Sources

### Primary (HIGH confidence)
- [Vellum AI: 2026 Guide to AI Agent Workflows](https://www.vellum.ai/blog/agentic-workflows-emerging-architectures-and-design-patterns) - Human-in-the-loop oversight patterns
- [Prompt Engineering: Agents At Work 2026 Playbook](https://promptengineering.org/agents-at-work-the-2026-playbook-for-building-reliable-agentic-workflows/) - Verification-aware planning and checkpoints
- [Conversational UI Best Practices 2026](https://research.aimultiple.com/conversational-ui/) - User control, confirmation patterns
- [AI Chatbot UX Best Practices](https://www.letsgroto.com/blog/ux-best-practices-for-ai-chatbots) - Transparency, feedback mechanisms
- [python-statemachine async docs](https://python-statemachine.readthedocs.io/en/latest/async.html) - Async state machine patterns
- Nanobot codebase analysis - Direct examination of AgentLoop, Tool system, existing patterns

### Secondary (MEDIUM confidence)
- [Tool Calling in LLMs: Composio Guide](https://composio.dev/blog/ai-agent-tool-calling-guide) - Tool execution safety considerations
- [Conversational AI Design 2026](https://botpress.com/blog/conversation-design) - Conversational flow best practices
- [TELUS Digital: Conversational AI UX/UI Rules](https://www.telusdigital.com/insights/digital-experience/article/7-ux-ui-rules-for-designing-a-conversational-ai-assistant) - User control principles
- [Better Stack: Python Timeouts Guide](https://betterstack.com/community/guides/scaling-python/python-timeouts/) - Timeout pattern implementations

### Tertiary (LOW confidence - needs verification)
- Exact Composio action names and parameter schemas (discover during implementation)
- Optimal confirmation timeout duration (test empirically, start with 10 minutes)
- Preview generation edge cases (refine based on real usage)
- Multi-confirmation UX patterns (iterate based on user feedback)

## Metadata

**Confidence breakdown:**
- Confirmation flow pattern: HIGH - Industry standard in 2026 agentic AI
- State management approach: HIGH - Standard async Python patterns
- Preview generation strategy: HIGH - Well-established UX pattern
- Integration with Phase 1: HIGH - Infrastructure already in place
- Specific timeouts/thresholds: MEDIUM - Requires empirical testing

**Research date:** 2026-02-03
**Valid until:** ~30 days (patterns stable, implementation details may evolve)

**Next validation needed:**
- Confirmation timeout sweet spot (test with real users)
- Preview generation accuracy per tool type
- Multi-confirmation UX behavior
- Performance impact of state management overhead

## Ready for Planning

Research complete. Key findings:

1. ✅ Confirmation flow is standard pattern in 2026 agentic AI
2. ✅ Python has mature async state management libraries
3. ✅ Phase 1 infrastructure (write action detection) provides foundation
4. ✅ Clear architectural patterns for interception and preview generation
5. ⚠️ UX details (multi-confirmation, modify flow) need iteration
6. ⚠️ Preview accuracy depends on LLM parameter quality

**Blockers resolved:** No critical blockers. Implementation can proceed.

**Remaining unknowns:** Optimal timeout duration (start with 10 min), batch confirmation UX (defer to Phase 3), action rollback (v2 feature).

Planner can now create granular tasks for Phase 2 implementation.
