"""Async client wrapper for Composio SDK."""

import asyncio
from typing import Any

from composio import Composio
from loguru import logger


class ComposioClient:
    """
    Async wrapper for Composio SDK.

    Provides nanobot-specific functionality around the Composio client,
    including tool discovery and action execution.

    Uses asyncio.to_thread() to wrap synchronous Composio SDK calls.
    The Composio SDK (v0.11.0) uses synchronous methods, so we need to
    run them in a thread pool to avoid blocking the async event loop.
    """

    _instance: "ComposioClient | None" = None

    def __init__(self, api_key: str):
        """
        Initialize the Composio client.

        Args:
            api_key: Composio API key from config.
        """
        self._client = Composio(api_key=api_key)
        self._api_key = api_key
        logger.debug("ComposioClient initialized")

    @classmethod
    def get_instance(cls, api_key: str) -> "ComposioClient":
        """
        Get or create singleton instance.

        Args:
            api_key: Composio API key.

        Returns:
            The ComposioClient singleton.
        """
        if cls._instance is None:
            cls._instance = cls(api_key)
        return cls._instance

    @classmethod
    def reset_instance(cls) -> None:
        """Reset the singleton instance (for testing)."""
        cls._instance = None

    async def get_tools(self, user_id: str, apps: list[str]) -> list[dict[str, Any]]:
        """
        Get available tool definitions for specified apps.

        Args:
            user_id: User identifier for entity-based auth.
            apps: List of app names (e.g., ["gmail", "slack"]).

        Returns:
            List of tool definitions with name, description, parameters.
        """
        try:
            # Run synchronous method in thread pool
            tools = await asyncio.to_thread(
                self._client.tools.get, user_id=user_id, toolkits=apps
            )
            logger.debug(f"Retrieved {len(tools)} tools for user {user_id}, apps {apps}")
            return tools
        except Exception as e:
            logger.error(f"Failed to get tools: {e}")
            return []

    async def execute_action(
        self, user_id: str, action: str, params: dict[str, Any]
    ) -> dict[str, Any]:
        """
        Execute a Composio action.

        Args:
            user_id: User identifier for entity-based auth.
            action: Action name (e.g., "GMAIL_GET_MESSAGES").
            params: Action parameters.

        Returns:
            Action result dictionary.
        """
        try:
            logger.debug(f"Executing action {action} for user {user_id}")
            # Run synchronous method in thread pool
            result = await asyncio.to_thread(
                self._client.tools.execute,
                user_id=user_id,
                action=action,
                params=params,
            )
            logger.debug(f"Action {action} completed successfully")
            return result
        except Exception as e:
            logger.error(f"Action {action} failed: {e}")
            return {"error": str(e), "success": False}

    async def get_connections(self, user_id: str) -> list[dict[str, Any]]:
        """
        Get all OAuth connections for a user.

        Args:
            user_id: User identifier.

        Returns:
            List of connection info dictionaries.
        """
        try:
            # Run synchronous method in thread pool
            # Note: API method may vary - entities.get_connections or similar
            connections = await asyncio.to_thread(
                self._client.client.connected_accounts.get,
                entity_id=user_id,
            )
            return connections
        except Exception as e:
            logger.error(f"Failed to get connections: {e}")
            return []

    async def initiate_connection(
        self, user_id: str, app: str, redirect_url: str | None = None
    ) -> dict[str, Any]:
        """
        Initiate OAuth connection for an app.

        Args:
            user_id: User identifier.
            app: App name (e.g., "gmail").
            redirect_url: Optional OAuth redirect URL.

        Returns:
            Connection initiation result with redirect_url if needed.
        """
        try:
            # Run synchronous method in thread pool
            result = await asyncio.to_thread(
                self._client.client.connected_accounts.initiate,
                entity_id=user_id,
                integration=app.upper(),
                redirect_url=redirect_url,
            )
            return result
        except Exception as e:
            logger.error(f"Failed to initiate connection for {app}: {e}")
            return {"error": str(e), "success": False}

    @property
    def client(self) -> Composio:
        """Access the underlying Composio client."""
        return self._client
