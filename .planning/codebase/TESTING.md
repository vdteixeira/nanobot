# Testing Patterns

**Analysis Date:** 2026-02-02

## Test Framework

**Runner:**
- `pytest` (7.0.0+)
- Config: `pyproject.toml` [tool.pytest.ini_options]
- Async support: `pytest-asyncio` (0.21.0+) with `asyncio_mode = "auto"`

**Assertion Library:**
- Built-in `assert` statements (pytest style)
- No separate assertion library required

**Run Commands:**
```bash
pytest tests/              # Run all tests
pytest tests/ -v           # Run with verbose output
pytest tests/ --tb=short   # Run with short traceback format
pytest tests/ -k test_name # Run specific test by name
pytest --asyncio-mode=auto # Explicit async mode (auto by default in config)
```

**Coverage:**
- No coverage tool currently configured (pytest-cov not in dependencies)
- Coverage target: Not enforced (tool not present)
- To add coverage: Install `pytest-cov` and run `pytest --cov=nanobot`

## Test File Organization

**Location:**
- Tests are co-located: expected in `/tests` directory (currently not created)
- Pattern indicates separation from source code (separate `tests/` directory)

**Naming:**
- Convention: `test_*.py` or `*_test.py` (pytest default discovery pattern)
- Test functions: `test_description_of_test()`
- Test classes: `TestClassName` for organizing related tests

**Structure:**
```
tests/
├── __init__.py
├── test_agent/
│   ├── __init__.py
│   ├── test_loop.py
│   ├── test_tools/
│   │   ├── __init__.py
│   │   ├── test_filesystem.py
│   │   ├── test_shell.py
│   │   └── test_tools.py
│   └── test_context.py
├── test_config/
│   ├── __init__.py
│   └── test_schema.py
├── test_bus/
│   ├── __init__.py
│   ├── test_queue.py
│   └── test_events.py
└── test_session/
    ├── __init__.py
    └── test_manager.py
```

## Test Structure

**Suite Organization:**
```python
# Standard pytest structure
import pytest
from pathlib import Path
from unittest.mock import Mock, AsyncMock, patch

class TestAgentLoop:
    """Tests for the AgentLoop class."""

    @pytest.fixture
    def agent_loop(self):
        """Fixture providing a configured AgentLoop instance."""
        # Setup
        yield agent_loop
        # Cleanup

    def test_should_process_message(self, agent_loop):
        """Test that agent loop processes messages correctly."""
        # Arrange
        msg = InboundMessage(...)

        # Act
        result = await agent_loop._process_message(msg)

        # Assert
        assert result is not None
        assert result.content == "expected"

    @pytest.mark.asyncio
    async def test_async_execution(self, agent_loop):
        """Test async method execution."""
        result = await agent_loop.run()
        assert result is True
```

**Patterns:**
- Use `@pytest.fixture` for test setup and teardown
- Use `yield` in fixtures for cleanup
- Name tests with `test_` prefix describing behavior
- Use Arrange-Act-Assert pattern
- Mark async tests with `@pytest.mark.asyncio` if not using auto mode

## Mocking

**Framework:** `unittest.mock` (Python standard library)

**Patterns:**
```python
from unittest.mock import Mock, AsyncMock, patch, MagicMock, call

# Mocking a simple function
with patch('nanobot.module.function') as mock_func:
    mock_func.return_value = "mocked"
    result = function_that_calls_it()
    assert result == "mocked"
    mock_func.assert_called_once()

# Mocking async function
async_mock = AsyncMock(return_value="result")
result = await async_mock()

# Mocking class method
with patch.object(ClassName, 'method_name') as mock_method:
    mock_method.return_value = "mocked"
    instance = ClassName()
    instance.method_name()
    mock_method.assert_called_once()

# Verify call arguments
mock_func.assert_called_with("arg1", keyword="value")
mock_func.assert_has_calls([call(...), call(...)])
```

**What to Mock:**
- External API calls (LLM providers, web requests)
- File I/O operations (for unit tests; integration tests use temp files)
- Message bus publish/subscribe
- Timer and async operations (for deterministic testing)

**What NOT to Mock:**
- Tool implementations (test actual behavior)
- Configuration loading (use test configs instead)
- Message structure and event types (test actual structures)
- Session and memory management (use temp directories)

## Fixtures and Factories

**Test Data:**
```python
# Fixture for test message
@pytest.fixture
def inbound_message():
    """Factory for InboundMessage test data."""
    return InboundMessage(
        channel="test",
        sender_id="test_user",
        chat_id="test_chat",
        content="Test message",
        media=[]
    )

# Fixture for agent loop with mocked dependencies
@pytest.fixture
async def agent_loop_with_mocks():
    """Agent loop with mocked provider and bus."""
    mock_bus = AsyncMock()
    mock_provider = AsyncMock(spec=LLMProvider)
    workspace = Path("/tmp/test_workspace")

    loop = AgentLoop(
        bus=mock_bus,
        provider=mock_provider,
        workspace=workspace
    )

    yield loop

    # Cleanup
    if workspace.exists():
        shutil.rmtree(workspace)

# Fixture for temporary workspace
@pytest.fixture
def temp_workspace(tmp_path):
    """Create a temporary workspace for testing."""
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    (workspace / "memory").mkdir()
    (workspace / "skills").mkdir()
    return workspace
```

**Location:**
- Fixtures live in `conftest.py` in test root directory for project-wide fixtures
- Local fixtures in test files for test-specific fixtures
- Use `@pytest.fixture` decorator
- Use `tmp_path` built-in fixture for temporary directories

## Coverage

**Requirements:** Not enforced (no coverage tool configured)

**View Coverage:**
```bash
# Install pytest-cov first
pip install pytest-cov

# Generate coverage report
pytest --cov=nanobot --cov-report=html tests/

# View report
open htmlcov/index.html
```

**Current Status:**
- No automated coverage enforcement
- Coverage tool not in dev dependencies
- Recommended targets (if implemented):
  - Unit tests: >= 80% coverage
  - Critical paths: 100% coverage
  - Tools and core agent loop: >= 90% coverage

## Test Types

**Unit Tests:**
- Scope: Individual functions and methods in isolation
- Approach: Mock dependencies, test single responsibility
- Location: `test_tools/`, `test_agent/`, `test_config/`
- Speed: Fast (< 100ms per test)
- Example: Testing `ReadFileTool.execute()` with mocked filesystem

**Integration Tests:**
- Scope: Multiple components working together
- Approach: Real instances but mocked external services
- Location: Could be in `test_integration/` directory (not yet created)
- Speed: Moderate (< 1s per test)
- Example: Testing AgentLoop with real context builder but mocked LLM provider

**E2E Tests:**
- Scope: Full workflows end-to-end
- Framework: Not currently configured (Playwright available but not in test deps)
- Approach: Full agent execution with real services or realistic mocks
- Location: Could be in `test_e2e/` directory
- Speed: Slow (potentially several seconds)
- Example: Full conversation flow from channel to response

## Common Patterns

**Async Testing:**
```python
@pytest.mark.asyncio
async def test_async_tool_execution():
    """Test async tool execution."""
    tool = ReadFileTool()
    result = await tool.execute(path="/tmp/test.txt")
    assert "content" in result or "Error" in result

# Or use pytest-asyncio auto mode (configured)
async def test_without_mark():
    """Auto-marked as async test."""
    await some_async_function()
```

**Error Testing:**
```python
def test_read_nonexistent_file():
    """Test error handling for missing files."""
    tool = ReadFileTool()
    result = await tool.execute(path="/nonexistent/file.txt")
    assert "Error" in result
    assert "File not found" in result

def test_permission_denied():
    """Test permission error handling."""
    tool = ReadFileTool()
    with patch('pathlib.Path.read_text', side_effect=PermissionError):
        result = await tool.execute(path="/protected/file.txt")
        assert "Permission denied" in result
```

**Mocking External Services:**
```python
@pytest.mark.asyncio
async def test_agent_with_mocked_llm():
    """Test agent loop with mocked LLM provider."""
    # Setup
    mock_provider = AsyncMock(spec=LLMProvider)
    mock_response = LLMResponse(
        content="Agent response",
        tool_calls=[],
        finish_reason="stop"
    )
    mock_provider.chat.return_value = mock_response

    # Create agent with mock
    loop = AgentLoop(
        bus=AsyncMock(),
        provider=mock_provider,
        workspace=Path("/tmp")
    )

    # Act
    result = await loop.process_direct("Test message")

    # Assert
    assert "Agent response" in result
    mock_provider.chat.assert_called_once()
```

**Testing File Operations:**
```python
@pytest.mark.asyncio
async def test_write_file(tmp_path):
    """Test file writing with temporary directory."""
    # Use tmp_path fixture for isolated file operations
    test_file = tmp_path / "test.txt"
    tool = WriteFileTool()

    # Act
    result = await tool.execute(
        path=str(test_file),
        content="Test content"
    )

    # Assert
    assert "Successfully wrote" in result
    assert test_file.read_text() == "Test content"
```

**Testing Message Bus:**
```python
@pytest.mark.asyncio
async def test_message_bus_publish():
    """Test message bus publishing."""
    from nanobot.bus.queue import MessageBus
    from nanobot.bus.events import OutboundMessage

    bus = MessageBus()

    # Subscribe to outbound messages
    messages = []
    async def collect(msg):
        messages.append(msg)

    bus.subscribe_outbound("test_channel", collect)

    # Publish
    outbound = OutboundMessage(
        channel="test_channel",
        chat_id="123",
        content="Test"
    )
    await bus.publish_outbound(outbound)

    # Assert
    assert len(messages) == 1
    assert messages[0].content == "Test"
```

## Testing Guidelines

**Before Writing Tests:**
1. Understand the function/class contract
2. Identify happy path and error cases
3. Determine what to mock vs. test with real instances
4. Plan fixture setup and cleanup

**During Test Writing:**
1. Use descriptive test names (what behavior is being tested)
2. Follow Arrange-Act-Assert pattern
3. Keep tests small and focused (one assertion ideally)
4. Use fixtures for shared setup
5. Mock external dependencies
6. Verify side effects (logger calls, bus publishes)

**Test Isolation:**
- Each test should be independent
- Use fixtures with cleanup (yield pattern)
- Use tmp_path for file operations
- Mock time-dependent operations
- Don't rely on test execution order

**Debugging Tests:**
```bash
# Run single test with verbose output
pytest tests/test_file.py::TestClass::test_method -vv

# Run with print statements visible
pytest tests/test_file.py -s

# Drop into debugger on failure
pytest tests/test_file.py --pdb

# Show local variables on failure
pytest tests/test_file.py -l
```

---

*Testing analysis: 2026-02-02*
