import tkinter as tk
from tkinter import ttk, messagebox
from typing import Callable
from study_supervisor.ui.styles import (
    BG_MAIN, BG_CARD, TEXT_PRIMARY, TEXT_MUTED, TEXT_DIM,
    ACCENT_BLUE, ACCENT_GREEN, FONT_FAMILY, CardFrame
)
from study_supervisor.services.database import DatabaseService

class DashboardView(tk.Frame):
    def __init__(self, parent, db_service: DatabaseService, on_start_study: Callable[[str, int], None]):
        super().__init__(parent, bg=BG_MAIN, padx=24, pady=24)
        self.db_service = db_service
        self.on_start_study = on_start_study

        self._build_ui()

    def _build_ui(self):
        # Header
        header_frame = tk.Frame(self, bg=BG_MAIN)
        header_frame.pack(fill=tk.X, pady=(0, 20))

        title_label = tk.Label(
            header_frame,
            text="STUDY SUPERVISOR",
            font=(FONT_FAMILY, 20, "bold"),
            fg=TEXT_PRIMARY,
            bg=BG_MAIN,
            anchor="w"
        )
        title_label.pack(fill=tk.X)

        subtitle_label = tk.Label(
            header_frame,
            text="Stay focused. Stay at your desk.",
            font=(FONT_FAMILY, 11),
            fg=TEXT_MUTED,
            bg=BG_MAIN,
            anchor="w"
        )
        subtitle_label.pack(fill=tk.X, pady=(2, 0))

        # Main Layout: 2 Columns or Stacked Cards
        content_frame = tk.Frame(self, bg=BG_MAIN)
        content_frame.pack(fill=tk.BOTH, expand=True)

        # Left Column: Today's Goal & Form
        left_col = tk.Frame(content_frame, bg=BG_MAIN)
        left_col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 12))

        # 1. Today's Goal Card
        goal_card = CardFrame(left_col)
        goal_card.pack(fill=tk.X, pady=(0, 16))

        goal_title = tk.Label(
            goal_card.inner,
            text="Today's Goal",
            font=(FONT_FAMILY, 12, "bold"),
            fg=TEXT_PRIMARY,
            bg=BG_CARD,
            anchor="w"
        )
        goal_title.pack(fill=tk.X)

        self.goal_stats_label = tk.Label(
            goal_card.inner,
            text="0h 0m / 4h (0%)",
            font=(FONT_FAMILY, 14, "bold"),
            fg=ACCENT_BLUE,
            bg=BG_CARD,
            anchor="w"
        )
        self.goal_stats_label.pack(fill=tk.X, pady=(6, 8))

        self.progress_bar = ttk.Progressbar(
            goal_card.inner,
            style="Goal.Horizontal.TProgressbar",
            mode="determinate"
        )
        self.progress_bar.pack(fill=tk.X, pady=(0, 4))

        # 2. Session Creation Form Card
        form_card = CardFrame(left_col)
        form_card.pack(fill=tk.X, pady=(0, 16))

        task_lbl = tk.Label(
            form_card.inner,
            text="What are you studying?",
            font=(FONT_FAMILY, 11, "bold"),
            fg=TEXT_PRIMARY,
            bg=BG_CARD,
            anchor="w"
        )
        task_lbl.pack(fill=tk.X, pady=(0, 6))

        self.task_entry = ttk.Entry(form_card.inner, style="Modern.TEntry")
        self.task_entry.pack(fill=tk.X, pady=(0, 14))
        self.task_entry.insert(0, "Java Spring Boot")

        duration_lbl = tk.Label(
            form_card.inner,
            text="Duration",
            font=(FONT_FAMILY, 11, "bold"),
            fg=TEXT_PRIMARY,
            bg=BG_CARD,
            anchor="w"
        )
        duration_lbl.pack(fill=tk.X, pady=(0, 6))

        self.duration_combo = ttk.Combobox(
            form_card.inner,
            values=["15 minutes", "30 minutes", "45 minutes", "60 minutes", "90 minutes", "120 minutes"],
            state="readonly",
            style="Modern.TCombobox"
        )
        self.duration_combo.set("60 minutes")
        self.duration_combo.pack(fill=tk.X, pady=(0, 20))

        start_btn = tk.Button(
            form_card.inner,
            text="▶  START STUDY",
            font=(FONT_FAMILY, 13, "bold"),
            fg="#11111B",
            bg=ACCENT_BLUE,
            activebackground="#A6E3A1",
            activeforeground="#11111B",
            relief=tk.FLAT,
            bd=0,
            padx=16,
            pady=12,
            cursor="hand2",
            command=self._handle_start
        )
        start_btn.pack(fill=tk.X)

        # Right Column: Today's Sessions List
        right_col = tk.Frame(content_frame, bg=BG_MAIN)
        right_col.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(12, 0))

        sessions_card = CardFrame(right_col)
        sessions_card.pack(fill=tk.BOTH, expand=True)

        sess_title = tk.Label(
            sessions_card.inner,
            text="Today's Sessions",
            font=(FONT_FAMILY, 12, "bold"),
            fg=TEXT_PRIMARY,
            bg=BG_CARD,
            anchor="w"
        )
        sess_title.pack(fill=tk.X, pady=(0, 10))

        # Scrollable list or frame container for session entries
        self.sessions_list_frame = tk.Frame(sessions_card.inner, bg=BG_CARD)
        self.sessions_list_frame.pack(fill=tk.BOTH, expand=True)

        self.refresh_dashboard()

    def _handle_start(self):
        task_name = self.task_entry.get().strip()
        if not task_name:
            messagebox.showwarning("Task Required", "Please enter what you are studying before starting.")
            return

        dur_str = self.duration_combo.get()
        try:
            minutes = int(dur_str.split()[0])
        except Exception:
            minutes = 60

        self.on_start_study(task_name, minutes * 60)

    def refresh_dashboard(self):
        # Refresh Goal Progress
        summary = self.db_service.get_today_summary()
        goal_hours_str = self.db_service.get_setting("daily_goal_hours", "4")
        try:
            goal_hours = float(goal_hours_str)
        except ValueError:
            goal_hours = 4.0

        goal_seconds = int(goal_hours * 3600)
        studied_seconds = summary.total_seconds

        studied_hrs = studied_seconds // 3600
        studied_mins = (studied_seconds % 3600) // 60

        percent = int((studied_seconds / max(1, goal_seconds)) * 100)
        percent = min(100, percent)

        self.goal_stats_label.config(
            text=f"{studied_hrs}h {studied_mins}m / {int(goal_hours)}h  ({percent}%)"
        )
        self.progress_bar["value"] = percent

        # Refresh Sessions List
        for widget in self.sessions_list_frame.winfo_children():
            widget.destroy()

        if not summary.sessions:
            empty_lbl = tk.Label(
                self.sessions_list_frame,
                text="No sessions completed today yet.\nStart your first session!",
                font=(FONT_FAMILY, 10),
                fg=TEXT_DIM,
                bg=BG_CARD,
                pady=30
            )
            empty_lbl.pack(fill=tk.BOTH, expand=True)
        else:
            for s in summary.sessions:
                item_frame = tk.Frame(self.sessions_list_frame, bg=BG_CARD, pady=6)
                item_frame.pack(fill=tk.X)

                status_icon = "✓" if s.status == "COMPLETED" else "⏸"
                icon_color = ACCENT_GREEN if s.status == "COMPLETED" else TEXT_MUTED

                icon_lbl = tk.Label(
                    item_frame, text=status_icon, font=(FONT_FAMILY, 11, "bold"),
                    fg=icon_color, bg=BG_CARD, width=3
                )
                icon_lbl.pack(side=tk.LEFT)

                name_lbl = tk.Label(
                    item_frame, text=s.task_name, font=(FONT_FAMILY, 11),
                    fg=TEXT_PRIMARY, bg=BG_CARD, anchor="w"
                )
                name_lbl.pack(side=tk.LEFT, fill=tk.X, expand=True)

                mins = s.actual_seconds // 60
                dur_lbl = tk.Label(
                    item_frame, text=f"{mins} min", font=(FONT_FAMILY, 10, "bold"),
                    fg=TEXT_MUTED, bg=BG_CARD
                )
                dur_lbl.pack(side=tk.RIGHT)
