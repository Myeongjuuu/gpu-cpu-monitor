"""Headless checks for displayed resource headroom and theme interaction."""
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import dearpygui.dearpygui as dpg

from computewatch import main as app


class DashboardTests(unittest.TestCase):
    def test_packaged_settings_survive_outside_bundle(self):
        with patch.object(app.sys, "frozen", True, create=True), \
             patch.dict(app.os.environ, {"LOCALAPPDATA": "C:/example/local"}):
            self.assertEqual(app.settings_path(), Path("C:/example/local/ComputeWatch/settings.json"))

    def setUp(self):
        dpg.create_context()
        with patch.object(app.gpu_nvidia, "is_available", return_value=True), \
             patch.object(app.gpu_nvidia, "get_devices", return_value=[
                 {"name": "Test GPU", "mem_total_gb": 12}]):
            self.monitor = app.Monitor()
        self.monitor.build()
        self.cpu = dict(total_pct=99, freq_mhz=3600, temp_c=None, ram_pct=70,
                        ram_available_gb=9.6, ram_total_gb=32, per_pct=[])
        self.gpu = dict(util_pct=99, mem_pct=50, mem_used_gb=6, temp_c=31,
                        power_w=50, fan_pct=30)
        self.monitor.latest = (self.cpu, [self.gpu])
        self.monitor.updated = time.monotonic()

    def tearDown(self):
        dpg.destroy_context()

    def test_free_capacity_and_high_utilization(self):
        self.monitor.refresh()
        self.assertEqual(dpg.get_value("g0_mem"), "6.0 GB")
        self.assertAlmostEqual(dpg.get_value("g0_mem_bar"), .5)
        self.assertEqual(dpg.get_value("ram_value"), "9.6 GB")
        self.assertAlmostEqual(dpg.get_value("ram_value_bar"), .3)
        self.assertEqual(dpg.get_value("g0_temp_state"), "49°C below warning")
        self.assertEqual(dpg.get_value("g0_util"), "99%")
        self.assertIn("available on reported sensors", dpg.get_value("headroom"))

    def test_memory_threshold_boundaries(self):
        for pct, expected in ((84.9, "ample"), (85, "low"), (94.9, "low"), (95, "critical")):
            with self.subTest(pct=pct):
                self.cpu.update(ram_pct=pct, ram_available_gb=32 * (1-pct/100))
                self.monitor.refresh()
                self.assertIn(expected, dpg.get_value("ram_value_state"))
                self.assertAlmostEqual(dpg.get_value("ram_value_bar"), 1-pct/100, places=5)

    def test_thermal_thresholds(self):
        for temp, expected in ((79, "below warning"), (80, "below critical"),
                               (89, "below critical"), (90, "Critical threshold")):
            with self.subTest(temp=temp):
                self.gpu["temp_c"] = temp
                self.monitor.refresh()
                self.assertIn(expected, dpg.get_value("g0_temp_state"))
        self.assertIn("Critical pressure", dpg.get_value("headroom"))

    def test_missing_and_delayed_readings(self):
        self.gpu.update(mem_pct=None, temp_c=None)
        self.monitor.refresh()
        self.assertEqual(dpg.get_value("g0_mem"), "--")
        self.assertEqual(dpg.get_value("g0_mem_state"), "Headroom unknown")
        self.assertEqual(dpg.get_value("g0_temp_bar"), 0)
        self.monitor.error = True
        self.monitor.refresh()
        self.assertIn("readings delayed", dpg.get_value("headroom"))
        self.assertIn("update delayed", dpg.get_value("ram_value_state"))

    def test_one_click_theme_toggle_and_persistence(self):
        with tempfile.TemporaryDirectory() as directory, \
             patch.object(app, "SETTINGS", Path(directory) / "theme.json"):
            self.monitor.mode = "Dark"
            self.monitor.toggle_mode()
            self.assertEqual(app.load_mode(), "Light")
            self.assertEqual(dpg.get_item_label("appearance"), "Dark mode")
            self.monitor.toggle_mode()
            self.assertEqual(app.load_mode(), "Dark")
            self.assertEqual(dpg.get_item_label("appearance"), "Light mode")

    def test_cores_are_always_visible(self):
        self.assertEqual(dpg.get_item_type("core_activity"), "mvAppItemType::mvGroup")
        for i in range(self.monitor.cores):
            self.assertTrue(dpg.is_item_shown(f"core{i}"))

    def test_four_gpu_layout_and_independent_readings(self):
        dpg.delete_item("main")
        devices = [{"name": f"Test GPU {i}", "mem_total_gb": 12} for i in range(4)]
        with patch.object(app.gpu_nvidia, "is_available", return_value=True), \
             patch.object(app.gpu_nvidia, "get_devices", return_value=devices):
            self.monitor = app.Monitor()
        self.monitor.build()
        self.monitor.latest = (self.cpu, [dict(self.gpu, util_pct=10+i*20) for i in range(4)])
        self.monitor.updated = time.monotonic()
        self.monitor.refresh()
        for i in range(4):
            self.assertEqual(dpg.get_value(f"g{i}_util"), f"{10+i*20}%")
            self.assertEqual(dpg.get_value(f"g{i}_mem"), "6.0 GB")
            self.assertTrue(dpg.does_item_exist(f"gpu{i}_series"))


if __name__ == "__main__":
    unittest.main()
