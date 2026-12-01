import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List
import psutil
from backend.config import settings


def _detect_ollama_binary() -> str | None:
    found = shutil.which("ollama")
    if found:
        return found
    local_app = os.environ.get("LOCALAPPDATA", "")
    if local_app:
        candidate = Path(local_app) / "Programs" / "Ollama" / "ollama.exe"
        if candidate.exists():
            return str(candidate)
    return None


def _detect_gpu_windows() -> List[Dict[str, Any]]:
    gpus: List[Dict[str, Any]] = []
    if platform.system() != "Windows":
        return gpus
    try:
        out = subprocess.check_output(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "Get-CimInstance Win32_VideoController | ForEach-Object { \"$($_.Name)|$($_.AdapterRAM)\" }",
            ],
            text=True,
            timeout=5,
        )
        for line in out.strip().splitlines():
            if "|" in line:
                name, vram_str = line.split("|", 1)
                vram_bytes = int(vram_str) if vram_str.strip().isdigit() else 0
                gpus.append(
                    {
                        "name": name.strip(),
                        "vram_gb": round(vram_bytes / (1024**3), 2),
                    }
                )
    except Exception:
        pass
    return gpus


def get_hardware_report() -> Dict[str, Any]:
    mem = psutil.virtual_memory()
    disk = shutil.disk_usage(str(settings.data_dir))
    total_ram_gb = round(mem.total / (1024**3), 2)
    avail_ram_gb = round(mem.available / (1024**3), 2)
    disk_free_gb = round(disk.free / (1024**3), 2)
    gpus = _detect_gpu_windows()
    max_vram_gb = max((g["vram_gb"] for g in gpus), default=0.0)

    # Recommend model profile based on RAM & VRAM
    if total_ram_gb < 8 or max_vram_gb < 1 and total_ram_gb < 12:
        recommended_profile = "lightweight"
    elif total_ram_gb >= 16 and max_vram_gb >= 6:
        recommended_profile = "high_performance"
    else:
        recommended_profile = "balanced"

    profiles = [
        {
            "id": "lightweight",
            "name": "Lightweight",
            "model": "qwen2.5:1.5b",
            "alt_model": "llama3.2:1b",
            "approx_size_gb": 1.1,
            "min_ram_gb": 4,
            "description": "Fast on low-memory or CPU-only computers (~1.1 GB download).",
            "recommended": recommended_profile == "lightweight",
        },
        {
            "id": "balanced",
            "name": "Balanced",
            "model": "qwen2.5:3b",
            "alt_model": "llama3.2:3b",
            "approx_size_gb": 1.9,
            "min_ram_gb": 8,
            "description": "Best accuracy-to-speed ratio for 8-16 GB RAM computers (~1.9 GB download).",
            "recommended": recommended_profile == "balanced",
        },
        {
            "id": "high_performance",
            "name": "High-performance",
            "model": "qwen2.5:7b",
            "alt_model": "llama3.1:8b",
            "approx_size_gb": 4.7,
            "min_ram_gb": 16,
            "description": "Higher reasoning quality for 16+ GB RAM or dedicated 6+ GB VRAM GPUs (~4.7 GB download).",
            "recommended": recommended_profile == "high_performance",
        },
    ]

    limitation_note = ""
    if max_vram_gb < 2.0:
        limitation_note = (
            "Integrated or low-VRAM GPU detected. Ollama will run primarily on CPU; "
            "Lightweight (1.5B) or Balanced (3B) models are strongly recommended for responsive speed."
        )

    return {
        "os": f"{platform.system()} {platform.release()} ({platform.version()})",
        "cpu": platform.processor() or "Unknown CPU",
        "cpu_cores": psutil.cpu_count(logical=False) or 1,
        "cpu_threads": psutil.cpu_count(logical=True) or 1,
        "total_ram_gb": total_ram_gb,
        "available_ram_gb": avail_ram_gb,
        "gpus": gpus,
        "disk_free_gb": disk_free_gb,
        "python_version": sys.version.split()[0],
        "ollama_installed": _detect_ollama_binary() is not None,
        "ollama_path": _detect_ollama_binary(),
        "recommended_profile": recommended_profile,
        "limitation_note": limitation_note,
        "profiles": profiles,
    }
