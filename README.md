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

## Alert Thresholds

| Metric | Warning | Critical |
|--------|---------|----------|
| GPU Temp | 80°C | 90°C |
| CPU Temp | 75°C | 85°C |
| GPU/CPU Usage | 80% | 95% |
| VRAM/RAM | 85% | 95% |

## License

MIT
