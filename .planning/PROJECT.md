# Nanobot + Composio Integration

## What This Is

Integração do nanobot com Composio.dev para permitir que o assistente pessoal interaja com ferramentas externas (Gmail, Trello, Slack, Google Calendar) via linguagem natural. O usuário conversa pelo Telegram e o bot executa ações nas ferramentas conectadas — consultas executam direto, ações de escrita pedem confirmação.

## Core Value

O assistente pode ler e escrever em ferramentas do dia a dia via conversa natural, eliminando context-switching entre apps.

## Requirements

### Validated

Capacidades existentes do nanobot:

- ✓ Arquitetura de tools extensível (Tool base class, ToolRegistry) — existing
- ✓ Canal Telegram funcional com suporte a mídia — existing
- ✓ Agent loop com LLM multi-provider (Anthropic, OpenAI, OpenRouter) — existing
- ✓ Sistema de sessões persistentes (JSONL) — existing
- ✓ Sistema de skills markdown-based — existing
- ✓ Subagent system para tarefas em background — existing
- ✓ Memory system persistente (MEMORY.md) — existing
- ✓ Tools de filesystem, shell, web search, web fetch — existing

### Active

- [ ] Integrar Composio SDK ao nanobot
- [ ] Autenticação OAuth gerenciada pelo Composio
- [ ] Tool para Gmail: ler emails, buscar, enviar, responder
- [ ] Tool para Trello: listar boards/cards, criar cards, mover cards
- [ ] Tool para Slack: ler mensagens, enviar mensagens, listar canais
- [ ] Tool para Google Calendar: listar eventos, criar eventos, atualizar eventos
- [ ] Fluxo de confirmação para ações de escrita (mostrar preview, aguardar OK)
- [ ] Comando para conectar/desconectar contas via Composio

### Out of Scope

- Multi-tenant / múltiplos usuários — v1 é uso pessoal, comercialização depois
- Interface web para gerenciar integrações — CLI/Telegram é suficiente
- Outras ferramentas além das 4 selecionadas — expandir depois de validar
- WhatsApp como canal principal — foco no Telegram por enquanto

## Context

**Nanobot atual:**
- ~4,000 linhas de código Python + bridge TypeScript
- Arquitetura message-driven com MessageBus async
- Tools são classes que estendem `Tool` com `name`, `description`, `parameters` (JSON Schema), `execute()`
- Registradas no `ToolRegistry` e disponibilizadas ao LLM

**Composio.dev:**
- Plataforma que gerencia OAuth e fornece SDK para integrar com 100+ ferramentas
- SDK Python disponível
- Gerencia tokens, refresh, e rate limiting
- Pode expor ferramentas como funções callable ou como tool definitions para LLMs

**Comportamento esperado:**
- Leitura (ver emails, listar cards): executa direto e retorna resultado
- Escrita (criar card, enviar email): mostra preview e aguarda confirmação do usuário

## Constraints

- **Tech stack**: Python 3.11+, manter padrão async/await existente
- **Autenticação**: Via Composio (não implementar OAuth manualmente)
- **Canal**: Telegram como canal principal para v1
- **Confirmação**: Ações de escrita DEVEM pedir confirmação antes de executar

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Usar Composio SDK em vez de implementar OAuth manualmente | Composio gerencia tokens, refresh, rate limits — menos código, mais confiável | — Pending |
| Confirmação para escrita, execução direta para leitura | Evita ações acidentais irreversíveis, mantém fluidez para consultas | — Pending |
| Gmail, Trello, Slack, Calendar como ferramentas v1 | Cobrem os casos de uso principais do usuário (email, tasks, comunicação, agenda) | — Pending |
| Foco em uso pessoal antes de comercialização | Validar o produto usando ele próprio antes de vender | — Pending |

---
*Last updated: 2026-02-02 after initialization*
