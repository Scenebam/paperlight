"""One plan, three shapes of film. Everything is composed for 16:9; this is how a square or an upright frame is filled instead."""
import copy
import math

import numpy as np

WIDE = 16 / 9
LAID = ("hero", "collage", "reveal", "document")   # their things are laid out one by one, so they can be laid out again for another shape
DEEP = 1.5   # how much of the step back is made by a wider lens and not by distance


def shape(scene): return getattr(scene.k, "shape", WIDE)


def narrow(scene): return shape(scene) < WIDE - .01


def tall(scene): return shape(scene) < .8


def upright(b): return b.get("shape", WIDE) < .8   # the same, for the sheets baked for a scene


def stands(scene):
    """Whether somebody stands on the ground of a place, which keeps everything there side by side."""
    import scenery
    return scene.place_name in scenery.STANDS and scene.place_name != "night" and any(a.get("kind", "cutout") == "cutout" for a in scene.assets.values())


def lay(scene, x, y):
    """Where a spot of the 16:9 table goes: side by side becomes one above the other in an upright frame, and closer together in a square."""
    if not getattr(scene, "laid", False): return x, y
    if stands(scene): return x * (.52 if shape(scene) < .8 else .68), y
    return (y * .55 + .10 * math.copysign(min(abs(x), 4), -x), -x * 1.06 + y * .12) if shape(scene) < .8 else (x * .72, y * 1.25)


def unlay(scene, x, y):
    """The 16:9 spot that `lay` would send here."""
    if not getattr(scene, "laid", False) : return x, y
    if stands(scene): return x / lay(scene, 1, 0)[0], y
    if shape(scene) >= .8: return x / .72, y / 1.25
    u, v = 0.0, 0.0
    for _ in range(40): v = (x - .10 * math.copysign(min(abs(u), 4), -u)) / .55; u = (.12 * v - y) / 1.06
    return u, v


def size(scene, h, wmax):
    """How tall and how wide a thing may be there."""
    if not getattr(scene, "laid", False): return h, wmax
    if stands(scene): return (h * .86, min(wmax, 6.4)) if shape(scene) < .8 else (h * .94, wmax * .8)
    alone = len(scene.assets) == 1 or scene.b["shot"] == "reveal"
    return (h * (1.25 if alone else .80), min(wmax, 7.4)) if shape(scene) < .8 else (h * (1.15 if alone else .88), min(wmax * .82, 8.6))


def room(scene):
    """Half the width and height of the table that things may be put on."""
    return (7.0, 4.3) if not getattr(scene, "laid", False) or stands(scene) else (4.0, 7.0) if shape(scene) < .8 else (5.0, 5.0)


def ample(scene, usual):
    """A little further back when the things on the table would be cut off once all of them lie there."""
    if scene.b["shot"] == "multiply": return usual
    import frame
    import space
    kept, scene.stand = scene.stand, usual; names = {q.tex for q in space.cast(scene)}; far = 1.0
    for t in np.linspace(scene.start + (scene.end - scene.start) * .7, scene.end, 5):
        v = scene.lens(scene.course(t), t)
        for i in scene.items(t):
            if i.tex in names: p = np.abs(frame.shape(v, i) / (frame.W / 2, frame.H / 2) - 1); far = max(far, float(p.max())) if p.max() < 1.6 else far
    scene.stand = kept; return usual * min(far * 1.03 if far > 1 else 1, 1.35)


def back(scene, step=.25):
    """How far the camera steps back so the narrower frame loses nothing the wide one showed, and no further than that."""
    if not narrow(scene): return 1.0
    a = shape(scene)
    if scene.b["shot"] == "multiply" or getattr(scene, "laid", False) and not stands(scene): return ample(scene, WIDE if a < .8 else 1.27)
    import frame
    scene.k = kit = copy.copy(scene.k); kit.shape = WIDE; kept, scene.stand = scene.stand, 1.0; across, up = .3, .3
    for t in np.arange(scene.start + .2, scene.end, step):
        v = scene.lens(scene.course(t), t)
        for i in frame.mine(scene, scene.items(t)):
            p = frame.shape(v, i) / (frame.W / 2, frame.H / 2) - 1; lo, hi = p.min(0), p.max(0)
            if i.tex == "pin" or i.tex.startswith("weather:") or not (lo[0] < .98 and hi[0] > -.98 and lo[1] < .98 and hi[1] > -.98) or i.tex.startswith("half:"): continue
            across = max(across, min(max(-lo[0], hi[0]), 1)); up = max(up, min(max(-lo[1], hi[1]), 1))
    if a < .8 and getattr(scene, "stacked", False):   # laid out for this very shape: all of it, in the middle
        for _ in range(3):
            lo, hi = np.full(2, 9.0), np.full(2, -9.0); v = scene.lens(scene.course(scene.end), scene.end)
            for i in scene.items(scene.end - .02):
                if frame.told(i) and i.tex != "pin" and abs(i.x) < 12: p = frame.shape(v, i) / (frame.W / 2, frame.H / 2) - 1; lo, hi = np.minimum(lo, p.min(0)), np.maximum(hi, p.max(0))
            d = scene.course(scene.end)[2]; mid = (lo + hi) / 2 * (.2962 * WIDE * d, -.2962 * d); scene.shots = [(t, x + mid[0], y + mid[1], *rest) for t, x, y, *rest in scene.shots]
        across, up = (hi - lo) / 2; kit.shape = a; scene.stand = kept; return max(across * WIDE / a, up) * 1.12
    kit.shape = a; scene.stand = kept
    return max(min(across * 1.05, 1) * WIDE / a, min(up * 1.05, 1))
