from __future__ import annotations

from pathlib import Path
from urllib.request import urlopen


def ensure_model_file(path: str | Path, url: str, auto_download: bool) -> Path:
    model_path = Path(path)
    if model_path.exists():
        return model_path

    if not auto_download:
        raise FileNotFoundError(
            f"MediaPipe model not found at {model_path}. "
            "Enable auto_download_model or download it manually."
        )

    model_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = model_path.with_suffix(model_path.suffix + ".download")
    print(f"Downloading MediaPipe hand model to {model_path}...")
    with urlopen(url, timeout=60) as response:
        data = response.read()
    temp_path.write_bytes(data)
    temp_path.replace(model_path)
    return model_path

