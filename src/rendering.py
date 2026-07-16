from __future__ import annotations

from pathlib import Path
import tkinter as tk

from PIL import Image, ImageTk

from .config import AppConfig
from .models import Animation, PetAnimation
from .pets.base import PetProfile


FrameSet = dict[PetAnimation, dict[int, list[ImageTk.PhotoImage]]]


class SpriteRenderer:
    def __init__(self, master: tk.Misc, config: AppConfig, profile: PetProfile) -> None:
        self.master = master
        self.config = config
        self.profile = profile

    def load(self, sprite_path: Path) -> FrameSet:
        with Image.open(sprite_path) as source:
            sheet = source.convert("RGBA")

        cell_w = sheet.width // self.profile.columns
        cell_h = sheet.height // self.profile.rows
        idle_target = self._median_visible_size(
            sheet,
            self.profile.animations["idle"],
            cell_w,
            cell_h,
        )
        raw_cells: dict[PetAnimation, list[Image.Image]] = {}

        for name, animation in self.profile.animations.items():
            cells: list[Image.Image] = []
            for column in animation.frames:
                box = (
                    column * cell_w,
                    animation.row * cell_h,
                    (column + 1) * cell_w,
                    (animation.row + 1) * cell_h,
                )
                cell = sheet.crop(box)
                if name in self.profile.normalize_states and self.config.normalize_hops:
                    cell = self._normalize_visible_size(cell, idle_target, cell_w, cell_h)
                cell = self._harden_alpha(cell, self.config.alpha_threshold)
                if self.config.scale != 1:
                    size = (
                        max(1, round(cell_w * self.config.scale)),
                        max(1, round(cell_h * self.config.scale)),
                    )
                    cell = cell.resize(size, Image.Resampling.NEAREST)
                cells.append(cell)
            raw_cells[name] = cells

        frames: FrameSet = {}
        for name, cells in raw_cells.items():
            original = [ImageTk.PhotoImage(cell, master=self.master) for cell in cells]
            mirrored = [
                ImageTk.PhotoImage(cell.transpose(Image.Transpose.FLIP_LEFT_RIGHT), master=self.master)
                for cell in cells
            ]
            fixed_direction = self.profile.movement_directions.get(name)
            if fixed_direction is not None:
                frames[name] = {1: original, -1: original}
            else:
                frames[name] = {
                    self.profile.original_facing: original,
                    -self.profile.original_facing: mirrored,
                }
        return frames

    @staticmethod
    def _median_visible_size(
        sheet: Image.Image,
        animation: Animation,
        cell_w: int,
        cell_h: int,
    ) -> tuple[int, int]:
        sizes: list[tuple[int, int]] = []
        for column in animation.frames:
            box = (
                column * cell_w,
                animation.row * cell_h,
                (column + 1) * cell_w,
                (animation.row + 1) * cell_h,
            )
            bbox = sheet.crop(box).getbbox()
            if bbox:
                sizes.append((bbox[2] - bbox[0], bbox[3] - bbox[1]))
        if not sizes:
            raise ValueError("The idle animation does not contain any visible pixels.")
        widths = sorted(width for width, _ in sizes)
        heights = sorted(height for _, height in sizes)
        return widths[len(widths) // 2], heights[len(heights) // 2]

    @staticmethod
    def _normalize_visible_size(
        cell: Image.Image,
        target: tuple[int, int],
        cell_w: int,
        cell_h: int,
    ) -> Image.Image:
        bbox = cell.getbbox()
        if not bbox:
            return cell
        content = cell.crop(bbox)
        target_w, target_h = target
        scale = min((target_w * 0.96) / content.width, (target_h * 0.96) / content.height, 1.7)
        if scale <= 1.02:
            return cell

        new_size = (max(1, round(content.width * scale)), max(1, round(content.height * scale)))
        content = content.resize(new_size, Image.Resampling.NEAREST)
        output = Image.new("RGBA", (cell_w, cell_h), (1, 2, 3, 0))
        x = round((bbox[0] + bbox[2]) / 2 - new_size[0] / 2)
        y = round(bbox[3] - new_size[1])
        x = max(0, min(cell_w - new_size[0], x))
        y = max(0, min(cell_h - new_size[1], y))
        output.alpha_composite(content, (x, y))
        return output

    @staticmethod
    def _harden_alpha(cell: Image.Image, threshold: int) -> Image.Image:
        cell = cell.convert("RGBA")
        pixels = cell.load()
        for y in range(cell.height):
            for x in range(cell.width):
                red, green, blue, alpha = pixels[x, y]
                pixels[x, y] = (1, 2, 3, 0) if alpha <= threshold else (red, green, blue, 255)
        return cell
