"""Real people and real papers: the free, commercially licensed pictures the engine knows how to find, laid out like any other picture of a plan."""
import json
import re
import time
import unicodedata
import urllib.parse
from pathlib import Path

import cv2
import numpy as np

import clippings
import move

WORDS = lambda t: set(re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", t).casefold()))


CLEARED = json.loads((Path(__file__).parent / "cleared.json").read_text())   # the planner's everyday things, with the licence each was cleared under


def named(title, width=1920):
    """One file on Wikimedia Commons, no wider than asked, only if its licence allows commercial use."""
    return clippings.picture("https://commons.wikimedia.org/wiki/Special:Redirect/file/" + urllib.parse.quote(title.removeprefix("File:").replace(" ", "_")) + f"?width={width}", timeout=45, cleared=CLEARED.get(title))


def found(words):
    """The first cleared Commons picture whose title holds every word asked for: a near miss would show the wrong evidence."""
    for title in clippings.titles(words):
        if WORDS(words) <= WORDS(title):
            img, meta = named(title)
            if img: return img, meta
    return None, {"reason": f"nothing on Commons is titled with all of {words!r}"}


def looked_up(words): return (named if words.startswith("File:") else found)(words)


YEAR = re.compile(r"(?<!\d)(1[89]\d\d|20\d\d)(?!\d)")


def dated(name, year):
    """Photographs of a named person from their own category on Commons, those taken nearest a year first. A date that is only when the file was uploaded is no date."""
    ask = {"action": "query", "format": "json", "generator": "categorymembers", "gcmtitle": f"Category:{name}", "gcmtype": "file", "gcmlimit": 100, "prop": "imageinfo", "iiprop": "extmetadata|size|mime", "iiextmetadatafilter": "DateTimeOriginal|ImageDescription"}
    made, pages, more = [], {}, {}
    for _ in range(5):   # a well-known person has more photographs than fit in one answer
        got = clippings.read_json(clippings.COMMONS + urllib.parse.urlencode({**ask, **more}))
        for k, p in got.get("query", {}).get("pages", {}).items(): pages[k] = {**pages.get(k, {}), **p}
        more = got.get("continue")
        if not more: break
    for p in pages.values():
        if not p.get("imageinfo"): continue
        i = p["imageinfo"][0]; said = lambda k: re.sub(r"<[^>]+>", " ", str(((i.get("extmetadata") or {}).get(k) or {}).get("value", ""))); when = said("DateTimeOriginal")
        taken = not re.search("upload", when, re.I) and YEAR.search(when) or YEAR.search(p["title"])
        if taken and i.get("mime") in ("image/jpeg", "image/png") and min(i["width"], i["height"]) >= 480 and WORDS(name) <= WORDS(p["title"] + " " + said("ImageDescription")): made.append((abs(int(taken[1]) - year), -i["width"] * i["height"], p["title"], int(taken[1])))
    return [(title, taken) for *_, title, taken in sorted(made)]


def in_year(name, year, whole=False):
    """A person as they looked near a year, alone in the picture. Without such a photograph, their usual portrait."""
    try: near = dated(name, year)
    except Exception: near = []   # Commons did not answer
    for title, taken in near[:24]:
        img, meta = person(name, title)
        if img is None or meta.get("whole"): continue   # someone else is in it, or they could not be told from what is around them
        if whole: img, meta = person(name, title, True)
        return img, {**meta, "taken": taken}
    return person(name, whole=whole)


def crowd(k, a):
    """How many people were cut out together. A body can hide behind another's, so faces are counted too."""
    flat = ((k * a + .85 * (1 - a)) * 255).astype("u1"); s = 900 / max(flat.shape); small = cv2.resize(flat, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    faces = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_alt2.xml").detectMultiScale(small, 1.1, 6, minSize=(36, 36)); big = max((q[2] for q in faces), default=0)
    return max(len(move.people(np.dstack([k, k, k, a]).astype("f4"))[0]), sum(q[2] > .5 * big for q in faces))


def person(name, file=None, whole=False):
    """A named person cut out of a real photograph, in black and white as if clipped from print."""
    img, meta = looked_up(file) if file else clippings.portrait(name)
    if img is None: return None, meta
    cut = None if whole else clippings.cutout(img, pad=.02)
    if cut is None: return img, {**meta, "whole": True}
    q = np.asarray(cut).astype("f4") / 255; a = np.clip((q[..., 3] - .35) / .4, 0, 1); r = max(3, int(.012 * max(a.shape)) | 1)
    body = cv2.morphologyEx((a > .5).astype("u1"), cv2.MORPH_OPEN, cv2.getStructuringElement(2, (r, r))); n, lab, st, _ = cv2.connectedComponentsWithStats(body); size = np.sort(st[1:, 4])[::-1]
    if not len(size) or size[1:].sum() > .01 * size[0]: return img, {**meta, "whole": True}   # the cut lost part of them, so the photograph itself is laid down
    solid = cv2.morphologyEx((a > .5).astype("u1"), cv2.MORPH_CLOSE, cv2.getStructuringElement(2, (4 * r + 1, 4 * r + 1)), borderType=cv2.BORDER_REPLICATE); foot = np.flatnonzero(solid[-2 * r:].any(0)); edge = np.zeros((1, solid.shape[1]), "u1")
    if len(foot): edge[0, foot[0]:foot[-1] + 1] = 1   # where the photograph ends is not a gap in the person
    m, gaps, gap, _ = cv2.connectedComponentsWithStats(1 - np.vstack([solid, edge]), connectivity=4); gaps = gaps[:-1]; holes = np.isin(gaps, [i for i in range(1, m) if gap[i, 4] < .06 * size[0] and gap[i, 0] > 0 and gap[i, 0] + gap[i, 2] < solid.shape[1]]); holes = cv2.dilate(holes.astype("u1"), np.ones((2 * r + 1, 2 * r + 1))) > 0; a = np.where(holes | (solid > 0) & (cv2.erode(solid, np.ones((r, r))) > 0), 1, a)   # dark cloth the matte took for shadow
    a = (a * cv2.dilate(((lab == 1 + st[1:, 4].argmax()) | holes).astype("u1"), np.ones((3, 3))))[..., None]; k = q[..., :3] @ np.array([.3, .59, .11], "f4"); lo, hi = np.percentile(k[a[..., 0] > .9], (1, 99)); k = np.clip((k - lo) / max(hi - lo, .1), 0, 1)[..., None]
    if crowd(k[..., 0], a[..., 0]) > 1: return img, {**meta, "whole": True}   # someone else was cut out with them
    out = np.repeat(k, 3, 2) * a + np.array([0, 1, 0], "f4") * (1 - a); p = 24
    return cv2.copyMakeBorder((out * 255).astype("u1"), p, 0, p, p, cv2.BORDER_CONSTANT, value=(0, 255, 0)), meta


def thing(words):
    """An object cut out of a real photograph: found by what stands out, then trimmed along its own edges."""
    img, meta = looked_up(words)
    if img is None: return None, meta
    c = np.asarray(img.convert("RGB")); k = 1400 / max(c.shape[:2]); c = cv2.resize(c, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else c; whole = img, {**meta, "whole": True}; seen = clippings.thing_mask(img)
    if seen is None: return whole
    m = cv2.resize(np.asarray(seen), c.shape[1::-1]) / 255.0; r = max(5, int(.012 * max(c.shape)) | 1); near = cv2.dilate((m > .35).astype("u1"), np.ones((r * 3, r * 3))); sure = cv2.erode((m > .85).astype("u1"), np.ones((r, r)))
    if not .01 < (m > .5).mean() < .9 or not sure.any(): return whole
    lab = np.where(near == 0, cv2.GC_BGD, np.where(sure == 1, cv2.GC_FGD, np.where(m > .5, cv2.GC_PR_FGD, cv2.GC_PR_BGD))).astype("u1"); cv2.setRNGSeed(1); cv2.grabCut(c[..., ::-1].copy(), lab, None, np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_MASK)
    a = np.isin(lab, (1, 3)).astype("u1"); n, ids, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(a, cv2.MORPH_OPEN, np.ones((3, 3)))); body = 1 + st[1:, 4].argmax() if n > 1 else 0
    if not body or st[body, 4] < .5 * (m > .5).sum(): return whole
    close = cv2.dilate((ids == body).astype("u1"), np.ones((4 * r + 1, 4 * r + 1))); parts = [i for i in range(1, n) if i == body or st[i, 4] > .004 * st[body, 4] and (close[ids == i] > 0).any()]; kept = np.isin(ids, parts)   # a sail or a wheel parted from the rest by a dark gap is still part of it
    a = cv2.GaussianBlur(kept.astype("f4"), (0, 0), 1.1); a = np.clip((a - .35) / .5, 0, 1)[..., None]; x, y, w, h = cv2.boundingRect(kept.astype("u1")); p = 24
    out = (c * a + np.array([0, 255, 0]) * (1 - a))[y:y + h, x:x + w].astype("u1"); return cv2.copyMakeBorder(out, p, p, p, p, cv2.BORDER_CONSTANT, value=(0, 255, 0)), meta


def fetch(plan, folder):
    """Lay out every asset that names a real `person` or an `archive` picture ("File:..." or words to look for), and keep whose picture it is in credits.json."""
    folder = Path(folder); book = folder / "credits.json"; credits = json.loads(book.read_text()) if book.exists() else {}
    short = []
    for b in plan["beats"]:
        for a in b.get("assets") or []:
            n = f"{b['id']}-{a['id']}"; asked = [a.get("person"), a.get("archive"), a.get("kind") == "print"]; year = YEAR.search(str(a.get("when") or "")) if asked[0] and not asked[1] else None; asked += [int(year[1])] if year else []
            if not any(asked[:2]): continue
            have = list(folder.glob(f"{n}.*"))
            if have and (n not in credits or credits[n].get("asked", asked) == asked): continue   # one laid there by hand has no credit, and stays
            img, meta = in_year(asked[0], asked[3], asked[2]) if year else person(*asked) if asked[0] else looked_up(asked[1]) if asked[2] else thing(asked[1])
            if img is None: short.append(f"{b['id']}/{a['id']}: no usable real picture ({meta.get('reason')})"); continue
            for f in have: f.unlink()
            cv2.imwrite(str(folder / f"{n}{'.print' if meta.get('whole') else ''}.png"), np.asarray(img)[..., ::-1])
            credits[n] = {"asked": asked, **{k: " ".join(str(meta.get(k) or "").split()) for k in ("file_title", "artist", "license", "license_url", "description_url")}, **({"taken": meta["taken"]} if meta.get("taken") else {})}; book.write_text(json.dumps(credits, indent=1))
    if short: raise SystemExit("NO PICTURE " + "; ".join(short))
    return credits


def prefetch(hands=2):
    """Every cleared picture, kept on this machine, so that no film waits for one."""
    from concurrent.futures import ThreadPoolExecutor
    clippings.PATIENCE[0] = 400.0   # nobody is waiting for a film yet
    got = {}
    for turn in range(4):   # Commons turns away whoever asks too fast; those it refused are asked for again
        if turn: time.sleep(15)
        with ThreadPoolExecutor(hands) as pool: got.update(zip(left := [t for t in CLEARED if not got.get(t)], pool.map(lambda t: named(t)[0] is not None, left)))
        if all(got.values()): break
    print(f"{sum(got.values())} of {len(got)} cleared pictures are on this machine")


if __name__ == "__main__": prefetch()
