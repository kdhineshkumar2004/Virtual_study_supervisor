import os
import time
import cv2
from enum import Enum
from typing import Optional, Tuple
from study_supervisor.utils.logger import logger

class PresenceState(Enum):
    PRESENT = "PRESENT"
    AWAY_WARNING = "AWAY_WARNING"
    AWAY = "AWAY"
    UNAVAILABLE = "UNAVAILABLE"

class PresenceDetector:
    def __init__(self, away_threshold_seconds: float = 30.0, min_consecutive_misses: int = 2):
        self.away_threshold_seconds = away_threshold_seconds
        self.min_consecutive_misses = min_consecutive_misses
        
        self.state: PresenceState = PresenceState.PRESENT
        self.absence_start_time: Optional[float] = None
        self.consecutive_misses: int = 0
        self.consecutive_hits: int = 0

        # Load Haar Cascade
        self._cascade: Optional[cv2.CascadeClassifier] = None
        self._load_cascade()

    def _load_cascade(self):
        try:
            cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
            if not os.path.exists(cascade_path):
                logger.error(f"Haar cascade file not found at: {cascade_path}")
                return

            self._cascade = cv2.CascadeClassifier(cascade_path)
            if self._cascade.empty():
                logger.error("Failed to load OpenCV Haar Cascade Classifier.")
                self._cascade = None
            else:
                logger.info("OpenCV Haar Cascade Face Detector loaded successfully.")
        except Exception as e:
            logger.error(f"Error loading Haar cascade classifier: {e}")
            self._cascade = None

    def update_thresholds(self, away_threshold_seconds: float):
        self.away_threshold_seconds = away_threshold_seconds

    def process_gray_frame(self, frame_gray: cv2.Mat) -> Tuple[PresenceState, float]:
        """
        Processes grayscale frame and returns (PresenceState, seconds_absent).
        Seconds absent is 0.0 when PRESENT.
        """
        if self._cascade is None or frame_gray is None:
            self.state = PresenceState.UNAVAILABLE
            return PresenceState.UNAVAILABLE, 0.0

        try:
            # Detect faces with scale factor and minNeighbors optimized for CPU efficiency
            faces = self._cascade.detectMultiScale(
                frame_gray,
                scaleFactor=1.15,
                minNeighbors=4,
                minSize=(60, 60)
            )

            face_detected = len(faces) > 0
            now = time.monotonic()

            if face_detected:
                self.consecutive_hits += 1
                self.consecutive_misses = 0
                
                # Immediately return to PRESENT if face returns
                self.state = PresenceState.PRESENT
                self.absence_start_time = None
                return PresenceState.PRESENT, 0.0
            else:
                self.consecutive_misses += 1
                self.consecutive_hits = 0

                # Debounce single missed frame to prevent transient false alerts
                if self.consecutive_misses < self.min_consecutive_misses and self.state == PresenceState.PRESENT:
                    return PresenceState.PRESENT, 0.0

                if self.absence_start_time is None:
                    self.absence_start_time = now

                absent_seconds = now - self.absence_start_time

                if absent_seconds >= self.away_threshold_seconds:
                    self.state = PresenceState.AWAY
                else:
                    self.state = PresenceState.AWAY_WARNING

                return self.state, absent_seconds

        except Exception as e:
            logger.error(f"Exception during face presence detection: {e}")
            self.state = PresenceState.UNAVAILABLE
            return PresenceState.UNAVAILABLE, 0.0

    def reset(self):
        self.state = PresenceState.PRESENT
        self.absence_start_time = None
        self.consecutive_misses = 0
        self.consecutive_hits = 0
