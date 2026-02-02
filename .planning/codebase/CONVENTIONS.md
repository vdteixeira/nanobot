# Coding Conventions

**Analysis Date:** 2026-02-02

## Naming Patterns

**Files:**
- Module files: lowercase_with_underscores (e.g., `filesystem.py`, `shell.py`, `context.py`)
- Class files: same pattern, no camelCase (e.g., `litellm_provider.py`)
- Directories: lowercase_with_underscores (e.g., `agent/tools/`, `bus/`, `channels/`)

**Functions:**
- lowercase_with_underscores (e.g., `ensure_dir()`, `get_workspace_path()`, `read_long_term()`)
- Private functions: prefix with single underscore `_` (e.g., `_register_default_tools()`, `_get_identity()`)
- Async functions: same pattern (e.g., `async def execute()`, `async def run()`)

**Variables:**
- lowercase_with_underscores for all local and instance variables (e.g., `self.workspace`, `message_tool`, `final_content`)
- Constants: UPPERCASE_WITH_UNDERSCORES (e.g., `BOOTSTRAP_FILES`, `BUILTIN_SKILLS_DIR`)
- Private attributes: prefix with underscore (e.g., `self._cache`, `self._running`)

**Classes:**
- PascalCase (e.g., `ReadFileTool`, `AgentLoop`, `SessionManager`, `ContextBuilder`)
- Abstract base classes: suffix with name (e.g., `LLMProvider`)

**Type Annotations:**
- Use modern Python 3.11+ syntax: `list[str]` instead of `List[str]`, `dict[str, Any]` instead of `Dict[str, Any]`
- Union types: `str | None` instead of `Optional[str]`
- Import `from typing import Any` when needed

## Code Style

**Formatting:**
- Line length: 100 characters (enforced by ruff)
- Indentation: 4 spaces
- No trailing whitespace

**Linting:**
- Tool: `ruff` (configured in pyproject.toml)
- Selected rules: E, F, I, N, W (errors, pyflakes, imports, naming, warnings)
- Ignored: E501 (long lines, see line-length setting)
- Run with: `ruff check nanobot/` and `ruff check --fix nanobot/`

**Async/Await:**
- Use `async def` for coroutines, `await` for awaiting coroutines
- Pattern: catch `asyncio.TimeoutError` explicitly (see `shell.py:54-60`, `loop.py:97-100`)
- Use `asyncio.create_subprocess_shell()` for shell execution with timeout handling

## Import Organization

**Order:**
1. Standard library (abc, dataclasses, pathlib, typing, datetime, json, etc.)
2. Third-party libraries (loguru, typer, pydantic, httpx, rich, etc.)
3. Local imports from nanobot package (relative path imports starting with nanobot.)

**Path Aliases:**
- No path aliases configured. All imports use absolute paths from `nanobot.` package
- Example: `from nanobot.bus.events import InboundMessage, OutboundMessage`
- Local modules within same package: use absolute imports (e.g., `from nanobot.agent.tools.base import Tool`)

**Pattern Example** (from `loop.py:1-22`):
```python
"""Agent loop: the core processing engine."""

import asyncio
import json
from pathlib import Path
from typing import Any

from loguru import logger

from nanobot.bus.events import InboundMessage, OutboundMessage
from nanobot.bus.queue import MessageBus
from nanobot.providers.base import LLMProvider
# ... more imports
```

## Error Handling

**Patterns:**
- Explicit exception handling with specific exception types (not bare `except:`)
- Return error strings from tool executions: `return f"Error: {error_message}"`
- Log errors with loguru: `logger.error(f"Error message: {e}")`
- Try/catch structure: catch specific exceptions (PermissionError, asyncio.TimeoutError, etc.)

**Tool Error Pattern** (from `filesystem.py:33-46`):
```python
async def execute(self, path: str, **kwargs: Any) -> str:
    try:
        # Tool logic
        return content
    except PermissionError:
        return f"Error: Permission denied: {path}"
    except Exception as e:
        return f"Error reading file: {str(e)}"
```

**Agent Loop Pattern** (from `loop.py:103-114`):
```python
try:
    response = await self._process_message(msg)
    if response:
        await self.bus.publish_outbound(response)
except Exception as e:
    logger.error(f"Error processing message: {e}")
    await self.bus.publish_outbound(OutboundMessage(
        channel=msg.channel,
        chat_id=msg.chat_id,
        content=f"Sorry, I encountered an error: {str(e)}"
    ))
```

**Graceful Degradation:**
- Functions return error strings on failure, never raise exceptions to caller
- Session loading returns None on failure: `return None` (see `manager.py:100-134`)
- Long operations catch TimeoutError: `except asyncio.TimeoutError:` (see `shell.py:58-60`)

## Logging

**Framework:** `loguru` (imported as `from loguru import logger`)

**Patterns:**
- Info level: process initiation and completion (e.g., `logger.info("Agent loop started")`)
- Error level: exceptions and failures (e.g., `logger.error(f"Error processing message: {e}")`)
- Debug level: detailed execution info (e.g., `logger.debug(f"Executing tool: {tool_call.name}")`)
- Warning level: recoverable issues (e.g., `logger.warning(f"Failed to load session {key}: {e}")`)

**Usage Examples:**
- `logger.info("Agent loop started")` (from `loop.py:92`)
- `logger.error(f"Error processing message: {e}")` (from `loop.py:108`)
- `logger.debug(f"Executing tool: {tool_call.name} with arguments: {args_str}")` (from `loop.py:194`)

## Comments

**When to Comment:**
- Explain non-obvious logic and decisions
- Document complex algorithms or business rules
- Clarify why a particular approach was chosen over alternatives

**Docstrings (Module Level):**
- Triple-quoted string at top of file: `"""File description."""`
- One-line summary for simple modules
- Example from `filesystem.py:1`: `"""File system tools: read, write, edit."""`

**Docstrings (Functions/Methods):**
- Always include docstrings for public functions and methods
- Format: Triple quotes with summary, Args section, Returns section
- Use Google-style docstrings

**Example** (from `context.py:27-35`):
```python
def build_system_prompt(self, skill_names: list[str] | None = None) -> str:
    """
    Build the system prompt from bootstrap files, memory, and skills.

    Args:
        skill_names: Optional list of skills to include.

    Returns:
        Complete system prompt.
    """
```

**Class Docstrings:**
- Describe purpose and main responsibilities
- Example from `tools/base.py:7-13`:
```python
class Tool(ABC):
    """
    Abstract base class for agent tools.

    Tools are capabilities that the agent can use to interact with
    the environment, such as reading files, executing commands, etc.
    """
```

## Function Design

**Size:** Functions typically 20-60 lines, breaking longer logic into helpers

**Parameters:**
- Use keyword-only args (`**kwargs`) for tool execute() methods to handle variable parameters
- Type hint all parameters
- Use union types: `str | None` instead of Optional

**Return Values:**
- Tools return strings (never exceptions): success messages or error messages
- Regular functions return typed values with None for "not found" cases
- Use tuples for multiple returns: `tuple[str, str]` (see `helpers.py:78-91`)

**Async Functions:**
- Mark as `async def`
- Use `await` for waiting on async calls
- Return appropriate types (not coroutines)

## Module Design

**Exports:**
- Classes and functions used externally should be in the module's public API
- Private helpers: prefix with underscore (e.g., `_load_bootstrap_files()`)
- No explicit `__all__` used, but public/private convention via underscore prefix

**Barrel Files:**
- Not used extensively. Most imports are explicit: `from nanobot.agent.tools.base import Tool`
- Example from `tools/__init__.py`: Minimal re-exports if any

**Module Structure:**
- Docstring at top
- Imports section
- Constants (UPPERCASE)
- Helper functions (prefixed with `_`)
- Main classes/functions
- Async operations properly typed and structured

**Dataclass Usage:**
- Use `@dataclass` for simple data containers (e.g., `ToolCallRequest`, `LLMResponse`)
- Import from dataclasses: `from dataclasses import dataclass, field`
- Use `field(default_factory=...)` for mutable defaults

**Example** (from `base.py:8-27`):
```python
@dataclass
class LLMResponse:
    """Response from an LLM provider."""
    content: str | None
    tool_calls: list[ToolCallRequest] = field(default_factory=list)
    finish_reason: str = "stop"
    usage: dict[str, int] = field(default_factory=dict)

    @property
    def has_tool_calls(self) -> bool:
        """Check if response contains tool calls."""
        return len(self.tool_calls) > 0
```

## Pydantic Model Patterns

**BaseModel Usage:**
- For configuration and data validation
- Import: `from pydantic import BaseModel, Field`
- Use `Field(default_factory=...)` for mutable defaults
- Always specify field defaults

**Example** (from `schema.py:8-12`):
```python
class WhatsAppConfig(BaseModel):
    """WhatsApp channel configuration."""
    enabled: bool = False
    bridge_url: str = "ws://localhost:3001"
    allow_from: list[str] = Field(default_factory=list)
```

**BaseSettings Usage:**
- Extend `BaseSettings` for root config that loads from environment
- Set `env_prefix` and `env_nested_delimiter` in nested Config class
- Use properties to compute derived values

**Example** (from `schema.py:80-117`):
```python
class Config(BaseSettings):
    """Root configuration for nanobot."""
    agents: AgentsConfig = Field(default_factory=AgentsConfig)
    # ...

    @property
    def workspace_path(self) -> Path:
        """Get expanded workspace path."""
        return Path(self.agents.defaults.workspace).expanduser()

    class Config:
        env_prefix = "NANOBOT_"
        env_nested_delimiter = "__"
```

## Type Hints

**General Rules:**
- Always type hint function parameters and return types
- Use `Any` from typing when type is truly unknown
- Use union types: `str | None`, `int | str`
- For collections: `list[str]`, `dict[str, Any]`

**Common Patterns:**
- Tool methods: `async def execute(self, **kwargs: Any) -> str:`
- Path operations: `Path` from pathlib, always expand with `.expanduser()`
- Optional values: `param: str | None = None`
- Callbacks: `Callable[[Type], ReturnType]` (though rarely used, prefer specific types)

## Assertion & Property Usage

**Abstract Properties:**
- Use `@property` with `@abstractmethod` for interface definition
- Always raise NotImplementedError or use `pass` in abstract methods

**Example** (from `tools/base.py:15-31`):
```python
@property
@abstractmethod
def name(self) -> str:
    """Tool name used in function calls."""
    pass

@property
@abstractmethod
def parameters(self) -> dict[str, Any]:
    """JSON Schema for tool parameters."""
    pass
```

**Computed Properties:**
- Use `@property` for computed attributes
- Example: `session_key` property in `InboundMessage` (events.py:20-23)

---

*Convention analysis: 2026-02-02*
