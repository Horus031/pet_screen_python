from __future__ import annotations

import tkinter as tk

from .config import WINDOW_TRANSPARENT_KEY


class SpeechWindow:
    WIDTH = 220
    HEIGHT = 82
    GAP_ABOVE_PET = 8

    def __init__(self, parent: tk.Tk) -> None:
        self.window = tk.Toplevel(parent)
        self.window.overrideredirect(True)
        self.window.attributes("-topmost", True)
        self.window.configure(bg=WINDOW_TRANSPARENT_KEY)
        self.window.wm_attributes("-transparentcolor", WINDOW_TRANSPARENT_KEY)

        self.canvas = tk.Canvas(
            self.window,
            width=self.WIDTH,
            height=self.HEIGHT,
            bg=WINDOW_TRANSPARENT_KEY,
            bd=0,
            highlightthickness=0,
        )
        self.canvas.pack()
        self._current_text = ""
        self._current_tail_x = self.WIDTH // 2
        self._visible = False
        self.window.withdraw()

    def show(self, text: str, x: float, y: float, tail_x: float) -> None:
        bounded_tail_x = round(max(18, min(tail_x, self.WIDTH - 18)))
        if text != self._current_text or bounded_tail_x != self._current_tail_x:
            self._draw(text, bounded_tail_x)
            self._current_text = text
            self._current_tail_x = bounded_tail_x
        self.window.geometry(f"{self.WIDTH}x{self.HEIGHT}+{int(x)}+{int(y)}")
        self.window.attributes("-topmost", True)
        if not self._visible:
            self.window.deiconify()
            self._visible = True

    def hide(self) -> None:
        if self._visible:
            self.window.withdraw()
            self._visible = False
        self._current_text = ""

    def _draw(self, text: str, tail_x: int) -> None:
        self.canvas.delete("all")
        body_bottom = self.HEIGHT - 18
        self.canvas.create_rectangle(
            3,
            3,
            self.WIDTH - 3,
            body_bottom,
            fill="#fffdf2",
            outline="#29231f",
            width=3,
        )
        self.canvas.create_polygon(
            tail_x - 10,
            body_bottom - 1,
            tail_x,
            self.HEIGHT - 3,
            tail_x + 10,
            body_bottom - 1,
            fill="#fffdf2",
            outline="#29231f",
            width=3,
        )
        self.canvas.create_text(
            self.WIDTH // 2,
            body_bottom // 2,
            text=text,
            width=self.WIDTH - 28,
            justify="center",
            fill="#29231f",
            font=("Segoe UI", 10, "bold"),
        )
