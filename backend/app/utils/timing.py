import time
from contextlib import contextmanager
from typing import Callable, Optional

class _ElapsedMs(int):
    """
    Subclass of int that allows both attribute access (`timer.elapsed_ms`)
    and function call syntax (`timer.elapsed_ms()`) for backwards compatibility.
    """
    def __call__(self) -> int:
        return int(self)


class Timer:
    def __init__(self):
        self.start_time = time.monotonic()
        self.end_time: Optional[float] = None
        
    def stop(self) -> int:
        if self.end_time is None:
            self.end_time = time.monotonic()
        return int(self.elapsed_ms)

    @property
    def elapsed_ms(self) -> int:
        if self.end_time is not None:
            return _ElapsedMs((self.end_time - self.start_time) * 1000)
        return _ElapsedMs(max(0, int((time.monotonic() - self.start_time) * 1000)))

@contextmanager
def measure_time(callback: Callable[[int], None]):
    """
    Context manager to safely measure elapsed time.
    Executes the callback with the elapsed time in milliseconds when the block exits.
    Works even if an exception is raised within the block.
    """
    timer = Timer()
    try:
        yield timer
    finally:
        callback(timer.stop())
