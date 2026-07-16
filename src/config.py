from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

WINDOW_TRANSPARENT_KEY = "#010203"


@dataclass(frozen=True)
class AppConfig:
    pet: str
    spritesheet: Path
    scale: float = 0.65
    bottom_margin: int = 8
    start_x: int = 120
    speed: float = 11
    hop_air_x_boost: float = 26
    decision_every: float = 3.5
    tongue_radius: float = 150
    attention_radius: float = 260
    tongue_cooldown: float = 2.2
    sleep_after: float = 30
    alpha_threshold: int = 12
    normalize_hops: bool = True
    click_through: bool = False

    def validate(self) -> None:
        if self.scale <= 0:
            raise ValueError("Scale must be greater than zero.")
        if self.speed < 0 or self.hop_air_x_boost < 0:
            raise ValueError("Movement speeds cannot be negative.")
        if self.decision_every <= 0 or self.tongue_cooldown < 0 or self.sleep_after < 0:
            raise ValueError("Behavior timers must use valid non-negative values.")
        if self.tongue_radius < 0 or self.attention_radius < self.tongue_radius:
            raise ValueError("Attention radius must be at least the non-negative tongue radius.")
        if not 0 <= self.alpha_threshold <= 255:
            raise ValueError("Alpha threshold must be between 0 and 255.")
