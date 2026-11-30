#!/usr/bin/env python3
"""Carregador e validador do catálogo unificado de serviços da Dev Factory (Fase 2)."""

import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    print("Erro: PyYAML não está instalado. Instale com 'pip install PyYAML'.", file=sys.stderr)
    sys.exit(1)

try:
    import jsonschema
except ImportError:
    jsonschema = None

ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_CATALOG = ROOT / "config" / "services.yaml"
DEFAULT_SCHEMA = ROOT / "config" / "schema" / "services.schema.json"


def load_catalog(catalog_path: Path = DEFAULT_CATALOG) -> dict:
    """Carrega o arquivo YAML do catálogo de serviços."""
    if not catalog_path.is_file():
        raise FileNotFoundError(f"Catálogo não encontrado em {catalog_path}")
    with open(catalog_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if not isinstance(data, dict):
        raise ValueError("O catálogo deve ser um dicionário YAML válido.")
    return data


def load_schema(schema_path: Path = DEFAULT_SCHEMA) -> dict:
    """Carrega o schema JSON do catálogo."""
    import json
    if not schema_path.is_file():
        raise FileNotFoundError(f"Schema não encontrado em {schema_path}")
    with open(schema_path, "r", encoding="utf-8") as f:
        return json.load(f)


def validate_catalog(catalog_data: dict, schema_data: dict = None) -> bool:
    """Valida o catálogo contra o JSON Schema se jsonschema estiver disponível."""
    if jsonschema is None:
        # Validação básica estrutural
        required_keys = {"version", "classes", "bundles", "resources"}
        if not all(k in catalog_data for k in required_keys):
            raise ValueError(f"Catálogo faltando chaves obrigatórias: {required_keys - catalog_data.keys()}")
        return True

    if schema_data is None:
        schema_data = load_schema()

    jsonschema.validate(instance=catalog_data, schema=schema_data)
    return True


def get_resource_by_id(catalog: dict, resource_id: str) -> dict:
    """Busca um recurso (serviço, host, modelo ou desktop) pelo ID."""
    for resource in catalog.get("resources", []):
        if resource.get("id") == resource_id:
            return resource
    raise KeyError(f"Recurso '{resource_id}' não encontrado no catálogo.")


def list_essential_resources(catalog: dict) -> list:
    """Retorna a lista de IDs de recursos essenciais bloqueados."""
    return [r["id"] for r in catalog.get("resources", []) if r.get("essential", False)]


def resolve_bundle(catalog: dict, bundle_id: str) -> list:
    """Resolve os IDs de recursos pertencentes a um bundle ou recurso direto."""
    # Se for um bundle explícito
    for bundle in catalog.get("bundles", []):
        if bundle.get("id") == bundle_id:
            return bundle.get("resources", [])
    
    # Se for um recurso unitário válido
    for resource in catalog.get("resources", []):
        if resource.get("id") == bundle_id:
            return [bundle_id]

    raise KeyError(f"Bundle ou recurso '{bundle_id}' não encontrado no catálogo.")


def main():
    """Função principal CLI para validação do catálogo."""
    try:
        catalog = load_catalog()
        validate_catalog(catalog)
        essentials = list_essential_resources(catalog)
        print(f"Catálogo carregado e validado com sucesso ({len(catalog.get('resources', []))} recursos, {len(catalog.get('bundles', []))} bundles).")
        print(f"Essenciais bloqueados: {essentials}")
        sys.exit(0)
    except Exception as e:
        print(f"Erro na validação do catálogo: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
