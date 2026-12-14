# Study Supervisor 📚

> **Stay focused. Stay at your desk.**

**Study Supervisor** is a minimal, lightweight personal Windows desktop application designed to help you stay focused during study sessions. It uses your laptop webcam locally to monitor your presence at your desk and alerts you when you walk away.

---

## Key Features

- **100% Local & Private**: All presence checking happens locally on your machine using OpenCV face detection. **No photos or videos are ever saved, stored, or uploaded.**
- **Lightweight & CPU-Friendly**: Processes camera frames periodically (~1–2s interval) using low-resolution grayscale checks, keeping CPU and RAM consumption minimal.
- **Presence & Away Alerts**: Triggers Windows desktop toast notifications when you are away past your configurable threshold (default: 30 seconds). Automatically notifies you when you return.
- **Timestamp Precision Timer**: Built using high-precision timekeeping so countdown timers remain accurate even if the UI thread is delayed.
- **Offline Persistence**: Stores daily study goals, completed session history, and user notes locally using Python's built-in SQLite engine (`%APPDATA%\StudySupervisor\study_supervisor.db`).
- **System Tray Integration**: Minimizes to the Windows system tray with quick-access context menu controls.
- **Windows Auto-Startup**: Optional setting to automatically launch with Windows via Current User Registry keys (no administrator privileges required).

---

## Application Architecture

```text
study_supervisor/
├── main.py                     # Application entry point
├── study_supervisor/
│   ├── app.py                  # Main Window manager & navigation controller
│   ├── ui/
│   │   ├── dashboard.py        # Goal progress, task entry, recent sessions
│   │   ├── study_session.py    # Active countdown view, presence status badge
│   │   ├── history.py          # Grouped past study logs
│   │   ├── settings.py         # App, supervision & study settings
│   │   └── styles.py           # Modern dark theme styles & cards
│   ├── core/
│   │   ├── timer.py            # Precision countdown timer
│   │   ├── presence_detector.py # OpenCV Haar Cascade presence state machine
│   │   ├── supervisor.py       # Orchestrates timer, camera, presence & alerts
│   │   └── session_manager.py  # Session lifecycle logic
│   ├── services/
│   │   ├── database.py         # SQLite persistence manager
│   │   ├── notifications.py    # Windows toast notification service
│   │   ├── camera.py           # Background non-blocking webcam worker
│   │   └── system_tray.py      # Pystray system tray integration
│   ├── models/
│   │   └── session.py          # Session & Summary dataclasses
│   └── utils/
│       ├── config.py           # Paths & default configurations
│       ├── logger.py           # Local rotating file logging (%APPDATA%)
│       └── startup.py          # Windows Registry auto-start helper
├── assets/                     # App icons (icon.ico, icon.png)
├── tests/                      # Automated unit test suite
├── requirements.txt
├── README.md
└── build_windows.bat           # Executable packaging script
```

---

## Installation & Setup

### Prerequisites

- Windows 10 or Windows 11
- Python 3.12+ (if running from source)

### Running from Source

1. Clone or download this repository.
2. Open a terminal in the project directory:
   ```cmd
   python -m pip install -r requirements.txt
   ```
3. Launch the application:
   ```cmd
   python main.py
   ```

---

## Building Standalone Windows Executable (`.exe`)

To compile the application into a standalone executable that runs without requiring Python to be installed:

1. Double-click or run `build_windows.bat`:
   ```cmd
   build_windows.bat
   ```
2. Once complete, locate the compiled executable at:
   ```text
   dist\StudySupervisor\StudySupervisor.exe
   ```

---

## How to Use

1. **Open Application**: Launch `StudySupervisor.exe` or `main.py`.
2. **Set Goal & Task**: Enter what you are studying (e.g. *Java Spring Boot*) and select session duration (e.g. *60 minutes*).
3. **Start Study**: Click **▶ START STUDY**.
4. **Desk Supervision**: Sit in front of your laptop webcam. The app status will display `🟢 YOU ARE PRESENT`.
5. **Away Alerts**: If you leave your desk for longer than 30 seconds, you'll receive a Windows notification:
   > **GO STUDY! 📚**
   > *You have been away from your study session for 30 seconds.*
6. **Return**: When you return, the app notifies you:
   > **Welcome back. Focus resumed. 👍**
7. **Complete Session**: Once finished, log your accomplishments and save session stats to your local history.

---

## Technical Specifications & Security

- **Detection Model**: OpenCV Haar Cascade Classifier (`haarcascade_frontalface_default.xml`).
- **Privacy & Security**: Zero network requests, zero image/video frame storage. Frames are read into volatile RAM, converted to grayscale, evaluated, and immediately deleted.
- **Local Persistence Location**: `%APPDATA%\StudySupervisor\study_supervisor.db`.
- **Log Location**: `%APPDATA%\StudySupervisor\app.log`.

---

## License

Personal Productivity Utility. Licensed under MIT.
## Running Tests

The unit tests use Python's built-in `unittest`. From the project root, run:

```cmd
python -m unittest discover -s tests
```
