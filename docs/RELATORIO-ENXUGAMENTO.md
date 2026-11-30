# Dev Factory — Relatório de enxugamento da stack

Gerado em 2026-11-20. Documento de planejamento e briefing para uma nova sessão de reformulação do processo de instalação.

Status: nenhuma alteração de código foi aplicada quando deste relatório. O working tree estava sujo (14 arquivos modificados, mais `config/grafana/` e `docker/paperclip-otel/` não versionados) e precisa ser preservado antes de qualquer refactor.

## Contexto e decisões

Objetivo: stack mínima, otimizada para um notebook i5-8365U (4 núcleos / 8 threads, 1,6 GHz), 31 GiB de RAM e SSD de 113 G, focada em geração de código de produção com o Paperclip rodando 24x7.

Decisões do usuário:

- Remover Langfuse. Entender custo de IA via dashboards do 9router somado aos `budgetMonthlyCents` do `config/paperclip/team.json`.
- Remover Open WebUI e `open-webui-pipelines`.
- Remover Keycloak. Nenhum serviço é cliente OIDC/SSO dele.
- Manter e integrar o Vaultwarden ao sistema, reduzindo o uso do `.env` ao máximo.
- Essenciais: `paperclip`, `9router`, `ollama`, `caddy`, `vaultwarden`.
- Provedores externos já disponíveis no 9router: Google/Antigravity, OpenAI, Cline, Xiaomi MiMo, OpenCode free, Gemini CLI, Gemini, Ollama Cloud, DeepSeek Web.
- Modelos locais somente quando todos os tokens externos se esgotarem.

## Medições da máquina (antes do enxugamento)

| Item | Valor observado |
|---|---|
| CPU | i5-8365U @1,6 GHz, 8 threads, load average 4,5 |
| RAM | 31 GiB total, 15 GiB usados, 15 GiB disponíveis, 1,6 GiB de swap em uso |
| Disco | 113 G, 98 G usados, 8,9 G livres (92%) |
| Inodes | 15% usados |
| Docker | 24 containers, 25 imagens (55,7 GB), 22 volumes (13,9 GB), build cache 16,5 GB em crescimento (~1,6 GB em 2 min) |
| cAdvisor | 1,3–1,4 GiB RAM, picos de 83% de CPU |
| Ops (total) | ~2,4 GiB RAM |
| Keycloak | 1,58 GiB RAM |
| ClickHouse (Langfuse) | 1,86 GiB RAM |
| Open WebUI + pipelines | ~765 MB RAM, 1,1 GB de volume |

Gargalo real: disco, seguido de CPU. A RAM total ainda tem folga, mas o swap em uso indica pressão. O build cache crescendo é mais urgente que qualquer observabilidade.

## Diagnóstico que sustenta o plano

1. **Langfuse não mede nada hoje.** Consulta somente leitura ao ClickHouse: `traces=0`, `observations=0`, `analytics_traces=0`, `analytics_observations=0`. O entrypoint do Paperclip monta headers OTLP (`docker/paperclip-otel/paperclip-otel-entrypoint.sh:4-8`) e o compose injeta `OTEL_*` (`docker-compose.yml:59-66`), mas nenhum dado chegou ao banco. Não há configuração de pricing/custo no repo.
2. **`team.json` é local-first, o oposto do requisito.** Os 9 agentes usam `ollama/<modelo>` (`config/paperclip/team.json:13-93`) e `scripts/validate-config.py:107` exige esse prefixo. `config/paperclip/team.yaml` está desatualizado (cita `qwen2.5-coder:32b` e `qwen2.5-vl:7b`, que o instalador não baixa).
3. **Trocar o JSON não atualiza agentes existentes.** `install/07-paperclip.sh:84-87` pula qualquer agente cujo nome já existe; o script só faz GET e POST, sem PATCH/PUT.
4. **Não existe fallback configurado no repo.** A única ocorrência de "fallback" relacionada a modelos é texto do hub (`assets/hub/index.html`). Não há código, variável ou runbook para quota/esgotamento. A configuração tem de ser feita na UI do 9router e documentada.
5. **Perfis são ilusórios.** `.env:8` define `COMPOSE_PROFILES=core,data,intel,ops,sec` e é isso que o Compose usa. O wizard grava apenas `/etc/dev-factory/profiles` (`configure.sh:43-47`), enquanto `install/06-stack.sh:9-12` sempre reseta para os mesmos 5 perfis. `--profile` apenas adiciona, nunca remove.
6. **Vaultwarden não é integrado.** Nenhum script consome API/CLI dele. Segredos vivem no `.env` (`install/05-repo.sh:13-37`, chmod 600, root) e credenciais de providers no volume `9router-data`. `configure.sh:116` apenas orienta criar o admin e guardar o token no `.env`.
7. **`langfuse-worker` existe no compose (`docker-compose.yml:178-223`) mas não estava rodando** no inventário de containers. Aplicar o compose atual antes do refactor subiria mais um container.
8. **Referências espalhadas**: Caddyfile (16 hosts), `install/05-repo.sh:67` (16 hosts Avahi/hosts), `install/04-desktop.sh:55-77`, `assets/hub/index.html`, `scripts/healthcheck.sh:26-37`, `scripts/validate-config.py:24-30,112-125,169-207,213-248,251-293`, `.github/workflows/ci.yml:62-75,118-126,222-226`.
9. **Documentação divergente**: `README.md:112` diz que os modelos são resolvidos diretamente pelo Ollama, mas o compose aponta para `http://9router:20128/v1` (`docker-compose.yml:53`). `config/opencode/config.json:9` usa API key `dev-factory-local`, distinta de `N9ROUTER_API_KEY`.

## Plano de enxugamento

### Fase 0 — Baseline

1. Preservar o working tree sujo (fazer commit ou backup explícito antes de apagar `docker/paperclip-otel/` e `config/grafana/`).
2. `docker builder prune` e `apt clean`; confirmar `df` abaixo de 75%.
3. Levantar na UI do 9router os IDs exatos dos modelos dos provedores listados. Não inventar nomes de modelo.
4. Decidir a reconciliação dos 9 agentes: PATCH via API do Paperclip (preferível) ou delete+recreate.

### Fase 1 — Contrato único de serviços e perfis

- Criar `config/services.yaml`: serviço, perfil, host `.local`, healthcheck, segredos, ícone, atalho e card do hub.
- Reduzir a dois perfis: `core` (sempre ativo) e `remote` (Tailscale opt-in).
- Eliminar a dualidade `.env` ↔ `$PROFILES_FILE`; corrigir `configure.sh:24-56` e `install/06-stack.sh:9-12`.

### Fase 2 — Compose enxuto (24 → 5 containers)

Manter: `paperclip`, `9router`, `ollama`, `caddy`, `vaultwarden`.

Remover: Langfuse, ClickHouse, `langfuse-db`, `langfuse-minio`, `langfuse-redis`, `langfuse-worker`, Open WebUI, `open-webui-pipelines`, n8n, `n8n-db`, Qdrant, Redis, SearXNG, Crawl4AI, Portainer, cAdvisor, Prometheus, Loki, Grafana, Keycloak e seus volumes.

- Voltar o Paperclip para a imagem upstream, sem build OTel e sem env `PAPERCLIP_LANGFUSE_*` (`docker-compose.yml:42-71`).
- `depends_on: [9router]` com `condition: service_healthy`; healthchecks reais nos 5 serviços e `restart: unless-stopped`.
- Limites: `OLLAMA_MAX_LOADED_MODELS=1`, `OLLAMA_NUM_PARALLEL=1`, `mem_limit` para Paperclip, 9router, Caddy e Vaultwarden.
- Modelos locais reduzidos a `qwen2.5-coder:7b` e `llama3.2:3b`. Remover `qwen2.5:7b` e `nomic-embed-text` do `install/06-stack.sh:39-42`. Avaliar tag CPU-only do Ollama (imagem atual: 8,5 GB) — validar a tag no registry antes de usar.

### Fase 3 — Provedores externos e fallback (requisito central)

- `team.json`: trocar `ollama/<modelo>` pelos IDs reais do 9router, priorizando externos e deixando Ollama por último.
- Configurar ordem/fallback na UI do 9router e versionar `config/9router/providers.md` sem segredos.
- `scripts/validate-config.py:107`: validar prefixos contra manifesto de providers, não mais `ollama/*`.
- `install/07-paperclip.sh:84-87`: implementar reconciliação para que a troca de modelo alcance os 9 agentes existentes.
- Aceite: (1) agente responde via provider externo; (2) invalidar um provider → usa o próximo; (3) invalidar todos → `ollama ps` mostra modelo local carregado e o agente responde.

### Fase 4 — Segredos no Vaultwarden, `.env` sem segredos

- Instalar `bw` CLI; criar itens `factory/9router`, `factory/paperclip`, `factory/postgres` etc., com schema versionado.
- `scripts/secrets-sync.sh`: `bw unlock` via `/dev/tty`, buscar campos, gravar `/run/dev-factory/factory.env` em tmpfs com modo 600, usar `docker compose --env-file` e apagar ao sair.
- Exceção de bootstrap: o token admin do próprio Vaultwarden precisa ficar em arquivo root-only fora do `.env`, senão não há como abrir o cofre na primeira vez.
- Cache criptografada (age/GPG) em `/etc/dev-factory/secrets.cache` para boot com o Vault fora — obrigatória para 24x7.
- Reescrever `scripts/validate-config.py:169-207` para exigir ausência de segredos no `.env` e validar o schema do cofre; `configure.sh:116` passa a instruir a popular o vault.
- Aceite: `docker compose up` funciona com Vaultwarden parado, usando a cache.

### Fase 5 — Artefatos derivados e limpeza

- `config/caddy/Caddyfile`: 16 blocos → 5 (`paperclip`/`factory`, `router`, `ollama`, `vault`, `hub`).
- `install/05-repo.sh:67`: reduzir `HOSTS` para a mesma lista; atualizar `/etc/hosts` e Avahi.
- Remover referências antigas de `install/04-desktop.sh:55-77`, `assets/hub/index.html`, `README.md`, `config/paperclip/team.yaml` e `.env.example`.
- `configure.sh`: 9 etapas → ~6; corrigir fallback de perfis em `:40` para `/dev/tty`.
- `scripts/healthcheck.sh`: 23 checks → ~10 (core + vault/cache); adicionar `--strict` com `exit 1`.
- Atualizar `scripts/validate-config.py:24-30,112-125,178-197,213-248,251-293` e `.github/workflows/ci.yml:62-75,118-126,222-226`.

### Fase 6 — Validação

`docker compose config -q`, `python3 scripts/validate-config.py`, ShellCheck, CI completa, teste de instalação em `debian:trixie` e os três testes de fallback da Fase 3.

Resultado esperado: RAM ociosa de ~8,2 GiB para ~1,0–1,5 GiB (reservar 4–5 GiB quando o Ollama carregar um 7B em fallback); liberação de ~20–35 GB em disco; 5 containers; Paperclip 24x7 com external-first e fallback local.

## Ordem de execução recomendada

Fase 0 → Fase 3 → Fase 1 → Fase 2 → Fase 4 → Fase 5 → Fase 6.

A Fase 3 vem antes porque destrava o requisito funcional (external-first com fallback). Manter o git limpo entre fases e rodar `validate-config.py` e `docker compose config -q` após cada uma.
