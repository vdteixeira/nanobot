"""OAuth management tools for Composio integrations."""

from typing import Any

from loguru import logger

from nanobot.agent.tools.base import Tool
from nanobot.agent.tools.composio.client import ComposioClient
from nanobot.agent.tools.composio.types import ComposioApp, ConnectionStatus


class ComposioConnectTool(Tool):
    """
    Tool for initiating OAuth connection to external apps.

    Satisfies INFRA-03: OAuth flow to connect accounts via Composio.
    """

    def __init__(self, client: ComposioClient, user_id: str):
        """
        Initialize the connect tool.

        Args:
            client: ComposioClient instance.
            user_id: User identifier for entity-based auth.
        """
        self._client = client
        self._user_id = user_id

    @property
    def name(self) -> str:
        return "composio_connect"

    @property
    def description(self) -> str:
        return """Connect an external account (Gmail, Slack, Trello, Google Calendar) via OAuth.
Returns a URL for the user to complete authentication.
After visiting the URL and granting permissions, the account will be connected."""

    @property
    def parameters(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "app": {
                    "type": "string",
                    "enum": [app.value for app in ComposioApp],
                    "description": "The app to connect: gmail, slack, trello, or googlecalendar"
                }
            },
            "required": ["app"]
        }

    async def execute(self, app: str) -> str:
        """Initiate OAuth connection."""
        try:
            # Normalize app name
            app_normalized = app.lower().strip()

            # Validate app
            valid_apps = [a.value for a in ComposioApp]
            if app_normalized not in valid_apps:
                return f"Invalid app '{app}'. Valid options: {', '.join(valid_apps)}"

            logger.info(f"Initiating OAuth connection for {app_normalized}")

            result = await self._client.initiate_connection(
                user_id=self._user_id,
                app=app_normalized,
                redirect_url=None  # Composio provides default
            )

            if "error" in result:
                return f"Failed to initiate connection: {result['error']}"

            # Extract redirect URL from result
            redirect_url = result.get("redirect_url") or result.get("redirectUrl") or result.get("url")

            if redirect_url:
                return f"""To connect {app_normalized}, please visit this URL:

{redirect_url}

After granting permissions, the account will be connected and you can start using {app_normalized} features."""
            else:
                # Check if already connected
                if result.get("status") == "ACTIVE" or result.get("connected"):
                    return f"{app_normalized} is already connected!"
                return f"Connection initiated for {app_normalized}. Please check your Composio dashboard."

        except Exception as e:
            error_msg = f"Error connecting {app}: {str(e)}"
            logger.error(error_msg)
            return error_msg


class ComposioStatusTool(Tool):
    """
    Tool for checking connection status of external apps.

    Satisfies INFRA-05: Command to see status of connected accounts.
    """

    def __init__(self, client: ComposioClient, user_id: str):
        """
        Initialize the status tool.

        Args:
            client: ComposioClient instance.
            user_id: User identifier for entity-based auth.
        """
        self._client = client
        self._user_id = user_id

    @property
    def name(self) -> str:
        return "composio_status"

    @property
    def description(self) -> str:
        return """Check the connection status of external accounts.
Shows which apps (Gmail, Slack, Trello, Google Calendar) are connected and their status."""

    @property
    def parameters(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "app": {
                    "type": "string",
                    "enum": [app.value for app in ComposioApp] + ["all"],
                    "description": "Specific app to check, or 'all' for all apps (default: all)"
                }
            },
            "required": []
        }

    async def execute(self, app: str = "all") -> str:
        """Check connection status."""
        try:
            connections = await self._client.get_connections(self._user_id)

            if not connections:
                return """No apps are currently connected.

To connect an app, you can say things like:
- "Connect my Gmail account"
- "Connect Slack"
- "Connect Trello"
- "Connect Google Calendar"
"""

            # Filter by app if specified
            app_normalized = app.lower().strip()
            if app_normalized != "all":
                connections = [c for c in connections if c.get("app", "").lower() == app_normalized]
                if not connections:
                    return f"{app} is not connected. Say 'connect {app}' to set it up."

            # Format status output
            status_lines = ["**Connected Accounts:**\n"]
            for conn in connections:
                app_name = conn.get("app", "Unknown")
                status = conn.get("status", "unknown")
                connected_at = conn.get("connected_at", conn.get("createdAt", ""))

                # Status emoji
                if status.upper() == "ACTIVE":
                    emoji = "green_circle"
                    status_text = "Connected"
                elif status.upper() == "EXPIRED":
                    emoji = "yellow_circle"
                    status_text = "Expired (reconnect needed)"
                else:
                    emoji = "red_circle"
                    status_text = status

                status_lines.append(f"- **{app_name}**: {status_text}")
                if connected_at:
                    status_lines.append(f"  (since {connected_at[:10]})")

            return "\n".join(status_lines)

        except Exception as e:
            error_msg = f"Error checking status: {str(e)}"
            logger.error(error_msg)
            return error_msg


class ComposioDisconnectTool(Tool):
    """
    Tool for disconnecting external app accounts.

    Satisfies INFRA-04: Command to disconnect accounts.
    """

    def __init__(self, client: ComposioClient, user_id: str):
        """
        Initialize the disconnect tool.

        Args:
            client: ComposioClient instance.
            user_id: User identifier for entity-based auth.
        """
        self._client = client
        self._user_id = user_id

    @property
    def name(self) -> str:
        return "composio_disconnect"

    @property
    def description(self) -> str:
        return """Disconnect an external account (Gmail, Slack, Trello, Google Calendar).
This revokes access and removes the connection."""

    @property
    def parameters(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "app": {
                    "type": "string",
                    "enum": [app.value for app in ComposioApp],
                    "description": "The app to disconnect: gmail, slack, trello, or googlecalendar"
                }
            },
            "required": ["app"]
        }

    async def execute(self, app: str) -> str:
        """Disconnect an app."""
        try:
            app_normalized = app.lower().strip()

            # Validate app
            valid_apps = [a.value for a in ComposioApp]
            if app_normalized not in valid_apps:
                return f"Invalid app '{app}'. Valid options: {', '.join(valid_apps)}"

            logger.info(f"Disconnecting {app_normalized} for user {self._user_id}")

            # Note: Exact API may vary - this is the expected pattern
            # Will be validated during testing
            try:
                await self._client.client.entities.delete_connection(
                    entity_id=self._user_id,
                    app_name=app_normalized.upper()
                )
            except AttributeError:
                # Alternative API pattern
                connections = await self._client.get_connections(self._user_id)
                conn = next((c for c in connections if c.get("app", "").lower() == app_normalized), None)
                if conn and "id" in conn:
                    await self._client.client.connections.delete(connection_id=conn["id"])
                else:
                    return f"{app} is not currently connected."

            return f"Successfully disconnected {app_normalized}. You can reconnect anytime by saying 'connect {app_normalized}'."

        except Exception as e:
            error_msg = f"Error disconnecting {app}: {str(e)}"
            logger.error(error_msg)
            return error_msg
