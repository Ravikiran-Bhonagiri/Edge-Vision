import io
import logging

from edge_vision import app


class DummyBox:
    def __init__(self, cls_id: int, conf: float) -> None:
        self.cls = cls_id
        self.conf = conf


class DummyResult:
    def __init__(self) -> None:
        self.names = {0: "person", 1: "dog"}
        self.boxes = [DummyBox(0, 0.9), DummyBox(1, 0.4)]

    def plot(self):
        return "annotated-frame"


class DummyModel:
    names = {0: "person", 1: "dog"}

    def __call__(self, frame, verbose=False):
        return [DummyResult()]


def test_run_inference_filters_by_target() -> None:
    detections, annotated = app.run_inference(
        model=DummyModel(),
        frame="frame",
        targets=["person"],
        min_conf=0.5,
        annotate=True,
    )

    assert detections == [("person", 0.9)]
    assert annotated == "annotated-frame"


def test_emit_json_log_outputs_expected_payload() -> None:
    stream = io.StringIO()
    logger = logging.getLogger("edge_vision_test_logger")
    logger.handlers.clear()
    logger.addHandler(logging.StreamHandler(stream))
    logger.setLevel(logging.INFO)

    detections = [("person", 0.95)]
    timestamp = app.emit_json_log(
        logger,
        detections,
        indent=None,
        use_utc=True,
        media_time=5.1234,
        first_seen=[5.1234],
    )
    logged = stream.getvalue().strip()

    assert timestamp in logged
    assert '"objects_detected": ["person"]' in logged
    assert '"video_time_sec": 5.123' in logged
    assert '"first_seen_video_sec": [5.123]' in logged
