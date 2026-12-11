"""Apple Silicon GPU collector — macOS arm64 only, via powermetrics (requires sudo)."""
import json
import platform
import subprocess

_IS_APPLE_SILICON = platform.system() == "Darwin" and platform.machine() == "arm64"


def is_available():
    return _IS_APPLE_SILICON


def get_devices():
    if not _IS_APPLE_SILICON:
        return []
    # Get GPU name from system_profiler
    name = "Apple Silicon GPU"
    try:
        out = subprocess.check_output(
            ["system_profiler", "SPDisplaysDataType", "-json"],
            text=True, timeout=5
        )
        data = json.loads(out)
        gpus = data.get("SPDisplaysDataType", [])
        if gpus:
            name = gpus[0].get("sppci_model", name)
    except Exception:
        pass
    return [{"index": 0, "name": name}]


def collect():
    """
    Calls `sudo powermetrics` to get GPU stats.
    Returns None for fields if sudo is not available.
    Note: first run may prompt for sudo password in terminal.
    """
    result = {"util_pct": None, "power_w": None}
    if not _IS_APPLE_SILICON:
        return result
    try:
        out = subprocess.check_output(
            ["sudo", "-n", "powermetrics",
             "--samplers", "gpu_power",
             "-n", "1", "--json"],
            text=True, timeout=5, stderr=subprocess.DEVNULL
        )
        data = json.loads(out)
        gpu = data.get("gpu", {})
        result["util_pct"] = gpu.get("gpu_utilization")
        result["power_w"] = gpu.get("gpu_power", 0) / 1000.0
    except Exception:
        pass
    return result
