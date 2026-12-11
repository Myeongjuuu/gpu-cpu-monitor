"""ComputeWatch — Cross-platform CPU & GPU real-time monitor."""
import threading
import time
from collections import deque

import dearpygui.dearpygui as dpg

from computewatch.collectors import cpu as cpu_col
from computewatch.collectors import gpu_nvidia, gpu_amd, gpu_apple

# ── 상수 ────────────────────────────────────────────────────────────────────
HISTORY  = 60    # 그래프 표시 범위 (초)
INTERVAL = 1.0   # 수집 주기 (초)
COLS     = 8     # 코어 열 수

THR = {
    "gpu_temp":  (80, 90),
    "cpu_temp":  (75, 85),
    "usage":     (80, 95),
    "mem":       (85, 95),
}

COL_OK   = [100, 220, 100, 255]
COL_WARN = [255, 200,  50, 255]
COL_CRIT = [255,  80,  80, 255]
COL_HEAD = [170, 200, 255, 255]
COL_DIM  = [150, 150, 150, 255]

X_AXIS = list(range(-HISTORY + 1, 1))


def _color(v, warn, danger):
    if v is None:
        return COL_DIM
    return COL_CRIT if v >= danger else (COL_WARN if v >= warn else COL_OK)


# ── GPU 백엔드 감지 ──────────────────────────────────────────────────────────
class _GPUBackend:
    NONE   = "none"
    NVIDIA = "nvidia"
    AMD    = "amd"
    APPLE  = "apple"


def _detect_gpu_backend():
    if gpu_nvidia.is_available():
        return _GPUBackend.NVIDIA
    if gpu_apple.is_available():
        return _GPUBackend.APPLE
    if gpu_amd.is_available():
        return _GPUBackend.AMD
    return _GPUBackend.NONE


GPU_BACKEND = _detect_gpu_backend()

# GPU 디바이스 정보
if GPU_BACKEND == _GPUBackend.NVIDIA:
    GPU_DEVICES = gpu_nvidia.get_devices()
elif GPU_BACKEND == _GPUBackend.APPLE:
    GPU_DEVICES = gpu_apple.get_devices()
elif GPU_BACKEND == _GPUBackend.AMD:
    GPU_DEVICES = gpu_amd.get_devices()
else:
    GPU_DEVICES = []


# ── 데이터 저장소 ─────────────────────────────────────────────────────────────
def _dq():
    return deque([0.0] * HISTORY, maxlen=HISTORY)


gpu_history = [
    {"temp": _dq(), "util": _dq(), "mem": _dq(), "power": _dq()}
    for _ in GPU_DEVICES
]

n_cores   = __import__("psutil").cpu_count(logical=True)
cpu_total = _dq()
cpu_per   = [_dq() for _ in range(n_cores)]
cpu_ram   = _dq()
_lock     = threading.Lock()


# ── 수집 스레드 ───────────────────────────────────────────────────────────────
def _collect():
    while True:
        cpu = cpu_col.collect()

        gpus = []
        if GPU_BACKEND == _GPUBackend.NVIDIA:
            for dev in GPU_DEVICES:
                gpus.append(gpu_nvidia.collect(dev["handle"]))
        elif GPU_BACKEND == _GPUBackend.APPLE:
            g = gpu_apple.collect()
            gpus.append(g)
        elif GPU_BACKEND == _GPUBackend.AMD:
            for dev in GPU_DEVICES:
                gpus.append(gpu_amd.collect(dev.get("wmi_obj")))

        with _lock:
            cpu_total.append(cpu["total_pct"])
            for i, v in enumerate(cpu["per_pct"]):
                cpu_per[i].append(float(v))
            cpu_ram.append(cpu["ram_pct"])

            for i, g in enumerate(gpus):
                h = gpu_history[i]
                h["temp"].append(g.get("temp_c") or 0.0)
                h["util"].append(g.get("util_pct") or 0.0)
                h["mem"].append(g.get("mem_pct") or 0.0)
                h["power"].append(g.get("power_w") or 0.0)

        time.sleep(INTERVAL)


# ── UI 헬퍼 ──────────────────────────────────────────────────────────────────
def _plot(label, tag, unit="", y_max=100.0, w=310, h=115):
    lbl = f"{label} ({unit})" if unit else label
    with dpg.plot(label=lbl, width=w, height=h, no_mouse_pos=True):
        ax = dpg.add_plot_axis(dpg.mvXAxis, no_tick_labels=True)
        dpg.set_axis_limits(ax, -HISTORY + 1, 0)
        with dpg.plot_axis(dpg.mvYAxis) as yax:
            dpg.set_axis_limits(yax, 0, y_max)
            dpg.add_line_series(X_AXIS, [0.0] * HISTORY, tag=tag)


def _stat(label, tag, unit=""):
    with dpg.group(horizontal=True):
        dpg.add_text(f"{label:<8}", color=COL_DIM)
        dpg.add_text("---" + unit, tag=tag)


# ── UI 구성 ───────────────────────────────────────────────────────────────────
def _build_gpu_section():
    dpg.add_text("■  GPU", color=COL_HEAD)
    dpg.add_separator()

    if not GPU_DEVICES:
        msg = {
            _GPUBackend.NONE:  "GPU를 찾을 수 없습니다 (CPU 전용 모드)",
            _GPUBackend.APPLE: "Apple Silicon GPU — powermetrics sudo 필요",
        }.get(GPU_BACKEND, "GPU 정보를 가져올 수 없습니다.")
        dpg.add_text(f"  {msg}", color=COL_WARN)
        return

    for i, dev in enumerate(GPU_DEVICES):
        with dpg.collapsing_header(label=f"  {dev['name']}", default_open=True):
            with dpg.group(horizontal=True):
                with dpg.child_window(width=180, height=145, border=False):
                    _stat("Temp",  f"g{i}_temp",  "°C")
                    _stat("Util",  f"g{i}_util",  "%")
                    mem_label = (
                        f"  VRAM {dev['mem_total_gb']:.1f} GB"
                        if dev.get("mem_total_gb") else "  VRAM"
                    )
                    dpg.add_text(mem_label, color=COL_DIM)
                    _stat("VRAM%", f"g{i}_mem",   "%")
                    _stat("Power", f"g{i}_power", "W")
                    _stat("Fan",   f"g{i}_fan",   "%")

                _plot("Temp", f"g{i}_temp_s", unit="°C", y_max=110)
                dpg.add_same_line()
                _plot("Util", f"g{i}_util_s", unit="%")
        dpg.add_spacer(height=4)


def _build_cpu_section():
    import psutil
    dpg.add_spacer(height=8)
    dpg.add_text("■  CPU", color=COL_HEAD)
    dpg.add_separator()

    with dpg.group(horizontal=True):
        with dpg.child_window(width=180, height=120, border=False):
            _stat("Total", "c_total", "%")
            _stat("RAM",   "c_ram",   "%")
            _stat("Freq",  "c_freq",  "MHz")
            _stat("Temp",  "c_temp",  "°C")
            dpg.add_text(
                f"  {psutil.cpu_count(logical=False)}C / {n_cores}T",
                color=COL_DIM
            )
        _plot("CPU Total", "c_total_s", unit="%")
        dpg.add_same_line()
        _plot("RAM", "c_ram_s", unit="%")

    dpg.add_spacer(height=6)
    dpg.add_text("  Per-core", color=COL_DIM)

    for row in range((n_cores + COLS - 1) // COLS):
        with dpg.group(horizontal=True):
            dpg.add_spacer(width=4)
            for col in range(COLS):
                idx = row * COLS + col
                if idx >= n_cores:
                    break
                with dpg.group():
                    dpg.add_text(f"C{idx:02d}", tag=f"core{idx}_lbl", color=COL_DIM)
                    dpg.add_progress_bar(
                        default_value=0.0, width=54, height=38,
                        tag=f"core{idx}_bar", overlay=""
                    )
                dpg.add_same_line(spacing=4)
        dpg.add_spacer(height=2)


# ── UI 갱신 ───────────────────────────────────────────────────────────────────
_last_refresh = 0.0


def _refresh():
    global _last_refresh
    now = time.monotonic()
    if now - _last_refresh < INTERVAL * 0.9:
        return
    _last_refresh = now

    with _lock:
        # GPU
        for i in range(len(GPU_DEVICES)):
            h = gpu_history[i]
            temp  = h["temp"][-1]
            util  = h["util"][-1]
            mem   = h["mem"][-1]
            power = h["power"][-1]

            dpg.set_value(f"g{i}_temp",  f"{temp:.0f}")
            dpg.set_value(f"g{i}_util",  f"{util:.0f}")
            dpg.set_value(f"g{i}_mem",   f"{mem:.0f}")
            dpg.set_value(f"g{i}_power", f"{power:.0f}")
            dpg.set_value(f"g{i}_fan",   "---")  # fan은 NVIDIA만 별도 처리

            dpg.configure_item(f"g{i}_temp",  color=_color(temp,  *THR["gpu_temp"]))
            dpg.configure_item(f"g{i}_util",  color=_color(util,  *THR["usage"]))
            dpg.configure_item(f"g{i}_mem",   color=_color(mem,   *THR["mem"]))

            dpg.set_value(f"g{i}_temp_s", [X_AXIS, list(h["temp"])])
            dpg.set_value(f"g{i}_util_s", [X_AXIS, list(h["util"])])

        # NVIDIA fan (별도 필드)
        if GPU_BACKEND == _GPUBackend.NVIDIA:
            for i, dev in enumerate(GPU_DEVICES):
                try:
                    import pynvml
                    fan = pynvml.nvmlDeviceGetFanSpeed(dev["handle"])
                    dpg.set_value(f"g{i}_fan", f"{fan:.0f}")
                except Exception:
                    pass

        # CPU
        total = cpu_total[-1]
        ram   = cpu_ram[-1]
        freq  = cpu_col.collect()["freq_mhz"]
        temp  = cpu_col.collect()["temp_c"]

        dpg.set_value("c_total", f"{total:.0f}")
        dpg.set_value("c_ram",   f"{ram:.0f}")
        dpg.set_value("c_freq",  f"{freq:.0f}")
        dpg.set_value("c_temp",  f"{temp:.0f}" if temp is not None else "N/A")

        dpg.configure_item("c_total", color=_color(total, *THR["usage"]))
        dpg.configure_item("c_ram",   color=_color(ram,   *THR["mem"]))
        if temp is not None:
            dpg.configure_item("c_temp", color=_color(temp, *THR["cpu_temp"]))

        dpg.set_value("c_total_s", [X_AXIS, list(cpu_total)])
        dpg.set_value("c_ram_s",   [X_AXIS, list(cpu_ram)])

        for idx in range(n_cores):
            val = cpu_per[idx][-1]
            dpg.set_value(f"core{idx}_bar", val / 100.0)
            dpg.configure_item(f"core{idx}_lbl", color=_color(val, *THR["usage"]))


# ── 진입점 ───────────────────────────────────────────────────────────────────
def main():
    # 첫 수집
    cpu_snapshot = cpu_col.collect()
    cpu_total.append(cpu_snapshot["total_pct"])
    cpu_ram.append(cpu_snapshot["ram_pct"])

    threading.Thread(target=_collect, daemon=True).start()

    dpg.create_context()

    with dpg.theme() as theme:
        with dpg.theme_component(dpg.mvAll):
            dpg.add_theme_color(dpg.mvThemeCol_WindowBg,      (18, 18, 24))
            dpg.add_theme_color(dpg.mvThemeCol_ChildBg,       (22, 22, 30))
            dpg.add_theme_color(dpg.mvThemeCol_FrameBg,       (35, 35, 48))
            dpg.add_theme_color(dpg.mvThemeCol_PlotBg,        (12, 12, 18))
            dpg.add_theme_color(dpg.mvThemeCol_PlotLines,     (100, 180, 255))
            dpg.add_theme_color(dpg.mvThemeCol_PlotHistogram, (80, 160, 255))
            dpg.add_theme_color(dpg.mvThemeCol_Header,        (40, 40, 65))
            dpg.add_theme_color(dpg.mvThemeCol_HeaderHovered, (55, 55, 85))
            dpg.add_theme_style(dpg.mvStyleVar_WindowRounding, 6)
            dpg.add_theme_style(dpg.mvStyleVar_FrameRounding,  4)
            dpg.add_theme_style(dpg.mvStyleVar_ItemSpacing,    6, 4)
            dpg.add_theme_style(dpg.mvStyleVar_WindowPadding, 10, 10)

    with dpg.window(tag="main", no_close=True, no_collapse=True):
        _build_gpu_section()
        _build_cpu_section()

    dpg.bind_theme(theme)
    dpg.create_viewport(title="ComputeWatch", width=1060, height=850,
                        min_width=800, min_height=500)
    dpg.setup_dearpygui()
    dpg.show_viewport()
    dpg.set_primary_window("main", True)

    while dpg.is_dearpygui_running():
        _refresh()
        dpg.render_dearpygui_frame()

    dpg.destroy_context()
    if GPU_BACKEND == _GPUBackend.NVIDIA:
        gpu_nvidia.shutdown()


if __name__ == "__main__":
    main()
