"""Draws lit paper: real sheets that bend, soft shadows that widen with height, and a lens with depth."""
import math
import os
from dataclasses import dataclass, field
from pathlib import Path

os.environ.setdefault("LP_NUM_THREADS", "1")
import moderngl
import numpy as np

HERE = Path(__file__).parent
FAR = 60.0


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) or 1)


def look(eye, target, up=(0, 1, 0)):
    f = unit(np.subtract(target, eye))
    if up[2] == 0: up = (up[0], up[1] * math.sqrt(max(1 - f[1] ** 2, 0)), f[1])   # seen from the side and from above at once, the far edge of the table stays level
    s = unit(np.cross(f, up)); u = np.cross(s, f)
    m = np.eye(4); m[0, :3], m[1, :3], m[2, :3] = s, u, -f
    m[:3, 3] = -m[:3, :3] @ np.asarray(eye, float)
    return m


def perspective(fov, aspect, near=1.0, far=FAR):
    t = 1 / math.tan(math.radians(fov) / 2)
    return np.array([[t / aspect, 0, 0, 0], [0, t, 0, 0], [0, 0, (far + near) / (near - far), 2 * far * near / (near - far)], [0, 0, -1, 0]])


def turn(rx=0.0, ry=0.0, rz=0.0):
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    return (np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
            @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]))


@dataclass
class Item:
    """One thing on the table. Angles in radians, sizes in table units (the view is about 16 x 9)."""
    tex: str
    w: float = 1.0
    h: float = 1.0
    x: float = 0.0
    y: float = 0.0
    z: float = 0.01
    rx: float = 0.0
    ry: float = 0.0
    rz: float = 0.0
    curl: tuple = ()          # up to two (px, py, dx, dy, radius, most_turn), in the sheet's own units
    wave: tuple = (0, 0, 0, 0)
    uv: tuple = (0, 0, 1, 1)
    wipe: float = 1.0
    wipe_dir: tuple = (1, 0)
    fibre: float = 0.25
    fibre_scale: float = 1.0
    gloss: float = 0.05
    back: tuple = (0.88, 0.82, 0.70)
    ink: bool = False         # lies in the paper below: takes its light, casts nothing
    photo: float = 0.0        # 1 = a picture of an already lit frame
    basis: object = None      # full 4x4, replaces position and angles
    mesh: object = None       # (positions, normals, uvs) triangles
    grid: tuple = (2, 2)
    shadow: bool = True
    order: float = 0.0

    def model(self):
        if self.basis is not None:
            return self.basis
        m = np.eye(4)
        m[:3, :3] = turn(self.rx, self.ry, self.rz)
        m[:3, 3] = self.x, self.y, self.z
        return m


@dataclass
class View:
    eye: tuple = (0, -1.6, 15.2)
    target: tuple = (0, 0, 0)
    fov: float = 33.0
    focus: float = 0.0        # height that is sharp
    aperture: float = 0.02
    sun: tuple = (-0.50, 0.55, 0.74)
    sun_tint: tuple = (2.15, 1.98, 1.74)
    sky: tuple = (0.70, 0.74, 0.80)
    pool: tuple = (-1.5, 1.0, 11.0, 8.0)
    softness: float = 0.026
    reach: float = 0.0        # how far round the target shadows are worked out; 0 follows the camera
    exposure: float = 0.60
    grade: tuple = (1.0, 0.985, 0.95)
    roll: float = 0.0
    aspect: float = 16 / 9    # what the layout was worked out for; the picture itself has the shape it is drawn at


class Lens:
    def __init__(self, size=(1920, 1080), load=None):
        self.size = size
        self.gl = gl = moderngl.create_context(standalone=True, backend="egl", require=330)
        read = lambda n: (HERE / "shaders" / n).read_text()
        self.p = {k: gl.program(vertex_shader=read("sheet.vert"), fragment_shader=read(f)) for k, f in (("g", "gbuffer.frag"), ("s", "shadow.frag"))}
        for k, f, extra in (("height",) * 2 + ("",), ("crowd",) * 2 + ("",), ("light",) * 2 + ("",), ("light photo", "light", "PHOTO"), ("soft",) * 2 + ("",), ("finish",) * 2 + ("",), ("finish blur", "finish", "BLUR")):
            self.p[k] = gl.program(vertex_shader=read("screen.vert"), fragment_shader=read(f + ".frag").replace("\n", f"\n#define {extra}\n" if extra else "\n", 1))
        self.vao = {k: gl.vertex_array(p, []) for k, p in self.p.items() if k not in ("g", "s")}
        w, h = size; q = (w // 2, h // 2); e = (w // 4, h // 4)
        tex = lambda s, c, d: gl.texture(s, c, dtype=d)
        self.alb, self.nrm, self.plc = tex(size, 4, "f1"), tex(size, 4, "f2"), tex(size, 4, "f4")
        self.g = gl.framebuffer([self.alb, self.nrm, self.plc], gl.depth_renderbuffer(size))
        self.hgt, self.crw, self.lit = tex(e, 1, "f4"), tex(e, 1, "f1"), tex(size, 4, "f2")
        self.sft, self.out = tex(q, 4, "f2"), tex(size, 3, "f1")
        self.fb = {k: gl.framebuffer([t]) for k, t in (("height", self.hgt), ("crowd", self.crw), ("light", self.lit), ("soft", self.sft), ("finish", self.out))}
        self.dep = gl.depth_texture((2048, 2048)); self.dep.compare_func = ""; self.dep.filter = (gl.NEAREST, gl.NEAREST)
        self.sh = gl.framebuffer(depth_attachment=self.dep)
        self.near, self.level = (gl.sampler(filter=(f, m)) for f, m in ((gl.NEAREST_MIPMAP_NEAREST, gl.NEAREST), (gl.LINEAR_MIPMAP_NEAREST, gl.LINEAR)))
        for t in (self.plc, self.hgt, self.nrm, self.alb, self.lit):
            t.repeat_x = t.repeat_y = False
        self.plc.filter = self.nrm.filter = (gl.NEAREST, gl.NEAREST)
        self.load, self.tex, self.cover, self.grids, self.last = load, {}, {}, {}, None

    def drop(self, name): self.tex.pop(name).release(); self.cover.pop(name).release()

    def put(self, name, rgba):
        if name in self.tex: self.drop(name)
        rgba = np.ascontiguousarray(rgba[::-1])
        t = self.gl.texture((rgba.shape[1], rgba.shape[0]), 4, rgba.tobytes())
        t.build_mipmaps(); t.filter = (self.gl.LINEAR_MIPMAP_LINEAR, self.gl.LINEAR)
        t.repeat_x = t.repeat_y = name.startswith("scan:")
        self.tex[name] = t
        s = self.gl.texture(t.size, 1, rgba[..., 3].tobytes(), alignment=1); s.build_mipmaps(); s.filter = t.filter; s.repeat_x, s.repeat_y = t.repeat_x, t.repeat_y; self.cover[name] = s

    def texture(self, name):
        if name not in self.tex:
            self.put(name, self.load(name))
        return self.tex[name]

    def _grid(self, nx, ny):
        if (nx, ny) not in self.grids:
            u, v = np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(0, 1, ny + 1)); u, v = u.ravel(), v.ravel()
            a = (np.arange(nx)[None] + (nx + 1) * np.arange(ny)[:, None]).ravel()
            idx = np.stack([a, a + 1, a + nx + 2, a, a + nx + 2, a + nx + 1], 1).ravel().astype("i4")
            self.grids[nx, ny] = (u, v, idx)
        return self.grids[nx, ny]

    def _vao(self, it, keep):
        if it.mesh is not None:
            p, n, t = it.mesh; data = np.hstack([p, n, t]).astype("f4"); ib = None
        else:
            key = (it.grid, round(it.w, 5), round(it.h, 5))
            if key in self.grids:
                return self.grids[key]
            u, v, idx = self._grid(*it.grid)
            data = np.stack([(u - .5) * it.w, (v - .5) * it.h, u * 0, u * 0, u * 0, u * 0 + 1, u, v], 1).astype("f4")
            ib = self.gl.buffer(idx.tobytes())
        vb = self.gl.buffer(data.tobytes()); fmt = [(vb, "3f 3f 2f", "in_pos", "in_nrm", "in_uv")]
        out = {k: self.gl.vertex_array(self.p[k], fmt, ib, skip_errors=True) for k in "gs"}
        if it.mesh is not None:
            keep += [vb, *out.values()]
        else:
            if len(self.grids) > 900:
                self.grids.clear()
            self.grids[key] = out
        return out

    @staticmethod
    def _set(p, **kw):
        for k, v in kw.items():
            if k in p:
                p[k].value = tuple(np.asarray(v, float).T.ravel()) if np.ndim(v) == 2 else (tuple(v) if np.ndim(v) else v)

    def _shape(self, p, it, model):
        c = list(it.curl) + [(0, 0, 1, 0, 0, 0)] * (2 - len(it.curl))
        self._set(p, model=model, curl_a=c[0][:4], curl_b=c[1][:4], curl_ra=c[0][4:], curl_rb=c[1][4:], wave=it.wave,
                  uv_rect=(it.uv[0], 1 - it.uv[1] - it.uv[3], it.uv[2], it.uv[3]), wipe=it.wipe, wipe_dir=it.wipe_dir)

    def camera(self, v):
        up = (math.sin(v.roll), math.cos(v.roll), 0)
        return perspective(v.fov, self.size[0] / self.size[1]) @ look(v.eye, v.target, up)

    def draw(self, items, v, before=None, shutter=0.0, seed=0, finish=True):
        gl, w, h = self.gl, *self.size
        items = sorted(items, key=lambda i: (i.order, i.z)); keep = []
        for it in items:
            self.texture(it.tex)
        vp, sun = self.camera(v), unit(v.sun)
        reach = v.reach or 11.0 * max(np.linalg.norm(np.subtract(v.eye, v.target)) / 15.3, .45) * v.fov / 33; deep = 26 if v.reach else 14
        lp = np.array([[1 / reach, 0, 0, 0], [0, 1 / reach, 0, 0], [0, 0, -1 / deep, -1], [0, 0, 0, 1]]) @ look(np.asarray(v.target) + sun * deep, v.target)
        ready = [(it, it.model(), self._vao(it, keep)) for it in items]

        # Only the part of the light's view that this frame can see is worth filling.
        seen = lp @ np.column_stack([np.vstack(self._seen(vp, v)), np.ones(18)]).T; lo, hi = [np.clip((f(seen[:2], axis=1) * .5 + .5 + s * (v.softness + .003)) * 2048, 0, 2048).astype(int) for f, s in ((np.min, -1), (np.max, 1))]
        self.sh.scissor = None; self.sh.use(); self.sh.clear(depth=1.0); self.sh.scissor = (*map(int, lo), *map(int, hi - lo)); self.sh.use(); gl.enable_only(gl.DEPTH_TEST)
        p = self.p["s"]; self._set(p, view_proj=lp, tex=0, solid=.5)
        # Nearest paper first, so whatever it hides is never worked out.
        above = sorted((r for r in ready if not r[0].ink), key=lambda r: -r[1][2, 3])
        self.near.use(0)
        for it, m, vao in above:
            if it.shadow:
                self._shape(p, it, m); self.cover[it.tex].use(0); vao["s"].render()
        self.near.clear(0)

        self.g.use(); self.g.clear(0, 0, 0, 0); gl.enable_only(gl.DEPTH_TEST | gl.BLEND); gl.blend_func = gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA
        self._set(p, view_proj=np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 2e-5], [0, 0, 0, 1]]) @ vp, solid=.999); self.g.color_mask = [(False,) * 4] * 3; self.g.use()
        for it, m, vao in above:
            self._shape(p, it, m); self.cover[it.tex].use(0); vao["s"].render()
        self.g.color_mask = [(True,) * 4] * 3; self.g.use(); gl.depth_func = "<="
        p = self.p["g"]; self._set(p, view_proj=vp, tex=0, fibre=1, eye=v.eye)
        self.texture("scan:fibre").use(1); self.level.use(1)
        for it, m, vao in ready:
            self._shape(p, it, m)
            self._set(p, back_tint=it.back, fibre_scale=it.fibre_scale * max(it.w, it.h) / 5, fibre_depth=it.fibre, gloss=it.gloss, ink=float(it.ink), photo=it.photo)
            self.tex[it.tex].use(0); vao["g"].render()
        self.level.clear(1); gl.enable_only(gl.NOTHING)

        asp = w / h; focus = np.linalg.norm(np.subtract(v.eye, v.target)) - v.focus
        self._pass("height", place=self.plc, texel=(1 / w, 1 / h))
        self._pass("crowd", height=self.hgt, scale=0.030, aspect=asp)
        self._pass("light photo" if any(i.photo for i in items) else "light", albedo=self.alb, normal=self.nrm, place=self.plc, crowd=self.crw, shadow=self.dep, inv_view_proj=np.linalg.inv(vp), light_proj=lp, eye=v.eye,
                   sun=sun, sun_tint=v.sun_tint, sky_tint=v.sky, pool=v.pool, softness=v.softness, front=unit(np.subtract(v.eye, v.target)), res=self.size, seed=seed)
        if finish:
            self.sft.repeat_x = self.sft.repeat_y = False
            self._pass("soft", src=self.lit, focus=focus, aperture=v.aperture, aspect=asp, half_view=math.tan(math.radians(v.fov) / 2))
            prev = self.camera(before) if before else vp
            self._pass("finish blur" if before and self._travel(vp, prev, v, shutter) > 2 else "finish", src=self.lit, soft=self.sft, inv_view_proj=np.linalg.inv(vp), prev_view_proj=prev, eye=v.eye, res=self.size, seed=seed % 97,
                       exposure=v.exposure, shutter=shutter if before else 0.0, grade=v.grade)
        for k in keep:
            k.release()
        return self.fb["finish"].read(components=3, alignment=1) if finish else None

    def _seen(self, vp, v):
        """Points around the edge and middle of the view, on the table and well above it."""
        x, y = (a.ravel() for a in np.meshgrid((-1, 0, 1), (-1, 0, 1))); q = np.linalg.inv(vp) @ np.stack([x, y, x * 0 + 1, x * 0 + 1]); ray = q[:3].T / q[3:].T - v.eye
        return [v.eye + ray * ((z - v.eye[2]) / np.minimum(ray[:, 2], -1e-3))[:, None] for z in (-.1, 5.0)]

    def _travel(self, vp, prev, v, shutter):
        """The furthest any point in view moves while the shutter is open, in pixels."""
        far = 0
        for p in self._seen(vp, v):
            q = vp @ np.column_stack([p, np.ones(9)]).T; r = prev @ np.column_stack([p, np.ones(9)]).T
            far = max(far, np.linalg.norm((q[:2] / q[3] - r[:2] / r[3]) / 2 * shutter * np.array(self.size)[:, None], axis=0).max())
        return far

    def _pass(self, name, **kw):
        self.fb[name.split()[0]].use(); p, slot = self.p[name], 0
        for k, x in kw.items():
            if isinstance(x, moderngl.Texture):
                if k in p:
                    x.use(slot); p[k].value = slot; slot += 1
            else:
                self._set(p, **{k: x})
        self.vao[name].render(self.gl.TRIANGLES, 3)

    def snapshot(self, items, v):
        """The lit table as a sheet of paper, so the whole scene can be torn or turned away."""
        self.draw(items, v, finish=False)
        a = np.frombuffer(self.fb["light"].read(components=4, dtype="f4"), "f4").reshape(self.size[1], self.size[0], 4)[::-1]
        c = np.clip(np.nan_to_num(a[..., :3], nan=0.0) / 2.2, 0, 1) ** (1 / 2.2)
        return np.dstack([(c * 255 + .5).astype("u1"), np.full(c.shape[:2], 255, "u1")])

    def facing(self, v, dist):
        """Where a sheet must lie to fill this view exactly."""
        m = np.linalg.inv(look(v.eye, v.target, (math.sin(v.roll), math.cos(v.roll), 0)))
        h = 2 * dist * math.tan(math.radians(v.fov) / 2)
        m[:3, 3] = m[:3, 3] - m[:3, 2] * dist
        return m, h * self.size[0] / self.size[1], h


def tube(points, radius=0.02, sides=6, repeat=6.0):
    """Thread through 3D points."""
    p = np.asarray(points, float); d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    a = np.cross(d, (0.12, 0.05, 1.0)); a /= np.linalg.norm(a, axis=1, keepdims=True) + 1e-9; b = np.cross(d, a)
    t = np.linspace(0, 2 * np.pi, sides + 1); n = a[:, None] * np.cos(t)[None, :, None] + b[:, None] * np.sin(t)[None, :, None]
    q = p[:, None] + n * radius
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]) * repeat
    uv = np.stack(np.broadcast_arrays(run[:, None], t[None] / 2 / np.pi), 2)
    i, j = np.meshgrid(np.arange(len(p) - 1), np.arange(sides), indexing="ij"); i, j = i.ravel(), j.ravel()
    k = lambda x: np.stack([x[i, j], x[i + 1, j], x[i + 1, j + 1], x[i, j], x[i + 1, j + 1], x[i, j + 1]], 1).reshape(-1, x.shape[2])
    return k(q), k(n), k(uv)


def lathe(profile, sides=20):
    """Turn a (radius, height) outline into a solid: pins, wax seals, coins."""
    r = np.asarray(profile, float); t = np.linspace(0, 2 * np.pi, sides + 1)
    d = np.gradient(r, axis=0); nr, nz = d[:, 1], -d[:, 0]; l = np.hypot(nr, nz) + 1e-9
    p = np.stack([r[:, :1] * np.cos(t), r[:, :1] * np.sin(t), np.repeat(r[:, 1:], sides + 1, 1)], 2)
    n = np.stack([(nr / l)[:, None] * np.cos(t), (nr / l)[:, None] * np.sin(t), np.repeat((nz / l)[:, None], sides + 1, 1)], 2)
    uv = np.stack(np.broadcast_arrays(t[None] / 2 / np.pi, np.linspace(0, 1, len(r))[:, None]), 2)
    i, j = np.meshgrid(np.arange(len(r) - 1), np.arange(sides), indexing="ij"); i, j = i.ravel(), j.ravel()
    k = lambda x: np.stack([x[i, j], x[i + 1, j], x[i + 1, j + 1], x[i, j], x[i + 1, j + 1], x[i, j + 1]], 1).reshape(-1, x.shape[2])
    return k(p), k(n), k(uv)
