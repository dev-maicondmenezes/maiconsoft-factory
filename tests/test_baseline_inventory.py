#!/usr/bin/env python3
"""Testes do inventário baseline read-only (S00.1/E00): happy path, falha e limites."""

import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

SCRIPT = ROOT / "scripts" / "baseline-inventory.py"
spec = importlib.util.spec_from_file_location("baseline_inventory", SCRIPT)
baseline_inventory = importlib.util.module_from_spec(spec)
sys.modules["baseline_inventory"] = baseline_inventory
spec.loader.exec_module(baseline_inventory)

HAS_GIT = shutil.which("git") is not None

SECRET_VALUE = "super-secret-value-12345"


def make_fixture(root: Path, git: bool = True) -> Path:
    """Cria um repo factory mínimo em diretório temporário."""
    root.mkdir(parents=True, exist_ok=True)
    (root / "install").mkdir(exist_ok=True)
    (root / "install" / "lib").mkdir(exist_ok=True)
    (root / "config").mkdir(exist_ok=True)
    (root / "assets" / "hub" / "icons").mkdir(parents=True, exist_ok=True)
    (root / "systemd").mkdir(exist_ok=True)
    (root / "docs").mkdir(exist_ok=True)

    (root / "install.sh").write_text("#!/usr/bin/env bash\necho install\n", encoding="utf-8")
    (root / "boot.sh").write_text("#!/usr/bin/env bash\necho boot\n", encoding="utf-8")
    (root / "configure.sh").write_text("#!/usr/bin/env bash\necho configure\n", encoding="utf-8")
    for p in (root / "install.sh", root / "boot.sh", root / "configure.sh"):
        p.chmod(0o755)
    (root / "install" / "01-base.sh").write_text("#!/usr/bin/env bash\n", encoding="utf-8")
    (root / "install" / "02-user.sh").write_text("#!/usr/bin/env bash\n", encoding="utf-8")
    (root / "install" / "lib" / "common.sh").write_text("# lib\n", encoding="utf-8")

    (root / "docker-compose.yml").write_text(
        """\
services:
  paperclip:
    image: ghcr.io/paperclipai/paperclip:latest
    ports:
      - "127.0.0.1:3100:3100"
    volumes:
      - paperclip-data:/app/data
    profiles: [core]
    environment:
      PAPERCLIP_TOKEN: should-not-leak
    healthcheck:
      test: ["CMD", "true"]
  caddy:
    image: caddy:2-alpine
    profiles: [core]
volumes:
  paperclip-data:
""",
        encoding="utf-8",
    )
    (root / "config" / "services.yaml").write_text(
        """\
version: 1
classes:
  workstation:
    label: Workstation
    preselect: [paperclip]
bundles: []
resources:
  - id: paperclip
    name: Paperclip
    type: service
    essential: true
""",
        encoding="utf-8",
    )
    (root / "assets" / "hub" / "index.html").write_text(
        '<html><a href="http://hub.dev-factory.local">hub</a><img src="icons/paperclip.ico"></html>',
        encoding="utf-8",
    )
    (root / "assets" / "hub" / "icons" / "paperclip.ico").write_text("x", encoding="utf-8")
    (root / "systemd" / "dev-factory-secrets.service").write_text("[Unit]\n", encoding="utf-8")
    (root / ".env.example").write_text("PAPERCLIP_TOKEN=troque-este-valor\nFACTORY_SLUG=x\n", encoding="utf-8")
    (root / ".gitignore").write_text(".env\n__pycache__/\n", encoding="utf-8")
    (root / "README.md").write_text("# fixture\n", encoding="utf-8")

    if git:
        _git(root, "init", "-q", "-b", "main")
        _git(root, "config", "user.email", "t@example.com")
        _git(root, "config", "user.name", "tester")
        _git(root, "add", "-A")
        _git(root, "commit", "-qm", "init")
    return root


def _git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=False)


def tree_snapshot(root: Path) -> dict[str, str]:
    snap = {}
    for p in sorted(root.rglob("*")):
        if ".git" in p.parts or "__pycache__" in p.parts:
            continue
        rel = p.relative_to(root).as_posix()
        snap[rel] = p.read_text(encoding="utf-8", errors="replace") if p.is_file() else "<dir>"
    return snap


class TestHappyPath(unittest.TestCase):
    """Caminho funcional demonstrável e integrado."""

    def test_full_inventory_sections_present(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_fixture(Path(tmp) / "repo")
            inv = baseline_inventory.build_inventory(root)

            for section in baseline_inventory.SECTIONS:
                self.assertIn(section, inv, f"seção {section} ausente")
                self.assertIn(inv[section]["status"], ("ok", "partial", "unavailable"))
                self.assertIsInstance(inv[section]["errors"], list)

            self.assertTrue(inv["repo"]["data"]["is_git_repo"])
            self.assertGreater(inv["repo"]["data"]["tracked_files_count"], 0)
            self.assertEqual(inv["services"]["data"]["compose_services_count"], 2)
            names = {s["name"] for s in inv["services"]["data"]["compose_services"]}
            self.assertEqual(names, {"paperclip", "caddy"})
            self.assertIn("paperclip-data", inv["services"]["data"]["named_volumes"])
            self.assertIn("paperclip-data", inv["data"]["data"]["named_volumes"])
            self.assertEqual(inv["services"]["data"]["catalog"]["resources_count"], 1)
            self.assertIn("paperclip", inv["services"]["data"]["catalog"]["essential"])
            self.assertIn("dev-factory-secrets.service", inv["services"]["data"]["systemd_units"])
            self.assertTrue(inv["hub"]["data"]["index_present"])
            self.assertIn("hub.dev-factory.local", inv["hub"]["data"]["links"])
            self.assertIn("paperclip.ico", inv["hub"]["data"]["icons"])
            self.assertEqual(inv["installer"]["data"]["entry_points"][0]["path"], "install.sh")
            self.assertTrue(all(e["executable"] for e in inv["installer"]["data"]["entry_points"]))
            self.assertIn("01-base.sh", inv["installer"]["data"]["install_steps"])
            self.assertIn("common.sh", inv["installer"]["data"]["install_libs"])
            self.assertEqual(inv["branches"]["data"]["current"], "main")
            self.assertFalse(inv["branches"]["data"]["dirty"])
            self.assertIn("PAPERCLIP_TOKEN", inv["config"]["data"]["env_example_keys"])
            self.assertTrue(inv["data"]["data"]["git_repository_present"])

    def test_checklist_generated(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_fixture(Path(tmp) / "repo")
            inv = baseline_inventory.build_inventory(root)
            checklist = inv["checklist"]
            self.assertGreaterEqual(len(checklist), 15)
            ids = [c["id"] for c in checklist]
            self.assertEqual(len(ids), len(set(ids)))
            for c in checklist:
                self.assertIn(c["status"], ("ok", "attention", "manual", "unavailable"))
                self.assertTrue(c["description"])
            md = baseline_inventory.render_checklist_markdown(inv, checklist)
            self.assertIn("Checklist de preservação", md)
            self.assertIn("rollback", md.lower())

    def test_markdown_report_rendered(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_fixture(Path(tmp) / "repo")
            inv = baseline_inventory.build_inventory(root)
            md = baseline_inventory.render_report_markdown(inv, inv["checklist"], None)
            self.assertIn("Relatório de baseline", md)
            for title in ("Repo", "Runtime", "Serviços", "Hub", "Installer", "Branches", "Configurações", "Dados",
                          "Checklist de preservação", "Limitações"):
                self.assertIn(title, md)
            self.assertNotIn(str(root), md, "caminho absoluto do repo não deve aparecer na saída")

    def test_cli_stdout_and_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_fixture(Path(tmp) / "repo")
            out = Path(tmp) / "report.md"
            checklist_out = Path(tmp) / "checklist.md"
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = baseline_inventory.main([
                    "--root", str(root), "--format", "markdown",
                    "--output", str(out), "--checklist-output", str(checklist_out),
                ])
            self.assertEqual(rc, 0)
            self.assertTrue(out.is_file())
            self.assertTrue(checklist_out.is_file())
            self.assertIn("Relatório de baseline", out.read_text(encoding="utf-8"))
            self.assertIn("Checklist de preservação", checklist_out.read_text(encoding="utf-8"))

    def test_cli_json_format(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_fixture(Path(tmp) / "repo")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = baseline_inventory.main(["--root", str(root), "--format", "json"])
            self.assertEqual(rc, 0)
            payload = json.loads(buf.getvalue())
            self.assertEqual(payload["schema_version"], baseline_inventory.SCHEMA_VERSION)
            self.assertEqual(payload["story"], "S00.1")
            self.assertTrue(payload["read_only"])
            self.assertIn("checklist", payload)

    def test_cli_subprocess_end_to_end(self):
        """Caminho integrado real via subprocess."""
        with tempfile.TemporaryDirectory() as tmp:
            root = make_fixture(Path(tmp) / "repo")
            proc = subprocess.run(
                [sys.executable, str(SCRIPT), "--root", str(root), "--format", "json"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            payload = json.loads(proc.stdout)
            self.assertEqual(payload["services"]["data"]["compose_services_count"], 2)


class TestIdempotencyAndSafety(unittest.TestCase):
    """Idempotência, read-only e ausência de segredos."""

    def test_deterministic_output_and_no_mutation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_fixture(Path(tmp) / "repo")
            before = tree_snapshot(root)

            buf1, buf2 = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(buf1):
                baseline_inventory.main(["--root", str(root), "--format", "json"])
            with contextlib.redirect_stdout(buf2):
                baseline_inventory.main(["--root", str(root), "--format", "json"])

            self.assertEqual(buf1.getvalue(), buf2.getvalue(), "saída deve ser determinística (sem timestamp por padrão)")
            self.assertEqual(tree_snapshot(root), before, "inventário não pode alterar nada no repo")

    def test_no_plaintext_secrets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_fixture(Path(tmp) / "repo")
            # .env local com segredo real; NÃO versionado
            (root / ".env").write_text(
                f"PAPERCLIP_TOKEN={SECRET_VALUE}\nPOSTGRES_PASSWORD={SECRET_VALUE}\nFACTORY_API_KEY=xyz\n",
                encoding="utf-8",
            )
            (root / ".env").chmod(0o600)

            for fmt in ("markdown", "json"):
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    rc = baseline_inventory.main(["--root", str(root), "--format", fmt])
                self.assertEqual(rc, 0)
                output = buf.getvalue()
                self.assertNotIn(SECRET_VALUE, output, "valor de segredo vazou na saída")
                self.assertNotIn("should-not-leak", output, "environment do compose vazou na saída")
                self.assertNotIn("xyz", output, "valor de FACTORY_API_KEY vazou na saída")

            inv = baseline_inventory.build_inventory(root)
            cfg = inv["config"]["data"]
            self.assertTrue(cfg["env_present"])
            self.assertFalse(cfg["env_tracked"])
            self.assertEqual(cfg["env_file_mode"], "0o600")
            self.assertIn("PAPERCLIP_TOKEN", cfg["env_key_names"], "nomes de chaves permitidos")
            self.assertNotIn(SECRET_VALUE, json.dumps(inv))

            checklist_md = baseline_inventory.render_checklist_markdown(inv, inv["checklist"])
            report_md = baseline_inventory.render_report_markdown(inv, inv["checklist"], None)
            self.assertNotIn(SECRET_VALUE, checklist_md + report_md)

    def test_compose_environment_never_emitted(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_fixture(Path(tmp) / "repo")
            inv = baseline_inventory.build_inventory(root)
            svc = inv["services"]["data"]["compose_services"][0]
            self.assertNotIn("environment", svc)
            self.assertNotIn("should-not-leak", json.dumps(inv))


class TestFailureModes(unittest.TestCase):
    """Falha: root inválido, git ausente, compose inválido, ferramentas indisponíveis."""

    def test_missing_root_returns_error(self):
        rc = baseline_inventory.main(["--root", "/nonexistent/path/xyz", "--format", "markdown"])
        self.assertNotEqual(rc, 0)

    def test_root_is_file_returns_error(self):
        with tempfile.NamedTemporaryFile() as f:
            rc = baseline_inventory.main(["--root", f.name])
            self.assertNotEqual(rc, 0)

    def test_invalid_format_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(SystemExit):
                baseline_inventory.main(["--root", tmp, "--format", "yaml"])

    def test_git_unavailable_degrades_gracefully(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_fixture(Path(tmp) / "repo", git=False)
            original = baseline_inventory.shutil.which
            baseline_inventory.shutil.which = lambda name: None if name == "git" else original(name)
            try:
                inv = baseline_inventory.build_inventory(root)
            finally:
                baseline_inventory.shutil.which = original
            self.assertEqual(inv["branches"]["status"], "unavailable")
            self.assertFalse(inv["branches"]["data"]["is_git_repo"])
            self.assertTrue(inv["branches"]["errors"])
            # seções não-git continuam ok
            self.assertEqual(inv["services"]["status"], "ok")
            self.assertEqual(inv["hub"]["status"], "ok")

    def test_not_a_git_repo(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_fixture(Path(tmp) / "repo", git=False)
            inv = baseline_inventory.build_inventory(root)
            self.assertEqual(inv["branches"]["status"], "unavailable")

    def test_invalid_compose_yaml_recorded(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_fixture(Path(tmp) / "repo")
            (root / "docker-compose.yml").write_text("services: [unclosed\n  bad: {", encoding="utf-8")
            inv = baseline_inventory.build_inventory(root)
            self.assertIn(inv["services"]["status"], ("partial", "unavailable"))
            self.assertTrue(inv["services"]["errors"])
            self.assertEqual(inv["services"]["data"]["compose_services_count"], 0)

    def test_compose_services_not_mapping(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_fixture(Path(tmp) / "repo")
            (root / "docker-compose.yml").write_text("services: 123\n", encoding="utf-8")
            inv = baseline_inventory.build_inventory(root)
            self.assertEqual(inv["services"]["data"]["compose_services_count"], 0)
            self.assertTrue(inv["services"]["errors"])

    def test_missing_compose_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_fixture(Path(tmp) / "repo")
            os.remove(root / "docker-compose.yml")
            inv = baseline_inventory.build_inventory(root)
            self.assertTrue(any("compose" in e for e in inv["services"]["errors"]))
            self.assertEqual(inv["services"]["data"]["compose_services_count"], 0)

    def test_missing_hub(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_fixture(Path(tmp) / "repo")
            shutil.rmtree(root / "assets" / "hub")
            inv = baseline_inventory.build_inventory(root)
            self.assertEqual(inv["hub"]["status"], "partial")
            self.assertFalse(inv["hub"]["data"]["index_present"])

    def test_docker_unavailable(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_fixture(Path(tmp) / "repo")
            original = baseline_inventory.shutil.which
            baseline_inventory.shutil.which = lambda name: None if name == "docker" else original(name)
            try:
                inv = baseline_inventory.build_inventory(root)
            finally:
                baseline_inventory.shutil.which = original
            self.assertFalse(inv["runtime"]["data"]["docker"]["available"])
            self.assertEqual(inv["runtime"]["status"], "partial")
            # inventário ainda funciona
            self.assertEqual(inv["services"]["status"], "ok")

    def test_non_mapping_compose_service(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_fixture(Path(tmp) / "repo")
            (root / "docker-compose.yml").write_text(
                "services:\n  paperclip:\n    image: x\n  broken: just-a-string\nvolumes: {}\n",
                encoding="utf-8",
            )
            inv = baseline_inventory.build_inventory(root)
            names = {s["name"] for s in inv["services"]["data"]["compose_services"]}
            self.assertEqual(names, {"paperclip"})
            self.assertTrue(any("broken" in e for e in inv["services"]["errors"]))

    def test_missing_env_example(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_fixture(Path(tmp) / "repo")
            os.remove(root / ".env.example")
            inv = baseline_inventory.build_inventory(root)
            self.assertFalse(inv["config"]["data"]["env_example_present"])
            self.assertEqual(inv["config"]["data"]["env_example_keys"], [])


class TestBoundaries(unittest.TestCase):
    """Limites: repo vazio, sem serviços, working tree sujo, untracked."""

    def test_empty_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "empty"
            root.mkdir()
            inv = baseline_inventory.build_inventory(root)
            self.assertEqual(inv["services"]["data"]["compose_services_count"], 0)
            self.assertEqual(inv["config"]["data"]["config_files"], [])
            self.assertEqual(inv["installer"]["data"]["install_steps"], [])
            self.assertFalse(inv["hub"]["data"]["index_present"])
            self.assertTrue(inv["checklist"])
            # renderiza sem quebrar
            md = baseline_inventory.render_report_markdown(inv, inv["checklist"], None)
            self.assertIn("Relatório de baseline", md)

    def test_dirty_worktree_and_untracked_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_fixture(Path(tmp) / "repo")
            (root / "README.md").write_text("# modificado\n", encoding="utf-8")
            (root / "novo-arquivo.txt").write_text("untracked\n", encoding="utf-8")
            before = tree_snapshot(root)

            inv = baseline_inventory.build_inventory(root)
            branches = inv["branches"]["data"]
            self.assertTrue(branches["dirty"])
            self.assertTrue(branches["entries"])
            self.assertIn("novo-arquivo.txt", branches.get("untracked", []))

            checklist = inv["checklist"]
            p01 = next(c for c in checklist if c["id"] == "P01")
            self.assertEqual(p01["status"], "attention")
            self.assertTrue(any(c["id"] == "P16" for c in checklist))
            # nada foi alterado
            self.assertEqual(tree_snapshot(root), before)

    def test_env_key_parsing_variants_and_no_value_capture(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = Path(tmp) / ".env"
            env.write_text(
                "# comentário\n"
                "SIMPLE=1\n"
                "export EXPORTED=2\n"
                "  SPACED  = 3\n"
                "EMPTY=\n"
                "NO_EQUALS_LINE\n"
                "lower_case=4\n"
                "SECRET='quoted-value'\n",
                encoding="utf-8",
            )
            keys = baseline_inventory._env_key_names(env)
            self.assertEqual(keys, ["EMPTY", "EXPORTED", "SECRET", "SIMPLE", "SPACED", "lower_case"])
            blob = json.dumps(keys)
            for value in ("1", "2", "3", "4", "quoted-value"):
                self.assertNotIn(f'"{value}"', blob)

    def test_env_key_names_missing_file(self):
        self.assertEqual(baseline_inventory._env_key_names(Path("/nonexistent/.env")), [])


if __name__ == "__main__":
    unittest.main()
