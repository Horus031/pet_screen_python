from __future__ import annotations

import argparse
from collections import deque
from dataclasses import dataclass
from pathlib import Path

from PIL import Image


@dataclass(frozen=True)
class Component:
    bbox: tuple[int, int, int, int]
    pixels: int

    @property
    def center(self) -> tuple[float, float]:
        left, top, right, bottom = self.bbox
        return (left + right) / 2, (top + bottom) / 2


@dataclass(frozen=True)
class FrameSource:
    main: Component
    fragments: tuple[Component, ...]

    @property
    def bbox(self) -> tuple[int, int, int, int]:
        components = (self.main, *self.fragments)
        return (
            min(component.bbox[0] for component in components),
            min(component.bbox[1] for component in components),
            max(component.bbox[2] for component in components),
            max(component.bbox[3] for component in components),
        )


def detect_components(image: Image.Image, alpha_threshold: int) -> list[Component]:
    width, height = image.size
    alpha = image.getchannel("A")
    mask = bytearray(1 if value > alpha_threshold else 0 for value in alpha.get_flattened_data())
    components: list[Component] = []

    for start in range(width * height):
        if not mask[start]:
            continue

        mask[start] = 0
        queue = deque([start])
        pixels = 0
        min_x = width
        min_y = height
        max_x = 0
        max_y = 0

        while queue:
            index = queue.popleft()
            y, x = divmod(index, width)
            pixels += 1
            min_x = min(min_x, x)
            min_y = min(min_y, y)
            max_x = max(max_x, x)
            max_y = max(max_y, y)

            if x > 0 and mask[index - 1]:
                mask[index - 1] = 0
                queue.append(index - 1)
            if x + 1 < width and mask[index + 1]:
                mask[index + 1] = 0
                queue.append(index + 1)
            if y > 0 and mask[index - width]:
                mask[index - width] = 0
                queue.append(index - width)
            if y + 1 < height and mask[index + width]:
                mask[index + width] = 0
                queue.append(index + width)

        components.append(Component((min_x, min_y, max_x + 1, max_y + 1), pixels))

    return components


def clean_alpha_components(
    image: Image.Image,
    alpha_threshold: int,
    minimum_component_pixels: int,
) -> Image.Image:
    """Keep only connected alpha regions large enough to belong to a sprite."""
    image = image.copy().convert("RGBA")
    width, height = image.size
    alpha = image.getchannel("A")
    mask = bytearray(1 if value > alpha_threshold else 0 for value in alpha.get_flattened_data())
    cleaned_alpha = bytearray(width * height)

    for start in range(width * height):
        if not mask[start]:
            continue
        mask[start] = 0
        queue = deque([start])
        pixels: list[int] = []
        while queue:
            index = queue.popleft()
            pixels.append(index)
            y, x = divmod(index, width)
            if x > 0 and mask[index - 1]:
                mask[index - 1] = 0
                queue.append(index - 1)
            if x + 1 < width and mask[index + 1]:
                mask[index + 1] = 0
                queue.append(index + 1)
            if y > 0 and mask[index - width]:
                mask[index - width] = 0
                queue.append(index - width)
            if y + 1 < height and mask[index + width]:
                mask[index + width] = 0
                queue.append(index + width)
        if len(pixels) >= minimum_component_pixels:
            for index in pixels:
                cleaned_alpha[index] = 255

    image.putalpha(Image.frombytes("L", image.size, bytes(cleaned_alpha)))
    cleaned = Image.new("RGBA", image.size, (0, 0, 0, 0))
    cleaned.alpha_composite(image)
    return cleaned


def group_main_components(
    components: list[Component],
    frame_counts: tuple[int, ...],
    minimum_main_pixels: int,
) -> list[list[Component]]:
    main_components = [component for component in components if component.pixels >= minimum_main_pixels]
    expected_total = sum(frame_counts)
    if len(main_components) != expected_total:
        sizes = sorted((component.pixels for component in components), reverse=True)
        raise ValueError(
            f"Detected {len(main_components)} main components, expected {expected_total}. "
            f"Adjust --minimum-main-pixels. Largest component sizes: {sizes[:expected_total + 5]}"
        )

    ordered = sorted(main_components, key=lambda component: (component.center[1], component.center[0]))
    rows: list[list[Component]] = []
    offset = 0
    for count in frame_counts:
        row = ordered[offset : offset + count]
        row.sort(key=lambda component: component.center[0])
        rows.append(row)
        offset += count
    return rows


def attach_fragments(
    all_components: list[Component],
    rows: list[list[Component]],
    *,
    minimum_fragment_pixels: int,
    minimum_main_pixels: int,
    maximum_fragment_distance: float,
) -> list[list[FrameSource]]:
    fragments = [
        component
        for component in all_components
        if minimum_fragment_pixels <= component.pixels < minimum_main_pixels
    ]
    assignments: dict[Component, list[Component]] = {
        main: [] for row in rows for main in row
    }

    for fragment in fragments:
        fragment_x, fragment_y = fragment.center
        nearest: Component | None = None
        nearest_distance = float("inf")
        for main in assignments:
            main_x, main_y = main.center
            distance = ((fragment_x - main_x) ** 2 + (fragment_y - main_y) ** 2) ** 0.5
            if distance < nearest_distance:
                nearest = main
                nearest_distance = distance
        if nearest is not None and nearest_distance <= maximum_fragment_distance:
            assignments[nearest].append(fragment)

    return [
        [FrameSource(main, tuple(assignments[main])) for main in row]
        for row in rows
    ]


def render_atlas(
    source: Image.Image,
    rows: list[list[FrameSource]],
    *,
    columns: int,
    cell_width: int,
    cell_height: int,
    padding: int,
    bottom_margin: int,
) -> Image.Image:
    atlas = Image.new("RGBA", (columns * cell_width, len(rows) * cell_height), (0, 0, 0, 0))

    for row_index, row in enumerate(rows):
        for column, frame in enumerate(row):
            left, top, right, bottom = frame.bbox
            crop = source.crop((max(0, left - padding), max(0, top - padding), min(source.width, right + padding), min(source.height, bottom + padding)))
            bbox = crop.getchannel("A").getbbox()
            if bbox:
                crop = crop.crop(bbox)

            available_width = cell_width - padding * 2
            available_height = cell_height - padding * 2 - bottom_margin
            if crop.width > available_width or crop.height > available_height:
                scale = min(available_width / crop.width, available_height / crop.height)
                crop = crop.resize(
                    (max(1, round(crop.width * scale)), max(1, round(crop.height * scale))),
                    Image.Resampling.LANCZOS,
                )

            x = column * cell_width + (cell_width - crop.width) // 2
            row_top = row_index * cell_height
            y = row_top + cell_height - bottom_margin - crop.height
            atlas.alpha_composite(crop, (x, y))

    return atlas


def build_report(
    source_path: Path,
    source: Image.Image,
    components: list[Component],
    rows: list[list[FrameSource]],
) -> str:
    lines = [
        f"source={source_path}",
        f"source_size={source.size}",
        f"detected_components={len(components)}",
        f"frame_rows={len(rows)}",
    ]
    for row_index, row in enumerate(rows):
        lines.append(f"row {row_index}: {len(row)} frames")
        for column, frame in enumerate(row):
            lines.append(
                f"  col {column}: bbox={frame.bbox} main_pixels={frame.main.pixels} "
                f"fragments={len(frame.fragments)}"
            )
    return "\n".join(lines) + "\n"


def parse_frame_counts(value: str) -> tuple[int, ...]:
    try:
        counts = tuple(int(part.strip()) for part in value.split(","))
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Frame counts must be comma-separated integers.") from exc
    if not counts or any(count <= 0 for count in counts):
        raise argparse.ArgumentTypeError("Every frame count must be greater than zero.")
    return counts


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Normalize a transparent, loosely arranged sprite sheet into a fixed grid.")
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--frame-counts", type=parse_frame_counts, required=True, help="Expected frames in each row, for example 7,8,7,5,6,7,8,8,8.")
    parser.add_argument("--columns", type=int, default=8)
    parser.add_argument("--cell-width", type=int, default=280)
    parser.add_argument("--cell-height", type=int, default=140)
    parser.add_argument("--alpha-threshold", type=int, default=32)
    parser.add_argument("--minimum-main-pixels", type=int, default=3000)
    parser.add_argument("--minimum-fragment-pixels", type=int, default=150)
    parser.add_argument("--maximum-fragment-distance", type=float, default=100)
    parser.add_argument("--padding", type=int, default=4)
    parser.add_argument("--bottom-margin", type=int, default=6)
    parser.add_argument("--report", type=Path)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    if args.columns < max(args.frame_counts):
        raise SystemExit("--columns cannot be smaller than the largest row frame count.")
    if not args.source.exists():
        raise SystemExit(f"Source image not found: {args.source}")

    with Image.open(args.source) as opened:
        source = clean_alpha_components(
            opened,
            args.alpha_threshold,
            args.minimum_fragment_pixels,
        )

    components = detect_components(source, args.alpha_threshold)
    main_rows = group_main_components(components, args.frame_counts, args.minimum_main_pixels)
    frame_rows = attach_fragments(
        components,
        main_rows,
        minimum_fragment_pixels=args.minimum_fragment_pixels,
        minimum_main_pixels=args.minimum_main_pixels,
        maximum_fragment_distance=args.maximum_fragment_distance,
    )
    atlas = render_atlas(
        source,
        frame_rows,
        columns=args.columns,
        cell_width=args.cell_width,
        cell_height=args.cell_height,
        padding=args.padding,
        bottom_margin=args.bottom_margin,
    )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    save_options = {"lossless": True, "quality": 100, "method": 6} if args.output.suffix.lower() == ".webp" else {}
    atlas.save(args.output, **save_options)

    report_path = args.report or args.output.with_suffix(".txt")
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        build_report(args.source, source, components, frame_rows),
        encoding="utf-8",
    )
    print(f"Wrote atlas: {args.output}")
    print(f"Wrote report: {report_path}")


if __name__ == "__main__":
    main()
