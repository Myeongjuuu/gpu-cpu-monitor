"""ComputeWatch: desktop hardware monitoring and resource headroom."""
import json
import math
import os
import platform
import sys
import threading
import time
from collections import deque
from pathlib import Path

import dearpygui.dearpygui as dpg
import psutil

from computewatch.collectors import cpu, gpu_amd, gpu_apple, gpu_nvidia

HISTORY = 60
INTERVAL = 1.0
def settings_path():
    if getattr(sys, "frozen", False):
        return Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / "ComputeWatch" / "settings.json"
    return Path(__file__).resolve().parent.parent / ".computewatch.json"


SETTINGS = settings_path()
PALETTES = {
    "Dark": dict(bg=(24, 33, 43), panel=(33, 45, 58), frame=(45, 60, 76),
                 text=(232, 238, 245), muted=(166, 180, 196), border=(60, 77, 95),
                 accent=(105, 181, 255), good=(98, 210, 181), warn=(255, 199, 94), danger=(255, 126, 126)),
    "Light": dict(bg=(239, 243, 248), panel=(255, 255, 255), frame=(224, 233, 244),
                  text=(26, 43, 64), muted=(84, 104, 126), border=(200, 212, 226),
                  accent=(27, 99, 184), good=(17, 115, 91), warn=(139, 87, 0), danger=(184, 45, 58)),
}


def pressure(value, thresholds):
    """Classify measured pressure, never infer health from a missing reading."""
    if value is None or not math.isfinite(value):
        return "muted"
    return "danger" if value >= thresholds[1] else "warn" if value >= thresholds[0] else "good"


def load_mode():
    try:
        mode = json.loads(SETTINGS.read_text(encoding="utf-8")).get("theme")
        return mode if mode in PALETTES else "Dark"
    except (OSError, ValueError, AttributeError):
        return "Dark"


class Monitor:
    def __init__(self):
        self.backend = next((b for b in (gpu_nvidia, gpu_apple, gpu_amd)
                             if b.is_available()), None)
        self.devices = self.backend.get_devices() if self.backend else []
        self.cores = psutil.cpu_count(logical=True) or 1
        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.latest = None
        self.updated = 0.0
        self.error = False
        self.histories = {"cpu": deque(maxlen=HISTORY), "ram": deque(maxlen=HISTORY)}
        for i in range(len(self.devices)):
            self.histories[f"gpu{i}"] = deque(maxlen=HISTORY)
        self.mode = load_mode()
        self.muted_items = []
        self.metric_items = []
        self.plot_items = []
        self.card_items = []
        self.fonts = {}

    def collect(self):
        # Prime psutil's per-thread sampling baseline before the first interval.
        cpu.collect()
        while not self.stop.wait(INTERVAL):
            try:
                snapshot = cpu.collect()
                gpus = []
                for dev in self.devices:
                    if self.backend is gpu_nvidia:
                        gpus.append(self.backend.collect(dev["handle"]))
                    elif self.backend is gpu_apple:
                        gpus.append(self.backend.collect())
                    else:
                        gpus.append(self.backend.collect(dev.get("wmi_obj")))
                now = time.monotonic()
                with self.lock:
                    self.latest = (snapshot, gpus)
                    self.updated = now
                    self.error = False
                    self.histories["cpu"].append((now, snapshot["total_pct"]))
                    self.histories["ram"].append((now, snapshot["ram_pct"]))
                    for i, gpu in enumerate(gpus):
                        value = gpu.get("util_pct")
                        self.histories[f"gpu{i}"].append(
                            (now, value if value is not None else math.nan))
            except Exception:
                with self.lock:
                    self.error = True

    def text(self, value, tag=None, muted=False, font=None):
        item = dpg.add_text(value, **({"tag": tag} if tag else {}))
        if muted:
            self.muted_items.append(item)
        if font and font in self.fonts:
            dpg.bind_item_font(item, self.fonts[font])
        return item

    def heading(self, title, detail):
        dpg.add_spacer(height=6)
        with dpg.group(horizontal=True):
            self.text(title, font="heading")
            self.text(detail, muted=True)
        dpg.add_spacer(height=4)

    def metric(self, label, tag, detail):
        with dpg.child_window(height=178, border=True, no_scrollbar=True,
                              no_scroll_with_mouse=True) as card:
            self.card_items.append(card)
            self.text(label, muted=True)
            self.text("--", tag=tag, font="number")
            self.metric_items.append(tag)
            dpg.add_progress_bar(tag=f"{tag}_bar", width=-1, height=12,
                                 default_value=0, overlay="")
            self.text("Waiting for sensor", tag=f"{tag}_state", muted=True)
            item = self.text(detail, tag=f"{tag}_detail", muted=True)
            dpg.configure_item(item, wrap=0)

    def chart(self, key, height=120):
        with dpg.plot(height=height, width=-1, no_title=True,
                      no_menus=True, no_mouse_pos=True, no_inputs=True):
            xaxis = dpg.add_plot_axis(dpg.mvXAxis, no_gridlines=True,
                                      no_tick_marks=True)
            dpg.set_axis_limits(xaxis, -60, 0)
            dpg.set_axis_ticks(xaxis, (("60s ago", -60), ("30s", -30), ("Now", 0)))
            with dpg.plot_axis(dpg.mvYAxis, no_tick_marks=True) as yaxis:
                dpg.set_axis_limits(yaxis, 0, 100)
                dpg.set_axis_ticks(yaxis, (("0%", 0), ("50%", 50), ("100%", 100)))
                series = dpg.add_line_series([], [], tag=f"{key}_series")
                self.plot_items.append(series)

    def build(self):
        self.load_fonts()
        with dpg.window(tag="main", no_close=True, no_collapse=True,
                        no_title_bar=True):
            with dpg.table(header_row=False, policy=dpg.mvTable_SizingStretchProp):
                dpg.add_table_column(init_width_or_weight=1)
                dpg.add_table_column(width_fixed=True, init_width_or_weight=174)
                with dpg.table_row():
                    with dpg.group():
                        self.text("ComputeWatch", font="heading")
                    with dpg.group():
                        dpg.add_button(label=self.theme_button_label(), tag="appearance",
                                       width=160, callback=self.toggle_mode)
            dpg.add_spacer(height=12)
            dpg.add_separator()
            self.text("Starting sensors...", tag="status", muted=True)
            self.text("Checking resource headroom...", tag="headroom", font="heading")

            if not self.devices:
                self.heading("GPU", "No compatible GPU detected")
                with dpg.child_window(height=72, border=True) as panel:
                    self.card_items.append(panel)
                    self.text("CPU-only monitoring is active.")
                    self.text("GPU metrics need a supported device and its driver.", muted=True)
            for i, dev in enumerate(self.devices):
                self.heading(f"GPU {i}", dev["name"])
                with dpg.table(header_row=False, policy=dpg.mvTable_SizingStretchSame,
                               pad_outerX=False):
                    for _ in range(3):
                        dpg.add_table_column()
                    with dpg.table_row():
                        self.metric("Utilization", f"g{i}_util", "GPU compute activity")
                        self.metric("VRAM available", f"g{i}_mem", "Waiting for memory sensor")
                        self.metric("Temperature", f"g{i}_temp", "Waiting for thermal sensor")
                self.chart(f"gpu{i}")
                self.text("Power --   |   Fan --", tag=f"g{i}_extra", muted=True)

            self.heading("System", f"{platform.system()}  /  {self.cores} logical cores")
            with dpg.table(header_row=False, policy=dpg.mvTable_SizingStretchSame,
                           pad_outerX=False):
                dpg.add_table_column()
                dpg.add_table_column()
                with dpg.table_row():
                    with dpg.group():
                        self.metric("CPU utilization", "cpu_value", "Waiting for CPU sensor")
                        self.chart("cpu", 100)
                    with dpg.group():
                        self.metric("RAM available", "ram_value", "Waiting for memory sensor")
                        self.chart("ram", 100)
            dpg.add_spacer(height=6)
            self.heading("Core activity", "Usage by logical core")
            with dpg.group(tag="core_activity"):
                with dpg.table(header_row=False, policy=dpg.mvTable_SizingStretchSame):
                    for _ in range(8):
                        dpg.add_table_column()
                    for start in range(0, self.cores, 8):
                        with dpg.table_row():
                            for i in range(start, min(start + 8, self.cores)):
                                with dpg.group():
                                    self.text(f"Core {i:02}", muted=True)
                                    dpg.add_progress_bar(tag=f"core{i}", width=-1,
                                                         height=22, overlay="--")
            dpg.add_spacer(height=8)
            dpg.add_separator()
            self.text("60-second history   |   Refreshes every second   |   -- = unavailable",
                      muted=True)
        self.make_themes()
        self.apply_mode()

    def load_fonts(self):
        candidates = [Path("C:/Windows/Fonts/segoeui.ttf"),
                      Path("/System/Library/Fonts/Supplemental/Arial.ttf"),
                      Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")]
        font = next((p for p in candidates if p.exists()), None)
        if font:
            with dpg.font_registry():
                for name, size in (("body", 17), ("heading", 24), ("number", 36)):
                    self.fonts[name] = dpg.add_font(str(font), size)
            dpg.bind_font(self.fonts["body"])

    def make_themes(self):
        self.themes = {}
        self.bar_themes = {}
        for mode, p in PALETTES.items():
            with dpg.theme() as theme:
                with dpg.theme_component(dpg.mvAll):
                    for key, value in ((dpg.mvThemeCol_WindowBg, p["bg"]),
                                       (dpg.mvThemeCol_ChildBg, p["panel"]),
                                       (dpg.mvThemeCol_Text, p["text"]),
                                       (dpg.mvThemeCol_Border, p["border"]),
                                       (dpg.mvThemeCol_Separator, p["border"]),
                                       (dpg.mvThemeCol_FrameBg, p["frame"]),
                                       (dpg.mvThemeCol_FrameBgHovered, p["border"]),
                                       (dpg.mvThemeCol_Header, p["frame"]),
                                       (dpg.mvThemeCol_HeaderHovered, p["border"]),
                                       (dpg.mvThemeCol_HeaderActive, p["frame"]),
                                       (dpg.mvThemeCol_PopupBg, p["panel"]),
                                       (dpg.mvThemeCol_Button, p["frame"]),
                                       (dpg.mvThemeCol_ButtonHovered, p["border"]),
                                       (dpg.mvThemeCol_PlotHistogram, p["accent"])):
                        dpg.add_theme_color(key, value)
                    dpg.add_theme_style(dpg.mvStyleVar_WindowPadding, 20, 16)
                    dpg.add_theme_style(dpg.mvStyleVar_ItemSpacing, 12, 4)
                    dpg.add_theme_style(dpg.mvStyleVar_CellPadding, 6, 4)
                    dpg.add_theme_style(dpg.mvStyleVar_ChildRounding, 8)
                    dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 5)
                    dpg.add_theme_style(dpg.mvStyleVar_FramePadding, 10, 5)
                    for key, value in ((dpg.mvPlotCol_PlotBg, p["bg"]),
                                       (dpg.mvPlotCol_FrameBg, p["bg"]),
                                       (dpg.mvPlotCol_PlotBorder, p["bg"]),
                                       (dpg.mvPlotCol_AxisText, p["muted"]),
                                       (dpg.mvPlotCol_AxisGrid, (*p["border"], 65)),
                                       (dpg.mvPlotCol_Line, p["accent"])):
                        dpg.add_theme_color(key, value, category=dpg.mvThemeCat_Plots)
                    dpg.add_theme_style(dpg.mvPlotStyleVar_LineWeight, 2,
                                        category=dpg.mvThemeCat_Plots)
                with dpg.theme_component(dpg.mvChildWindow):
                    dpg.add_theme_style(dpg.mvStyleVar_WindowPadding, 14, 10)
            self.themes[mode] = theme
            for level in ("accent", "good", "warn", "danger", "muted"):
                with dpg.theme() as bar_theme:
                    with dpg.theme_component(dpg.mvProgressBar):
                        dpg.add_theme_color(dpg.mvThemeCol_PlotHistogram, p[level])
                self.bar_themes[mode, level] = bar_theme

    def apply_mode(self):
        dpg.bind_theme(self.themes[self.mode])
        p = PALETTES[self.mode]
        for item in self.muted_items:
            dpg.configure_item(item, color=p["muted"])
        for item in self.metric_items:
            dpg.configure_item(item, color=p["text"])
            dpg.bind_item_theme(f"{item}_bar", self.bar_themes[self.mode, "muted"])
        dpg.configure_item("appearance", label=self.theme_button_label())
        self.refresh()

    def theme_button_label(self):
        return "Light mode" if self.mode == "Dark" else "Dark mode"

    def toggle_mode(self, sender=None, app_data=None):
        self.change_mode(sender, "Light" if self.mode == "Dark" else "Dark")

    def change_mode(self, sender, value):
        self.mode = value
        self.apply_mode()
        try:
            SETTINGS.parent.mkdir(parents=True, exist_ok=True)
            SETTINGS.write_text(json.dumps({"theme": value}), encoding="utf-8")
        except OSError:
            dpg.set_value("status", "Theme changed. Preference could not be saved.")

    @staticmethod
    def number(value, suffix="", decimals=0):
        return "--" if value is None else f"{value:.{decimals}f}{suffix}"

    def gauge(self, tag, fraction, level, state, detail):
        p = PALETTES[self.mode]
        dpg.set_value(f"{tag}_bar", min(1.0, max(0.0, fraction or 0)))
        dpg.bind_item_theme(f"{tag}_bar", self.bar_themes[self.mode, level])
        dpg.configure_item(tag, color=p[level] if level in ("warn", "danger") else p["text"])
        dpg.set_value(f"{tag}_state", state)
        dpg.configure_item(f"{tag}_state", color=p[level])
        dpg.set_value(f"{tag}_detail", detail)

    def memory(self, tag, pct, available, total):
        level = pressure(pct, (85, 95))
        if level == "muted":
            dpg.set_value(tag, "--")
            self.gauge(tag, 0, level, "Headroom unknown", "Sensor unavailable")
            return level
        dpg.set_value(tag, self.number(available, " GB", 1) if available is not None
                      else f"{max(0, 100-pct):.0f}% free")
        state = f"{max(0, 100-pct):.0f}% free / " + {"good": "ample", "warn": "low", "danger": "critical"}[level]
        detail = f"{pct:.0f}% used" + (f" / {total:.1f} GB total" if total else " / capacity unavailable")
        self.gauge(tag, (100-pct) / 100, level, state, detail)
        return level

    def temperature(self, tag, value):
        level = pressure(value, (80, 90))
        dpg.set_value(tag, self.number(value, "°C"))
        if level == "muted":
            self.gauge(tag, 0, level, "Headroom unknown", "Sensor unavailable")
        else:
            state = (f"{80-value:.0f}°C below warning" if value < 80 else
                     f"{90-value:.0f}°C below critical" if value < 90 else "Critical threshold reached")
            self.gauge(tag, (80-value) / 80, level, state, "Warning 80°C / critical 90°C")
        return level

    def refresh(self):
        with self.lock:
            latest, updated, error = self.latest, self.updated, self.error
            histories = {k: list(v) for k, v in self.histories.items()}
        if latest is None:
            dpg.set_value("status", "Sensor read failed. Retrying..." if error else "Starting sensors...")
            dpg.set_value("headroom", "Headroom unknown: waiting for readings")
            dpg.configure_item("headroom", color=PALETTES[self.mode]["muted"])
            return
        c, gpus = latest
        stale = error or time.monotonic() - updated > 3 * INTERVAL
        dpg.set_value("status", "Sensor update delayed | Showing last readings" if stale else
                      "Live monitoring   |   Updated " + time.strftime("%H:%M:%S"))
        dpg.configure_item("status", color=PALETTES[self.mode]["warn" if stale else "muted"])
        dpg.set_value("cpu_value", self.number(c["total_pct"], "%"))
        temp = self.number(c["temp_c"], "°C")
        detail = f"{c['freq_mhz'] / 1000:.2f} GHz   |   {temp}"
        self.gauge("cpu_value", c["total_pct"] / 100, "accent", "Compute activity", detail)
        levels = [self.memory("ram_value", c["ram_pct"], c.get("ram_available_gb"), c["ram_total_gb"])]
        cpu_thermal = pressure(c["temp_c"], (75, 85))
        levels.append(cpu_thermal)
        if cpu_thermal in ("warn", "danger"):
            self.gauge("cpu_value", c["total_pct"] / 100, cpu_thermal,
                       "CPU temperature " + ("critical" if cpu_thermal == "danger" else "high"), detail)
        for i, g in enumerate(gpus):
            dpg.set_value(f"g{i}_util", self.number(g.get("util_pct"), "%"))
            util = g.get("util_pct")
            self.gauge(f"g{i}_util", (util or 0) / 100,
                       "accent" if util is not None else "muted",
                       "Compute activity" if util is not None else "Sensor unavailable",
                       "High usage alone is not a warning")
            used, total = g.get("mem_used_gb"), self.devices[i].get("mem_total_gb")
            free = max(0, total-used) if used is not None and total else None
            levels.append(self.memory(f"g{i}_mem", g.get("mem_pct"), free, total))
            levels.append(self.temperature(f"g{i}_temp", g.get("temp_c")))
            dpg.set_value(f"g{i}_extra", "Power " + self.number(g.get("power_w"), " W") +
                          "   |   Fan " + self.number(g.get("fan_pct"), "%"))
        if stale:
            headline, color = "Headroom unknown: readings delayed", "warn"
        elif "danger" in levels:
            headline, color = "Critical pressure: check memory and temperature", "danger"
        elif "warn" in levels:
            headline, color = "Limited headroom: check highlighted readings", "warn"
        elif "good" in levels:
            headline, color = "Headroom available on reported sensors", "good"
        else:
            headline, color = "Headroom unknown: sensors unavailable", "muted"
        dpg.set_value("headroom", headline)
        dpg.configure_item("headroom", color=PALETTES[self.mode][color])
        for tag in self.metric_items:
            if stale:
                dpg.configure_item(f"{tag}_state", color=PALETTES[self.mode]["muted"])
                dpg.set_value(f"{tag}_state", "Last reading / update delayed")
                dpg.bind_item_theme(f"{tag}_bar", self.bar_themes[self.mode, "muted"])
        now = time.monotonic()
        for key, samples in histories.items():
            dpg.set_value(f"{key}_series", [[t - now for t, _ in samples], [v for _, v in samples]])
        for i, value in enumerate(c["per_pct"][:self.cores]):
            dpg.set_value(f"core{i}", value / 100)
            dpg.configure_item(f"core{i}", overlay=f"{value:.0f}%")


def main():
    monitor = Monitor()
    dpg.create_context()
    worker = None
    try:
        monitor.build()
        dpg.create_viewport(title="ComputeWatch", width=1100, height=880,
                            min_width=800, min_height=580)
        dpg.setup_dearpygui()
        dpg.show_viewport()
        dpg.set_primary_window("main", True)
        worker = threading.Thread(target=monitor.collect, daemon=True)
        worker.start()
        last = 0
        while dpg.is_dearpygui_running():
            if time.monotonic() - last >= INTERVAL:
                monitor.refresh()
                last = time.monotonic()
            dpg.render_dearpygui_frame()
    finally:
        monitor.stop.set()
        if worker:
            worker.join(timeout=6)
        dpg.destroy_context()
        if monitor.backend is gpu_nvidia and (not worker or not worker.is_alive()):
            gpu_nvidia.shutdown()


if __name__ == "__main__":
    main()
