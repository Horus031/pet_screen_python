from __future__ import annotations

import argparse
import random
import sys
import time
import tkinter as tk
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageTk


COLUMNS = 8
ROWS = 9
TRANSPARENT_KEY = "#00ff00"
WINDOW_TRANSPARENT_KEY = "#010203"
ORIGINAL_FACING = -1
DIRECTIONAL_STATES = {"hop_left", "hop_right"}
HOP_AIR_FRAME_INDEX = 2


def bundled_path(filename: str) -> Path:
    if hasattr(sys, "_MEIPASS"):
        return Path(getattr(sys, "_MEIPASS")) / filename
    return Path(__file__).with_name(filename)


@dataclass(frozen=True)
class Animation:
    row: int
    frames: tuple[int, ...]
    durations_ms: tuple[int, ...]
    loop: bool = True


ANIMATIONS: dict[str, Animation] = {
    "idle": Animation(0, (0, 1, 2, 3, 4, 5, 6), (280, 110, 110, 140, 140, 220, 320)),
    "hop_right": Animation(1, tuple(range(8)), (120, 120, 120, 120, 120, 120, 120, 220)),
    "hop_left": Animation(2, tuple(range(8)), (120, 120, 120, 120, 120, 120, 120, 220)),
    "chomp": Animation(3, (0, 1, 2, 3), (140, 140, 140, 280), loop=False),
    "jump": Animation(4, (0, 1, 2, 3, 4), (140, 140, 140, 140, 280), loop=False),
    "sleep": Animation(5, (0, 1, 2, 3, 4, 5, 6), (140, 140, 140, 140, 140, 140, 1000), loop=False),
    "happy": Animation(6, (0, 1, 2, 3, 4, 5), (150, 150, 150, 150, 150, 260), loop=False),
    "tongue": Animation(7, (0, 1, 2, 3, 4, 5), (120, 120, 120, 120, 120, 220), loop=False),
    "attention": Animation(8, (0, 1, 2, 3, 4, 5), (150, 150, 150, 150, 150, 280), loop=False),
}


class FrogScreenPet:
    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.sprite_path = Path(args.spritesheet).resolve()
        if not self.sprite_path.exists():
            raise FileNotFoundError(f"Spritesheet not found: {self.sprite_path}")

        self.root = tk.Tk()
        self.root.title("Mochi Pacman Frog")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.configure(bg=WINDOW_TRANSPARENT_KEY)
        self.root.wm_attributes("-transparentcolor", WINDOW_TRANSPARENT_KEY)

        self.frames = self._load_frames(args.scale)
        self.pet_w, self.pet_h = self.frames["idle"][ORIGINAL_FACING][0].width(), self.frames["idle"][ORIGINAL_FACING][0].height()
        self.screen_w = self.root.winfo_screenwidth()
        self.screen_h = self.root.winfo_screenheight()

        self.label = tk.Label(self.root, bg=WINDOW_TRANSPARENT_KEY, bd=0, highlightthickness=0)
        self.label.pack()
        self.label.bind("<Button-3>", lambda _event: self.root.destroy())
        self.root.bind("<Escape>", lambda _event: self.root.destroy())

        self.x = max(0, min(args.start_x, self.screen_w - self.pet_w))
        self.y = self.screen_h - self.pet_h - args.bottom_margin
        self.direction = random.choice((-1, 1))
        self.state = "idle"
        self.frame_index = 0
        self.last_motion_change = time.monotonic()
        self.last_interaction = time.monotonic()
        self.last_tongue = 0.0
        self.active_until = 0.0
        self.sleeping = False

        self._set_click_through(args.click_through)
        self.root.geometry(f"{self.pet_w}x{self.pet_h}+{int(self.x)}+{int(self.y)}")
        self._tick()

    def _load_frames(self, scale: float) -> dict[str, dict[int, list[ImageTk.PhotoImage]]]:
        sheet = Image.open(self.sprite_path).convert("RGBA")
        cell_w = sheet.width // COLUMNS
        cell_h = sheet.height // ROWS
        raw_cells: dict[str, list[Image.Image]] = {}
        idle_target = self._median_visible_size(sheet, ANIMATIONS["idle"], cell_w, cell_h)

        for name, anim in ANIMATIONS.items():
            cells: list[Image.Image] = []
            for column in anim.frames:
                box = (column * cell_w, anim.row * cell_h, (column + 1) * cell_w, (anim.row + 1) * cell_h)
                cell = sheet.crop(box)
                if name in {"hop_left", "hop_right"} and self.args.normalize_hops:
                    cell = self._normalize_visible_size(cell, idle_target, cell_w, cell_h)
                cell = self._harden_alpha(cell, self.args.alpha_threshold)
                if scale != 1:
                    size = (max(1, round(cell_w * scale)), max(1, round(cell_h * scale)))
                    cell = cell.resize(size, Image.Resampling.NEAREST)
                cells.append(cell)
            raw_cells[name] = cells

        frames: dict[str, dict[int, list[ImageTk.PhotoImage]]] = {}
        for name, cells in raw_cells.items():
            original = [ImageTk.PhotoImage(cell) for cell in cells]
            mirrored = [ImageTk.PhotoImage(cell.transpose(Image.Transpose.FLIP_LEFT_RIGHT)) for cell in cells]
            if name == "hop_right":
                frames[name] = {1: original, -1: original}
            elif name == "hop_left":
                frames[name] = {-1: original, 1: original}
            else:
                frames[name] = {
                    ORIGINAL_FACING: original,
                    -ORIGINAL_FACING: mirrored,
                }
        return frames

    def _median_visible_size(self, sheet: Image.Image, anim: Animation, cell_w: int, cell_h: int) -> tuple[int, int]:
        widths: list[int] = []
        heights: list[int] = []
        for column in anim.frames:
            box = (column * cell_w, anim.row * cell_h, (column + 1) * cell_w, (anim.row + 1) * cell_h)
            bbox = sheet.crop(box).getbbox()
            if bbox:
                widths.append(bbox[2] - bbox[0])
                heights.append(bbox[3] - bbox[1])
        widths.sort()
        heights.sort()
        return widths[len(widths) // 2], heights[len(heights) // 2]

    def _normalize_visible_size(self, cell: Image.Image, target: tuple[int, int], cell_w: int, cell_h: int) -> Image.Image:
        bbox = cell.getbbox()
        if not bbox:
            return cell
        content = cell.crop(bbox)
        source_w, source_h = content.size
        target_w, target_h = target
        scale = min((target_w * 0.96) / source_w, (target_h * 0.96) / source_h, 1.7)
        if scale <= 1.02:
            return cell

        new_size = (max(1, round(source_w * scale)), max(1, round(source_h * scale)))
        content = content.resize(new_size, Image.Resampling.NEAREST)
        out = Image.new("RGBA", (cell_w, cell_h), (1, 2, 3, 0))
        center_x = (bbox[0] + bbox[2]) / 2
        bottom_y = bbox[3]
        x = round(center_x - new_size[0] / 2)
        y = round(bottom_y - new_size[1])
        x = max(0, min(cell_w - new_size[0], x))
        y = max(0, min(cell_h - new_size[1], y))
        out.alpha_composite(content, (x, y))
        return out

    def _harden_alpha(self, cell: Image.Image, threshold: int) -> Image.Image:
        cell = cell.convert("RGBA")
        pixels = cell.load()
        for y in range(cell.height):
            for x in range(cell.width):
                r, g, b, a = pixels[x, y]
                if a <= threshold:
                    pixels[x, y] = (1, 2, 3, 0)
                else:
                    pixels[x, y] = (r, g, b, 255)
        return cell

    def _set_click_through(self, enabled: bool) -> None:
        if not enabled or sys.platform != "win32":
            return
        try:
            import ctypes

            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
            ex_style = ctypes.windll.user32.GetWindowLongW(hwnd, -20)
            ctypes.windll.user32.SetWindowLongW(hwnd, -20, ex_style | 0x00000020 | 0x00080000)
        except Exception:
            pass

    def _set_state(self, state: str, active_for: float = 0.0) -> None:
        if state == self.state:
            return
        self.state = state
        self.frame_index = 0
        self.active_until = time.monotonic() + active_for

    def _facing_for_state(self) -> int:
        if self.state == "hop_right":
            return 1
        if self.state == "hop_left":
            return -1
        return 1 if self.direction > 0 else -1

    def _distance_to_mouse(self) -> float:
        mx = self.root.winfo_pointerx()
        my = self.root.winfo_pointery()
        cx = self.x + self.pet_w / 2
        cy = self.y + self.pet_h / 2
        return ((mx - cx) ** 2 + (my - cy) ** 2) ** 0.5

    def _update_behavior(self) -> None:
        now = time.monotonic()
        mouse_distance = self._distance_to_mouse()

        if mouse_distance <= self.args.tongue_radius and now - self.last_tongue >= self.args.tongue_cooldown:
            mouse_x = self.root.winfo_pointerx()
            self.direction = 1 if mouse_x >= self.x + self.pet_w / 2 else -1
            self.last_interaction = now
            self.last_tongue = now
            self.sleeping = False
            self._set_state("tongue", active_for=0.9)
            return

        if mouse_distance <= self.args.attention_radius:
            mouse_x = self.root.winfo_pointerx()
            self.direction = 1 if mouse_x >= self.x + self.pet_w / 2 else -1
            self.last_interaction = now
            if self.state not in {"tongue", "happy", "attention"} and now >= self.active_until:
                self.sleeping = False
                self._set_state("attention", active_for=1.1)
            return

        if now - self.last_interaction >= self.args.sleep_after:
            self.sleeping = True
            self._set_state("sleep")
            return

        if now < self.active_until:
            return

        if self.state in {"tongue", "attention"}:
            self._set_state("happy", active_for=1.0)
            return
        if self.state == "happy":
            self._set_state("idle")
            return

        if now - self.last_motion_change >= self.args.decision_every:
            self.last_motion_change = now
            choice = random.random()
            if choice < 0.58:
                self.direction = random.choice((-1, 1))
                self._set_state("hop_right" if self.direction > 0 else "hop_left")
            elif choice < 0.78:
                self._set_state("jump", active_for=0.9)
            elif choice < 0.90:
                self._set_state("chomp", active_for=0.8)
            else:
                self._set_state("idle")

    def _move_if_needed(self) -> None:
        if self.state not in {"hop_right", "hop_left"}:
            return

        self.direction = 1 if self.state == "hop_right" else -1
        frame_speed = self.args.speed
        if self.frame_index == HOP_AIR_FRAME_INDEX:
            frame_speed += self.args.hop_air_x_boost
        self.x += self.direction * frame_speed

        if self.x <= 0:
            self.x = 0
            self.direction = 1
            self._set_state("hop_right")
        elif self.x >= self.screen_w - self.pet_w:
            self.x = self.screen_w - self.pet_w
            self.direction = -1
            self._set_state("hop_left")

        self._place_window()

    def _place_window(self) -> None:
        self.root.attributes("-topmost", True)
        self.screen_w = self.root.winfo_screenwidth()
        self.screen_h = self.root.winfo_screenheight()
        self.x = max(0, min(self.x, self.screen_w - self.pet_w))
        self.y = self.screen_h - self.pet_h - self.args.bottom_margin
        self.root.geometry(f"{self.pet_w}x{self.pet_h}+{int(self.x)}+{int(self.y)}")

    def _tick(self) -> None:
        anim = ANIMATIONS[self.state]
        frames = self.frames[self.state][self._facing_for_state()]
        self.label.configure(image=frames[self.frame_index])

        self._move_if_needed()
        self._update_behavior()
        self._place_window()

        delay = anim.durations_ms[self.frame_index]
        self.frame_index += 1
        if self.frame_index >= len(frames):
            self.frame_index = 0 if anim.loop else len(frames) - 1

        self.root.after(delay, self._tick)

    def run(self) -> None:
        self.root.mainloop()


def parse_args() -> argparse.Namespace:
    default_sprite = bundled_path("spritesheet.webp")
    parser = argparse.ArgumentParser(description="Run Mochi Pacman Frog as a transparent desktop pet.")
    parser.add_argument("--spritesheet", default=str(default_sprite), help="Path to the v2 pet spritesheet PNG/WebP.")
    parser.add_argument("--scale", type=float, default=0.65, help="Sprite scale. 0.65 is a good laptop-size default.")
    parser.add_argument("--bottom-margin", type=int, default=8, help="Pixels above the bottom of the primary screen.")
    parser.add_argument("--start-x", type=int, default=120, help="Initial X position.")
    parser.add_argument("--speed", type=float, default=11, help="Pixels moved per hop animation frame.")
    parser.add_argument("--hop-air-x-boost", type=float, default=26, help="Extra horizontal pixels moved on hop frame index 2.")
    parser.add_argument("--decision-every", type=float, default=3.5, help="Seconds between autonomous behavior choices.")
    parser.add_argument("--tongue-radius", type=float, default=150, help="Mouse distance that triggers tongue catching.")
    parser.add_argument("--attention-radius", type=float, default=260, help="Mouse distance that triggers attention behavior.")
    parser.add_argument("--tongue-cooldown", type=float, default=2.2, help="Minimum seconds between tongue catches.")
    parser.add_argument("--sleep-after", type=float, default=1800, help="Seconds without nearby mouse interaction before sleeping.")
    parser.add_argument("--alpha-threshold", type=int, default=12, help="Alpha cutoff used to remove green halo pixels.")
    parser.add_argument("--normalize-hops", action=argparse.BooleanOptionalAction, default=True, help="Scale hop frames closer to idle size.")
    parser.add_argument("--click-through", action="store_true", help="Let mouse clicks pass through the pet window on Windows.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    pet = FrogScreenPet(args)
    pet.run()


if __name__ == "__main__":
    main()
