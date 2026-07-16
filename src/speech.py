from __future__ import annotations

import random
from dataclasses import dataclass

from .pets.base import PetProfile


@dataclass
class SpeechState:
    text: str = ""
    visible_until: float = 0.0

    def is_visible(self, now: float) -> bool:
        return bool(self.text) and now < self.visible_until


class SpeechController:
    def __init__(
        self,
        profile: PetProfile,
        *,
        now: float,
        random_source: random.Random | None = None,
    ) -> None:
        self.profile = profile
        self.state = SpeechState()
        self.random = random_source or random.Random()
        self.next_speech_at = now + self._next_interval()

    def update(self, now: float) -> SpeechState:
        if self.state.text and now >= self.state.visible_until:
            self.state.text = ""

        if not self.profile.dialogues or self.state.is_visible(now) or now < self.next_speech_at:
            return self.state

        self.state.text = self.random.choice(self.profile.dialogues)
        self.state.visible_until = now + self.profile.speech_duration_seconds
        self.next_speech_at = self.state.visible_until + self._next_interval()
        return self.state

    def _next_interval(self) -> float:
        minimum, maximum = self.profile.speech_interval_seconds
        return self.random.uniform(minimum, maximum)
