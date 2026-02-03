"""Tool wrapper for individual Composio actions."""

import json
import re
from typing import Any

from loguru import logger

from nanobot.agent.tools.base import Tool
from nanobot.agent.tools.composio.client import ComposioClient
from nanobot.agent.tools.composio.types import ComposioActionType


class ComposioTool(Tool):
    """
    Wraps a single Composio action as a nanobot Tool.

    Handles:
    - Schema normalization for OpenAI function calling
    - Friendly name generation from verbose Composio names
    - Action classification (read vs write)
    - Result formatting for LLM consumption
    """

    # Keywords indicating write actions (for Phase 2 confirmation flow)
    WRITE_KEYWORDS = ["send", "create", "update", "delete", "move", "post", "add", "remove"]

    def __init__(
        self,
        client: ComposioClient,
        action_name: str,
        action_schema: dict[str, Any],
        user_id: str
    ):
        """
        Initialize a ComposioTool.

        Args:
            client: ComposioClient instance for executing actions.
            action_name: Composio action name (e.g., "GMAIL_GET_MESSAGES").
            action_schema: Schema dict with description and parameters.
            user_id: User identifier for entity-based auth.
        """
        self._client = client
        self._action_name = action_name
        self._schema = action_schema
        self._user_id = user_id
        self._action_type = self._classify_action(action_name)

    @property
    def name(self) -> str:
        """
        Tool name used in function calls.

        Converts GMAIL_GET_MESSAGES to gmail_get_messages for LLM friendliness.
        """
        return self._friendly_name(self._action_name)

    @property
    def description(self) -> str:
        """Description of what the tool does."""
        return self._schema.get("description", f"Execute {self._action_name}")

    @property
    def parameters(self) -> dict[str, Any]:
        """
        JSON Schema for tool parameters.

        Normalizes Composio schema to OpenAI function calling format.
        """
        raw_params = self._schema.get("parameters", {})
        return self._normalize_schema(raw_params)

    @property
    def action_type(self) -> ComposioActionType:
        """Whether this is a read or write action."""
        return self._action_type

    @property
    def requires_confirmation(self) -> bool:
        """Whether this action should require user confirmation (Phase 2)."""
        return self._action_type == ComposioActionType.WRITE

    @property
    def composio_action_name(self) -> str:
        """The original Composio action name."""
        return self._action_name

    async def execute(self, **kwargs: Any) -> str:
        """
        Execute the Composio action.

        Args:
            **kwargs: Tool parameters from LLM.

        Returns:
            Formatted result string for LLM consumption.
        """
        try:
            logger.debug(f"Executing {self.name} with params: {kwargs}")

            result = await self._client.execute_action(
                user_id=self._user_id,
                action=self._action_name,
                params=kwargs
            )

            return self._format_result(result)
        except Exception as e:
            error_msg = f"Error executing {self.name}: {str(e)}"
            logger.error(error_msg)
            return error_msg

    def _friendly_name(self, composio_name: str) -> str:
        """
        Convert Composio action name to friendly tool name.

        Examples:
            GMAIL_GET_MESSAGES -> gmail_get_messages
            SLACK_SEND_MESSAGE -> slack_send_message
            TRELLO_GET_BOARD_LISTS -> trello_get_board_lists
        """
        return composio_name.lower()

    def _classify_action(self, action_name: str) -> ComposioActionType:
        """
        Classify action as read or write.

        Write actions will require confirmation in Phase 2.
        """
        action_lower = action_name.lower()
        if any(keyword in action_lower for keyword in self.WRITE_KEYWORDS):
            return ComposioActionType.WRITE
        return ComposioActionType.READ

    def _normalize_schema(self, schema: dict[str, Any]) -> dict[str, Any]:
        """
        Normalize Composio schema to OpenAI function calling format.

        Handles:
        - Missing "type" field (defaults to "object")
        - Missing "required" array
        - Property type normalization
        - Description sanitization
        """
        normalized = {
            "type": schema.get("type", "object"),
            "properties": {},
        }

        # Copy properties with normalization
        properties = schema.get("properties", {})
        for prop_name, prop_schema in properties.items():
            normalized["properties"][prop_name] = self._normalize_property(prop_schema)

        # Ensure required array exists
        if "required" in schema:
            normalized["required"] = schema["required"]
        else:
            # Default: no required params (LLM decides)
            normalized["required"] = []

        return normalized

    def _normalize_property(self, prop_schema: dict[str, Any]) -> dict[str, Any]:
        """Normalize a single property schema."""
        normalized = {}

        # Type is required
        prop_type = prop_schema.get("type", "string")
        normalized["type"] = prop_type

        # Description
        if "description" in prop_schema:
            # Clean up description for LLM
            desc = prop_schema["description"]
            # Remove excessive whitespace
            desc = re.sub(r'\s+', ' ', desc).strip()
            normalized["description"] = desc

        # Enum values
        if "enum" in prop_schema:
            normalized["enum"] = prop_schema["enum"]

        # Default value (as hint in description)
        if "default" in prop_schema and "description" in normalized:
            normalized["description"] += f" (default: {prop_schema['default']})"

        # Nested object
        if prop_type == "object" and "properties" in prop_schema:
            normalized["properties"] = {
                k: self._normalize_property(v)
                for k, v in prop_schema["properties"].items()
            }

        # Array items
        if prop_type == "array" and "items" in prop_schema:
            normalized["items"] = self._normalize_property(prop_schema["items"])

        return normalized

    def _format_result(self, result: dict[str, Any]) -> str:
        """
        Format Composio result for LLM consumption.

        Converts dict results to readable strings.
        """
        if isinstance(result, dict):
            # Check for error
            if "error" in result:
                return f"Error: {result['error']}"

            # Check for common data patterns
            if "data" in result:
                data = result["data"]
                if isinstance(data, list):
                    if len(data) == 0:
                        return "No results found."
                    # Format list results
                    return json.dumps(data, indent=2, ensure_ascii=False)
                return json.dumps(data, indent=2, ensure_ascii=False)

            # Generic dict result
            return json.dumps(result, indent=2, ensure_ascii=False)

        if isinstance(result, list):
            if len(result) == 0:
                return "No results found."
            return json.dumps(result, indent=2, ensure_ascii=False)

        return str(result)

    def __repr__(self) -> str:
        return f"ComposioTool({self.name}, type={self._action_type.value})"
