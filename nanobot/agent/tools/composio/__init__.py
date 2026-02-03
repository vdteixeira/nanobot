"""Composio integration for nanobot - external productivity tools."""

from nanobot.agent.tools.composio.auth_tool import (
    ComposioConnectTool,
    ComposioDisconnectTool,
    ComposioStatusTool,
)
from nanobot.agent.tools.composio.client import ComposioClient
from nanobot.agent.tools.composio.confirmation import (
    ConfirmationManager,
    PendingConfirmation,
)
from nanobot.agent.tools.composio.factory import ComposioToolFactory
from nanobot.agent.tools.composio.preview import PreviewGenerator
from nanobot.agent.tools.composio.tool import ComposioTool
from nanobot.agent.tools.composio.types import (
    ActionResult,
    ComposioActionType,
    ComposioApp,
    ConfirmationState,
    ConnectionInfo,
    ConnectionStatus,
)

__all__ = [
    # Types
    "ComposioApp",
    "ComposioActionType",
    "ConnectionStatus",
    "ConnectionInfo",
    "ActionResult",
    "ConfirmationState",
    # Confirmation System
    "ConfirmationManager",
    "PendingConfirmation",
    "PreviewGenerator",
    # Client
    "ComposioClient",
    # Tool
    "ComposioTool",
    # Factory
    "ComposioToolFactory",
    # Auth Tools
    "ComposioConnectTool",
    "ComposioStatusTool",
    "ComposioDisconnectTool",
]
