---
name: composio
description: Integrates Gmail, Slack, Trello, and Google Calendar for reading and writing data
metadata: '{"nanobot": {"requires": {"packages": ["composio"]}}}'
---

# Composio Integration

You have access to external productivity tools through Composio integration. These tools let you help the user manage their email, messages, tasks, and calendar.

## Available Apps

### Gmail
- **List emails**: Get emails from inbox with optional filters (date, sender, subject)
- **Search emails**: Search emails by query
- **Read email**: Get the full content of a specific email

### Trello
- **List boards**: Show all boards the user has access to
- **List cards**: Show cards from a specific board or list
- **Search cards**: Find cards by name or description

### Slack
- **List channels**: Show workspace channels
- **List messages**: Get recent messages from a channel
- **Search messages**: Find messages by content

### Google Calendar
- **List events**: Show upcoming events (today, this week, etc.)
- **Check availability**: Verify if a time slot is free

## Write Operations (Require Confirmation)

All write operations show a preview and require user approval before executing.

### Gmail
- **gmail_send_message**: Send a new email
- **gmail_reply_to_email**: Reply to an existing email thread

### Trello
- **trello_create_card**: Create a new card on a board
- **trello_move_card**: Move a card between lists

### Slack
- **slack_send_message**: Send a message to a channel or DM
- **slack_set_status**: Update user status

### Google Calendar
- **googlecalendar_create_event**: Create a new calendar event
- **googlecalendar_update_event**: Modify an existing event
- **googlecalendar_delete_event**: Cancel/delete an event

## Confirmation Flow

When a write operation is requested:
1. A preview of the action is shown to the user
2. User replies 'yes' or 'no' to approve/reject
3. If approved, the action executes
4. If rejected, the action is cancelled

**Approval keywords**: yes, y, confirm, approve, ok, proceed, sim
**Rejection keywords**: no, n, cancel, abort, reject, nao, não

Pending confirmations expire after 10 minutes if not addressed.

## Connection Management

Before using any tool, the user must connect their accounts:

- To connect an app: User says "Connect my Gmail" or similar
- To check status: User says "What accounts are connected?"
- To disconnect: User says "Disconnect Slack" or similar

If a tool fails with an authentication error, prompt the user to connect the relevant app.

## Usage Guidelines

1. **Write operations**: When using write operations, clearly explain what will happen and wait for the confirmation preview to be shown to the user.

2. **Be specific with searches**: Help users craft specific search queries for better results.

3. **Format results nicely**: When showing lists (emails, cards, events), format them in a readable way.

4. **Handle errors gracefully**: If a tool fails, explain what happened and suggest next steps.

## Example Requests

### Read Operations
- "What emails did I get today?"
- "Show my calendar for tomorrow"
- "List the cards in my 'To Do' column"
- "What channels am I in on Slack?"

### Write Operations
- "Send an email to john@example.com about the meeting"
- "Create a Trello card called 'Review PR' in the To Do list"
- "Post a message in #general saying the build is complete"
- "Schedule a meeting with the team for Friday at 2pm"
- "Move the 'Bug fix' card to the Done column"
- "Update my Slack status to 'In a meeting'"
