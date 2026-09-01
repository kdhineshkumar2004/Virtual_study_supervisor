import time
from typing import Callable, Optional
from enum import Enum

class TimerState(Enum):
    STOPPED = "STOPPED"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    FINISHED = "FINISHED"

class PrecisionTimer:
    def __init__(self, duration_seconds: int = 3600):
        self.total_duration_seconds: int = duration_seconds
        self.state: TimerState = TimerState.STOPPED
        self._start_time: Optional[float] = None
        self._accumulated_elapsed: float = 0.0
        self._paused_at: Optional[float] = None
        
        self.on_tick: Optional[Callable[[int, int], None]] = None
        self.on_complete: Optional[Callable[[], None]] = None

    def start(self, duration_seconds: Optional[int] = None):
        if duration_seconds is not None:
            self.total_duration_seconds = duration_seconds
        self._start_time = time.monotonic()
        self._accumulated_elapsed = 0.0
        self._paused_at = None
        self.state = TimerState.RUNNING

    def pause(self):
        if self.state == TimerState.RUNNING:
            self._paused_at = time.monotonic()
            if self._start_time is not None:
                self._accumulated_elapsed += (self._paused_at - self._start_time)
            self.state = TimerState.PAUSED

    def resume(self):
        if self.state == TimerState.PAUSED:
            self._start_time = time.monotonic()
            self._paused_at = None
            self.state = TimerState.RUNNING

    def stop(self):
        self.state = TimerState.STOPPED
        self._start_time = None
        self._paused_at = None
        self._accumulated_elapsed = 0.0

    def get_elapsed_seconds(self) -> int:
        if self.state == TimerState.STOPPED:
            return 0
        if self.state == TimerState.PAUSED or self.state == TimerState.FINISHED:
            return int(self._accumulated_elapsed)
        if self.state == TimerState.RUNNING and self._start_time is not None:
            current_run = time.monotonic() - self._start_time
            return int(self._accumulated_elapsed + current_run)
        return 0

    def get_remaining_seconds(self) -> int:
        elapsed = self.get_elapsed_seconds()
        remaining = self.total_duration_seconds - elapsed
        return max(0, remaining)

    def tick(self):
        """Called periodically (e.g. every 500ms or 1s) from UI or worker."""
        if self.state != TimerState.RUNNING:
            return

        remaining = self.get_remaining_seconds()
        elapsed = self.get_elapsed_seconds()

        if self.on_tick:
            self.on_tick(remaining, elapsed)

        if remaining <= 0:
            self.state = TimerState.FINISHED
            if self.on_complete:
                self.on_complete()

    def format_time(self, seconds: int) -> str:
        mins, secs = divmod(seconds, 60)
        hrs, mins = divmod(mins, 60)
        if hrs > 0:
            return f"{hrs:02d}:{mins:02d}:{secs:02d}"
        return f"{mins:02d}:{secs:02d}"
