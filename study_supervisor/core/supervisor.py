import time
from typing import Callable, Optional
from study_supervisor.core.timer import PrecisionTimer, TimerState
from study_supervisor.core.presence_detector import PresenceDetector, PresenceState
from study_supervisor.services.camera import CameraService
from study_supervisor.services.notifications import NotificationService
from study_supervisor.utils.logger import logger

class StudySupervisor:
    def __init__(
        self,
        away_threshold_seconds: float = 30.0,
        alert_cooldown_seconds: float = 120.0,
        camera_enabled: bool = True
    ):
        self.away_threshold_seconds = away_threshold_seconds
        self.alert_cooldown_seconds = alert_cooldown_seconds
        self.camera_enabled = camera_enabled

        self.timer = PrecisionTimer()
        self.presence_detector = PresenceDetector(away_threshold_seconds=away_threshold_seconds)
        self.camera_service = CameraService(check_interval_seconds=1.2)
        self.notification_service = NotificationService()

        # Cooldown state
        self.last_alert_time: float = 0.0
        self.was_away: bool = False
        self.current_presence: PresenceState = PresenceState.PRESENT
        self.current_absent_seconds: float = 0.0

        # UI Callbacks
        self.on_presence_changed: Optional[Callable[[PresenceState, float], None]] = None
        self.on_timer_tick: Optional[Callable[[int, int], None]] = None
        self.on_session_complete: Optional[Callable[[], None]] = None

        # Bind timer callbacks
        self.timer.on_tick = self._handle_timer_tick
        self.timer.on_complete = self._handle_timer_complete

    def update_settings(
        self,
        away_threshold_seconds: float,
        alert_cooldown_seconds: float,
        camera_enabled: bool
    ):
        self.away_threshold_seconds = away_threshold_seconds
        self.alert_cooldown_seconds = alert_cooldown_seconds
        self.camera_enabled = camera_enabled
        self.presence_detector.update_thresholds(away_threshold_seconds)

    def start_session(self, duration_seconds: int):
        self.last_alert_time = 0.0
        self.was_away = False
        self.current_presence = PresenceState.PRESENT
        self.current_absent_seconds = 0.0
        self.presence_detector.reset()

        self.timer.start(duration_seconds)
        logger.info(f"Study session started for {duration_seconds} seconds.")

        if self.camera_enabled:
            self.camera_service.start(callback=self._handle_camera_frame)
        else:
            self.current_presence = PresenceState.UNAVAILABLE
            if self.on_presence_changed:
                self.on_presence_changed(PresenceState.UNAVAILABLE, 0.0)

    def pause_session(self):
        self.timer.pause()
        self.camera_service.stop()
        logger.info("Study session paused.")

    def resume_session(self):
        self.timer.resume()
        if self.camera_enabled:
            self.camera_service.start(callback=self._handle_camera_frame)
        logger.info("Study session resumed.")

    def end_session(self):
        self.timer.stop()
        self.camera_service.stop()
        logger.info("Study session ended manually.")

    def retry_camera(self):
        if self.camera_enabled:
            self.camera_service.stop()
            self.camera_service.start(callback=self._handle_camera_frame)

    def _handle_camera_frame(self, is_available: bool, frame_gray):
        if not is_available:
            self.current_presence = PresenceState.UNAVAILABLE
            if self.on_presence_changed:
                self.on_presence_changed(PresenceState.UNAVAILABLE, 0.0)
            return

        if self.timer.state != TimerState.RUNNING:
            return

        state, absent_secs = self.presence_detector.process_gray_frame(frame_gray)
        self.current_presence = state
        self.current_absent_seconds = absent_secs

        now = time.monotonic()

        # Away alert logic with cooldown
        if state == PresenceState.AWAY:
            if not self.was_away:
                self.was_away = True
                self.last_alert_time = now
                msg = f"You have been away from your study session for {int(absent_secs)} seconds."
                self.notification_service.show_alert("GO STUDY! 📚", msg)
            elif (now - self.last_alert_time) >= self.alert_cooldown_seconds:
                self.last_alert_time = now
                msg = f"You have been away from your study session for {int(absent_secs)} seconds."
                self.notification_service.show_alert("STILL AWAY! 📚", msg)
        elif state == PresenceState.PRESENT and self.was_away:
            self.was_away = False
            self.notification_service.show_alert("Welcome Back! 👍", "Focus resumed. Keep up the good work!")

        if self.on_presence_changed:
            self.on_presence_changed(state, absent_secs)

    def _handle_timer_tick(self, remaining: int, elapsed: int):
        if self.on_timer_tick:
            self.on_timer_tick(remaining, elapsed)

    def _handle_timer_complete(self):
        self.camera_service.stop()
        self.notification_service.show_alert("🎉 Session Complete!", "Great job! You completed your study session.")
        logger.info("Session complete triggered!")
        if self.on_session_complete:
            self.on_session_complete()
