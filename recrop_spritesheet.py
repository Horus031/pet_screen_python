from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from pathlib import Path

from PIL import Image


CELL_W = 320
CELL_H = 208
COLUMNS = 8
HOP_AIR_FRAME_INDEX = 2
HOP_AIR_FRAME_MIN_LIFT = 40

ROOT = Path(__file__).resolve().parent
PACKED_BACKUP = ROOT / "spritesheet_packed_backup.webp"
SOURCE = PACKED_BACKUP if PACKED_BACKUP.exists() else ROOT / "spritesheet.webp"
OUTPUT = ROOT / "spritesheet_recropped.webp"
OUTPUT_PNG = ROOT / "spritesheet_recropped.png"
REPORT = ROOT / "recrop_report.txt"

ROWS = [
    ("idle", 7),
    ("hop_right", 8),
    ("hop_left", 8),
    ("chomp", 4),
    ("jump", 5),
    ("sleep", 8),
    ("happy", 6),
    ("tongue", 6),
    ("attention", 6),
]

ROW_BANDS = [
    (0, 190),
    (190, 400),
    (400, 625),
    (625, 830),
    (830, 1120),
    (1120, 1340),
    (1340, 1565),
    (1565, 1760),
    (1760, 1960),
]


@dataclass
class Component:
    bbox: tuple[int, int, int, int]
    pixels: int

    @property
    def x(self) -> int:
        return self.bbox[0]

    @property
    def y(self) -> int:
        return self.bbox[1]

    @property
    def w(self) -> int:
        return self.bbox[2] - self.bbox[0]

    @property
    def h(self) -> int:
        return self.bbox[3] - self.bbox[1]

    @property
    def center_y(self) -> float:
        return (self.bbox[1] + self.bbox[3]) / 2


def components_from_alpha(image: Image.Image, alpha_threshold: int = 8) -> list[Component]:
    alpha = image.getchannel("A")
    width, height = image.size
    visited = bytearray(width * height)
    components: list[Component] = []

    for y in range(height):
        for x in range(width):
            idx = y * width + x
            if visited[idx] or alpha.getpixel((x, y)) <= alpha_threshold:
                continue

            queue = deque([(x, y)])
            visited[idx] = 1
            min_x = max_x = x
            min_y = max_y = y
            count = 0

            while queue:
                px, py = queue.popleft()
                count += 1
                min_x = min(min_x, px)
                max_x = max(max_x, px)
                min_y = min(min_y, py)
                max_y = max(max_y, py)

                for nx, ny in ((px + 1, py), (px - 1, py), (px, py + 1), (px, py - 1)):
                    if nx < 0 or ny < 0 or nx >= width or ny >= height:
                        continue
                    nidx = ny * width + nx
                    if visited[nidx] or alpha.getpixel((nx, ny)) <= alpha_threshold:
                        continue
                    visited[nidx] = 1
                    queue.append((nx, ny))

            if count >= 350:
                components.append(Component((min_x, min_y, max_x + 1, max_y + 1), count))

    return components


def group_rows(components: list[Component], row_gap: int = 45) -> list[list[Component]]:
    rows: list[list[Component]] = []
    for component in sorted(components, key=lambda c: c.center_y):
        for row in rows:
            row_center = sum(c.center_y for c in row) / len(row)
            if abs(component.center_y - row_center) <= row_gap:
                row.append(component)
                break
        else:
            rows.append([component])

    for row in rows:
        row.sort(key=lambda c: c.x)
    rows.sort(key=lambda row: sum(c.center_y for c in row) / len(row))
    return rows


def group_rows_by_band(components: list[Component]) -> list[list[Component]]:
    rows: list[list[Component]] = [[] for _ in ROW_BANDS]
    for component in components:
        for index, (top, bottom) in enumerate(ROW_BANDS):
            if top <= component.center_y < bottom:
                rows[index].append(component)
                break
        else:
            raise ValueError(f"component outside row bands: {component}")

    for row in rows:
        row.sort(key=lambda c: c.x)
    return rows


def paste_centered(
    sheet: Image.Image,
    source: Image.Image,
    component: Component,
    row: int,
    col: int,
    y_lift: int = 0,
) -> None:
    padding = 2
    x0, y0, x1, y1 = component.bbox
    crop = source.crop((max(0, x0 - padding), max(0, y0 - padding), min(source.width, x1 + padding), min(source.height, y1 + padding)))
    bbox = crop.getbbox()
    if bbox:
        crop = crop.crop(bbox)

    if crop.width > CELL_W - 4 or crop.height > CELL_H - 4:
        scale = min((CELL_W - 4) / crop.width, (CELL_H - 4) / crop.height)
        crop = crop.resize((round(crop.width * scale), round(crop.height * scale)), Image.Resampling.LANCZOS)

    x = col * CELL_W + (CELL_W - crop.width) // 2
    row_top = row * CELL_H
    y = row_top + CELL_H - crop.height - 8 - y_lift
    y = max(row_top + 2, y)
    sheet.alpha_composite(crop, (x, y))


def main() -> None:
    source = Image.open(SOURCE).convert("RGBA")
    components = components_from_alpha(source)
    grouped = group_rows_by_band(components)

    expected_counts = [count for _, count in ROWS]
    found_counts = [len(row) for row in grouped]
    if found_counts != expected_counts:
        raise SystemExit(f"Unexpected row counts. found={found_counts}, expected={expected_counts}")

    atlas = Image.new("RGBA", (CELL_W * COLUMNS, CELL_H * len(ROWS)), (0, 0, 0, 0))
    lines = [f"source={SOURCE}", f"source_size={source.size}", f"components={len(components)}"]

    for row_index, ((name, count), row_components) in enumerate(zip(ROWS, grouped)):
        lines.append(f"row {row_index} {name}: {count} frames")
        reference_bottom = max(component.bbox[3] for component in row_components[:count])
        for col, component in enumerate(row_components[:count]):
            source_lift = reference_bottom - component.bbox[3]
            if name == "jump":
                y_lift = source_lift
            elif name in {"hop_right", "hop_left"} and col == HOP_AIR_FRAME_INDEX:
                y_lift = max(source_lift, HOP_AIR_FRAME_MIN_LIFT)
            else:
                y_lift = 0
            paste_centered(atlas, source, component, row_index, col, y_lift=y_lift)
            lines.append(f"  col {col}: bbox={component.bbox} pixels={component.pixels} y_lift={y_lift}")

    atlas.save(OUTPUT_PNG)
    atlas.save(OUTPUT, lossless=True, quality=100, method=6)
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {OUTPUT}")
    print(f"wrote {OUTPUT_PNG}")
    print(f"wrote {REPORT}")


if __name__ == "__main__":
    main()
