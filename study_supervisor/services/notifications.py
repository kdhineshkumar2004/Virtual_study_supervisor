import sys
import threading
from typing import Optional
from study_supervisor.utils.logger import logger
from study_supervisor.utils.config import get_asset_path

try:
    from plyer import notification
    PLYER_AVAILABLE = True
except Exception:
    PLYER_AVAILABLE = False

class NotificationService:
    def __init__(self):
        self.app_name = "Study Supervisor"
        self.icon_path = get_asset_path("icon.ico")

    def show_alert(self, title: str, message: str, timeout: int = 10):
        """Send a Windows desktop notification asynchronously."""
        def _send():
            try:
                if PLYER_AVAILABLE:
                    icon = self.icon_path if (self.icon_path and sys.platform == 'win32') else None
                    notification.notify(
                        title=title,
                        message=message,
                        app_name=self.app_name,
                        app_icon=icon,
                        timeout=timeout
                    )
                    logger.info(f"Notification sent: '{title}' - '{message}'")
                else:
                    logger.info(f"Fallback Notification: [{title}] {message}")
            except Exception as e:
                logger.error(f"Failed to send Windows notification: {e}")

        # Execute on background thread so UI thread is never blocked
        t = threading.Thread(target=_send, daemon=True)
        t.start()
