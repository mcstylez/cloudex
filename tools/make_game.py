#!/usr/bin/env python3
"""Generates data/game/homestead.json: the first playable area (a log cabin in
a forest). Shared by the Godot game and the web build so both build exactly
the same models and layout.

Units: everything is in grid tiles (1 tile = "tile" world units). Object parts
are given in the object's own footprint space: x across [0, w], z across
[0, h], y up. Shapes:
  box  {"c":[x,y,z], "s":[sx,sy,sz], "rot":[rx,ry,rz] (degrees, optional)}
  ell  {"c":[x,y,z], "r":[rx,ry,rz]}            ellipsoid
  rod  {"a":[x,y,z], "b":[x,y,z], "r":radius}   cylinder between two points
  cone {"c":[x,y,z], "r":radius, "h":height}    base centre c, points up
Every part has "col" ("#rrggbb"); "e":1 makes it glow (unshaded).
"""
import json, math, pathlib, random

root = pathlib.Path(__file__).resolve().parent.parent
R = random.Random(7)

def box(c, s, col, rot=None, e=0):
    d = {"t": "box", "c": [round(v, 3) for v in c], "s": [round(v, 3) for v in s], "col": col}
    if rot: d["rot"] = rot
    if e: d["e"] = 1
    return d
def ell(c, r, col, e=0):
    d = {"t": "ell", "c": [round(v, 3) for v in c], "r": [round(v, 3) for v in r], "col": col}
    if e: d["e"] = 1
    return d
def rod(a, b, r, col, e=0):
    d = {"t": "rod", "a": [round(v, 3) for v in a], "b": [round(v, 3) for v in b], "r": round(r, 3), "col": col}
    if e: d["e"] = 1
    return d
def cone(c, r, h, col, e=0):
    d = {"t": "cone", "c": [round(v, 3) for v in c], "r": round(r, 3), "h": round(h, 3), "col": col}
    if e: d["e"] = 1
    return d

WOOD, WOOD_D, WOOD_L = "#9a6a3e", "#6e4626", "#c08a54"

# ------------------------------------------------------------ furniture
def bed():
    """Wooden bed: turned posts, panelled head/foot boards, mattress, pillow, patchwork quilt."""
    p = []
    for x in (.07, .93):
        p += [rod([x, 0, .06], [x, .82, .06], .055, WOOD_D), ell([x, .85, .06], [.07, .06, .07], WOOD_L),
              rod([x, 0, 1.94], [x, .52, 1.94], .05, WOOD_D), ell([x, .55, 1.94], [.065, .055, .065], WOOD_L)]
    p += [box([.5, .2, 1], [.86, .12, 1.86], WOOD), box([.5, .62, .06], [.82, .4, .05], WOOD), box([.5, .62, .085], [.6, .26, .02], WOOD_L),
          box([.5, .38, 1.94], [.82, .26, .05], WOOD), box([.5, .38, 1.965], [.6, .14, .02], WOOD_L),
          box([.5, .33, 1.0], [.84, .14, 1.82], "#f4f1ea"),
          ell([.5, .44, .3], [.3, .07, .14], "#ffffff"), ell([.5, .45, .3], [.26, .05, .1], "#f3eee4")]
    # patchwork quilt: 3 x 4 squares, folded edge at the top
    quilt = ["#c0392b", "#e6b52c", "#2a6aa8", "#e8e2d4"]
    for i in range(3):
        for j in range(4):
            p.append(box([.22 + i * .28, .415, .78 + j * .3], [.28, .04, .3], quilt[(i + j) % 4]))
    p += [box([.5, .43, .62], [.88, .05, .1], "#f4f1ea"), box([.065, .33, 1.2], [.02, .16, 1.15], "#c0392b"), box([.935, .33, 1.2], [.02, .16, 1.15], "#c0392b")]
    return p

def table():
    p = [box([1, .63, .5], [1.92, .07, .92], WOOD_L), box([1, .585, .5], [1.78, .06, .78], WOOD)]
    for x in (.14, 1.86):
        for z in (.14, .86):
            p += [rod([x, 0, z], [x, .58, z], .045, WOOD), ell([x, .3, z], [.06, .04, .06], WOOD_D)]
    p += [box([1, .668, .5], [1.0, .005, .92], "#f4ecdc"), box([1, .669, .5], [1.0, .006, .08], "#c0392b"),   # runner
          ell([1.35, .69, .45], [.13, .025, .13], "#e8e4dc"), ell([1.35, .70, .45], [.09, .02, .09], "#d06a3a"),   # plate + food
          rod([.6, .667, .5], [.6, .72, .5], .06, "#8a8a86"), rod([.6, .72, .5], [.6, .88, .5], .03, "#f2e6c8"), cone([.6, .88, .5], .025, .06, "#ffcc55", 1),
          rod([1.6, .667, .62], [1.6, .78, .62], .045, "#9fd8ff"), ell([1.6, .78, .62], [.045, .01, .045], "#c8ecff")]   # candle, glass
    return p

def chair():
    p = [box([.5, .42, .48], [.6, .06, .56], WOOD_L), box([.5, .385, .48], [.54, .03, .5], WOOD)]
    for x in (.24, .76):
        p += [rod([x, 0, .24], [x, .4, .24], .035, WOOD), rod([x, 0, .74], [x, 1.0, .74], .038, WOOD)]
    p += [rod([.24, .14, .24], [.76, .14, .24], .02, WOOD_D), rod([.24, .14, .74], [.76, .14, .74], .02, WOOD_D)]
    for i in range(4):   # spindle back
        x = .32 + i * .12
        p.append(rod([x, .45, .74], [x, .92, .74], .016, WOOD_D))
    p += [box([.5, .96, .74], [.6, .08, .06], WOOD), box([.5, .44, .48], [.46, .03, .42], "#a8453a")]   # top rail, cushion
    return p

def deer_head():
    br, dk, lt = "#8a5a32", "#5e3b1e", "#b07a48"
    p = [ell([.5, 1.75, .06], [.34, .42, .05], WOOD_D), ell([.5, 1.75, .09], [.29, .37, .04], WOOD_L),
         ell([.5, 1.56, .14], [.13, .1, .1], br),                     # neck
         ell([.5, 1.74, .26], [.16, .19, .18], br), ell([.5, 1.66, .3], [.12, .1, .16], lt),
         ell([.5, 1.6, .45], [.09, .085, .14], br), ell([.5, 1.57, .52], [.075, .06, .08], lt),
         ell([.5, 1.59, .6], [.045, .035, .025], "#1a1210"),
         ell([.43, 1.79, .37], [.03, .034, .022], "#111111"), ell([.57, 1.79, .37], [.03, .034, .022], "#111111"),
         ell([.44, 1.8, .385], [.01, .01, .006], "#ffffff"), ell([.58, 1.8, .385], [.01, .01, .006], "#ffffff"),
         ell([.31, 1.86, .23], [.09, .04, .035], br), ell([.69, 1.86, .23], [.09, .04, .035], br),
         ell([.31, 1.86, .245], [.06, .022, .02], "#e8b8a0"), ell([.69, 1.86, .245], [.06, .022, .02], "#e8b8a0")]
    ant = "#efe3c6"
    for sg in (-1, 1):
        x0 = .5 + sg * .09
        a, b = [x0, 1.9, .26], [x0 + sg * .16, 2.12, .23]
        c, d = [x0 + sg * .26, 2.34, .2], [x0 + sg * .3, 2.5, .18]
        p += [rod(a, b, .026, ant), rod(b, c, .021, ant), rod(c, d, .016, ant),
              rod(b, [x0 + sg * .08, 2.3, .24], .016, ant), rod(c, [x0 + sg * .42, 2.36, .2], .015, ant), rod(c, [x0 + sg * .18, 2.48, .21], .013, ant)]
    return p

def radio():
    p = [box([.5, .25, .5], [.72, .5, .62], WOOD_D), box([.5, .5, .5], [.76, .03, .66], WOOD)]   # little side table
    for x in (.18, .82):
        for z in (.22, .78):
            p.append(rod([x, 0, z], [x, .1, z], .03, WOOD_D))
    p += [box([.5, .66, .5], [.58, .3, .3], "#a8382a"), ell([.5, .81, .5], [.29, .05, .15], "#a8382a"),   # rounded cabinet
          box([.37, .66, .655], [.24, .22, .02], "#2e2522")]
    for i in range(5):   # speaker grille
        p.append(box([.37, .58 + i * .04, .667], [.22, .012, .006], "#c9a46a"))
    p += [ell([.64, .7, .66], [.07, .07, .015], "#f2e6c4"), box([.64, .7, .668], [.004, .1, .004], "#c0392b"),
          ell([.58, .58, .665], [.025, .025, .02], "#e8e0c8"), ell([.7, .58, .665], [.025, .025, .02], "#e8e0c8"),
          rod([.72, .84, .42], [.9, 1.18, .4], .01, "#d0d0d0"), ell([.9, 1.18, .4], [.018, .018, .018], "#d0d0d0")]
    return p

def lantern():
    k = "#2b2b2b"
    p = [rod([.5, 0, .5], [.5, .04, .5], .17, k), rod([.5, .04, .5], [.5, .07, .5], .14, "#4a4a48"),
         ell([.5, .22, .5], [.11, .15, .11], "#ffd36a", 1), ell([.5, .22, .5], [.05, .07, .05], "#fff2c0", 1),
         rod([.5, .37, .5], [.5, .41, .5], .15, k), cone([.5, .41, .5], .15, .1, k), rod([.5, .51, .5], [.5, .55, .5], .025, k)]
    for i in range(4):
        a = math.tau * i / 4 + math.pi / 4
        x, z = .5 + math.cos(a) * .13, .5 + math.sin(a) * .13
        p.append(rod([x, .06, z], [x, .38, z], .012, k))
    p += [rod([.4, .55, .5], [.5, .64, .5], .012, k), rod([.5, .64, .5], [.6, .55, .5], .012, k)]   # handle
    return p

def campfire():
    p = [ell([1, .02, 1], [.72, .02, .72], "#5a4a3a")]   # ash bed
    stones = ["#8a8a86", "#a4a29c", "#7a7a76", "#96938c"]
    for i in range(12):
        a = math.tau * i / 12
        p.append(ell([1 + math.cos(a) * .66, .09, 1 + math.sin(a) * .66], [.15, .12, .13], stones[i % 4]))
        p.append(ell([1 + math.cos(a) * .66, .17, 1 + math.sin(a) * .66], [.06, .03, .05], "#c0beb8"))
    for a in (10, 70, 130, 190, 250, 310):   # logs leaning in like a teepee
        r = math.radians(a)
        p.append(rod([1 + math.cos(r) * .48, .05, 1 + math.sin(r) * .48], [1 + math.cos(r) * .08, .42, 1 + math.sin(r) * .08], .055, WOOD_D))
        p.append(ell([1 + math.cos(r) * .5, .05, 1 + math.sin(r) * .5], [.05, .05, .05], "#d8b07a"))
    p += [ell([1, .1, 1], [.26, .07, .26], "#ff5a1a", 1),
          cone([1, .1, 1], .26, .7, "#ff7a1a", 1), cone([.9, .1, 1.07], .17, .5, "#ffb02e", 1), cone([1.1, .1, .94], .13, .42, "#ffb02e", 1),
          cone([1, .12, 1], .1, .36, "#ffe27a", 1)]
    for i in range(3):   # embers
        p.append(ell([.92 + i * .08, .9 + i * .12, 1 + (i - 1) * .05], [.025, .025, .025], "#ffc04a", 1))
    return p

def log_seat():
    p = [rod([.1, .25, .5], [1.9, .25, .5], .24, "#7a4c28")]
    for x in (.09, 1.91):   # cut ends with rings
        p += [ell([x, .25, .5], [.015, .225, .225], "#d8b07a"), ell([x + (.004 if x > 1 else -.004), .25, .5], [.012, .14, .14], "#c49a64"),
              ell([x + (.008 if x > 1 else -.008), .25, .5], [.01, .06, .06], "#a87e4c")]
    for x in (.45, 1.0, 1.5):   # bark ridges and a seat flat
        p.append(rod([x, .03, .5], [x + .12, .47, .5], .03, "#5e3a1c"))
    p += [box([1, .47, .5], [1.6, .03, .26], "#9a6a3e"), rod([.3, .02, .32], [.3, .02, .68], .045, "#5e3a1c"), rod([1.7, .02, .32], [1.7, .02, .68], .045, "#5e3a1c")]
    return p

def fireplace():
    """Stone hearth (2 x 1 tiles), its back against a wall at z=0, opening facing +z."""
    st = ["#8a8a86", "#9a9892", "#7a7874", "#a8a59e"]
    p = [box([1, .06, .62], [1.9, .12, .76], "#6a6864")]   # hearth slab
    for row in range(7):   # stone body with staggered blocks
        y = .2 + row * .2
        off = .14 if row % 2 else 0
        for i in range(5):
            x = .2 + i * .4 + off
            if x > 1.86:
                continue
            if row < 3 and .5 < x < 1.5:   # leave the firebox open
                continue
            p.append(box([x, y, .32], [.38, .18, .5], st[(row * 3 + i) % 4]))
    p += [box([1, .36, .2], [1.0, .5, .26], "#1a120e"),                   # firebox (soot)
          box([1, .72, .55], [1.3, .08, .12], WOOD_D),                    # mantel beam
          box([1, .79, .5], [1.5, .06, .3], WOOD),                        # mantel shelf
          box([1, 1.75, .3], [1.0, .9, .44], "#8a8884"), box([1, 2.2, .3], [1.1, .08, .5], "#6a6864")]   # chimney breast
    for a in (30, 150):   # little log fire
        r = math.radians(a)
        p.append(rod([1 - math.cos(r) * .3, .16, .32 + math.sin(r) * .05], [1 + math.cos(r) * .3, .16, .32 - math.sin(r) * .05], .05, WOOD_D))
    p += [cone([1, .16, .32], .2, .38, "#ff7a1a", 1), cone([.92, .16, .34], .12, .28, "#ffb02e", 1), cone([1.08, .16, .3], .1, .24, "#ffe27a", 1),
          rod([.55, .85, .5], [.55, .98, .5], .04, "#8a5a32"), ell([1.45, .9, .5], [.07, .09, .07], "#5a8ac8")]   # mantel ornaments
    return p

OBJECTS = {
    "bed": {"name": "Bed", "tab": "items", "size": [1, 2], "where": "both", "parts": bed()},
    "table": {"name": "Table", "tab": "items", "size": [2, 1], "where": "both", "parts": table()},
    "chair": {"name": "Chair", "tab": "items", "size": [1, 1], "where": "both", "parts": chair()},
    "deer_head": {"name": "Deer Head", "tab": "items", "size": [1, 1], "where": "inside", "mount": "wall", "parts": deer_head()},
    "radio": {"name": "Radio", "tab": "items", "size": [1, 1], "where": "both", "parts": radio()},
    "lantern": {"name": "Lantern", "tab": "items", "size": [1, 1], "where": "both", "parts": lantern(), "light": {"y": .22, "color": "#ffc870", "energy": 1.2, "range": 4.5}},
    "campfire": {"name": "Campfire", "tab": "buildings", "size": [2, 2], "where": "outside", "parts": campfire(), "light": {"y": .5, "color": "#ff9a40", "energy": 2.0, "range": 7}},
    "log_seat": {"name": "Log Seat", "tab": "buildings", "size": [2, 1], "where": "both", "parts": log_seat()},
    "fireplace": {"name": "Fireplace", "tab": "buildings", "size": [2, 1], "where": "inside", "parts": fireplace(), "light": {"y": .4, "color": "#ff9a40", "energy": 1.6, "range": 5}},
}

# Furniture gets the "toy" finish: every box is bevelled (rounded edges, radius
# "b" in tiles) and the parts are drawn with a soft satin material ("satin").
for _o in OBJECTS.values():
    _o["satin"] = 1
    for _p in _o["parts"]:
        if _p["t"] == "box" and "b" not in _p:
            _p["b"] = round(min(.045, min(_p["s"]) * .32), 3)

# ------------------------------------------------------------ the cabin
CAB_W, CAB_D = 3, 5            # outside footprint (tiles)
LOG, LOG_D, ROOF, ROOF_D = "#8b5a2b", "#6a4220", "#5a3a2a", "#47301f"
def log_wall(a, b, h, r, col_a=LOG, col_b=LOG_D, skip=None):
    """Horizontal logs stacked between a and b (x,z), up to height h."""
    p, n = [], int(h / (r * 1.8))
    for i in range(n):
        y = r + i * r * 1.8
        if skip and skip[0] <= y <= skip[1]:
            continue
        p.append(rod([a[0], y, a[1]], [b[0], y, b[1]], r, col_a if i % 2 == 0 else col_b))
    return p
def cabin_outside():
    w, d, h, r = CAB_W, CAB_D, 1.7, .11
    p = []
    p += log_wall((-.08, 0), (w + .08, 0), h, r)                              # back
    p += log_wall((0, -.08), (0, d + .08), h, r)                              # left
    p += log_wall((w, -.08), (w, d + .08), h, r)                              # right
    # front wall with a door gap in the middle tile
    p += log_wall((-.08, d), (1.05, d), h, r)
    p += log_wall((1.95, d), (w + .08, d), h, r)
    p += log_wall((1.05, d), (1.95, d), h, r, skip=(0, 1.32))                 # above the door
    # gable ends (triangles of shortening logs) and the roof
    n_logs = int(h / (r * 1.8))
    for z in (0, d):
        for i in range(5):
            y = r + (n_logs + i) * r * 1.8      # straight on from the top wall log (no gap)
            inset = (i + 1) * .26
            p.append(rod([inset, y, z], [w - inset, y, z], r, LOG if i % 2 else LOG_D))
    ang = 34
    run = w / 2 + .35
    slope = run / math.cos(math.radians(ang))
    ridge = h + math.tan(math.radians(ang)) * (w / 2) + .12
    for sg in (-1, 1):
        cx = w / 2 + sg * (run / 2 - .17)
        cy = ridge - math.tan(math.radians(ang)) * (run / 2 - .17) - .1   # sits down onto the walls (no gap under the eaves)
        p.append(box([cx, cy, d / 2], [slope, .12, d + .5], ROOF if sg < 0 else ROOF_D, rot=[0, 0, -sg * ang]))
        for k in range(5):   # shingle rows (slightly raised strips)
            u = (k + .5) / 5 - .5
            dx, dy = math.cos(math.radians(ang)) * slope * u, -math.sin(math.radians(ang)) * slope * u
            p.append(box([cx + sg * dx, cy + dy + .07, d / 2], [slope / 5 * .9, .03, d + .5], "#6a4632" if k % 2 else "#523424", rot=[0, 0, -sg * ang]))
    p.append(box([w / 2, ridge - .08, d / 2], [.2, .14, d + .52], ROOF_D))
    p += [box([w - .55, ridge + .25, 1.1], [.42, 1.0, .42], "#8a8a86"), box([w - .55, ridge + .78, 1.1], [.5, .08, .5], "#6a6a66")]   # chimney
    # windows (glowing) on the sides and front
    for z in (1.4, 3.4):
        p += [box([-.12, 1.0, z], [.04, .46, .6], "#ffd98a", e=1), box([-.15, 1.0, z], [.05, .52, .06], WOOD_D), box([-.15, 1.0, z], [.05, .06, .66], WOOD_D)]
        p += [box([w + .12, 1.0, z], [.04, .46, .6], "#ffd98a", e=1), box([w + .15, 1.0, z], [.05, .52, .06], WOOD_D), box([w + .15, 1.0, z], [.05, .06, .66], WOOD_D)]
    p += [box([.55, 1.0, d + .12], [.5, .4, .04], "#ffd98a", e=1), box([.55, 1.0, d + .15], [.56, .06, .05], WOOD_D)]
    # stone foundation
    for i in range(int((w + .3) / .32) + 1):
        for z in (-.12, d + .12):
            p.append(box([-.15 + i * .32, .05, z], [.3, .12, .18], ["#8a8a86", "#9a9892", "#7a7874"][i % 3]))
    for i in range(int((d + .3) / .32) + 1):
        for x in (-.12, w + .12):
            p.append(box([x, .05, -.15 + i * .32], [.18, .12, .3], ["#9a9892", "#7a7874", "#8a8a86"][i % 3]))
    # crossed log ends sticking out at the corners
    for (x, z) in ((0, 0), (w, 0), (0, d), (w, d)):
        for i in range(int(h / (r * 1.8))):
            y = r + i * r * 1.8
            p.append(ell([x + (-.14 if x == 0 else .14), y, z], [.06, r * .95, r * .95], "#c49a64") if i % 2 == 0 else ell([x, y, z + (-.14 if z == 0 else .14)], [r * .95, r * .95, .06], "#c49a64"))
    # shutters and a flower box under the front window
    p += [box([.18, 1.0, d + .14], [.12, .46, .03], "#2f6a3a"), box([.92, 1.0, d + .14], [.12, .46, .03], "#2f6a3a"),
          box([.55, .74, d + .2], [.6, .1, .14], WOOD_D)]
    for i, col in enumerate(["#e04a6a", "#f2c94c", "#e04a6a", "#ffffff", "#e04a6a"]):
        p += [ell([.31 + i * .12, .83, d + .2], [.05, .05, .05], col), ell([.31 + i * .12, .79, d + .22], [.06, .03, .04], "#3a8c44")]
    # woodpile against the right wall
    for row in range(3):
        for i in range(5 - row):
            zz = 1.0 + i * .2 + row * .1
            p.append(rod([w + .2, .1 + row * .17, zz], [w + .62, .1 + row * .17, zz], .085, "#7a4c28" if (i + row) % 2 else "#8a5a32"))
            p.append(ell([w + .63, .1 + row * .17, zz], [.01, .08, .08], "#d8b07a"))
    # a black void behind the doorway: through the open door you see darkness, not the grass
    p.append(box([1.5, .67, d - .2], [.92, 1.34, .36], "#000000", e=1))
    # door frame, porch step and a little sign
    p += [box([1.04, .7, d + .06], [.08, 1.4, .1], WOOD_D), box([1.96, .7, d + .06], [.08, 1.4, .1], WOOD_D), box([1.5, 1.38, d + .06], [1.0, .08, .1], WOOD_D),
          box([1.5, .05, d + .35], [1.3, .1, .5], "#8a8a86")]
    return p
def door(local_w=.9, h=1.3):
    """Door hinged at x=0 (local), closed along +x."""
    return [box([local_w / 2, h / 2, 0], [local_w, h, .07], "#7a4a24"), box([local_w / 2, h * .75, .04], [local_w * .8, .05, .02], "#5a3418"),
            box([local_w / 2, h * .3, .04], [local_w * .8, .05, .02], "#5a3418"), ell([local_w - .12, h * .5, .06], [.04, .04, .04], "#d8b04a")]

IN_W, IN_D = 5, 7              # inside (tiles)
def cabin_inside():
    w, d, h, r = IN_W, IN_D, 2.2, .12
    p = []
    for i in range(int(w / .5)):  # floor planks
        p.append(box([.25 + i * .5, -.03, d / 2], [.49, .06, d], "#b07a48" if i % 2 else "#a06a3c"))
    p += log_wall((-.1, -.05), (w + .1, -.05), h, r)                          # back wall
    p += log_wall((-.05, -.1), (-.05, d + .1), h, r)                          # left
    p += log_wall((w + .05, -.1), (w + .05, d + .1), h, r)                    # right
    # front wall cut away for the camera: two low courses with a doorway in the middle
    p += log_wall((-.1, d + .05), (2.05, d + .05), .5, r)
    p += log_wall((2.95, d + .05), (w + .1, d + .05), .5, r)
    p += [box([2.0, .45, d + .05], [.08, .9, .12], WOOD_D), box([3.0, .45, d + .05], [.08, .9, .12], WOOD_D)]
    # side windows with sills and cross bars (daylight outside)
    for x, sx in ((-.02, .05), (w + .02, -.05)):
        p += [box([x, 1.3, 4.6], [.04, .62, .8], "#a8e0ff", e=1), box([x + sx, 1.3, 4.6], [.05, .66, .06], WOOD_D), box([x + sx, 1.3, 4.6], [.05, .06, .84], WOOD_D),
              box([x + sx * 2, .97, 4.6], [.14, .05, .94], WOOD_L)]
    # oval braided rug: rings of alternating colour
    for i, (rx, rz, col) in enumerate([(1.25, .85, "#7a2e2a"), (1.1, .72, "#c8a050"), (.92, .58, "#a8453a"), (.72, .42, "#2a5a8a"), (.5, .26, "#a8453a")]):
        p.append(ell([2.5, .004 + i * .002, 3.5], [rx, .006, rz], col))
    # corner shelf with jars, and floor-board seams
    p += [box([4.75, 1.45, 3.2], [.4, .05, 1.0], WOOD_L), box([4.82, 1.3, 2.8], [.24, .25, .04], WOOD_D), box([4.82, 1.3, 3.6], [.24, .25, .04], WOOD_D),
          rod([4.72, 1.475, 2.95], [4.72, 1.65, 2.95], .07, "#c8e8f0"), rod([4.72, 1.475, 3.25], [4.72, 1.6, 3.25], .06, "#e8b04a"), rod([4.72, 1.475, 3.5], [4.72, 1.7, 3.5], .05, "#8ac080")]
    for z in (1.4, 2.8, 4.2, 5.6):
        p.append(box([w / 2, .002, z], [w, .004, .02], "#7a5030"))
    return p

# ------------------------------------------------------------ the forest
GRID_W, GRID_D = 50, 70        # outside, inside the stone wall
CAB_X, CAB_Z = 23, 28          # cabin footprint top-left tile
trees = []
def free_spot(x, z):
    if CAB_X - 3 <= x <= CAB_X + CAB_W + 3 and CAB_Z - 2 <= z <= CAB_Z + CAB_D + 12:
        return False
    return True
for i in range(70):                      # inside the wall, away from the cabin
    x, z = R.randrange(1, GRID_W - 1), R.randrange(1, GRID_D - 1)
    if free_spot(x, z) and all(abs(x - t[0]) + abs(z - t[1]) > 2 for t in trees):
        trees.append([x, z, R.randrange(3), round(R.uniform(.85, 1.25), 2)])
inner = len(trees)
for i in range(900):                     # the forest beyond the wall
    x, z = R.uniform(-16, GRID_W + 16), R.uniform(-16, GRID_D + 16)
    if -1.5 < x < GRID_W + 1.5 and -1.5 < z < GRID_D + 1.5:
        continue
    trees.append([round(x, 2), round(z, 2), R.randrange(3), round(R.uniform(.9, 1.5), 2)])

TREE_KINDS = [
    [rod([0, 0, 0], [0, .9, 0], .12, "#6a4424"), cone([0, .45, 0], .82, 1.2, "#2a6e34"), cone([0, .95, 0], .68, 1.1, "#2f7a3a"), cone([0, 1.45, 0], .52, 1.0, "#3a8c44"), cone([0, 1.95, 0], .34, .85, "#47a052")],
    [rod([0, 0, 0], [0, 1.2, 0], .14, "#7a5030"), rod([0, 1.0, 0], [.3, 1.4, .1], .06, "#7a5030"), ell([0, 1.7, 0], [.7, .65, .7], "#4a9a3e"), ell([.35, 1.45, .2], [.45, .4, .45], "#58ad48"),
     ell([-.3, 1.95, -.1], [.42, .4, .42], "#3f8a36"), ell([.1, 2.15, .25], [.32, .3, .32], "#62b852")],
    [rod([0, 0, 0], [0, 2.0, 0], .09, "#f0ece0"), rod([0, .4, 0.091], [0, .48, 0.091], .02, "#2a2a2a"), rod([0, 1.0, -0.091], [0, 1.07, -0.091], .02, "#2a2a2a"),
     rod([0, 1.5, 0.091], [0, 1.56, 0.091], .02, "#2a2a2a"), ell([0, 2.0, 0], [.45, .55, .45], "#9ccc5a"), ell([.2, 1.7, .15], [.32, .35, .32], "#b2d86a"), ell([-.18, 2.3, -.1], [.28, .3, .28], "#88c04e")],
]

start = {
    "outside": [
        {"id": "campfire", "x": 23, "z": 37, "rot": 0},
        {"id": "log_seat", "x": 21, "z": 37, "rot": 1},
        {"id": "log_seat", "x": 26, "z": 37, "rot": 1},
        {"id": "lantern", "x": 26, "z": 34, "rot": 0},
    ],
    "inside": [
        {"id": "bed", "x": 0, "z": 0, "rot": 0},
        {"id": "bed", "x": 4, "z": 0, "rot": 0},
        {"id": "fireplace", "x": 1, "z": 0, "rot": 0},
        {"id": "deer_head", "x": 3, "z": 0, "rot": 0},
        {"id": "table", "x": 2, "z": 3, "rot": 0},
        {"id": "chair", "x": 1, "z": 3, "rot": 1},
        {"id": "chair", "x": 4, "z": 3, "rot": 3},
        {"id": "radio", "x": 4, "z": 5, "rot": 0},
    ],
    "storage": {"house": {}, "settlement": {}},
}

out = {
    "note": "Generated by tools/make_game.py. Units are grid tiles; see the docstring for the part format.",
    "tile": 1.2,
    "character_scale": 0.42,
    "outside": {"w": GRID_W, "d": GRID_D, "cabin": {"x": CAB_X, "z": CAB_Z, "w": CAB_W, "d": CAB_D, "door_x": 1.5}},
    "inside": {"w": IN_W, "d": IN_D, "door_x": 2.5},
    "tabs": [["buildings", "BUILDINGS"], ["food", "FOOD"], ["items", "ITEMS"]],
    "objects": OBJECTS,
    "cabin_outside": cabin_outside(),
    "cabin_inside": cabin_inside(),
    "door": door(),
    "tree_kinds": TREE_KINDS,
    "trees": trees,
    "inner_trees": inner,
    "start": start,
    "autosave_defaults": {"enabled": True, "minutes": 5},
    "wallpapers": [["meadow", "Meadow"], ["aquarium", "Aquarium"], ["dewdrops", "Dewdrops"]],
}
p = root / "data" / "game" / "homestead.json"
p.parent.mkdir(parents=True, exist_ok=True)
p.write_text(json.dumps(out, separators=(",", ":")))
print("wrote", p, len(trees), "trees (", inner, "inside the wall )", p.stat().st_size, "bytes")
