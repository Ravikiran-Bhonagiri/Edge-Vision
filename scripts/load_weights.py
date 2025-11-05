#!/usr/bin/env python3
"""Quick helper script to verify YOLO weights with Ultralytics."""

from __future__ import annotations

from pathlib import Path

try:
    from ultralytics import RTDETR, YOLO  # type: ignore
except ImportError:  # pragma: no cover - optional dependency guard
    YOLO = None  # type: ignore
    RTDETR = None  # type: ignore

from edge_vision.config import load_config
from edge_vision.utils.logger import setup_logger


def main() -> int:
    config = load_config()
    logger = setup_logger("INFO")

    backend = config["detection"]["backend"]
    if backend == "rtdetr":
        weights = Path(config["detection"]["rtdetr_model_path"])
        logger.info("Using RT-DETR weights at %s", weights)
        if RTDETR is None:
            raise RuntimeError("Ultralytics RT-DETR is unavailable. Install `ultralytics`.")
        model = RTDETR(str(weights))
    else:
        weights = Path(
            config["detection"].get("yolov8_model_path") or config["detection"]["model_path"]
        )
        logger.info("Using YOLO weights at %s", weights)
        if YOLO is None:
            raise RuntimeError("Ultralytics YOLO is unavailable. Install `ultralytics`.")
        model = YOLO(str(weights))

    logger.info("Loaded %s model with %d classes.", backend.upper(), len(model.names))
    logger.debug("Class map: %s", model.names)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
