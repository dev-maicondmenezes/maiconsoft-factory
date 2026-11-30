#!/usr/bin/env python3
"""Gerenciamento de persistência da seleção do wizard (Fase 5)."""

import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    yaml = None

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

DEFAULT_SELECTION_PATH = Path("/etc/dev-factory/selection.yaml")
DEFAULT_HARDWARE_PATH = Path("/etc/dev-factory/hardware.yaml")


def save_yaml(data: dict, path: Path):
    """Salva dados em formato YAML com diretórios garantidos."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        yaml.safe_dump(data, f, allow_unicode=True, sort_keys=False)


def load_yaml(path: Path) -> dict:
    """Carrega dados de um arquivo YAML."""
    if not path.is_file():
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def save_selection(selection_data: dict, path: Path = DEFAULT_SELECTION_PATH):
    """Persiste a seleção de recursos do usuário."""
    save_yaml(selection_data, path)


def load_selection(path: Path = DEFAULT_SELECTION_PATH) -> dict:
    """Carrega a seleção persistida."""
    return load_yaml(path)


def save_hardware(hardware_data: dict, path: Path = DEFAULT_HARDWARE_PATH):
    """Persiste o relatório de hardware e score."""
    save_yaml(hardware_data, path)


def load_hardware(path: Path = DEFAULT_HARDWARE_PATH) -> dict:
    """Carrega o relatório de hardware persistido."""
    return load_yaml(path)
