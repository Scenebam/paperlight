"""What makes a place a place: paper things standing about in it at their own depth, light lying on its floor, and small life in its air."""
import functools
import math
import random

import numpy as np

import cutouts
import scenery
import stock
import weather
from case_kit import held, upright
from lens import Item

GREEN, DEEP, DRY = (96, 126, 72), (58, 88, 62), (190, 164, 92)


def fan(x, y, n, long, wide, c, r=5, lean=0.0):
    """Blades from one root, like cut grass."""
    return [("p", c if i % 2 else tuple(int(v * .82) for v in c), [(x - r / 2, y), (x + long * math.sin(a) + 1, y - long * math.cos(a) * (.8 + .2 * (i % 3) / 2)), (x + r / 2, y)]) for i in range(n) for a in [lean + wide * (i / max(n - 1, 1) - .5)]]


OWN = {   # height, drawing size, marks: small things that nobody in the story touches
    "tuft": (.62, (90, 62), fan(45, 61, 9, 58, 1.5, GREEN)),
    "dry-tuft": (.62, (90, 62), fan(45, 61, 9, 58, 1.4, DRY)),
    "fern": (1.15, (150, 100), [q for i in range(7) for a in [-1.15 + i * .38] for q in (("l", (54, 92, 66), [(75, 99), (75 + 46 * math.sin(a), 99 - 62 * math.cos(a)), (75 + 72 * math.sin(a * 1.12), 99 - 78 * math.cos(a * 1.25))], 3), *(("e", (84, 124, 78), (75 + k * 72 * math.sin(a * 1.06), 99 - k * 84 * math.cos(a * 1.14), 7 * (1.2 - k), 11 * (1.2 - k))) for k in (.35, .5, .65, .8, .95)))]),
    "reeds": (2.3, (90, 150), fan(45, 149, 9, 138, .75, (104, 128, 82), 6) + [("e", (112, 70, 44), (45 + 40 * math.sin(a), 149 - 122 * math.cos(a), 4.5, 13)) for a in (-.26, .05, .3)]),
    "pebbles": (.30, (120, 32), [("e", (150, 146, 136), (24, 20, 17, 10)), ("e", (118, 114, 108), (60, 22, 13, 8)), ("e", (172, 166, 152), (92, 19, 20, 11))]),
    "mushrooms": (.55, (90, 70), [("r", "white", (24, 34, 33, 69), 2), ("r", "white", (60, 44, 67, 69), 2), ("s", "red", [(6, 38), (14, 12), (44, 12), (52, 38)]), ("s", "red", [(48, 48), (54, 32), (74, 32), (82, 48)]), ("ie", "white", (22, 24, 3.4, 3)), ("ie", "white", (36, 28, 3, 2.6))]),
    "log": (.75, (190, 60), [("r", "brown", (10, 14, 176, 56), 12), ("e", "wood", (176, 35, 12, 21)), ("ie", "brown", (176, 35, 6, 11)), ("il", (74, 50, 34), [(26, 28), (120, 26)], 2), ("il", (74, 50, 34), [(50, 44), (150, 42)], 2)]),
    "stump": (.8, (100, 70), [("p", "brown", [(6, 69), (18, 56), (21, 18), (79, 18), (82, 56), (94, 69)]), ("e", "wood", (50, 18, 30, 9)), ("ie", "brown", (50, 18, 16, 4))]),
    "birch": (6.4, (130, 220), [("p", "white", [(58, 219), (61, 40), (68, 40), (73, 219)]), *(("il", "black", [(60, y), (67 + y % 5, y + 2)], 2.4) for y in range(70, 214, 19)), ("s", (164, 172, 92), [(12, 104), (22, 36), (62, 4), (108, 34), (120, 100), (84, 128), (38, 126)]), ("s", (190, 188, 104), [(32, 92), (44, 36), (78, 26), (98, 66), (82, 104), (50, 108)])]),
    "bigpine": (6.8, (120, 210), [("r", "brown", (53, 170, 67, 209)), *(("p", c, [(60, a), (60 + w, b), (60 + w * .5, b - 9), (60, b + 3), (60 - w * .5, b - 9), (60 - w, b)]) for c, a, b, w in (((38, 66, 54), 92, 180, 57), ((48, 80, 62), 48, 134, 46), ((62, 96, 72), 4, 86, 34)))]),
    "roundtree": (5.4, (150, 180), [("s", "brown", [(66, 179), (70, 96), (56, 70), (92, 70), (82, 96), (88, 179)]), ("s", (72, 104, 66), [(6, 84), (16, 34), (58, 4), (112, 10), (144, 52), (138, 100), (98, 122), (36, 118)]), ("s", (104, 134, 80), [(28, 74), (42, 32), (82, 18), (118, 44), (112, 84), (66, 98)]), ("is", (134, 158, 96), [(48, 56), (62, 34), (92, 32), (100, 54), (74, 66)])]),
    "palm": (6.0, (170, 200), [("s", (134, 100, 64), [(76, 199), (84, 120), (96, 44), (104, 46), (98, 122), (94, 199)]), *(("il", (98, 70, 46), [(79 + (y < 120) * 6, y), (97 + (y < 120) * 3, y - 3)], 2.2) for y in range(70, 194, 15)), *(("s", c, [(98, 46), (98 + dx * .5, 20 + dy * .3), (98 + dx, 40 + dy), (98 + dx * .5, 36 + dy * .4)]) for dx, dy, c in ((-92, 24, (62, 98, 62)), (-70, -22, (84, 122, 70)), (66, 28, (62, 98, 62)), (62, -20, (84, 122, 70)), (-46, 56, (74, 110, 66)), (36, 56, (74, 110, 66))))]),
    "cactus": (3.6, (110, 150), [("r", (86, 126, 84), (42, 8, 68, 149), 13), ("r", (86, 126, 84), (10, 48, 26, 94), 8), ("r", (86, 126, 84), (12, 80, 52, 95), 7), ("r", (86, 126, 84), (84, 34, 100, 80), 8), ("r", (86, 126, 84), (60, 66, 98, 81), 7), ("il", (54, 88, 62), [(50, 20), (50, 144)], 2), ("il", (54, 88, 62), [(60, 20), (60, 144)], 2)]),
    "sunflower": (2.3, (70, 150), [("l", (84, 116, 66), [(35, 149), (35, 44)], 5), ("s", GREEN, [(35, 110), (10, 84), (6, 98), (30, 118)]), ("s", GREEN, [(35, 92), (60, 70), (64, 84), (40, 100)]), ("p", "gold", [(35 + (33 if i % 2 else 21) * math.cos(i * math.tau / 24), 34 + (33 if i % 2 else 21) * math.sin(i * math.tau / 24)) for i in range(24)]), ("e", "brown", (35, 34, 15, 15))]),
    "blooms": (.95, (110, 90), [*(("l", (84, 116, 66), [(x, 89), (x + d, y)], 3) for x, y, d in ((22, 34, -4), (50, 18, 2), (82, 30, 6))), *(("e", c, (x + 9 * math.cos(k * 1.257), y + 9 * math.sin(k * 1.257), 7, 7)) for x, y, c in ((18, 32, "rose"), (52, 16, "red"), (88, 28, "lilac")) for k in range(5)), *(("e", "gold", (x, y, 5, 5)) for x, y in ((18, 32), (52, 16), (88, 28))), ("s", GREEN, [(30, 84), (12, 66), (30, 68)]), ("s", GREEN, [(66, 84), (92, 62), (78, 82)])]),
    "hay": (1.5, (130, 90), [("r", (206, 170, 88), (4, 6, 126, 89), 8), *(("il", (160, 122, 56), [(8, y), (122, y + 3)], 2) for y in range(18, 86, 12)), ("il", "oxblood", [(40, 6), (40, 89)], 3), ("il", "oxblood", [(90, 6), (90, 89)], 3)]),
    "signpost": (2.9, (110, 140), [("r", "brown", (50, 8, 58, 139)), ("p", "wood", [(10, 20), (88, 20), (102, 33), (88, 46), (10, 46)]), ("p", (178, 132, 86), [(98, 56), (24, 56), (10, 68), (24, 80), (98, 80)])]),
    "streetlamp": (5.6, (70, 210), [("r", (52, 58, 66), (32, 34, 38, 206)), ("r", (52, 58, 66), (24, 196, 46, 209), 3), ("l", (52, 58, 66), [(35, 44), (22, 38)], 3), ("l", (52, 58, 66), [(35, 44), (48, 38)], 3), ("p", "lit", [(24, 8), (46, 8), (43, 34), (27, 34)]), ("p", (52, 58, 66), [(20, 9), (35, 0), (50, 9)]), ("r", (52, 58, 66), (25, 33, 45, 37))]),
    "hydrant": (1.1, (60, 80), [("r", "red", (16, 22, 44, 78), 4), ("s", "red", [(14, 24), (20, 8), (40, 8), (46, 24)]), ("r", "red", (6, 36, 54, 50), 4), ("r", (128, 40, 34), (12, 70, 48, 79), 2)]),
    "bin": (1.5, (70, 90), [("p", (84, 104, 104), [(10, 18), (60, 18), (54, 89), (16, 89)]), ("r", (60, 78, 80), (5, 9, 65, 20), 4), *(("il", (60, 78, 80), [(x, 26), (x + (35 - x) * .1, 84)], 2.4) for x in (24, 35, 46))]),
    "postbox": (2.0, (60, 110), [("s", "red", [(8, 109), (8, 26), (18, 6), (42, 6), (52, 26), (52, 109)]), ("ir", "black", (16, 34, 44, 40)), ("ir", "white", (20, 48, 40, 66))]),
    "bollard": (1.2, (40, 80), [("s", (60, 66, 74), [(8, 79), (12, 20), (6, 12), (12, 3), (28, 3), (34, 12), (28, 20), (32, 79)])]),
    "crates": (2.5, (140, 140), [("r", "wood", (4, 74, 70, 139), 2), ("r", (174, 126, 80), (72, 78, 136, 139), 2), ("r", (140, 98, 60), (34, 10, 100, 73), 2), *(("il", "brown", q, 3) for q in ([(8, 78), (66, 135)], [(76, 82), (132, 135)], [(38, 14), (96, 69)])), *(("il", "brown", [(a, y), (b, y)], 2.4) for a, b, y in ((4, 70, 96), (72, 136, 100), (34, 100, 32)))]),
    "barrel": (1.9, (80, 100), [("s", "wood", [(12, 99), (4, 50), (12, 2), (68, 2), (76, 50), (68, 99)]), ("il", "charcoal", [(8, 24), (72, 24)], 5), ("il", "charcoal", [(8, 76), (72, 76)], 5), *(("il", "brown", [(x, 4), (x, 96)], 1.6) for x in (26, 40, 54))]),
    "sacks": (1.2, (140, 80), [("s", (196, 168, 120), [(6, 79), (4, 40), (26, 20), (24, 8), (42, 8), (44, 20), (66, 42), (64, 79)]), ("s", (180, 150, 104), [(66, 79), (66, 44), (88, 26), (86, 14), (104, 14), (106, 26), (132, 46), (130, 79)]), ("il", "brown", [(24, 20), (44, 20)], 3), ("il", "brown", [(86, 27), (106, 27)], 3)]),
    "potplant": (2.4, (120, 150), [("p", (178, 100, 66), [(34, 106), (86, 106), (78, 149), (42, 149)]), ("r", (198, 118, 78), (30, 98, 90, 110), 2), *(("s", c, [(60, 100), (60 + dx * .45 - 9, 60 + dy * .3), (60 + dx, 20 + dy), (60 + dx * .55 + 9, 66 + dy * .4)]) for dx, dy, c in ((-52, 26, (62, 100, 70)), (50, 22, (62, 100, 70)), (-28, -10, (86, 124, 80)), (30, -12, (86, 124, 80)), (2, -18, (104, 142, 88))))]),
    "tallplant": (3.6, (110, 180), [("p", (70, 76, 86), [(36, 138), (76, 138), (70, 179), (42, 179)]), ("l", "brown", [(56, 138), (54, 60)], 4), *(("s", c, [(55, y), (55 + dx * .5, y - 18), (55 + dx, y - 8), (55 + dx * .5, y + 6)]) for dx, y, c in ((-46, 112, (62, 100, 70)), (46, 98, (74, 112, 74)), (-50, 76, (86, 124, 80)), (48, 60, (62, 100, 70)), (-36, 42, (74, 112, 74)), (30, 26, (104, 142, 88))))]),
    "floorlamp": (4.3, (80, 170), [("l", (74, 62, 52), [(40, 166), (40, 44)], 4), ("e", (74, 62, 52), (40, 166, 18, 4)), ("p", (244, 206, 128), [(22, 6), (58, 6), (74, 48), (6, 48)]), ("il", (206, 160, 88), [(8, 44), (72, 44)], 3)]),
    "armchair": (2.4, (130, 120), [("s", (150, 78, 62), [(18, 104), (20, 18), (44, 4), (88, 4), (110, 18), (112, 104)]), ("r", (174, 98, 76), (28, 64, 102, 88), 7), ("r", (128, 62, 52), (6, 50, 30, 108), 10), ("r", (128, 62, 52), (100, 50, 124, 108), 10), ("r", "brown", (16, 106, 24, 119)), ("r", "brown", (106, 106, 114, 119))]),
    "sidetable": (1.9, (90, 100), [("r", "wood", (6, 40, 84, 48), 2), ("r", "wood", (14, 48, 21, 99)), ("r", "wood", (69, 48, 76, 99)), ("r", (178, 132, 86), (12, 74, 78, 80)), ("s", "teal", [(20, 40), (16, 26), (24, 14), (32, 14), (40, 26), (36, 40)]), *(("e", "rose", (28 + d, 8 + abs(d) * .4, 5, 5)) for d in (-8, 0, 8)), ("r", "oxblood", (48, 33, 74, 40)), ("r", "mustard", (52, 27, 72, 33))]),
    "bookcase": (4.6, (120, 170), [("r", (120, 80, 52), (2, 2, 118, 169), 2), *(("ir", (78, 50, 34), (9, y, 111, y + 32)) for y in (10, 50, 90, 130)), *(("ir", ("oxblood", "mustard", "teal", "sage", "navy", "bone")[(i * 7 + y) % 6], (13 + i * 9, y + 5 + (i * 5) % 8, 20 + i * 9, y + 32)) for y in (10, 50, 90, 130) for i in range(10) if (i * 3 + y // 10) % 8)]),
    "cabinet": (3.0, (80, 130), [("r", (120, 134, 128), (3, 3, 77, 129), 3), *(("ir", (92, 106, 102), (9, y, 71, y + 34)) for y in (9, 48, 87)), *(("ir", (120, 134, 128), (12, y + 3, 68, y + 31)) for y in (9, 48, 87)), *(("ir", "gold", (32, y + 12, 48, y + 17)) for y in (9, 48, 87))]),
    "watercooler": (2.9, (70, 140), [("s", (150, 194, 204), [(16, 48), (14, 14), (22, 4), (48, 4), (56, 14), (54, 48)]), ("r", "white", (10, 46, 60, 139), 4), ("ir", (120, 134, 128), (20, 60, 50, 84)), ("ie", "red", (28, 68, 3, 3)), ("ie", "blue", (42, 68, 3, 3))]),
    "papers": (.75, (110, 60), [("p", "bone", [(8, 58), (12, 46), (98, 46), (102, 58)]), ("p", "white", [(14, 46), (10, 34), (90, 36), (96, 46)]), ("p", "cream", [(18, 36), (22, 24), (100, 26), (96, 36)]), ("p", "bone", [(24, 26), (20, 12), (86, 10), (92, 24)])]),
    "screenboard": (3.6, (170, 140), [("r", "charcoal", (4, 6, 166, 98), 4), ("ir", (40, 66, 78), (10, 12, 160, 92)), ("il", (110, 206, 170), [(18, 78), (46, 60), (70, 68), (98, 40), (124, 46), (150, 22)], 4), ("r", "charcoal", (80, 98, 90, 132)), ("r", "charcoal", (52, 130, 118, 139), 3)]),
    "rack": (4.4, (90, 170), [("r", (42, 50, 62), (3, 3, 87, 169), 3), *(("ir", (66, 80, 96), (10, y, 80, y + 13)) for y in range(12, 158, 19)), *(("ie", ((112, 220, 160), (244, 176, 84), (112, 180, 240))[(y // 19 + i) % 3], (18 + 9 * i, y + 6.5, 2.2, 2.2)) for y in range(12, 158, 19) for i in range(3))]),
    "drip": (3.5, (60, 150), [("l", (132, 146, 150), [(30, 142), (30, 8)], 3), ("l", (132, 146, 150), [(16, 14), (30, 8), (44, 14)], 3), ("l", (132, 146, 150), [(10, 148), (30, 138), (50, 148)], 4), ("s", (196, 222, 226), [(36, 16), (52, 16), (52, 46), (44, 54), (36, 46)])]),
    "candles": (3.0, (80, 130), [("l", "gold", [(40, 126), (40, 54)], 5), ("l", "gold", [(12, 50), (16, 62), (64, 62), (68, 50)], 4), ("e", "gold", (40, 126, 18, 4)), *(("r", "cream", (x - 4, 28, x + 4, 52)) for x in (12, 40, 68)), *(("s", "lit", [(x, 6), (x + 6, 20), (x, 28), (x - 6, 20)]) for x in (12, 40, 68))]),
    "ropepost": (1.7, (150, 90), [("r", "gold", (8, 12, 15, 86)), ("r", "gold", (135, 12, 142, 86)), ("e", "gold", (11, 9, 7, 7)), ("e", "gold", (138, 9, 7, 7)), ("r", "gold", (2, 83, 22, 89)), ("r", "gold", (128, 83, 148, 89)), ("l", "oxblood", [(12, 20), (44, 46), (76, 54), (108, 46), (138, 20)], 7)]),
    "trolley": (2.6, (130, 120), [("r", (150, 160, 160), (112, 6, 118, 104)), ("r", (150, 160, 160), (10, 98, 122, 106)), ("e", "charcoal", (24, 112, 7, 7)), ("e", "charcoal", (104, 112, 7, 7)), ("r", "oxblood", (18, 62, 70, 98), 4), ("r", "teal", (72, 48, 108, 98), 4), ("r", "mustard", (26, 36, 68, 62), 4)]),
    "plinth": (1.15, (110, 90), [("r", "brown", (50, 22, 60, 78)), ("s", "brown", [(24, 89), (34, 76), (76, 76), (86, 89)]), ("r", "wood", (6, 8, 104, 22), 5), ("s", (206, 196, 176), [(14, 6), (96, 6), (100, 20), (84, 30), (55, 20), (26, 30), (10, 20)])]),
    "surfboard": (3.6, (50, 170), [("s", "teal", [(25, 2), (46, 60), (44, 130), (25, 169), (6, 130), (4, 60)]), ("il", "white", [(25, 10), (25, 160)], 3), ("il", "orange", [(8, 70), (42, 70)], 6)]),
    "shells": (.36, (120, 40), [("s", "rose", [(8, 38), (4, 18), (22, 6), (40, 18), (36, 38)]), *(("il", (160, 96, 86), [(22, 36), (x, 12)], 1.6) for x in (12, 22, 32)), ("p", "orange", [(86 + (18 if i % 2 == 0 else 8) * math.sin(i * math.pi / 5), 22 - (18 if i % 2 == 0 else 8) * math.cos(i * math.pi / 5)) for i in range(10)])]),
    "lifebuoy": (1.5, (90, 90), [("e", "red", (45, 45, 43, 43)), ("ie", (120, 126, 120), (45, 45, 20, 20)), *(("ip", "white", [(45 + 21 * math.cos(a - .28), 45 + 21 * math.sin(a - .28)), (45 + 42 * math.cos(a - .28), 45 + 42 * math.sin(a - .28)), (45 + 42 * math.cos(a + .28), 45 + 42 * math.sin(a + .28)), (45 + 21 * math.cos(a + .28), 45 + 21 * math.sin(a + .28))]) for a in (.785, 2.356, 3.927, 5.498))]),
    "drift": (.8, (200, 60), [("s", (234, 238, 240), [(2, 59), (30, 30), (70, 12), (120, 8), (166, 26), (198, 59)]), ("is", (212, 222, 230), [(30, 56), (80, 36), (140, 36), (180, 56)])]),
    "coral": (1.7, (120, 110), [("l", (206, 104, 92), [(60, 109), (60, 60), (34, 30)], 11), ("l", (206, 104, 92), [(60, 72), (88, 44), (86, 16)], 10), ("l", (206, 104, 92), [(50, 48), (56, 12)], 9), ("l", (206, 104, 92), [(38, 36), (14, 26)], 8), ("l", (206, 104, 92), [(88, 46), (108, 40)], 8)]),
    "kelp": (3.8, (80, 170), [("l", (58, 116, 96), [(40, 169), (26, 120), (48, 74), (34, 10)], 8), *(("s", (76, 140, 108), [(x, y), (x + d, y - 12), (x + d * 1.4, y - 26), (x + d * .3, y - 14)]) for x, y, d in ((30, 136, -22), (34, 112, 24), (44, 88, 26), (44, 66, -26), (38, 40, 22), (34, 26, -18)))]),
    "moonrock": (1.0, (130, 64), [("s", (150, 150, 160), [(3, 63), (12, 30), (44, 8), (86, 6), (118, 30), (127, 63)]), ("ie", (116, 116, 128), (48, 32, 11, 7)), ("ie", (116, 116, 128), (84, 42, 8, 5))]),
}
GRASS = (("tuft", 11), ("blooms", 3), ("pebbles", 2))
DRESS = {   # what stands tall between the players and the back, and what is small and lies about: with how many of each
    "sky": ((), (("tuft", 0),)), "night": ((("bigpine", 3), ("roundtree", 2)), (("tuft", 8), ("rock", 2))), "hills": ((("roundtree", 3), ("bush", 3)), GRASS), "forest": ((("bigpine", 5), ("birch", 3), ("bush", 2)), (("fern", 6), ("mushrooms", 3), ("log", 1), ("stump", 1), ("tuft", 5))),
    "sea": ((), ()), "deck": ((("barrel", 2), ("crates", 1)), (("bollard", 2), ("lifebuoy", 1))), "tower": ((("crates", 1), ("barrel", 1)), (("papers", 1),)), "shop": ((("sacks", 2), ("sidetable", 1)), ()), "city": ((("streetlamp", 3), ("roundtree", 2)), (("hydrant", 1), ("bin", 2), ("postbox", 1))), "city-night": ((("streetlamp", 4),), (("hydrant", 1), ("bin", 2), ("postbox", 1))), "street": ((("streetlamp", 3), ("roundtree", 2)), (("hydrant", 1), ("bin", 2), ("postbox", 1), ("crates", 1))),
    "harbor": ((("crates", 3),), (("bollard", 4), ("barrel", 3), ("lifebuoy", 1))), "marina": ((("palm", 3),), (("bollard", 4), ("lifebuoy", 2))), "desert": ((("cactus", 4),), (("rock", 3), ("dry-tuft", 6), ("pebbles", 3))),
    "market": ((("crates", 2), ("potplant", 1)), (("sacks", 3), ("barrel", 2))), "village": ((("roundtree", 3), ("bush", 2)), (("dry-tuft", 7), ("sacks", 1), ("pebbles", 3), ("stump", 1))), "park": ((("roundtree", 3), ("streetlamp", 2), ("bush", 2)), GRASS), "farm": ((("sunflower", 7), ("roundtree", 1)), (("hay", 2), ("tuft", 8), ("barrel", 1))),
    "mountains": ((("bigpine", 5),), (("rock", 3), ("tuft", 8), ("blooms", 2))), "snowfield": ((("bigpine", 5),), (("drift", 6), ("rock", 2))), "road": ((("signpost", 1), ("bush", 3), ("roundtree", 1)), (("dry-tuft", 7), ("rock", 2), ("pebbles", 3))), "beach": ((("palm", 3), ("surfboard", 1)), (("shells", 5), ("dry-tuft", 4), ("pebbles", 2))), "island": ((("palm", 4),), (("shells", 5), ("rock", 2), ("dry-tuft", 3))),
    "lake": ((("reeds", 5), ("birch", 2)), GRASS), "garden": ((("roundtree", 2), ("sunflower", 4), ("bush", 3)), (("blooms", 8), ("tuft", 6), ("mushrooms", 1))),
    "kitchen": ((("potplant", 2),), (("sacks", 1),)), "home": ((("floorlamp", 1), ("bookcase", 1), ("armchair", 1), ("tallplant", 1), ("sidetable", 1)), ()), "bedroom": ((("sidetable", 1), ("tallplant", 1), ("floorlamp", 1)), ()), "classroom": ((("bookcase", 1), ("potplant", 1), ("cabinet", 1)), (("papers", 2),)),
    "office": ((("tallplant", 2), ("cabinet", 2), ("watercooler", 1)), (("papers", 2), ("bin", 1))), "attic": ((("crates", 2), ("floorlamp", 1)), (("papers", 2), ("barrel", 1))), "cafe": ((("tallplant", 2), ("sidetable", 2)), ()), "hospital": ((("drip", 2), ("cabinet", 1), ("potplant", 1)), ()),
    "lab": ((("cabinet", 2), ("rack", 1), ("potplant", 1)), ()), "bank": ((("tallplant", 2), ("ropepost", 3)), ()), "casino": ((("ropepost", 2), ("tallplant", 2)), ()), "courtroom": ((("tallplant", 2),), ()), "church": ((("candles", 4),), ()), "theatre": ((("ropepost", 3),), ()), "stage": ((("ropepost", 2),), ()), "parliament": ((("tallplant", 2),), ()), "boardroom": ((("tallplant", 2), ("screenboard", 1)), ()), "penthouse": ((("tallplant", 3),), ()),
    "warehouse": ((("crates", 5),), (("sacks", 2), ("barrel", 2))), "mailroom": ((("crates", 2), ("cabinet", 1)), (("sacks", 3), ("papers", 2))), "evidence-room": ((("cabinet", 3), ("crates", 1)), (("papers", 3),)), "newsroom": ((("screenboard", 2), ("tallplant", 1), ("cabinet", 1)), (("papers", 4), ("bin", 1))), "trading-floor": ((("screenboard", 3), ("tallplant", 1)), (("papers", 4),)),
    "server-room": ((("rack", 4),), ()), "mining-hall": ((("rack", 4),), ()), "vault": ((("ropepost", 1), ("cabinet", 2)), ()), "interview-room": ((("cabinet", 1), ("watercooler", 1)), ()), "prison": ((), (("bin", 1),)), "subway": ((), (("bin", 2),)), "airport": ((("tallplant", 2), ("trolley", 2)), (("bin", 1),)),
    "undersea": ((("kelp", 6),), (("coral", 5), ("shells", 5), ("rock", 3))), "space": ((), (("moonrock", 6), ("pebbles", 3))),
}
PANES = {"tower": "panes", "shop": "panes", "home": "panes", "bedroom": "panes", "classroom": "panes", "kitchen": "panes", "office": "blinds", "attic": "panes", "hospital": "panes", "cafe": "panes", "courtroom": "panes", "boardroom": "blinds", "newsroom": "blinds", "interview-room": "blinds", "evidence-room": "blinds", "prison": "bars", "church": "glass", "warehouse": "panes", "theatre": "spot", "stage": "spot", "casino": "spot", "trading-floor": "blinds", "mailroom": "panes", "parliament": "panes", "bank": "panes", "lab": "blinds",
         "forest": "leaves", "park": "leaves", "garden": "leaves", "undersea": "ripples"}
AIRS = {**dict.fromkeys(("tower", "shop", "home", "bedroom", "attic", "church", "classroom", "warehouse", "theatre", "courtroom", "evidence-room", "bank", "mailroom"), "mote"), **dict.fromkeys(("garden", "park", "hills", "farm", "lake"), "petal"), "forest": "drop-leaf", "undersea": "bubble"}   # by day
GLOWS = ("night", "forest", "garden", "park", "farm", "lake", "village", "hills")   # fireflies after dark


def size_of(look):
    if look in OWN: h, (w, t), _ = OWN[look]; return h * w / t, h
    return cutouts.size_of(look)


def bake(a, seed):
    """One thing, or the white that lies on it once it has snowed."""
    look = a["look"]; k = min(4.4, 760 / OWN[look][1][1]) if look in OWN else 0; img = cutouts.cut((OWN[look][1][0], OWN[look][1][1] + 6), OWN[look][2], seed, k=k)[:int(OWN[look][1][1] * k)] if look in OWN else cutouts.thing({"look": look}, seed)
    return scenery.capped(img, seed) if a.get("cap") else img


def light(kind, seed=0):
    """What the light draws on a floor: window panes, blinds, coloured glass, the shade of leaves."""
    w, h = 900, 620; y, x = np.mgrid[:h, :w].astype("f4"); u, v = x / w, y / h; c = np.ones((h, w, 3), "f4") * np.array([1.0, .93, .74]); soft = lambda m, r=7: stock.cv2.GaussianBlur(m.astype("f4"), (0, 0), r)
    if kind == "spot": r = np.hypot((u - .5) * 2, (v - .5) * 2); return stock.pack(c, np.clip((1 - r) * 4, 0, 1) ** 1.5 * .46)
    if kind == "leaves": n = stock.noise(h, w, 74, seed + 4, 3); e = np.clip(1.25 - np.hypot((u - .5) * 2, (v - .5) * 2) * 1.25, 0, 1); return stock.pack(np.ones((h, w, 3), "f4") * np.array([.10, .15, .10]), soft(np.clip(n * 3 + .1, 0, 1), 6) * e * .30)
    if kind == "ripples": n = np.abs(np.sin(u * 17 + 2.4 * np.sin(v * 9 + seed)) * np.sin(v * 15 + 2.2 * np.sin(u * 11))); e = np.clip(1.25 - np.hypot((u - .5) * 2, (v - .5) * 2) * 1.25, 0, 1); return stock.pack(np.ones((h, w, 3), "f4") * np.array([.86, 1.0, .98]), soft(n < .10, 4) * e * .42)
    lean = u + .42 * (v - .5); inside = (lean > .16) & (lean < .84) & (v > .06) & (v < .94); q = (lean - .16) / .68
    if kind == "blinds": m = inside & (np.mod(v * 13, 1) > .42) & (np.abs(q - .5) > .012)
    elif kind == "bars": m = inside & (np.mod(q * 6, 1) > .20)
    else: m = inside & (np.abs(np.mod(q * 2 + .5, 1) - .5) > .030) & (np.abs(np.mod(v * 3 + .5, 1) - .5) > .045)
    if kind == "glass":
        hue = np.array([(.92, .30, .26), (.98, .78, .30), (.30, .56, .86), (.42, .74, .46), (.72, .42, .78)], "f4"); c = hue[((q * 4).astype(int) * 2 + (v * 6).astype(int) * 3) % 5]; m &= (np.mod(q * 4, 1) > .05) & (np.mod(v * 6, 1) > .05)
    return stock.pack(c, soft(m) * (.36 if kind != "glass" else .30))


def bit(kind, seed=0):
    """The smallest things: a mote, a petal, a bubble, a firefly."""
    n = 64; y, x = np.mgrid[:n, :n] / n * 2 - 1 + 1 / n; r = np.hypot(x, y)
    if kind == "bubble": return stock.pack(np.ones((n, n, 3), "f4") * np.array([.80, .95, .96]), np.clip((.94 - r) * 14, 0, 1) * np.clip((r - .70) * 9, .16, 1) * .8 + np.exp(-((x + .35) ** 2 + (y + .35) ** 2) * 40) * .5)
    if kind == "firefly": return stock.pack(np.ones((n, n, 3), "f4") * np.array([1.0, .93, .48]), np.clip(np.exp(-r * r * 26) + .38 * np.exp(-r * r * 5) * (r < 1), 0, 1))
    if kind == "mote": return stock.pack(np.ones((n, n, 3), "f4") * np.array([1.0, .95, .82]), np.clip(1 - r, 0, 1) ** 1.4 * .75)
    c = (226, 164, 160) if kind == "petal" else (178, 112, 52); return stock.pack(stock.paper(n, n, c, seed, .2), np.clip((.92 - np.hypot(x * (1 + .5 * y), y * 1.05)) * 14, 0, 1))


def looks_in(q):
    """Everything the beat itself puts on the floor."""
    if isinstance(q, dict): return set().union({q["look"]} if isinstance(q.get("look"), str) else set(), *map(looks_in, q.values()))
    return set().union(set(), *map(looks_in, q)) if isinstance(q, (list, tuple)) else set()


KIN = {"tree": {"roundtree", "birch", "bigpine", "palm", "stump", "log"}, "pine": {"bigpine", "birch"}, "flower": {"blooms", "sunflower"}, "lamp": {"floorlamp"}, "sofa": {"armchair"}, "sprout": {"tuft", "blooms", "roundtree", "sunflower"}, "chair": {"armchair"}, "chest": {"crates"}, "box": {"crates"}, "table": {"sidetable"}, "candle": {"candles"}}


def chosen(b):
    """What this beat's place is dressed with. What the story itself is about is not also scenery."""
    own = looks_in(b.get(b["shot"]) or {}); out_ = own | set().union(set(), *(KIN[q] for q in own & KIN.keys())); return tuple(tuple((k, n) for k, n in row if k not in out_ and n) for row in DRESS.get(b.get("ground"), ((), ())))


def dark(b):
    hour = (b.get("set") or {}).get("hour"); return hour in ("night", "dusk") or hour is None and scenery.PLACES[b["ground"]][0] == "night"


def shines(b):
    """Whether there is light to lie on the floor: not under a dark sky."""
    g = b.get("ground"); q = b.get("set") or {}; return g in PANES and (PANES[g] == "spot" or not (q.get("beyond") or weather.outside(b)) and not (dark(b) and PANES[g] in ("leaves", "blinds")))


def life(b):
    """What drifts in the air when there is no weather."""
    g = b.get("ground")
    if weather.outside(b): return None
    return "firefly" if dark(b) and g in GLOWS else AIRS.get(g) if not dark(b) or AIRS.get(g) in ("mote", "bubble") else None


def sheets(b):
    """The papers this beat's place needs."""
    g = b.get("ground")
    if g not in scenery.PLACES: return {}
    made = {f"dress:{k}": ("dress", {"look": k}) for row in chosen(b) for k, _ in row}
    if (b.get("set") or {}).get("weather") == "snow": made |= {f"{n}:cap": (kind, {**a, "cap": True}) for n, (kind, a) in made.items()}
    if shines(b): made[f"lying:{PANES[g]}"] = ("dress-light", {"of": PANES[g]})
    if life(b): made[f"bit:{life(b)}"] = ("dress-bit", {"of": life(b)})
    return made


@functools.lru_cache(64)
def laid(g, row, seed):
    """Where everything stands: the tall things in the wings and well back, the small ones anywhere that is not underfoot."""
    r = random.Random(seed); tall, small = row; made = []; lot = [k for k, n in tall for _ in range(n)]; r.shuffle(lot); side = r.choice((-1, 1)); used = {-1: 2.9, 1: 2.9}
    for i, k in enumerate(lot):
        w, h = size_of(k); at = used[side] + w / 2 + r.uniform(.05, .8); size = r.uniform(.86, 1.12)
        made.append((k, side * at, r.uniform(3.3, 5.2) if h > 3 else r.uniform(2.7, 4.4), size, r.choice((-1, 1)), r.uniform(0, 6))); used[side] = at + w / 2 * (.62 if h > 5 else .9); side = -side
    for i, k in enumerate(k for k, n in small for _ in range(n)):
        w, h = size_of(k); x = r.uniform(-11, 11); front = h < .7 and r.random() < .30; y = r.uniform(-2.6, -1.9) if front else r.uniform(1.5, 4.8)
        if h > .7 and abs(x) < 2.6: x = math.copysign(2.6 + abs(x), x)
        made.append((k, x, y, r.uniform(.8, 1.2), r.choice((-1, 1)), r.uniform(0, 6)))
    return tuple(made)


BENDS = {"tuft": .9, "dry-tuft": .9, "fern": .5, "reeds": .7, "blooms": .6, "sunflower": .4, "palm": .22, "birch": .18, "roundtree": .14, "bigpine": .12, "bush": .15, "kelp": .9, "drip": .05}


def dress(desk, g, far, seed):
    """Stand it all up. What bends in the wind bends from its foot; the rest is card, and still."""
    s, b = desk.s, desk.b; rows = chosen(b); lot = laid(g, rows, seed); snow = f"dress:{lot[0][0]}:cap" in s.k.aspect if lot else False; W = 32.0; strong = lambda t: s.wind(t) if hasattr(s, "wind") else .35
    def draw(t):
        made = []; past = desk.past(t); keep = getattr(desk, "rear", ()); blow = strong(t); fall = s.settled(t) if snow and hasattr(s, "settled") else 0
        for k, x, y, size, way, ph in lot:
            w, h = size_of(k); w *= size; h *= size; u = (x - past + W / 2) % W - W / 2 if past or desk.s.__dict__.get("scroll") else x
            if any(abs(u - q) < e + w * .5 for q, e in keep) and y > .9 or abs(u) > 14.5 and h < 2: continue
            lean = BENDS.get(k, 0) * blow * (.07 * math.sin(t * 1.5 + ph + u * .3) + .03 * math.sin(t * 3.7 + ph * 2) - .05 * blow); m = held(upright(u, y, .012 + abs(lean) * w * .5, .05), rz=lean)
            made.append(Item(f"dress:{k}", w=w, h=h, basis=held(m, y=h / 2), uv=(0, 0, 1, 1) if way > 0 else (1, 0, -1, 1), fibre=.4, order=-1.8))
            if fall > .02: made.append(Item(f"dress:{k}:cap", w=w, h=h, basis=held(m, y=h / 2 + (.05 + .022 * h) * fall, z=-.03), uv=(0, 0, 1, 1) if way > 0 else (1, 0, -1, 1), fibre=.25, order=-1.82))
        return made
    if lot: s.extra.append(draw)
    pane = f"lying:{PANES.get(g)}"
    if pane in s.k.aspect and shines(b):
        kind = PANES[g]; spots = {"spot": ((-.2, .4, 9.0, 6.6),), "leaves": ((-5, 1.6, 9, 6), (4.4, -.4, 10, 6.4), (0, 3.6, 9, 5)), "ripples": ((-5, .6, 11, 7.4), (4.4, 1.6, 12, 8))}.get(kind, ((-3.4, .8, 6.2, 4.3), (4.2, 1.2, 6.2, 4.3)))
        def lying(t):
            move = {"leaves": .10, "ripples": .35}.get(kind, 0); return [Item(pane, x=((x - desk.past(t) + 16) % 32 - 16 if desk.s.__dict__.get("scroll") else x) + move * math.sin(t * .9 + i * 2), y=y + move * .5 * math.sin(t * 1.3 + i), z=.012 + .002 * i, w=w * (1 + .04 * move * math.sin(t * 1.7 + i)), h=h, fibre=0, gloss=0, ink=True, shadow=False, order=-4) for i, (x, y, w, h) in enumerate(spots)]
        s.extra.append(lying)
    alive = life(b)
    if alive and f"bit:{alive}" in s.k.aspect : s.extra.append(lambda t: [drifting(alive, t, seed)])


DRIFT = {"mote": (46, .035, -.05, .10), "petal": (15, .15, .34, .75), "drop-leaf": (13, .22, .45, .55), "bubble": (34, .16, -.75, .12), "firefly": (20, .30, .02, .22)}   # how many, how large, how fast they sink and are carried


def drifting(kind, t, seed):
    """Small things in the air round those who stand there, each on a slow way of its own."""
    n, size, sink, blow = DRIFT[kind]; r = np.random.default_rng(seed).random((n, 7)); tau = math.tau; x = np.mod(r[:, 0] * 22 + blow * t * (.6 + r[:, 1]) + .5 * np.sin(t * (.4 + .5 * r[:, 2]) + r[:, 3] * tau), 22) - 11; z = np.mod(r[:, 4] * 7.6 - sink * t * (.6 + .8 * r[:, 1]), 7.6) - .1 + .16 * np.sin(t * (.7 + r[:, 5]) + r[:, 6] * tau); y = -1.7 + 6.2 * r[:, 5]
    k = size * (.6 + .8 * r[:, 6]); a = t * (.5 + 1.4 * r[:, 2]) * (1 if kind in ("petal", "drop-leaf") else 0) + r[:, 3] * tau
    if kind == "firefly": k = k * np.clip(np.sin(t * (.9 + r[:, 2]) + r[:, 3] * tau) * 1.6, .001, 1); z = .3 + z * .45; y = .9 + 4.2 * r[:, 5]
    if kind == "bubble": k = k * np.clip(z * 2, .001, 1)
    c = np.stack([x, y, z], 1); ca, sa = np.cos(a), np.sin(a); f = 1 if kind not in ("petal", "drop-leaf") else .35 + .65 * np.abs(np.cos(a * .8))
    return Item(f"bit:{kind}", mesh=weather.swarm(c, np.stack([ca, ca * 0, sa], 1), np.stack([-sa * f, sa * 0, ca * f], 1), k, k), fibre=0, gloss=0, shadow=False, order=2)
