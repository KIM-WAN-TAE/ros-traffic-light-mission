**한국어** · [English](README.en.md)　 /　[전체 프로젝트](https://github.com/KIM-WAN-TAE)　 /　[CI](https://github.com/KIM-WAN-TAE/ros-traffic-light-mission/actions/workflows/checks.yml)

# 듀얼 카메라 신호등 판단 | ROS 1

두 카메라에서 들어온 영상을 합쳐 신호등을 검출하고, 연속 관측을 누적해 직진과 좌회전을 구분합니다. 한 프레임에서 색상이 바뀌어도 바로 판단을 뒤집지 않도록 구성했습니다.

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


## 로컬 검증

```bash
python3 -m unittest discover -s tests -v
```
