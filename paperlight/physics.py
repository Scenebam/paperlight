"""How things fall, land, slide and knock into each other. Each movement is worked out once, before filming, so any frame can still be drawn on its own."""
import math
import re

import numpy as np
import pymunk

STEP, EVERY = 1 / 240, 4   # worked out 240 times a second, kept 60 times a second
HEAVY = re.compile(r"\b(gold|bars?|bricks?|safe|vault|anvil|iron|steel|stone|rock|cannon|engine|machine|truck|car|lorry|tank|ship|statue|crates?|barrels?|chest|drill|rig|server|piano|bell|anchor)\b", re.I)
LIGHT = re.compile(r"\b(papers?|letters?|notes?|banknotes?|envelopes?|tickets?|certificates?|feathers?|leaf|leaves|photos?|photographs?|newspapers?|receipts?|maps?|cards?|contracts?|documents?|flags?|cloth|balloons?)\b", re.I)


def heft(a):
    """How heavy the thing in the picture is, whatever paper it is printed on: 3 lands like iron, 1 like wood, .3 like a letter."""
    said = a.get("weight"); s = a.get("subject") or ""
    what = re.split(r",| of | with | holding | on | in ", re.sub(r"^.*?\b(stack|pile|heap|bundle|pair|sheet|piece|row|set)s? of ", "", s))[0]; light, heavy = [[q.start() for q in k.finditer(what)] for k in (LIGHT, HEAVY)]; return {"heavy": 3.0, "light": .3, "normal": 1.0}.get(said) or (1.0 if not light and not heavy else .3 if max(light, default=-1) > max(heavy, default=-1) else 3.0)   # the last word names the thing: a gold certificate is paper


def bounce(weight): return .12 if weight > 2 else .34 if weight > .5 else .05


class Track:
    """Where every body is at any time, and when they struck something and how hard."""
    def __init__(self, at, rows, hits): self.at, self.rows, self.hits = at, rows, hits

    def __call__(self, n, t):
        k = min(max((t - self.at) / (STEP * EVERY), 0), len(self.rows) - 1); i = int(k); j = min(i + 1, len(self.rows) - 1); return self.rows[i][n] * (1 - k + i) + self.rows[j][n] * (k - i)

    @property
    def still(self):
        """When the last of them has come to rest."""
        moving = np.abs(np.diff(self.rows, axis=0)).max((1, 2)) > .004; return self.at + (np.flatnonzero(moving)[-1] + 1 if moving.any() else 0) * STEP * EVERY


def run(at, secs, bodies, floor=None, gravity=26.0, drag=0.0, walls=None, lively=1.0):
    """bodies: dicts of x, y, w, h and, where wanted, rz, vx, vy, spin, weight, wait (seconds before it is let go), held (never moves), round (a disc w across), grip, bounce. `lively` is how much more or less than usual everything bounces."""
    s = pymunk.Space(); s.gravity = (0, -gravity if floor is not None else 0); s.iterations = 30; s.collision_slop = .01; made, hits, now = [], [], [0.0]
    lines = [] if floor is None else [((-60, floor - 1), (60, floor - 1))]
    if walls: l, b, r, u = walls; lines += [((l - 1, b - 9), (l - 1, u + 9)), ((r + 1, b - 9), (r + 1, u + 9)), ((l - 9, b - 1), (r + 9, b - 1)), ((l - 9, u + 1), (r + 9, u + 1))]
    for p, q in lines: e = pymunk.Segment(s.static_body, p, q, 1.0); e.friction, e.elasticity = .9, 1.0; s.add(e)
    for n, b in enumerate(bodies):
        m = b.get("weight", 1.0) * max(b["w"] * b["h"], .05); disc = b.get("round"); o = pymunk.Body(m, pymunk.moment_for_circle(m, 0, b["w"] / 2) if disc else pymunk.moment_for_box(m, (b["w"], b["h"])), pymunk.Body.STATIC if b.get("held") else pymunk.Body.DYNAMIC); o.position, o.angle = (b["x"], b["y"]), b.get("rz", 0); q = pymunk.Circle(o, b["w"] / 2) if disc else pymunk.Poly.create_box(o, (b["w"], b["h"]), radius=.02)
        q.friction, q.elasticity = b.get("grip", .75), min(b.get("bounce", bounce(b.get("weight", 1.0))) * lively, .85); q.collision_type = n + 1; made.append((o, q, b))
        if not b.get("wait"): s.add(o, q); o.velocity, o.angular_velocity = (b.get("vx", 0), b.get("vy", 0)), b.get("spin", 0)
    def struck(arbiter, space, data):
        hard = arbiter.total_impulse.length
        if arbiter.is_first_contact and hard > .4: hits.append((at + now[0], hard, tuple(q.collision_type - 1 for q in arbiter.shapes)))
    s.on_collision(None, None, post_solve=struck); rows, waiting = [], [k for k in made if k[2].get("wait")]
    for n in range(int(secs / STEP) + 1):
        now[0] = n * STEP
        for k in [k for k in waiting if k[2]["wait"] <= now[0]]: o, q, b = k; s.add(o, q); o.velocity, o.angular_velocity = (b.get("vx", 0), b.get("vy", 0)), b.get("spin", 0); waiting.remove(k)
        if n % EVERY == 0: rows.append([(*o.position, o.angle) for o, _, _ in made])
        if drag:   # friction with the table it slides on: the same pull at any speed, so it stops dead rather than creeping
            for o, _, b in made:
                if o.body_type == pymunk.Body.DYNAMIC: v = o.velocity.length; o.velocity = o.velocity * max(1 - drag * STEP / v, 0) if v > 1e-6 else (0, 0); w = abs(o.angular_velocity); o.angular_velocity *= max(1 - .55 * drag * STEP / w, 0) if w > 1e-6 else 0
        s.step(STEP)
    return Track(at, np.array(rows), hits)


def heap(at, x, floor, w, h, n, secs, weight, r, gravity=26.0, lively=1.0):
    """Things let go one after another over the same spot, coming to rest on each other."""
    return run(at, secs + 2.2, [{"x": x + r.uniform(-.55, .55) * w, "y": floor + 9 + r.uniform(0, .5), "w": w, "h": h, "rz": r.uniform(-.35, .35), "spin": r.uniform(-1, 1), "vy": -9, "weight": weight, "wait": .001 + secs * c / n} for c in range(n)], floor, gravity, lively=lively, walls=(x - max(2.1 * w, 4.2), floor - 9, x + max(2.1 * w, 4.2), floor + 60))   # none of them rolls off out of the picture
