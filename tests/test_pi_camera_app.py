import pytest

from edge_vision import pi_camera_app
from edge_vision.config import load_config


def test_pi_camera_stream_requires_picamera() -> None:
    stream = pi_camera_app.PiCameraStream(width=640, height=480)
    with pytest.raises(pi_camera_app.PiCameraError):
        stream.open()


def test_pi_run_requires_pi_backend() -> None:
    config = load_config()
    config["system"]["camera_backend"] = "opencv"
    with pytest.raises(ValueError):
        pi_camera_app.run(config=config, logger=None)  # type: ignore[arg-type]
