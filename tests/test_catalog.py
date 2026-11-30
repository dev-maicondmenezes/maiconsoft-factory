#!/usr/bin/env python3
"""Testes unitários para o catálogo de serviços e schema (Fase 2)."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.wizard.catalog import (
    load_catalog,
    load_schema,
    validate_catalog,
    get_resource_by_id,
    list_essential_resources,
    resolve_bundle,
)


class TestCatalog(unittest.TestCase):
    """Testes do catálogo central unificado e schema da Fase 2."""

    def setUp(self):
        self.catalog = load_catalog()
        self.schema = load_schema()

    def test_catalog_validation(self):
        """Valida que o catálogo atende ao JSON schema e estrutura esperada."""
        is_valid = validate_catalog(self.catalog, self.schema)
        self.assertTrue(is_valid)

    def test_essential_resources_locked(self):
        """Garante que os 5 essenciais obrigatórios estão presentes e marcados como essenciais."""
        essentials = list_essential_resources(self.catalog)
        expected = {"paperclip", "9router", "ollama", "caddy", "vaultwarden"}
        self.assertTrue(expected.issubset(set(essentials)))

    def test_get_resource_by_id(self):
        """Verifica busca de recurso por ID."""
        paperclip = get_resource_by_id(self.catalog, "paperclip")
        self.assertEqual(paperclip["name"], "Paperclip")
        self.assertEqual(paperclip["type"], "service")
        self.assertTrue(paperclip["essential"])
        self.assertIn("cost", paperclip)

    def test_resolve_bundle(self):
        """Valida expansão de bundles de serviços."""
        obs_resources = resolve_bundle(self.catalog, "observability")
        self.assertIn("prometheus", obs_resources)
        self.assertIn("grafana", obs_resources)
        self.assertIn("loki", obs_resources)

        # Teste com recurso único
        single = resolve_bundle(self.catalog, "caddy")
        self.assertEqual(single, ["caddy"])

    def test_classes_preselect(self):
        """Valida classes workstation e server no catálogo."""
        classes = self.catalog.get("classes", {})
        self.assertIn("workstation", classes)
        self.assertIn("server", classes)
        self.assertIn("paperclip", classes["workstation"]["preselect"])
        self.assertIn("bundle.observability", classes["server"]["preselect"])


if __name__ == "__main__":
    unittest.main()
