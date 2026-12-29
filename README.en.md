[한국어](README.md) · **English**　 /　[All projects](https://github.com/KIM-WAN-TAE/KIM-WAN-TAE/blob/main/README.en.md)　 /　[CI](https://github.com/KIM-WAN-TAE/ros-traffic-light-mission/actions/workflows/checks.yml)

# Dual-camera traffic light decisions | ROS 1

The detector combines two camera feeds. Consecutive observations build evidence for stopping, going straight or turning left, reducing the influence of an isolated classification.

<img src="docs/portfolio/intersection.png" alt="Stop, go and turn observations at an intersection" width="500">

The project captures show stop and go overlays above two approach views. The counter trace below uses a separate input sequence to isolate the decision logic.

## System architecture

Camera acquisition, object detection and route decisions run in separate ROS 1 nodes. The mission counts objects in detector order, so a frame may trigger several updates.

[![Dual-camera intersection decisions](docs/architecture/system.svg)](docs/architecture/system.svg)

<details>
<summary>View the Mermaid diagram</summary>

```mermaid
flowchart TD
A["Camera 1"] --> C["web_cam_publish"]
B["Camera 2"] --> C
C -->|/webcam1/image_raw| D["Combined YOLO detector"]
C -->|/webcam2/image_raw| D
D -->|/traffic_obj_combined| E["Mission callback"]
E --> F["Stop, straight and left counters"]
F --> G["Mission state"]
G -->|/sign| D
```

</details>

### Component interfaces

| Component | Input | Output and design decision |
| --- | --- | --- |
| [Publisher](src/traffic/web_cam_publish.py) | Two cameras | Publish two image streams. Verify both before debugging the detector. |
| [Detector](src/traffic/multi_cam_detection_adv_combined.py) | Combined image and model weights | Publish traffic objects. The sign state returns on a separate topic. |
| [Counter](src/traffic/signal_state.py) | Previous counts and one label | Increment the matching class, clear competing counts and preserve the tuple for unknown labels. |
| [Mission](src/traffic/mission_traffic_fmtc.py) | Counters, position and mode | Apply phase-specific thresholds before publishing `/sign`. The example has no populated stop-line map. |

### Counter trace for five detections

[![How a new signal changes the counters](docs/architecture/runtime.svg)](docs/architecture/runtime.svg)

<details>
<summary>View the Mermaid diagram</summary>

```mermaid
flowchart LR
A["green · 0,1,0"] --> B["green · 0,2,0"]
B --> C["yellow · 1,0,0"]
C --> D["red · 2,0,0"]
D --> E["left · 0,0,1"]
```

</details>

## Replay a short sequence

The tuple represents stop, straight and left. Yellow resets the straight count. Red then increments the same stop counter.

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

## Data flow

[Camera publisher](src/traffic/web_cam_publish.py) → [YOLO on combined images](src/traffic/multi_cam_detection_adv_combined.py) → [Signal counters](src/traffic/signal_state.py) → [Mission state](src/traffic/mission_traffic_fmtc.py)

| Label | State update |
| --- | --- |
| `red`, `yellow` | Increment stop and reset the others |
| `green`, `all_green` | Increment straight and reset the others |
| `left` | Increment left and reset the others |
| Other | Retain the previous counts |

The detector filters at confidence above 0.3 and lower box edge at or above the 240 px line. Votes arrive in detection order. Multiple boxes in one frame can produce multiple updates.

## Integration

The full pipeline needs ROS 1, cv_bridge, PyTorch, Ultralytics, custom `macaron_6` messages and weights. Configure `~weights` and `~detections`. The default topic path is `/traffic_obj_combined` → `/sign`. Stop-line lists are empty. The position and mode parameters are test inputs. Live use requires localization and vehicle safety validation.

## Local checks

```bash
python3 -m unittest discover -s tests -v
```
