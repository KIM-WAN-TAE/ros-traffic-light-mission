**한국어** · [English](README.en.md)　 /　[전체 프로젝트](https://github.com/KIM-WAN-TAE?tab=repositories)　 /　[CI](https://github.com/KIM-WAN-TAE/ros-traffic-light-mission/actions/workflows/checks.yml)

# 듀얼 카메라 신호등 판단 | ROS 1

## 언제 사용하나요?

교차로에서 두 카메라가 본 신호등을 이용해 정지·직진·좌회전 상태를 판단합니다. 색상이 잠깐 잘못 검출됐을 때 바로 판단이 바뀌지 않도록 같은 종류의 관측이 이어지는지 확인합니다.

> **예시** · 초록 두 번 뒤 노랑이 나오면 직진 횟수는 0이 되고 정지가 1회로 바뀝니다. 이어 빨강이 나오면 정지는 2회입니다. 같은 화면에 검출이 여러 개면 한 프레임에서도 여러 번 셀 수 있습니다.

## 핵심 기능과 동작 원리

| 기능별 코드 | 처리 방식과 결과 |
| --- | --- |
| [영상 결합](src/traffic/multi_cam_detection_adv_combined.py#L72-L75) | 카메라 두 대의 영상을 좌우로 붙여 한 번에 검출합니다. |
| [관측 누적](src/traffic/signal_state.py#L4-L12) | 노랑과 빨강은 정지로 묶고 다른 방향의 횟수를 초기화합니다. 알 수 없는 라벨은 기존 값을 유지합니다. |
| [상태 발행](src/traffic/mission_traffic_fmtc.py#L93-L229) | 위치와 주행 모드에 맞는 기준을 적용해 정지 여부를 `/sign`으로 보냅니다. |

**주요 기여** · 관측 누적 규칙을 ROS 콜백에서 분리했습니다. 아래 예제는 카메라 없이 판단 규칙만 재현합니다.

[아키텍처](#시스템-아키텍처) · [빠른 실행](#빠른-실행)

<a name="system-architecture"></a>

## 시스템 아키텍처

**한국어** · [English](README.en.md#system-architecture)

한 화면에 신호등이 여러 개 있으면 **검출한 물체마다** 횟수가 바뀝니다. 미션 노드는 누적 횟수와 정지선까지의 거리로 정지 여부를 판단합니다. 예제의 정지선 목록은 비어 있어 실제 경로에 맞는 좌표가 필요합니다.

[![ROS 1 · 두 카메라의 검출 결과와 정지선 판단](docs/architecture/system.ko.svg)](docs/architecture/system.ko.svg)

<details>
<summary>단계별 동작 설명</summary>

1. **영상 결합** · 각 웹캠의 ROS 이미지를 좌우로 붙이고 YOLO를 한 번 실행합니다. 신뢰도와 화면 내 위치 기준을 통과한 박스만 `/traffic_obj_combined`로 보냅니다.
2. **관측 정리** · `update_counts()`가 검출을 순서대로 읽습니다. 빨강·노랑은 정지, 초록은 직진, 왼쪽 화살표는 좌회전 횟수를 올리고 나머지 횟수를 지웁니다. 모르는 라벨은 무시합니다.
3. **정지선 판단** · 미션 노드는 위치와 직진·좌회전 모드를 읽고 정지선까지 거리와 누적 횟수로 판단 단계를 바꿉니다. 예제의 정지선 목록은 비어 있어 실제 교차로 판단에는 경로별 좌표가 필요합니다.
4. **결과 표시** · 정지 여부를 문자열로 `/sign`에 발행합니다. 검출기가 이 값을 받아 화면에 표시합니다. 카메라가 없어도 카운터만 떼어 검출 순서에 따른 변화를 확인할 수 있습니다.

</details>

<details>
<summary>세부 처리 흐름 보기 · Mermaid</summary>

```mermaid
flowchart TB
    A(["Camera 1 · web_cam_publish"])
    B(["Camera 2 · web_cam_publish"])
    C["YOLO on joined frames · np.hstack · confidence &gt; 0.3 · y₂ ≤ 240 px"]
    D["obj_callback · Read each detection in order"]
    E(["Test parameters · position · mode"])
    F["update_counts · Red and yellow both mean stop"]
    G["Stop-line lookup · No stop lines in the example"]
    H{"traffic_flag · Choose whether to wait or move"}
    I(["/sign · String · mission state"])
    classDef source fill:#f3f7fb,stroke:#96b9de,color:#18324e,stroke-width:2px
    class A,B,E source
    classDef operation fill:#e0eaf5,stroke:#709fd2,color:#18324e,stroke-width:2px
    class C,D,F,G operation
    classDef decision fill:#bdd3ea,stroke:#3c7bbe,color:#162d46,stroke-width:2px
    class H decision
    classDef result fill:#22466d,stroke:#22466d,color:#ffffff,stroke-width:2px
    class I result
    A -->|"/webcam1/image_raw"| C
    B -->|"/webcam2/image_raw"| C
    C -->|"/traffic_obj_combined"| D
    D -->|"signal label"| F
    E -->|"position + mode"| G
    F -->|"stop · go · left"| H
    G -->|"distance"| H
    H -->|"publish"| I
    I -.->|"/sign · video overlay"| C
```

</details>

### 검출 순서에 따른 상태 변화

괄호는 정지·직진·좌회전 순입니다. 초록 두 번이면 (0, 2, 0)이고, 알 수 없는 라벨이 끼어도 그대로입니다. 노랑은 (1, 0, 0)으로 바꾸고 빨강은 (2, 0, 0)으로 올립니다.

[![ROS 1 · 검출 순서에 따른 신호별 누적 횟수](docs/architecture/runtime.ko.svg)](docs/architecture/runtime.ko.svg)

<details>
<summary>세부 처리 흐름 보기 · Mermaid</summary>

```mermaid
flowchart TB
    A(["Two green detections · green → green"])
    B["update_counts · 0, 2, 0"]
    C["Unknown label · No matching rule"]
    D["Yellow · 1, 0, 0"]
    E(["Keep the same counts · 0, 2, 0"])
    F["Red · 2, 0, 0"]
    H(["Left arrow · 0, 0, 1"])
    classDef source fill:#f3f7fb,stroke:#96b9de,color:#18324e,stroke-width:2px
    class A source
    classDef operation fill:#e0eaf5,stroke:#709fd2,color:#18324e,stroke-width:2px
    class B,C,D,F operation
    classDef result fill:#22466d,stroke:#22466d,color:#ffffff,stroke-width:2px
    class E,H result
    A -->|"update_counts"| B
    A -->|"unrecognized label"| C
    B -->|"stop + 1"| D
    C -->|"no change"| E
    D -->|"stop + 1"| F
    F -->|"left + 1"| H
```

</details>

<details>
<summary>관련 소스와 인터페이스</summary>

| 구성 요소 | 입력 | 처리와 출력 |
| --- | --- | --- |
| [카메라 노드](src/traffic/web_cam_publish.py) | 웹캠 두 대 | 영상 두 개를 별도 토픽으로 발행합니다. |
| [검출기](src/traffic/multi_cam_detection_adv_combined.py) | 결합 영상과 가중치 | 검출 목록을 보내고 별도로 들어오는 정지 여부를 표시합니다. |
| [카운터](src/traffic/signal_state.py) | 이전 횟수와 라벨 하나 | 인식한 종류의 횟수만 올리고 나머지를 초기화합니다. |
| [미션](src/traffic/mission_traffic_fmtc.py) | 누적값·위치·모드 | 단계별 기준을 적용해 정지 여부를 발행합니다. 예제의 정지선 목록은 비어 있습니다. |

[`web_cam_publish.py`](src/traffic/web_cam_publish.py) · [`multi_cam_detection_adv_combined.py`](src/traffic/multi_cam_detection_adv_combined.py) · [`signal_state.py`](src/traffic/signal_state.py) · [`mission_traffic_fmtc.py`](src/traffic/mission_traffic_fmtc.py)

</details>

## 빠른 실행

<details>
<summary>이 브랜치 내려받기</summary>

```bash
git clone --branch main --single-branch https://github.com/KIM-WAN-TAE/ros-traffic-light-mission.git
cd ros-traffic-light-mission
```

</details>

**Python 3.12** · 저장소 루트에서 실행합니다.

```bash
python3 -m unittest discover -s tests -v
```

3개 테스트가 통과하면 `OK`가 표시됩니다. 노란색 다음 빨간색은 정지 관측 2회로 누적됩니다.

### 실제 구동 조건과 순서

ROS 1과 `macaron_6` 메시지, cv_bridge, Ultralytics를 준비합니다. `web_cam_publish.py`의 장치 번호와 아래 가중치 경로를 실제 환경에 맞추세요. ROS 마스터를 시작한 뒤 각 명령을 별도 터미널에서 실행합니다.

1. 영상 발행 · `python3 src/traffic/web_cam_publish.py`
2. 신호등 검출 · `python3 src/traffic/multi_cam_detection_adv_combined.py _weights:=/path/to/best.pt`
3. 검출 결과 확인 · `rostopic echo /traffic_obj_combined`
4. 미션 시작 · `python3 src/traffic/mission_traffic_fmtc.py`
5. 정지 여부 확인 · `rostopic echo /sign`

`/sign`에는 정지 여부가 문자열로 발행됩니다. 직진·좌회전 관측 횟수는 노드 내부에서 판단에 사용합니다.

## 실험 화면

<img src="docs/portfolio/intersection.png" alt="Stop, go and turn observations at an intersection" width="500">

프로젝트 기록의 위 두 줄은 정지와 직진 판정, 아래는 교차로 접근 시점의 관측입니다. 아래의 카운터 예시는 판정 규칙만 확인하기 위해 별도로 구성한 입력입니다.

## 검출 순서에 따른 상태 변화

괄호 안은 정지·직진·좌회전 순입니다. 노랑에서 직진 카운트가 초기화되고 빨강에서는 같은 정지 카운트가 증가합니다.

```bash
python3 - <<'PY'
from src.traffic.signal_state import update_counts
state = (0, 0, 0)
for label in ("green", "green", "yellow", "red", "left"):
    state = update_counts(state, label)
    print(label, state)
PY
```

```text
green (0, 1, 0)
green (0, 2, 0)
yellow (1, 0, 0)
red (2, 0, 0)
left (0, 0, 1)
```

## 입력과 출력

[카메라 발행](src/traffic/web_cam_publish.py) → [결합 영상 YOLO 검출](src/traffic/multi_cam_detection_adv_combined.py) → [신호 누적](src/traffic/signal_state.py) → [미션 상태](src/traffic/mission_traffic_fmtc.py)

| 검출 클래스 | 누적 방식 |
| --- | --- |
| `red`, `yellow` | 정지 횟수 증가, 나머지 초기화 |
| `green`, `all_green` | 직진 횟수 증가, 나머지 초기화 |
| `left` | 좌회전 횟수 증가, 나머지 초기화 |
| 그 외 | 기존 상태 유지 |

검출기는 신뢰도 0.3 초과, 박스 하단 240 px 이하의 후보를 사용합니다. 신호 카운트는 프레임당 한 표가 아니라 검출 객체 순서로 갱신합니다. 한 프레임에 여러 신호등이 있으면 동일 시점에 여러 번 갱신될 수 있습니다.

## 통합 조건

ROS 1, cv_bridge, PyTorch, Ultralytics, `macaron_6` 메시지, 학습한 가중치가 필요합니다. `~weights`로 모델을 지정하고 `~detections`로 검출 토픽을 설정합니다. 기본 연결은 `/traffic_obj_combined` → `/sign`입니다. 정지선 배열은 비어 있으며 `~position`과 `~mode`는 테스트 입력입니다. 실차 운행 전 별도 위치 입력과 안전 검증이 필요합니다.
