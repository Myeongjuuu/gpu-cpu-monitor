try:
    import pynvml
    pynvml.nvmlInit()
    _AVAILABLE = True
except Exception:
    _AVAILABLE = False


def is_available():
    return _AVAILABLE


def get_devices():
    if not _AVAILABLE:
        return []
    devices = []
    for i in range(pynvml.nvmlDeviceGetCount()):
        h = pynvml.nvmlDeviceGetHandleByIndex(i)
        raw = pynvml.nvmlDeviceGetName(h)
        name = raw.decode() if isinstance(raw, bytes) else raw
        mem = pynvml.nvmlDeviceGetMemoryInfo(h)
        try:
            tdp = pynvml.nvmlDeviceGetPowerManagementLimit(h) / 1000.0
        except Exception:
            tdp = 0.0
        devices.append({
            "index": i,
            "handle": h,
            "name": name,
            "mem_total_gb": mem.total / 1024 ** 3,
            "tdp_w": tdp,
        })
    return devices


def collect(handle):
    result = {
        "temp_c": None, "util_pct": None,
        "mem_pct": None, "mem_used_gb": None,
        "power_w": None, "fan_pct": None,
    }
    try:
        result["temp_c"] = float(pynvml.nvmlDeviceGetTemperature(handle, pynvml.NVML_TEMPERATURE_GPU))
    except Exception:
        pass
    try:
        result["util_pct"] = float(pynvml.nvmlDeviceGetUtilizationRates(handle).gpu)
    except Exception:
        pass
    try:
        mem = pynvml.nvmlDeviceGetMemoryInfo(handle)
        result["mem_pct"] = mem.used / mem.total * 100
        result["mem_used_gb"] = mem.used / 1024 ** 3
    except Exception:
        pass
    try:
        result["power_w"] = pynvml.nvmlDeviceGetPowerUsage(handle) / 1000.0
    except Exception:
        pass
    try:
        result["fan_pct"] = float(pynvml.nvmlDeviceGetFanSpeed(handle))
    except Exception:
        pass
    return result


def shutdown():
    if _AVAILABLE:
        try:
            pynvml.nvmlShutdown()
        except Exception:
            pass
