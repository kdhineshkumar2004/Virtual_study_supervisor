import threading
import time
import cv2
from typing import Any, Callable, Optional
from study_supervisor.utils.logger import logger

class CameraService:
    def __init__(self, camera_index: int = 0, check_interval_seconds: float = 1.2):
        self.camera_index = camera_index
        self.check_interval_seconds = check_interval_seconds
        
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._cap: Optional[cv2.VideoCapture] = None
        self._is_camera_available = False
        
        # Callback receiving (is_available: bool, frame_gray: Optional[numpy.ndarray])
        self.on_frame_processed: Optional[Callable[[bool, Optional[Any]], None]] = None

    @property
    def is_camera_available(self) -> bool:
        return self._is_camera_available

    def start(self, callback: Optional[Callable[[bool, Optional[Any]], None]] = None):
        if callback:
            self.on_frame_processed = callback
            
        if self._running:
            return

        self._running = True
        self._thread = threading.Thread(target=self._worker_loop, daemon=True, name="CameraWorker")
        self._thread.start()
        logger.info("Camera service worker thread started.")

    def stop(self):
        self._running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        self._release_camera()
        logger.info("Camera service worker thread stopped.")

    def _init_camera(self) -> bool:
        try:
            if self._cap is not None and self._cap.isOpened():
                return True

            logger.info(f"Opening camera index {self.camera_index}...")
            # cv2.CAP_DSHOW or default
            self._cap = cv2.VideoCapture(self.camera_index, cv2.CAP_DSHOW if cv2.os.name == 'nt' else cv2.CAP_ANY)
            if not self._cap.isOpened():
                # Fallback to standard capture
                self._cap = cv2.VideoCapture(self.camera_index)

            if self._cap.isOpened():
                # Set lower resolution to save CPU (e.g. 640x480)
                self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                self._is_camera_available = True
                logger.info("Webcam successfully opened and configured.")
                return True
            else:
                self._is_camera_available = False
                logger.warning(f"Unable to open camera index {self.camera_index}.")
                return False
        except Exception as e:
            self._is_camera_available = False
            logger.error(f"Camera initialization exception: {e}")
            return False

    def _release_camera(self):
        if self._cap is not None:
            try:
                self._cap.release()
            except Exception as e:
                logger.error(f"Error releasing camera: {e}")
            self._cap = None
        self._is_camera_available = False

    def _worker_loop(self):
        while self._running:
            if not self._init_camera():
                if self.on_frame_processed:
                    self.on_frame_processed(False, None)
                # Sleep before retrying camera init
                time.sleep(3.0)
                continue

            try:
                ret, frame = self._cap.read()
                if not ret or frame is None:
                    logger.warning("Failed to grab camera frame. Re-checking camera...")
                    self._release_camera()
                    if self.on_frame_processed:
                        self.on_frame_processed(False, None)
                    time.sleep(2.0)
                    continue

                # Convert to grayscale for presence detection
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                # Discard original frame immediately
                del frame

                self._is_camera_available = True
                if self.on_frame_processed:
                    self.on_frame_processed(True, gray)
                
                # Clean up grayscale frame immediately after processing callback
                del gray

            except Exception as e:
                logger.error(f"Camera loop exception: {e}")
                self._release_camera()
                if self.on_frame_processed:
                    self.on_frame_processed(False, None)

            # Sleep check interval to minimize CPU
            time.sleep(self.check_interval_seconds)

        self._release_camera()
