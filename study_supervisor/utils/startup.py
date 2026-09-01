import sys
import os
import winreg
from study_supervisor.utils.logger import logger

REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_NAME = "StudySupervisor"

def get_executable_command() -> str:
    """Returns the command line string to launch the app on startup."""
    if getattr(sys, 'frozen', False):
        # Running as PyInstaller exe
        return f'"{sys.executable}"'
    else:
        # Running from Python script
        main_py = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "main.py"))
        return f'"{sys.executable}" "{main_py}" --minimized'

def is_startup_enabled() -> bool:
    """Checks if Windows startup registry key exists."""
    if sys.platform != "win32":
        return False
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_PATH, 0, winreg.KEY_READ)
        value, _ = winreg.QueryValueEx(key, APP_NAME)
        winreg.CloseKey(key)
        return bool(value)
    except FileNotFoundError:
        return False
    except Exception as e:
        logger.warning(f"Error checking startup status: {e}")
        return False

def set_startup_enabled(enable: bool) -> bool:
    """Enables or disables Windows startup via Current User Registry key."""
    if sys.platform != "win32":
        return False
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_PATH, 0, winreg.KEY_ALL_ACCESS)
        if enable:
            cmd = get_executable_command()
            winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, cmd)
            logger.info(f"Enabled Windows startup: {cmd}")
        else:
            try:
                winreg.DeleteValue(key, APP_NAME)
                logger.info("Disabled Windows startup.")
            except FileNotFoundError:
                pass
        winreg.CloseKey(key)
        return True
    except Exception as e:
        logger.error(f"Failed to update Windows startup setting: {e}")
        return False
