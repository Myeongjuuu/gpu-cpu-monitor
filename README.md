# ComputeWatch

**English** | [한국어](README.ko.md)

A desktop CPU and GPU monitor for Windows and macOS, built with Python and Dear PyGui.
See available memory, temperature headroom, and live utilization while training models or developing software.

## Features

- **GPU monitoring:** utilization, available VRAM, temperature, power, and fan speed where supported.
- **System monitoring:** CPU utilization, activity for every logical core, available RAM, frequency, and temperature where supported.
- **Resource headroom:** available memory in GB, remaining-capacity bars, and degrees below temperature thresholds.
- **Live history:** 60-second utilization and memory charts.
- **Light and dark themes:** one-click switching with a locally saved preference.
- **Multiple GPUs:** separate sections stacked as GPU 0, GPU 1, and so on.
- **CPU-only mode:** continue monitoring the system when no supported GPU is detected.

## Platform support

| Platform | GPU backend | Availability |
| --- | --- | --- |
| Windows + NVIDIA | NVML through `pynvml` | GPU metrics depend on device and driver support |
| Windows + AMD | WMI | Limited utilization support; additional sensors may be unavailable |
| macOS + Apple Silicon | `powermetrics` | Requires permission to run `powermetrics` through sudo |
| macOS + Intel | — | CPU-only monitoring |

Sensor availability varies by OS, device, driver, and permissions. Missing readings appear as `--`; CPU temperature, in particular, may be unavailable on Windows.

## Installation

Install Python and Git, then run:

```bash
git clone https://github.com/Myeongjuuu/gpu-cpu-monitor.git
cd gpu-cpu-monitor
pip install -r requirements.txt
```

For AMD monitoring on Windows, also install the optional WMI dependency:

```bash
pip install wmi
```

## Run

```bash
python run.py
```

## Reading the dashboard

- **VRAM available / RAM available:** the large number is the remaining capacity. Memory bars show the free fraction, so a longer green bar means more headroom. Available RAM uses the OS's available-memory reading.
- **Temperature:** the card shows the current GPU temperature and degrees below the warning or critical threshold. The green bar shows remaining room below the 80°C warning threshold.
- **Utilization:** blue bars show compute activity. High CPU or GPU utilization alone is not a warning.
- **Warnings:** amber and red highlight limited headroom and critical pressure, with accompanying text. The summary reflects reported sensors; delayed updates are marked as unknown.
- **Core activity:** every logical core is always displayed without a collapse control. Scroll to see lower sections in a smaller window or with multiple GPUs.
- **Theme:** click `Light mode` or `Dark mode` in the top-right corner to activate that theme. The choice is saved in `.computewatch.json`, which is excluded from Git.

These readings describe current conditions. They do not predict future memory allocations or guarantee that a workload will avoid out-of-memory errors. Temperature thresholds are monitoring defaults, not device-specific safety limits.

## Alert thresholds

| Metric | Warning | Critical |
| --- | --- | --- |
| GPU temperature | 80°C | 90°C |
| CPU temperature | 75°C | 85°C |
| VRAM / RAM used | 85% | 95% |

## Tests

```bash
python -m unittest discover -s tests -v
```

The dashboard tests cover memory and temperature thresholds, missing and delayed readings, theme switching and persistence, always-visible core activity, and a simulated four-GPU configuration.

## License

[MIT](LICENSE)
