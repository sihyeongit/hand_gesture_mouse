# Hand Gesture Mouse

Control the Windows mouse pointer with a laptop webcam and one hand. The app uses
OpenCV for camera input, MediaPipe Hand Landmarker for landmark detection, and
Pynput for low-latency OS mouse events. PyAutoGUI remains installed as a
fallback/diagnostic dependency.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install -e .
```

## Commands

```powershell
python main.py doctor
python main.py calibrate
python main.py run
```

After installing the package, the same commands are also available as:

```powershell
hand-gesture-mouse doctor
hand-gesture-mouse calibrate
hand-gesture-mouse run
```

`doctor` checks imports, camera access, and mouse-control access. `calibrate`
opens the webcam preview and lets you adjust the active control area. `run`
starts gesture control.

The first `doctor`, `calibrate`, or `run` command may download Google's
MediaPipe `hand_landmarker.task` model into `models/`.

## Gestures

| Gesture | Action |
| --- | --- |
| Move index fingertip | Move cursor |
| Thumb + index pinch, then release | Left click |
| Thumb + middle pinch, then release | Right click |
| Thumb + index + middle pinch, then release | Double click |
| Hold thumb + index pinch for 0.4 seconds | Start drag |
| Release thumb + index after drag starts | End drag |
| Index and middle extended, move hand up/down | Scroll |
| Hold a fist for 0.8 seconds | Pause or resume mouse input |
| `p` key in preview window | Pause or resume mouse input |

Hold a fist for 0.8 seconds to pause/resume without touching the keyboard.
Press `p` in the preview window for keyboard pause/resume. Press `q` or `Esc`
to quit.

## Runtime Controls

While the `run` preview window is focused:

| Key | Action |
| --- | --- |
| `+` or `=` | Increase cursor sensitivity immediately |
| `-` or `_` | Decrease cursor sensitivity immediately |
| `0` | Reset sensitivity to `1.0` |
| `s` | Save the current sensitivity to `config.json` |
| `p` | Pause or resume mouse input |
| `q` or `Esc` | Quit |

## Calibration

During calibration:

| Key | Action |
| --- | --- |
| `+` or `=` | Shrink the active area |
| `-` or `_` | Expand the active area |
| `r` | Reset active area |
| `s` | Save to `config.json` |
| `q` or `Esc` | Quit without saving |

Use a well-lit room and keep your hand roughly 40-80 cm from the camera. The
green rectangle in the preview is mapped to the whole screen.

## Configuration

Edit `config.json` to tune behavior:

- `camera.index`: webcam index.
- `mapping.cursor_anchor`: cursor tracking point. `palm_center` averages the
  palm-side knuckles and is the most stable default for clicking.
- `mapping.lock_cursor_while_scrolling`: keep this `false` if the pointer feels
  like it freezes after gestures.
- `mapping.pinch_smoothing_alpha`: stronger cursor smoothing while pinch
  gestures are active.
- `mapping.active_area`: normalized camera region mapped to the screen.
- `tracking.model_path`: local MediaPipe Hand Landmarker model file.
- `tracking.auto_download_model`: downloads the model if it is missing.
- `mapping.smoothing_alpha`: higher means faster cursor response, lower means
  smoother movement.
- `gestures.pinch_threshold`: lower requires a tighter pinch.
- `gestures.left_click_cooldown_sec`: short debounce for fast double-click
  prevention on repeated left-click pinches.
- `gestures.double_click_cooldown_sec`: debounce for thumb+index+middle
  double-click gestures.
- `gestures.click_cooldown_sec`: debounce for other click-like gestures.
- `gestures.pause_gesture_enabled`: enables a deliberate hand gesture for
  pause/resume.
- `gestures.pause_gesture`: `fist` pauses/resumes when all four fingers are
  folded for `pause_hold_sec`.
- `mouse.backend`: defaults to `pynput` to avoid click actions stalling the
  camera loop.
- `mouse.failsafe`: keeps PyAutoGUI's screen-corner failsafe enabled.

## Tests

```powershell
python -m unittest discover -s tests
```

The unit tests cover coordinate mapping, smoothing, and gesture state-machine
behavior without requiring a camera.
