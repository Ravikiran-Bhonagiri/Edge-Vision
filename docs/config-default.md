# Configuration Reference – `config/default.yaml`

This document explains every setting inside `config/default.yaml`. The defaults are tuned for Raspberry Pi 5 deployments, but the same file also works on laptops and workstations.

---

## File Location

```
config/default.yaml
```

All relative paths in the file are resolved against the `config/` directory. For example, `../models/yolov8n.pt` points to `models/yolov8n.pt` at the project root.

---

## Top-Level Structure

```yaml
system:        # Camera, display, and storage settings
detection:     # Model selection and thresholds
logging:       # Log format
alerts:        # Optional GPIO LED
profiling:     # (Future use) FPS metrics
```

Each section is described in detail below.

---

## `system` section

| Key | Type | Default | Description | Rationale |
| --- | ---- | ------- | ----------- | --------- |
| `camera_index` | int | `0` | Index passed to OpenCV (`/dev/video0` on Linux). Used when `video_source` is `null` and `camera_backend` is `opencv`. | Most USB or onboard webcams expose themselves as index 0; keeps plug-and-play behaviour on laptops/PCs. |
| `frame_width` | int | `1280` | Requested capture width in pixels. Some webcams may clamp to supported sizes. | 1280×720 is a good balance between detail and Pi 5 CPU throughput; still fits low-bandwidth links. |
| `frame_height` | int | `720` | Requested capture height in pixels. | Matches 720p standard, pairing with width for a 16:9 frame. |
| `display` | bool | `true` | When `true` and `headless` is `false`, an OpenCV window shows the annotated stream. | Defaults to an interactive view for desktop debugging; headless flag disables it in unattended deployments. |
| `headless` | bool | `false` | Forces GUI off. CLI `--headless` sets this to `true`. | Keeps windowing enabled unless the user explicitly wants CLI-only mode. |
| `save_annotated` | bool | `false` | When `true`, writes annotated frames to `annotated_output_dir`. | Avoids filling disk by default; enable only when snapshots are required. |
| `annotated_output_dir` | path | `../data/annotated` | Where annotated frames are saved. Created automatically if missing. | Keeps generated artefacts under `data/` and outside source directories. |
| `video_source` | path or `null` | `null` | When set, treated as a video file. Overrides camera usage and forces `camera_backend` to `opencv`. | Lets developers replay sample clips without editing the YAML; left empty for live capture by default. |
| `demo_video` | path | `../data/samples/humans-10s.mp4` | Fallback video used if the default camera cannot be opened. | Guarantees the app still runs (emitting detections) even when hardware isn’t present. |
| `camera_backend` | `"opencv"` or `"pi"` | `opencv` | Selects the capture mechanism: `opencv` uses OpenCV `VideoCapture`; `pi` uses Picamera2 (Raspberry Pi only). | OpenCV works everywhere; advanced Pi users can flip to Picamera2 for CSI performance. |
| `max_queue_size` | int | `4` | Reserved for future use (queue buffering); not referenced in the current pipeline. | Placeholder for future async capture buffering; safe default. |

### Typical overrides

- Laptop using a USB webcam: leave defaults, or adjust `frame_width/frame_height` if the camera prefers 640×480.
- Using a recorded video: run with `--video path/to/file.mp4` (sets `video_source` automatically).
- Raspberry Pi + official camera: either set `camera_backend: pi` in the file or pass `--camera-backend pi`.
- Disabling GUI windows: pass `--headless` or set `display: false`.

---

## `detection` section

| Key | Type | Default | Description | Rationale |
| --- | ---- | ------- | ----------- | --------- |
| `backend` | `"yolov8"` or `"rtdetr"` | `yolov8` | Chooses which model runner to use. CLI `--backend` overrides this. | YOLOv8 nano is fast on Pi-class hardware; RT-DETR is available when higher accuracy is desired. |
| `model_path` | path | `../models/yolov8n.pt` | Generic model path used by the active backend. | Lets you point to a shared “current model” regardless of backend. |
| `yolov8_model_path` | path | `../models/yolov8n.pt` | Specific YOLOv8 weight file. | Enables switching between a global `model_path` and backend-specific weights without editing code. |
| `rtdetr_model_path` | path | `../models/rtdetr-l.pt` | Weight file for RT-DETR runs. Must exist if `backend` is set to `rtdetr`. | RT-DETR-L works well out-of-the-box; path is ready for users downloading the official weights. |
| `targets` | list[str] | `["person", "dog", "cat", "cow", "horse", "sheep"]` | Only these labels are kept. | Focuses on people and common animals—typical edge surveillance scope; user can extend as needed. |
| `confidence_threshold` | float | `0.5` | Minimum confidence required to keep a detection. | Prevents noisy false positives without missing obvious detections. |
| `iou_threshold` | float | `0.45` | Used internally by Ultralytics during inference (IoU for NMS). | Matches Ultralytics’ default for balanced non-max suppression. |
| `device` | str | `auto` | Passed to Ultralytics. `auto` lets it pick CPU/GPU. | Avoids hardcoding CPU vs. GPU; lets Ultralytics choose the best available accelerator. |
| `stream_buffer` | bool | `false` | Aligns with Ultralytics streaming options. Not heavily used in this project. | Disabled to reduce latency; developers can enable if they need frame buffering. |

### Notes

- Both model paths are resolved to absolute paths via the loader. Download the weights into `models/` before running.
- To detect more classes, add them to `targets`. Empty list (`[]`) means “keep everything”.
- Thresholds can be tuned per deployment: lower for higher recall, higher for stricter detection.

---

## `logging` section

| Key | Type | Default | Description | Rationale |
| --- | ---- | ------- | ----------- | --------- |
| `level` | str | `INFO` | Logging verbosity for the app. CLI `--log-level` overrides this. | INFO keeps terminals readable while still showing detections; DEBUG is opt-in. |
| `json_indent` | int or `null` | `null` | When set to a number, pretty-prints JSON logs using that indent size. | Null keeps logs compact; indentation is available for humans who want pretty output. |
| `utc` | bool | `true` | If `true`, timestamps are emitted in UTC; otherwise system local time. | UTC makes logs consistent across devices/geographies; override if local time is required. |

The logger only prints JSON payloads. Higher log levels (DEBUG) keep Ultralytics quieter by forcing its logger to WARNING.

---

## `alerts` section

| Key | Type | Default | Description | Rationale |
| --- | ---- | ------- | ----------- | --------- |
| `enabled` | bool | `false` | If `true`, triggers a GPIO LED whenever a detection occurs. | Disabled by default because most laptops lack GPIO; Pi users can flip it on. |
| `gpio_pin` | int | `17` | BCM pin number used for the LED. | GPIO 17 is a common tutorial pin with broad breakout support. |
| `active_high` | bool | `true` | LED wiring configuration (active high vs. low). | Assumes standard wiring; invert if using active-low hardware. |
| `flash_duration_ms` | int | `500` | How long the LED stays on for each detection. | Half-second pulse is noticeable without feeling continuous. |
| `cooldown_seconds` | int | `5` | Minimum time between LED flashes to prevent flicker. | Prevents rapid blinking when many detections occur in sequence. |

Alerts are ignored automatically on systems without `gpiozero` unless you install it. CLI `--no-alerts` forces `enabled` to `false`.

---

## `profiling` section

| Key | Type | Default | Description | Rationale |
| --- | ---- | ------- | ----------- | --------- |
| `enabled` | bool | `false` | Reserved flag for future FPS logging; currently unused. | Keeps configuration forward-compatible without impacting runtime. |
| `window_size` | int | `30` | Intended rolling window for profiling metrics. | 30 frames ≈ one second at 30 FPS; sensible default if profiling is later enabled. |

You can ignore this for now; included for potential enhancements.

---

## How overrides work

- CLI arguments modify the loaded config in memory (e.g., `--headless`, `--video`, `--backend`, `--camera-backend`).
- Passing a custom YAML (`python -m edge_vision --config path/to/other.yaml`) is the best way to manage separate environments.
- Video source overrides always force `camera_backend` back to `opencv` because Picamera2 is only for live Pi cameras.

---

## Quick checklist

1. Confirm `models/yolov8n.pt` (and `rtdetr-l.pt` if needed) exist.
2. For Pi camera usage, install Picamera2 and set `camera_backend: pi`.
3. Point `demo_video` at a local file if you want a specific fallback clip.
4. Adjust `targets` and thresholds for your deployment.
5. Enable `save_annotated` or alerts only if the hardware supports it.

Once configured, run with:

```bash
PYTHONPATH=src python -m edge_vision --config config/default.yaml
```

Happy configuring!
