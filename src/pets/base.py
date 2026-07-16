from __future__ import annotations

from dataclasses import dataclass, field

from ..models import Animation, PetAnimation


@dataclass(frozen=True)
class PetProfile:
    name: str
    title: str
    sprite_filename: str
    columns: int
    rows: int
    animations: dict[PetAnimation, Animation]
    original_facing: int = -1
    normalize_states: frozenset[PetAnimation] = field(default_factory=frozenset)
    movement_directions: dict[PetAnimation, int] = field(default_factory=dict)
    air_frame_index: int | None = None
    dialogues: tuple[str, ...] = ()
    speech_interval_seconds: tuple[float, float] = (12.0, 30.0)
    speech_duration_seconds: float = 3.5

    def validate(self) -> None:
        if self.columns <= 0 or self.rows <= 0:
            raise ValueError("Pet profile rows and columns must be positive.")
        if "idle" not in self.animations:
            raise ValueError("Pet profile must define an idle animation.")
        for name, animation in self.animations.items():
            if len(animation.frames) != len(animation.durations_ms):
                raise ValueError(f"Animation '{name}' has mismatched frames and durations.")
            if not 0 <= animation.row < self.rows:
                raise ValueError(f"Animation '{name}' uses row {animation.row} outside the sprite grid.")
            if any(frame < 0 or frame >= self.columns for frame in animation.frames):
                raise ValueError(f"Animation '{name}' uses a frame outside the sprite grid.")
        minimum_interval, maximum_interval = self.speech_interval_seconds
        if minimum_interval <= 0 or maximum_interval < minimum_interval:
            raise ValueError("Speech interval must be a positive minimum/maximum range.")
        if self.speech_duration_seconds <= 0:
            raise ValueError("Speech duration must be greater than zero.")
        if any(not dialogue.strip() for dialogue in self.dialogues):
            raise ValueError("Pet dialogues cannot contain empty text.")
