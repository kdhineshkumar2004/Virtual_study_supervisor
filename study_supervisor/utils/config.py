import os
import sys

APP_NAME = "StudySupervisor"
APP_TITLE = "Study Supervisor"
VERSION = "1.0.0"

def get_app_dir() -> str:
    """Returns per-user APPDATA directory for storing local database & logs."""
    app_data = os.environ.get("APPDATA")
    if not app_data:
        app_data = os.path.expanduser("~")
    path = os.path.join(app_data, APP_NAME)
    os.makedirs(path, exist_ok=True)
    return path

def get_db_path() -> str:
    """Returns absolute path to the local SQLite database file."""
    return os.path.join(get_app_dir(), "study_supervisor.db")

def get_log_path() -> str:
    """Returns absolute path to the application log file."""
    return os.path.join(get_app_dir(), "app.log")

def get_asset_path(filename: str) -> str:
    """Locates assets when running from source or from PyInstaller bundle."""
    if hasattr(sys, '_MEIPASS'):
        base_dir = getattr(sys, '_MEIPASS')
    else:
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    
    asset_path = os.path.join(base_dir, "assets", filename)
    if not os.path.exists(asset_path):
        # Fallback check relative to execution directory
        asset_path = os.path.join(os.getcwd(), "assets", filename)
    return asset_path

DEFAULT_SETTINGS = {
    "daily_goal_hours": "4",
    "default_duration_minutes": "60",
    "away_threshold_seconds": "30",
    "alert_cooldown_seconds": "120",
    "enable_camera": "true",
    "start_with_windows": "false",
    "minimize_to_tray": "true",
    "focus_mode": "false"
}
