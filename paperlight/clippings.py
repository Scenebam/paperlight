"""Pictures of the real world: free files on Wikimedia Commons, taken only under a licence that allows commercial use, and people and
things cut out of them on this machine. Paperlight's own; it shares no code with any other engine."""
import functools
import hashlib
import io
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

UA = {"User-Agent": "paper-film-maker/1.0 (python-urllib)"}
STORE = Path.home() / ".cache/paperlight"
MODELS = Path(__file__).resolve().parent / "models"
COMMONS = "https://commons.wikimedia.org/w/api.php?"
TRIES = 9
PATIENCE = [90.0]   # seconds one process may spend waiting for its turn
FREE = re.compile(r"\b(public domain|cc0|cc zero|cc by(?:-sa)?(?: \d(?:\.\d)?)?|creative commons attribution(?:-sharealike)?|ofl|sil open font license|mit license|bsd|gfdl)\b", re.I)
BARRED = re.compile(r"\b(non-?commercial|nc\b|no derivatives|nd\b|fair use|non-free|copyrighted|all rights reserved|unknown|restrictions?)\b", re.I)


# --- asking, politely, and remembering the answer

def read(url, timeout=20):
    """Wikimedia turns away whoever asks too fast. A picture refused once is asked for again, as long as there is patience left."""
    for attempt in range(TRIES):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout).read()
        except urllib.error.HTTPError as error:
            asked = str((error.headers or {}).get("Retry-After") or ""); wait = max(min(1.7 ** attempt, 15), float(asked) if asked.isdigit() else 0)
            if error.code not in (429, 503) or attempt == TRIES - 1 or wait > PATIENCE[0]: raise
            PATIENCE[0] -= wait; time.sleep(wait)


def read_json(url, timeout=15): return json.loads(read(url, timeout).decode("utf-8", "replace"))


def _slot(shelf, key): return STORE / shelf / (hashlib.sha256(key.encode()).hexdigest()[:32] + ".json")


def kept(shelf, key):
    try: return json.loads(_slot(shelf, key).read_text())
    except (OSError, ValueError): return None


def keep(shelf, key, value):
    f = _slot(shelf, key)
    try: f.parent.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps(value) + "\n")
    except OSError: pass


# --- licences

def _plain(v): return re.sub(r"<[^>]+>", " ", str((v.get("value") if isinstance(v, dict) else v) or "")).strip()


def allows(licence, terms="", limits=""):
    text = f"{licence} {terms} {limits}"; return bool(FREE.search(text)) and not BARRED.search(text)


def title_of(where):
    """The "File:" title behind a Commons address, whether it is the original, a thumbnail or a redirect."""
    if where.lower().startswith("file:"): return where
    parts = [urllib.parse.unquote(p) for p in urllib.parse.urlparse(where).path.split("/") if p]
    if not parts: return None
    if "Special:Redirect" in parts: return "File:" + parts[-1]
    name = parts[-2] if len(parts) > 1 and ("thumb" in parts or re.match(r"\d+px-", parts[-1])) else parts[-1]
    return "File:" + name if re.search(r"\.(?:png|jpe?g|gif|webp|svg|tiff?)$", name, re.I) else None


def verdict(where):
    """What Commons says of a file's licence. No answer is not a yes."""
    title = title_of(where)
    if not title: return {"ok": False, "reason": "no-commons-file-title"}
    try:
        page = next(iter(read_json(COMMONS + urllib.parse.urlencode({"action": "query", "format": "json", "prop": "imageinfo", "iiprop": "url|extmetadata", "titles": title}))["query"]["pages"].values()))
        info = (page.get("imageinfo") or [{}])[0]; said = {k: _plain((info.get("extmetadata") or {}).get(k)) for k in ("LicenseShortName", "UsageTerms", "Restrictions", "Artist", "Credit", "LicenseUrl")}
    except (OSError, ValueError, KeyError, StopIteration) as error: return {"ok": False, "reason": "licence-metadata-unavailable", "error": type(error).__name__, "file_title": title}
    ok = allows(said["LicenseShortName"], said["UsageTerms"], said["Restrictions"])
    return {"ok": ok, "reason": "approved" if ok else "licence-not-commercially-safe", "file_title": title, "license": said["LicenseShortName"] or said["UsageTerms"] or "unknown", "usage_terms": said["UsageTerms"], "restrictions": said["Restrictions"],
            "artist": said["Artist"], "credit": said["Credit"], "license_url": said["LicenseUrl"], "description_url": info.get("descriptionurl") or "", "source_url": info.get("url") or ""}


def on_paper(im):
    """What is see-through lands on paper, not on the black hidden under it."""
    if im.mode == "P" and "transparency" in im.info: im = im.convert("RGBA")
    if im.mode not in ("RGBA", "LA", "PA"): return im.convert("RGB")
    im = im.convert("RGBA"); base = Image.new("RGBA", im.size, (248, 245, 237, 255)); base.alpha_composite(im); return base.convert("RGB")


def picture(url, timeout=20, cleared=None):
    """(image, licence), or (None, why not). `cleared` is a verdict already on file, so nobody is asked again."""
    file = _slot("pictures", url).with_suffix(".img"); meta = kept("pictures", url)
    if meta and meta.get("ok") and file.is_file():
        try: return on_paper(Image.open(file)), meta
        except OSError: pass   # it was cut off while it was being written
    meta = {"ok": True, "reason": "approved", **cleared} if cleared else verdict(url)
    if not meta["ok"]: return None, meta
    try:
        raw = read(url, timeout); img = on_paper(Image.open(io.BytesIO(raw)))
    except (OSError, ValueError) as error: return None, {**meta, "ok": False, "reason": "image-download-failed", "error": type(error).__name__}
    if min(img.size) < 40: return None, {**meta, "ok": False, "reason": "image-too-small"}
    try: file.parent.mkdir(parents=True, exist_ok=True); part = file.with_suffix(f".{time.time_ns()}"); part.write_bytes(raw); part.replace(file); keep("pictures", url, meta)
    except OSError: pass
    return img, meta


# --- finding them

def _search(words, limit, **more):
    return (read_json(COMMONS + urllib.parse.urlencode({"action": "query", "format": "json", "generator": "search", "gsrsearch": words, "gsrnamespace": 6, "gsrlimit": limit, "prop": "imageinfo", **more})).get("query") or {}).get("pages", {}).values()


def titles(words, limit=10):
    """Files on Commons that answer to some words."""
    try: return [p["title"] for p in _search(f"filetype:bitmap {words}", limit, iiprop="url") if p.get("imageinfo")]
    except (OSError, ValueError): return []


def portrait(name):
    """(image, licence) of a named person: the picture their own article leads with, or else one on Commons with their name on it."""
    import described
    lead = described._wiki_summary(name) or {}; urls = [u.split("?")[0] for u in ((lead.get("originalimage") or lead.get("thumbnail") or {}).get("source"),) if u]
    wanted = [w for w in re.findall(r"[a-z0-9]+", name.lower()) if len(w) > 2]
    try:
        for p in _search(name, 6, iiprop="url", iiurlwidth=900):
            info = (p.get("imageinfo") or [{}])[0]; url = (info.get("thumburl") or info.get("url") or "").split("?")[0]
            if url and url not in urls and sum(w in p["title"].lower() for w in wanted) >= min(2, len(wanted)): urls.append(url)
    except (OSError, ValueError): pass
    for url in urls:
        img, meta = picture(url)
        if img is not None and min(img.size) >= 120: return img, meta
    return None, {"reason": f"no licensed portrait of {name}"}


# --- cutting them out

@functools.lru_cache
def _model(name):
    import onnxruntime
    return onnxruntime.InferenceSession(str(MODELS / name), providers=["CPUExecutionProvider"])


def _asked(name, img, size, mean, spread):
    x = (np.asarray(img.convert("RGB").resize((size, size), Image.BILINEAR), "f4") / 255 - mean) / spread; net = _model(name)
    return net.run(None, {net.get_inputs()[0].name: x.transpose(2, 0, 1)[None].astype("f4")})[0][0, 0]


def _mask(y, img): return Image.fromarray((np.clip(y, 0, 1) * 255).astype("u1")).resize(img.size, Image.BILINEAR)


def person_mask(img):
    """How much of each point belongs to a person."""
    try: return _mask(_asked("modnet_fp16.onnx", img, 384, .5, .5), img)
    except Exception: return None   # a machine that cannot run it lays the whole photograph down


def thing_mask(img):
    """How much of each point belongs to whatever stands out."""
    try: y = _asked("u2netp.onnx", img, 320, np.array([.485, .456, .406], "f4"), np.array([.229, .224, .225], "f4"))
    except Exception: return None
    return _mask((y - y.min()) / max(1e-6, y.max() - y.min()), img)


def _cropped(img, mask, pad, least):
    ys, xs = np.where(np.asarray(mask) > least)
    if len(xs) < .008 * img.size[0] * img.size[1]: return None
    p = int(pad * max(img.size)); box = tuple(int(v) for v in (max(0, xs.min() - p), max(0, ys.min() - p), min(img.size[0], xs.max() + p), min(img.size[1], ys.max() + p)))
    out = img.convert("RGBA").crop(box); out.putalpha(mask.crop(box)); return out


def cutout(img, pad=.055):
    """A person cut out of a photograph, or what stands out in it when no person is found."""
    for mask, least in ((person_mask, 36), (thing_mask, 96)):
        m = mask(img)
        if m is not None and (out := _cropped(img, m, pad, least)) is not None: return out
    return None
