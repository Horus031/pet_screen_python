from __future__ import annotations

from ..models import Animation
from .base import PetProfile


CAT_PROFILE = PetProfile(
    name="cat",
    title="Calico Desktop Cat",
    sprite_filename="assets/pets/cat/spritesheet.webp",
    columns=8,
    rows=9,
    animations={
        "idle": Animation(0, tuple(range(7)), (280, 160, 160, 180, 180, 220, 320)),
        "hop_right": Animation(1, tuple(range(8)), (120,) * 8),
        "hop_left": Animation(2, tuple(range(7)), (120,) * 7),
        "chomp": Animation(3, tuple(range(5)), (150, 150, 170, 190, 280), loop=False),
        "jump": Animation(4, tuple(range(6)), (130, 130, 130, 130, 150, 240), loop=False),
        "sleep": Animation(5, tuple(range(7)), (220, 220, 240, 240, 260, 280, 900), loop=False),
        "happy": Animation(6, tuple(range(8)), (150,) * 7 + (260,), loop=False),
        "tongue": Animation(7, tuple(range(8)), (140,) * 7 + (220,), loop=False),
        "attention": Animation(8, tuple(range(8)), (150,) * 7 + (260,), loop=False),
    },
    movement_directions={"hop_left": -1, "hop_right": 1},
    dialogues=(
        "Meow!",
        "Bạn đang làm gì vậy?",
        "Cho mình một ít cá nhé!",
        "Đến giờ nghỉ mắt rồi.",
        "Mình sẽ trông màn hình giúp bạn.",
        "Meo meo!",
    ),
    speech_interval_seconds=(10.0, 25.0),
    speech_duration_seconds=3.5,
)
