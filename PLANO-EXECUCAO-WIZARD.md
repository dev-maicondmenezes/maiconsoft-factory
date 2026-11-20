# Plano de Execução — Wizard White-Label (Dev Factory)

**Status:** plano de execução para instalações futuras. A instância atual permanece intocada — nenhum container, volume, usuário ou domínio existente será alterado.

**Fontes:** `RELATORIO-ENXUGAMENTO-FACTORY.md`, `prompt-install` e decisões validadas na sessão de planejamento.

---

## 1. Objetivo

Construir um wizard de instalação guiada que:

1. Pergunta o nome da factory no início e aplica branding white-label.
2. Analisa o hardware e classifica a máquina como `workstation` ou `server`.
3. Pré-seleciona o conjunto recomendado de recursos para a classe.
4. Permite ao usuário escolher essenciais e opcionais, com bundles, modo avançado e estimativa de custo de hardware por recurso.
5. Gera os artefatos derivados (Compose, Caddy, hub, hosts, atalhos).
6. Executa a instalação de forma idempotente.
7. Integra Vaultwarden para segredos e Paperclip external-first com fallback local.

O projeto passa a ser open source, com foco em desenvolvimento de aplicações com IA pelo menor custo possível, mas com trilhas avançadas para quem quer experimentar sem sustos na fatura.

---

## 2. Decisões validadas

| Tema | Decisão |
|---|---|
| Escopo | Apenas wizard + mudanças versionadas para instalações futuras |
| Instância atual | Não será tocada; script opcional de migração |
| Repo | Renomear para `dev-factory`; one-liner e CI atualizados |
| Nome padrão | Display `Dev Factory`, slug `dev-factory`, env `DEV_FACTORY_` |
| Usuário Linux | `dev-factory` |
| Home | `/home/dev-factory/factory` |
| Config | `/etc/dev-factory` |
| Domínio | Derivado: `<slug>.local` |
| Pergunta do nome | No `install.sh`, antes de criar o usuário; `01.5` confirma |
| Classificação | Score ponderado + confirmação e override |
| Score | headless +2; RAM≥32G +2; RAM≥64G +2; threads≥8 +1; threads≥16 +1; disco livre≥128G +1; GPU≥8G VRAM +1; boot multi-user +1; **server se ≥5** |
| Workstation | 5 essenciais + modelos locais `qwen2.5-coder:7b` e `llama3.2:3b` + GUI/IDEs |
| Server | 5 essenciais + observabilidade; headless, só CLI; modelos se RAM≥32G e ≥20G livres por modelo |
| Essenciais | `paperclip`, `9router`, `ollama`, `caddy`, `vaultwarden` — bloqueados |
| Opcionais | Todos os removidos podem voltar como opcionais, inclusive Langfuse, Open WebUI e Keycloak |
| Pré-seleção | Workstation: essenciais+GUI+modelos. Server: essenciais+observabilidade |
| Catálogo | `config/services.yaml` unificado (`service`, `host`, `model`, `desktop`) |
| Bundles | Bundles + modo avançado para serviços individuais |
| Perfis | Somente `core` e `remote`; opcionais via override gerado |
| Override | `config/generated/docker-compose.selected.yml` |
| Artefatos | Gerar em `config/generated/` e `/etc/dev-factory/` |
| Custo | RAM ociosa/pico, disco, CPU, GPU e fonte (`measured`/`estimated`/`documented`) |
| UX | Branding → hardware → classe → recursos → resumo de custo → confirmação → execução |
| Sem TTY | Defaults por classe, modo não interativo |
| YAML | Adicionar `python3-yaml` aos essenciais |
| Segredos | Vaultwarden completo; `bw` via npm; cache `age`; decrypt automático root-only; systemd unit |
| Fora do cofre | Apenas token bootstrap do Vaultwarden em `/etc/dev-factory/vault-bootstrap.token` |
| Contas iniciais | Branding define usuário admin/primeiro usuário de cada serviço; senha forte aleatória e única por serviço, gerada no wizard e gerenciada no Vaultwarden |
| Modelos Paperclip | Wizard consulta `9router /v1/models`, usuário escolhe IDs; external-first com Ollama por último |
| Reconciliação | `PATCH` nos agentes existentes, sem recriar |
| Testes | `tests/` com `unittest`, fixtures de `/proc` fake + estático + integração Debian 13 |
| Logo | Renderer ASCII dinâmico com fonte embutida + gradiente atual |
| Wallpapers | Remover `assets/wallpapers/` e toda configuração |
| Menus GNOME | Remover `setup-gnome-folders.sh` e referências |
| Atalhos | Somente web UIs selecionadas + hub + healthcheck CLI |
| README | Inglês principal + seção pt-BR |
| Licença | MIT, copyright `dev-maicondmenezes` |
| Custo no wizard | Sem passo extra; trilhas Economia/Avançado documentadas no README |
| Relatório | Mover para `docs/RELATORIO-ENXUGAMENTO.md` e atualizar branding |
| Migração | Script opcional `scripts/migrate-branding.sh`, não executado automaticamente |
| Entregável | `PLANO-EXECUCAO-WIZARD.md` |

---

## 3. Identidade e mapa de renomeação

O branding antigo está em **293 ocorrências / 24 arquivos**. O rebranding será controlado e verificado com `rg -i <legacy-brand>`.

| Antes | Depois |
|---|---|
| `<legacy-brand>` | `dev-factory` |
| `<LegacyBrand>` | `Dev Factory` |
| `<LEGACY_BRAND>` | `DEV_FACTORY` (env) / `DEV-FACTORY` (logo) |
| `<legacy-brand>-factory` | `dev-factory` |
| `<legacy-brand>.local` | `dev-factory.local` |
| `/home/<legacy-brand>` | `/home/dev-factory` |
| `/etc/<legacy-brand>` | `/etc/dev-factory` |
| `/opt/<legacy-brand>/bin` | `/opt/dev-factory/bin` |
| `/etc/profile.d/<legacy-brand>.sh` | `/etc/profile.d/dev-factory.sh` |
| `<legacy-brand>-net` | `dev-factory-net` |
| `<legacy-brand>-local` | `dev-factory-local` |
| `<LEGACY_BRAND>_CI` | `DEV_FACTORY_CI` |
| `<LEGACY_BRAND>_REPO_URL` | `DEV_FACTORY_REPO_URL` |
| `<LegacyBrand> Factory` | `Dev Factory` |
| `admin@<legacy-brand>.local` | `admin@dev-factory.local` |
| `<legacy-brand>-*.desktop` | `dev-factory-*.desktop` |
| `<LegacyBrand> · ...` | `Dev Factory · ...` |
| `<legacy-brand>_bg_*` | remover |
| `<LegacyBrand>-Dev` etc. | remover (menus GNOME) |

### Exceções tratadas manualmente

- `config/searxng/settings.yml`: remover segredo hardcoded; gerar via Vault/cache.
- `docker-compose.yml`: usar `${FACTORY_SLUG:-dev-factory}` e `${FACTORY_API_KEY:-dev-factory-local}`.
- `install.sh`: URL do repo passa para `dev-factory`; renomeação no GitHub é ação externa.
- `RELATORIO-ENXUGAMENTO-FACTORY.md`: mover para `docs/` e atualizar.
- Wallpapers binários: deletar, não renomear.
- `RELATORIO` e `README`: reescrever referências antigas, não apenas substituir texto.

### Arquivos com rebranding obrigatório

`install.sh`, `boot.sh`, `configure.sh`, `install/02-user.sh`, `install/04-desktop.sh`, `install/05-repo.sh`, `install/07-paperclip.sh`, `install/lib/common.sh`, `install/lib/ui.sh`, `docker-compose.yml`, `config/caddy/Caddyfile`, `config/opencode/config.json`, `config/paperclip/team.json`, `config/paperclip/team.yaml`, `config/searxng/settings.yml`, `assets/hub/index.html`, `scripts/healthcheck.sh`, `scripts/validate-config.py`, `.env.example`, `.gitignore`, `.github/workflows/ci.yml` e `README.md`.

---

## 4. Wizard de branding

### Fluxo

1. `install.sh` exibe o banner.
2. Pergunta **“Nome da factory [Dev Factory]:”** via `/dev/tty`.
3. Deriva o slug:
   - minúsculo;
   - espaços/underscores → hífen;
   - remove acentos quando possível;
   - apenas `[a-z0-9-]`;
   - sem hífen no início/fim;
   - máximo 31 caracteres.
4. Mostra `slug`, domínio `<slug>.local` e usuário Linux; pede confirmação.
5. Persiste `/etc/factory-bootstrap.env` com modo 600:
   - `FACTORY_NAME`, `FACTORY_SLUG`, `FACTORY_DOMAIN`
   - `FACTORY_USER`, `FACTORY_HOME`, `FACTORY_DIR`
   - `FACTORY_CONFIG_DIR`, `FACTORY_API_KEY`, `FACTORY_NETWORK`
   - `FACTORY_ADMIN_EMAIL` (default `admin@<slug>.local`) e `FACTORY_ADMIN_USER` (default `admin`)
6. Cria usuário e diretórios com os valores escolhidos.
7. `01.5-wizard.sh` lê o branding, exibe confirmação e segue para hardware.
8. `configure.sh` reutiliza o branding; o slug fica bloqueado após a criação do usuário.

### Modo não interativo

- `DEV_FACTORY_NAME` e `DEV_FACTORY_SLUG` podem vir do ambiente.
- CI usa `dev-factory` por padrão.
- Sem `/dev/tty`, segue com os defaults e registra no log.

---

## 5. Logo ASCII e README

### Logo

- Novo `scripts/branding/ascii_logo.py`.
- Fonte ASCII embutida no repo (A-Z, 0-9, hífen e espaço).
- Recebe o display name, converte para maiúsculas e renderiza `DEV-FACTORY`.
- Mantém o gradiente vertical atual: branco → amarelo → verde → azul.
- Remove o `©`.
- Fallback para texto simples se o nome tiver caracteres não suportados.
- `install/lib/ui.sh` passa a chamar o renderer.
- `install.sh` mantém uma arte compacta fixa `DEV-FACTORY` para o bootstrap, já que roda antes do clone.
- CI valida o renderer, o gradiente e a ausência de `<legacy-brand>©`.

### README

- `README.md` em inglês, com seção `Português (Brasil)`.
- `LICENSE` MIT com `Copyright (c) 2026 dev-maicondmenezes`.
- Posicionamento:
  - **Economy track:** 5 essenciais, workstation, provedores free, Ollama local, sem opcionais.
  - **Advanced track:** server headless, observabilidade, Langfuse, Open WebUI, n8n, Keycloak, provedores pagos e orçamentos do Paperclip.
  - “Sem sustos na fatura”: dashboards do 9router + `budgetMonthlyCents` por empresa/agente.
- Seções: quickstart, classes de hardware, essenciais vs opcionais, custos, white-label, arquitetura, segurança, FAQ, contribuição e licença.

---

## 6. Remoções e simplificações

- Remover `assets/wallpapers/` inteiro.
- Remover `install/08-wallpaper.sh`.
- Remover `scripts/setup-gnome-folders.sh`.
- Remover referências em `boot.sh`, `configure.sh`, `install/04-desktop.sh`, `validate-config.py` e CI.
- `install/04-desktop.sh` passa a gerar somente:
  - atalhos `.desktop` para web UIs selecionadas;
  - atalho do hub;
  - atalho CLI do healthcheck.
- Sem categorias, menus, pastas GNOME ou wallpapers.
- Apps nativos (VS Code, OpenCode Desktop, Antigravity) usam os atalhos próprios.

---

## 7. Arquitetura

### Novos arquivos

- `scripts/branding/ascii_logo.py` — logo dinâmica.
- `scripts/branding/slugify.py` ou função shell equivalente — validação de slug.
- `scripts/wizard/hardware.py` — detecção e score.
- `scripts/wizard/catalog.py` — carga/validação do YAML e resolução de bundles/dependências.
- `scripts/wizard/selection.py` — persistência em `/etc/dev-factory/selection.yaml` e `hardware.yaml`.
- `scripts/wizard/render.py` — gera override, Caddyfile, hub, hosts e atalhos.
- `scripts/wizard/cli.py` — fluxo whiptail e confirmação final.
- `scripts/wizard.sh` — entrada com `/dev/tty` e fallback não interativo.
- `scripts/secrets-sync.sh` — `bw unlock`, cache `age`, `factory.env` em tmpfs.
- `scripts/migrate-branding.sh` — migração opcional de instalações antigas.
- `scripts/update-cost-estimates.sh` — coleta `docker stats` e atualiza estimativas do YAML.
- `config/services.yaml` — catálogo único.
- `config/schema/services.schema.json` — schema do catálogo.
- `config/vault-items.yaml` — schema dos itens do Vaultwarden, sem segredos.
- `scripts/secrets-bootstrap.py` — gera contas iniciais e senhas fortes únicas por serviço, grava no Vaultwarden e exporta somente o necessário.
- `config/templates/Caddyfile.tmpl`, `config/templates/desktop-entry.tmpl`, `config/templates/hub-card.tmpl`.
- `systemd/dev-factory-secrets.service` — sync antes do Compose.
- `install/01.5-wizard.sh` — branding + hardware + seleção antes dos módulos 02..08.
- `docker-compose.optional.yml` — definições de todos os opcionais.
- `tests/` — `test_hardware.py`, `test_catalog.py`, `test_render.py`, `test_branding.py`, fixtures de `/proc`.
- `LICENSE`.
- `docs/RELATORIO-ENXUGAMENTO.md`, `docs/WHITE-LABEL.md`, `docs/COSTS.md`.
- `PLANO-EXECUCAO-WIZARD.md`.

### Arquivos alterados

- `install.sh` — pergunta o nome, slug, usuário, bootstrap env, URL `dev-factory`.
- `boot.sh` — adiciona `01.5-wizard.sh`; remove wallpaper.
- `install/01-base.sh` — `python3-yaml`, `whiptail` e `age` essenciais.
- `install/02-user.sh` — branding dinâmico, profile.d e aliases.
- `install/03-tools.sh` — `@bitwarden/cli`; condiciona IDEs à classe.
- `install/04-desktop.sh` — apenas atalhos simples.
- `install/05-repo.sh` — `.env` sem segredos; hosts/Avahi da seleção; bootstrap token.
- `install/06-stack.sh` — override gerado; modelos conforme seleção/classe.
- `install/07-paperclip.sh` — `PATCH` de agentes existentes.
- `configure.sh` — reduz etapas, reexecuta wizard, remove serviços antigos.
- `docker-compose.yml` — apenas essenciais (`core`) + Tailscale (`remote`).
- `config/caddy/Caddyfile` e `assets/hub/index.html` — templates de branding.
- `config/opencode/config.json`, `config/paperclip/team.json`, `team.yaml` — external-first.
- `scripts/healthcheck.sh` — checks dinâmicos + `--strict`.
- `scripts/validate-config.py` — catálogo, seleção, artefatos, segredos, modelos e branding.
- `.github/workflows/ci.yml` — testes, schema, override e integração.
- `.env.example` — apenas variáveis não secretas.
- `.gitignore` — `config/generated/`, `*.age`, `*.token`, `secrets.cache.age`, `factory.env`.
- `README.md` — reescrita open source.

---

## 8. Catálogo `config/services.yaml`

### Estrutura

```yaml
version: 1
classes:
  workstation:
    label: "Workstation"
    preselect: [core, models.workstation, desktop.gui]
  server:
    label: "Server headless"
    preselect: [core, bundle.observability]
resources:
  - id: paperclip
    type: service
    essential: true
    name: Paperclip
    profiles: [core]
    depends_on: [9router]
    hosts: [paperclip, factory]
    healthcheck: http://127.0.0.1:3100/api/health
    secrets: [paperclip.token]
    cost:
      ram_idle_mb: 490
      ram_peak_mb: 800
      disk_mb: 500
      cpu_cores: 0.5
      gpu: false
      source: measured
    icon: paperclip.ico
    hub: true
    shortcut: true
bundles:
  - id: observability
    name: Observabilidade
    resources: [prometheus, grafana, loki, cadvisor, node_exporter]
    preselect: [server]
```

### Recursos

**Essenciais bloqueados:** `paperclip`, `9router`, `ollama`, `caddy`, `vaultwarden`.

**Opcionais:**
- Observabilidade: `prometheus`, `grafana`, `loki`, `cadvisor`, `node_exporter`.
- Gestão: `portainer`.
- Automação: `n8n` + `n8n-db`.
- Dados/RAG: `qdrant`, `redis`.
- Busca/scraping: `searxng`, `crawl4ai`.
- Chat: `open-webui` + `open-webui-pipelines`.
- Observabilidade LLM: `langfuse` + `langfuse-clickhouse`, `langfuse-db`, `langfuse-minio`, `langfuse-redis`, `langfuse-worker`.
- Identidade: `keycloak`.
- Rede: `tailscale` (`profile: remote`).
- Modelos: `qwen2.5-coder:7b`, `llama3.2:3b`.
- Host: IDEs, OpenCode Desktop, Antigravity, Cortex, Go, Node, gh, CLI moderno.

### Estimativas iniciais (medidas na instância atual)

| Recurso | RAM ociosa | Pico | Imagem/disco |
|---|---:|---:|---:|
| paperclip | 490 MiB | ~800 MiB | 16,5 GB |
| 9router | 158 MiB | ~250 MiB | 1,35 GB |
| ollama | 219 MiB + modelo | 5–8 GB com 7B | 8,52 GB |
| caddy | 37 MiB | ~80 MiB | 92 MB |
| vaultwarden | 10 MiB | ~50 MiB | 416 MB |
| prometheus | 631 MiB | ~900 MiB | 389 MB |
| grafana | 403 MiB | ~600 MiB | 2,02 GB |
| loki | 52 MiB | ~120 MiB | 101 MB |
| cadvisor | 1,42 GiB | ~1,6 GiB | 107 MB |
| node_exporter | ~20 MiB | ~40 MiB | ~20 MB |
| portainer | 29 MiB | ~60 MiB | 201 MB |
| n8n + db | 320 MiB | ~600 MiB | 2,18 GB + 420 MB |
| qdrant | 127 MiB | ~300 MiB | 287 MB |
| redis | 7 MiB | ~50 MiB | 58 MB |
| searxng | 81 MiB | ~200 MiB | 402 MB |
| crawl4ai | 139 MiB | ~500 MiB | 8,18 GB |
| open-webui + pipelines | 797 MiB | ~1,2 GiB | 6,46 + 4,81 GB |
| langfuse completo | ~4,8 GiB | ~6 GiB | ~3,9 GB |
| keycloak | 1,27 GiB | ~1,6 GiB | 750 MB |
| tailscale | ~30 MiB | ~60 MiB | ~100 MB |

Fonte: `measured` na instância i5-8365U em 2026-11-20; `update-cost-estimates.sh` atualiza depois.

---

## 9. Fluxo do wizard

1. **Branding**: nome, slug, domínio, usuário, confirmação.
2. **Hardware**: CPU, threads, RAM total/disponível, swap, disco livre, GPU, sessão gráfica (`DISPLAY`/`WAYLAND_DISPLAY`), `systemd get-default`, container/CI.
3. **Classe**: calcula score, mostra tabela de evidências e pontuação; whiptail pergunta “aceitar workstation/server” com override.
4. **Pré-seleção**: essenciais bloqueados; aplica preselect da classe; expande bundles e dependências.
5. **Recursos**: checklist agrupado em “Essenciais” e “Opcionais”; modo avançado abre bundles; cada item mostra custo de RAM/disco/CPU/GPU e fonte.
6. **Resumo**: total de RAM ociosa/pico, disco, serviços, volumes que serão preservados/purgados e status do external-first.
7. **Confirmação**.
8. **Persistência**: `/etc/dev-factory/hardware.yaml` e `/etc/dev-factory/selection.yaml`.
9. **Renderização**: gera override, Caddyfile, hub, hosts/Avahi e atalhos somente dos selecionados.
10. **Execução**: aplica seleção, instala ferramentas de host conforme classe, sobe serviços, baixa modelos permitidos, reconcilia Paperclip e prepara segredos.
11. **Reexecução**: mostra seleção atual, aplica diff; recurso desmarcado é parado; pergunta se preserva o volume; se não preservar, avisa sobre riscos e executa purge/clean somente após confirmação explícita.

---

## 10. Classificação — exemplos

| Máquina | Score | Classe |
|---|---:|---|
| i5-8365U, 31G RAM, 20G livres, GUI | 1 | workstation |
| headless, 32G RAM, 128G livres, 8 threads, multi-user | 8 | server |
| headless, 64G RAM, 256G livres, 16 threads, GPU 8G+, multi-user | 11 | server |

O score é sempre exibido com a decomposição; o usuário pode trocar a classe.

---

## 11. Segredos e Vaultwarden

### Contas iniciais e senhas

- O branding define o usuário admin / primeiro usuário de cada serviço instalado:
  - `FACTORY_ADMIN_USER` (default `admin`) e `FACTORY_ADMIN_EMAIL` (default `admin@<slug>.local`).
  - Serviços que aceitam usuário admin no primeiro boot usam `FACTORY_ADMIN_USER` (ex.: Grafana `GF_SECURITY_ADMIN_USER`, n8n, Keycloak admin, Paperclip, Open WebUI, Langfuse).
  - Serviços que apenas aceitam cadastro inicial via interface/API usam `FACTORY_ADMIN_EMAIL` e a senha do Vault no provisionamento inicial automatizado.
- Cada serviço recebe senha forte, aleatória e única (`openssl rand -base64 32` ou equivalente), nunca reutilizada entre serviços.
- As senhas e contas são gravadas como itens `factory/<service>` no Vaultwarden (campos `username`, `password`, `email`, `url`), nunca salvas em `.env`, Compose ou arquivos versionados.
- `scripts/secrets-bootstrap.py` gera/rotaciona as credenciais, grava no Vaultwarden e exporta apenas as variáveis de ambiente estritamente necessárias em `/run/dev-factory/factory.env` (tmpfs, modo 600).
- Reexecuções não alteram nem re-geram senhas existentes no Vaultwarden; rotação de senhas só é realizada sob solicitação/confirmação explícita.

### Gerenciamento de segredos

- Vaultwarden é essencial.
- `bw` CLI via `npm @bitwarden/cli`, versão fixada.
- Itens: `factory/9router`, `factory/paperclip`, `factory/postgres`, `factory/langfuse`, `factory/n8n`, `factory/grafana`, `factory/keycloak`, `factory/tailscale`.
- `scripts/secrets-sync.sh`: `bw unlock` via `/dev/tty`, busca campos e grava `/run/dev-factory/factory.env` em tmpfs (600).
- `systemd/dev-factory-secrets.service`: decrypt automático de `/etc/dev-factory/secrets.cache.age` com chave `age` root-only `/etc/dev-factory/age.key`; usa cache se o Vault estiver fora.
- Bootstrap: `/etc/dev-factory/vault-bootstrap.token` root-only (600), fora do `.env` e do git.
- `.env` só com variáveis não secretas (`TZ`, `FACTORY_DOMAIN`, `LAN_IP`, `OLLAMA_MAX_LOADED_MODELS`, `OLLAMA_NUM_PARALLEL`).
- `validate-config.py` falha se detectar segredo no `.env`.
- Aceite: `docker compose up` funciona com Vaultwarden parado usando a cache.

---

## 12. External-first e Paperclip

- `team.json`: remove prefixo local obrigatório; IDs vêm do 9router `/v1/models`.
- Wizard consulta `http://127.0.0.1:20128/v1/models`, mostra opções e grava a escolha por agente.
- Ordem external-first; Ollama por último.
- `install/07-paperclip.sh`: `PATCH /api/companies/{id}/agents/{agentId}` quando modelo/config mudar; cria apenas ausentes.
- `scripts/validate-config.py`: valida IDs contra `/v1/models` quando disponível; sem exigir `ollama/*`.
- `config/9router/providers.md`: documenta a ordem de fallback sem segredos.
- Testes: (1) agente responde via externo; (2) invalida provedor → próximo; (3) invalida todos → `ollama ps` mostra modelo local e agente responde.

---

## 13. Fases de execução (Auto-contidas e Testáveis)

### Fase 0 — Fundação, licença e rebranding base
- **Objetivo:** Estabelecer a licença open-source, remover assets descontinuados e aplicar o rebranding em todo o repositório.
- **Ações:**
  - Criar `LICENSE` MIT.
  - Remover `assets/wallpapers/`, `install/08-wallpaper.sh` e `scripts/setup-gnome-folders.sh`.
  - Mapear e substituir ocorrências do branding antigo para `dev-factory` / `Dev Factory` em scripts, configs e documentação.
  - Atualizar `.gitignore` e links.
- **Validação:** `rg -i <legacy-brand>` retorna 0 ocorrências; testes unitários em `tests/test_branding.py` validam a ausência de strings antigas.

### Fase 1 — Branding bootstrap e logo ASCII
- **Objetivo:** Implementar a captura interativa/não-interativa do nome da factory e renderização do logo dinâmico.
- **Ações:**
  - Adicionar prompt de nome/slug no `install.sh`.
  - Desenvolver `scripts/branding/slugify.py` para sanitarização de slugs.
  - Gerar `/etc/factory-bootstrap.env` com variáveis de branding (`FACTORY_NAME`, `FACTORY_SLUG`, `FACTORY_DOMAIN`, `FACTORY_ADMIN_USER`, `FACTORY_ADMIN_EMAIL`).
  - Desenvolver `scripts/branding/ascii_logo.py` com fonte ASCII embutida e suporte a gradiente.
  - Integrar com `install/lib/ui.sh` e `install/01.5-wizard.sh`.
- **Validação:** Teste unitário `tests/test_branding.py` executando a geração de bootstrap env com entradas normais, com acentos e em modo não-interativo; teste de renderização do logo ASCII.

### Fase 2 — Catálogo de serviços e schema
- **Objetivo:** Criar o catálogo central unificado e o validador de schema.
- **Ações:**
  - Criar `config/services.yaml` unificando essenciais, opcionais, bundles, dependências e custos de hardware.
  - Criar `config/schema/services.schema.json`.
  - Atualizar `install/01-base.sh` para incluir `python3-yaml`.
  - Desenvolver `scripts/wizard/catalog.py` para carregar e validar o catálogo.
- **Validação:** Executar `python3 scripts/wizard/catalog.py` e `python3 -m unittest tests/test_catalog.py` para garantir integridade do YAML contra o JSON Schema.

### Fase 3 — Detecção de hardware e classificação
- **Objetivo:** Classificar a máquina em `workstation` ou `server` com base em recursos do sistema.
- **Ações:**
  - Desenvolver `scripts/wizard/hardware.py` para coletar CPU, RAM, GPU, VRAM, swap, sessão gráfica e multi-user target.
  - Calcular pontuação ponderada de hardware e emitir recomendação da classe.
  - Permitir override manual da classe.
- **Validação:** Executar `python3 -m unittest tests/test_hardware.py` usando fixtures de `/proc` fake (workstation leve vs server parrudo) e validar o score retornado.

### Fase 4 — Contas iniciais e gestão de segredos no Vaultwarden
- **Objetivo:** Gerar contas administrativas e senhas fortes/únicas por serviço gerenciadas pelo Vaultwarden.
- **Ações:**
  - Desenvolver `scripts/secrets-bootstrap.py` para criar senhas aleatórias únicas (`openssl rand -base64 32`) para cada serviço.
  - Mapear `FACTORY_ADMIN_USER` e `FACTORY_ADMIN_EMAIL` nos serviços selecionados.
  - Integrar com `@bitwarden/cli` (`bw`) e `age` para persistência em Vaultwarden e cache local criptografado (`/etc/dev-factory/secrets.cache.age`).
  - Criar a unit `systemd/dev-factory-secrets.service` para desembalar segredos em `/run/dev-factory/factory.env` (tmpfs 600).
- **Validação:** Executar `python3 scripts/secrets-bootstrap.py --test` validando que cada serviço obtém uma senha única no Vaultwarden, que o `.env` não possui segredos e que o arquivo `/run/dev-factory/factory.env` é gerado corretamente com permissão 600.

### Fase 5 — Interface do Wizard e renderização de artefatos
- **Objetivo:** Interface CLI do wizard, persistência da seleção e gerador de Compose/Caddy/Hub.
- **Ações:**
  - Desenvolver `scripts/wizard/selection.py`, `render.py` e `cli.py` (usando `whiptail` com fallback para texto).
  - Persistir `/etc/dev-factory/selection.yaml` e `hardware.yaml`.
  - Renderizar `docker-compose.selected.yml`, Caddyfile, hub HTML, `/etc/hosts` e atalhos `.desktop`.
- **Validação:** Executar `python3 scripts/wizard/render.py --test` e rodar `docker compose -f docker-compose.yml -f config/generated/docker-compose.selected.yml config -q` para garantir que a sintaxe Compose e os templates gerados são válidos.

### Fase 6 — Paperclip external-first e reconciliação
- **Objetivo:** Configurar o Paperclip para utilizar modelos de IA externos via 9router priorizando provedores em nuvem sobre Ollama local.
- **Ações:**
  - Atualizar `config/paperclip/team.json` e `team.yaml` removendo prefixos fixos.
  - Consultar endpoint `/v1/models` do 9router no wizard para escolha de modelos por agente.
  - Atualizar `install/07-paperclip.sh` para efetuar `PATCH` REST nos agentes existentes sem recriar registros.
- **Validação:** Executar script de teste chamando a API do Paperclip para verificar se agentes utilizam o modelo selecionado e se o fallback para Ollama local funciona quando o provedor externo é desativado.

### Fase 7 — Documentação, CI e validação end-to-end
- **Objetivo:** Atualizar documentação, pipelines de integração contínua e realizar teste completo de instalação.
- **Ações:**
  - Reescrever `README.md` (Inglês e pt-BR) e documentação em `docs/`.
  - Atualizar `.github/workflows/ci.yml` incluindo testes unitários, validação de schema, linter (`shellcheck`), e teste de renderização.
  - Desenvolver `scripts/validate-config.py` unificado.
- **Validação:** Executar `python3 scripts/validate-config.py` e `shellcheck` em todos os scripts Bash; simulação completa em container/VM Debian 13 limpa.

---

## 14. Aceite

### Wizard e catálogo

- Wizard pergunta o nome no início.
- Nome customizado propaga para usuário, caminhos, domínios, Compose, Caddy, hub, atalhos, env e contas iniciais dos serviços.
- Cada serviço instalado tem usuário admin/primeiro usuário derivado do branding e senha forte única armazenada no Vaultwarden.
- Default `dev-factory` funciona sem interação.
- Score classifica corretamente; override funciona.
- Essenciais bloqueados; opcionais com bundles e modo avançado.
- Custo de hardware visível por recurso, com fonte.
- Override gerado contém apenas os selecionados.
- Caddy, hub, hosts e atalhos sem links mortos.
- Modo não interativo usa defaults da classe.
- Reexecução idempotente; volume só é removido após aviso e confirmação.

### White-label e open source

- Logo ASCII dinâmica com gradiente, sem `©`.
- README inglês + pt-BR; licença MIT.
- Sem wallpapers ou menus GNOME.
- Atalhos apenas para web UIs, hub e healthcheck.
- `rg -i <legacy-brand>` retorna zero.
- CI e testes verdes.
- Instância atual permanece intocada.

### Segurança e Paperclip

- `.env` sem segredos; cache `age` sobe com Vault parado.
- Agentes external-first com fallback local validado.

---

## 15. Riscos e mitigação

| Risco | Mitigação |
|---|---|
| Renomear usuário/home é invasivo | Só futuras instalações; migração opcional e documentada |
| Renomear repo quebra one-liner | Coordenar rename no GitHub antes de publicar |
| Slug com acentos/espaços | Slugify + validação + confirmação |
| Fonte ASCII não cobrir todos os caracteres | Fonte embutida + fallback texto |
| Compose com variáveis de branding | Defaults `dev-factory` e testes `docker compose config` |
| Segredo hardcoded no SearXNG | Migrar para Vault/cache |
| Wallpapers removidos reduzem polish | Decisão consciente; atalhos e hub continuam |
| whiptail não mostra custo rico por item | `--item-help` + tela de resumo separada |
| Merge do Compose complexo | Override gerado + testes `docker compose config` |
| Bundle Langfuse pesado | Marcado como alto custo, server-only, desmarcado por padrão |
| Segredos em cache root-only | Documentar tradeoff e proteger chave com 600 |

---

## 16. Próximo passo

1. Aprovar este plano.
2. Iniciar pela Fase 0: rebranding, licença, remoções e verificação de ocorrências.
3. Manter a instância atual intocada durante todo o processo.
