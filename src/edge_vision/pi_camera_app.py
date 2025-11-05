"""Picamera2-powered pipeline for Raspberry Pi 5 devices."""

from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Dict, List, Optional

try:
    import cv2  # type: ignore
except ImportError:  # pragma: no cover - optional dependency guard
    cv2 = None  # type: ignore

try:  # pragma: no cover - optional dependency guard
    from picamera2 import Picamera2
except ImportError:  # pragma: no cover - optional dependency guard
    Picamera2 = None  # type: ignore

from .app import (
    Detection,
    emit_json_log,
    maybe_save_frame,
    setup_alerts,
    trigger_alert,
)
from .rtdetr_app import run_inference as rtdetr_inference
from .rtdetr_app import load_model as load_rtdetr_model
from .app import run_inference as yolo_inference
from .app import load_model as load_yolo_model


class PiCameraError(RuntimeError):
    """Raised when Picamera2 cannot be initialised or used."""


class PiCameraStream:
    """Thin wrapper around Picamera2 for frame capture."""

    def __init__(self, width: int, height: int) -> None:
        self.width = width
        self.height = height
        self._picam: Optional["Picamera2"] = None  # type: ignore[name-defined]
        self._start_time: Optional[float] = None

    def open(self) -> None:
        if Picamera2 is None:  # pragma: no cover - optional dependency guard
            raise PiCameraError(
                "Picamera2 is not installed. Install it on Raspberry Pi OS via `sudo apt install -y python3-picamera2`."
            )

        self._picam = Picamera2()  # type: ignore[call-arg]
        config = self._picam.create_video_configuration(
            {"size": (self.width, self.height)}, buffer_count=2
        )
        self._picam.configure(config)
        self._picam.start()
        self._start_time = time.perf_counter()

    def read(self) -> tuple["cv2.Mat", Optional[float]]:  # type: ignore[name-defined]
        if self._picam is None:
            raise PiCameraError("PiCameraStream has not been opened.")

        frame = self._picam.capture_array()  # RGB array
        if cv2 is None:  # pragma: no cover - optional dependency guard
            raise PiCameraError("OpenCV is required for PiCamera pipeline.")
        bgr_frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
        media_time = None
        if self._start_time is not None:
            media_time = time.perf_counter() - self._start_time
        return bgr_frame, media_time

    def close(self) -> None:
        if self._picam is not None:
            self._picam.stop()
            self._picam.close()
            self._picam = None


def run(config: Dict[str, object], logger: logging.Logger) -> None:
    """Run the Raspberry Pi specific pipeline."""
    if config["system"]["camera_backend"] != "pi":
        raise ValueError("Pi camera pipeline requires system.camera_backend to be 'pi'.")

    if cv2 is None:  # pragma: no cover - optional dependency guard
        raise PiCameraError("OpenCV is required to run the Pi camera pipeline.")

    system_cfg = config["system"]
    detection_cfg = config["detection"]
    logging_cfg = config["logging"]
    alert_cfg = config["alerts"]

    width = int(system_cfg["frame_width"])
    height = int(system_cfg["frame_height"])
    targets = detection_cfg["targets"]
    min_conf = float(detection_cfg["confidence_threshold"])
    display_enabled = bool(system_cfg["display"]) and not bool(system_cfg["headless"])
    save_frames = bool(system_cfg["save_annotated"])
    annotate_frames = display_enabled or save_frames
    output_dir = Path(system_cfg["annotated_output_dir"])

    # Load the requested detector
    backend = detection_cfg["backend"]
    if backend == "rtdetr":
        model = load_rtdetr_model(Path(detection_cfg["rtdetr_model_path"]), logger)  # type: ignore[arg-type]
        inference_fn = rtdetr_inference
    else:
        yolo_path = detection_cfg.get("yolov8_model_path") or detection_cfg["model_path"]
        model = load_yolo_model(Path(yolo_path), logger)  # type: ignore[arg-type]
        inference_fn = yolo_inference

    stream = PiCameraStream(width=width, height=height)
    stream.open()

    alert_led = setup_alerts(alert_cfg, logger)
    first_seen: Dict[str, float] = {}

    logger.info("Starting Raspberry Pi camera detection loop. Press 'q' to quit.")
    try:
        while True:
            frame, media_time = stream.read()
            detections, annotated = inference_fn(
                model=model,
                frame=frame,
                targets=targets,
                min_conf=min_conf,
                annotate=annotate_frames,
            )

            if detections:
                first_seen_list: Optional[List[Optional[float]]] = None
                if media_time is not None:
                    first_seen_list = []
                    for label, _ in detections:
                        if label not in first_seen:
                            first_seen[label] = media_time
                        first_seen_list.append(first_seen[label])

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

            if display_enabled:
                frame_to_show = annotated if annotated is not None else frame
                cv2.imshow("Edge Vision - Pi Camera", frame_to_show)
                if (cv2.waitKey(1) & 0xFF) == ord("q"):
                    break

    except KeyboardInterrupt:
        logger.info("Interrupted, shutting down Pi camera loop.")
    finally:
        stream.close()
        if cv2 is not None:
            cv2.destroyAllWindows()
        if alert_led is not None:
            alert_led.close()
        logger.info("Pi camera pipeline stopped.")


__all__ = ["run", "PiCameraError", "PiCameraStream"]
