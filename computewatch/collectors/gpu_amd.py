"""AMD GPU collector — Windows only, via WMI."""
import platform
import subprocess

_SYSTEM = platform.system()


def is_available():
    if _SYSTEM != "Windows":
        return False
    try:
        import wmi  # noqa: F401
        return True
    except ImportError:
        pass
    # Fallback: check via WMIC subprocess
    try:
        out = subprocess.check_output(
            ["wmic", "path", "Win32_VideoController", "get", "Name"],
            text=True, timeout=3
        )
        return any(x in out.upper() for x in ("AMD", "RADEON", "ATI"))
    except Exception:
        return False


def get_devices():
    devices = []
    try:
        import wmi
        c = wmi.WMI()
        for i, gpu in enumerate(c.Win32_VideoController()):
            name = gpu.Name or f"AMD GPU {i}"
            if any(x in name.upper() for x in ("AMD", "RADEON", "ATI")):
                devices.append({"index": i, "name": name, "wmi_obj": gpu})
    except Exception:
        pass
    return devices


def collect(wmi_obj):
    result = {
        "temp_c": None, "util_pct": None,
        "mem_pct": None, "mem_used_gb": None,
        "power_w": None, "fan_pct": None,
    }
    # WMI Win32_VideoController has limited real-time stats
    # Usage via performance counters (Windows 10/11)
    try:
        import wmi
        c = wmi.WMI(namespace="root\\cimv2")
        for item in c.query(
            "SELECT * FROM Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine"
        ):
            if hasattr(item, "UtilizationPercentage"):
                result["util_pct"] = float(item.UtilizationPercentage)
                break
    except Exception:
        pass
    return result
