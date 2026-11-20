#!/usr/bin/env python3
"""Utilitário de sanitização de slugs e geração de bootstrap de branding da Factory."""

import argparse
import os
import re
import sys
import unicodedata
from pathlib import Path


def slugify(text: str, max_length: int = 31, default: str = "dev-factory") -> str:
    """Converte um nome arbitrário em um slug válido para Linux, DNS e Docker.

    Regras:
    - minúsculo;
    - espaços e underscores -> hífen;
    - remove acentos (NFKD -> ASCII ignore);
    - apenas [a-z0-9-];
    - sem hífen no início ou fim;
    - múltiplos hífens consecutivos colapsados em um único;
    - comprimento máximo de 31 caracteres (sem hífen residual ao final);
    - fallback para default se ficar vazio.
    """
    if not text:
        return default

    # Normalização unicode e remoção de acentos
    normalized = unicodedata.normalize("NFKD", str(text))
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii").lower()

    # Substituição de espaços, underscores e caracteres especiais por hífens
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text)
    slug = slug.strip("-")

    # Truncamento no limite máximo sem deixar hífen no final
    if len(slug) > max_length:
        slug = slug[:max_length].rstrip("-")

    return slug if slug else default


def generate_bootstrap_env(
    name: str = "Dev Factory",
    slug: str | None = None,
    admin_user: str = "admin",
    admin_email: str | None = None,
) -> dict[str, str]:
    """Gera o dicionário de variáveis de ambiente para /etc/factory-bootstrap.env."""
    factory_name = name.strip() if name and name.strip() else "Dev Factory"
    factory_slug = slug if slug else slugify(factory_name)
    factory_domain = f"{factory_slug}.local"
    factory_user = factory_slug
    factory_home = f"/home/{factory_user}"
    factory_dir = f"{factory_home}/factory"
    factory_config_dir = f"/etc/{factory_slug}"
    factory_api_key = f"{factory_slug}-local"
    factory_network = f"{factory_slug}-net"
    email = admin_email if admin_email else f"{admin_user}@{factory_domain}"

    return {
        "FACTORY_NAME": factory_name,
        "FACTORY_SLUG": factory_slug,
        "FACTORY_DOMAIN": factory_domain,
        "FACTORY_USER": factory_user,
        "FACTORY_HOME": factory_home,
        "FACTORY_DIR": factory_dir,
        "FACTORY_CONFIG_DIR": factory_config_dir,
        "FACTORY_API_KEY": factory_api_key,
        "FACTORY_NETWORK": factory_network,
        "FACTORY_ADMIN_USER": admin_user,
        "FACTORY_ADMIN_EMAIL": email,
    }


def format_bootstrap_env(env_vars: dict[str, str]) -> str:
    """Formata o dicionário de variáveis no formato exportável do shell."""
    lines = [f'{key}="{value}"' for key, value in env_vars.items()]
    return "\n".join(lines) + "\n"


def write_bootstrap_env(
    target_path: str | Path = "/etc/factory-bootstrap.env",
    name: str = "Dev Factory",
    slug: str | None = None,
    admin_user: str = "admin",
    admin_email: str | None = None,
) -> Path:
    """Grava as variáveis de bootstrap no arquivo com permissão 0600."""
    path = Path(target_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    env_vars = generate_bootstrap_env(
        name=name,
        slug=slug,
        admin_user=admin_user,
        admin_email=admin_email,
    )
    content = format_bootstrap_env(env_vars)
    path.write_text(content, encoding="utf-8")
    try:
        path.chmod(0o600)
    except PermissionError:
        pass
    return path


def main() -> int:
    parser = argparse.ArgumentParser(description="Sanitização de slugs e bootstrap de branding.")
    parser.add_argument("name", nargs="?", default="Dev Factory", help="Nome da factory para slugify")
    parser.add_argument("--slug", "-s", help="Slug explícito (opcional)")
    parser.add_argument("--env", action="store_true", help="Gera as variáveis de bootstrap completas")
    parser.add_argument("--save", metavar="PATH", help="Salva o arquivo de bootstrap no caminho especificado (modo 0600)")
    parser.add_argument("--admin-user", default="admin", help="Usuário administrador padrão")
    parser.add_argument("--admin-email", help="E-mail administrador padrão")

    args = parser.parse_args()

    if args.save:
        written_path = write_bootstrap_env(
            target_path=args.save,
            name=args.name,
            slug=args.slug,
            admin_user=args.admin_user,
            admin_email=args.admin_email,
        )
        print(f"Salvo em: {written_path}")
        return 0

    if args.env:
        env_vars = generate_bootstrap_env(
            name=args.name,
            slug=args.slug,
            admin_user=args.admin_user,
            admin_email=args.admin_email,
        )
        sys.stdout.write(format_bootstrap_env(env_vars))
        return 0

    print(slugify(args.name))
    return 0


if __name__ == "__main__":
    sys.exit(main())
