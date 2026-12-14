import psutil


def collect():
    freq = psutil.cpu_freq()
    vm = psutil.virtual_memory()

    return {
        "total_pct": psutil.cpu_percent(),
        "per_pct": psutil.cpu_percent(percpu=True),
        "freq_mhz": freq.current if freq else 0.0,
        "freq_max": freq.max if freq else 0.0,
        "ram_pct": vm.percent,
        "ram_used_gb": vm.used / 1024 ** 3,
        "ram_available_gb": vm.available / 1024 ** 3,
        "ram_total_gb": vm.total / 1024 ** 3,
        "temp_c": _cpu_temp(),
    }


def _cpu_temp():
    try:
        temps = psutil.sensors_temperatures()
        if not temps:
            return None
        for key in ("coretemp", "k10temp", "cpu_thermal", "Package id 0"):
            if key in temps:
                return max(t.current for t in temps[key])
    except Exception:
        pass
    return None
