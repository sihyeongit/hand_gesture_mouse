from __future__ import annotations

import ctypes

from .config import MouseConfig
from .types import GestureEvent, GestureNames


class MouseController:
    def __init__(self, config: MouseConfig) -> None:
        self._config = config
        self._backend = config.backend.lower()
        self.dragging = False
        if self._backend == "pyautogui":
            self._init_pyautogui(config)
        else:
            self._init_pynput()

    def _init_pynput(self) -> None:
        from pynput.mouse import Button, Controller

        self._button = Button
        self._controller = Controller()
        self._pyautogui = None

    def _init_pyautogui(self, config: MouseConfig) -> None:
        import pyautogui

        self._button = None
        self._controller = None
        self._pyautogui = pyautogui
        pyautogui.FAILSAFE = config.failsafe
        pyautogui.PAUSE = 0

    @property
    def screen_size(self) -> tuple[int, int]:
        if self._pyautogui is not None:
            size = self._pyautogui.size()
            return int(size.width), int(size.height)

        user32 = ctypes.windll.user32
        return int(user32.GetSystemMetrics(0)), int(user32.GetSystemMetrics(1))

    def move_to(self, x: int, y: int) -> None:
        if self._pyautogui is not None:
            self._pyautogui.moveTo(x, y, duration=self._config.move_duration_sec)
            return
        self._controller.position = (int(x), int(y))

    def apply(self, event: GestureEvent) -> None:
        if event.name == GestureNames.LEFT_CLICK:
            self._click("left")
        elif event.name == GestureNames.RIGHT_CLICK:
            self._click("right")
        elif event.name == GestureNames.DOUBLE_CLICK:
            self._double_click("left")
        elif event.name == GestureNames.DRAG_START:
            if not self.dragging:
                self._mouse_down("left")
                self.dragging = True
        elif event.name == GestureNames.DRAG_END:
            self.release_drag()
        elif event.name == GestureNames.SCROLL and event.value:
            self._scroll(event.value)

    def release_drag(self) -> None:
        if self.dragging:
            self._mouse_up("left")
            self.dragging = False

    def _click(self, button: str) -> None:
        if self._pyautogui is not None:
            self._pyautogui.click(button=button)
            return
        self._controller.click(self._to_pynput_button(button), 1)

    def _double_click(self, button: str) -> None:
        if self._pyautogui is not None:
            self._pyautogui.click(button=button, clicks=2, interval=0.05)
            return
        self._controller.click(self._to_pynput_button(button), 2)

    def _mouse_down(self, button: str) -> None:
        if self._pyautogui is not None:
            self._pyautogui.mouseDown(button=button)
            return
        self._controller.press(self._to_pynput_button(button))

    def _mouse_up(self, button: str) -> None:
        if self._pyautogui is not None:
            self._pyautogui.mouseUp(button=button)
            return
        self._controller.release(self._to_pynput_button(button))

    def _scroll(self, amount: int) -> None:
        if self._pyautogui is not None:
            self._pyautogui.scroll(amount)
            return
        self._controller.scroll(0, int(amount))

    def _to_pynput_button(self, button: str):
        if button == "right":
            return self._button.right
        return self._button.left
