#!/usr/bin/env python3
"""Testes de validação da ausência de branding antigo e conformidade da Fase 0."""

import os
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEGACY_BRAND = ("maicon" + "soft").lower()


class TestBranding(unittest.TestCase):
    """Garante que a antiga marca foi completamente removida do repositório."""

    def test_no_legacy_brand_in_repository(self):
        """Varre todos os arquivos do repo garantindo zero ocorrências da marca antiga."""
        offenders = []
        for path in ROOT.rglob("*"):
            if not path.is_file():
                continue
            # Ignora diretório .git e caches
            parts = path.parts
            if ".git" in parts or "__pycache__" in parts:
                continue

            try:
                content = path.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue

            if LEGACY_BRAND in content.lower():
                offenders.append(str(path.relative_to(ROOT)))

        self.assertEqual(
            offenders,
            [],
            f"Arquivos contendo referência antiga: {offenders}",
        )

    def test_deprecated_assets_removed(self):
        """Valida que pastas e arquivos descontinuados foram removidos."""
        self.assertFalse((ROOT / "assets/wallpapers").exists(), "assets/wallpapers não deve existir")
        self.assertFalse((ROOT / "install/08-wallpaper.sh").exists(), "install/08-wallpaper.sh não deve existir")
        self.assertFalse((ROOT / "scripts/setup-gnome-folders.sh").exists(), "scripts/setup-gnome-folders.sh não deve existir")

    def test_relatorio_moved_to_docs(self):
        """Valida que o relatório foi movido para docs/."""
        self.assertFalse((ROOT / "RELATORIO-ENXUGAMENTO-FACTORY.md").exists(), "Relatório antigo na raiz não deve existir")
        self.assertTrue((ROOT / "docs/RELATORIO-ENXUGAMENTO.md").is_file(), "docs/RELATORIO-ENXUGAMENTO.md deve existir")

    def test_gitignore_updated(self):
        """Valida que o .gitignore contém os artefatos e segredos protegidos."""
        content = (ROOT / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("config/generated/", content)
        self.assertIn("*.age", content)
        self.assertIn("*.token", content)
        self.assertIn("secrets.cache.age", content)
        self.assertIn("factory.env", content)

    def test_new_branding_applied(self):
        """Valida aplicação de Dev Factory / dev-factory nos arquivos principais."""
        compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
        self.assertIn("dev-factory-net", compose)
        self.assertIn("Dev Factory", compose)

        caddy = (ROOT / "config/caddy/Caddyfile").read_text(encoding="utf-8")
        self.assertIn("dev-factory.local", caddy)
        self.assertIn("admin@dev-factory.local", caddy)

        hub = (ROOT / "assets/hub/index.html").read_text(encoding="utf-8")
        self.assertIn("Dev Factory", hub)
        self.assertIn("dev-factory.local", hub)

        team = (ROOT / "config/paperclip/team.json").read_text(encoding="utf-8")
        self.assertIn('"name": "Dev Factory"', team)

        ui = (ROOT / "install/lib/ui.sh").read_text(encoding="utf-8")
        self.assertNotIn("©", ui)
        self.assertIn("Dev Factory", ui)


if __name__ == "__main__":
    unittest.main()
