# Codebase Concerns

**Analysis Date:** 2026-02-02

## Tech Debt

**Broad Exception Handling:**
- Issue: Extensive use of `except Exception` without specific error types throughout codebase
- Files: `nanobot/session/manager.py`, `nanobot/channels/telegram.py`, `nanobot/channels/whatsapp.py`, `nanobot/cron/service.py`, `nanobot/heartbeat/service.py`, `nanobot/agent/loop.py`, `nanobot/agent/tools/shell.py`, `nanobot/agent/tools/web.py`, `nanobot/agent/tools/filesystem.py`, `nanobot/providers/litellm_provider.py`
- Impact: Masks specific error types, makes debugging difficult, error recovery becomes generic and insufficient. Swallows important diagnostic information.
- Fix approach: Replace with specific exception types (IOError, ValueError, asyncio.TimeoutError, etc.) and handle each appropriately. Consider logging error context before swallowing.

**Agent Loop Code Duplication:**
- Issue: `_process_message()` and `_process_system_message()` in `nanobot/agent/loop.py` (lines 123-308) contain nearly identical agent loop logic
- Files: `nanobot/agent/loop.py:123-216` and `nanobot/agent/loop.py:218-308`
- Impact: Maintenance burden - bugs fixed in one must be fixed in the other. Each iteration may diverge accidentally. Total of ~200 lines of duplicated code.
- Fix approach: Extract agent loop into shared `_run_agent_loop()` method taking a session, messages, and max iterations. Call from both message handlers.

**Bare `pass` Statements:**
- Issue: Multiple base class stub implementations with `pass` instead of `NotImplementedError`
- Files: `nanobot/channels/base.py:42,47,57`, `nanobot/agent/tools/base.py:19,25,31,44`, `nanobot/providers/base.py:64,69`, `nanobot/cli/commands.py:34`
- Impact: Silently ignores missing implementations, doesn't signal intent for subclasses to implement required methods
- Fix approach: Replace `pass` with `raise NotImplementedError(f"Subclass must implement {method_name}")` in abstract base classes

**Large File: CLI Commands:**
- Issue: `nanobot/cli/commands.py` is 639 lines - too large for single module
- Files: `nanobot/cli/commands.py`
- Impact: Difficult to test individual commands, mixes concerns (setup, channels, cron, memory management)
- Fix approach: Split into submodules: `cli/setup.py`, `cli/channels.py`, `cli/cron.py`, `cli/memory.py` with command groups

**Session Manager Assumption:**
- Issue: `SessionManager` assumes sessions directory at `~/.nanobot/sessions` hardcoded, ignoring workspace parameter
- Files: `nanobot/session/manager.py:70`
- Impact: Sessions not organized by workspace, all projects share same session cache, potential conflicts
- Fix approach: Use workspace-relative path: `workspace / "sessions"` instead of home directory path

## Known Bugs

**LiteLLM Provider Model Prefix Collision:**
- Symptoms: vLLM models with "glm" in name incorrectly prefixed with `zhipu/` instead of `hosted_vllm/`
- Files: `nanobot/providers/litellm_provider.py:90-100`
- Trigger: Using vLLM with model name containing "glm" (e.g., "glm-4.7")
- Workaround: Explicitly pass full model name with correct provider prefix in config

**Session History Timestamp Loss:**
- Symptoms: Messages loaded from session disk lose exact timestamps, only get default datetime.now() on load
- Files: `nanobot/session/manager.py:126-131`
- Trigger: Restart agent after session saved
- Impact: Loss of temporal ordering for analysis, logs inaccurate timestamps
- Workaround: None - timestamps are regenerated on load

**Whatsapp Channel Bridge Path Issues:**
- Symptoms: Bridge TypeScript app path varies by platform, not reliably found
- Files: `nanobot/cli/commands.py` (dynamic bridge spawn)
- Trigger: Running WhatsApp channel on different systems
- Workaround: Manually specify bridge path in config

## Security Considerations

**API Key Environment Variable Exposure:**
- Risk: API keys set directly in `os.environ` in `LiteLLMProvider.__init__()`, visible in debuggers and logs
- Files: `nanobot/providers/litellm_provider.py:42-53`
- Current mitigation: Keys read from environment, but then re-set unnecessarily
- Recommendations: Remove re-setting of keys if LiteLLM can read directly from env. Never log environment variable names/values.

**Unrestricted File Access:**
- Risk: File tools (`read_file`, `write_file`, `edit_file`) allow reading/writing any path user can access via `Path.expanduser()` without validation
- Files: `nanobot/agent/tools/filesystem.py:33-191`
- Current mitigation: Permission errors caught, but no path boundary checking
- Recommendations: Add workspace boundary checks: validate that resolved path is within workspace or explicitly allowed directories. Prevent `../` traversal escapes.

**Shell Command Injection in ExecTool:**
- Risk: `exec` tool uses `asyncio.create_subprocess_shell()` which processes shell metacharacters, enabling command injection if LLM builds commands from untrusted input
- Files: `nanobot/agent/tools/shell.py:46-50`
- Current mitigation: Runs with user's permissions, not elevated privileges
- Recommendations: Default to `asyncio.create_subprocess_exec()` with argv array instead of shell=True. If shell syntax needed, document risks clearly and require explicit opt-in.

**Session Data Contains Conversation History:**
- Risk: Session files stored in plaintext at `~/.nanobot/sessions/` contain full conversation history with potentially sensitive user data
- Files: `nanobot/session/manager.py:136-152`
- Current mitigation: File permissions depend on system umask, no encryption
- Recommendations: Document that users should protect their home directory. Consider encrypting session files or warning users not to include sensitive data.

**No Rate Limiting on Tool Execution:**
- Risk: Agent can spam API calls (web_search, web_fetch) or filesystem operations without throttling
- Files: `nanobot/agent/loop.py:192-198`
- Current mitigation: Max iterations limit (20 default) provides some control
- Recommendations: Add per-tool rate limiting, separate limits for expensive operations (web searches vs file reads)

**Memory Files Unencrypted:**
- Risk: `MEMORY.md` and daily notes stored in plaintext at workspace
- Files: `nanobot/agent/context.py`, `nanobot/agent/memory.py`
- Current mitigation: Stored in workspace directory (typically user-controlled)
- Recommendations: Document security implications. Consider adding optional encryption for sensitive memory.

## Performance Bottlenecks

**Session Manager Full Iteration on List:**
- Problem: `list_sessions()` opens every session file to read first line
- Files: `nanobot/session/manager.py:176-202`
- Cause: Linear O(n) scan through all sessions with file I/O
- Improvement path: Maintain index file with session metadata, or use directory mtime for sorting without opening files

**Message History Unbounded in Memory:**
- Problem: Session message history loaded entirely into memory, no pagination or streaming
- Files: `nanobot/session/manager.py:39-53`, `nanobot/agent/loop.py:153-157`
- Cause: `get_history()` loads all recent messages at once for context, no streaming or chunking
- Impact: Long conversations (weeks of daily chats) load entire history into LLM context
- Improvement path: Implement windowed history with relevance scoring, compress old messages, implement message summarization

**No Caching for Builtin Skills:**
- Problem: Skills summary rebuilt every context build, skill metadata parsed repeatedly
- Files: `nanobot/agent/skills.py:26-57`, `nanobot/agent/context.py:27-70`
- Cause: No memoization of skill metadata or directory listings
- Impact: Repeated regex parsing and file listing on every message
- Improvement path: Cache skill metadata in memory with filesystem watch for invalidation

**Web Fetch Content Not Streamed:**
- Problem: Entire page fetched and stored in memory before truncation
- Files: `nanobot/agent/tools/web.py:96-127`
- Cause: `maxChars` parameter truncates in-memory
- Impact: Large pages loaded entirely before truncation
- Improvement path: Implement streaming fetch with early termination at max_chars

**No Connection Pooling for httpx:**
- Problem: New `AsyncClient()` created per web call, TCP handshakes repeated
- Files: `nanobot/agent/tools/web.py:55,102`
- Cause: `async with httpx.AsyncClient()` creates new connection
- Impact: Latency overhead on each web search/fetch, connection waste
- Improvement path: Share singleton AsyncClient with connection pool across tool instance lifetime

## Fragile Areas

**Telegram Markdown Conversion Regex Chain:**
- Files: `nanobot/channels/telegram.py:16-76`
- Why fragile: 12 sequential regex substitutions without comprehensive test coverage, placeholder markers (`\x00CB`, `\x00IC`) could theoretically appear in actual content
- Safe modification: Add unit tests for all markdown edge cases before changing. Consider using established markdown→HTML library instead of regex.
- Test coverage: No visible test file for telegram.py channel

**CronSchedule Model with Three Mutually Exclusive Schedules:**
- Files: `nanobot/cron/types.py`, `nanobot/cron/service.py:19-39`
- Why fragile: Three schedule types (at_ms, every_ms, expr) stored together, only one valid at runtime. No validation in model.
- Safe modification: Use Python union types or separate classes per schedule type. Add `__post_init__` validation to ensure exactly one schedule type is set.
- Test coverage: Cron type validation not explicitly tested

**Session Key Format Assumption:**
- Files: `nanobot/agent/loop.py:227-235`, `nanobot/session/manager.py:74-76`
- Why fragile: Assumes session key format "channel:chat_id" with single colon, parsing with `split(":", 1)` but assumes structure without validation
- Safe modification: Create `SessionKey` dataclass with channel/chat_id fields, parse from strings in one place. Validate format strictly.
- Test coverage: No tests for malformed session keys

**Subagent Result Announcement Routing:**
- Files: `nanobot/agent/subagent.py:143-162`
- Why fragile: Subagent announces result to `origin_channel:origin_chat_id` embedded in InboundMessage.chat_id field. If format breaks, result goes to wrong destination.
- Safe modification: Use structured data (dataclass) for origin instead of string concatenation. Validate on unpack.
- Test coverage: Subagent routing not explicitly tested

**Tool Registry Late Binding:**
- Files: `nanobot/agent/tools/registry.py`
- Why fragile: Tools registered after creation, easy to forget. If tool definition doesn't match execute() signature, runtime error occurs.
- Safe modification: Use dataclass-based tool definition with schema validation. Type check all execute() signatures at registration time.
- Test coverage: No validation of tool parameter schema

## Scaling Limits

**In-Memory Message Queue:**
- Current capacity: asyncio.Queue unbounded, limited by available memory
- Limit: Large message spikes (thousands of messages in seconds) will exhaust memory
- Scaling path: Implement persistent message queue (Redis, SQLite), batch process messages, add backpressure

**Single Agent Loop Process:**
- Current capacity: One agent loop handles all channels sequentially with 1-second timeout polling
- Limit: High-latency tool calls (long web fetch) block all other channels
- Scaling path: Run multiple agent loop workers, implement work stealing, add thread/process pool

**File-Based Session Storage:**
- Current capacity: Unbounded sessions, one JSONL file per session on disk
- Limit: Millions of sessions create filesystem overhead
- Scaling path: Use database (SQLite, PostgreSQL) for sessions, implement archiving

**WhatsApp Bridge Separate Process:**
- Current capacity: Single WhatsApp session per instance
- Limit: One bridge per machine, no load balancing
- Scaling path: Support multiple bridge instances, add coordination layer

## Dependencies at Risk

**LiteLLM Version Lock:**
- Risk: Tightly coupled to LiteLLM API, provider prefix logic hardcoded for specific providers
- Impact: LiteLLM version bumps or new provider additions require code changes
- Migration plan: Abstract provider detection into plugin system, make prefix logic configurable per provider

**Telegram Library:**
- Risk: `python-telegram-bot` version pinning, API changes break functionality
- Impact: Telegram channel stops working if library major version released
- Migration plan: Vendor long polling logic or use simpler httpx-based Telegram Bot API client

**python-readability:**
- Risk: `readability` library unmaintained (no updates since 2017)
- Impact: Web page extraction may fail on modern websites with new HTML structures
- Migration plan: Consider `trafilatura` or `readability-lxml` as alternatives, add fallback extraction

**WhatsApp-web.js Bridge:**
- Risk: Relies on reverse-engineering Telegram web client, breaks with UI changes
- Impact: WhatsApp channel becomes non-functional without bridge updates
- Migration plan: Evaluate official WhatsApp Business API as alternative (requires enterprise account)

## Missing Critical Features

**No Conversation Context Expiry:**
- Problem: Agent retains full conversation history indefinitely
- Blocks: Can't forget sensitive information users want deleted, memory grows unbounded
- Workaround: Manual session deletion via CLI, but no TTL mechanism

**No Authentication/Authorization:**
- Problem: Anyone with access to config can interact with agent
- Blocks: Can't run in shared or remote environments safely
- Workaround: None - rely on system-level file permissions

**No Audit Logging:**
- Problem: No persistent log of tool execution (files read/written, commands executed)
- Blocks: Can't investigate security incidents or misuse
- Workaround: Shell history and filesystem timestamps provide some evidence

**No Tool Parameter Validation:**
- Problem: Tool schema defined but not validated at runtime
- Blocks: Invalid parameters silently converted or cause cryptic errors
- Workaround: Rely on LLM to generate valid parameters

**No Graceful Shutdown:**
- Problem: No coordinated shutdown of channels, cron, heartbeat, and agent loop
- Blocks: Pending tasks may be lost on SIGTERM
- Workaround: Manual `nanobot gateway stop` command, no persistent queue

## Test Coverage Gaps

**No Tests for Channel Implementations:**
- What's not tested: Telegram message handling, WhatsApp bridge integration, CLI output formatting
- Files: `nanobot/channels/telegram.py`, `nanobot/channels/whatsapp.py`, `nanobot/cli/commands.py`
- Risk: Channel logic changes break silently, text formatting regressions undetected
- Priority: High (user-facing)

**No Tests for Agent Loop Tool Execution:**
- What's not tested: Agent loop iteration, tool call parsing, message building, session persistence
- Files: `nanobot/agent/loop.py`
- Risk: Core message processing broken without detection
- Priority: Critical

**No Tests for Session Management:**
- What's not tested: Session save/load roundtrip, history truncation, cache invalidation
- Files: `nanobot/session/manager.py`
- Risk: Session data corruption, history loss
- Priority: High

**No Tests for Skills System:**
- What's not tested: Skill loading, frontmatter parsing, requirement checking, summary generation
- Files: `nanobot/agent/skills.py`
- Risk: Skill loading silently fails
- Priority: Medium

**No Integration Tests:**
- What's not tested: Multi-component workflows (agent + session + cron), channel-to-agent message flow
- Files: Multiple
- Risk: Component interactions broken without detection
- Priority: High

**No Tests for Error Handling:**
- What's not tested: API failures (Brave, LLM providers), malformed tool responses, timeout behavior
- Files: `nanobot/agent/tools/web.py`, `nanobot/providers/litellm_provider.py`, `nanobot/agent/loop.py`
- Risk: Cascading failures undetected, error recovery untested
- Priority: Medium

---

*Concerns audit: 2026-02-02*
