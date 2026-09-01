import tkinter as tk
from tkinter import messagebox
import sys
import os
from study_supervisor.ui.styles import (
    BG_MAIN, BG_CARD, TEXT_PRIMARY, TEXT_MUTED, ACCENT_BLUE,
    ACCENT_GREEN, FONT_FAMILY, setup_styles
)
from study_supervisor.ui.dashboard import DashboardView
from study_supervisor.ui.study_session import StudySessionView
from study_supervisor.ui.history import HistoryView
from study_supervisor.ui.settings import SettingsView

from study_supervisor.services.database import DatabaseService
from study_supervisor.services.system_tray import SystemTrayService
from study_supervisor.core.supervisor import StudySupervisor
from study_supervisor.utils.config import get_asset_path, APP_TITLE, VERSION
from study_supervisor.utils.logger import logger

class StudySupervisorApp:
    def __init__(self, root: tk.Tk, start_minimized: bool = False):
        self.root = root
        self.root.title(f"{APP_TITLE} v{VERSION}")
        self.root.geometry("820x640")
        self.root.minsize(740, 560)

        # Set Window Icon
        icon_path = get_asset_path("icon.ico")
        if os.path.exists(icon_path):
            try:
                self.root.iconbitmap(icon_path)
            except Exception as e:
                logger.warning(f"Could not set window iconbitmap: {e}")

        # Initialize Services & Core Controller
        self.db_service = DatabaseService()
        
        # Load user settings for supervisor init
        away_thresh = float(self.db_service.get_setting("away_threshold_seconds", "30"))
        cooldown = float(self.db_service.get_setting("alert_cooldown_seconds", "120"))
        cam_enabled = self.db_service.get_setting("enable_camera", "true") == "true"

        self.supervisor = StudySupervisor(
            away_threshold_seconds=away_thresh,
            alert_cooldown_seconds=cooldown,
            camera_enabled=cam_enabled
        )

        # System Tray Service
        self.tray_service = SystemTrayService(
            on_show_app=self.show_window,
            on_show_settings=self.show_settings_view,
            on_toggle_pause=self.toggle_pause_from_tray,
            on_exit_app=self.exit_application
        )
        self.tray_service.start()

        # UI Layout setup
        setup_styles(self.root)
        self._build_main_structure()

        # Bind close window protocol
        self.root.protocol("WM_DELETE_WINDOW", self._on_close_window)

        # Start periodic Tkinter timer tick loop (every 500ms)
        self._schedule_timer_tick()

        if start_minimized:
            self.root.withdraw()

    def _build_main_structure(self):
        # Top Navigation Bar
        self.nav_bar = tk.Frame(self.root, bg=BG_CARD, height=48, padx=16)
        self.nav_bar.pack(fill=tk.X, side=tk.TOP)

        self.nav_title = tk.Label(
            self.nav_bar, text="📚 Study Supervisor", font=(FONT_FAMILY, 12, "bold"),
            fg=ACCENT_BLUE, bg=BG_CARD
        )
        self.nav_title.pack(side=tk.LEFT, padx=(0, 20))

        # Nav Buttons
        self.nav_btn_frame = tk.Frame(self.nav_bar, bg=BG_CARD)
        self.nav_btn_frame.pack(side=tk.LEFT)

        self.btn_dashboard = self._create_nav_btn("📊 Dashboard", self.show_dashboard_view)
        self.btn_history = self._create_nav_btn("📜 History", self.show_history_view)
        self.btn_settings = self._create_nav_btn("⚙ Settings", self.show_settings_view)

        # Active Session View Indicator (hidden when inactive)
        self.active_session_indicator = tk.Label(
            self.nav_bar, text="🟢 SESSION ACTIVE", font=(FONT_FAMILY, 10, "bold"),
            fg=ACCENT_GREEN, bg=BG_CARD
        )

        # Main Content Container
        self.container = tk.Frame(self.root, bg=BG_MAIN)
        self.container.pack(fill=tk.BOTH, expand=True)

        # Initialize Views
        self.view_dashboard = DashboardView(
            self.container, self.db_service, on_start_study=self.start_study_session
        )
        self.view_session = StudySessionView(
            self.container, self.supervisor, self.db_service, on_session_finished=self.on_session_finished
        )
        self.view_history = HistoryView(self.container, self.db_service)
        self.view_settings = SettingsView(self.container, self.db_service, on_settings_saved=self.on_settings_saved)

        # Show Dashboard initially
        self.show_dashboard_view()

    def _create_nav_btn(self, text: str, command) -> tk.Button:
        btn = tk.Button(
            self.nav_btn_frame,
            text=text,
            font=(FONT_FAMILY, 10, "bold"),
            fg=TEXT_MUTED,
            bg=BG_CARD,
            activebackground=BG_CARD,
            activeforeground=ACCENT_BLUE,
            relief=tk.FLAT,
            bd=0,
            padx=14,
            pady=10,
            cursor="hand2",
            command=command
        )
        btn.pack(side=tk.LEFT)
        return btn

    def _highlight_nav(self, active_btn: tk.Button):
        for btn in [self.btn_dashboard, self.btn_history, self.btn_settings]:
            if btn == active_btn:
                btn.config(fg=ACCENT_BLUE)
            else:
                btn.config(fg=TEXT_MUTED)

    def _hide_all_views(self):
        for view in [self.view_dashboard, self.view_session, self.view_history, self.view_settings]:
            view.pack_forget()

    def show_dashboard_view(self):
        self._hide_all_views()
        self.view_dashboard.refresh_dashboard()
        self.view_dashboard.pack(fill=tk.BOTH, expand=True)
        self._highlight_nav(self.btn_dashboard)

    def show_history_view(self):
        self._hide_all_views()
        self.view_history.refresh_history()
        self.view_history.pack(fill=tk.BOTH, expand=True)
        self._highlight_nav(self.btn_history)

    def show_settings_view(self):
        self._hide_all_views()
        self.view_settings.pack(fill=tk.BOTH, expand=True)
        self._highlight_nav(self.btn_settings)

    def show_session_view(self):
        self._hide_all_views()
        self.view_session.pack(fill=tk.BOTH, expand=True)
        self.active_session_indicator.pack(side=tk.RIGHT, padx=10)

    def start_study_session(self, task_name: str, duration_seconds: int):
        self.show_session_view()
        self.view_session.start_new_session(task_name, duration_seconds)

    def on_session_finished(self):
        self.active_session_indicator.pack_forget()
        self.show_dashboard_view()

    def on_settings_saved(self):
        # Reload settings into supervisor
        away_thresh = float(self.db_service.get_setting("away_threshold_seconds", "30"))
        cooldown = float(self.db_service.get_setting("alert_cooldown_seconds", "120"))
        cam_enabled = self.db_service.get_setting("enable_camera", "true") == "true"
        self.supervisor.update_settings(away_thresh, cooldown, cam_enabled)

    def _schedule_timer_tick(self):
        """Ticks the supervisor timer every 500ms on the main GUI thread."""
        try:
            self.supervisor.timer.tick()
        except Exception as e:
            logger.error(f"Error in timer tick loop: {e}")
        self.root.after(500, self._schedule_timer_tick)

    def show_window(self):
        def _deiconify():
            self.root.deiconify()
            self.root.lift()
            self.root.focus_force()
        self.root.after(0, _deiconify)

    def toggle_pause_from_tray(self):
        def _toggle():
            if self.supervisor.timer.state.name == "RUNNING":
                self.view_session._handle_pause_resume()
            elif self.supervisor.timer.state.name == "PAUSED":
                self.view_session._handle_pause_resume()
        self.root.after(0, _toggle)

    def _on_close_window(self):
        minimize_tray = self.db_service.get_setting("minimize_to_tray", "true") == "true"
        if minimize_tray:
            self.root.withdraw()
            logger.info("Window minimized to system tray.")
        else:
            self.exit_application()

    def exit_application(self):
        def _shutdown():
            logger.info("Shutting down Study Supervisor...")
            self.supervisor.end_session()
            self.tray_service.stop()
            self.root.destroy()
            sys.exit(0)
        self.root.after(0, _shutdown)
