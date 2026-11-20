#!/usr/bin/env python3
"""Testes de validação de branding, Fase 0 e Fase 1 (Bootstrap & Logo ASCII)."""

import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.branding.ascii_logo import GLYPHS, apply_vertical_gradient, render_ascii_logo
from scripts.branding.slugify import (
    format_bootstrap_env,
    generate_bootstrap_env,
    slugify,
    write_bootstrap_env,
)

LEGACY_BRAND = ("maicon" + "soft").lower()


class TestBrandingLegacy(unittest.TestCase):
    """Garante que a antiga marca e assets descontinuados não existem no repo."""

    def test_no_legacy_brand_in_repository(self):
        """Varre todos os arquivos do repo garantindo zero ocorrências da marca antiga."""
        offenders = []
        for path in ROOT.rglob("*"):
            if not path.is_file():
                continue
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


class TestSlugify(unittest.TestCase):
    """Testes de sanitização de slugs para nomes de factories."""

    def test_slugify_normal(self):
        self.assertEqual(slugify("Dev Factory"), "dev-factory")
        self.assertEqual(slugify("Factory One"), "factory-one")

    def test_slugify_accents(self):
        self.assertEqual(slugify("Fábrica de IA & Automação"), "fabrica-de-ia-automacao")
        self.assertEqual(slugify("Ação e Reação"), "acao-e-reacao")
        self.assertEqual(slugify("Estúdio Ágil"), "estudio-agil")

    def test_slugify_special_chars_and_underscores(self):
        self.assertEqual(slugify("My_Custom__Factory!"), "my-custom-factory")
        self.assertEqual(slugify("Alpha / Beta : Gamma #42"), "alpha-beta-gamma-42")

    def test_slugify_leading_and_trailing_hyphens(self):
        self.assertEqual(slugify("---test-factory---"), "test-factory")
        self.assertEqual(slugify("___underscores___"), "underscores")

    def test_slugify_max_length(self):
        long_name = "minha-super-fabrica-de-software-com-inteligencia-artificial"
        result = slugify(long_name, max_length=31)
        self.assertLessEqual(len(result), 31)
        self.assertFalse(result.endswith("-"), f"Slug não deve terminar com hífen: {result}")
        self.assertFalse(result.startswith("-"), f"Slug não deve começar com hífen: {result}")

    def test_slugify_empty_or_invalid_fallback(self):
        self.assertEqual(slugify(""), "dev-factory")
        self.assertEqual(slugify(None), "dev-factory")
        self.assertEqual(slugify("!@#$%^&*()"), "dev-factory")
        self.assertEqual(slugify("   "), "dev-factory")


class TestBootstrapEnv(unittest.TestCase):
    """Testes de geração do arquivo /etc/factory-bootstrap.env."""

    def test_generate_bootstrap_env_normal(self):
        env = generate_bootstrap_env(name="Dev Factory")
        self.assertEqual(env["FACTORY_NAME"], "Dev Factory")
        self.assertEqual(env["FACTORY_SLUG"], "dev-factory")
        self.assertEqual(env["FACTORY_DOMAIN"], "dev-factory.local")
        self.assertEqual(env["FACTORY_USER"], "dev-factory")
        self.assertEqual(env["FACTORY_HOME"], "/home/dev-factory")
        self.assertEqual(env["FACTORY_DIR"], "/home/dev-factory/factory")
        self.assertEqual(env["FACTORY_CONFIG_DIR"], "/etc/dev-factory")
        self.assertEqual(env["FACTORY_API_KEY"], "dev-factory-local")
        self.assertEqual(env["FACTORY_NETWORK"], "dev-factory-net")
        self.assertEqual(env["FACTORY_ADMIN_USER"], "admin")
        self.assertEqual(env["FACTORY_ADMIN_EMAIL"], "admin@dev-factory.local")

    def test_generate_bootstrap_env_with_accents(self):
        env = generate_bootstrap_env(name="Fábrica de Robôs")
        self.assertEqual(env["FACTORY_NAME"], "Fábrica de Robôs")
        self.assertEqual(env["FACTORY_SLUG"], "fabrica-de-robos")
        self.assertEqual(env["FACTORY_DOMAIN"], "fabrica-de-robos.local")
        self.assertEqual(env["FACTORY_USER"], "fabrica-de-robos")
        self.assertEqual(env["FACTORY_ADMIN_EMAIL"], "admin@fabrica-de-robos.local")

    def test_generate_bootstrap_env_custom_admin(self):
        env = generate_bootstrap_env(
            name="ACME Corp",
            admin_user="superadmin",
            admin_email="lead@acme.io",
        )
        self.assertEqual(env["FACTORY_SLUG"], "acme-corp")
        self.assertEqual(env["FACTORY_ADMIN_USER"], "superadmin")
        self.assertEqual(env["FACTORY_ADMIN_EMAIL"], "lead@acme.io")

    def test_generate_bootstrap_env_non_interactive_defaults(self):
        env = generate_bootstrap_env(name="")
        self.assertEqual(env["FACTORY_NAME"], "Dev Factory")
        self.assertEqual(env["FACTORY_SLUG"], "dev-factory")

    def test_write_bootstrap_env_permissions_and_format(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            target = Path(tmpdir) / "factory-bootstrap.env"
            written = write_bootstrap_env(target_path=target, name="Minha Factory")

            self.assertTrue(written.is_file())
            # Verifica permissão 0600
            file_mode = stat.S_IMODE(written.stat().st_mode)
            self.assertEqual(file_mode, 0o600)

            content = written.read_text(encoding="utf-8")
            self.assertIn('FACTORY_NAME="Minha Factory"', content)
            self.assertIn('FACTORY_SLUG="minha-factory"', content)
            self.assertIn('FACTORY_DOMAIN="minha-factory.local"', content)
            self.assertIn('FACTORY_USER="minha-factory"', content)
            self.assertIn('FACTORY_ADMIN_EMAIL="admin@minha-factory.local"', content)


class TestAsciiLogo(unittest.TestCase):
    """Testes de renderização de arte ASCII e degradê."""

    def test_render_ascii_logo_gradient(self):
        rendered = render_ascii_logo("DEV-FACTORY", gradient=True)
        self.assertIn("\033[38;2;", rendered, "Deveria conter sequências de cores ANSI")
        lines = rendered.splitlines()
        self.assertEqual(len(lines), 6, f"Deveria ter exatamente 6 linhas, tem {len(lines)}")
        self.assertNotIn("©", rendered)

    def test_render_ascii_logo_plain(self):
        rendered = render_ascii_logo("DEV-FACTORY", gradient=False)
        self.assertNotIn("\033[", rendered, "Não deveria conter sequências de escape ANSI")
        lines = rendered.splitlines()
        self.assertEqual(len(lines), 6)
        self.assertNotIn("©", rendered)

    def test_render_normalizes_accents(self):
        rendered = render_ascii_logo("FÁBRICA", gradient=False)
        self.assertNotIn("©", rendered)
        lines = rendered.splitlines()
        self.assertEqual(len(lines), 6)

    def test_render_fallback_unsupported_chars(self):
        # Emojis e caracteres que não existem na fonte devem acionar o fallback sem lançar exceção
        rendered = render_ascii_logo("🤖 AI Factory 🚀", gradient=False)
        self.assertIn("AI FACTORY", rendered)
        self.assertNotIn("©", rendered)

    def test_no_copyright_in_install_sh(self):
        install_sh = (ROOT / "install.sh").read_text(encoding="utf-8")
        self.assertNotIn("©", install_sh, "install.sh não deve conter ©")


class TestBrandingIntegration(unittest.TestCase):
    """Testes de integração entre componentes de branding da Fase 1."""

    def test_install_sh_contains_bootstrap_logic(self):
        install_sh = (ROOT / "install.sh").read_text(encoding="utf-8")
        self.assertIn("slugify_bootstrap", install_sh)
        self.assertIn("factory-bootstrap.env", install_sh)
        self.assertIn("chmod 0600", install_sh)

    def test_common_sh_loads_bootstrap_env(self):
        common_sh = (ROOT / "install/lib/common.sh").read_text(encoding="utf-8")
        self.assertIn("factory-bootstrap.env", common_sh)
        self.assertIn("FACTORY_NAME", common_sh)
        self.assertIn("FACTORY_SLUG", common_sh)

    def test_boot_steps_includes_01_5_wizard(self):
        boot_sh = (ROOT / "boot.sh").read_text(encoding="utf-8")
        self.assertIn("01.5-wizard.sh", boot_sh)

    def test_wizard_script_executable(self):
        wizard_sh = ROOT / "install/01.5-wizard.sh"
        self.assertTrue(wizard_sh.is_file())
        self.assertTrue(os.access(wizard_sh, os.X_OK))

    def test_branding_scripts_executable(self):
        slugify_script = ROOT / "scripts/branding/slugify.py"
        ascii_script = ROOT / "scripts/branding/ascii_logo.py"
        self.assertTrue(slugify_script.is_file())
        self.assertTrue(os.access(slugify_script, os.X_OK))
        self.assertTrue(ascii_script.is_file())
        self.assertTrue(os.access(ascii_script, os.X_OK))


if __name__ == "__main__":
    unittest.main()
