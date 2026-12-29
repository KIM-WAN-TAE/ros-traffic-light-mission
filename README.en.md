[한국어](README.md) · **English**　 /　[All projects](https://github.com/KIM-WAN-TAE/KIM-WAN-TAE/blob/main/README.en.md)　 /　[CI](https://github.com/KIM-WAN-TAE/ros-traffic-light-mission/actions/workflows/checks.yml)

# Dual-camera traffic light decisions | ROS 1

The detector combines two camera feeds. Consecutive observations build evidence for stopping, going straight or turning left, reducing the influence of an isolated classification.

<img src="docs/portfolio/intersection.png" alt="Stop, go and turn observations at an intersection" width="500">

The project captures show stop and go overlays above two approach views. The counter trace below uses a separate input sequence to isolate the decision logic.

## System architecture

Each detected object updates the counters. The mission reads position and mode from parameters and returns `/sign` for the video overlay.

[![ROS 1 intersection decision loop](docs/architecture/system.svg)](docs/architecture/system.svg)

<details>
<summary>View the Mermaid diagram</summary>

```mermaid
flowchart TB
    A(["Camera 1 · web_cam_publish"])
    B(["Camera 2 · web_cam_publish"])
    C["Combined YOLO · np.hstack · confidence &gt; 0.3 · y₂ ≤ 240 px"]
    D["obj_callback · One update per object"]
    E(["Test parameters · position · mode"])
    F["update_counts · Red and yellow both count as stop"]
    G["Stop-line lookup · No stop lines configured"]
    H{"traffic_flag · Approach · decision · restart"}
    I(["/sign · String · mission state"])
    A -->|"/webcam1/image_raw"| C
    B -->|"/webcam2/image_raw"| C
    C -->|"/traffic_obj_combined"| D
    D -->|"sign.ns"| F
    E -->|"s · mode"| G
    F -->|"stop · go · left"| H
    G -->|"distance"| H
    H -->|"publish"| I
    I -.->|" /sign · video overlay"| C
```

</details>

### Component interfaces

| Component | Input | Output and design decision |
| --- | --- | --- |
| [Publisher](src/traffic/web_cam_publish.py) | Two cameras | Publish two image streams. Verify both before debugging the detector. |
| [Detector](src/traffic/multi_cam_detection_adv_combined.py) | Combined image and model weights | Publish traffic objects. The sign state returns on a separate topic. |
| [Counter](src/traffic/signal_state.py) | Previous counts and one label | Increment the matching class, clear competing counts and preserve the tuple for unknown labels. |
| [Mission](src/traffic/mission_traffic_fmtc.py) | Counters, position and mode | Apply phase-specific thresholds before publishing `/sign`. The example has no populated stop-line map. |

### Counter updates and unknown labels

Counts are shown as (stop, straight, left). Yellow and red increment the same counter. Unknown labels leave all counts unchanged.

[![Signal counter transitions](docs/architecture/runtime.svg)](docs/architecture/runtime.svg)

<details>
<summary>View the Mermaid diagram</summary>

```mermaid
flowchart TB
    A(["Two green detections · green → green"])
    B["update_counts · 0, 2, 0"]
    C["Unknown label · 0, 2, 0"]
    D["Yellow · 1, 0, 0"]
    E["Keep prior state · 0, 2, 0"]
    F["Red · 2, 0, 0"]
    H(["Left arrow · 0, 0, 1"])
    A -->|"signal_state.py"| B
    A -->|"other"| C
    B -->|"stop + 1"| D
    C -->|"no change"| E
    D -->|"stop + 1"| F
    F -->|"left + 1"| H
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
