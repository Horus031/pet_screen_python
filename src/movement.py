from __future__ import annotations

from .config import AppConfig
from .models import PetState
from .pets.base import PetProfile


def update_movement(
    state: PetState,
    config: AppConfig,
    profile: PetProfile,
    *,
    screen_width: int,
    pet_width: int,
    now: float,
) -> bool:
    """Move the pet and return True when hitting an edge changes animation."""
    direction = profile.movement_directions.get(state.animation)
    if direction is None:
        return False

    state.direction = direction
    frame_speed = config.speed
    if profile.air_frame_index is not None and state.frame_index == profile.air_frame_index:
        frame_speed += config.hop_air_x_boost
    state.x += state.direction * frame_speed

    if state.x <= 0:
        state.x = 0
        return _turn_at_edge(state, profile, direction=1, now=now)
    if state.x >= screen_width - pet_width:
        state.x = screen_width - pet_width
        return _turn_at_edge(state, profile, direction=-1, now=now)
    return False


def _turn_at_edge(state: PetState, profile: PetProfile, *, direction: int, now: float) -> bool:
    state.direction = direction
    for animation, animation_direction in profile.movement_directions.items():
        if animation_direction == direction:
            previous = state.animation
            state.set_animation(animation, now)
            return state.animation != previous
    return False
