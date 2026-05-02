from __future__ import annotations


class ExponentialSmoother:
    def __init__(self, alpha: float) -> None:
        self.alpha = max(0.0, min(1.0, alpha))
        self._last: tuple[float, float] | None = None

    def reset(self) -> None:
        self._last = None

    def update(self, point: tuple[int, int], alpha: float | None = None) -> tuple[int, int]:
        x, y = point
        active_alpha = self.alpha if alpha is None else max(0.0, min(1.0, alpha))
        if self._last is None or active_alpha >= 1.0:
            self._last = (float(x), float(y))
            return int(round(x)), int(round(y))

        last_x, last_y = self._last
        next_x = last_x + active_alpha * (x - last_x)
        next_y = last_y + active_alpha * (y - last_y)
        self._last = (next_x, next_y)
        return int(round(next_x)), int(round(next_y))
