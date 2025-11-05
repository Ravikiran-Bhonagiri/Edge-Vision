from argparse import Namespace

from edge_vision.cli import apply_overrides
from edge_vision.config import load_config


def test_apply_overrides_updates_config_flags() -> None:
    config = load_config()
    args = Namespace(
        headless=True,
        no_alerts=True,
        log_level="debug",
        save_annotated=True,
        profile=True,
        video="sample.mp4",
        backend="rtdetr",
        camera_backend="pi",
    )

    apply_overrides(config, args)

    assert config["system"]["headless"] is True
    assert config["system"]["display"] is False
    assert config["alerts"]["enabled"] is False
    assert config["logging"]["level"] == "DEBUG"
    assert config["system"]["save_annotated"] is True
    assert config["profiling"]["enabled"] is True
    assert config["system"]["video_source"] == "sample.mp4"
    assert config["detection"]["backend"] == "rtdetr"
    assert config["system"]["camera_backend"] == "opencv"
