#!/usr/bin/env python3
"""Testes unitários para o fluxo external-first e reconciliação do Paperclip (Fase 6)."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.wizard.catalog import load_catalog, get_resource_by_id


class TestPaperclipExternalFirst(unittest.TestCase):
    """Testes de external-first e integração com catálogo para Paperclip."""

    def test_paperclip_dependencies_external_first(self):
        catalog = load_catalog()
        paperclip = get_resource_by_id(catalog, "paperclip")
        self.assertEqual(paperclip["type"], "service")
        self.assertIn("9router", paperclip["depends_on"])

    def test_9router_gateway_exists(self):
        catalog = load_catalog()
        router = get_resource_by_id(catalog, "9router")
        self.assertEqual(router["port"], 20128)
        self.assertEqual(router["type"], "service")


if __name__ == "__main__":
    unittest.main()
