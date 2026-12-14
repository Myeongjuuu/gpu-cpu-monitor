"""Build the portable Windows x64 ZIP with the current Python environment."""
import hashlib
import importlib.metadata
import importlib.util
import json
import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from computewatch import __version__


def main():
    if sys.platform != "win32" or platform.machine().lower() not in ("amd64", "x86_64"):
        raise SystemExit("Build on Windows x64 with a 64-bit Python installation.")
    subprocess.run([
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
        "--windowed", "--onedir", "--name", "ComputeWatch",
        "--collect-all", "dearpygui", "--noupx",
        "--distpath", str(ROOT / "dist"),
        "--workpath", str(ROOT / "build"),
        "--specpath", str(ROOT / "build"), str(ROOT / "run.py"),
    ], cwd=ROOT, check=True)
    folder = ROOT / "dist" / "ComputeWatch"
    for name in ("LICENSE", "README.md", "README.ko.md"):
        shutil.copy2(ROOT / name, folder / name)
    (folder / "build-info.json").write_text(json.dumps({
        "version": __version__, "python": platform.python_version(),
        "platform": "Windows x64",
        "packages": {name: importlib.metadata.version(name) for name in
                     ("dearpygui", "psutil", "nvidia-ml-py", "pyinstaller")},
    }, indent=2), encoding="utf-8")
    for package in ("dearpygui", "psutil", "nvidia-ml-py", "pyinstaller"):
        distribution = importlib.metadata.distribution(package)
        for entry in distribution.files or []:
            if "license" in entry.name.lower() or "copying" in entry.name.lower():
                source = Path(distribution.locate_file(entry))
                if source.is_file():
                    destination = folder / "licenses" / package / entry.name
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(source, destination)
    nvml_source = Path(importlib.util.find_spec("pynvml").origin)
    nvml_license = nvml_source.read_text(encoding="utf-8").split("from ctypes import", 1)[0]
    (folder / "licenses" / "nvidia-ml-py").mkdir(parents=True, exist_ok=True)
    (folder / "licenses" / "nvidia-ml-py" / "LICENSE.txt").write_text(nvml_license, encoding="utf-8")
    python_license = Path(sys.base_prefix) / "LICENSE.txt"
    if python_license.exists():
        (folder / "licenses").mkdir(exist_ok=True)
        shutil.copy2(python_license, folder / "licenses" / "Python-LICENSE.txt")
    assets = folder / "docs" / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "docs" / "assets" / "demo.gif", assets / "demo.gif")
    (folder / "START-HERE.txt").write_text(
        "ComputeWatch " + __version__ + " - Windows x64\n\n"
        "1. Extract the entire ZIP to a folder.\n"
        "2. Double-click ComputeWatch.exe. Keep the _internal folder next to it.\n"
        "Python and pip are not required. NVIDIA GPU metrics need an installed NVIDIA driver.\n"
        "This build includes CPU and NVIDIA monitoring. AMD GPU monitoring requires the source installation.\n"
        "Unsupported sensors show --. CPU temperature may be unavailable on Windows.\n"
        "Preferences: %LOCALAPPDATA%\\ComputeWatch\\settings.json\n"
        "This release is not code-signed.\n\n"
        "Source and support: https://github.com/Myeongjuuu/gpu-cpu-monitor\n",
        encoding="utf-8")
    name = f"ComputeWatch-{__version__}-windows-x64"
    archive = Path(shutil.make_archive(str(ROOT / "dist" / name), "zip",
                                      root_dir=ROOT / "dist", base_dir="ComputeWatch"))
    checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
    checksum_file = ROOT / "dist" / "SHA256SUMS.txt"
    checksum_file.write_text(f"{checksum}  {archive.name}\n", encoding="utf-8")
    print(f"Built {archive.name} ({archive.stat().st_size:,} bytes)")
    print(f"SHA256 {checksum}")


if __name__ == "__main__":
    main()
