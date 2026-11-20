#!/usr/bin/env python3
"""Detector e classificador robusto de hardware para a Dev Factory (Fase 3)."""

import os
import sys
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))


def get_cpu_info(proc_path: Path = Path("/proc/cpuinfo")) -> dict:
    """Coleta contagem de threads e modelo a partir de /proc/cpuinfo."""
    threads = 0
    model = "Unknown CPU"
    try:
        if proc_path.is_file():
            content = proc_path.read_text(encoding="utf-8", errors="ignore")
            for line in content.splitlines():
                if line.startswith("processor"):
                    threads += 1
                elif "model name" in line and model == "Unknown CPU":
                    model = line.split(":", 1)[1].strip()
    except Exception:
        pass

    if threads == 0:
        import multiprocessing
        threads = multiprocessing.cpu_count()

    is_headless = not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))
    return {
        "threads": threads,
        "model": model,
        "is_headless": is_headless,
    }


def get_ram_info(meminfo_path: Path = Path("/proc/meminfo")) -> dict:
    """Coleta memória RAM total, disponível e swap a partir de /proc/meminfo."""
    total_gb = 0.0
    available_gb = 0.0
    swap_total_gb = 0.0
    try:
        if meminfo_path.is_file():
            meminfo = {}
            for line in meminfo_path.read_text(encoding="utf-8", errors="ignore").splitlines():
                parts = line.split(":")
                if len(parts) == 2:
                    meminfo[parts[0].strip()] = parts[1].strip()
            
            if "MemTotal" in meminfo:
                kb = int(meminfo["MemTotal"].split()[0])
                total_gb = round(kb / (1024 * 1024), 2)
            if "MemAvailable" in meminfo:
                kb = int(meminfo["MemAvailable"].split()[0])
                available_gb = round(kb / (1024 * 1024), 2)
            elif "MemFree" in meminfo:
                kb = int(meminfo["MemFree"].split()[0])
                available_gb = round(kb / (1024 * 1024), 2)
            if "SwapTotal" in meminfo:
                kb = int(meminfo["SwapTotal"].split()[0])
                swap_total_gb = round(kb / (1024 * 1024), 2)
    except Exception:
        pass

    return {
        "total_gb": total_gb,
        "available_gb": available_gb,
        "swap_total_gb": swap_total_gb,
    }


def get_disk_info(path="/") -> dict:
    """Coleta uso de disco em GB."""
    try:
        usage = shutil.disk_usage(path)
        return {
            "total_gb": round(usage.total / (1024**3), 2),
            "free_gb": round(usage.free / (1024**3), 2),
        }
    except Exception:
        return {"total_gb": 0.0, "free_gb": 0.0}


def get_gpu_info() -> dict:
    """Detecta GPU e VRAM via nvidia-smi ou lspci."""
    has_gpu = False
    vram_gb = 0.0
    try:
        # Tenta nvidia-smi
        res = subprocess.run(["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=2)
        if res.returncode == 0 and res.stdout.strip():
            has_gpu = True
            vram_mb = float(res.stdout.strip().splitlines()[0])
            vram_gb = round(vram_mb / 1024.0, 1)
    except Exception:
        pass

    return {
        "has_gpu": has_gpu,
        "vram_gb": vram_gb,
    }


def get_boot_target() -> str:
    """Retorna o systemd default target (ex: multi-user.target ou graphical.target)."""
    try:
        res = subprocess.run(["systemctl", "get-default"], capture_output=True, text=True, timeout=2)
        if res.returncode == 0:
            return res.stdout.strip()
    except Exception:
        pass
    return "multi-user.target"


def detect_hardware(root_path: Path = Path("/")) -> dict:
    """Executa a detecção completa permitindo raiz customizada para testes com fixtures."""
    proc_dir = root_path / "proc"
    cpuinfo_p = proc_dir / "cpuinfo"
    meminfo_p = proc_dir / "meminfo"

    return {
        "cpu": get_cpu_info(cpuinfo_p),
        "ram": get_ram_info(meminfo_p),
        "disk": get_disk_info(str(root_path)),
        "gpu": get_gpu_info(),
        "boot_target": get_boot_target(),
    }


def calculate_score(hardware: dict) -> tuple:
    """
    Calcula o score de hardware baseado estritamente nas regras do plano:
    - headless +2
    - RAM >= 32G +2
    - RAM >= 64G +2
    - threads >= 8 +1
    - threads >= 16 +1
    - disco livre >= 128G +1
    - GPU >= 8G VRAM +1
    - boot multi-user +1
    - server se score >= 5
    """
    score = 0
    details = []

    cpu = hardware.get("cpu", {})
    ram = hardware.get("ram", {})
    disk = hardware.get("disk", {})
    gpu = hardware.get("gpu", {})
    boot = hardware.get("boot_target", "")

    if cpu.get("is_headless", False):
        score += 2
        details.append("Headless (+2)")

    total_ram = ram.get("total_gb", 0)
    if total_ram >= 32:
        score += 2
        details.append("RAM >= 32G (+2)")
        if total_ram >= 64:
            score += 2
            details.append("RAM >= 64G (+2)")

    threads = cpu.get("threads", 0)
    if threads >= 8:
        score += 1
        details.append("Threads >= 8 (+1)")
        if threads >= 16:
            score += 1
            details.append("Threads >= 16 (+1)")

    if disk.get("free_gb", 0) >= 128:
        score += 1
        details.append("Disco livre >= 128G (+1)")

    if gpu.get("vram_gb", 0) >= 8:
        score += 1
        details.append("GPU VRAM >= 8G (+1)")

    if "multi-user" in boot:
        score += 1
        details.append("Boot multi-user (+1)")

    return score, details


def classify(score: int, override: str = None) -> str:
    """Classifica a máquina com base no score ou aplica override manual."""
    if override in ("workstation", "server"):
        return override
    return "server" if score >= 5 else "workstation"


if __name__ == "__main__":
    hw = detect_hardware()
    score, details = calculate_score(hw)
    clazz = classify(score)
    print(f"Hardware Detectado:")
    print(f"  CPU: {hw['cpu']['model']} ({hw['cpu']['threads']} threads, Headless: {hw['cpu']['is_headless']})")
    print(f"  RAM: {hw['ram']['total_gb']} GB (Disponível: {hw['ram']['available_gb']} GB)")
    print(f"  Disco livre: {hw['disk']['free_gb']} GB")
    print(f"  Boot target: {hw['boot_target']}")
    print(f"  Score: {score} ({', '.join(details)})")
    print(f"  Classe recomendada: {clazz.upper()}")
