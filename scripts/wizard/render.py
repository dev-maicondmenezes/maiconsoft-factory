#!/usr/bin/env python3
"""Gerador de artefatos derivados (Compose override, Caddyfile, hosts e atalhos) (Fase 5)."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from scripts.wizard.catalog import load_catalog, get_resource_by_id, resolve_bundle
from scripts.wizard.selection import load_selection

CONFIG_GEN_DIR = ROOT / "config" / "generated"


def render_compose_override(selected_resources: list, catalog: dict, output_path: Path = CONFIG_GEN_DIR / "docker-compose.selected.yml") -> Path:
    """Gera o arquivo docker-compose.selected.yml contendo apenas os serviços selecionados."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Mapeia serviços padrão do compose base que são essenciais ou selecionados
    services_block = {}
    
    # Serviços docker reais do catálogo
    for res_id in selected_resources:
        try:
            res = get_resource_by_id(catalog, res_id)
            if res.get("type") == "service":
                services_block[res_id] = {
                    "restart": "unless-stopped",
                    "networks": ["dev-factory-net"]
                }
                if res.get("port"):
                    services_block[res_id]["ports"] = [f"{res['port']}:{res['port']}"]
        except KeyError:
            continue

    compose_data = {
        "version": "3.8",
        "services": services_block,
        "networks": {
            "dev-factory-net": {
                "external": True,
                "name": "${FACTORY_NETWORK:-dev-factory-net}"
            }
        }
    }

    import yaml
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        yaml.safe_dump(compose_data, f, sort_keys=False)

    return output_path


def render_caddyfile(selected_resources: list, catalog: dict, output_path: Path = CONFIG_GEN_DIR / "Caddyfile.selected") -> Path:
    """Gera regras Caddy dinâmicas para os serviços selecionados."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Gerado automaticamente pelo Wizard da Dev Factory",
        "{$FACTORY_DOMAIN:-dev-factory.local} {",
        "    root * /usr/share/dev-factory/hub",
        "    file_server",
        "}"
    ]

    for res_id in selected_resources:
        try:
            res = get_resource_by_id(catalog, res_id)
            if res.get("hosts") and res.get("port"):
                subdomain = res["hosts"][0]
                lines.append(f"\n{subdomain}.{{\\$FACTORY_DOMAIN:-dev-factory.local}} {{")
                lines.append(f"    reverse_proxy 127.0.0.1:{res['port']}")
                lines.append("}")
        except KeyError:
            continue

    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return output_path


def render_all_artifacts(selection: dict = None) -> dict:
    """Executa a renderização de todos os artefatos derivados."""
    catalog = load_catalog()
    if selection is None:
        selection = load_selection()

    raw_resources = selection.get("resources", ["paperclip", "9router", "ollama", "caddy", "vaultwarden"])
    expanded = []
    for r in raw_resources:
        if r.startswith("bundle."):
            bundle_id = r.split(".", 1)[1]
            expanded.extend(resolve_bundle(catalog, bundle_id))
        else:
            expanded.append(r)
    expanded = list(set(expanded))

    compose_path = render_compose_override(expanded, catalog)
    caddy_path = render_caddyfile(expanded, catalog)

    return {
        "compose": compose_path,
        "caddy": caddy_path,
        "expanded_resources": expanded,
    }


if __name__ == "__main__":
    res = render_all_artifacts()
    print(f"Artefatos gerados com sucesso:\n  Compose: {res['compose']}\n  Caddy: {res['caddy']}")
