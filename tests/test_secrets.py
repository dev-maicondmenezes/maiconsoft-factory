#!/usr/bin/env python3
"""Testes unitários para o bootstrap de segredos e Vaultwarden (Fase 4)."""

import os
import sys
import stat
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import importlib.util
spec = importlib.util.spec_from_file_location("secrets_bootstrap", ROOT / "scripts" / "secrets-bootstrap.py")
secrets_bootstrap = importlib.util.module_from_spec(spec)
sys.modules["secrets_bootstrap"] = secrets_bootstrap
spec.loader.exec_module(secrets_bootstrap)
bootstrap_secrets = secrets_bootstrap.bootstrap_secrets
generate_strong_password = secrets_bootstrap.generate_strong_password
load_vault_items = secrets_bootstrap.load_vault_items


class TestSecretsBootstrap(unittest.TestCase):
    """Testes de geração de senhas e bootstrap de segredos."""

    def test_generate_strong_password_length_and_randomness(self):
        pwd1 = generate_strong_password(32)
        pwd2 = generate_strong_password(32)
        self.assertEqual(len(pwd1), 32)
        self.assertEqual(len(pwd2), 32)
        self.assertNotEqual(pwd1, pwd2)

    def test_load_vault_items(self):
        items_cfg = load_vault_items()
        self.assertIn("items", items_cfg)
        self.assertGreater(len(items_cfg["items"]), 0)

    def test_bootstrap_secrets_generation_and_permissions(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            env_file = Path(tmpdir) / "factory.env"
            secrets = bootstrap_secrets(test_mode=True, output_env=env_file)

            self.assertTrue(env_file.is_file())
            # Verifica permissão 0600
            file_mode = stat.S_IMODE(env_file.stat().st_mode)
            self.assertEqual(file_mode, 0o600)

            self.assertIn("9ROUTER_API_KEY", secrets)
            self.assertIn("PAPERCLIP_TOKEN", secrets)
            self.assertIn("GRAFANA_ADMIN_PASSWORD", secrets)
            
            content = env_file.read_text(encoding="utf-8")
            self.assertIn("export 9ROUTER_API_KEY=", content)


if __name__ == "__main__":
    unittest.main()
