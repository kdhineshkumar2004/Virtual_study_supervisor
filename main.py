import sys
import os
import argparse
import tkinter as tk

# Ensure current directory is in sys.path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from study_supervisor.app import StudySupervisorApp
from study_supervisor.utils.logger import logger

def main():
    parser = argparse.ArgumentParser(description="Study Supervisor Desktop App")
    parser.add_argument("--minimized", action="store_true", help="Start application minimized in system tray")
    args = parser.parse_args()

    logger.info("Launching Study Supervisor Desktop Application...")

    root = tk.Tk()
    app = StudySupervisorApp(root, start_minimized=args.minimized)
    root.mainloop()

if __name__ == "__main__":
    main()
