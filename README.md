# Mochi Pacman Frog Screen Pet

Run from Terminal:

```bat
cd /d C:\Users\Dell\Documents\Codex\2026-07-15\hatch-pet-c-users-dell-codex-7\outputs\frog-screen-pet
run_frog_pet.bat
```

Useful options:

```bat
run_frog_pet.bat --scale 0.75 --bottom-margin 20 --speed 13
run_frog_pet.bat --sleep-after 1800 --tongue-radius 190
run_frog_pet.bat --alpha-threshold 24
run_frog_pet.bat --no-normalize-hops
run_frog_pet.bat --click-through
```

Controls:

- Move the mouse near the frog to get attention.
- Move the mouse very close to trigger the tongue flick.
- Leave it alone and it will go to sleep.
- Press `Esc` while the pet has focus, or right-click the pet, to exit.
- In `--click-through` mode, close it from the Terminal with `Ctrl+C`.

Rendering notes:

- The tool hardens sprite alpha at runtime to avoid the green halo that Tk can show around semi-transparent pixels.
- Neutral actions such as idle, chomp, sleep, happy, tongue, and attention are mirrored at runtime so the frog keeps facing the same side after moving left or right.
- Hop frames are normalized toward the idle size by default so movement does not look much smaller than standing.

Behavior mapping:

- `idle`: breathing, blink, throat puff.
- `hop_right` and `hop_left`: horizontal movement and edge turn-around.
- `tongue`: cursor-catching tongue flick.
- `sleep`: inactivity sleep loop.
- By default, sleep starts after 30 minutes without moving the mouse pointer near the frog, then holds on the lying/resting frame.
- `happy`: after-interaction wiggle.
- `attention`: cursor-looking/croak motion.
