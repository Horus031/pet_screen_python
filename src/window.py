from __future__ import annotations

import sys
import time
import tkinter as tk
from collections.abc import Callable

from PIL import ImageTk

from .config import WINDOW_TRANSPARENT_KEY


class PetWindow:
    EXIT_CLICK_SEQUENCE = (1, 3, 1, 3)
    EXIT_CLICK_TIMEOUT_SECONDS = 3.0

    def __init__(self, title: str) -> None:
        self.root = tk.Tk()
        self.root.title(title)
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.configure(bg=WINDOW_TRANSPARENT_KEY)
        self.root.wm_attributes("-transparentcolor", WINDOW_TRANSPARENT_KEY)
        self.label = tk.Label(self.root, bg=WINDOW_TRANSPARENT_KEY, bd=0, highlightthickness=0)
        self.label.pack()
        self.root.bind("<Escape>", lambda _event: self.root.destroy())
        self.root.bind("<Button-1>", self._record_exit_click)
        self.root.bind("<Button-3>", self._record_exit_click)
        self._exit_clicks: list[int] = []
        self._last_exit_click = 0.0

    @property
    def screen_size(self) -> tuple[int, int]:
        return self.root.winfo_screenwidth(), self.root.winfo_screenheight()

    @property
    def pointer_position(self) -> tuple[int, int]:
        return self.root.winfo_pointerx(), self.root.winfo_pointery()

    def show_frame(self, frame: ImageTk.PhotoImage) -> None:
        self.label.configure(image=frame)

    def place(self, width: int, height: int, x: float, y: float) -> None:
        self.root.attributes("-topmost", True)
        self.root.geometry(f"{width}x{height}+{int(x)}+{int(y)}")

    def schedule(self, delay_ms: int, callback: Callable[[], None]) -> None:
        self.root.after(delay_ms, callback)

    def enable_click_through(self) -> None:
        if sys.platform != "win32":
            return
        try:
            import ctypes

            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
            ex_style = ctypes.windll.user32.GetWindowLongW(hwnd, -20)
            ctypes.windll.user32.SetWindowLongW(hwnd, -20, ex_style | 0x00000020 | 0x00080000)
        except Exception:
            pass
    
    def _close(self, _event=None) -> str:
        self.root.destroy()
        return "break"  
    
    def run(self) -> None:
        self.root.mainloop()

    def _record_exit_click(self, event: tk.Event) -> str | None:
        """Record a click for the exit sequence and close the window if the sequence is complete."""
        now = time.monotonic()
        if now - self._last_exit_click > self.EXIT_CLICK_TIMEOUT_SECONDS:
            self._exit_clicks.clear()
        self._last_exit_click = now

        expected_button = self.EXIT_CLICK_SEQUENCE[len(self._exit_clicks)]
        if event.num == expected_button:
            self._exit_clicks.append(event.num)
        else:
            self._exit_clicks = [event.num] if event.num == self.EXIT_CLICK_SEQUENCE[0] else []

        if tuple(self._exit_clicks) == self.EXIT_CLICK_SEQUENCE:
            self.root.destroy()
            return "break"
        return None