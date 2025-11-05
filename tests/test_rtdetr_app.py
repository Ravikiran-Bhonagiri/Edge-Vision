from edge_vision import rtdetr_app


class DummyBox:
    def __init__(self, cls_id: int, conf: float) -> None:
        self.cls = cls_id
        self.conf = conf


class DummyResult:
    def __init__(self) -> None:
        self.names = {0: "person", 1: "dog"}
        self.boxes = [DummyBox(0, 0.92), DummyBox(1, 0.4)]

    def plot(self):
        return "annotated"


class DummyModel:
    names = {0: "person", 1: "dog"}

    def __call__(self, frame, verbose=False):
        return [DummyResult()]


def test_rtdetr_run_inference_filters_targets() -> None:
    detections, annotated = rtdetr_app.run_inference(
        model=DummyModel(),
        frame="frame",
        targets=["person"],
        min_conf=0.5,
        annotate=True,
    )

    assert detections == [("person", 0.92)]
    assert annotated == "annotated"
