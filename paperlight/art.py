"""Makes the pictures a plan asks for, one subject at a time on green so it can be scissored out."""
import base64
import hashlib
import json
import threading
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np

import real
import stock

MODEL = os.environ.get("PAPERLIGHT_ART_MODEL", "gemini-nano-banana-3")
LOOK = {
    "engraving": "Highly detailed 19th century steel engraving, dense cross-hatching and fine parallel burin lines, black ink with warm off-white highlights inside the figure only, rich tonal range. The figure is already cut out along its own outline: no sheet, panel, vignette or paper rectangle behind it. Subject: ",
    "photo": "Hyper-detailed studio photograph, soft warm key light from the upper left, realistic materials with wear and fine surface texture, muted editorial colour, sharp focus throughout. Subject: ",
    "painted": "Hand-painted mid-century gouache illustration, visible brushwork, muted warm palette, crisp silhouette. Subject: ",
}
ALONE = (" Show only the main thing named: if the description mentions a table, floor, street or backdrop, leave that out. The subject is complete, uncropped, centred, with clear margin on every side, isolated on a perfectly flat uniform pure chroma green (#00FF00) background. No shadow, no floor, no scenery, no green light on the subject. Anything see-through, such as glass or water, is shown cloudy and warm grey so that no green can be seen through it."
         " No readable words, letters or numbers, no logos, borders or watermarks. Open books, ledgers, letters and forms are never blank: their pages are filled with rows of tiny illegible handwriting and ruled columns. If a person appears they are an anonymous invented person, not a likeness of anyone real.")
FULL = " Fills the whole frame edge to edge. No readable words, letters or numbers, no logos, borders or watermarks. Open books, ledgers, letters and forms are never blank: their pages are filled with rows of tiny illegible handwriting and ruled columns."

KEEP = " Change nothing else: identical framing, scale, position, line work, lighting and flat green background. The same picture, pixel for pixel, apart from that. No words, letters or numbers."

LATER = [f"it shows the same thing {when} later. Choose the one part of it that would most naturally move, flow, swing, spill, flicker or be handled in real life, and show that part {how}. Everything else stays exactly where it is" for when, how in (("one moment", "clearly moved, by about a tenth of the picture's width"), ("two moments", "moved clearly further still"))]

AGAIN = ("Draw the person or thing in this picture again, and now: {}. It is the very same one: a person keeps the face, skin tone, hair, glasses, clothing, shoes, age and build; a thing keeps its make, colours, markings and materials. Use the same drawing technique and line work. Draw the whole new pose afresh; do not keep the old pose, props or framing.")
PRICES = {"gemini-3-1-flash-image": (5e-7, 3e-6, 6e-5), "gemini-nano-banana-3": (1.5e-6, 7.5e-6, 3e-5)}   # dollars per token: read, thought, drawn
spent, promised, till = [], [0.0], threading.Lock()
CENTS = float(os.environ.get("PAPERLIGHT_PICTURE_CENTS", 0))   # what one film may spend on pictures
LIBRARY = Path(os.environ.get("PAPERLIGHT_LIBRARY") or Path(__file__).parent / "library")


class TooDear(Exception):
    """Buying this picture would take the film over what it may spend."""


def afford(sheet):
    """Set the price of a picture aside before asking for it, so pictures asked for together cannot pass the limit between them."""
    price = 8.0 if sheet else 5.0
    with till:
        if promised[0] + price > CENTS: raise TooDear(f"a picture costs up to {price:g} cents and {CENTS - promised[0]:g} of {CENTS:g} are left")
        promised[0] += price


def plain(text): return " ".join(re.findall(r"[a-z0-9]+", (text or "").lower()))


def whole(plan, path):
    """Whether the positions of the picture at `path` come from the library as finished pictures, to be shown just as they are."""
    index = LIBRARY / "index.json"; have = json.loads(index.read_text()) if index.exists() else {}
    b, a = next(((b, a) for b in plan["beats"] for a in b.get("assets") or [] if f"{b['id']}-{a['id']}" == Path(path).stem), ({}, {}))
    while a.get("same_as") and not a.get("library"):
        if a.get("doing") or a.get("change"): return False   # a new drawing of it, with positions of its own
        b, a = twin(plan, b, a)
    if a.get("library"): return bool(have.get(a["library"], {}).get("whole"))
    return any(v.get("whole") for v in have.values() if (plain(v["subject"]), v["medium"]) == (plain(a.get("subject")), a.get("medium") or "engraving"))


def from_library(plan, folder):
    """Lay out the pictures the plan picks from the library (`library`: its name there), and any the library already has under the very same description."""
    index = LIBRARY / "index.json"; have = json.loads(index.read_text()) if index.exists() else {}; same = {(plain(v["subject"]), v["medium"]): k for k, v in have.items()}
    for b in plan["beats"]:
        for a in b.get("assets") or []:
            if a.get("kind", "cutout") != "cutout":
                if a.get("library"): raise SystemExit(f"{b['id']}/{a['id']}: the library holds cut-outs only, so a {a['kind']} cannot come from it")
                continue
            name = a.get("library") or (None if a.get("same_as") else same.get((plain(a.get("subject")), a.get("medium") or "engraving")))
            if not name: continue
            laid = picture(plan, folder, b, {**a, "same_as": None}); kept = have.get(name)
            if laid and kept and kept.get("outcomes") and np.array_equal(cv2.imread(str(laid)), cv2.imread(str(LIBRARY / kept["files"][0]))):   # the plan may now want it to end another way
                named = {f for q in plan["beats"] for o in q.get("assets") or [] if o.get("file") for f in folder.glob(o["file"])}; by = dict(zip(map(plain, kept["moves"]), kept["files"][1:])); want = [] if a.get("spare") else [by.get(plain(t)) for t in a.get("poses") or []]
                for f in folder.glob(f"{b['id']}-{a['id']}~*.png"):
                    if f not in named and f.stem.rpartition("~")[2].isdigit() and any(np.array_equal(cv2.imread(str(f)), cv2.imread(str(LIBRARY / q))) for q in kept["files"][1:]): f.unlink()   # one drawn for this film stays
                for k, f in enumerate(want, 1):
                    to = folder / f"{b['id']}-{a['id']}~{k}.png"
                    if f and not to.exists(): cv2.imwrite(str(to), cv2.imread(str(LIBRARY / f), cv2.IMREAD_UNCHANGED))
            if laid and not (kept and kept.get("artist") and np.array_equal(cv2.imread(str(laid)), cv2.imread(str(LIBRARY / kept["files"][0])))): continue   # somebody else's picture is not this artist's
            if name not in have: raise SystemExit(f"{b['id']}/{a['id']}: there is no picture called {name!r} in the library")
            asked = [] if a.get("spare") else a.get("poses") or []; files = have[name]["files"]; known = dict(zip(map(plain, have[name]["moves"]), files[1:]))
            book = folder / "credits.json"; credits = json.loads(book.read_text()) if book.exists() else {}; was = credits.pop(f"{b['id']}-{a['id']}", None)
            if kept.get("artist"): credits[f"{b['id']}-{a['id']}"] = {k: kept.get(k) or "" for k in ("file_title", "artist", "license", "license_url", "changed")} | {"description_url": kept["source"]}
            if was or kept.get("artist"): book.write_text(json.dumps(credits, indent=1))
            if laid: continue
            if was and was.get("description_url") != kept.get("source"):
                named = {f for q in plan["beats"] for o in q.get("assets") or [] if o.get("file") for f in folder.glob(o["file"])}
                for f in folder.glob(f"{b['id']}-{a['id']}~*.png"):
                    if f not in named and f.stem.rpartition("~")[2].isdigit(): f.unlink()   # positions of the credited picture that lay here before
            for k, f in enumerate([files[0], *(known.get(plain(t)) for t in asked)] if asked else files[:1] if have[name].get("outcomes") else files):
                to = folder / f"{b['id']}-{a['id']}{f'~{k}' if k else ''}.png"
                if f and not to.exists(): cv2.imwrite(str(to), cv2.imread(str(LIBRARY / f), cv2.IMREAD_UNCHANGED))


def bank(plan, folder):
    """Put a film's finished pictures in the library, with the words that describe them, for later films to use for nothing."""
    LIBRARY.mkdir(parents=True, exist_ok=True); index = LIBRARY / "index.json"; have = json.loads(index.read_text()) if index.exists() else {}; before = len(have)
    for b in plan["beats"]:
        for a in b.get("assets") or []:
            f = Path(folder) / f"{b['id']}-{a['id']}.png"
            if a.get("kind", "cutout") != "cutout" or a.get("change") or not f.exists(): continue
            root = (b, a)
            while root[1].get("same_as"): root = twin(plan, *root)
            who = root[1]; medium = who.get("medium") or "engraving"; words = who["subject"].rstrip(".") + (f", {a['doing'].rstrip('.')}" if a.get("doing") else "")
            if any(plain(v["subject"]) == plain(words) and v["medium"] == medium for v in have.values()): continue
            name = hashlib.sha256(f.read_bytes() + (plain(words) + medium).encode()).hexdigest()[:10]; files = [f, *sorted(Path(folder).glob(f"{f.stem}~[0-9].png"))]; kept = [f"{name}{f'~{k}' if k else ''}.jpg" for k in range(len(files))]; told = [] if a.get("spare") else a.get("poses") or []
            for x, y in zip(files, kept): cv2.imwrite(str(LIBRARY / y), cv2.imread(str(x)), [cv2.IMWRITE_JPEG_QUALITY, 94, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
            have[name] = {"subject": words, "medium": medium, "era": (plan.get("world") or {}).get("time") or "", "files": kept, "group": hashlib.sha256((plain(who["subject"]) + medium).encode()).hexdigest()[:8], "moves": [told[k] if k < len(told) else "" for k in (int(q.stem[-1]) - 1 for q in files[1:])] if told else []}
    index.write_text(json.dumps(have, indent=1)); return len(have) - before


def cost(model=MODEL):
    """What every picture asked for came to, the redrawn ones too. Another model is priced for the same pictures without its thinking."""
    if model not in PRICES: return None
    read, thought, drawn = PRICES[model]; return round(sum(u.get("promptTokenCount", 0) * read + (u.get("thoughtsTokenCount", 0) if model == MODEL else 0) * thought + u.get("candidatesTokenCount", 0) * drawn for u in spent), 2)


def shape(source):
    """The nearest frame the model can draw in: an edit keeps the frame of the picture it starts from."""
    if not source: return "4:3"
    h, w = cv2.imdecode(np.frombuffer(source, "u1"), cv2.IMREAD_COLOR).shape[:2]
    return min(("1:1", "4:3", "3:4", "3:2", "2:3", "16:9", "9:16"), key=lambda r: abs(np.log(w / h * int(r.split(":")[1]) / int(r.split(":")[0]))))


def ask(text, source=None, frame=None):
    afford(bool(frame))
    shown = [{"inlineData": {"mimeType": "image/png" if source[:4] == b"\x89PNG" else "image/jpeg", "data": base64.b64encode(source).decode()}}] if source else []
    body = json.dumps({"contents": [{"role": "user", "parts": [*shown, {"text": text}]}], "generationConfig": {"responseModalities": ["IMAGE"], **({"thinkingConfig": {"thinkingLevel": "MINIMAL"}} if "banana" in MODEL else {}), "imageConfig": {"aspectRatio": frame, "imageSize": "2K"} if frame else {"aspectRatio": shape(source)}}}).encode()
    q = urllib.request.Request(f"{os.environ['NEON_AI_GATEWAY_BASE_URL'].rstrip('/')}/gemini/v1beta/models/{MODEL}:generateContent", body, {"Content-Type": "application/json", "Authorization": "Bearer " + os.environ["NEON_AI_GATEWAY_TOKEN"]})
    got = json.load(urllib.request.urlopen(q, timeout=120)); spent.append(got.get("usageMetadata") or {})
    for part in got["candidates"][0]["content"]["parts"]:
        if "inlineData" in part: return base64.b64decode(part["inlineData"]["data"])
    raise ValueError("no picture came back")


def clear(a): return bool(re.search(r"\b(glass|glasses|crystal|transparent|see-through|bottles?|jars?|vials?|flasks?|beakers?|decanter|aquarium|liquids?|waterfalls?|splash\w*|water(?!\W+(?:pump|company|board|works|tower|tank|meter|bill|main)))\b", a.get("subject") or "", re.I))


def usable(raw, cut, picky=False):
    """A cutout needs a real green backing around one thing of a sensible size."""
    c = cv2.imdecode(np.frombuffer(raw, "u1"), cv2.IMREAD_COLOR)
    if c is None: return False
    if not cut: return True
    c = cv2.resize(c, (320, 240), interpolation=cv2.INTER_AREA).astype("i4"); g = c[..., 1] - np.maximum(c[..., 0], c[..., 2]) > 70; rim = np.concatenate([g[:3].ravel(), g[-3:].ravel(), g[:, :3].ravel(), g[:, -3:].ravel()])
    ys, xs = np.where(~g); full = (~g).sum() / max(1, (np.ptp(ys) + 1) * (np.ptp(xs) + 1)) if len(ys) else 1
    if not (rim.mean() > .80 and .05 < 1 - g.mean() < .92 and (full < .97 or 1 - g.mean() < .45)): return False  # a big plain rectangle is a figure left on its paper; a small one is a phone
    inside = cv2.erode((~g).astype("u1"), np.ones((7, 7))) > 0; return not picky or not inside.any() or (stock.seen_through(c[..., ::-1].astype("f4") / 255)[inside] > .5).mean() < .06


def streets(m, folder):
    """Real streets and buildings for a map too close for the world relief, kept beside the pictures. None when the survey cannot be reached."""
    deg = lambda y: np.degrees(2 * np.arctan(np.exp(y)) - np.pi / 2); box = f"{deg(m.y0 - m.h / m.k):.6f},{np.degrees(m.x0):.6f},{deg(m.y0):.6f},{np.degrees(m.x0 + m.w / m.k):.6f}"
    q = f'[out:json][timeout:20];(way["highway"~"^(motorway|trunk|primary|secondary|tertiary|unclassified|residential|living_street|pedestrian|service)$"]({box});way["building"]({box}););out geom qt;'
    kept = Path(folder) / f"streets-{hashlib.sha1(box.encode()).hexdigest()[:12]}.json"; end = time.time() + 60
    if kept.exists(): return json.loads(kept.read_text())
    for url in ("https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter", "https://overpass.private.coffee/api/interpreter") * 4:
        if time.time() > end: break
        try:
            got = json.load(urllib.request.urlopen(urllib.request.Request(url, urllib.parse.urlencode({"data": q}).encode(), {"User-Agent": "scenebam-paperlight/1.0"}), timeout=25))["elements"]
            if len(got) > 20: kept.write_text(json.dumps(got)); return got
        except (OSError, ValueError, KeyError): time.sleep(2)
    return None


GRIDS = {2: (2, 1, "16:9"), 4: (2, 2, "4:3"), 6: (3, 2, "3:2"), 9: (3, 3, "4:3"), 12: (4, 3, "4:3")}   # drawings on a sheet: columns, rows, frame
INK = " It is pure black ink engraving on off-white, exactly like a banknote portrait: no colour anywhere, whatever colour the description names; all tone is built from fine hatched lines."


def on_sheets(plan, folder):
    """Draw many things on one sheet, which costs hardly more than drawing one, and keeps a person the same in everything they do. Movements and changes are gathered onto sheets of their own. Whatever does not come out is left for `draw` to make alone."""
    sets, members = [], {}
    for b in plan["beats"]:
        for a in b.get("assets") or []:
            if a.get("kind", "cutout") != "cutout" or real_map(plan, a) or picture(plan, folder, b, a): continue
            if not a.get("same_as"): members[id(a)] = [(b, a, a["subject"])]; sets.append(members[id(a)])
            elif a.get("doing"):
                q, o = b, a
                while o.get("same_as"): q, o = twin(plan, q, o)
                if id(o) in members: members[id(a)] = members[id(o)]; members[id(o)].append((b, a, a["doing"]))
    count = sum(map(len, sets)); even = next(n for n in GRIDS if n >= count / max(1, -(-count // 12)) or n == 12); sheets = []; kind = lambda m: m if m in LOOK else "engraving"
    for one in sorted(sets, key=len, reverse=True):
        for k in range(0, len(one), 12):
            part = [(*m, kind(one[0][1].get("medium"))) for m in one[k:k + 12]]; page = next((s for room in (even, 12) for s in sheets if len(s) + len(part) <= room), None)
            if page is None: page = []; sheets.append(page)
            page += part
    sheets = [s for s in sheets if len(s) > 1]
    world = ", ".join(v for k in ("time", "place", "look") for v in [(plan.get("world") or {}).get(k)] if v)

    def cells(raw, n):
        c = cv2.imdecode(np.frombuffer(raw, "u1"), cv2.IMREAD_COLOR); wide, tall, _ = GRIDS[n]; h, w = c.shape[0] // tall, c.shape[1] // wide
        return [c[r * h:(r + 1) * h, k * w:(k + 1) * w] for r in range(tall) for k in range(wide)]

    def save(cell, to, medium, picky=False, was=None):
        """Keep a drawing only when it stands clear of its neighbours on clean green."""
        g = cell[..., 1].astype(int) - np.maximum(cell[..., 0], cell[..., 2]).astype(int) > 70; raw = cv2.imencode(".png", cell)[1].tobytes()
        sides = min(e.mean() for e in (g[:4], g[:, :4], g[:, -4:]))   # half a figure may stand on the foot of its cell
        if sides < .97 or not usable(raw, True, picky): return False
        if was is not None:  # an edit has to land on the drawing it came from, or the thing would jump
            old = was[..., 1].astype(int) - np.maximum(was[..., 0], was[..., 2]).astype(int) <= 70
            if (old & ~g).sum() < .8 * (old | ~g).sum(): return False
        if medium == "engraving": ink = cv2.cvtColor(cell, cv2.COLOR_BGR2GRAY)[..., None]; warm = np.clip(ink * np.array([.90, .97, 1.0]), 0, 255); solid = cv2.erode((~g).astype("u1"), np.ones((3, 3)))[..., None] > 0; raw = cv2.imencode(".png", np.where(solid, warm, cell).astype("u1"))[1].tobytes()
        to.write_bytes(raw); return True

    def tried(text, source, frame):
        for turn in range(2):
            try: return ask(text, source, frame)
            except TooDear: return None
            except (urllib.error.URLError, KeyError, ValueError, TimeoutError): time.sleep(1.5 * turn)
        return None

    def one(page):
        n = next(k for k in GRIDS if k >= len(page)); wide, tall, frame = GRIDS[n]; who = {}; told = []
        for i, (b, a, what, medium) in enumerate(page, 1):
            root = next(m[0][1] for m in members.values() if any(x[1] is a for x in m)); first = who.setdefault(id(root), i)
            told.append(f"Cell {i} ({medium}): {what.rstrip('.')}." if first == i else f"Cell {i} ({medium}): exactly the one in cell {first} again (a person keeps the face, hair, glasses, clothes, shoes, age and build; a thing keeps its make, colours, markings and materials), and now: {what.rstrip('.')}.")
        told += [f"Cell {i}: empty green." for i in range(len(page) + 1, n + 1)]
        used = sorted({p[3] for p in page}); text = " ".join(f"{m.capitalize()} technique: " + LOOK[m].replace(" Subject: ", "") + (INK if m == "engraving" else "") for m in used) + f" One sheet holding {n} separate pictures in a strict grid of {wide} columns and {tall} rows, each in the technique named for its cell. Wide empty green gaps separate them: nothing touches or crosses into a neighbouring cell. No grid lines, no numbers. Each fills most of its own cell. " + " ".join(told) + (f" Everything belongs to this world: {world}." if world else "") + ALONE.replace("Show only the main thing named:", "In each cell show only the main thing named:").replace("The subject is complete, uncropped, centred,", "Every picture is complete, uncropped, centred in its cell,")
        raw = tried(text, None, frame)
        if not raw: return
        for c, (b, a, _, m) in zip(cells(raw, n), page):
            if not save(c, folder / f"{b['id']}-{a['id']}.png", m, clear(a)): continue
            for k, t in enumerate(a.get("poses") or [], 1):
                if a.get("spare") and k == 1: spare[n].append((c, folder / f"{b['id']}-{a['id']}~1.png", "this one part has clearly moved, by about a tenth of the cell's width, whichever part would most naturally move", m))
                if not a.get("spare"): edits[n].append((c, folder / f"{b['id']}-{a['id']}~{k}.png", t, m))
            for q in plan["beats"]:
                for o in q.get("assets") or []:
                    if o.get("change") and o.get("same_as") and not picture(plan, folder, q, o) and twin(plan, q, o)[1] is a: edits[n].append((c, folder / f"{q['id']}-{o['id']}.png", o["change"], m))

    def again(job):
        n, page = job; wide, tall, frame = GRIDS[n]; h, w = page[0][0].shape[:2]; blank = np.full((h, w, 3), (0, 255, 0), "u1"); shown = [p[0] for p in page] + [blank] * (n - len(page))
        raw = tried("Edit this sheet of separate pictures. The same picture may be there more than once: each cell gets its own change. Counted left to right from the top: " + " ".join(f"Cell {i}: {p[2].rstrip('.')}." for i, p in enumerate(page, 1)) + " Each of those changes must be plainly visible, and nothing leaves its cell." + KEEP, cv2.imencode(".png", np.vstack([np.hstack(shown[r * wide:(r + 1) * wide]) for r in range(tall)]))[1].tobytes(), frame)
        for c, (was, to, _, m) in zip(cells(raw, n) if raw else [], page):
            if c.shape == was.shape or abs(c.shape[0] / was.shape[0] * was.shape[1] / c.shape[1] - 1) < .02: save(cv2.resize(c, (w, h), interpolation=cv2.INTER_AREA) if c.shape != was.shape else c, to, m, was=was)

    edits, spare = {n: [] for n in GRIDS}, {n: [] for n in GRIDS}; asked = len(spent)
    with ThreadPoolExecutor(6) as pool: list(pool.map(one, sheets))
    jobs = [[n, edits[n][k:k + n]] for n in GRIDS for k in range(0, len(edits[n]), n)]
    for job in jobs: free = job[0] - len(job[1]); job[1] = job[1] + spare[job[0]][:free]; spare[job[0]] = spare[job[0]][free:]   # room left on a sheet costs nothing
    with ThreadPoolExecutor(6) as pool: list(pool.map(again, [j for j in jobs if len(j[1]) > 1]))
    return len(spent) - asked


def real_map(plan, a):
    """A drawn map would invent its geography, so a map is always the plan's own surveyed one."""
    return bool(re.search(r"\b(map|street plan)\b", a.get("subject", ""), re.I)) and a.get("kind") == "print" and any(b.get("route") for b in plan["beats"])


def picture(plan, folder, b, a):
    """The file an asset is filmed from: its own, or the one belonging to the asset it is the `same_as`."""
    own = next((f for n in (a.get("file"), f"{b['id']}-{a['id']}.*") if n for f in sorted(Path(folder).glob(n))), None)
    if own or a.get("change") or a.get("doing") or not a.get("same_as"): return own
    return picture(plan, folder, *twin(plan, b, a))


def twin(plan, b, a):
    """The beat and asset that `same_as` names: "asset" or "beat/asset", the nearest one shown before this."""
    shown = [(q, o) for q in plan["beats"] for o in q.get("assets") or []]; *beat, name = a["same_as"].split("/")
    for q, o in reversed(shown[:next(i for i, (_, o) in enumerate(shown) if o is a)]):
        if o["id"] == name and beat in ([], [q["id"]]): return q, o
    raise SystemExit(f"{b['id']}/{a['id']} is the same as {a['same_as']!r}, which is not shown before it")


def living(plan, b, a):
    """Whether this is a real person's photograph, or the same one again: those are never made to move."""
    return bool(a.get("person")) or bool(a.get("same_as")) and living(plan, *twin(plan, b, a))


def draw(plan, folder, hands=16):
    """Fill `folder` with every picture that is not there yet. Changed pictures and poses are edits of the first one, so a thing stays itself."""
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True); made = {}; jobs = []
    real.fetch(plan, folder); from_library(plan, folder)
    if os.environ.get("NEON_AI_GATEWAY_TOKEN"): on_sheets(plan, folder)

    def try_hard(text, cut, source=None, picky=False):
        error = raw = good = None
        for turn in range(3):
            try:
                raw = ask(text, source)
                if usable(raw, cut, picky): return raw, True
                good = good or (raw if usable(raw, cut) else None); error = "the backing was not clean"
            except TooDear:
                if raw: break
                raise
            except (urllib.error.URLError, KeyError, ValueError, TimeoutError) as e: error = e
            time.sleep(1.5 * turn)
        if good: return good, True  # some green shows through it; cutting it out takes that away
        if raw: return raw, False
        raise SystemExit(f"Could not make the picture for: {text[-200:]} ({error})")

    def fresh(b, a, to):
        cut = a.get("kind") != "print"; world = ", ".join(v for k in ("time", "place", "look") for v in [(plan.get("world") or {}).get(k)] if v); text = LOOK.get(a.get("medium"), LOOK["engraving"]) + a["subject"].rstrip(".") + "." + (f" Everything in it belongs to this world: {world}." if world else "")
        raw, clean = try_hard(text + (ALONE if cut else FULL), cut, picky=clear(a))
        if not clean: raw, _ = try_hard(text + FULL, False); to = to.with_name(to.stem + ".print.png")  # a picture that will not cut out is used whole, as a photograph on the table
        to.write_bytes(raw)

    def edited(b, a, to, text, wait, base):
        for w in wait: w.result()
        source = base(); 
        whole = a.get("kind") == "print" or ".print." in source.name
        if whole and "~" in to.stem: return
        raw, clean = try_hard("Edit this picture: " + text.rstrip(".") + "." + (KEEP.replace(" and flat green background", "") if whole else KEEP), not whole, source.read_bytes())
        if ".print." in source.name: to = to.with_name(to.stem + ".print.png")
        if clean: to.write_bytes(raw)
        elif to.stem.count("~") == 0: raise SystemExit(f"Could not change the picture {source.name}: {text}")

    def acting(b, a, to, wait, first):
        for w in wait: w.result()
        raw, clean = try_hard(AGAIN.format(a["doing"].rstrip(".")) + ALONE, True, first().read_bytes())
        if not clean: raise SystemExit(f"Could not draw {b['id']}/{a['id']} doing: {a['doing']}")
        to.write_bytes(raw)

    def origin(b, a):
        """The first picture of someone, so redrawing never drifts from copy to copy."""
        while a.get("same_as"): b, a = twin(plan, b, a)
        return b, a

    with ThreadPoolExecutor(hands) as pool:
        for b in plan["beats"]:
            for a in b.get("assets") or []:
                if a.get("kind") == "document" or real_map(plan, a): continue
                key = (b["id"], a["id"]); to = folder / f"{b['id']}-{a['id']}.png"; wait = []
                if a.get("same_as"): q, o = twin(plan, b, a); wait = made.get((q["id"], o["id"]), [])
                if not picture(plan, folder, b, a):
                    if a.get("doing"): q, o = origin(b, a); wait = [pool.submit(acting, b, a, to, made.get((q["id"], o["id"]), []), lambda q=q, o=o: picture(plan, folder, q, o))]; jobs += wait
                    elif a.get("change"): wait = [pool.submit(edited, b, a, to, a["change"], wait, lambda q=q, o=o: picture(plan, folder, q, o))]; jobs += wait
                    elif not a.get("same_as"): wait = [pool.submit(fresh, b, a, to)]; jobs += wait
                made[key] = wait
                if a.get("spare"): continue  # movement nobody asked for only ever comes with a sheet
                for i, text in enumerate(a.get("poses") or [], 1):
                    pose = folder / f"{b['id']}-{a['id']}~{i}.png"
                    if not pose.exists() and a.get("kind") != "print": jobs.append(pool.submit(edited, b, a, pose, text, wait, lambda b=b, a=a: picture(plan, folder, b, a)))
        short = []
        for j in jobs:
            try: j.result()
            except TooDear as e: why = e
        for b in plan["beats"]:
            for a in b.get("assets") or []:
                if a.get("kind") != "document" and not real_map(plan, a) and not picture(plan, folder, b, a): short.append(f"  {b['id']}/{a['id']}: {a.get('subject') or a.get('doing') or a.get('change')}")
                still = [i for i in range(1, len(a.get("poses") or []) + 1) if not (folder / f"{b['id']}-{a['id']}~{i}.png").exists()]
                if still and not a.get("spare") and a.get("kind") not in ("document", "print"): print(f"{b['id']}/{a['id']}: the movement the plan asks for could not be made: {'; '.join(a['poses'][i - 1] for i in still)}", file=sys.stderr)
        if short: raise SystemExit(f"{len(short)} pictures are missing and {why}. Give each a `library` picture or put a file in the pictures folder:\n" + "\n".join(short))
    return len(jobs)
