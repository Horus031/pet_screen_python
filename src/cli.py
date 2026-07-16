from __future__ import annotations

import argparse
from pathlib import Path
from collections.abc import Sequence

from .app import DesktopPetApp
from .config import AppConfig
from .pets import PET_PROFILES, get_pet_profile
from .resources import bundled_path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run a transparent desktop pet.")
    parser.add_argument("--pet", choices=sorted(PET_PROFILES), default="frog", help="Pet profile to run.")
    parser.add_argument("--spritesheet", help="Override the spritesheet supplied by the selected pet profile.")
    parser.add_argument("--scale", type=float, default=0.65, help="Sprite scale. 0.65 is a good laptop-size default.")
    parser.add_argument("--bottom-margin", type=int, default=8, help="Pixels above the bottom of the primary screen.")
    parser.add_argument("--start-x", type=int, default=120, help="Initial X position.")
    parser.add_argument("--speed", type=float, default=11, help="Pixels moved per movement animation frame.")
    parser.add_argument("--hop-air-x-boost", type=float, default=26, help="Extra horizontal pixels moved on the configured air frame.")
    parser.add_argument("--decision-every", type=float, default=3.5, help="Seconds between autonomous behavior choices.")
    parser.add_argument("--tongue-radius", type=float, default=150, help="Mouse distance that triggers tongue catching.")
    parser.add_argument("--attention-radius", type=float, default=260, help="Mouse distance that triggers attention behavior.")
    parser.add_argument("--tongue-cooldown", type=float, default=2.2, help="Minimum seconds between tongue catches.")
    parser.add_argument("--sleep-after", type=float, default=1800, help="Seconds without nearby mouse interaction before sleeping.")
    parser.add_argument("--alpha-threshold", type=int, default=12, help="Alpha cutoff used to remove halo pixels.")
    parser.add_argument("--normalize-hops", action=argparse.BooleanOptionalAction, default=True, help="Normalize states selected by the pet profile.")
    parser.add_argument("--click-through", action="store_true", help="Let mouse clicks pass through the pet window on Windows.")
    return parser


def parse_config(argv: Sequence[str] | None = None) -> tuple[AppConfig, str]:
    args = build_parser().parse_args(argv)
    profile = get_pet_profile(args.pet)
    sprite_path = Path(args.spritesheet) if args.spritesheet else bundled_path(profile.sprite_filename)
    config = AppConfig(
        pet=args.pet,
        spritesheet=sprite_path,
        scale=args.scale,
        bottom_margin=args.bottom_margin,
        start_x=args.start_x,
        speed=args.speed,
        hop_air_x_boost=args.hop_air_x_boost,
        decision_every=args.decision_every,
        tongue_radius=args.tongue_radius,
        attention_radius=args.attention_radius,
        tongue_cooldown=args.tongue_cooldown,
        sleep_after=args.sleep_after,
        alpha_threshold=args.alpha_threshold,
        normalize_hops=args.normalize_hops,
        click_through=args.click_through,
    )
    return config, args.pet


def main(argv: Sequence[str] | None = None) -> None:
    config, pet_name = parse_config(argv)
    app = DesktopPetApp(config, get_pet_profile(pet_name))
    app.run()
