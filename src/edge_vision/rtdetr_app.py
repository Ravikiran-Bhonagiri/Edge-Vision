"""RT-DETR pipeline for the Edge Vision application."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

try:
    from ultralytics import RTDETR  # type: ignore
except ImportError:  # pragma: no cover - optional dependency guard
    RTDETR = None  # type: ignore

from .app import (
    Detection,
    acquire_stream,
    emit_json_log,
    maybe_save_frame,
    setup_alerts,
    trigger_alert,
)


class RTDETRError(RuntimeError):
    """Raised when RT-DETR cannot be initialised or executed."""


def load_model(model_path: Path, logger: logging.Logger) -> "RTDETR":  # type: ignore[name-defined]
    if RTDETR is None:
        raise RTDETRError("Ultralytics RT-DETR is not installed. Run `pip install ultralytics`.")

    if not model_path.exists():
        raise FileNotFoundError(f"RT-DETR weights not found at {model_path}")

    logger.info("Loading RT-DETR model from %s", model_path)
    return RTDETR(str(model_path))


def run_inference(
    model: "RTDETR",  # type: ignore[name-defined]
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

    detections: List[Detection] = []
    for box in result.boxes:
        cls_id = int(box.cls)
        label = names.get(cls_id, str(cls_id))
        confidence = float(box.conf)
        if label in allowed and confidence >= min_conf:
            detections.append((label, confidence))

    annotated = result.plot() if annotate else None
    return detections, annotated


def run(config: Dict[str, object], logger: logging.Logger) -> None:
    if config["detection"]["backend"] != "rtdetr":
        raise ValueError("RT-DETR pipeline requires detection.backend to be 'rtdetr'")

    system_cfg = config["system"]
    detection_cfg = config["detection"]
    logging_cfg = config["logging"]
    alert_cfg = config["alerts"]

    model = load_model(Path(detection_cfg["rtdetr_model_path"]), logger)  # type: ignore[arg-type]
    camera = acquire_stream(system_cfg, logger)
    alert_led = setup_alerts(alert_cfg, logger)

    display_enabled = bool(system_cfg["display"]) and not bool(system_cfg["headless"])
    save_frames = bool(system_cfg["save_annotated"])
    output_dir = Path(system_cfg["annotated_output_dir"])
    min_conf = float(detection_cfg["confidence_threshold"])
    targets = detection_cfg["targets"]
    first_seen_map: Dict[str, float] = {}

    logger.info("Starting RT-DETR detection loop. Press 'q' to quit.")
    try:
        while True:
            grabbed, frame = camera.read()
            if not grabbed:
                logger.warning("Could not read frame from source; exiting.")
                break

            media_time: Optional[float] = None
            try:
                import cv2  # type: ignore

                pos_msec = camera.get(cv2.CAP_PROP_POS_MSEC)
                if pos_msec and pos_msec > 0:
                    media_time = float(pos_msec) / 1000.0
            except ImportError:  # pragma: no cover - optional dependency guard
                media_time = None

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

            if display_enabled and annotated is not None:
                try:
                    import cv2  # type: ignore
                except ImportError:  # pragma: no cover - optional dependency guard
                    logger.warning("OpenCV display support missing; skipping window output.")
                    break

                cv2.imshow("Edge Vision - RT-DETR", annotated)
                if (cv2.waitKey(1) & 0xFF) == ord("q"):
                    break

    except KeyboardInterrupt:
        logger.info("Interrupted, shutting down RT-DETR loop.")
    finally:
        camera.release()
        try:
            import cv2  # type: ignore

            cv2.destroyAllWindows()
        except ImportError:  # pragma: no cover - optional dependency guard
            pass
        if alert_led is not None:
            alert_led.close()
        logger.info("RT-DETR pipeline stopped.")


__all__ = ["run", "run_inference", "load_model", "RTDETRError"]
