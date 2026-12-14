# ComputeWatch

[English](README.md) | **한국어**

[**Windows 다운로드 (x64)**](https://github.com/Myeongjuuu/gpu-cpu-monitor/releases/download/v0.1.0/ComputeWatch-0.1.0-windows-x64.zip) · [릴리스](https://github.com/Myeongjuuu/gpu-cpu-monitor/releases)

Python과 Dear PyGui로 만든 Windows·macOS용 데스크톱 CPU·GPU 모니터입니다.
모델 학습이나 개발 중 남은 메모리, 온도 여유, 실시간 사용률을 확인할 수 있습니다.

![ComputeWatch 실시간 모니터링과 테마 전환](docs/assets/demo.gif)

## Windows 앱

1. 위의 Windows ZIP 파일을 다운로드합니다.
2. ZIP 파일 전체의 압축을 풉니다.
3. `ComputeWatch` 폴더 안의 `ComputeWatch.exe`를 더블클릭합니다.

Python 설치나 터미널 명령어 입력 없이 실행할 수 있습니다. 실행 파일 옆의 `_internal` 폴더는 그대로 두세요. Windows x64용 포터블 배포본은 CPU와 NVIDIA 모니터링을 포함하며, NVIDIA 지표를 읽으려면 NVIDIA 드라이버가 설치되어 있어야 합니다. AMD GPU 모니터링은 현재 아래의 소스 실행 방법을 사용해야 합니다. 배포본에는 코드 서명이 적용되어 있지 않습니다.

현재는 코드 서명이 없는 미리보기 배포본입니다. [별도의 Windows 환경에서 공개 ZIP을 다운로드](https://github.com/Myeongjuuu/gpu-cpu-monitor/actions/runs/49202436884)하여 체크섬, EXE의 창 생성과 실행 유지를 확인했습니다. 개발 PC에서는 로컬 애플리케이션 제어 정책이 이 EXE를 차단합니다. 서명되지 않은 앱을 차단하는 환경에서는 서명된 배포본이 필요할 수 있으며, 대신 아래의 소스 실행 방법을 사용할 수 있습니다.

## 주요 기능

- **GPU 모니터링:** 지원되는 장치에서 사용률, 남은 VRAM, 온도, 전력, 팬 속도를 표시합니다.
- **시스템 모니터링:** CPU 사용률, 모든 논리 코어의 활동, 남은 RAM, 주파수, 지원되는 온도 정보를 표시합니다.
- **리소스 여유 표시:** 남은 메모리를 GB와 여유 막대로 보여주고, 온도 임계값까지 남은 °C를 표시합니다.
- **실시간 기록:** 최근 60초의 사용률과 메모리 그래프를 표시합니다.
- **라이트·다크 테마:** 버튼 한 번으로 전환하며 선택한 테마를 로컬에 저장합니다.
- **여러 GPU 지원:** GPU 0, GPU 1 등의 개별 영역을 세로로 배치합니다.
- **CPU 전용 모드:** 지원되는 GPU가 없어도 시스템 모니터링을 계속합니다.

## 플랫폼 지원

| 플랫폼 | GPU 백엔드 | 지원 범위 |
| --- | --- | --- |
| Windows + NVIDIA | `pynvml`을 통한 NVML | 장치와 드라이버가 지원하는 GPU 지표 제공 |
| Windows + AMD | WMI | 제한적인 사용률 지원, 추가 센서 정보는 제공되지 않을 수 있음 |
| macOS + Apple Silicon | `powermetrics` | sudo를 통해 `powermetrics`를 실행할 권한 필요 |
| macOS + Intel | — | CPU 전용 모니터링 |

센서 지원 범위는 운영체제, 장치, 드라이버, 실행 권한에 따라 달라집니다. 수집할 수 없는 값은 `--`로 표시하며, 특히 Windows에서는 CPU 온도가 제공되지 않을 수 있습니다.

## 소스에서 실행

Python과 Git을 설치한 뒤 다음 명령을 실행합니다.

```bash
git clone https://github.com/Myeongjuuu/gpu-cpu-monitor.git
cd gpu-cpu-monitor
pip install -r requirements.txt
```

Windows에서 AMD GPU를 모니터링하려면 선택 의존성인 WMI도 설치합니다.

```bash
pip install wmi
```

## 실행

```bash
python run.py
```

## 화면 읽는 방법

- **VRAM available / RAM available:** 큰 숫자는 남은 용량입니다. 메모리 막대는 남은 비율을 표시하므로 녹색 막대가 길수록 여유가 많습니다. 남은 RAM에는 운영체제가 제공하는 사용 가능한 메모리 값을 사용합니다.
- **Temperature:** 현재 GPU 온도와 경고·위험 기준까지 남은 온도 차이를 표시합니다. 녹색 막대는 경고 기준인 80°C까지의 여유를 나타냅니다.
- **Utilization:** 파란색 막대는 연산 활동을 표시합니다. CPU·GPU 사용률이 높다는 이유만으로 경고하지 않습니다.
- **경고:** 여유가 부족하면 황색, 위험 기준에 도달하면 붉은색과 상태 문구로 표시합니다. 상단 요약은 수집된 센서 기준이며, 갱신이 지연되면 판단할 수 없는 상태로 표시합니다.
- **Core activity:** 모든 논리 코어를 접기 없이 표시합니다. 창이 작거나 GPU가 여러 개이면 스크롤하여 아래 영역을 확인할 수 있습니다.
- **테마:** 오른쪽 위의 `Light mode` 또는 `Dark mode` 버튼을 누르면 해당 테마로 전환됩니다. Windows 앱은 `%LOCALAPPDATA%\ComputeWatch\settings.json`에, 소스 실행 시에는 Git에서 제외되는 `.computewatch.json`에 선택을 저장합니다.

표시되는 값은 현재 상태를 설명합니다. 이후의 메모리 할당량을 예측하거나 작업 중 메모리 부족 오류가 발생하지 않는다고 보장하지는 않습니다. 온도 임계값은 모니터링 기본값이며, 장치별 안전 한계를 뜻하지 않습니다.

## 경고 기준

| 지표 | 경고 | 위험 |
| --- | --- | --- |
| GPU 온도 | 80°C | 90°C |
| CPU 온도 | 75°C | 85°C |
| VRAM / RAM 사용률 | 85% | 95% |

## 테스트

```bash
python -m unittest discover -s tests -v
```

메모리·온도 임계값, 센서 미지원과 갱신 지연, 테마 전환과 저장, 코어 상시 표시, 모의 GPU 4개 구성을 검증합니다.

## 라이선스

배포 파일을 직접 만들려면 [Windows 빌드 안내](docs/BUILDING.md)를 참고하세요.

[MIT](LICENSE)
