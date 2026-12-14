# Building the Windows app

Build on Windows x64 using a 64-bit Python installation. The first release was
built with Python 3.14.3; exact dependency versions are recorded in the ZIP's
`build-info.json`.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-build.txt
.venv\Scripts\python -m unittest discover -s tests -v
.venv\Scripts\python scripts/build_windows.py
```

Outputs:

- `dist/ComputeWatch/ComputeWatch.exe` and its `_internal` runtime folder
- `dist/ComputeWatch-<version>-windows-x64.zip`
- `dist/SHA256SUMS.txt`

Distribute the ZIP, keeping its directory structure intact. Users do not need
Python. This build includes CPU and NVIDIA monitoring; AMD GPU monitoring
requires the source installation with the optional WMI dependency.

The build also includes the README files, demo GIF, project license, and
dependency license files. PyInstaller uses its standard bootloader; these
builds are not code-signed. Test the extracted ZIP before publishing it.

The packaged app saves its theme in
`%LOCALAPPDATA%\ComputeWatch\settings.json` so preferences persist without
writing into the executable's installation folder. Source runs retain the
repository-local `.computewatch.json` setting.
