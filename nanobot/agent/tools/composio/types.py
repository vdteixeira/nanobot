"""Type definitions for Composio integration."""

from enum import Enum
from typing import TypedDict


class ComposioApp(str, Enum):
    """Supported Composio applications."""
    GMAIL = "gmail"
    SLACK = "slack"
    TRELLO = "trello"
    GOOGLE_CALENDAR = "googlecalendar"


class ComposioActionType(str, Enum):
    """Classification of Composio actions."""
    READ = "read"
    WRITE = "write"


class ConnectionStatus(str, Enum):
    """OAuth connection status."""
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    EXPIRED = "expired"
    PENDING = "pending"


class ConnectionInfo(TypedDict):
    """Information about a connected app."""
    app: str
    status: ConnectionStatus
    connected_at: str | None
    expires_at: str | None


class ActionResult(TypedDict):
    """Result from executing a Composio action."""
    success: bool
    data: dict | list | str | None
    error: str | None


class ConfirmationState(str, Enum):
    """State of a pending confirmation."""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"
