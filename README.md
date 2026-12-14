# ComputeWatch

Cross-platform CPU & GPU real-time monitor for Windows and macOS.  
딥러닝 학습이나 개발 중 GPU·CPU가 과부하되지 않도록 실시간으로 시각화합니다.

## Features

- **GPU**: 온도 · 사용률 · VRAM · 전력 · 팬 속도 (60초 실시간 그래프)
- **CPU**: 전체 · 코어별 사용률 · RAM · 주파수 · 온도
- 임계값 초과 시 자동 색상 경보 (녹색 → 노란색 → 빨간색)
- GPU 없는 환경에서는 CPU 전용 모드로 자동 fallback

## Platform Support

| Platform | GPU Backend | Notes |
|----------|------------|-------|
| Windows + NVIDIA | `pynvml` | 전체 지원 |
| Windows + AMD | WMI | 사용률 (제한적) |
| macOS Apple Silicon | `powermetrics` | sudo 필요 |
| macOS Intel | — | CPU 전용 모드 |

## Installation

```bash
pip install -r requirements.txt
```

AMD on Windows:
```bash
pip install wmi
```

## Usage

```bash
python run.py
```

### Appearance

- Switch instantly between Light and Dark using the top-right theme button.
  The selection is saved locally in `.computewatch.json`.
- GPU utilization, available VRAM and temperature are shown first; CPU and
  available RAM follow. Memory bars show the free fraction, and the thermal bar
  shows remaining room below the configured 80°C warning threshold. Longer
  green bars mean more headroom. Utilization bars show activity in blue.
- Memory cards emphasize available GB, using the OS's available RAM reading.
  Memory pressure is highlighted at 85% and 95% used. Temperature cards show
  degrees below warning/critical thresholds. The summary describes reported
  sensors only; it does not predict future allocations or guarantee no OOM.
- **Core activity** always displays individual logical-core usage.
- Multiple GPUs are stacked vertically as GPU 0, GPU 1, and so on.
- Charts show the last 60 seconds. Missing sensor values appear as `--`, rather
  than zero. The layout scrolls when the window is small or multiple GPUs exist.
- High utilization keeps its normal color. Temperature and memory thresholds
  use amber/red with a text warning; these are monitoring thresholds rather than
  device-specific safety limits.

The interface uses an installed system font when available, with Dear PyGui's
default font as a fallback. Sensor availability depends on the OS and GPU driver.

## Alert Thresholds

| Metric | Warning | Critical |
|--------|---------|----------|
| GPU Temp | 80°C | 90°C |
| CPU Temp | 75°C | 85°C |
| VRAM/RAM | 85% | 95% |
