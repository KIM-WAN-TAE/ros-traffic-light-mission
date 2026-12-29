[한국어](README.md) · **English**　 /　[All projects](https://github.com/KIM-WAN-TAE/KIM-WAN-TAE/blob/main/README.en.md)　 /　[CI](https://github.com/KIM-WAN-TAE/ros-traffic-light-mission/actions/workflows/checks.yml)

# Dual-camera traffic light decisions | ROS 1

The detector combines two camera feeds. Consecutive observations build evidence for stopping, going straight or turning left, reducing the influence of an isolated classification.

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
