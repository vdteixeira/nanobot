"""Factory for creating Composio tool wrappers."""

from typing import Any

from loguru import logger

from nanobot.agent.tools.composio.client import ComposioClient
from nanobot.agent.tools.composio.tool import ComposioTool
from nanobot.agent.tools.composio.types import ComposioActionType


class ComposioToolFactory:
    """
    Factory for discovering and creating Composio tool wrappers.

    Discovers available actions from Composio SDK and creates
    ComposioTool instances for each action.
    """

    # Keywords indicating write actions
    WRITE_KEYWORDS = ["send", "create", "update", "delete", "move", "post", "add", "remove"]

    @classmethod
    async def create_tools_for_apps(
        cls,
        client: ComposioClient,
        user_id: str,
        apps: list[str],
        read_only: bool = True
    ) -> list[ComposioTool]:
        """
        Discover and wrap Composio actions for specified apps.

        Args:
            client: ComposioClient instance.
            user_id: User identifier for entity-based auth.
            apps: List of app names (e.g., ["gmail", "slack"]).
            read_only: If True, only include read actions (Phase 1).

        Returns:
            List of ComposioTool instances ready for registration.
        """
        tools: list[ComposioTool] = []
        total_discovered = 0
        total_filtered = 0

        for app in apps:
            try:
                # Get all actions for this app
                actions = await client.get_tools(user_id=user_id, apps=[app])
                total_discovered += len(actions)

                for action in actions:
                    action_name = action.get("name", "")
                    if not action_name:
                        continue

                    # Filter write actions if read_only mode
                    if read_only and cls._is_write_action(action_name):
                        total_filtered += 1
                        logger.debug(f"Filtered write action: {action_name}")
                        continue

                    # Create tool wrapper
                    tool = ComposioTool(
                        client=client,
                        action_name=action_name,
                        action_schema=action,
                        user_id=user_id
                    )
                    tools.append(tool)

            except Exception as e:
                logger.warning(f"Failed to get tools for {app}: {e}")
                continue

        logger.info(
            f"Created {len(tools)} Composio tools "
            f"(discovered: {total_discovered}, filtered: {total_filtered})"
        )
        return tools

    @classmethod
    def _is_write_action(cls, action_name: str) -> bool:
        """
        Determine if action is a write operation.

        Args:
            action_name: Composio action name.

        Returns:
            True if action modifies data.
        """
        action_lower = action_name.lower()
        return any(keyword in action_lower for keyword in cls.WRITE_KEYWORDS)

    @classmethod
    async def get_available_actions(
        cls,
        client: ComposioClient,
        user_id: str,
        app: str
    ) -> list[dict[str, Any]]:
        """
        Get list of available actions for an app (for discovery/debugging).

        Args:
            client: ComposioClient instance.
            user_id: User identifier.
            app: App name.

        Returns:
            List of action info dicts with name and type.
        """
        actions = await client.get_tools(user_id=user_id, apps=[app])
        return [
            {
                "name": a.get("name", ""),
                "type": "write" if cls._is_write_action(a.get("name", "")) else "read",
                "description": a.get("description", "")[:100]
            }
            for a in actions
        ]
