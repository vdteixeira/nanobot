"""Composio integration for nanobot - external productivity tools."""

from nanobot.agent.tools.composio.client import ComposioClient
from nanobot.agent.tools.composio.factory import ComposioToolFactory
from nanobot.agent.tools.composio.tool import ComposioTool
from nanobot.agent.tools.composio.types import (
    ActionResult,
    ComposioActionType,
    ComposioApp,
    ConnectionInfo,
    ConnectionStatus,
)
from nanobot.agent.tools.composio.auth_tool import (
    ComposioConnectTool,
    ComposioStatusTool,
    ComposioDisconnectTool,
)

__all__ = [
    # Types
    "ComposioApp",
    "ComposioActionType",
    "ConnectionStatus",
    "ConnectionInfo",
    "ActionResult",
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
