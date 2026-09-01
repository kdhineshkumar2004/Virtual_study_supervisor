import tkinter as tk
from tkinter import ttk

# Modern Dark Color Palette (Catppuccin Slate Theme)
BG_MAIN = "#181825"
BG_CARD = "#1E1E2E"
BG_CARD_BORDER = "#313244"
BG_INPUT = "#313244"

TEXT_PRIMARY = "#CDD6F4"
TEXT_MUTED = "#A6ADC8"
TEXT_DIM = "#6C7086"

ACCENT_BLUE = "#89B4FA"
ACCENT_GREEN = "#A6E3A1"
ACCENT_YELLOW = "#F9E2AF"
ACCENT_RED = "#F38BA8"
ACCENT_PURPLE = "#CBA6F7"

FONT_FAMILY = "Segoe UI"

class CardFrame(tk.Frame):
    """Custom Card container with sleek padding, border and dark background."""
    def __init__(self, parent, bg=BG_CARD, border_color=BG_CARD_BORDER, padx=16, pady=16, *args, **kwargs):
        super().__init__(parent, bg=border_color, padx=1, pady=1, *args, **kwargs)
        self.inner = tk.Frame(self, bg=bg, padx=padx, pady=pady)
        self.inner.pack(fill=tk.BOTH, expand=True)

def setup_styles(root: tk.Tk):
    root.configure(bg=BG_MAIN)
    style = ttk.Style(root)
    style.theme_use("clam")

    # Entry style
    style.configure(
        "Modern.TEntry",
        fieldbackground=BG_INPUT,
        foreground=TEXT_PRIMARY,
        insertcolor=TEXT_PRIMARY,
        bordercolor=BG_CARD_BORDER,
        lightcolor=BG_CARD_BORDER,
        darkcolor=BG_CARD_BORDER,
        padding=10,
        font=(FONT_FAMILY, 11)
    )

    # Combobox style
    style.configure(
        "Modern.TCombobox",
        fieldbackground=BG_INPUT,
        background=BG_INPUT,
        foreground=TEXT_PRIMARY,
        arrowcolor=ACCENT_BLUE,
        bordercolor=BG_CARD_BORDER,
        lightcolor=BG_CARD_BORDER,
        darkcolor=BG_CARD_BORDER,
        padding=8,
        font=(FONT_FAMILY, 11)
    )
    style.map(
        "Modern.TCombobox",
        fieldbackground=[("readonly", BG_INPUT)],
        foreground=[("readonly", TEXT_PRIMARY)],
        selectbackground=[("readonly", BG_INPUT)],
        selectforeground=[("readonly", TEXT_PRIMARY)]
    )

    # Progressbar style
    style.configure(
        "Goal.Horizontal.TProgressbar",
        troughcolor=BG_INPUT,
        background=ACCENT_BLUE,
        thickness=14,
        bordercolor=BG_MAIN,
        lightcolor=ACCENT_BLUE,
        darkcolor=ACCENT_BLUE
    )
