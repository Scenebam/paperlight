# Changelog

## Unreleased

- `drop` lets a thing fall in a `play` scene, as fast as the scene's `gravity` makes it. Things dropped on the same words land together.
- Balances and towers fill an upright frame, with labels large enough to read on a phone.
- Five plans built from figures and physics, in `examples/data`.
- Somebody can hide: `crouch` with a `to` ducks behind a counter or a table.
- A room at night with the `noir` light is dark.

## 0.2.1

- Removed 40 library pictures because we could not say which image model made them. The bank, the bridge and the phone are redrawn by code.
- The planner no longer casts anybody holding a phone as the thief who stole it.
- If you give a voice your own recording, it is used for every line.

## 0.2.0

- Narration has feeling. Each voice now has recordings of itself happy, sad, worried, angry and so on, and a line is spoken from the one that fits it.
- A scene can say how it is read: `"read": "sad"`.
- The planner listens to titles: Mr. Bello is a man, Aunt Bello is a woman.
- `python -m paperlight plan.json out/` films a plan you already have, in any of the voices.
- Five example stories with their plans.
- Two people who hug no longer pass through each other.
- The install line in the README was missing `libgles2`.

## 0.1.0

First public version.
