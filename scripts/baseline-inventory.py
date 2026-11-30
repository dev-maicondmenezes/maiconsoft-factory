#!/usr/bin/env python3
"""Inventário baseline read-only da Dev Factory (Story S00.1 / Epic E00).

Gera um relatório de baseline e um checklist de preservação cobrindo:
repo, runtime, serviços, Hub, installer, branches, configurações e dados.

Garantias:
- Não altera nada no repositório nem no host; única escrita é nos arquivos
  explicitamente passados via --output/--checklist-output.
- Nunca emite valores de segredos; somente nomes de chaves e presença.
- Saída determinística (ordenada; sem timestamps por padrão; idempotente).
- Falhas de ferramentas externas (git, docker, PyYAML) viram seções
  "unavailable"/"partial" com lista de erros; não derrubam o inventário.

Uso:
  python3 scripts/baseline-inventory.py [--root PATH] [--format markdown|json]
      [--output FILE] [--checklist-output FILE] [--timestamp]
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

try:
    import yaml
except ImportError:  # PyYAML opcional: seções YAML degradam para 'unavailable'
    yaml = None

SCHEMA_VERSION = 1
STORY_REF = "S00.1"
EPIC_REF = "E00"

SECTIONS = (
    "repo",
    "runtime",
    "services",
    "hub",
    "installer",
    "branches",
    "config",
    "data",
)

COMPOSE_FILENAMES = ("docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml")
ENV_KEY_RE = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=")
HUB_LINK_RE = re.compile(r"http://([a-z0-9.-]+)")
HUB_ICON_RE = re.compile(r"icons/([^\"]+)")
SYSTEMD_SUFFIXES = (".service", ".timer", ".socket", ".target", ".mount", ".path")

# Caminhos de dados no host documentados para verificação manual de preservação
# (não são lidos; apenas inventariados como risco de perda).
HOST_DATA_PATHS = (
    "/etc/dev-factory",
    "/run/dev-factory",
    "/var/lib/docker/volumes",
    "~/factory",
    "~/factory/projects",
)

# --------------------------------------------------------------------------- helpers

def _run(cmd: list[str], cwd: Path, timeout: int = 15) -> subprocess.CompletedProcess | None:
    """Executa comando somente-leitura; retorna None se indisponível/falhar."""
    try:
        return subprocess.run(
            cmd,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None


def _git(root: Path, *args: str) -> str | None:
    """Retorna stdout de um comando git read-only, ou None."""
    if shutil.which("git") is None:
        return None
    proc = _run(["git", "-C", str(root), *args], root)
    if proc is None or proc.returncode != 0:
        return None
    return proc.stdout


def _read_text(path: Path) -> tuple[str | None, str | None]:
    """Lê arquivo texto; retorna (conteúdo, erro). Nunca propaga exceção."""
    try:
        return path.read_text(encoding="utf-8", errors="replace"), None
    except OSError as exc:
        return None, f"{path.name}: {exc.strerror or exc}"


def _is_executable(path: Path) -> bool:
    try:
        return bool(path.stat().st_mode & 0o111)
    except OSError:
        return False


def _rel(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def _env_key_names(path: Path) -> list[str]:
    """Retorna somente os NOMES das chaves de um arquivo .env; valores ignorados."""
    content, err = _read_text(path)
    if content is None:
        return []
    names = {m.group(1) for m in (ENV_KEY_RE.match(line) for line in content.splitlines()) if m}
    return sorted(names)


def _section(status: str, data: dict, errors: list[str]) -> dict:
    return {"status": status, "data": data, "errors": sorted(set(errors))}


# --------------------------------------------------------------------------- collectors

def collect_repo(root: Path) -> dict:
    errors: list[str] = []
    tracked_files: list[str] = []
    out = _git(root, "ls-files")
    if out is None:
        errors.append("git ls-files indisponível (repo git não detectado ou git ausente)")
    else:
        tracked_files = sorted(line for line in out.splitlines() if line)

    top_level: list[str] = []
    if root.is_dir():
        try:
            top_level = sorted(p.name + ("/" if p.is_dir() else "") for p in root.iterdir())
        except OSError as exc:
            errors.append(f"listagem de top-level falhou: {exc}")
    data = {
        "root": ".",
        "name": root.name or ".",
        "top_level_entries": [e for e in top_level if e not in (".git/", "__pycache__/")],
        "tracked_files_count": len(tracked_files),
        "is_git_repo": out is not None,
    }
    return _section("ok" if not errors else "partial", data, errors)


def collect_runtime(root: Path) -> dict:
    errors: list[str] = []
    os_release: dict[str, str] = {}
    os_release_path = Path("/etc/os-release")
    if os_release_path.is_file():
        content, err = _read_text(os_release_path)
        if err:
            errors.append(err)
        else:
            for line in (content or "").splitlines():
                if "=" in line and not line.startswith("#"):
                    k, _, v = line.partition("=")
                    os_release[k] = v.strip().strip('"')

    git_version = None
    if shutil.which("git"):
        proc = _run(["git", "--version"], root)
        git_version = proc.stdout.strip() if proc and proc.returncode == 0 else None
        if git_version is None:
            errors.append("git --version falhou")

    docker: dict = {"available": False, "server_version": None, "compose_version": None}
    if shutil.which("docker"):
        ver = _run(["docker", "version", "--format", "{{.Server.Version}}"], root)
        if ver and ver.returncode == 0 and ver.stdout.strip():
            docker = {"available": True, "server_version": ver.stdout.strip(), "compose_version": None}
            comp = _run(["docker", "compose", "version", "--short"], root)
            if comp and comp.returncode == 0:
                docker["compose_version"] = comp.stdout.strip() or None
            else:
                errors.append("docker compose version indisponível")
        else:
            errors.append("docker presente mas daemon/servidor indisponível")
    else:
        errors.append("docker não encontrado no PATH")

    data = {
        "python_version": platform.python_version(),
        "python_executable": os.path.basename(sys.executable) or "python",
        "implementation": platform.python_implementation(),
        "os": platform.system(),
        "os_release": platform.release(),
        "machine": platform.machine(),
        "os_release_info": {k: os_release[k] for k in sorted(os_release) if k in ("NAME", "VERSION_ID", "PRETTY_NAME")},
        "git_version": git_version,
        "docker": docker,
        "bash_present": shutil.which("bash") is not None,
        "pyyaml_present": yaml is not None,
    }
    return _section("ok" if not errors else "partial", data, errors)


def _find_compose(root: Path) -> Path | None:
    for name in COMPOSE_FILENAMES:
        candidate = root / name
        if candidate.is_file():
            return candidate
    return None


def _load_yaml(path: Path, errors: list[str], what: str):
    if yaml is None:
        errors.append(f"PyYAML indisponível; {what} não pôde ser parseado")
        return None
    content, err = _read_text(path)
    if err:
        errors.append(err)
        return None
    try:
        return yaml.safe_load(content)
    except yaml.YAMLError as exc:
        errors.append(f"{what}: YAML inválido ({exc.__class__.__name__})")
        return None


def collect_services(root: Path) -> dict:
    errors: list[str] = []
    services_out: list[dict] = []
    profiles: set[str] = set()
    named_volumes: set[str] = set()
    compose_file = _find_compose(root)

    if compose_file is None:
        errors.append("arquivo compose não encontrado (docker-compose.yml/compose.yaml)")
    else:
        data = _load_yaml(compose_file, errors, "compose")
        if isinstance(data, dict):
            raw_services = data.get("services") or {}
            if not isinstance(raw_services, dict):
                errors.append("compose: seção 'services' não é um mapeamento")
                raw_services = {}
            for name in sorted(raw_services):
                spec = raw_services[name] or {}
                if not isinstance(spec, dict):
                    errors.append(f"compose: serviço '{name}' não é um mapeamento")
                    continue
                svc_profiles = sorted(str(p) for p in (spec.get("profiles") or []))
                profiles.update(svc_profiles)
                svc_volumes = spec.get("volumes") or []
                svc_named = sorted(
                    v.split(":")[0]
                    for v in svc_volumes
                    if isinstance(v, str) and v and not v.startswith(("/", ".", "~")) and ":" in v
                )
                named_volumes.update(svc_named)
                ports = [str(p) for p in (spec.get("ports") or [])]
                services_out.append({
                    "name": name,
                    "image": spec.get("image"),
                    "build": bool(spec.get("build")),
                    "profiles": svc_profiles,
                    "ports": sorted(ports),
                    "named_volumes": svc_named,
                    "has_healthcheck": bool(spec.get("healthcheck")),
                    "restart": spec.get("restart"),
                    # 'environment' deliberadamente omitido (pode conter segredos)
                })
            top_volumes = data.get("volumes") or {}
            if isinstance(top_volumes, dict):
                named_volumes.update(str(v) for v in top_volumes)
        elif data is not None:
            errors.append("compose: raiz não é um mapeamento")

    # Catálogo unificado config/services.yaml
    catalog_summary: dict | None = None
    catalog_path = root / "config" / "services.yaml"
    if catalog_path.is_file():
        catalog = _load_yaml(catalog_path, errors, "config/services.yaml")
        if isinstance(catalog, dict):
            resources = catalog.get("resources") or []
            by_type: dict[str, int] = {}
            for r in resources if isinstance(resources, list) else []:
                by_type[str((r or {}).get("type", "unknown"))] = by_type.get(str((r or {}).get("type", "unknown")), 0) + 1
            catalog_summary = {
                "version": catalog.get("version"),
                "resources_count": len(resources) if isinstance(resources, list) else 0,
                "resources_by_type": {k: by_type[k] for k in sorted(by_type)},
                "essential": sorted(str(r.get("id")) for r in resources if isinstance(r, dict) and r.get("essential")),
                "bundles": sorted(str(b.get("id")) for b in (catalog.get("bundles") or []) if isinstance(b, dict)),
                "classes": sorted(str(c) for c in (catalog.get("classes") or {})),
            }
    else:
        errors.append("config/services.yaml não encontrado")

    systemd_dir = root / "systemd"
    systemd_units = sorted(
        p.name for p in systemd_dir.iterdir()
        if p.is_file() and p.suffix in SYSTEMD_SUFFIXES
    ) if systemd_dir.is_dir() else []

    data = {
        "compose_file": _rel(root, compose_file) if compose_file else None,
        "compose_services_count": len(services_out),
        "compose_services": services_out,
        "compose_profiles": sorted(profiles),
        "named_volumes": sorted(named_volumes),
        "catalog": catalog_summary,
        "systemd_units": systemd_units,
    }
    status = "ok" if not errors else "partial"
    return _section(status, data, errors)


def collect_hub(root: Path) -> dict:
    errors: list[str] = []
    hub_dir = root / "assets" / "hub"
    index = hub_dir / "index.html"
    data: dict = {"hub_dir": _rel(root, hub_dir), "index_present": index.is_file(), "links": [], "icons": []}
    if not index.is_file():
        errors.append("assets/hub/index.html não encontrado")
    else:
        content, err = _read_text(index)
        if err:
            errors.append(err)
        else:
            data["links"] = sorted(set(HUB_LINK_RE.findall(content or "")))
            data["icons"] = sorted(set(HUB_ICON_RE.findall(content or "")))
    icons_dir = hub_dir / "icons"
    data["icons_dir_present"] = icons_dir.is_dir()
    data["icons_on_disk"] = sorted(p.name for p in icons_dir.iterdir() if p.is_file()) if icons_dir.is_dir() else []
    return _section("ok" if not errors else "partial", data, errors)


def collect_installer(root: Path) -> dict:
    errors: list[str] = []
    entry_points = ["install.sh", "boot.sh", "configure.sh"]
    entries = []
    for name in entry_points:
        p = root / name
        entries.append({
            "path": name,
            "present": p.is_file(),
            "executable": _is_executable(p),
        })
        if not p.is_file():
            errors.append(f"{name} não encontrado")
        elif not _is_executable(p):
            errors.append(f"{name} não é executável")

    install_dir = root / "install"
    steps = sorted(p.name for p in install_dir.glob("*.sh")) if install_dir.is_dir() else []
    libs = sorted(p.name for p in (install_dir / "lib").glob("*.sh")) if (install_dir / "lib").is_dir() else []
    if not install_dir.is_dir():
        errors.append("diretório install/ não encontrado")

    data = {
        "entry_points": entries,
        "install_steps": steps,
        "install_libs": libs,
        "docs": sorted(p.name for p in [root / "PLANO-EXECUCAO-WIZARD.md"] if p.is_file()),
    }
    return _section("ok" if not errors else "partial", data, errors)


def collect_branches(root: Path) -> dict:
    errors: list[str] = []
    data: dict = {
        "is_git_repo": False,
        "current": None,
        "branches": [],
        "remote_branches": [],
        "remotes": [],
        "ahead": None,
        "behind": None,
        "upstream": None,
        "dirty": False,
        "entries": [],
    }
    rev = _git(root, "rev-parse", "--is-inside-work-tree")
    if rev is None or rev.strip() != "true":
        errors.append("não é um repositório git acessível")
        return _section("unavailable", data, errors)

    data["is_git_repo"] = True
    head = _git(root, "rev-parse", "--abbrev-ref", "HEAD")
    data["current"] = head.strip() if head else None
    if data["current"] == "HEAD":
        data["detached_head"] = True

    branches_out = _git(root, "for-each-ref", "--format=%(refname:short)", "refs/heads")
    data["branches"] = sorted((branches_out or "").splitlines())
    remotes_out = _git(root, "remote", "-v")
    remotes: set[str] = set()
    for line in (remotes_out or "").splitlines():
        parts = line.split()
        if parts:
            remotes.add(parts[0])
    data["remotes"] = sorted(remotes)

    remote_branch_out = _git(root, "for-each-ref", "--format=%(refname:short)", "refs/remotes")
    data["remote_branches"] = sorted(
        b for b in (remote_branch_out or "").splitlines()
        if b and not b.endswith("/HEAD") and b not in remotes
    )

    upstream = _git(root, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{upstream}")
    if upstream:
        data["upstream"] = upstream.strip()
        counts = _git(root, "rev-list", "--left-right", "--count", "HEAD...@{upstream}")
        if counts:
            parts = counts.split()
            if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
                data["ahead"] = int(parts[0])
                data["behind"] = int(parts[1])
    else:
        errors.append("sem upstream configurado para a branch atual")

    porcelain = _git(root, "status", "--porcelain=v1", "-uall")
    if porcelain is None:
        errors.append("git status --porcelain falhou")
    else:
        entries = sorted(line for line in porcelain.splitlines() if line.strip())
        data["entries"] = entries
        data["dirty"] = bool(entries)
        data["untracked"] = sorted(line[3:] for line in entries if line.startswith("??"))
    return _section("ok" if not errors else "partial", data, errors)


def collect_config(root: Path) -> dict:
    errors: list[str] = []
    config_dir = root / "config"
    config_files = sorted(_rel(root, p) for p in config_dir.rglob("*") if p.is_file()) if config_dir.is_dir() else []
    if not config_dir.is_dir():
        errors.append("diretório config/ não encontrado")

    env_example = root / ".env.example"
    env = root / ".env"
    env_example_keys = _env_key_names(env_example) if env_example.is_file() else []
    env_keys = _env_key_names(env) if env.is_file() else []  # somente nomes

    gitignore = root / ".gitignore"
    gitignore_content, _ = _read_text(gitignore)
    env_ignored = bool(gitignore_content and re.search(r"^\.env$", gitignore_content, re.M))
    env_tracked = _git(root, "ls-files", "--error-unmatch", ".env") is not None

    env_mode = None
    if env.is_file():
        try:
            env_mode = oct(env.stat().st_mode & 0o777)
        except OSError:
            pass

    data = {
        "config_dir_present": config_dir.is_dir(),
        "config_files": config_files,
        "config_files_count": len(config_files),
        "env_example_present": env_example.is_file(),
        "env_example_keys": env_example_keys,  # nomes, nunca valores
        "env_present": env.is_file(),
        "env_key_names": env_keys,  # nomes, nunca valores
        "env_gitignored": env_ignored,
        "env_tracked": env_tracked,
        "env_file_mode": env_mode,
        # valores de segredos deliberadamente NUNCA lidos/emitidos
        "secrets_redacted": True,
    }
    return _section("ok" if not errors else "partial", data, errors)


def collect_data(root: Path) -> dict:
    errors: list[str] = []
    # Reusa volumes nomeados da seção services (recomputa para manter collector isolado)
    named_volumes: set[str] = set()
    compose_file = _find_compose(root)
    if compose_file is not None:
        data = _load_yaml(compose_file, [], "compose")
        if isinstance(data, dict):
            top = data.get("volumes") or {}
            if isinstance(top, dict):
                named_volumes.update(str(v) for v in top)
            raw_services = data.get("services") or {}
            if isinstance(raw_services, dict):
                for spec in raw_services.values():
                    if not isinstance(spec, dict):
                        continue
                    for v in spec.get("volumes") or []:
                        if isinstance(v, str) and v and not v.startswith(("/", ".", "~")) and ":" in v:
                            named_volumes.add(v.split(":")[0])

    data_files: list[str] = []
    data_dirs: list[str] = []
    try:
        for p in root.rglob("*"):
            if ".git" in p.parts or "__pycache__" in p.parts:
                continue
            if p.is_dir() and p.name in ("data", "volumes"):
                data_dirs.append(_rel(root, p))
            elif p.is_file() and (p.suffix in (".db", ".sqlite", ".sqlite3") or ".sqlite" in p.name):
                data_files.append(_rel(root, p))
    except OSError as exc:
        errors.append(f"varredura de dados falhou: {exc}")

    git_dir = root / ".git"
    data = {
        "named_volumes": sorted(named_volumes),
        "data_dirs": sorted(data_dirs),
        "data_files": sorted(data_files),
        "git_repository_present": git_dir.exists(),
        "git_dir": ".git" if git_dir.exists() else None,
        "host_data_paths_to_preserve": list(HOST_DATA_PATHS),
        # inventário read-only: nenhum dado é movido, removido ou alterado
    }
    return _section("ok" if not errors else "partial", data, errors)


# --------------------------------------------------------------------------- checklist

def build_checklist(inv: dict) -> list[dict]:
    branches = inv["branches"]["data"]
    config = inv["config"]["data"]
    data_sec = inv["data"]["data"]
    services = inv["services"]["data"]

    def item(cid: str, area: str, desc: str, status: str) -> dict:
        return {"id": cid, "area": area, "description": desc, "status": status}

    checklist = [
        item("P01", "repo", "Working tree inspecionado; nenhuma alteração sobrescreve trabalho existente.",
             "attention" if branches.get("dirty") else "ok"),
        item("P02", "repo", "Arquivos untracked inventariados e preservados.",
             "attention" if branches.get("untracked") else "ok"),
        item("P03", "branches", "Todas as branches locais e remotas inventariadas; nenhuma branch removida.",
             "ok" if branches.get("is_git_repo") else "unavailable"),
        item("P04", "branches", "Divergência ahead/behind registrada antes de qualquer push/reset.",
             "attention" if (branches.get("ahead") or branches.get("behind")) else "ok"),
        item("P05", "config", ".env existe apenas local, NÃO versionado e nunca copiado para o relatório.",
             "ok" if (not config.get("env_tracked")) else "attention"),
        item("P06", "config", "Segredos em texto plano não aparecem no relatório (somente nomes de chaves).",
             "ok"),
        item("P07", "config", ".env.example versionado com placeholders; chaves conferidas.",
             "ok" if config.get("env_example_present") else "attention"),
        item("P08", "services", "Serviços e perfis do compose inventariados; nenhum container/serviço alterado.",
             "ok" if services.get("compose_services_count") is not None else "unavailable"),
        item("P09", "data", "Volumes nomeados inventariados; backup antes de qualquer remoção; nenhum volume tocado.",
             "ok"),
        item("P10", "data", "Caminhos de dados no host listados para verificação manual de backup.",
             "manual"),
        item("P11", "data", "Repositório git (.git) preservado; nenhuma operação destrutiva sem confirmação.",
             "ok" if data_sec.get("git_repository_present") else "attention"),
        item("P12", "installer", "Installer/wizard preservados; nenhum script de instalação executado por este inventário.",
             "ok"),
        item("P13", "hub", "Assets do Hub preservados; nenhum asset removido.",
             "ok"),
        item("P14", "runtime", "Runtime (Python/bash/git/docker) inventariado; nenhuma alteração de versão.",
             "ok"),
        item("P15", "rollback", "Rollback documentado: restaurar via git + backups; migrações explícitas e reversíveis.",
             "manual"),
    ]

    if branches.get("dirty"):
        checklist.append(item(
            "P16", "repo",
            f"Working tree sujo com {len(branches.get('entries') or [])} entrada(s); preservar antes de qualquer refactor (backup/stash explícito).",
            "attention",
        ))
    return checklist


# --------------------------------------------------------------------------- rendering

def _md_table(headers: list[str], rows: list[list[str]]) -> str:
    def cell(s: object) -> str:
        return str(s).replace("|", "\\|").replace("\n", " ")
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    lines += ["| " + " | ".join(cell(c) for c in row) + " |" for row in rows]
    return "\n".join(lines)


def _render_section(title: str, section: dict, body: str) -> str:
    parts = [f"## {title}", "", f"**Status:** `{section['status']}`", ""]
    if body:
        parts += [body, ""]
    if section["errors"]:
        parts += ["**Avisos/erros:**", ""] + [f"- {e}" for e in section["errors"]] + [""]
    return "\n".join(parts)


def render_checklist_markdown(inv: dict, checklist: list[dict]) -> str:
    icons = {"ok": "✅", "attention": "⚠️", "manual": "🔲", "unavailable": "❓"}
    lines = [
        f"# Checklist de preservação — {STORY_REF} / {EPIC_REF}",
        "",
        "Gerado por `scripts/baseline-inventory.py`. Inventário read-only; nenhum dado foi alterado.",
        "",
    ]
    for c in checklist:
        lines.append(f"- {icons.get(c['status'], '🔲')} **{c['id']} [{c['area']}]** {c['description']} _(status: {c['status']})_")
    lines += [
        "",
        "## Caminhos de dados no host a verificar manualmente",
        "",
    ]
    for p in inv["data"]["data"].get("host_data_paths_to_preserve", []):
        lines.append(f"- `{p}` — confirmar backup antes de qualquer alteração; este inventário não lê nem modifica.")
    lines += [
        "",
        "## Regra de rollback",
        "",
        "Nenhuma ação destrutiva sem confirmação. Restaurar código via git (`git restore`/`git checkout` + backup),",
        "restaurar dados via backup dos volumes/diretórios acima; migrações explícitas e reversíveis.",
        "",
    ]
    return "\n".join(lines)


def render_report_markdown(inv: dict, checklist: list[dict], generated_at: str | None) -> str:
    repo = inv["repo"]["data"]
    runtime = inv["runtime"]["data"]
    services = inv["services"]["data"]
    hub = inv["hub"]["data"]
    installer = inv["installer"]["data"]
    branches = inv["branches"]["data"]
    config = inv["config"]["data"]
    data = inv["data"]["data"]

    out = [
        f"# Relatório de baseline — {STORY_REF} / {EPIC_REF}",
        "",
        "**Título da story:** Inventário baseline de repo, runtime, serviços, Hub, installer, branches, "
        "configurações e dados; gerar relatório e checklist de preservação.",
        "",
        f"**Schema:** `{inv['schema_version']}` · **Inventário read-only** · **Segredos:** nunca emitidos em texto plano",
        "",
    ]
    if generated_at:
        out += [f"**Gerado em:** {generated_at}", ""]
    out += [
        "## Resumo",
        "",
        _md_table(["Área", "Status"], [[s, inv[s]["status"]] for s in SECTIONS]),
        "",
    ]

    out.append(_render_section("Repo", inv["repo"], "\n".join([
        _md_table(["Campo", "Valor"], [
            ["Root", repo["root"]],
            ["Repo git", str(repo["is_git_repo"])],
            ["Arquivos versionados", str(repo["tracked_files_count"])],
        ]),
        "",
        "**Entradas top-level:** " + (", ".join(f"`{e}`" for e in repo["top_level_entries"]) or "nenhuma"),
    ])))

    out.append(_render_section("Runtime", inv["runtime"], _md_table(["Item", "Valor"], [
        ["Python", runtime["python_version"]],
        ["Implementação", runtime["implementation"]],
        ["Executável", runtime["python_executable"]],
        ["OS", f"{runtime['os']} {runtime['os_release']} ({runtime['machine']})"],
        ["os-release", json.dumps(runtime["os_release_info"], ensure_ascii=False, sort_keys=True)],
        ["git", runtime["git_version"] or "indisponível"],
        ["bash", str(runtime["bash_present"])],
        ["docker", json.dumps(runtime["docker"], sort_keys=True)],
        ["PyYAML", str(runtime["pyyaml_present"])],
    ])))

    svc_rows = [[
        s["name"], s["image"] or ("build" if s["build"] else "—"),
        ", ".join(s["profiles"]) or "—", ", ".join(s["ports"]) or "—",
        ", ".join(s["named_volumes"]) or "—", str(s["has_healthcheck"]),
    ] for s in services["compose_services"]]
    svc_body = "\n".join(filter(None, [
        _md_table(["Serviço", "Imagem", "Perfis", "Portas", "Volumes", "Healthcheck"], svc_rows) if svc_rows else "_Nenhum serviço no compose._",
        "",
        f"**Compose:** `{services['compose_file']}` · **Perfis:** {', '.join(services['compose_profiles']) or '—'} · "
        f"**Volumes nomeados:** {', '.join(services['named_volumes']) or '—'}",
        f"**Catálogo:** {json.dumps(services['catalog'], ensure_ascii=False, sort_keys=True)}",
        f"**systemd:** {', '.join(services['systemd_units']) or '—'}",
    ]))
    out.append(_render_section("Serviços", inv["services"], svc_body))

    out.append(_render_section("Hub", inv["hub"], _md_table(["Item", "Valor"], [
        ["Diretório", hub["hub_dir"]],
        ["index.html", str(hub["index_present"])],
        ["Links", str(len(hub["links"]))],
        ["Ícones referenciados", str(len(hub["icons"]))],
        ["Ícones no disco", str(len(hub["icons_on_disk"]))],
        ["Diretório de ícones", str(hub["icons_dir_present"])],
    ])))

    inst_rows = [[e["path"], str(e["present"]), str(e["executable"])] for e in installer["entry_points"]]
    out.append(_render_section("Installer", inv["installer"], "\n".join([
        _md_table(["Entry point", "Presente", "Executável"], inst_rows),
        "",
        "**Passos (install/):** " + (", ".join(f"`{s}`" for s in installer["install_steps"]) or "—"),
        "**Libs (install/lib/):** " + (", ".join(f"`{s}`" for s in installer["install_libs"]) or "—"),
    ])))

    branch_rows = [[b] for b in branches.get("branches", [])]
    out.append(_render_section("Branches", inv["branches"], "\n".join(filter(None, [
        _md_table(["Campo", "Valor"], [
            ["Branch atual", str(branches.get("current"))],
            ["Upstream", str(branches.get("upstream"))],
            ["Ahead", str(branches.get("ahead"))],
            ["Behind", str(branches.get("behind"))],
            ["Working tree sujo", str(branches.get("dirty"))],
            ["Remotes", ", ".join(branches.get("remotes", [])) or "—"],
        ]),
        "",
        "**Branches locais:**",
        _md_table(["Branch"], branch_rows) if branch_rows else "_nenhuma_",
        "",
        "**Branches remotas:** " + (", ".join(f"`{b}`" for b in branches.get("remote_branches", [])) or "—"),
        "",
        "**Working tree:**",
        "\n".join(f"- `{e}`" for e in branches.get("entries", [])) or "_limpo_",
    ]))))

    cfg_body = "\n".join([
        _md_table(["Item", "Valor"], [
            ["Diretório config/", str(config["config_dir_present"])],
            ["Arquivos em config/", str(config["config_files_count"])],
            [".env.example", str(config["env_example_present"])],
            [".env local presente", str(config["env_present"])],
            [".env versionado", str(config["env_tracked"])],
            [".env gitignored", str(config["env_gitignored"])],
            ["Modo do .env", str(config["env_file_mode"])],
            ["Segredos redigidos", str(config["secrets_redacted"])],
        ]),
        "",
        "**Chaves em .env.example:** " + (", ".join(config["env_example_keys"]) or "—"),
        "**Chaves em .env (somente nomes):** " + (", ".join(config["env_key_names"]) or "—"),
        "",
        "**Arquivos em config/:**",
        "\n".join(f"- `{f}`" for f in config["config_files"]) or "_nenhum_",
    ])
    out.append(_render_section("Configurações", inv["config"], cfg_body))

    out.append(_render_section("Dados", inv["data"], _md_table(["Item", "Valor"], [
        ["Volumes nomeados (compose)", ", ".join(data["named_volumes"]) or "—"],
        ["Diretórios de dados no repo", ", ".join(data["data_dirs"]) or "—"],
        ["Arquivos de banco no repo", ", ".join(data["data_files"]) or "—"],
        ["Repositório git (.git)", str(data["git_repository_present"])],
        ["Caminhos no host a preservar", ", ".join(data["host_data_paths_to_preserve"])],
    ])))

    out += [
        "## Checklist de preservação",
        "",
        "Ver também arquivo de checklist gerado. Itens `attention` exigem verificação humana antes de qualquer refactor.",
        "",
    ]
    icons = {"ok": "✅", "attention": "⚠️", "manual": "🔲", "unavailable": "❓"}
    for c in checklist:
        out.append(f"- {icons.get(c['status'], '🔲')} **{c['id']} [{c['area']}]** {c['description']} _(status: {c['status']})_")

    out += [
        "",
        "## Limitações",
        "",
        "- Inventário read-only no root informado; não inspeciona containers em execução nem host fora do root.",
        "- `docker` indisponível → runtime registra `available=false`; serviços ainda são lidos do compose.",
        "- `git` indisponível/not-a-repo → seção `branches` fica `unavailable`.",
        "- PyYAML ausente → seções YAML ficam `partial`/`unavailable`.",
        "- Caminhos de dados no host são listados para verificação manual; não são lidos.",
        "- Segredos nunca são lidos nem emitidos; somente presença e nomes de chaves.",
        "",
    ]
    return "\n".join(out)


def build_inventory(root: Path) -> dict:
    inv = {
        "schema_version": SCHEMA_VERSION,
        "story": STORY_REF,
        "epic": EPIC_REF,
        "root": ".",
        "read_only": True,
    }
    inv["repo"] = collect_repo(root)
    inv["runtime"] = collect_runtime(root)
    inv["services"] = collect_services(root)
    inv["hub"] = collect_hub(root)
    inv["installer"] = collect_installer(root)
    inv["branches"] = collect_branches(root)
    inv["config"] = collect_config(root)
    inv["data"] = collect_data(root)
    inv["checklist"] = build_checklist(inv)
    return inv


# --------------------------------------------------------------------------- CLI

def _write_output(path: str, content: str) -> None:
    out = Path(path).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(content, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Inventário baseline read-only da Dev Factory (S00.1/E00): relatório + checklist de preservação.",
    )
    parser.add_argument("--root", default=".", help="Raiz do repositório a inventariar (default: diretório atual).")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown", help="Formato da saída.")
    parser.add_argument("--output", help="Grava o relatório neste arquivo (default: stdout).")
    parser.add_argument("--checklist-output", help="Grava o checklist de preservação (Markdown) neste arquivo.")
    parser.add_argument("--timestamp", action="store_true", help="Inclui timestamp de geração (quebra determinismo).")
    args = parser.parse_args(argv)

    try:
        root = Path(args.root).expanduser().resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        print(f"Erro: root inválido '{args.root}': {exc}", file=sys.stderr)
        return 1
    if not root.is_dir():
        print(f"Erro: root não é um diretório: {args.root}", file=sys.stderr)
        return 1

    try:
        inv = build_inventory(root)
    except OSError as exc:
        print(f"Erro: falha ao inventariar '{root}': {exc}", file=sys.stderr)
        return 1

    generated_at = None
    if args.timestamp:
        from datetime import datetime, timezone
        generated_at = datetime.now(timezone.utc).isoformat(timespec="seconds")

    checklist_md = render_checklist_markdown(inv, inv["checklist"])
    if args.format == "json":
        report = json.dumps(
            {**inv, "generated_at": generated_at},
            ensure_ascii=False, indent=2, sort_keys=True,
        ) + "\n"
    else:
        report = render_report_markdown(inv, inv["checklist"], generated_at)

    if args.output:
        _write_output(args.output, report)
    else:
        sys.stdout.write(report)
    if args.checklist_output:
        _write_output(args.checklist_output, checklist_md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
