# Roadmap: Nanobot + Composio Integration

## Overview

Integration of Composio SDK into nanobot to enable natural language interactions with external productivity tools (Gmail, Trello, Slack, Google Calendar). Phase 1 establishes the foundation and implements read-only operations for risk-free validation. Phase 2 builds on this foundation to add write capabilities with user confirmation flow, ensuring trust and control over all actions.

## Phases

- [x] **Phase 1: Foundation & Read Operations** - Composio integration with OAuth and read-only tool access
- [ ] **Phase 2: Write Operations & Confirmation Flow** - Write actions with user approval mechanism

## Phase Details

### Phase 1: Foundation & Read Operations
**Goal**: User can query information from connected productivity tools through natural conversation
**Depends on**: Nothing (first phase)
**Requirements**: INFRA-01, INFRA-02, INFRA-03, INFRA-04, INFRA-05, GMAIL-01, GMAIL-02, GMAIL-03, TRELLO-01, TRELLO-02, TRELLO-03, SLACK-01, SLACK-02, SLACK-03, CAL-01, CAL-02
**Success Criteria** (what must be TRUE):
  1. User can connect Gmail, Trello, Slack, and Google Calendar accounts via OAuth
  2. User can view which accounts are currently connected and their status
  3. User can disconnect any connected account
  4. User can ask nanobot to list, search, and read information from all connected tools through natural language
  5. All read operations execute immediately without requiring confirmation
**Plans**: 6 plans

Plans:
- [x] 01-01-PLAN.md — Foundation setup (config, package, types)
- [x] 01-02-PLAN.md — AsyncComposio client wrapper
- [x] 01-03-PLAN.md — ComposioTool base class with schema normalization
- [x] 01-04-PLAN.md — Tool factory and AgentLoop integration
- [x] 01-05-PLAN.md — OAuth management tools (connect/status/disconnect)
- [x] 01-06-PLAN.md — Multi-app verification and skill documentation

### Phase 2: Write Operations & Confirmation Flow
**Goal**: User can safely perform write actions in connected tools with preview and approval
**Depends on**: Phase 1
**Requirements**: INFRA-06, GMAIL-04, GMAIL-05, TRELLO-04, TRELLO-05, SLACK-04, SLACK-05, CAL-03, CAL-04, CAL-05
**Success Criteria** (what must be TRUE):
  1. User receives a clear preview of any write action before it executes (showing what will be created/modified/deleted)
  2. User can approve, reject, or modify the previewed action
  3. User can send emails and replies through natural language requests
  4. User can create and move Trello cards through conversation
  5. User can send Slack messages and update status through nanobot
  6. User can create, update, and cancel calendar events via natural language
  7. All write operations require explicit confirmation before execution
**Plans**: 6 plans

Plans:
- [ ] 02-01-PLAN.md — Confirmation infrastructure (ConfirmationManager, PreviewGenerator)
- [ ] 02-02-PLAN.md — Config update (confirmation_timeout, read_only=False)
- [ ] 02-03-PLAN.md — AgentLoop integration (interception, detection, handling)
- [ ] 02-04-PLAN.md — Enable write tools in factory
- [ ] 02-05-PLAN.md — Update skill documentation for Phase 2
- [ ] 02-06-PLAN.md — Human verification of confirmation flow

## Progress

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Foundation & Read Operations | 6/6 | ✅ Complete | 2026-02-03 |
| 2. Write Operations & Confirmation Flow | 0/6 | Not started | - |
