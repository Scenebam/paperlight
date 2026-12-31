"""What the camera can see of a story's own things, worked out from the layout alone."""
import math

import cv2
import copy

import numpy as np

import fit

from lens import Item, look, perspective

W, H = 64, 36
BACKDROP = ("ground:", "litter:", "scrap:", "place:", "half:", "wood", "tape", "thread", "ask/", "tell/")
THIN = .36   # in a collage the camera draws back before it gets that far
BARE = .08   # less of the frame than this and it reads as blank paper


def told(i):
    """Whether an item is one of the story's own things, not the table it lies on."""
    return not (i.tex.startswith(BACKDROP) or i.tex.endswith(("/map", "/graph")) or i.tex.startswith("panel:") and abs(i.w) > 2)


def corners(i):
    if i.mesh is not None: p = np.asarray(i.mesh[0])[:, :3]; lo, hi = p.min(0), p.max(0); q = np.array([(lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1])]); z = float(p[:, 2].mean())
    else: q = np.array([(-i.w / 2, -i.h / 2), (i.w / 2, -i.h / 2), (i.w / 2, i.h / 2), (-i.w / 2, i.h / 2)]); z = 0
    return (i.model() @ np.column_stack([q, np.full(4, z), np.ones(4)]).T).T


def shape(view, i):
    """The outline an item makes on a frame W by H."""
    p = corners(i) @ (perspective(view.fov, view.aspect) @ look(view.eye, view.target)).T; w = np.maximum(p[:, 3], .1)
    return np.column_stack([(p[:, 0] / w + 1) * W / 2, (1 - p[:, 1] / w) * H / 2])


def flat(i):
    """What a rolled-back sheet still covers: the part that lies flat, and the roll."""
    if not i.curl: return i
    c, r = i.curl[0][0], 1.5 * i.curl[0][4]; a, b = (c - r, i.w / 2) if i.curl[0][2] < 0 else (-i.w / 2, c + r)
    return Item(i.tex, w=max(b - a, .01), h=i.h, x=i.x + (a + b) / 2, y=i.y, z=i.z, rz=i.rz)


def share(view, items):
    """How much of the frame the story's own things fill, from 0 to 1."""
    m = np.zeros((H, W), "u1")
    for i in sorted(items, key=lambda i: i.model()[2, 3]):
        lid = i.tex.startswith("half:")   # a sheet still lying over the scene hides what is under it, as far as it is rolled back
        if lid: i = flat(i)
        if lid or told(i): cv2.fillConvexPoly(m, (cv2.convexHull(shape(view, i).clip(-900, 900).astype("f4")) * 16).astype("i4"), 0 if lid else 1, cv2.LINE_8, 4)
    return float(m.mean())


def seen(view, i):
    """How much of one thing is inside the frame."""
    p = cv2.convexHull(shape(view, i).clip(-900, 900).astype("f4")); whole = cv2.contourArea(p)
    return 1.0 if whole < .5 else cv2.intersectConvexConvex(p, np.float32([(0, 0), (W, 0), (W, H), (0, H)]))[0] / whole


def pad(i, room):
    """A pin on a map stands for the ground around it."""
    return Item("pin", w=abs(i.w) + room, h=abs(i.h) + room, x=i.model()[0, 3], y=i.model()[1, 3], z=.1) if i.mesh is None else i


def mine(scene, items):
    """The story's own things among everything on the table; on a map its pins, with the ground around them, and its threads."""
    if scene.b["shot"] not in ("route", "cluster"): return [i for i in items if told(i) or i.tex.startswith("half:")]
    return [pad(i, 3.0) for i in items if told(i) or i.tex == "thread"]


def around(items, scene=None):
    """A place for the camera from which all of these are in the frame."""
    p = np.concatenate([corners(i)[:, :2] for i in items]); far = np.array([5.0, 8.5] if scene and scene.laid and fit.shape(scene) < .8 else [8.5, 5]); lo, hi = p.min(0).clip(-far, far), p.max(0).clip(-far, far); w, h = hi - lo; k = 1 if not scene or scene.stand == 1 else fit.WIDE / fit.shape(scene) / scene.stand; w, h = w * k, h / (scene.stand if scene else 1)
    return np.array([*(lo + hi) / 2, float(np.clip(max(w * 1.12, h * 2.05), 7.0, 16.5)), .16, 0, .5])


def margin(i, sheet):
    """The part of a label or a typed sheet that has to be in view: a little more than a label, the written part of a sheet."""
    q = copy.copy(i); q.w, q.h = (i.w * .82, i.h * .70) if sheet else (i.w + .3, i.h + .2); return q


def least(scene):
    """The same things fill less of a frame that also shows the table above and below them."""
    return BARE if getattr(scene, "laid", False) or not fit.narrow(scene) else BARE * (fit.shape(scene) / fit.WIDE) ** 1.5


def steady(scene, step=.2):
    """Where the scene's own camera path would show bare paper, or cut off a thing in the middle of its movement, how far to draw it back and to where."""
    ts = np.arange(scene.start, scene.end + step, step); need = np.zeros(len(ts)); homes = [None] * len(ts); doing = [q for q in scene.things if getattr(q, "once", False)]
    papers = {scene.tex(a) for a in scene.assets.values() if a.get("kind") == "document"}; keep = (f"{scene.id}/head",) if scene.b["shot"] in ("flow", "closer", "overview", "route", "cluster") else (f"{scene.id}/head", f"{scene.id}/worth"); words = {q.tex: q.at if q.how != "there" else getattr(q, "born", None) or q.at for q in scene.things if q.tex.startswith((*keep, "caption/", f"{scene.id}/note", f"{scene.id}/between")) or q.tex in papers}   # what is written is read whole or not seen at all
    for n, t in enumerate(ts):
        items = scene.items(t); own = mine(scene, items); busy = [i for q in doing if q.at + .4 < t < ((getattr(q, "marks", None) or [q.by])[-1] + .6) for i in own if i.tex.split("~")[0] == q.tex]
        if not any(map(told, own)): continue
        writ = [margin(i, i.tex in papers) for i in own if i.tex in words and t > words[i.tex] + .3]; good = lambda v: share(v, own) >= (THIN if scene.b["shot"] == "collage" else least(scene)) and not any(.04 < seen(v, i) < .98 for i in writ) and all(seen(v, i) > .95 for i in busy); path = scene.course(t)
        homes[n] = around(busy + [i for i in writ if .04 < seen(scene.lens(path, t), i)] if busy else [i for i in own if not i.tex.startswith("half:")], scene)
        if good(scene.lens(path, t)): continue
        need[n] = next((u for u in (.2, .4, .6, .8) if good(scene.lens(path * (1 - u) + homes[n] * u, t))), 1)
    if not need.any(): return None
    have = [n for n, h in enumerate(homes) if h is not None]; home = np.array([homes[min(have, key=lambda m: abs(m - n))] for n in range(len(ts))])
    k = 3; wide = np.array([need[max(n - k, 0):n + k + 1].max() for n in range(len(ts))]); soft = np.hanning(2 * k + 3)[1:-1]; soft /= soft.sum()
    blur = lambda v: np.convolve(np.pad(v, k, mode="edge"), soft, "valid"); wide = blur(wide); home = np.column_stack([blur(c) for c in home.T])
    return lambda t: (float(np.interp(t, ts, wide)), np.array([np.interp(t, ts, c) for c in home.T]))


def cut(view, i):
    """Whether the bottom edge of the frame runs through a label that lies well within its sides."""
    p = shape(view, i); return .12 * W < p[:, 0].mean() < .88 * W and p[:, 1].min() < H and p[:, 1].max() > H * .97


def lowered(scene, step=.2):
    """How far to let the camera down, and back a little, so that the amounts under the stops of a money trail are not cut off."""
    names = {q.tex for q in getattr(scene, "labels", ())}
    if not names: return None
    ts = np.arange(scene.start, scene.end + step, step); need = np.zeros(len(ts)); way = np.array([0, -.16, .14, 0, 0, 0])
    for n, t in enumerate(ts):
        tags = [i for i in scene.items(t) if i.tex in names]; p = scene.held(t)
        need[n] = next((k for k in range(17) if not any(cut(scene.lens(p + way * k, t), i) for i in tags)), 16)
    if not need.any(): return None
    k = 3; wide = np.array([need[max(n - k, 0):n + k + 1].max() for n in range(len(ts))]); soft = np.hanning(2 * k + 3)[1:-1]; wide = np.convolve(np.pad(wide, k, mode="edge"), soft / soft.sum(), "valid")
    ease = lambda t: min(max((t - scene.start) / .8, 0), 1) if scene.joined else 1   # a carried-on scene starts from where the last one left the camera
    return lambda t: way * float(np.interp(t, ts, wide)) * ease(t)


def bare(scene, step=.25):
    """The times when hardly any of the frame holds something of the story's own, once the page has turned."""
    return [float(t) for t in np.arange(scene.start + .6, scene.end, step) if share(scene.view(t), mine(scene, scene.items(t))) < least(scene)]
