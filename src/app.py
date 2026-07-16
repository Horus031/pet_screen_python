from __future__ import annotations

import random
import time

from .behavior import update_behavior
from .config import AppConfig
from .models import PetState
from .movement import update_movement
from .pets.base import PetProfile
from .rendering import SpriteRenderer
from .speech import SpeechController
from .speech_window import SpeechWindow
from .window import PetWindow


class DesktopPetApp:
    def __init__(self, config: AppConfig, profile: PetProfile) -> None:
        self.config = config
        self.profile = profile
        self.config.validate()
        self.profile.validate()

        self.sprite_path = config.spritesheet.resolve()
        if not self.sprite_path.exists():
            raise FileNotFoundError(f"Spritesheet not found: {self.sprite_path}")

        self.window = PetWindow(profile.title)
        self.frames = SpriteRenderer(self.window.root, config, profile).load(self.sprite_path)
        idle_frame = self.frames["idle"][profile.original_facing][0]
        self.pet_width, self.pet_height = idle_frame.width(), idle_frame.height()
        screen_width, screen_height = self.window.screen_size

        now = time.monotonic()
        self.state = PetState(
            x=max(0, min(config.start_x, screen_width - self.pet_width)),
            y=screen_height - self.pet_height - config.bottom_margin,
            direction=random.choice((-1, 1)),
            last_motion_change=now,
            last_interaction=now,
        )
        self.speech = SpeechController(profile, now=now)
        self.speech_window = SpeechWindow(self.window.root)

        if config.click_through:
            self.window.enable_click_through()
        self._place_window()
        self._tick()

    def _tick(self) -> None:
        now = time.monotonic()
        mouse_x, mouse_y = self.window.pointer_position
        center_x = self.state.x + self.pet_width / 2
        center_y = self.state.y + self.pet_height / 2
        mouse_distance = ((mouse_x - center_x) ** 2 + (mouse_y - center_y) ** 2) ** 0.5

        update_behavior(
            self.state,
            self.config,
            now=now,
            mouse_distance=mouse_distance,
            mouse_x=mouse_x,
            pet_center_x=center_x,
        )

        displayed_animation = self.state.animation
        animation = self.profile.animations[displayed_animation]
        frames = self.frames[displayed_animation][self.state.facing()]
        displayed_index = min(self.state.frame_index, len(frames) - 1)
        self.window.show_frame(frames[displayed_index])

        screen_width, _ = self.window.screen_size
        update_movement(
            self.state,
            self.config,
            self.profile,
            screen_width=screen_width,
            pet_width=self.pet_width,
            now=now,
        )
        self._place_window()
        self._update_speech(now)

        delay = animation.durations_ms[displayed_index]
        if self.state.animation == displayed_animation:
            next_index = displayed_index + 1
            self.state.frame_index = (
                0 if animation.loop else len(frames) - 1
            ) if next_index >= len(frames) else next_index
        self.window.schedule(delay, self._tick)

    def _update_speech(self, now: float) -> None:
        speech = self.speech.update(now)
        if not speech.is_visible(now):
            self.speech_window.hide()
            return

        screen_width, _ = self.window.screen_size
        pet_center_x = self.state.x + self.pet_width / 2
        bubble_x = pet_center_x - self.speech_window.WIDTH / 2
        bubble_x = max(0, min(bubble_x, screen_width - self.speech_window.WIDTH))
        bubble_y = max(
            0,
            self.state.y - self.speech_window.HEIGHT - self.speech_window.GAP_ABOVE_PET,
        )
        self.speech_window.show(
            speech.text,
            bubble_x,
            bubble_y,
            tail_x=pet_center_x - bubble_x,
        )

    def _place_window(self) -> None:
        screen_width, screen_height = self.window.screen_size
        self.state.x = max(0, min(self.state.x, screen_width - self.pet_width))
        self.state.y = screen_height - self.pet_height - self.config.bottom_margin
        self.window.place(
            self.pet_width,
            self.pet_height,
            self.state.x,
            self.state.y,
        )

    def run(self) -> None:
        self.window.run()
