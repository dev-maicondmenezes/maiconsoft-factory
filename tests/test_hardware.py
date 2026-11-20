#!/usr/bin/env python3
"""Testes unitários avançados para detecção de hardware e classificação (Fase 3)."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.wizard.hardware import (
    calculate_score,
    classify,
    detect_hardware,
    get_cpu_info,
    get_ram_info,
)


class TestHardwareFase3(unittest.TestCase):
    """Testes completos da Fase 3 com fixtures de /proc."""

    def setUp(self):
        self.fixtures_dir = ROOT / "tests" / "fixtures"

    def test_detect_workstation_light_fixture(self):
        """Testa workstation leve usando fixtures de /proc."""
        proc_dir = self.fixtures_dir / "proc"
        cpuinfo = proc_dir / "cpuinfo"
        meminfo = proc_dir / "meminfo"

        cpu = get_cpu_info(cpuinfo)
        ram = get_ram_info(meminfo)

        self.assertEqual(cpu["threads"], 8)
        self.assertEqual(ram["total_gb"], 31.25)

        # Simula workstation GUI (não headless, graphical.target)
        hw = {
            "cpu": {"threads": cpu["threads"], "is_headless": False},
            "ram": {"total_gb": ram["total_gb"]},
            "disk": {"free_gb": 40},
            "gpu": {"vram_gb": 0},
            "boot_target": "graphical.target",
        }
        score, details = calculate_score(hw)
        # i5-8365U, 31G RAM, 20G livres, GUI -> threads >= 8 (+1) = 1
        self.assertEqual(score, 1)
        self.assertEqual(classify(score), "workstation")

    def test_detect_server_fixture(self):
        """Testa server parrudo usando fixtures de /proc."""
        proc_dir = self.fixtures_dir / "proc"
        cpuinfo = proc_dir / "cpuinfo.server"
        meminfo = proc_dir / "meminfo.server"

        cpu = get_cpu_info(cpuinfo)
        ram = get_ram_info(meminfo)

        self.assertEqual(cpu["threads"], 16)
        self.assertEqual(ram["total_gb"], 64.0)

        # Simula server headless, 256G disco, multi-user
        hw = {
            "cpu": {"threads": cpu["threads"], "is_headless": True},
            "ram": {"total_gb": ram["total_gb"]},
            "disk": {"free_gb": 256},
            "gpu": {"vram_gb": 8.0},
            "boot_target": "multi-user.target",
        }
        score, details = calculate_score(hw)
        # headless (+2), RAM>=32 (+2), RAM>=64 (+2), threads>=8 (+1), threads>=16 (+1), disco>=128 (+1), GPU>=8 (+1), multi-user (+1) = 11
        self.assertGreaterEqual(score, 5)
        self.assertEqual(classify(score), "server")

    def test_manual_override(self):
        """Valida que o override manual de classe funciona independentemente do score."""
        self.assertEqual(classify(score=1, override="server"), "server")
        self.assertEqual(classify(score=10, override="workstation"), "workstation")
        self.assertEqual(classify(score=1, override=None), "workstation")


if __name__ == "__main__":
    unittest.main()
