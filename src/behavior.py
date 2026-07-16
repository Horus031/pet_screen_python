from __future__ import annotations

import random

from .config import AppConfig
from .models import PetState


def update_behavior(
    state: PetState,
    config: AppConfig,
    *,
    now: float,
    mouse_distance: float,
    mouse_x: int,
    pet_center_x: float,
) -> None:
    """Update the pet state from mouse input, timers, and autonomous choices."""
    if mouse_distance <= config.tongue_radius and now - state.last_tongue >= config.tongue_cooldown:
        state.direction = 1 if mouse_x >= pet_center_x else -1
        state.last_interaction = now
        state.last_tongue = now
        state.sleeping = False
        state.set_animation("tongue", now, active_for=0.9)
        return

    if mouse_distance <= config.attention_radius:
        state.direction = 1 if mouse_x >= pet_center_x else -1
        state.last_interaction = now
        if state.animation not in {"tongue", "happy", "attention"} and now >= state.active_until:
            state.sleeping = False
            state.set_animation("attention", now, active_for=1.1)
        return

    if now - state.last_interaction >= config.sleep_after:
        state.sleeping = True
        state.set_animation("sleep", now)
        return

    if now < state.active_until:
        return

    if state.animation in {"tongue", "attention"}:
        state.set_animation("happy", now, active_for=1.0)
        return
    if state.animation == "happy":
        state.set_animation("idle", now)
        return

    if now - state.last_motion_change < config.decision_every:
        return

    state.last_motion_change = now
    choice = random.random()
    if choice < 0.58:
        state.direction = random.choice((-1, 1))
        state.set_animation("hop_right" if state.direction > 0 else "hop_left", now)
    elif choice < 0.78:
        state.set_animation("jump", now, active_for=0.9)
    elif choice < 0.90:
        state.set_animation("chomp", now, active_for=0.8)
    else:
        state.set_animation("idle", now)
