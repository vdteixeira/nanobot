"""Confirmation system for write operations."""

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any
from uuid import uuid4

from loguru import logger

if TYPE_CHECKING:
    from nanobot.agent.tools.composio.preview import PreviewGenerator


@dataclass
class PendingConfirmation:
    """
    Represents a confirmation awaiting user approval.

    Tracks all details needed to execute the action once approved.
    """

    id: str
    tool_name: str
    arguments: dict[str, Any]
    channel: str
    chat_id: str
    tool_instance: Any  # Reference to ComposioTool
    timeout_minutes: int = 10
    created_at: datetime = field(default_factory=datetime.now)
    expires_at: datetime = field(init=False)

    def __post_init__(self) -> None:
        """Compute expiration time from timeout."""
        self.expires_at = self.created_at + timedelta(minutes=self.timeout_minutes)

    @property
    def is_expired(self) -> bool:
        """Check if confirmation has expired."""
        return datetime.now() > self.expires_at

    @property
    def session_key(self) -> str:
        """Get session key for grouping confirmations."""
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

    def __init__(
        self,
        preview_generator: "PreviewGenerator",
        timeout_minutes: int = 10
    ) -> None:
        """
        Initialize the confirmation manager.

        Args:
            preview_generator: Generator for human-readable action previews.
            timeout_minutes: How long confirmations remain valid.
        """
        self._pending: dict[str, PendingConfirmation] = {}
        self._preview_generator = preview_generator
        self._timeout_minutes = timeout_minutes
        self._cleanup_task: asyncio.Task[None] | None = None

    async def start(self) -> None:
        """Start background cleanup task."""
        if self._cleanup_task is None:
            self._cleanup_task = asyncio.create_task(self._cleanup_loop())
            logger.debug("Confirmation manager started")

    async def stop(self) -> None:
        """Stop background cleanup task."""
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
            self._cleanup_task = None
            logger.debug("Confirmation manager stopped")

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

        Args:
            tool_name: Name of the tool to execute.
            arguments: Tool execution arguments.
            channel: Channel the request came from.
            chat_id: Chat ID within the channel.
            tool_instance: Reference to the actual tool for execution.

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
            tool_instance=tool_instance,
            timeout_minutes=self._timeout_minutes
        )

        self._pending[confirmation_id] = confirmation
        logger.debug(f"Created confirmation {confirmation_id} for {tool_name}")
        return confirmation_id

    async def generate_preview(self, confirmation_id: str) -> str:
        """
        Generate human-readable preview of pending action.

        Args:
            confirmation_id: ID of the confirmation to preview.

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
        timeout_str = self._format_timeout(confirmation)
        return f"""{preview}

(Confirmation ID: {confirmation_id}, expires in {timeout_str})"""

    async def approve(self, confirmation_id: str) -> dict[str, Any]:
        """
        Approve and execute a pending confirmation.

        Args:
            confirmation_id: ID of the confirmation to approve.

        Returns:
            Execution result from tool.
        """
        confirmation = self._pending.get(confirmation_id)
        if not confirmation:
            return {"success": False, "error": "Confirmation not found or already processed"}

        if confirmation.is_expired:
            del self._pending[confirmation_id]
            return {"success": False, "error": "Confirmation expired"}

        # Execute the tool
        try:
            result = await confirmation.tool_instance.execute(**confirmation.arguments)
            del self._pending[confirmation_id]
            logger.info(f"Confirmation {confirmation_id} approved and executed")
            return {"success": True, "result": result}
        except Exception as e:
            del self._pending[confirmation_id]
            logger.error(f"Confirmation {confirmation_id} execution failed: {e}")
            return {"success": False, "error": str(e)}

    async def reject(self, confirmation_id: str) -> dict[str, Any]:
        """
        Reject and discard a pending confirmation.

        Args:
            confirmation_id: ID of the confirmation to reject.

        Returns:
            Confirmation of rejection.
        """
        confirmation = self._pending.get(confirmation_id)
        if not confirmation:
            return {"success": False, "error": "Confirmation not found"}

        del self._pending[confirmation_id]
        logger.info(f"Confirmation {confirmation_id} rejected")
        return {"success": True, "message": "Action cancelled"}

    def get_pending_for_session(self, session_key: str) -> list[PendingConfirmation]:
        """
        Get all pending confirmations for a session.

        Args:
            session_key: Session identifier (channel:chat_id).

        Returns:
            List of pending confirmations, oldest first.
        """
        pending = [
            c for c in self._pending.values()
            if c.session_key == session_key and not c.is_expired
        ]
        return sorted(pending, key=lambda c: c.created_at)

    def _format_timeout(self, confirmation: PendingConfirmation) -> str:
        """Format time remaining until expiration."""
        remaining = confirmation.expires_at - datetime.now()
        minutes = max(0, int(remaining.total_seconds() / 60))
        if minutes == 0:
            seconds = max(0, int(remaining.total_seconds()))
            return f"{seconds} seconds"
        return f"{minutes} minute{'s' if minutes != 1 else ''}"

    async def _cleanup_loop(self) -> None:
        """Background task to clean up expired confirmations."""
        while True:
            try:
                await asyncio.sleep(60)  # Check every minute
                expired_ids = [
                    conf_id for conf_id, conf in self._pending.items()
                    if conf.is_expired
                ]
                for conf_id in expired_ids:
                    del self._pending[conf_id]
                    logger.debug(f"Expired confirmation {conf_id} removed")
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Confirmation cleanup error: {e}")
