from __future__ import annotations

import importlib
import platform
import sys

from .config import AppConfig
from .model_asset import ensure_model_file


def run_doctor(config: AppConfig) -> int:
    checks = [
        _check_python(),
        _check_import("cv2", "opencv-python"),
        _check_import("mediapipe", "mediapipe"),
        _check_import("pyautogui", "pyautogui"),
        _check_import("pynput", "pynput"),
        _check_model(config),
        _check_camera(config.camera.index),
        _check_screen(),
    ]
    print()
    failed = [check for check in checks if not check]
    if failed:
        print("Doctor result: failed")
        return 1
    print("Doctor result: passed")
    return 0


def _check_python() -> bool:
    version = platform.python_version()
    ok = sys.version_info >= (3, 10)
    _print_check("Python >= 3.10", ok, version)
    return ok


def _check_import(module_name: str, package_name: str) -> bool:
    try:
        module = importlib.import_module(module_name)
    except Exception as exc:
        _print_check(package_name, False, str(exc))
        return False
    version = getattr(module, "__version__", "installed")
    _print_check(package_name, True, str(version))
    return True


def _check_camera(index: int) -> bool:
    try:
        import cv2

        backend = cv2.CAP_DSHOW if hasattr(cv2, "CAP_DSHOW") else 0
        cap = cv2.VideoCapture(index, backend)
        ok = cap.isOpened()
        if ok:
            ok, _ = cap.read()
        cap.release()
    except Exception as exc:
        _print_check("Camera access", False, str(exc))
        return False
    _print_check("Camera access", ok, f"index {index}")
    return bool(ok)


def _check_model(config: AppConfig) -> bool:
    try:
        model_path = ensure_model_file(
            config.tracking.model_path,
            config.tracking.model_url,
            config.tracking.auto_download_model,
        )
    except Exception as exc:
        _print_check("Hand model", False, str(exc))
        return False
    _print_check("Hand model", True, str(model_path))
    return True


def _check_screen() -> bool:
    try:
        import pyautogui

        size = pyautogui.size()
        detail = f"{size.width}x{size.height}"
    except Exception as exc:
        _print_check("Screen control", False, str(exc))
        return False
    _print_check("Screen control", True, detail)
    return True


def _print_check(name: str, ok: bool, detail: str) -> None:
    status = "OK" if ok else "FAIL"
    print(f"[{status}] {name}: {detail}")
