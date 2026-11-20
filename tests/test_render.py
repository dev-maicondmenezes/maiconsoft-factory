#!/usr/bin/env python3
"""Testes unitários para persistência e renderização de artefatos do wizard (Fase 5)."""

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.wizard.selection import save_selection, load_selection, save_hardware, load_hardware
from scripts.wizard.render import render_compose_override, render_caddyfile, render_all_artifacts
from scripts.wizard.catalog import load_catalog


class TestWizardRenderAndSelection(unittest.TestCase):
    """Testes de persistência e renderização da Fase 5."""

    def test_selection_persistence(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "selection.yaml"
            data = {"class": "workstation", "resources": ["paperclip", "9router", "ollama"]}
            save_selection(data, path)
            loaded = load_selection(path)
            self.assertEqual(loaded["class"], "workstation")
            self.assertIn("paperclip", loaded["resources"])

    def test_hardware_persistence(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "hardware.yaml"
            data = {"score": 2, "class": "workstation"}
            save_hardware(data, path)
            loaded = load_hardware(path)
            self.assertEqual(loaded["score"], 2)

    def test_render_compose_and_caddy(self):
        catalog = load_catalog()
        selected = ["paperclip", "9router", "caddy"]
        with tempfile.TemporaryDirectory() as tmpdir:
            out_dir = Path(tmpdir)
            compose_out = out_dir / "docker-compose.selected.yml"
            caddy_out = out_dir / "Caddyfile.selected"

            render_compose_override(selected, catalog, compose_out)
            render_caddyfile(selected, catalog, caddy_out)

            self.assertTrue(compose_out.is_file())
            self.assertTrue(caddy_out.is_file())

            compose_content = compose_out.read_text(encoding="utf-8")
            self.assertIn("paperclip", compose_content)
            self.assertIn("9router", compose_content)

            caddy_content = caddy_out.read_text(encoding="utf-8")
            self.assertIn("paperclip", caddy_content)


if __name__ == "__main__":
    unittest.main()
