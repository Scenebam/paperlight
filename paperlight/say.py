"""How the narrator should say written figures. The voice stumbles on "US$80,000", so amounts are spelled out for it."""
import re

ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
SCALES = {"k": "thousand", "m": "million", "mn": "million", "bn": "billion", "b": "billion", "tn": "trillion", "thousand": "thousand", "million": "million", "billion": "billion", "trillion": "trillion"}
LANDS = {"US": "US", "C": "Canadian", "CA": "Canadian", "A": "Australian", "AU": "Australian", "NZ": "New Zealand", "HK": "Hong Kong", "S": "Singapore"}
COINS = {"$": ("dollar", "dollars", "cent", "cents"), "£": ("pound", "pounds", "penny", "pence"), "€": ("euro", "euros", "cent", "cents"), "¥": ("yen", "yen", "", ""), "₦": ("naira", "naira", "kobo", "kobo"), "₹": ("rupee", "rupees", "paisa", "paise")}
MONEY = re.compile(r"^(\W*?)((?:US|CA|C|AU|A|NZ|HK|S)(?=\$))?([$£€¥₦₹])(\d+(?:,\d{2,3})*)(?:\.(\d+))?(bn|tn|mn|[kmb])?(?:-([A-Za-z][\w-]*))?(\W*)$", re.I)
GROUPED = re.compile(r"^([^\w$£€¥₦₹]*)(\d{1,3}(?:,\d{3})+)(\.\d+)?(\W*)$")


def count(n):
    if n < 20: return ONES[n]
    if n < 100: return TENS[n // 10] + ("-" + ONES[n % 10] if n % 10 else "")
    for size, name in ((10 ** 12, "trillion"), (10 ** 9, "billion"), (10 ** 6, "million"), (1000, "thousand"), (100, "hundred")):
        if n >= size: return count(n // size) + " " + name + (" " + count(n % size) if n % size else "")


def spoken(text):
    """What to say for each written word, in the same order, so that cues still find their word."""
    words = text.split(); out = list(words)
    for i, w in enumerate(words):
        g = GROUPED.match(w)
        if g: out[i] = g[1] + count(int(g[2].replace(",", ""))) + (" point " + " ".join(ONES[int(d)] for d in g[3][1:]) if g[3] else "") + g[4]; continue
        m = MONEY.match(w)
        if not m: continue
        before, land, sign, whole, part, size, tail, after = m.groups(); one, many, bit, bits = COINS[sign]; n = int(whole.replace(",", "")); land = LANDS[land.upper()] + " " if land else ""; tail = tail or ""
        if tail.lower() in SCALES: size, tail = tail, ""
        size = SCALES[size.lower()] if size else ""; next_word = re.match(r"^(\w+)(\W*)$", words[i + 1]) if i + 1 < len(words) and not after and not tail and not size else None
        apart = next_word and next_word[1].lower() in SCALES and len(next_word[1]) > 2; last = i + 1 if apart else i; ends = next_word[2] if apart else after
        kind = i and words[i - 1].lower() in ("a", "an") and not ends and last + 1 < len(words) and not tail   # "a $50 million fraud"
        coin = land + (one if kind or n == 1 and not part and not size and not apart else many)
        if part and len(part) == 2 and bit and not size and not apart: said = f"{count(n)} {coin}" + (f" and {count(int(part))} {bit if int(part) == 1 else bits}" if int(part) else "")
        else:
            said = count(n) + (" point " + " ".join(ONES[int(d)] for d in part) if part else "") + (" " + size if size else "")
            if apart: out[i + 1] = f"{next_word[1]} {coin}{ends}"
            else: said += " " + coin
        out[i] = before + said + (" " + tail.replace("-", " ") if tail else "") + after
    return out
