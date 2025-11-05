#!/usr/bin/env python3
"""Generate trimmed sample videos aligned with the detection tasks."""

from __future__ import annotations

import argparse
from pathlib import Path

import cv2


def trim_video(input_path: Path, output_path: Path, seconds: float) -> None:
    capture = cv2.VideoCapture(str(input_path))
    if not capture.isOpened():
        raise RuntimeError(f"Unable to open {input_path}")

    fps = capture.get(cv2.CAP_PROP_FPS) or 30.0
    total_frames = int(capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    frames_required = int(fps * seconds)

    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    writer = cv2.VideoWriter(
        str(output_path),
        cv2.VideoWriter_fourcc(*"mp4v"),
        fps,
        (width, height),
    )

    written = 0
    while written < frames_required:
        ret, frame = capture.read()
        if not ret:
            break
        writer.write(frame)
        written += 1

    writer.release()
    capture.release()

    if written == 0:
        raise RuntimeError(f"No frames written to {output_path}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Create 5/10/20/30 second sample clips.")
    parser.add_argument(
        "--humans-src",
        type=Path,
        default=Path("data/source_videos/face-demographics-walking.mp4"),
        help="Source video containing people.",
    )
    parser.add_argument(
        "--traffic-src",
        type=Path,
        default=Path("data/source_videos/person-bicycle-car-detection.mp4"),
        help="Source video containing people and vehicles.",
    )
    parser.add_argument(
        "--animals-src",
        type=Path,
        default=Path("data/source_videos/big-buck-bunny.mp4"),
        help="Source video containing animals.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("data/samples"),
        help="Directory to place generated clips.",
    )
    args = parser.parse_args()

    outputs = [
        (args.humans_src, args.output_dir / "humans-5s.mp4", 5),
        (args.humans_src, args.output_dir / "humans-10s.mp4", 10),
        (args.traffic_src, args.output_dir / "humans-vehicles-20s.mp4", 20),
        (args.animals_src, args.output_dir / "animals-30s.mp4", 30),
    ]

    for src, dst, seconds in outputs:
        print(f"Creating {dst} from {src} ({seconds}s)...")
        trim_video(src, dst, seconds)

    print("Sample clips generated successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
