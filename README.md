# Dev Factory — IA-First Local Software Factory

Welcome to **Dev Factory**, an open-source, white-label, AI-driven software development environment designed to run on your own hardware.

## 🚀 Quickstart

```bash
curl -sSL https://raw.githubusercontent.com/dev-maicondmenezes/dev-factory/main/install.sh | bash
```

## 🛠 Features

- **White-Label:** Customize your factory name, domain, and branding during installation.
- **Hardware Intelligent:** Automatically classifies your machine as `workstation` or `server` and recommends the best stack.
- **Privacy First:** Local LLMs via Ollama, secure secrets via Vaultwarden, and self-hosted tools.
- **Agentic Workflows:** Includes Paperclip orchestrator with 9 specialized AI agents.
- **External-First:** High-performance cloud models fallback to local models automatically.

## 📦 Service Tiers

### 🍃 Economy Track (Workstation)
- 5 Essential services (Paperclip, 9router, Ollama, Caddy, Vaultwarden)
- Local models (Qwen 2.5 Coder, Llama 3.2)
- Interactive IDEs and GUI tools.

### 🏢 Advanced Track (Server)
- Full observability stack (Prometheus, Grafana, Loki).
- Advanced LLM monitoring with Langfuse.
- Headless, high-availability configuration.

---

# Dev Factory (Português Brasil)

A **Dev Factory** é uma fábrica de software open-source baseada em IA, projetada para rodar em hardware local com total privacidade e controle.

## 🎯 Objetivo

Construir aplicações com IA pelo menor custo possível, utilizando modelos locais quando disponível e provedores externos de alta performance quando necessário, sem surpresas na fatura.

## 🛡️ Segurança e Segredos

Todos os segredos são gerenciados pelo **Vaultwarden**. Durante o boot, os segredos são sincronizados para um `tmpfs` seguro, garantindo que chaves de API nunca sejam salvas em texto puro no disco ou versionadas no Git.

## 📋 Baseline e preservação

Inventário read-only de repo, runtime, serviços, Hub, installer, branches, configurações e dados; gera relatório e checklist de preservação (sem segredos em texto plano):

```bash
python3 scripts/baseline-inventory.py --root . \
  --output docs/baseline/RELATORIO-BASELINE-S00.1.md \
  --checklist-output docs/baseline/CHECKLIST-PRESERVACAO-S00.1.md
```

Ver `docs/RUNBOOK-BASELINE-INVENTORY.md`.

## 📝 Licença

Distribuído sob a licença MIT. Copyright (c) 2026 dev-maicondmenezes.
