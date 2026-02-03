"""Preview generation for write action confirmations."""

from typing import Any


class PreviewGenerator:
    """
    Generates human-readable previews of tool actions.

    Uses tool-specific formatting logic to create clear,
    concise descriptions of what will happen.
    """

    async def generate(self, tool_name: str, arguments: dict[str, Any]) -> str:
        """
        Generate preview for a tool action.

        Args:
            tool_name: Name of the tool to execute.
            arguments: Tool execution arguments.

        Returns:
            Human-readable preview text.
        """
        # Route to tool-specific preview generator
        preview_method = getattr(self, f"_preview_{tool_name}", None)
        if preview_method:
            return await preview_method(arguments)

        # Fallback: generic preview
        return self._generic_preview(tool_name, arguments)

    async def _preview_gmail_send_message(self, args: dict[str, Any]) -> str:
        """Preview for sending Gmail."""
        to = args.get("to", "unknown")
        subject = args.get("subject", "No subject")
        body = args.get("body", "")
        body_preview = body[:100] + "..." if len(body) > 100 else body

        return f"""**Send Email via Gmail**
To: {to}
Subject: {subject}
Body: {body_preview if body_preview else "(empty)"}"""

    async def _preview_gmail_reply_to_email(self, args: dict[str, Any]) -> str:
        """Preview for replying to Gmail."""
        thread_id = args.get("thread_id", args.get("threadId", "unknown"))
        body = args.get("body", "")
        body_preview = body[:100] + "..." if len(body) > 100 else body

        return f"""**Reply to Email via Gmail**
Thread: {thread_id}
Reply: {body_preview if body_preview else "(empty)"}"""

    async def _preview_trello_create_card(self, args: dict[str, Any]) -> str:
        """Preview for creating Trello card."""
        name = args.get("name", "Untitled")
        list_id = args.get("idList", args.get("list_id", "unknown list"))
        desc = args.get("desc", args.get("description", ""))
        desc_preview = desc[:80] + "..." if len(desc) > 80 else desc

        return f"""**Create Trello Card**
Name: {name}
List: {list_id}
{f"Description: {desc_preview}" if desc_preview else "No description"}"""

    async def _preview_trello_move_card(self, args: dict[str, Any]) -> str:
        """Preview for moving Trello card."""
        card_id = args.get("card_id", args.get("idCard", "unknown"))
        to_list = args.get("idList", args.get("list_id", "unknown"))

        return f"""**Move Trello Card**
Card: {card_id}
To list: {to_list}"""

    async def _preview_slack_send_message(self, args: dict[str, Any]) -> str:
        """Preview for sending Slack message."""
        channel = args.get("channel", "unknown")
        text = args.get("text", "")
        text_preview = text[:200] + "..." if len(text) > 200 else text

        return f"""**Send Slack Message**
Channel: {channel}
Message: {text_preview if text_preview else "(empty)"}"""

    async def _preview_slack_set_status(self, args: dict[str, Any]) -> str:
        """Preview for setting Slack status."""
        status_text = args.get("status_text", args.get("text", ""))
        emoji = args.get("status_emoji", args.get("emoji", ""))

        return f"""**Set Slack Status**
Status: {status_text if status_text else "(clear status)"}
{f"Emoji: {emoji}" if emoji else ""}"""

    async def _preview_googlecalendar_create_event(self, args: dict[str, Any]) -> str:
        """Preview for creating calendar event."""
        summary = args.get("summary", args.get("title", "Untitled event"))
        start = args.get("start", {})
        end = args.get("end", {})
        location = args.get("location", "")

        start_time = start.get("dateTime", start.get("date", "unknown time"))
        end_time = end.get("dateTime", end.get("date", "unknown time"))

        lines = [
            "**Create Calendar Event**",
            f"Title: {summary}",
            f"Start: {start_time}",
            f"End: {end_time}"
        ]
        if location:
            lines.append(f"Location: {location}")

        return "\n".join(lines)

    async def _preview_googlecalendar_update_event(self, args: dict[str, Any]) -> str:
        """Preview for updating calendar event."""
        event_id = args.get("event_id", args.get("eventId", "unknown"))
        updates = []

        if "summary" in args:
            updates.append(f"Title → {args['summary']}")
        if "start" in args:
            start = args["start"]
            start_time = start.get("dateTime", start.get("date", ""))
            if start_time:
                updates.append(f"Start → {start_time}")
        if "end" in args:
            end = args["end"]
            end_time = end.get("dateTime", end.get("date", ""))
            if end_time:
                updates.append(f"End → {end_time}")
        if "location" in args:
            updates.append(f"Location → {args['location']}")

        updates_str = "\n".join(f"  {u}" for u in updates) if updates else "  (no changes specified)"

        return f"""**Update Calendar Event**
Event: {event_id}
Changes:
{updates_str}"""

    async def _preview_googlecalendar_delete_event(self, args: dict[str, Any]) -> str:
        """Preview for deleting calendar event."""
        event_id = args.get("event_id", args.get("eventId", "unknown"))

        return f"""**Cancel Calendar Event**
Event: {event_id}
⚠️ This will permanently delete the event"""

    def _generic_preview(self, tool_name: str, arguments: dict[str, Any]) -> str:
        """Generic preview for unknown tools."""
        # Format arguments nicely
        args_lines = []
        for key, value in arguments.items():
            value_str = str(value)
            if len(value_str) > 50:
                value_str = value_str[:50] + "..."
            args_lines.append(f"  {key}: {value_str}")

        args_preview = "\n".join(args_lines) if args_lines else "  (no arguments)"

        return f"""**Execute: {tool_name}**
Arguments:
{args_preview}"""
