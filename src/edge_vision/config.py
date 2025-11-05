"""Simplified configuration helpers returning plain dictionaries."""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Any, Dict, Optional

import yaml


DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "default.yaml"


DEFAULTS: Dict[str, Any] = {
    "system": {
        "camera_index": 0,
        "frame_width": 1280,
        "frame_height": 720,
        "display": True,
        "headless": False,
        "save_annotated": False,
        "annotated_output_dir": "../data/annotated",
        "video_source": None,
        "demo_video": "../data/samples/humans-10s.mp4",
        "camera_backend": "opencv",
    },
    "detection": {
        "backend": "yolov8",
        "model_path": "../models/yolov8n.pt",
        "yolov8_model_path": "../models/yolov8n.pt",
        "rtdetr_model_path": "../models/rtdetr-l.pt",
        "targets": ["person", "dog", "cat", "cow", "horse", "sheep"],
        "confidence_threshold": 0.5,
    },
    "logging": {
        "level": "INFO",
        "json_indent": None,
        "utc": True,
    },
    "alerts": {
        "enabled": False,
        "gpio_pin": 17,
        "active_high": True,
        "flash_duration_ms": 500,
    },
}


def _merge(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            base[key] = _merge(base.get(key, {}), value)
        else:
            base[key] = value
    return base


def _normalise_paths(config: Dict[str, Any], base_dir: Path) -> None:
    system = config["system"]
    detection = config["detection"]
    system["annotated_output_dir"] = str(_resolve_path(system["annotated_output_dir"], base_dir))
    if system.get("video_source"):
        system["video_source"] = str(_resolve_path(system["video_source"], base_dir))
    if system.get("demo_video"):
        system["demo_video"] = str(_resolve_path(system["demo_video"], base_dir))
    detection["model_path"] = str(_resolve_path(detection["model_path"], base_dir))
    if detection.get("yolov8_model_path"):
        detection["yolov8_model_path"] = str(_resolve_path(detection["yolov8_model_path"], base_dir))
    if detection.get("rtdetr_model_path"):
        detection["rtdetr_model_path"] = str(_resolve_path(detection["rtdetr_model_path"], base_dir))


def _resolve_path(path_like: str, base_dir: Path) -> Path:
    path = Path(path_like)
    if not path.is_absolute():
        path = (base_dir / path).resolve()
    return path


def load_config(path: Optional[Path | str] = None) -> Dict[str, Any]:
    """Return configuration as a nested dictionary."""
    config_path = Path(path) if path else DEFAULT_CONFIG_PATH
    if not config_path.exists():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")

    raw = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    config = deepcopy(DEFAULTS)
    _merge(config, raw)
    _normalise_paths(config, config_path.parent)
    detection_backend = str(config["detection"].get("backend", "yolov8")).lower()
    config["detection"]["backend"] = detection_backend
    camera_backend = str(config["system"].get("camera_backend", "opencv")).lower()
    config["system"]["camera_backend"] = camera_backend
    return config
