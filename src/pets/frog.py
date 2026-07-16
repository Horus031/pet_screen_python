from __future__ import annotations

from ..models import Animation
from .base import PetProfile


FROG_PROFILE = PetProfile(
    name="frog",
    title="Mochi Pacman Frog",
    sprite_filename="spritesheet.webp",
    columns=8,
    rows=9,
    animations={
        "idle": Animation(0, (0, 1, 2, 3, 4, 5, 6), (280, 110, 110, 140, 140, 220, 320)),
        "hop_right": Animation(1, tuple(range(8)), (120, 120, 120, 120, 120, 120, 120, 220)),
        "hop_left": Animation(2, tuple(range(8)), (120, 120, 120, 120, 120, 120, 120, 220)),
        "chomp": Animation(3, (0, 1, 2, 3), (140, 140, 140, 280), loop=False),
        "jump": Animation(4, (0, 1, 2, 3, 4), (140, 140, 140, 140, 280), loop=False),
        "sleep": Animation(5, (0, 1, 2, 3, 4, 5, 6), (140, 140, 140, 140, 140, 140, 1000), loop=False),
        "happy": Animation(6, (0, 1, 2, 3, 4, 5), (150, 150, 150, 150, 150, 260), loop=False),
        "tongue": Animation(7, (0, 1, 2, 3, 4, 5), (120, 120, 120, 120, 120, 220), loop=False),
        "attention": Animation(8, (0, 1, 2, 3, 4, 5), (150, 150, 150, 150, 150, 280), loop=False),
    },
    normalize_states=frozenset({"hop_left", "hop_right"}),
    movement_directions={"hop_left": -1, "hop_right": 1},
    air_frame_index=2,
    dialogues=(
        "Ribbit!",
        "Có con ruồi nào gần đây không?",
        "Mình đang canh màn hình giúp bạn.",
        "Nghỉ mắt một chút nhé!",
        "Hôm nay là một ngày xanh lá.",
        "Đừng quên uống nước!",
    ),
    speech_interval_seconds=(12.0, 30.0),
    speech_duration_seconds=3.5,
)
