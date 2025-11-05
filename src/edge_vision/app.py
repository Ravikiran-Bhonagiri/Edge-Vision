"""Straightforward real-time detection loop built from small helper snippets."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple, Union

try:
    import cv2  # type: ignore
except ImportError:  # pragma: no cover - optional dependency guard
    cv2 = None  # type: ignore

try:
    from ultralytics import YOLO  # type: ignore
except ImportError:  # pragma: no cover - handled at runtime
    YOLO = None  # type: ignore


Detection = Tuple[str, float]


def load_model(model_path: Path, logger: logging.Logger) -> "YOLO":  # type: ignore[name-defined]
    if YOLO is None:
        raise RuntimeError("Ultralytics is not installed. Install it with `pip install ultralytics`.")

    if not model_path.exists():
        raise FileNotFoundError(f"Model weights not found at {model_path}")

    logger.info("Loading YOLO model from %s", model_path)
    return YOLO(str(model_path))


def open_stream(
    source: Union[int, str],
    width: int,
    height: int,
) -> "cv2.VideoCapture":  # type: ignore[name-defined]
    if cv2 is None:
        raise RuntimeError("OpenCV is not available. Install it with `pip install opencv-python`.")

    capture = cv2.VideoCapture(source)
    if not capture.isOpened():
        raise RuntimeError(f"Unable to open video source {source}")

    if isinstance(source, int):
        capture.set(cv2.CAP_PROP_FRAME_WIDTH, float(width))
        capture.set(cv2.CAP_PROP_FRAME_HEIGHT, float(height))
    return capture


def acquire_stream(system_cfg: Dict[str, Any], logger: logging.Logger) -> "cv2.VideoCapture":  # type: ignore[name-defined]
    source: Union[int, str]
    width = int(system_cfg["frame_width"])
    height = int(system_cfg["frame_height"])

    if system_cfg.get("video_source"):
        source = system_cfg["video_source"]
        logger.info("Opening video source at %s", source)
        return open_stream(source=source, width=width, height=height)

    source = int(system_cfg["camera_index"])
    logger.info("Opening camera index %s", source)

    try:
        return open_stream(source=source, width=width, height=height)
    except RuntimeError as exc:
        demo_path = system_cfg.get("demo_video")
        if demo_path and Path(demo_path).exists():
            logger.warning("%s. Falling back to demo video at %s", exc, demo_path)
            return open_stream(source=demo_path, width=width, height=height)
        raise


def run_inference(
    model: "YOLO",  # type: ignore[name-defined]
    frame,
    targets: Iterable[str],
    min_conf: float,
    annotate: bool,
) -> Tuple[List[Detection], Optional[object]]:
    results = model(frame, verbose=False)
    if not results:
        return [], frame if annotate else None

    result = results[0]
    names = result.names or model.names or {}
    allowed = set(targets) if targets else set(names.values())

    filtered: List[Detection] = []
    for box in result.boxes:
        cls_id = int(box.cls)
        label = names.get(cls_id, str(cls_id))
        confidence = float(box.conf)
        if label in allowed and confidence >= min_conf:
            filtered.append((label, confidence))

    annotated = result.plot() if annotate else None
    return filtered, annotated


def emit_json_log(
    logger: logging.Logger,
    detections: List[Detection],
    indent: Optional[int],
    use_utc: bool,
    media_time: Optional[float] = None,
    first_seen: Optional[List[Optional[float]]] = None,
) -> str:
    timestamp = datetime.now(timezone.utc).isoformat() if use_utc else datetime.now().isoformat()
    payload = {
        "timestamp": timestamp,
        "objects_detected": [label for label, _ in detections],
        "count": len(detections),
        "confidence": [round(score, 3) for _, score in detections],
    }
    if media_time is not None:
        payload["video_time_sec"] = round(media_time, 3)
    if first_seen:
        payload["first_seen_video_sec"] = [
            round(value, 3) if value is not None else None for value in first_seen
        ]
    message = json.dumps(payload, indent=indent)
    logger.info(message)
    return timestamp


def maybe_save_frame(output_dir: Path, timestamp: str, frame) -> None:
    if cv2 is None:
        return
    output_dir.mkdir(parents=True, exist_ok=True)
    filename = output_dir / f"frame_{timestamp.replace(':', '-')}.jpg"
    cv2.imwrite(str(filename), frame)


def setup_alerts(alert_cfg: Dict[str, object], logger: logging.Logger):
    if not alert_cfg.get("enabled", False):
        return None

    try:
        from gpiozero import LED  # type: ignore
    except ImportError:  # pragma: no cover - optional dependency guard
        logger.warning("GPIO alerts requested but gpiozero is not installed; disabling alerts.")
        return None

    pin = int(alert_cfg.get("gpio_pin", 17))
    active_high = bool(alert_cfg.get("active_high", True))
    led = LED(pin=pin, active_high=active_high)
    logger.info("GPIO alerts ready on pin %s", pin)
    return led


def trigger_alert(led, flash_ms: int) -> None:
    if led is None:
        return

    # gpiozero's blink runs in the background when background=True.
    blink_seconds = flash_ms / 1000.0
    led.blink(on_time=blink_seconds, off_time=blink_seconds, n=1, background=True)


def run(config: Dict[str, object], logger: logging.Logger) -> None:
    if config["detection"]["backend"] != "yolov8":
        raise ValueError("YOLO pipeline requires detection.backend to be 'yolov8'")

    system_cfg = config["system"]
    detection_cfg = config["detection"]
    logging_cfg = config["logging"]
    alert_cfg = config["alerts"]

    yolo_path = detection_cfg.get("yolov8_model_path") or detection_cfg["model_path"]
    model = load_model(Path(yolo_path), logger)  # type: ignore[arg-type]
    camera = acquire_stream(system_cfg, logger)

    alert_led = setup_alerts(alert_cfg, logger)

    display_enabled = bool(system_cfg["display"]) and not bool(system_cfg["headless"])
    save_frames = bool(system_cfg["save_annotated"])
    output_dir = Path(system_cfg["annotated_output_dir"])
    min_conf = float(detection_cfg["confidence_threshold"])
    targets = detection_cfg["targets"]
    first_seen_map: Dict[str, float] = {}

    logger.info("Starting detection loop. Press 'q' to quit.")
    try:
        while True:
            grabbed, frame = camera.read()
            if not grabbed:
                logger.warning("Could not read frame from camera; exiting.")
                break

            media_time: Optional[float] = None
            if cv2 is not None:
                pos_msec = camera.get(cv2.CAP_PROP_POS_MSEC)
                if pos_msec and pos_msec > 0:
                    media_time = float(pos_msec) / 1000.0

            detections, annotated = run_inference(
                model=model,
                frame=frame,
                targets=targets,
                min_conf=min_conf,
                annotate=display_enabled or save_frames,
            )

            if detections:
                first_seen_list: Optional[List[Optional[float]]] = None
                if media_time is not None:
                    first_seen_list = []
                    for label, _ in detections:
                        if label not in first_seen_map:
                            first_seen_map[label] = media_time
                        first_seen_list.append(first_seen_map[label])

                timestamp = emit_json_log(
                    logger=logger,
                    detections=detections,
                    indent=logging_cfg["json_indent"],
                    use_utc=logging_cfg["utc"],
                    media_time=media_time,
                    first_seen=first_seen_list,
                )
                trigger_alert(
                    alert_led,
                    flash_ms=int(alert_cfg.get("flash_duration_ms", 500)),
                )
                if save_frames and annotated is not None:
                    maybe_save_frame(output_dir, timestamp, annotated)

            if display_enabled and cv2 is not None and annotated is not None:
                cv2.imshow("Edge Vision", annotated)
                if (cv2.waitKey(1) & 0xFF) == ord("q"):
                    break

    except KeyboardInterrupt:
        logger.info("Interrupted, shutting down.")
    finally:
        camera.release()
        if cv2 is not None:
            cv2.destroyAllWindows()
        if alert_led is not None:
            alert_led.close()
        logger.info("Edge Vision stopped.")
