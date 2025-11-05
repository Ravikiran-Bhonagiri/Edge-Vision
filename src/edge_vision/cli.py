"""Command-line entrypoint for the Edge Vision application."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from . import get_version
from .app import run as run_app
from .config import load_config
from .utils.logger import setup_logger


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="edge-vision",
        description="Real-time Edge Vision Detection System powered by YOLOv8.",
    )
    parser.add_argument(
        "-c",
        "--config",
        dest="config_path",
        type=Path,
        default=None,
        help="Path to configuration YAML (defaults to config/default.yaml).",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Disable all display windows regardless of configuration.",
    )
    parser.add_argument(
        "--no-alerts",
        action="store_true",
        help="Disable GPIO alerts even if enabled in configuration.",
    )
    parser.add_argument(
        "--log-level",
        type=str,
        default=None,
        help="Override logging level (CRITICAL, ERROR, WARNING, INFO, DEBUG).",
    )
    parser.add_argument(
        "--save-annotated",
        action="store_true",
        help="Persist annotated frames irrespective of configuration.",
    )
    parser.add_argument(
        "--profile",
        action="store_true",
        help="Enable FPS profiling output.",
    )
    parser.add_argument(
        "--camera-backend",
        type=str,
        choices=["opencv", "pi"],
        default=None,
        help="Select the camera backend to use (opencv=default camera/video, pi=Picamera2).",
    )
    parser.add_argument(
        "--backend",
        type=str,
        choices=["yolov8", "rtdetr"],
        default=None,
        help="Select the detection backend to run.",
    )
    parser.add_argument(
        "--video",
        type=str,
        default=None,
        help="Path to a video file to use instead of the default camera.",
    )
    parser.add_argument("--version", action="store_true", help="Show application version and exit.")
    return parser.parse_args(argv)


def apply_overrides(config: dict, args: argparse.Namespace) -> None:
    if args.headless:
        config["system"]["headless"] = True
        config["system"]["display"] = False

    if args.no_alerts:
        config["alerts"]["enabled"] = False

    if args.log_level:
        config["logging"]["level"] = args.log_level.upper()

    if args.save_annotated:
        config["system"]["save_annotated"] = True

    if args.profile:
        # Profiling not part of the simplified loop, but keep flag for future use.
        config.setdefault("profiling", {})["enabled"] = True

    if args.backend:
        config["detection"]["backend"] = args.backend.lower()

    if args.camera_backend:
        config["system"]["camera_backend"] = args.camera_backend.lower()

    if args.video:
        config["system"]["video_source"] = args.video
        config["system"]["camera_index"] = 0
        config["system"]["camera_backend"] = "opencv"


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])

    if args.version:
        print(get_version())
        return 0

    config = load_config(args.config_path)
    apply_overrides(config, args)

    logger = setup_logger(config["logging"]["level"])  # type: ignore[arg-type]
    if config["logging"]["level"] == "DEBUG":
        logging.getLogger("ultralytics").setLevel(logging.WARNING)

    camera_backend = config["system"].get("camera_backend", "opencv")
    if config["system"].get("video_source"):
        camera_backend = "opencv"

    if camera_backend == "pi":
        from .pi_camera_app import run as run_pi_camera

        run_pi_camera(config=config, logger=logger)
        return 0

    backend = config["detection"]["backend"]
    if backend == "rtdetr":
        from .rtdetr_app import run as run_rtdetr

        run_rtdetr(config=config, logger=logger)
    else:
        run_app(config=config, logger=logger)
    return 0


if __name__ == "__main__":  # pragma: no cover - CLI entrypoint
    raise SystemExit(main())
