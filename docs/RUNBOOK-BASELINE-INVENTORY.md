# Runbook — Inventário baseline (Story S00.1 / Epic E00)

Script: `scripts/baseline-inventory.py`

## Objetivo

Inventário **read-only** de baseline da Dev Factory cobrindo **repo, runtime, serviços, Hub, installer,
branches, configurações e dados**, gerando:

1. **Relatório de baseline** (`docs/baseline/RELATORIO-BASELINE-S00.1.md`); e
2. **Checklist de preservação** (`docs/baseline/CHECKLIST-PRESERVACAO-S00.1.md`).

Nenhuma ação destrutiva; nenhuma alteração de código, compose, containers, volumes, serviços, branches
ou segredos. Única escrita: arquivos explicitamente passados via `--output`/`--checklist-output`.

## Pré-requisitos

- Python 3.11+ (repo usa 3.13). Sem dependências novas.
- `git` no PATH (opcional — seção `branches` degrada para `unavailable`).
- `docker` no PATH + daemon (opcional — runtime registra `available=false`).
- PyYAML (opcional — já exigido pelo projeto; sem ele, seções YAML ficam `partial`/`unavailable`).

## Uso

```bash
# Relatório + checklist deste repo (Markdown)
python3 scripts/baseline-inventory.py --root . \
  --output docs/baseline/RELATORIO-BASELINE-S00.1.md \
  --checklist-output docs/baseline/CHECKLIST-PRESERVACAO-S00.1.md

# Saída no terminal
python3 scripts/baseline-inventory.py --root .

# Machine-readable
python3 scripts/baseline-inventory.py --root . --format json > /tmp/opencode/baseline.json

# Incluir timestamp de geração (quebra determinismo; default desligado)
python3 scripts/baseline-inventory.py --root . --timestamp
```

### Flags

| Flag | Default | Descrição |
|---|---|---|
| `--root PATH` | `.` | Raiz do repositório a inventariar. |
| `--format markdown\|json` | `markdown` | Formato da saída. |
| `--output FILE` | stdout | Grava o relatório neste arquivo. |
| `--checklist-output FILE` | — | Grava o checklist de preservação (Markdown). |
| `--timestamp` | off | Inclui `generated_at` (UTC ISO-8601). |

### Códigos de saída

- `0` — inventário gerado (seções individuais podem ser `partial`/`unavailable` com avisos).
- `1` — `--root` inexistente/não é diretório/ilegível, ou falha de I/O.
- `2` — argumentos inválidos (argparse).

## Seções do inventário

- **repo**: root, nome, contagem de arquivos versionados, entradas top-level, se é repo git.
- **runtime**: versão/implementação Python, OS/arch, `/etc/os-release`, versão git, Docker/Compose, bash, PyYAML.
- **services**: serviços do compose (nome, imagem/build, perfis, portas, volumes, healthcheck, restart;
  **`environment` omitido**), perfis, volumes nomeados, catálogo `config/services.yaml`, unidades `systemd/`.
- **hub**: `assets/hub/index.html`, links `*.local`, ícones referenciados e em disco.
- **installer**: `install.sh`, `boot.sh`, `configure.sh` (presente/executável), passos `install/*.sh`, libs `install/lib/*.sh`.
- **branches**: branch atual, upstream, ahead/behind, remotes, branches locais/remotas, working tree (`git status --porcelain`), untracked.
- **config**: arquivos `config/`, `.env.example`, chaves (somente **nomes**), `.env` presente/versionado/gitignored/modo.
- **data**: volumes nomeados, diretórios `data/`/`volumes/`, arquivos de banco, `.git`, caminhos de dados no host a preservar.

## Segurança

- **Segredos nunca são lidos nem emitidos.** `.env` é inspecionado só para presença, modo, se é versionado
  e **nomes** de chaves; valores nunca. `environment` do compose é omitido. `.env.example` lista só chaves.
- Saída determinística (ordenada; sem timestamp por padrão) → idempotente; re-execução não muda nada.
- Ferramentas externas indisponíveis (git/docker/PyYAML) → `status` + `errors`, sem falha total.

## Checklist de preservação (P01–P16)

Antes de qualquer refactor/remoção/migração, verificar itens `attention`/`manual`:

- Working tree sujo e untracked preservados (backup/stash explícito; nada sobrescrito).
- Branches locais/remotas inventariadas; divergência ahead/behind registrada antes de push/reset; nenhuma branch removida.
- `.env` local NÃO versionado; `.env.example` com placeholders; segredos nunca no relatório.
- Containers/serviços/compose/systemd inalterados.
- Volumes nomeados + caminhos de dados no host (`/etc/dev-factory`, `/run/dev-factory`, `/var/lib/docker/volumes`,
  `~/factory`, `~/factory/projects`) com backup antes de remoção; nenhum dado tocado.
- `.git` preservado; nenhuma operação destrutiva sem confirmação.

## Rollback / recuperação

Nenhuma ação destrutiva sem confirmação. Rollback:

1. Código: `git restore` / `git checkout` + backup do working tree; branches remotas intactas.
2. Dados: restaurar volumes/diretórios listados a partir de backup; migrações explícitas e reversíveis.
3. Serviços: nenhum container/serviço foi alterado por este inventário.

## Testes

```bash
python3 -m unittest tests.test_baseline_inventory -v
python3 -m unittest discover tests          # suíte completa
python3 scripts/validate-config.py          # validações estáticas do projeto
```

Cobertura: happy path integrado (CLI + subprocess), falha (root inválido, git/docker indisponível, compose
inválido, seções ausentes, formato inválido) e limites (repo vazio, sem serviços, working tree sujo,
untracked, parsing de chaves, ausência de segredos em texto plano, idempotência, read-only).
