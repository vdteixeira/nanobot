---
name: composio
description: External productivity tools integration (Gmail, Slack, Trello, Google Calendar)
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

## Connection Management

Before using any tool, the user must connect their accounts:

- To connect an app: User says "Connect my Gmail" or similar
- To check status: User says "What accounts are connected?"
- To disconnect: User says "Disconnect Slack" or similar

If a tool fails with an authentication error, prompt the user to connect the relevant app.

## Usage Guidelines

1. **Read-only operations**: Currently only read operations are available. Write operations (sending emails, creating cards, etc.) require confirmation and are not yet enabled.

2. **Be specific with searches**: Help users craft specific search queries for better results.

3. **Format results nicely**: When showing lists (emails, cards, events), format them in a readable way.

4. **Handle errors gracefully**: If a tool fails, explain what happened and suggest next steps.

## Example Interactions

**Checking email:**
- "What emails do I have today?"
- "Search for emails from john@example.com"
- "Show me the email about the project proposal"

**Trello tasks:**
- "What boards do I have on Trello?"
- "Show me the cards in the 'To Do' list"
- "Find cards about the redesign project"

**Slack messages:**
- "What channels am I in on Slack?"
- "Show recent messages in #general"
- "Search Slack for messages about the meeting"

**Calendar:**
- "What's on my calendar today?"
- "Do I have any meetings tomorrow afternoon?"
- "Show my events for this week"
