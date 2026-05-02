from __future__ import annotations

import argparse

from .app import GestureMouseApp
from .calibration import run_calibration
from .config import load_config
from .doctor import run_doctor


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    config = load_config(args.config)

    if args.command == "doctor":
        return run_doctor(config)
    if args.command == "calibrate":
        return run_calibration(config, args.config)
    if args.command == "run":
        app = GestureMouseApp(config, config_path=args.config, show_overlay=not args.no_overlay)
        return app.run()

    parser.print_help()
    return 2


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="hand-gesture-mouse",
        description="Control the mouse with a webcam and hand gestures.",
    )
    parser.add_argument(
        "--config",
        default="config.json",
        help="Path to the JSON config file.",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("doctor", help="Check dependencies and device access.")
    subparsers.add_parser("calibrate", help="Tune and save the active camera area.")

    run_parser = subparsers.add_parser("run", help="Start gesture mouse control.")
    run_parser.add_argument(
        "--no-overlay",
        action="store_true",
        help="Run without the OpenCV preview window.",
    )
    return parser
