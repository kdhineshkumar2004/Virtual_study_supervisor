import threading
import sys
import pystray
from PIL import Image
from typing import Callable, Optional
from study_supervisor.utils.config import get_asset_path
from study_supervisor.utils.logger import logger

class SystemTrayService:
    def __init__(
        self,
        on_show_app: Callable[[], None],
        on_show_settings: Callable[[], None],
        on_toggle_pause: Callable[[], None],
        on_exit_app: Callable[[], None]
    ):
        self.on_show_app = on_show_app
        self.on_show_settings = on_show_settings
        self.on_toggle_pause = on_toggle_pause
        self.on_exit_app = on_exit_app

        self.icon: Optional[pystray.Icon] = None
        self._thread: Optional[threading.Thread] = None

    def start(self):
        if self.icon is not None:
            return

        icon_path = get_asset_path("icon.png")
        try:
            image = Image.open(icon_path)
        except Exception as e:
            logger.error(f"Failed to load tray icon image: {e}")
            image = Image.new('RGB', (64, 64), color=(137, 180, 250))

        menu = pystray.Menu(
            pystray.MenuItem("Study Supervisor", lambda: None, enabled=False),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("📊 Dashboard", lambda: self._safe_call(self.on_show_app)),
            pystray.MenuItem("⏸ Pause / Resume", lambda: self._safe_call(self.on_toggle_pause)),
            pystray.MenuItem("⚙ Settings", lambda: self._safe_call(self.on_show_settings)),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("❌ Exit", lambda: self._safe_call(self.on_exit_app))
        )

        self.icon = pystray.Icon("StudySupervisor", image, "Study Supervisor", menu)
        self._thread = threading.Thread(target=self.icon.run, daemon=True, name="SystemTrayThread")
        self._thread.start()
        logger.info("System tray icon started.")

    def stop(self):
        if self.icon is not None:
            try:
                self.icon.stop()
            except Exception as e:
                logger.error(f"Error stopping tray icon: {e}")
            self.icon = None

    def _safe_call(self, callback: Callable[[], None]):
        try:
            callback()
        except Exception as e:
            logger.error(f"Exception in tray menu callback: {e}")
