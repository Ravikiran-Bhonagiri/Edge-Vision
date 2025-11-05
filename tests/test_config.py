from pathlib import Path

from edge_vision.config import DEFAULTS, load_config


def test_load_config_defaults() -> None:
    config = load_config()
    assert config["system"]["camera_index"] == DEFAULTS["system"]["camera_index"]
    assert config["detection"]["confidence_threshold"] == DEFAULTS["detection"]["confidence_threshold"]
    assert "person" in config["detection"]["targets"]
    assert config["logging"]["level"] == DEFAULTS["logging"]["level"]
    assert config["detection"]["backend"] == "yolov8"
    assert Path(config["detection"]["model_path"]).is_absolute()
    assert Path(config["detection"]["yolov8_model_path"]).is_absolute()
    assert Path(config["detection"]["rtdetr_model_path"]).is_absolute()
    assert config["system"]["video_source"] is None
    assert Path(config["system"]["demo_video"]).is_absolute()
    assert config["system"]["camera_backend"] == "opencv"
