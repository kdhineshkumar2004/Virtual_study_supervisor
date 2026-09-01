import tkinter as tk
from tkinter import ttk
from datetime import datetime
from study_supervisor.ui.styles import (
    BG_MAIN, BG_CARD, TEXT_PRIMARY, TEXT_MUTED, TEXT_DIM,
    ACCENT_BLUE, ACCENT_GREEN, FONT_FAMILY, CardFrame
)
from study_supervisor.services.database import DatabaseService

class HistoryView(tk.Frame):
    def __init__(self, parent, db_service: DatabaseService):
        super().__init__(parent, bg=BG_MAIN, padx=24, pady=24)
        self.db_service = db_service
        self._build_ui()

    def _build_ui(self):
        # Header
        header_frame = tk.Frame(self, bg=BG_MAIN)
        header_frame.pack(fill=tk.X, pady=(0, 16))

        title_label = tk.Label(
            header_frame,
            text="STUDY HISTORY",
            font=(FONT_FAMILY, 20, "bold"),
            fg=TEXT_PRIMARY,
            bg=BG_MAIN,
            anchor="w"
        )
        title_label.pack(fill=tk.X)

        # Scrollable Canvas container for history cards
        self.canvas = tk.Canvas(self, bg=BG_MAIN, highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.scroll_content = tk.Frame(self.canvas, bg=BG_MAIN)

        self.scroll_content.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )

        self.canvas_window = self.canvas.create_window((0, 0), window=self.scroll_content, anchor="nw")
        self.canvas.bind(
            "<Configure>",
            lambda e: self.canvas.itemconfig(self.canvas_window, width=e.width)
        )

        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.refresh_history()

    def refresh_history(self):
        for w in self.scroll_content.winfo_children():
            w.destroy()

        history_data = self.db_service.get_history(limit_days=30)

        if not history_data:
            empty_lbl = tk.Label(
                self.scroll_content,
                text="No past study history recorded yet.\nComplete sessions to track your daily progress!",
                font=(FONT_FAMILY, 11),
                fg=TEXT_DIM,
                bg=BG_MAIN,
                pady=40
            )
            empty_lbl.pack(fill=tk.BOTH, expand=True)
            return

        for day in history_data:
            # Parse Date
            try:
                dt = datetime.strptime(day.date_str, "%Y-%m-%d")
                formatted_date = dt.strftime("%B %d, %Y")
            except Exception:
                formatted_date = day.date_str

            card = CardFrame(self.scroll_content)
            card.pack(fill=tk.X, pady=(0, 14))

            # Header row
            head_row = tk.Frame(card.inner, bg=BG_CARD)
            head_row.pack(fill=tk.X, pady=(0, 10))

            date_lbl = tk.Label(
                head_row, text=formatted_date, font=(FONT_FAMILY, 12, "bold"),
                fg=TEXT_PRIMARY, bg=BG_CARD
            )
            date_lbl.pack(side=tk.LEFT)

            hrs = day.total_seconds // 3600
            mins = (day.total_seconds % 3600) // 60
            tot_str = f"Total: {hrs}h {mins}m" if hrs > 0 else f"Total: {mins}m"

            total_lbl = tk.Label(
                head_row, text=tot_str, font=(FONT_FAMILY, 11, "bold"),
                fg=ACCENT_BLUE, bg=BG_CARD
            )
            total_lbl.pack(side=tk.RIGHT)

            # Session rows
            for s in day.sessions:
                s_row = tk.Frame(card.inner, bg=BG_CARD, pady=3)
                s_row.pack(fill=tk.X)

                status_icon = "✓" if s.status == "COMPLETED" else "⏸"
                icon_lbl = tk.Label(
                    s_row, text=status_icon, font=(FONT_FAMILY, 10),
                    fg=ACCENT_GREEN if s.status == "COMPLETED" else TEXT_MUTED,
                    bg=BG_CARD, width=3
                )
                icon_lbl.pack(side=tk.LEFT)

                name_lbl = tk.Label(
                    s_row, text=s.task_name, font=(FONT_FAMILY, 11),
                    fg=TEXT_PRIMARY, bg=BG_CARD, anchor="w"
                )
                name_lbl.pack(side=tk.LEFT, fill=tk.X, expand=True)

                s_mins = s.actual_seconds // 60
                dur_lbl = tk.Label(
                    s_row, text=f"{s_mins} min", font=(FONT_FAMILY, 10),
                    fg=TEXT_MUTED, bg=BG_CARD
                )
                dur_lbl.pack(side=tk.RIGHT)
