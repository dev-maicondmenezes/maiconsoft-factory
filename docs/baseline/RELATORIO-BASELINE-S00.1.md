# Relatório de baseline — S00.1 / E00

**Título da story:** Inventário baseline de repo, runtime, serviços, Hub, installer, branches, configurações e dados; gerar relatório e checklist de preservação.

**Schema:** `1` · **Inventário read-only** · **Segredos:** nunca emitidos em texto plano

## Resumo

| Área | Status |
|---|---|
| repo | ok |
| runtime | ok |
| services | ok |
| hub | ok |
| installer | ok |
| branches | ok |
| config | ok |
| data | ok |

## Repo

**Status:** `ok`

| Campo | Valor |
|---|---|
| Root | . |
| Repo git | True |
| Arquivos versionados | 71 |

**Entradas top-level:** `.env.example`, `.github/`, `.gitignore`, `PLANO-EXECUCAO-WIZARD.md`, `README.md`, `assets/`, `boot.sh`, `config/`, `configure.sh`, `docker-compose.yml`, `docs/`, `install.sh`, `install/`, `prompt-install`, `scripts/`, `systemd/`, `tests/`

## Runtime

**Status:** `ok`

| Item | Valor |
|---|---|
| Python | 3.13.5 |
| Implementação | CPython |
| Executável | python3 |
| OS | Linux 6.12.117+deb13-amd64 (x86_64) |
| os-release | {"NAME": "Debian GNU/Linux", "PRETTY_NAME": "Debian GNU/Linux 13 (trixie)", "VERSION_ID": "13"} |
| git | git version 2.47.3 |
| bash | True |
| docker | {"available": true, "compose_version": "5.8.0", "server_version": "29.10.0"} |
| PyYAML | True |

## Serviços

**Status:** `ok`

| Serviço | Imagem | Perfis | Portas | Volumes | Healthcheck |
|---|---|---|---|---|---|
| 9router | ghcr.io/decolua/9router:latest | — | 127.0.0.1:20128:20128 | 9router-data | False |
| caddy | caddy:2-alpine | core | 127.0.0.1:2019:2019, 443:443, 80:80 | caddy-config, caddy-data | False |
| cadvisor | gcr.io/cadvisor/cadvisor:latest | ops | — | — | False |
| crawl4ai | unclecode/crawl4ai:latest | intel | 127.0.0.1:11235:11235 | — | False |
| grafana | grafana/grafana:latest | ops | 127.0.0.1:3002:3000 | grafana-data | False |
| keycloak | quay.io/keycloak/keycloak:latest | sec | 127.0.0.1:8080:8080 | keycloak-data | False |
| langfuse | ghcr.io/langfuse/langfuse:latest | — | 127.0.0.1:3001:3000 | — | False |
| langfuse-db | postgres:16-alpine | — | — | langfuse-db-data | False |
| loki | grafana/loki:2.9.8 | ops | 127.0.0.1:3101:3100 | loki-data | False |
| n8n | docker.n8n.io/n8nio/n8n:latest | — | 127.0.0.1:5678:5678 | n8n-data | False |
| n8n-db | postgres:16-alpine | — | — | n8n-db-data | False |
| ollama | ollama/ollama:latest | — | 127.0.0.1:11434:11434 | ollama | False |
| open-webui | ghcr.io/open-webui/open-webui:main | — | 127.0.0.1:3000:8080 | open-webui-data | False |
| paperclip | ghcr.io/paperclipai/paperclip:latest | — | 127.0.0.1:3100:3100 | paperclip-data | False |
| portainer | portainer/portainer-ce:latest | ops | 127.0.0.1:9000:9000 | portainer-data | False |
| prometheus | prom/prometheus:latest | ops | 127.0.0.1:9090:9090 | prometheus-data | False |
| qdrant | qdrant/qdrant:latest | data | 127.0.0.1:6333:6333, 127.0.0.1:6334:6334 | qdrant-data | False |
| redis | redis:7-alpine | data | 127.0.0.1:6379:6379 | redis-data | False |
| searxng | searxng/searxng:latest | intel | 127.0.0.1:8888:8080 | searxng-data | False |
| tailscale | tailscale/tailscale:latest | remote | — | tailscale-data | False |
| vaultwarden | vaultwarden/server:latest | sec | 127.0.0.1:8222:80 | vaultwarden-data | False |
**Compose:** `docker-compose.yml` · **Perfis:** core, data, intel, ops, remote, sec · **Volumes nomeados:** 9router-data, caddy-config, caddy-data, grafana-data, keycloak-data, langfuse-db-data, loki-data, n8n-data, n8n-db-data, ollama, open-webui-data, paperclip-data, portainer-data, prometheus-data, qdrant-data, redis-data, searxng-data, tailscale-data, vaultwarden-data
**Catálogo:** {"bundles": ["automation", "chat", "data_rag", "desktop_gui", "host_tools", "langfuse_full", "models_workstation", "observability", "search_scraping"], "classes": ["server", "workstation"], "essential": ["9router", "caddy", "ollama", "paperclip", "vaultwarden"], "resources_by_type": {"desktop": 4, "host": 5, "model": 2, "service": 27}, "resources_count": 38, "version": 1}
**systemd:** dev-factory-secrets.service

## Hub

**Status:** `ok`

| Item | Valor |
|---|---|
| Diretório | assets/hub |
| index.html | True |
| Links | 14 |
| Ícones referenciados | 14 |
| Ícones no disco | 16 |
| Diretório de ícones | True |

## Installer

**Status:** `ok`

| Entry point | Presente | Executável |
|---|---|---|
| install.sh | True | True |
| boot.sh | True | True |
| configure.sh | True | True |

**Passos (install/):** `00-banner.sh`, `01-base.sh`, `01.5-wizard.sh`, `02-user.sh`, `03-tools.sh`, `04-desktop.sh`, `05-repo.sh`, `06-stack.sh`, `07-paperclip.sh`
**Libs (install/lib/):** `common.sh`, `ui.sh`

## Branches

**Status:** `ok`

| Campo | Valor |
|---|---|
| Branch atual | main |
| Upstream | origin/main |
| Ahead | 9 |
| Behind | 0 |
| Working tree sujo | True |
| Remotes | origin |
**Branches locais:**
| Branch |
|---|
| main |
**Branches remotas:** `origin/main`
**Working tree:**
- ` M README.md`
- `?? docs/RUNBOOK-BASELINE-INVENTORY.md`
- `?? docs/TAIGA-BACKLOG-SOFTWARE-FACTORY.md`
- `?? docs/baseline/CHECKLIST-PRESERVACAO-S00.1.md`
- `?? docs/baseline/RELATORIO-BASELINE-S00.1.md`
- `?? docs/import-taiga-backlog.py`
- `?? scripts/baseline-inventory.py`
- `?? tests/test_baseline_inventory.py`

## Configurações

**Status:** `ok`

| Item | Valor |
|---|---|
| Diretório config/ | True |
| Arquivos em config/ | 9 |
| .env.example | True |
| .env local presente | False |
| .env versionado | False |
| .env gitignored | True |
| Modo do .env | None |
| Segredos redigidos | True |

**Chaves em .env.example:** FACTORY_API_KEY, FACTORY_SLUG, GRAFANA_ADMIN_PASSWORD, KEYCLOAK_ADMIN_PASSWORD, LANGFUSE_ENCRYPTION_KEY, LANGFUSE_NEXTAUTH_SECRET, LANGFUSE_SALT, N8N_ENCRYPTION_KEY, PAPERCLIP_TOKEN, POSTGRES_PASSWORD, TS_AUTHKEY, VAULTWARDEN_ADMIN_TOKEN
**Chaves em .env (somente nomes):** —

**Arquivos em config/:**
- `config/caddy/Caddyfile`
- `config/opencode/config.json`
- `config/paperclip/team.json`
- `config/paperclip/team.yaml`
- `config/prometheus/prometheus.yml`
- `config/schema/services.schema.json`
- `config/searxng/settings.yml`
- `config/services.yaml`
- `config/vault-items.yaml`

## Dados

**Status:** `ok`

| Item | Valor |
|---|---|
| Volumes nomeados (compose) | 9router-data, caddy-config, caddy-data, grafana-data, keycloak-data, langfuse-db-data, loki-data, n8n-data, n8n-db-data, ollama, open-webui-data, paperclip-data, portainer-data, prometheus-data, qdrant-data, redis-data, searxng-data, tailscale-data, vaultwarden-data |
| Diretórios de dados no repo | — |
| Arquivos de banco no repo | — |
| Repositório git (.git) | True |
| Caminhos no host a preservar | /etc/dev-factory, /run/dev-factory, /var/lib/docker/volumes, ~/factory, ~/factory/projects |

## Checklist de preservação

Ver também arquivo de checklist gerado. Itens `attention` exigem verificação humana antes de qualquer refactor.

- ⚠️ **P01 [repo]** Working tree inspecionado; nenhuma alteração sobrescreve trabalho existente. _(status: attention)_
- ⚠️ **P02 [repo]** Arquivos untracked inventariados e preservados. _(status: attention)_
- ✅ **P03 [branches]** Todas as branches locais e remotas inventariadas; nenhuma branch removida. _(status: ok)_
- ⚠️ **P04 [branches]** Divergência ahead/behind registrada antes de qualquer push/reset. _(status: attention)_
- ✅ **P05 [config]** .env existe apenas local, NÃO versionado e nunca copiado para o relatório. _(status: ok)_
- ✅ **P06 [config]** Segredos em texto plano não aparecem no relatório (somente nomes de chaves). _(status: ok)_
- ✅ **P07 [config]** .env.example versionado com placeholders; chaves conferidas. _(status: ok)_
- ✅ **P08 [services]** Serviços e perfis do compose inventariados; nenhum container/serviço alterado. _(status: ok)_
- ✅ **P09 [data]** Volumes nomeados inventariados; backup antes de qualquer remoção; nenhum volume tocado. _(status: ok)_
- 🔲 **P10 [data]** Caminhos de dados no host listados para verificação manual de backup. _(status: manual)_
- ✅ **P11 [data]** Repositório git (.git) preservado; nenhuma operação destrutiva sem confirmação. _(status: ok)_
- ✅ **P12 [installer]** Installer/wizard preservados; nenhum script de instalação executado por este inventário. _(status: ok)_
- ✅ **P13 [hub]** Assets do Hub preservados; nenhum asset removido. _(status: ok)_
- ✅ **P14 [runtime]** Runtime (Python/bash/git/docker) inventariado; nenhuma alteração de versão. _(status: ok)_
- 🔲 **P15 [rollback]** Rollback documentado: restaurar via git + backups; migrações explícitas e reversíveis. _(status: manual)_
- ⚠️ **P16 [repo]** Working tree sujo com 8 entrada(s); preservar antes de qualquer refactor (backup/stash explícito). _(status: attention)_

## Limitações

- Inventário read-only no root informado; não inspeciona containers em execução nem host fora do root.
- `docker` indisponível → runtime registra `available=false`; serviços ainda são lidos do compose.
- `git` indisponível/not-a-repo → seção `branches` fica `unavailable`.
- PyYAML ausente → seções YAML ficam `partial`/`unavailable`.
- Caminhos de dados no host são listados para verificação manual; não são lidos.
- Segredos nunca são lidos nem emitidos; somente presença e nomes de chaves.
