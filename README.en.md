[한국어](README.md) · **English**　 /　[All projects](https://github.com/KIM-WAN-TAE?tab=repositories)　 /　[CI](https://github.com/KIM-WAN-TAE/ros-traffic-light-mission/actions/workflows/checks.yml)

# Dual-camera traffic light decisions | ROS 1

## When to use it

At an intersection, two cameras supply evidence for stopping, going straight or turning left. Counting consistent observations reduces the effect of a momentary color error.

> **Example** · Two greens followed by yellow clear the straight count and start the stop count at one. Red raises it to two. Counts are per detection, so several can come from one frame.

## How it works

| Source by feature | What the code does |
| --- | --- |
| [Combine views](src/traffic/multi_cam_detection_adv_combined.py#L72-L75) | Join the camera images side by side for one detector pass. |
| [Count evidence](src/traffic/signal_state.py#L4-L12) | Yellow and red both count toward stop. Competing counts reset. An unknown label leaves all counts unchanged. |
| [Publish](src/traffic/mission_traffic_fmtc.py#L93-L229) | Apply the rules for the current position and driving mode, then publish the stop flag on `/sign`. |

**My contribution** · I separated the counter from the ROS callback so the decision rules can be replayed without cameras.

[Architecture](#system-architecture) · [Quick start](#quick-start)

## System architecture

[한국어](README.md#시스템-아키텍처) · **English**

Counts update **once per detection**, so a single frame can produce several updates. The mission combines those counts with distance to the stop line. The example ships with an empty stop-line list and needs coordinates for the actual route.

[![ROS 1 · From two camera views to a stop-line decision](docs/architecture/system.svg)](docs/architecture/system.svg)

<details>
<summary>How each step works</summary>

1. **Combine the views** · Join both ROS image streams side by side and run YOLO once. Send boxes that pass confidence and image-position filters to `/traffic_obj_combined`.
2. **Update the counts** · Process labels in order. Red and yellow increment stop, green increments straight and a left arrow increments left. A recognized label clears competing counts. Unknown labels leave all counts intact.
3. **Check the intersection** · The mission combines position, turn mode, distance to the stop line and evidence counts. The example ships with empty stop-line lists, so route-specific coordinates are needed to exercise a real intersection.
4. **Display the decision** · Publish the stop flag as a string on `/sign`. The detector displays it on the video. The counter can also be replayed independently without cameras.

</details>

<details>
<summary>View detailed flow · Mermaid</summary>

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
    classDef source fill:#f2f5f9,stroke:#728399,color:#2b435e,stroke-width:2px
    class A,B,E source
    classDef operation fill:#ebf4ff,stroke:#447bbc,color:#123f77,stroke-width:2px
    class C,D,F,G operation
    classDef decision fill:#fff5dc,stroke:#b7761a,color:#7a4505,stroke-width:2px
    class H decision
    classDef result fill:#e4f7f1,stroke:#238270,color:#085949,stroke-width:2px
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

### Reading a sequence

The tuple is ordered as stop, straight, left. Two greens give (0, 2, 0) and an unknown label preserves it. Yellow switches to (1, 0, 0), then red raises the stop count to (2, 0, 0).

[![ROS 1 · Signal counts in detection order](docs/architecture/runtime.svg)](docs/architecture/runtime.svg)

<details>
<summary>View detailed flow · Mermaid</summary>

```mermaid
flowchart TB
    A(["Two green detections · green → green"])
    B["update_counts · 0, 2, 0"]
    C["Unknown label · No matching rule"]
    D["Yellow · 1, 0, 0"]
    E(["Keep the same counts · 0, 2, 0"])
    F["Red · 2, 0, 0"]
    H(["Left arrow · 0, 0, 1"])
    classDef source fill:#f2f5f9,stroke:#728399,color:#2b435e,stroke-width:2px
    class A source
    classDef operation fill:#ebf4ff,stroke:#447bbc,color:#123f77,stroke-width:2px
    class B,C,D,F operation
    classDef result fill:#e4f7f1,stroke:#238270,color:#085949,stroke-width:2px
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
<summary>Component interfaces and source files</summary>

| Component | Input | Output and design decision |
| --- | --- | --- |
| [Publisher](src/traffic/web_cam_publish.py) | Two cameras | Publish two image streams. Verify both before debugging the detector. |
| [Detector](src/traffic/multi_cam_detection_adv_combined.py) | Combined image and model weights | Publish traffic objects. The sign state returns on a separate topic. |
| [Counter](src/traffic/signal_state.py) | Previous counts and one label | Increment the matching class, clear competing counts and preserve the tuple for unknown labels. |
| [Mission](src/traffic/mission_traffic_fmtc.py) | Counters, position and mode | Apply phase-specific thresholds before publishing `/sign`. The example has no populated stop-line map. |

[`web_cam_publish.py`](src/traffic/web_cam_publish.py) · [`multi_cam_detection_adv_combined.py`](src/traffic/multi_cam_detection_adv_combined.py) · [`mission_traffic_fmtc.py`](src/traffic/mission_traffic_fmtc.py)

</details>

## Quick start

<details>
<summary>Get this branch</summary>

```bash
git clone --branch main --single-branch https://github.com/KIM-WAN-TAE/ros-traffic-light-mission.git
cd ros-traffic-light-mission
```

</details>

**Python 3.12** · From the repository root

```bash
python3 -m unittest discover -s tests -v
```

Expect `OK` after 3 tests. Yellow followed by red counts as two stop observations.

### Run the full workflow

Prepare ROS 1, the `macaron_6` messages, cv_bridge and Ultralytics. Set the device indices in `web_cam_publish.py` and replace the weights path below. Start the ROS master and run each command in a separate terminal.

1. Publish frames · `python3 src/traffic/web_cam_publish.py`
2. Detect signals · `python3 src/traffic/multi_cam_detection_adv_combined.py _weights:=/path/to/best.pt`
3. Inspect detections · `rostopic echo /traffic_obj_combined`
4. Start the mission · `python3 src/traffic/mission_traffic_fmtc.py`
5. Read the stop flag · `rostopic echo /sign`

The node publishes the stop flag as a string on `/sign`. The straight and left-turn counts stay inside the decision logic.

## Reference image

<img src="docs/portfolio/intersection.png" alt="Stop, go and turn observations at an intersection" width="500">

The project captures show stop and go overlays above two approach views. The counter trace below uses a separate input sequence to isolate the decision logic.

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
