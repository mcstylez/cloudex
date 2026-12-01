#!/usr/bin/env python3
"""Generates the data-driven clothing (30 tops + bottoms) and face marks
(tattoos, markings, extra facial hair) as small vector drawing programs that
both the Godot and the web renderers interpret.

Clothing canvas: 32 x 16 logical units wrapped around the torso
(x = 16 front centre, x = 8 / 24 the sides, x = 0 / 32 the back; y = 0 top).
Face canvas: 64 x 64 units covering face x -0.8..0.8, y 0.65..-0.95
(eyes ~ (17.6|46.4, 27), nose ~ (32, 36), mouth ~ (32, 51), cheeks ~ (13|51, 38)).
Colour names: main, trim, skin, white, black, dark (main darker), light, trimdark, or #hex."""
import json, math, pathlib

root = pathlib.Path(__file__).resolve().parent.parent
defs = root / "data" / "feature_definitions"

# ------------------------------------------------------------------ helpers
def rect(x, y, w, h, c): return ["rect", x, y, w, h, c]
def poly(p, c): return ["poly", p, c]
def line(p, th, c): return ["line", p, th, c]
def circ(x, y, r, c): return ["circle", x, y, r, c]
def ring(x, y, r, th, c): return ["ring", x, y, r, th, c]
def star(x, y, ro, ri, n, c): return ["star", x, y, ro, ri, n, c]
def heart(x, y, s, c): return ["heart", x, y, s, c]
def ell(x, y, rx, ry, rot, th, c): return ["ellipse", x, y, rx, ry, rot, th, c]

def crew(): return [rect(0, 0, 32, .7, "skin"), ell(16, 0, 2.6, 1.4, 0, 0, "skin"), ell(16, 0, 2.9, 1.7, 0, .5, "dark")]
def vneck(depth=4.6, c="dark"): return [rect(0, 0, 32, .5, "skin"), poly([[12.5, -.5], [19.5, -.5], [16, depth]], "skin"), line([[12.5, -.5], [16, depth], [19.5, -.5]], .6, c)]
def scoop(): return [rect(0, 0, 32, .6, "skin"), ell(16, 0, 4, 2.6, 0, 0, "skin"), ell(16, 0, 4.2, 2.8, 0, .5, "dark")]
def tank(): return [rect(0, 0, 32, 1.2, "skin"), ell(16, 0, 4, 3.2, 0, 0, "skin"), ell(16, 32 - 32, 0, 0, 0, 0, "skin"),
                    poly([[3, -.5], [12.2, -.5], [11, 3.2], [8, 4.5], [5, 3.2]], "skin"), poly([[19.8, -.5], [29, -.5], [27, 3.2], [24, 4.5], [21, 3.2]], "skin")]
def collar(c="trim"): return [poly([[13, -.5], [19, -.5], [16, 3.2]], "skin"), poly([[12, -.3], [16, 3.4], [13.2, 4.2], [10.6, .8]], c), poly([[20, -.3], [16, 3.4], [18.8, 4.2], [21.4, .8]], c)]
def buttons(c="trimdark", ys=(6, 9, 12)): return [circ(16, y, .5, c) for y in ys]
def placket(c="dark"): return [line([[16, 3.5], [16, 15.6]], .3, c)]
def zip_(c="#c8c8c8", y0=1.4): return [line([[16, y0], [16, 16]], .45, c), circ(16, y0 + 1.2, .6, c)]
def hem(c="dark", h=.8): return [rect(0, 16 - h, 32, h, c)]
def open_front(inner="white", w=2.6): return [poly([[16 - w, 0], [16 + w, 0], [16 + w * .7, 16], [16 - w * .7, 16]], inner)]
def lapels(c="dark", depth=8): return [line([[13, 0], [15.4, depth]], .7, c), line([[19, 0], [16.6, depth]], .7, c)]
def tie(c="trim", y1=12): return [poly([[15.4, 1.5], [16.6, 1.5], [16.3, 2.6], [17, y1 - 1], [16, y1], [15, y1 - 1], [15.7, 2.6]], c)]
def bowtie(c="black"): return [poly([[14, .8], [16, 1.6], [18, .8], [18, 2.8], [16, 2], [14, 2.8]], c), circ(16, 1.8, .55, c)]
def pocket(x, y, w, h, c="dark"): return [line([[x, y], [x + w, y], [x + w, y + h], [x, y + h], [x, y]], .35, c)]
def number(n, x=16, y=6.5, s=1.0, c="trim"):
    seg = {"1": [[[.5, 0], [.5, 2]]], "7": [[[0, 0], [1, 0], [.35, 2]]], "0": [[[0, 0], [1, 0], [1, 2], [0, 2], [0, 0]]],
           "2": [[[0, 0], [1, 0], [1, 1], [0, 1], [0, 2], [1, 2]]], "3": [[[0, 0], [1, 0], [1, 2], [0, 2]], [[0, 1], [1, 1]]]}
    out, w = [], len(n) * 1.5 * s
    for i, ch in enumerate(n):
        ox = x - w / 2 + i * 1.5 * s
        for st in seg[ch]:
            out.append(line([[ox + px * s * 1.1, y + py * s * 1.6] for px, py in st], .55 * s, c))
    return out

def top(tid, name, ops, secondary=False, kind="top", bottom=None, shape=None, icon="shirt"):
    t = {"id": tid, "name": name, "ops": ops, "icon": icon}
    if secondary: t["secondary"] = True
    if kind != "top": t["outfit"] = kind  # "dress" -> skirt bottom, "match" -> matching bottom
    if bottom is not None: t["bottom_ops"] = bottom
    return t

B = lambda *ops: [["fill", "main"], *ops]  # base fill helper

TOPS = [
    top("top_plain", "Plain T-Shirt", B(*vneck(), *hem())),
    top("top_striped", "Striped T-Shirt", B(["hstripes", 3, 16, 3, 1.2, "trim"], *crew(), *hem()), True),
    top("top_graphic", "Graphic T-Shirt", B(circ(16, 8.5, 3.6, "trim"), circ(14.8, 7.6, .55, "main"), circ(17.2, 7.6, .55, "main"), line([[14.4, 9.6], [16, 10.6], [17.6, 9.6]], .5, "main"), *crew(), *hem()), True),
    top("top_polo", "Polo Shirt", B(*collar("main"), ["line", [[16, 3.4], [16, 6.5]], .3, "dark"], circ(16, 4.6, .4, "trimdark"), circ(16, 5.9, .4, "trimdark"), circ(12.5, 6, .7, "trim"), *hem()), True),
    top("top_longsleeve", "Long-Sleeved Shirt", B(rect(0, 1.5, 32, 2.2, "trim"), *crew(), *hem()), True),
    top("top_buttonup", "Button-Up Shirt", B(*collar("main"), *placket(), *buttons("dark", (5, 8, 11, 14)), *pocket(11, 5, 3, 2.6)), False),
    top("top_hawaiian", "Hawaiian Shirt", B(["flowers", "trim", "light"], *collar("main"), *placket(), *buttons("dark", (6, 10, 14))), True),
    top("top_football", "Football Shirt", B(rect(15, 0, 2, 16, "trim"), *number("10", 11.2, 6, .9, "trim"), rect(0, 0, 32, 1.1, "trim"), *vneck(3, "trim")), True),
    top("top_basketball", "Basketball Jersey", B(*tank(), *number("23", 16, 5.5, 1.1, "trim"), line([[8, 4], [8, 16]], .6, "trim"), line([[24, 4], [24, 16]], .6, "trim"), *hem("trim", .6)), True),
    top("top_tank", "Tank Top", B(*tank(), *hem())),
    top("top_hoodie", "Hoodie", B(rect(0, 0, 32, 1.6, "dark"), ell(16, -.3, 2.8, 1.6, 0, 0, "skin"), poly([[12, 10], [20, 10], [21, 14], [11, 14]], "dark"), line([[14.5, 1.5], [14.5, 6]], .45, "trim"), line([[17.5, 1.5], [17.5, 6]], .45, "trim"), circ(14.5, 6.2, .45, "trim"), circ(17.5, 6.2, .45, "trim"), *hem("dark", 1.2)), True),
    top("top_ziphoodie", "Zip-Up Hoodie", B(rect(0, 0, 32, 1.6, "dark"), ell(16, -.3, 2.8, 1.6, 0, 0, "skin"), *zip_("#d0d0d0"), *pocket(10.5, 10, 4, 3.5), *pocket(17.5, 10, 4, 3.5), *hem("dark", 1.2))),
    top("top_sweatshirt", "Sweatshirt", B(*crew(), ["vstripes", 0, 32, .8, .3, "dark", 14.6, 16], rect(0, 14.6, 32, 1.4, "dark"), *star(16, 7.5, 2.4, 1, 5, "trim")[:0] or [], ["line", [[13, 6.5], [19, 6.5]], .7, "trim"], ["line", [[13.6, 8.2], [18.4, 8.2]], .7, "trim"]), True),
    top("top_tracksuit", "Tracksuit", B(*zip_("#e0e0e0", .6), rect(9, 0, .8, 16, "trim"), rect(22.2, 0, .8, 16, "trim"), rect(0, 0, 32, 1, "dark"), *hem("dark", 1)), True, "match",
        bottom=[["fill", "main"], rect(7.6, 0, .8, 8, "trim"), rect(23.6, 0, .8, 8, "trim"), rect(0, 0, 32, .7, "dark")]),
    top("top_denim", "Denim Jacket", B(["vstripes", 0, 32, 1.1, .25, "light"], *open_front("trim", 2.4), *crew(), *lapels("dark", 6), *pocket(10.5, 4.5, 3, 2.4, "light"), *pocket(18.5, 4.5, 3, 2.4, "light"), line([[0, 9], [32, 9]], .3, "light"), *buttons("#c8a050", (5, 9)), *hem("dark")), True),
    top("top_leather", "Leather Jacket", B(*open_front("trim", 2.2), *crew(), poly([[13, 0], [11, 5], [13.8, 7]], "light"), poly([[19, 0], [21, 5], [18.2, 7]], "light"), line([[18.4, 6], [17.5, 16]], .4, "#c8c8c8"), *pocket(11, 10, 3.2, .1, "light"), *hem("black")), True),
    top("top_bomber", "Bomber Jacket", B(rect(0, 0, 32, 1.8, "trim"), ["vstripes", 0, 32, .7, .3, "trimdark", 0, 1.8], *zip_("#d8b040", 1), rect(9.5, 6, 2.6, .5, "#d8b040"), rect(0, 14.4, 32, 1.6, "trim"), ["vstripes", 0, 32, .7, .3, "trimdark", 14.4, 16]), True),
    top("top_puffer", "Puffer Jacket", B(["hstripes", 2.5, 16, 2.6, .35, "dark"], rect(0, 0, 32, 2, "dark"), *zip_("#d0d0d0", 1)), False),
    top("top_cardigan", "Cardigan", B(*open_front("trim", 2.6), *vneck(5.5), *buttons("dark", (7, 10, 13)), *pocket(10.5, 10, 3, 3), *pocket(18.5, 10, 3, 3), *hem("dark", 1)), True),
    top("top_knit", "Knitted Jumper", B(["knit", "dark"], rect(0, 5, 32, 2.6, "trim"), ["vstripes", 0, 32, .9, .3, "trimdark", 5, 7.6], *crew(), rect(0, 14.6, 32, 1.4, "dark")), True),
    top("top_school", "School Uniform", B(*open_front("white", 2.8), *collar("white"), *tie("trim", 11), *lapels("dark", 7.5), circ(11.5, 5, .9, "#d8b040"), *pocket(10, 10, 3.4, .1), *buttons("dark", (12,)), *hem("dark")), True),
    top("top_suit", "Business Suit", B(*open_front("white", 2.6), *collar("white"), *tie("trim", 12), *lapels("dark", 9), *pocket(10, 11, 3.2, .1), circ(16, 12.5, .45, "dark"), *hem("dark")), True, "match",
        bottom=[["fill", "main"], line([[16, 1.5], [16, 8]], .35, "dark"), rect(0, 0, 32, .6, "dark")]),
    top("top_tuxedo", "Formal Tuxedo", B(*open_front("white", 2.6), poly([[13, 0], [14.6, 9], [16, 9]], "light"), poly([[19, 0], [17.4, 9], [16, 9]], "light"), *bowtie("black"), *buttons("black", (5, 7.5)), *hem("dark")), False, "match",
        bottom=[["fill", "main"], rect(7.6, 0, .6, 8, "light"), rect(23.8, 0, .6, 8, "light")]),
    top("top_casualdress", "Casual Dress", B(*scoop(), rect(0, 7, 32, .8, "dark")), False, "dress", bottom=[["fill", "main"], rect(0, 7, 32, 1, "dark")]),
    top("top_summerdress", "Summer Dress", B(["flowers", "trim", "white"], *tank()), True, "dress", bottom=[["fill", "main"], ["flowers", "trim", "white"], rect(0, 7.2, 32, .8, "trim")]),
    top("top_gothdress", "Gothic Dress", B(*scoop(), ["line", [[14, 4], [18, 6], [14, 8], [18, 10], [14, 12]], .35, "trim"], ["line", [[18, 4], [14, 6], [18, 8], [14, 10], [18, 12]], .35, "trim"], ell(16, 0, 4.6, 3.2, 0, .9, "trim")), True, "dress",
        bottom=[["fill", "main"], ["vstripes", 0, 32, 2, .4, "dark"], rect(0, 7, 32, 1, "trim")]),
    top("top_maid", "Maid Outfit", B(poly([[12, 4], [20, 4], [21.5, 16], [10.5, 16]], "trim"), line([[12, 4], [10, 0]], .8, "trim"), line([[20, 4], [22, 0]], .8, "trim"), *collar("trim"), bowtie("main")[0]), True, "dress",
        bottom=[["fill", "main"], poly([[10.5, 0], [21.5, 0], [22.5, 6.6], [9.5, 6.6]], "trim"), rect(0, 7, 32, 1, "trim")]),
    top("top_overalls", "Overalls", [["fill", "trim"], *crew(), poly([[11.5, 5], [20.5, 5], [20.5, 16], [11.5, 16]], "main"), line([[12.2, 5], [10.5, 0]], 1.1, "main"), line([[19.8, 5], [21.5, 0]], 1.1, "main"), circ(12.5, 5.8, .5, "#d8b040"), circ(19.5, 5.8, .5, "#d8b040"), *pocket(14, 7, 4, 3, "dark"), rect(0, 12.5, 32, 3.5, "main")], True, "match",
        bottom=[["fill", "main"], line([[16, 1], [16, 8]], .35, "dark"), ["dashes", 0, 32, 7.2, "light"]]),
    top("top_pyjamas", "Pyjamas", B(["dots", 3, .5, "trim"], *collar("trim"), *buttons("trim", (6, 9.5, 13))), True, "match",
        bottom=[["fill", "main"], ["dots", 3, .5, "trim"], rect(0, 7, 32, 1, "trim")]),
    top("top_military", "Military Uniform", B(["camo", "trim", "dark"], *collar("main"), *placket("dark"), *buttons("dark", (6, 9.5, 13)), *pocket(10, 5, 3.4, 3, "dark"), *pocket(18.6, 5, 3.4, 3, "dark"), rect(9.2, 3.5, 1.6, .8, "#d8b040")), True, "match",
        bottom=[["fill", "main"], ["camo", "trim", "dark"], *pocket(9, 2, 3, 3, "dark"), *pocket(20, 2, 3, 3, "dark")]),
]
assert len(TOPS) == 30

clothing = json.loads((defs / "clothing.json").read_text())
clothing["tops"] = {"default": "top_plain", "canvas": [32, 16],
    "note": "Generated by tools/make_content.py. ops = drawing program (see header of that script). outfit: dress = skirt bottom from bottom_ops, match = matching bottom from bottom_ops.",
    "items": TOPS}
(defs / "clothing.json").write_text(json.dumps(clothing, indent=1))

# ------------------------------------------------------------------ face marks (64 x 64 face canvas)
def mirror(*ops): return ["mirror", list(ops)]
EYE_L, EYE_R = (17.6, 27), (46.4, 27)
TATTOOS = [
    {"id": "tattoo_none", "name": "None", "ops": []},
    {"id": "tattoo_tear", "name": "Teardrop", "ops": [poly([[46.4, 33], [47.6, 36], [46.4, 37.4], [45.2, 36]], "main")]},
    {"id": "tattoo_star", "name": "Star", "ops": [star(48, 36, 2.6, 1.1, 5, "main")]},
    {"id": "tattoo_heart", "name": "Heart", "ops": [heart(50, 38, 3.2, "main")]},
    {"id": "tattoo_dots", "name": "Dot Trio", "ops": [circ(43, 33.5, .8, "main"), circ(46.4, 34.2, .8, "main"), circ(49.8, 33.5, .8, "main")]},
    {"id": "tattoo_tribal", "name": "Tribal", "ops": [line([[56, 14], [52, 18], [55, 22], [51, 27], [54, 31]], 1.4, "main"), line([[52, 18], [49, 17]], 1, "main"), line([[55, 22], [58, 24]], 1, "main"), line([[51, 27], [48, 26]], 1, "main")]},
    {"id": "tattoo_cross", "name": "Forehead Cross", "ops": [rect(31, 5, 2, 8, "main"), rect(28.5, 7, 7, 2, "main")]},
    {"id": "tattoo_barcode", "name": "Barcode", "ops": [rect(44 + i * 1.3, 40, .5 + (i % 3) * .3, 5, "main") for i in range(8)]},
    {"id": "tattoo_web", "name": "Spider Web", "ops": [line([[50, 36], [50 + 6 * math.cos(a), 36 + 6 * math.sin(a)]], .5, "main") for a in [i * math.pi / 3 for i in range(6)]] + [ring(50, 36, r, .45, "main") for r in (2, 4)]},
    {"id": "tattoo_flame", "name": "Flames", "ops": [poly([[10, 44], [11, 37], [13, 40], [14, 34], [16, 39], [17, 36], [18, 44]], "main")]},
    {"id": "tattoo_lightning", "name": "Lightning", "ops": [poly([[20, 6], [16, 13], [19, 13], [15, 21], [23, 11], [20, 11], [23, 6]], "main")]},
    {"id": "tattoo_runes", "name": "Runes", "ops": [line([[8, 30], [8, 36], [11, 33]], .8, "main"), line([[12, 30], [14, 36], [16, 30]], .8, "main"), line([[17, 36], [17, 30], [19.5, 33], [17, 33]], .8, "main")]},
]
MARKS = [
    {"id": "mark_none", "name": "None", "ops": []},
    {"id": "mark_scar_eye", "name": "Eye Scar", "ops": [line([[42, 18], [50, 37]], 1.3, "#b0605a"), line([[43.5, 23], [46, 22]], .5, "#b0605a"), line([[45.5, 28], [48, 27]], .5, "#b0605a"), line([[47.3, 33], [49.8, 32]], .5, "#b0605a")]},
    {"id": "mark_scar_cheek", "name": "Cheek Scar", "ops": [line([[8, 38], [20, 44]], 1.2, "#b0605a")]},
    {"id": "mark_stitches", "name": "Stitches", "ops": [line([[20, 52], [44, 52]], .7, "#3a2a2a")] + [line([[22 + i * 3.4, 50], [22 + i * 3.4, 54]], .6, "#3a2a2a") for i in range(7)]},
    {"id": "mark_warpaint", "name": "War Paint", "ops": [mirror(rect(6, 33, 9, 1.8, "main"), rect(7, 37, 8, 1.8, "main"))]},
    {"id": "mark_eyeblack", "name": "Eye Black", "ops": [mirror(rect(11, 33.5, 11, 2.6, "black"))]},
    {"id": "mark_whiskers", "name": "Cat Face", "ops": [ell(32, 38.5, 1.8, 1.2, 0, 0, "#e870a8"), mirror(line([[6, 40], [16, 41.5]], .5, "black"), line([[6, 44], [16, 43]], .5, "black"), line([[7, 47.5], [16, 44.5]], .5, "black"))]},
    {"id": "mark_clown", "name": "Clown", "ops": [circ(32, 38.5, 3, "#e0302a"), mirror(poly([[17.6, 18], [19.2, 24], [17.6, 25], [16, 24]], "#2a50c0"), poly([[17.6, 29], [19.2, 31], [17.6, 37], [16, 31]], "#2a50c0")), ell(32, 51, 9, 3.8, 0, 1.8, "#e0302a")]},
    {"id": "mark_skull", "name": "Skull Paint", "ops": [mirror(ell(17.6, 27, 7, 6.5, 0, 0, "black")), poly([[30, 36], [34, 36], [32, 41]], "black"), line([[24, 51], [40, 51]], .6, "black")] + [line([[25 + i * 2.4, 48.5], [25 + i * 2.4, 53.5]], .5, "black") for i in range(7)]},
    {"id": "mark_plaster", "name": "Plaster", "ops": [poly([[6, 40], [16, 35], [18, 39], [8, 44]], "#e8c8a0"), circ(10, 40.5, .35, "#b09070"), circ(12, 39.5, .35, "#b09070"), circ(14, 38.5, .35, "#b09070")]},
    {"id": "mark_glitter", "name": "Glitter", "ops": [mirror(star(10, 31, 1.6, .5, 4, "main"), star(14, 35, 1.1, .35, 4, "main"), star(8, 36, .9, .3, 4, "main"), star(12, 39, 1.3, .4, 4, "main"))]},
    {"id": "mark_bindi", "name": "Forehead Dot", "ops": [circ(32, 16, 1.6, "main")]},
    {"id": "mark_stripe", "name": "Nose Stripe", "ops": [rect(1, 33, 62, 2.4, "main")]},
]
# wrinkles: drawn in "main", which the renderer sets to a darker shade of the skin
W = "main"
WRINKLES = [
    {"id": "wrinkle_none", "name": "None", "ops": []},
    {"id": "wrinkle_forehead", "name": "Forehead Lines", "ops": [line([[22, 9 + i * 2.6], [27, 8.2 + i * 2.6], [37, 8.2 + i * 2.6], [42, 9 + i * 2.6]], .6, W) for i in range(3)]},
    {"id": "wrinkle_crowsfeet", "name": "Crow's Feet", "ops": [mirror(line([[8.6, 25], [5.6, 23.6]], .5, W), line([[8.6, 27.5], [5.2, 27.5]], .5, W), line([[8.6, 30], [5.6, 31.4]], .5, W))]},
    {"id": "wrinkle_smile", "name": "Smile Lines", "ops": [mirror(line([[24, 39], [21.5, 44], [22, 49], [23.5, 52]], .7, W))]},
    {"id": "wrinkle_bags", "name": "Eye Bags", "ops": [mirror(line([[12, 32.5], [15, 34], [20, 34], [23, 32.5]], .6, W), line([[13.5, 34.6], [17.6, 35.8], [21.5, 34.6]], .45, W))]},
    {"id": "wrinkle_frown", "name": "Frown Lines", "ops": [line([[30.4, 17], [30.8, 21.5]], .6, W), line([[33.6, 17], [33.2, 21.5]], .6, W)]},
    {"id": "wrinkle_cheek", "name": "Cheek Folds", "ops": [mirror(line([[11, 40], [13, 46], [16, 50]], .55, W))]},
    {"id": "wrinkle_dimples", "name": "Dimples", "ops": [mirror(line([[21, 50], [21.6, 52.6]], .7, W))]},
    {"id": "wrinkle_chin", "name": "Chin Crease", "ops": [line([[28, 57.5], [32, 58.6], [36, 57.5]], .6, W)]},
    {"id": "wrinkle_aged", "name": "Well Aged", "ops": [line([[22, 9 + i * 2.6], [27, 8.2 + i * 2.6], [37, 8.2 + i * 2.6], [42, 9 + i * 2.6]], .55, W) for i in range(3)]
        + [mirror(line([[8.6, 25], [5.6, 23.6]], .5, W), line([[8.6, 28], [5.2, 28]], .5, W), line([[24, 39], [21.5, 44], [22, 49], [23.5, 52]], .65, W), line([[12, 32.5], [15, 34], [20, 34], [23, 32.5]], .55, W))]},
]

# masks: full-face layer drawn over everything. Original design (not a copy of
# any meme face): a smug grinning mask with its own eyes and brows.
def grin_ops(ink="main", T=lambda x, y: (x, y), k=1.0):
    """Big crescent grin in mouth-canvas units (40x24): two rows of teeth that
    shade from grey on the left to white on the right, a black gap between the
    rows, heavy lips and a curled right corner. T maps points, k scales widths."""
    P = lambda pts: [list(map(lambda v: round(v, 2), T(x, y))) for x, y in pts]
    X = lambda u: 20 + u * 18.5
    up = lambda u: 9.0 - 5.0 * u * u - 1.6 * u
    gap = lambda u: 12.5 * max(0.0, 1 - u * u) ** 0.75
    lo = lambda u: up(u) + gap(u)
    mid = lambda u: up(u) + gap(u) * 0.47
    band = lambda u: gap(u) * (0.07 + 0.06 * (u + 1))
    us = [-1 + 2 * i / 24 for i in range(25)]
    outline = [(X(u), up(u)) for u in us] + [(X(u), lo(u)) for u in reversed(us)]
    ops = [poly(P(outline), "black")]
    def grey(s):
        v = int(118 + 130 * min(1.0, s / 0.7) ** 1.3)
        return "#%02x%02x%02x" % (v, v, v)
    def row(n, top, bot, off):
        for i in range(n):
            s0, s1 = (i + off) / n, (i + 1 + off) / n
            if s1 > 1.0: s1 = 1.0
            if s0 >= s1: continue
            u0, u1 = -1 + 2 * s0 ** 0.85, -1 + 2 * s1 ** 0.85
            u0, u1 = u0 + 0.025, u1 - 0.025
            m = [u0 + (u1 - u0) * j / 4 for j in range(5)]
            pts = [(X(u), top(u)) for u in m] + [(X(u), bot(u)) for u in reversed(m)]
            ops.append(poly(P(pts), grey((s0 + s1) / 2)))
    row(10, lambda u: up(u) + 0.35, mid, 0.0)
    row(9, lambda u: mid(u) + band(u), lambda u: lo(u) - 0.35, 0.45)
    ops.append(line(P([(X(u), up(u)) for u in us]), 1.5 * k, ink))
    ops.append(line(P([(X(u), lo(u)) for u in us]), 2.0 * k, ink))
    # corners: a curl on the right, a crease on the left
    ops.append(line(P([(X(1), up(1)), (X(1) + 1.2, up(1) - 1.6), (X(1) + 0.6, up(1) - 3.6)]), 1.4 * k, ink))
    ops.append(line(P([(X(-1) - 0.2, up(-1) - 0.2), (X(-1) - 1.4, up(-1) - 2.6)]), 1.1 * k, ink))
    return ops

def troll_mouth_ops():
    return grin_ops("main")

# --- masks: drawn in the 3D shell's UV space (64x64: x across the face,
# y from the forehead (0) to the chin (64)). Eye holes are cut at runtime
# where the character's own eyes are (MaskBuilder.holes_for).
def rrect(x0, y0, x1, y1, rt, rb, n=6):
    pts = []
    for i in range(n + 1):
        a = math.pi + math.pi / 2 * i / n; pts.append([x0 + rt + rt * math.cos(a), y0 + rt + rt * math.sin(a)])
    for i in range(n + 1):
        a = -math.pi / 2 + math.pi / 2 * i / n; pts.append([x1 - rt + rt * math.cos(a), y0 + rt + rt * math.sin(a)])
    for i in range(n + 1):
        a = math.pi / 2 * i / n; pts.append([x1 - rb + rb * math.cos(a), y1 - rb + rb * math.sin(a)])
    for i in range(n + 1):
        a = math.pi / 2 + math.pi / 2 * i / n; pts.append([x0 + rb + rb * math.cos(a), y1 - rb + rb * math.sin(a)])
    return [[round(x, 2), round(y, 2)] for x, y in pts]

def mask_base(ink="#2a2220"):
    o = rrect(1.5, 1.5, 62.5, 62.5, 14, 18)
    return [poly(o, "main"), poly(rrect(5, 3.5, 59, 28, 11, 8), "light"), line(o + [o[0]], 1.4, ink)]

def mask_grin():
    def T(mx, my): return 32 + (mx - 20) * 1.4, 44 + (my - 9) * 1.15
    return mask_base() + grin_ops("black", T, 1.15) + [line([[24, 61], [32, 62], [40, 60.6]], 0.6, "#8a8a8a")]

def mask_goalie():
    ops = mask_base()
    ops += [poly([[22, 2], [27, 2], [24, 14], [19, 14]], "#2a50c0"), poly([[37, 2], [42, 2], [45, 14], [40, 14]], "#2a50c0")]
    ops += [line([[32, 3], [32, 26]], 1.6, "dark")]
    for cx, cy in [(14, 38), (18, 44), (13, 47), (50, 38), (46, 44), (51, 47)]:
        ops.append(circ(cx, cy, 1.5, "#2a2220"))
    for r, ys in [(0, 46), (1, 51), (2, 56)]:
        for k in range(-2 + (r == 2), 3 - (r == 2)):
            ops.append(circ(32 + k * 4.2 + (2.1 if r == 1 else 0), ys, 1.5, "#2a2220"))
    return ops

def mask_fox():
    red, ink = "#d8402a", "#2a2220"
    ops = mask_base(ink)
    ops += [poly([[32, 3], [36, 9], [33.5, 15], [32, 19], [30.5, 15], [28, 9]], red), circ(32, 9, 1.4, "#e6b52c")]
    for sg in (-1, 1):
        ex = 32 + sg * 12
        ops += [line([[ex - sg * 7, 26.5], [ex, 25.5], [ex + sg * 8, 18]], 1.6, red)]
        ops += [line([[32 + sg * 14, 34], [32 + sg * 22, 36], [32 + sg * 27, 40]], 1.2, red),
                line([[32 + sg * 13, 38], [32 + sg * 21, 40.5], [32 + sg * 25, 45]], 1.2, red)]
        for k in range(3):
            ops.append(circ(32 + sg * (9 + k * 3), 44 + k * 0.6, 0.7, ink))
    ops += [ell(32, 37, 3, 2.1, 0, 0, ink), line([[32, 39], [32, 43]], 0.9, ink), line([[25, 42], [28.5, 45], [32, 43], [35.5, 45], [39, 42]], 1.1, ink)]
    return ops
MASKS = [
    {"id": "mask_none", "name": "None", "ops": []},
    {"id": "mask_grin", "name": "Grin Mask", "ops": mask_grin()},
    {"id": "mask_goalie", "name": "Goalie Mask", "ops": mask_goalie()},
    {"id": "mask_fox", "name": "Fox Mask", "ops": mask_fox()},
]

mo = json.loads((defs / "mouths.json").read_text())
for m in mo["items"]:
    if m["id"] == "mouth_troll":
        m.clear(); m.update({"id": "mouth_troll", "name": "Troll Grin", "type": "ops", "ops": troll_mouth_ops()})
(defs / "mouths.json").write_text(json.dumps(mo, indent=1))
acc = json.loads((defs / "accessories.json").read_text())
acc["masks"] = {"default": "mask_none", "canvas": [64, 64], "note": "3D mask shells (MaskBuilder). Ops are in the shell UV space 64x64; eye holes are cut where the eyes are. main = mask colour.", "items": MASKS[:1]}   # masks were removed from the game; only "None" is left
acc["wrinkles"] = {"default": "wrinkle_none", "canvas": [64, 64], "note": "Face canvas like tattoos; drawn in a darker shade of the skin.", "items": WRINKLES}
acc["tattoos"] = {"default": "tattoo_none", "canvas": [64, 64], "note": "Face canvas 64x64 over face x -0.8..0.8, y 0.65..-0.95. Tinted with the chosen colour (main).", "items": TATTOOS}
acc["markings"] = {"default": "mark_none", "canvas": [64, 64], "note": "Like tattoos; some use fixed colours.", "items": MARKS}
# extra facial hair (keeps existing ids)
def have(lst, i): return any(x["id"] == i for x in lst)
mus = acc["mustaches"]["items"]
for m in [
    {"id": "mustache_handlebar", "name": "Handlebar", "pts": [[0.04, 0.2], [0.12, 0.5], [0.3, 0.55], [0.5, 0.42], [0.7, 0.55], [0.88, 0.5], [0.96, 0.2]], "th": [1.2, 2.6, 4.2, 3.4, 4.2, 2.6, 1.2]},
    {"id": "mustache_fumanchu", "name": "Fu Manchu", "pts": [[0.14, 1.0], [0.2, 0.5], [0.5, 0.4], [0.8, 0.5], [0.86, 1.0]], "th": [1.6, 2.6, 2.6, 2.6, 1.6]},
    {"id": "mustache_chevron", "name": "Chevron", "pts": [[0.15, 0.75], [0.5, 0.35], [0.85, 0.75]], "th": [4.0, 6.0, 4.0]},
    {"id": "mustache_wispy", "name": "Wispy", "pts": [[0.22, 0.6], [0.5, 0.5], [0.78, 0.6]], "th": [1.0, 1.8, 1.0], "jag": 1.4},
    {"id": "mustache_imperial", "name": "Imperial", "pts": [[0.02, 0.0], [0.15, 0.45], [0.5, 0.5], [0.85, 0.45], [0.98, 0.0]], "th": [1.0, 3.0, 3.6, 3.0, 1.0]},
]:
    if not have(mus, m["id"]): mus.append(m)
bea = acc["beards"]["items"]
for b in [
    {"id": "beard_viking", "name": "Viking", "kind": "full", "top": 0.32, "bottom": 1.0, "hole": [0.5, 0.36, 0.17, 0.10], "braid": 1},
    {"id": "beard_mutton", "name": "Mutton Chops", "kind": "mutton"},
    {"id": "beard_anchor", "name": "Anchor", "kind": "anchor"},
    {"id": "beard_circle", "name": "Circle", "kind": "circle"},
    {"id": "beard_neck", "name": "Neckbeard", "kind": "neck"},
    {"id": "beard_wizard", "name": "Wizard", "kind": "full", "top": 0.3, "bottom": 1.0, "hole": [0.5, 0.36, 0.16, 0.09], "long": 1},
    {"id": "beard_stubblefull", "name": "Full Stubble", "kind": "stubble", "dense": 1},
    {"id": "beard_gradient", "name": "Gradient", "kind": "gradient"},
    {"id": "beard_xlong", "name": "Extra Long", "kind": "full", "top": 0.3, "bottom": 1.0, "hole": [0.5, 0.36, 0.16, 0.09], "long3d": 1.5},
]:
    if not have(bea, b["id"]): bea.append(b)
(defs / "accessories.json").write_text(json.dumps(acc, indent=1))
pal = json.loads((root / "data" / "palettes" / "palettes.json").read_text())
pal["ink"] = ["#1e2a4a", "#1b1512", "#2a6a32", "#9a2828", "#7a40c0", "#e0302a", "#2a50c0", "#e6b52c", "#f4f4ee", "#e06ab0", "#2a9a9a", "#f28a1c"]
(root / "data" / "palettes" / "palettes.json").write_text(json.dumps(pal, indent=1))
print("tops", len(TOPS), "tattoos", len(TATTOOS), "markings", len(MARKS), "mustaches", len(mus), "beards", len(bea))
