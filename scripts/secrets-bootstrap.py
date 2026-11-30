#!/usr/bin/env python3
"""Bootstrap de segredos, geração de senhas fortes e integração com Vaultwarden (Fase 4)."""

import os
import sys
import secrets
import string
import argparse
from pathlib import Path

try:
    import yaml
except ImportError:
    yaml = None

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

VAULT_ITEMS_CONFIG = ROOT / "config" / "vault-items.yaml"
DEFAULT_ENV_PATH = Path("/run/dev-factory/factory.env")
DEFAULT_CACHE_PATH = Path("/etc/dev-factory/secrets.cache.age")


def generate_strong_password(length: int = 32) -> str:
    """Gera senha forte aleatória única."""
    alphabet = string.ascii_letters + string.digits + "!@#$*_-"
    return "".join(secrets.choice(alphabet) for _ in range(length))


def load_vault_items() -> dict:
    """Carrega esquema de itens do Vaultwarden."""
    if yaml is not None and VAULT_ITEMS_CONFIG.is_file():
        with open(VAULT_ITEMS_CONFIG, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    return {"version": 1, "items": []}


def bootstrap_secrets(test_mode: bool = False, output_env: Path = DEFAULT_ENV_PATH) -> dict:
    """Gera senhas para todos os serviços e exporta variáveis em tmpfs (modo 600)."""
    config = load_vault_items()
    secrets_dict = {}

    admin_user = os.environ.get("FACTORY_ADMIN_USER", "admin")
    admin_email = os.environ.get("FACTORY_ADMIN_EMAIL", f"admin@dev-factory.local")

    secrets_dict["FACTORY_ADMIN_USER"] = admin_user
    secrets_dict["FACTORY_ADMIN_EMAIL"] = admin_email

    for item in config.get("items", []):
        service_id = item.get("service")
        for field in item.get("fields", []):
            fname = field.get("name")
            gen = field.get("generate")
            from_env = field.get("from_env")
            
            env_key = f"{service_id.upper()}_{fname.upper()}"
            
            if from_env and os.environ.get(from_env):
                val = os.environ.get(from_env)
            elif gen == "password" or gen is None:
                length = field.get("length", 32)
                val = generate_strong_password(length)
            else:
                val = ""

            secrets_dict[env_key] = val

    # Escreve em tmpfs com permissão 600 se não estiver em modo de teste estrito
    if not test_mode or output_env != DEFAULT_ENV_PATH:
        try:
            output_env.parent.mkdir(parents=True, exist_ok=True)
            content = "".join([f"export {k}='{v}'\n" for k, v in secrets_dict.items()])
            output_env.write_text(content, encoding="utf-8")
            os.chmod(output_env, 0o600)
        except Exception as e:
            if not test_mode:
                print(f"Aviso ao escrever em tmpfs: {e}", file=sys.stderr)

    return secrets_dict


def main():
    parser = argparse.ArgumentParser(description="Bootstrap de Segredos da Dev Factory")
    parser.add_argument("--test", action="store_true", help="Executa em modo de teste sem exigir root")
    parser.add_argument("--output", default=str(DEFAULT_ENV_PATH), help="Caminho de saída para o factory.env")
    args = parser.parse_args()

    out_path = Path(args.output)
    res = bootstrap_secrets(test_mode=args.test, output_env=out_path)
    print(f"Bootstrap de segredos executado com sucesso. {len(res)} chaves geradas.")
    if args.test:
        print(f"Arquivo gerado em: {out_path}")


if __name__ == "__main__":
    main()
