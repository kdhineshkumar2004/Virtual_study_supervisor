import tkinter as tk
from tkinter import ttk, messagebox
from typing import Callable, Optional
from study_supervisor.ui.styles import (
    BG_MAIN, BG_CARD, TEXT_PRIMARY, TEXT_MUTED, TEXT_DIM,
    ACCENT_BLUE, ACCENT_GREEN, ACCENT_YELLOW, ACCENT_RED, FONT_FAMILY, CardFrame
)
from study_supervisor.core.presence_detector import PresenceState
from study_supervisor.core.supervisor import StudySupervisor
from study_supervisor.models.session import StudySession
from study_supervisor.services.database import DatabaseService

class StudySessionView(tk.Frame):
    def __init__(
        self,
        parent,
        supervisor: StudySupervisor,
        db_service: DatabaseService,
        on_session_finished: Callable[[], None]
    ):
        super().__init__(parent, bg=BG_MAIN, padx=24, pady=24)
        self.supervisor = supervisor
        self.db_service = db_service
        self.on_session_finished = on_session_finished

        self.current_session: Optional[StudySession] = None
        self.is_paused = False

        self._build_ui()
        self._bind_supervisor()

    def _build_ui(self):
        # Outer Card Container
        card = CardFrame(self, padx=32, pady=32)
        card.pack(fill=tk.BOTH, expand=True)

        # Task Name Header
        self.task_label = tk.Label(
            card.inner,
            text="JAVA SPRING BOOT",
            font=(FONT_FAMILY, 18, "bold"),
            fg=TEXT_PRIMARY,
            bg=BG_CARD
        )
        self.task_label.pack(pady=(0, 20))

        # Large Digital Countdown Display
        self.timer_label = tk.Label(
            card.inner,
            text="60:00",
            font=(FONT_FAMILY, 56, "bold"),
            fg=ACCENT_BLUE,
            bg=BG_CARD
        )
        self.timer_label.pack(pady=(0, 24))

        # Presence Status Badge
        self.presence_badge = tk.Label(
            card.inner,
            text="🟢 YOU ARE PRESENT",
            font=(FONT_FAMILY, 14, "bold"),
            fg=ACCENT_GREEN,
            bg=BG_CARD,
            padx=16,
            pady=8
        )
        self.presence_badge.pack(pady=(0, 12))

        # Supervision Status Label
        self.supervision_status_lbl = tk.Label(
            card.inner,
            text="Camera supervision: ON",
            font=(FONT_FAMILY, 11),
            fg=TEXT_MUTED,
            bg=BG_CARD
        )
        self.supervision_status_lbl.pack(pady=(0, 16))

        # Retry Camera Button (Hidden by default)
        self.retry_camera_btn = tk.Button(
            card.inner,
            text="🔄 Retry Camera",
            font=(FONT_FAMILY, 10, "bold"),
            fg=TEXT_PRIMARY,
            bg=BG_MAIN,
            activebackground=BG_CARD,
            activeforeground=TEXT_PRIMARY,
            bd=1,
            relief=tk.SOLID,
            padx=10,
            pady=4,
            cursor="hand2",
            command=self._handle_retry_camera
        )

        # Action Buttons Container
        btn_frame = tk.Frame(card.inner, bg=BG_CARD)
        btn_frame.pack(pady=(20, 0))

        self.pause_btn = tk.Button(
            btn_frame,
            text="PAUSE",
            font=(FONT_FAMILY, 12, "bold"),
            fg=TEXT_PRIMARY,
            bg="#313244",
            activebackground=ACCENT_YELLOW,
            activeforeground="#11111B",
            relief=tk.FLAT,
            bd=0,
            padx=24,
            pady=10,
            cursor="hand2",
            command=self._handle_pause_resume
        )
        self.pause_btn.pack(side=tk.LEFT, padx=10)

        end_btn = tk.Button(
            btn_frame,
            text="END SESSION",
            font=(FONT_FAMILY, 12, "bold"),
            fg="#11111B",
            bg=ACCENT_RED,
            activebackground="#F2CDCD",
            activeforeground="#11111B",
            relief=tk.FLAT,
            bd=0,
            padx=24,
            pady=10,
            cursor="hand2",
            command=self._handle_end_session
        )
        end_btn.pack(side=tk.LEFT, padx=10)

    def _bind_supervisor(self):
        self.supervisor.on_presence_changed = self._update_presence_ui
        self.supervisor.on_timer_tick = self._update_timer_ui
        self.supervisor.on_session_complete = self._handle_session_complete

    def start_new_session(self, task_name: str, duration_seconds: int):
        self.is_paused = False
        self.pause_btn.config(text="PAUSE", bg="#313244")

        self.current_session = StudySession(
            task_name=task_name,
            planned_seconds=duration_seconds,
            actual_seconds=0,
            status="COMPLETED"
        )

        self.task_label.config(text=task_name.upper())
        self.timer_label.config(text=self.supervisor.timer.format_time(duration_seconds))
        
        cam_enabled = self.db_service.get_setting("enable_camera", "true") == "true"
        self.supervision_status_lbl.config(
            text="Camera supervision: ON" if cam_enabled else "Camera supervision: OFF"
        )

        self.supervisor.start_session(duration_seconds)

    def _update_timer_ui(self, remaining: int, elapsed: int):
        # Must be safe to update from worker thread or tkinter after
        time_str = self.supervisor.timer.format_time(remaining)
        self.after(0, lambda: self.timer_label.config(text=time_str))

    def _update_presence_ui(self, state: PresenceState, absent_seconds: float):
        def _apply():
            if state == PresenceState.PRESENT:
                self.presence_badge.config(text="🟢 YOU ARE PRESENT", fg=ACCENT_GREEN)
                self.retry_camera_btn.pack_forget()
            elif state == PresenceState.AWAY_WARNING:
                self.presence_badge.config(text="🟡 AWAY WARNING...", fg=ACCENT_YELLOW)
                self.retry_camera_btn.pack_forget()
            elif state == PresenceState.AWAY:
                self.presence_badge.config(
                    text=f"🔴 GO STUDY! Away for {int(absent_seconds)}s",
                    fg=ACCENT_RED
                )
                self.retry_camera_btn.pack_forget()
            elif state == PresenceState.UNAVAILABLE:
                self.presence_badge.config(text="🔴 Camera Unavailable", fg=ACCENT_RED)
                self.supervision_status_lbl.config(
                    text="Camera unavailable. Study timer continues without supervision."
                )
                self.retry_camera_btn.pack(pady=(4, 8))

        self.after(0, _apply)

    def _handle_retry_camera(self):
        self.supervisor.retry_camera()

    def _handle_pause_resume(self):
        if not self.is_paused:
            self.is_paused = True
            self.supervisor.pause_session()
            self.pause_btn.config(text="RESUME", bg=ACCENT_GREEN, fg="#11111B")
            self.presence_badge.config(text="⏸ SESSION PAUSED", fg=TEXT_MUTED)
        else:
            self.is_paused = False
            self.supervisor.resume_session()
            self.pause_btn.config(text="PAUSE", bg="#313244", fg=TEXT_PRIMARY)

    def _handle_end_session(self):
        if messagebox.askyesno("End Session", "Are you sure you want to end this study session early?"):
            if self.current_session:
                self.current_session.status = "CANCELLED"
            self._save_and_exit()

    def _handle_session_complete(self):
        self.after(0, self._show_completion_modal)

    def _show_completion_modal(self):
        modal = tk.Toplevel(self)
        modal.title("🎉 Session Complete!")
        modal.geometry("400x320")
        modal.configure(bg=BG_CARD)
        modal.transient(self)
        modal.grab_set()

        lbl1 = tk.Label(
            modal, text="🎉 Session Complete!", font=(FONT_FAMILY, 16, "bold"),
            fg=ACCENT_GREEN, bg=BG_CARD
        )
        lbl1.pack(pady=(20, 8))

        task_name = self.current_session.task_name if self.current_session else ""
        elapsed_mins = self.supervisor.timer.get_elapsed_seconds() // 60

        lbl2 = tk.Label(
            modal, text=f"{task_name}\n{elapsed_mins} minutes completed.",
            font=(FONT_FAMILY, 12), fg=TEXT_PRIMARY, bg=BG_CARD
        )
        lbl2.pack(pady=(0, 16))

        lbl3 = tk.Label(
            modal, text="What did you accomplish?", font=(FONT_FAMILY, 10, "bold"),
            fg=TEXT_MUTED, bg=BG_CARD
        )
        lbl3.pack(anchor="w", padx=32, pady=(0, 4))

        notes_entry = ttk.Entry(modal, style="Modern.TEntry")
        notes_entry.pack(fill=tk.X, padx=32, pady=(0, 20))
        notes_entry.focus_set()

        def _save():
            notes = notes_entry.get().strip()
            if self.current_session:
                self.current_session.notes = notes
                self.current_session.status = "COMPLETED"
            modal.destroy()
            self._save_and_exit()

        save_btn = tk.Button(
            modal, text="SAVE SESSION", font=(FONT_FAMILY, 11, "bold"),
            fg="#11111B", bg=ACCENT_BLUE, relief=tk.FLAT, bd=0, padx=20, pady=8,
            cursor="hand2", command=_save
        )
        save_btn.pack()

    def _save_and_exit(self):
        if self.current_session:
            actual = self.supervisor.timer.get_elapsed_seconds()
            self.current_session.actual_seconds = actual
            self.db_service.save_session(self.current_session)

        self.supervisor.end_session()
        self.on_session_finished()
