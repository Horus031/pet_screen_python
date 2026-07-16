from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


PetAnimation = Literal[
    "idle",
    "hop_right",
    "hop_left",
    "chomp",
    "jump",
    "sleep",
    "happy",
    "tongue",
    "attention",
]


@dataclass(frozen=True)
class Animation:
    row: int
    frames: tuple[int, ...]
    durations_ms: tuple[int, ...]
    loop: bool = True


@dataclass
class PetState:
    x: float
    y: float
    direction: int
    animation: PetAnimation = "idle"
    frame_index: int = 0
    last_motion_change: float = 0.0
    last_interaction: float = 0.0
    last_tongue: float = 0.0
    active_until: float = 0.0
    sleeping: bool = False

    def set_animation(self, animation: PetAnimation, now: float, active_for: float = 0.0) -> None:
        if animation == self.animation:
            return
        self.animation = animation
        self.frame_index = 0
        self.active_until = now + active_for

    def facing(self) -> int:
        return 1 if self.direction > 0 else -1
