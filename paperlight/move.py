"""Moves a drawn person's head and hand by bending the drawing they are already in, so movement needs no new picture."""
import os
from pathlib import Path

import cv2
import numpy as np

os.environ.setdefault("GLOG_minloglevel", "3")
finder = None


def people(rgba):
    """Everyone seen in a picture, two at most, and where the picture sits in the square it was looked at in."""
    global finder
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions, vision
    if finder is None: finder = vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(base_options=BaseOptions(model_asset_path=str(Path(__file__).parent / "person.task")), num_poses=2, min_pose_detection_confidence=.6))
    h, w = rgba.shape[:2]; a = rgba[..., 3:]; flat = ((rgba[..., :3] * a + .85 * (1 - a)) * 255).clip(0, 255).astype("u1")
    side = max(h, w); square = np.full((side, side, 3), 217, "u1"); y, x = (side - h) // 2, (side - w) // 2; square[y:y + h, x:x + w] = flat
    return finder.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(square))).pose_landmarks, side, x, y


def joints(rgba):
    """Where the one person in a picture has their joints, in pixels, or None: with several people there is no telling whose arm is whose."""
    found, side, x, y = people(rgba)
    if len(found) != 1: return None
    return np.array([[p.x * side - x, p.y * side - y, p.visibility] for p in found[0]], "f4")


def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


def bent(rgba, turns):
    """Turn parts of a picture about their joints. Each turn is (joint, angle, how far each pixel follows)."""
    h, w = rgba.shape[:2]; y, x = np.mgrid[:h, :w].astype("f4"); mx, my = x.copy(), y.copy()
    for (cx, cy), angle, follow in turns:
        t = -angle * follow; dx, dy = x - cx, y - cy; mx += np.cos(t) * dx - np.sin(t) * dy - dx; my += np.sin(t) * dx + np.cos(t) * dy - dy
    q = rgba.copy(); q[..., :3] *= q[..., 3:]; q = cv2.remap(q, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT).clip(0, 1)
    q[..., :3] /= np.maximum(q[..., 3:], 1e-3); return q.clip(0, 1)


def stirred(rgba):
    """Two further positions of the person in a picture, or none when nobody can be made out clearly."""
    p = joints(rgba)
    if p is None or p[[0, 11, 12], 2].min() < .6: return []
    h, w = rgba.shape[:2]; y, x = np.mgrid[:h, :w].astype("f4"); neck = (p[11, :2] + p[12, :2]) / 2; head = p[[0, 7, 8], :2].mean(0); up = head - neck; tall = float(np.hypot(*up))
    if tall < .05 * h: return []
    up /= tall; along = ((x - neck[0]) * up[0] + (y - neck[1]) * up[1]) / tall; aside = np.abs((x - neck[0]) * -up[1] + (y - neck[1]) * up[0]) / tall
    base = neck + up * tall * .3; nod = ease((along - .15) / .55) * (1 - ease((aside - 1.1) / .6)); face = 1 if p[0, 0] > p[[7, 8], 0].mean() else -1
    turns = [(base, .055 * face, nod)]; best = None
    for shoulder, elbow, wrist, tip in ((11, 13, 15, 19), (12, 14, 16, 20)):
        a, b = p[elbow, :2], p[tip, :2]; long = float(np.hypot(*(b - a)))
        if p[[elbow, wrist], 2].min() > .6 and long > .12 * tall and 0 < b[0] < w and 0 < b[1] < h and (best is None or p[wrist, 2] > best[0]): best = (p[wrist, 2], a, b, long)
    if best:
        _, a, b, long = best; d = (b - a) / long; s = (x - a[0]) * d[0] + (y - a[1]) * d[1]; off = np.hypot(x - a[0] - d[0] * np.clip(s, 0, long * 1.15), y - a[1] - d[1] * np.clip(s, 0, long * 1.15)) / tall
        turns.append((a, -.06 * (1 if d[0] > 0 else -1), ease(s / (long * .7)) * (1 - ease((off - .25) / .75))))
    return [bent(rgba, [(c, k * angle, f) for (c, angle, f), k in zip(turns, ks)]) for ks in ((.55, .4), (1, 1))]
