# Requirements: Nanobot + Composio Integration

**Defined:** 2026-02-02
**Core Value:** O assistente pode ler e escrever em ferramentas do dia a dia via conversa natural

## v1 Requirements

### Infrastructure

- [ ] **INFRA-01**: Integrar Composio SDK com wrapper async (asyncio.to_thread)
- [ ] **INFRA-02**: Configuração de API key do Composio no config.json
- [ ] **INFRA-03**: Fluxo OAuth para conectar contas via Composio
- [ ] **INFRA-04**: Comando para desconectar contas
- [ ] **INFRA-05**: Comando para ver status das contas conectadas
- [ ] **INFRA-06**: Fluxo de confirmação para ações de escrita (preview + aprovação)

### Gmail

- [ ] **GMAIL-01**: Listar emails do inbox com filtros (data, remetente, assunto)
- [ ] **GMAIL-02**: Buscar emails por query
- [ ] **GMAIL-03**: Ler conteúdo completo de um email específico
- [ ] **GMAIL-04**: Enviar novo email (com confirmação)
- [ ] **GMAIL-05**: Responder a um email existente (com confirmação)

### Trello

- [ ] **TRELLO-01**: Listar boards do usuário
- [ ] **TRELLO-02**: Listar listas e cards de um board
- [ ] **TRELLO-03**: Buscar cards por nome ou descrição
- [ ] **TRELLO-04**: Criar novo card em uma lista (com confirmação)
- [ ] **TRELLO-05**: Mover card entre listas (com confirmação)

### Slack

- [ ] **SLACK-01**: Listar canais do workspace
- [ ] **SLACK-02**: Listar mensagens recentes de um canal
- [ ] **SLACK-03**: Buscar mensagens por conteúdo
- [ ] **SLACK-04**: Enviar mensagem em canal ou DM (com confirmação)
- [ ] **SLACK-05**: Atualizar status do usuário (com confirmação)

### Google Calendar

- [ ] **CAL-01**: Listar eventos do dia/semana
- [ ] **CAL-02**: Verificar disponibilidade em um horário
- [ ] **CAL-03**: Criar novo evento (com confirmação)
- [ ] **CAL-04**: Atualizar evento existente (com confirmação)
- [ ] **CAL-05**: Cancelar evento (com confirmação)

## v2 Requirements

### Cross-tool Workflows

- **FLOW-01**: Criar card no Trello a partir de email
- **FLOW-02**: Notificar no Slack sobre eventos do Calendar
- **FLOW-03**: Batch operations (múltiplas ações em sequência)

### Advanced Features

- **ADV-01**: Webhook support para notificações em tempo real
- **ADV-02**: Templates para ações frequentes
- **ADV-03**: Undo/rollback para ações de escrita

## Out of Scope

| Feature | Reason |
|---------|--------|
| Multi-tenant / múltiplos usuários | v1 é uso pessoal, comercialização depois |
| Interface web para gerenciar integrações | CLI/Telegram suficiente para v1 |
| Outras ferramentas além das 4 | Validar padrão antes de expandir |
| WhatsApp como canal principal | Foco no Telegram para v1 |
| Attachments em emails/mensagens | Complexidade adicional, defer |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| INFRA-01 | Phase 1 | Pending |
| INFRA-02 | Phase 1 | Pending |
| INFRA-03 | Phase 1 | Pending |
| INFRA-04 | Phase 1 | Pending |
| INFRA-05 | Phase 1 | Pending |
| INFRA-06 | Phase 2 | Pending |
| GMAIL-01 | Phase 1 | Pending |
| GMAIL-02 | Phase 1 | Pending |
| GMAIL-03 | Phase 1 | Pending |
| GMAIL-04 | Phase 2 | Pending |
| GMAIL-05 | Phase 2 | Pending |
| TRELLO-01 | Phase 1 | Pending |
| TRELLO-02 | Phase 1 | Pending |
| TRELLO-03 | Phase 1 | Pending |
| TRELLO-04 | Phase 2 | Pending |
| TRELLO-05 | Phase 2 | Pending |
| SLACK-01 | Phase 1 | Pending |
| SLACK-02 | Phase 1 | Pending |
| SLACK-03 | Phase 1 | Pending |
| SLACK-04 | Phase 2 | Pending |
| SLACK-05 | Phase 2 | Pending |
| CAL-01 | Phase 1 | Pending |
| CAL-02 | Phase 1 | Pending |
| CAL-03 | Phase 2 | Pending |
| CAL-04 | Phase 2 | Pending |
| CAL-05 | Phase 2 | Pending |

**Coverage:**
- v1 requirements: 26 total
- Mapped to phases: 26
- Unmapped: 0 ✓

---
*Requirements defined: 2026-02-02*
*Last updated: 2026-02-02 after initial definition*
