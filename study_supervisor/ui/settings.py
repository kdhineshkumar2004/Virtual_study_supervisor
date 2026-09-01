import tkinter as tk
from tkinter import ttk, messagebox
from study_supervisor.ui.styles import (
    BG_MAIN, BG_CARD, TEXT_PRIMARY, TEXT_MUTED, TEXT_DIM,
    ACCENT_BLUE, ACCENT_GREEN, FONT_FAMILY, CardFrame
)
from study_supervisor.services.database import DatabaseService
from study_supervisor.utils.startup import set_startup_enabled, is_startup_enabled

class SettingsView(tk.Frame):
    def __init__(self, parent, db_service: DatabaseService, on_settings_saved: callable):
        super().__init__(parent, bg=BG_MAIN, padx=24, pady=24)
        self.db_service = db_service
        self.on_settings_saved = on_settings_saved

        self._build_ui()

    def _build_ui(self):
        # Header
        header_frame = tk.Frame(self, bg=BG_MAIN)
        header_frame.pack(fill=tk.X, pady=(0, 16))

        title_label = tk.Label(
            header_frame,
            text="SETTINGS",
            font=(FONT_FAMILY, 20, "bold"),
            fg=TEXT_PRIMARY,
            bg=BG_MAIN,
            anchor="w"
        )
        title_label.pack(fill=tk.X)

        # Main Settings Container Card
        card = CardFrame(self)
        card.pack(fill=tk.BOTH, expand=True)

        # 1. Study Settings Section
        sec1_lbl = tk.Label(
            card.inner, text="Study Configuration", font=(FONT_FAMILY, 12, "bold"),
            fg=ACCENT_BLUE, bg=BG_CARD, anchor="w"
        )
        sec1_lbl.pack(fill=tk.X, pady=(0, 10))

        row1 = tk.Frame(card.inner, bg=BG_CARD)
        row1.pack(fill=tk.X, pady=4)
        tk.Label(row1, text="Daily Study Goal (Hours):", font=(FONT_FAMILY, 11), fg=TEXT_PRIMARY, bg=BG_CARD).pack(side=tk.LEFT)
        self.goal_hours_combo = ttk.Combobox(row1, values=["1", "2", "3", "4", "5", "6", "8", "10"], width=6, state="readonly")
        self.goal_hours_combo.set(self.db_service.get_setting("daily_goal_hours", "4"))
        self.goal_hours_combo.pack(side=tk.RIGHT)

        # 2. Supervision Settings Section
        sec2_lbl = tk.Label(
            card.inner, text="Supervision & Privacy", font=(FONT_FAMILY, 12, "bold"),
            fg=ACCENT_BLUE, bg=BG_CARD, anchor="w"
        )
        sec2_lbl.pack(fill=tk.X, pady=(16, 10))

        self.cam_var = tk.BooleanVar(value=self.db_service.get_setting("enable_camera", "true") == "true")
        cam_chk = tk.Checkbutton(
            card.inner, text="Enable Camera Supervision", variable=self.cam_var,
            font=(FONT_FAMILY, 11), fg=TEXT_PRIMARY, bg=BG_CARD, selectcolor=BG_CARD,
            activebackground=BG_CARD, activeforeground=TEXT_PRIMARY
        )
        cam_chk.pack(anchor="w", pady=4)

        row2 = tk.Frame(card.inner, bg=BG_CARD)
        row2.pack(fill=tk.X, pady=4)
        tk.Label(row2, text="Away Detection Threshold:", font=(FONT_FAMILY, 11), fg=TEXT_PRIMARY, bg=BG_CARD).pack(side=tk.LEFT)
        self.threshold_combo = ttk.Combobox(row2, values=["15 seconds", "30 seconds", "60 seconds", "120 seconds"], width=14, state="readonly")
        curr_thresh = self.db_service.get_setting("away_threshold_seconds", "30")
        self.threshold_combo.set(f"{curr_thresh} seconds")
        self.threshold_combo.pack(side=tk.RIGHT)

        row3 = tk.Frame(card.inner, bg=BG_CARD)
        row3.pack(fill=tk.X, pady=4)
        tk.Label(row3, text="Alert Cooldown Period:", font=(FONT_FAMILY, 11), fg=TEXT_PRIMARY, bg=BG_CARD).pack(side=tk.LEFT)
        self.cooldown_combo = ttk.Combobox(row3, values=["60 seconds", "120 seconds", "180 seconds", "300 seconds"], width=14, state="readonly")
        curr_cool = self.db_service.get_setting("alert_cooldown_seconds", "120")
        self.cooldown_combo.set(f"{curr_cool} seconds")
        self.cooldown_combo.pack(side=tk.RIGHT)

        # 3. Application Options
        sec3_lbl = tk.Label(
            card.inner, text="Application Behavior", font=(FONT_FAMILY, 12, "bold"),
            fg=ACCENT_BLUE, bg=BG_CARD, anchor="w"
        )
        sec3_lbl.pack(fill=tk.X, pady=(16, 10))

        self.startup_var = tk.BooleanVar(value=is_startup_enabled())
        startup_chk = tk.Checkbutton(
            card.inner, text="Start Study Supervisor with Windows", variable=self.startup_var,
            font=(FONT_FAMILY, 11), fg=TEXT_PRIMARY, bg=BG_CARD, selectcolor=BG_CARD,
            activebackground=BG_CARD, activeforeground=TEXT_PRIMARY
        )
        startup_chk.pack(anchor="w", pady=4)

        self.tray_var = tk.BooleanVar(value=self.db_service.get_setting("minimize_to_tray", "true") == "true")
        tray_chk = tk.Checkbutton(
            card.inner, text="Minimize to System Tray on close", variable=self.tray_var,
            font=(FONT_FAMILY, 11), fg=TEXT_PRIMARY, bg=BG_CARD, selectcolor=BG_CARD,
            activebackground=BG_CARD, activeforeground=TEXT_PRIMARY
        )
        tray_chk.pack(anchor="w", pady=4)

        self.focus_var = tk.BooleanVar(value=self.db_service.get_setting("focus_mode", "false") == "true")
        focus_chk = tk.Checkbutton(
            card.inner, text="Focus Mode (Distraction-free Active Window)", variable=self.focus_var,
            font=(FONT_FAMILY, 11), fg=TEXT_PRIMARY, bg=BG_CARD, selectcolor=BG_CARD,
            activebackground=BG_CARD, activeforeground=TEXT_PRIMARY
        )
        focus_chk.pack(anchor="w", pady=4)

        # Privacy Banner Box
        priv_box = tk.Frame(card.inner, bg=BG_MAIN, padx=12, pady=10)
        priv_box.pack(fill=tk.X, pady=(16, 16))

        priv_lbl = tk.Label(
            priv_box,
            text="🔒 Privacy Guarantee:\nCamera processing happens completely locally on your computer.\nNo photos or videos are ever saved, recorded, or uploaded.",
            font=(FONT_FAMILY, 9),
            fg=TEXT_MUTED,
            bg=BG_MAIN,
            justify=tk.LEFT
        )
        priv_lbl.pack(fill=tk.X)

        # Save Button
        save_btn = tk.Button(
            card.inner, text="SAVE SETTINGS", font=(FONT_FAMILY, 11, "bold"),
            fg="#11111B", bg=ACCENT_BLUE, activebackground=ACCENT_GREEN,
            activeforeground="#11111B", relief=tk.FLAT, bd=0, padx=20, pady=10,
            cursor="hand2", command=self._save_settings
        )
        save_btn.pack(side=tk.RIGHT)

    def _save_settings(self):
        # Save goal hours
        goal_h = self.goal_hours_combo.get()
        self.db_service.set_setting("daily_goal_hours", goal_h)

        # Save camera enabled
        cam_val = "true" if self.cam_var.get() else "false"
        self.db_service.set_setting("enable_camera", cam_val)

        # Save away threshold
        thresh_val = self.threshold_combo.get().split()[0]
        self.db_service.set_setting("away_threshold_seconds", thresh_val)

        # Save alert cooldown
        cool_val = self.cooldown_combo.get().split()[0]
        self.db_service.set_setting("alert_cooldown_seconds", cool_val)

        # Save Windows startup
        startup_enabled = self.startup_var.get()
        set_startup_enabled(startup_enabled)
        self.db_service.set_setting("start_with_windows", "true" if startup_enabled else "false")

        # Save tray & focus mode
        self.db_service.set_setting("minimize_to_tray", "true" if self.tray_var.get() else "false")
        self.db_service.set_setting("focus_mode", "true" if self.focus_var.get() else "false")

        messagebox.showinfo("Settings Saved", "Your application settings have been saved.")
        self.on_settings_saved()
