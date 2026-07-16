from __future__ import annotations

from .base import PetProfile
from .cat import CAT_PROFILE
from .frog import FROG_PROFILE


PET_PROFILES: dict[str, PetProfile] = {
    CAT_PROFILE.name: CAT_PROFILE,
    FROG_PROFILE.name: FROG_PROFILE,
}


def get_pet_profile(name: str) -> PetProfile:
    try:
        return PET_PROFILES[name]
    except KeyError as exc:
        choices = ", ".join(sorted(PET_PROFILES))
        raise ValueError(f"Unknown pet profile '{name}'. Available profiles: {choices}") from exc
