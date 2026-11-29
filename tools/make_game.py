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
    return [box([.5, .16, 1], [.96, .22, 1.96], WOOD), box([.5, .32, 1.02], [.88, .14, 1.86], "#f4f1ea"),
            box([.5, .36, .36], [.62, .1, .3], "#ffffff"), box([.5, .37, 1.3], [.9, .1, 1.3], "#c0392b"),
            box([.5, .38, 1.3], [.9, .02, .12], "#8e2a20"), box([.5, .38, 1.65], [.9, .02, .12], "#8e2a20"),
            box([.5, .45, .04], [.98, .7, .08], WOOD_D), box([.5, .3, 1.97], [.98, .4, .06], WOOD_D)]
def table():
    p = [box([1, .62, .5], [1.9, .08, .9], WOOD_L)]
    for x in (.12, 1.88):
        for z in (.12, .88):
            p.append(box([x, .3, z], [.08, .58, .08], WOOD))
    p += [ell([1.3, .7, .45], [.12, .05, .12], "#e8e4dc"), rod([.6, .66, .5], [.6, .86, .5], .05, "#f2e6c8"), cone([.6, .86, .5], .03, .07, "#ffcc55", 1)]
    return p
def chair():
    p = [box([.5, .4, .5], [.62, .07, .62], WOOD_L), box([.5, .78, .8], [.62, .62, .07], WOOD)]
    for x in (.24, .76):
        for z in (.24, .76):
            p.append(box([x, .2, z], [.06, .4, .06], WOOD))
    p.append(box([.5, .9, .8], [.5, .08, .08], WOOD_D))
    return p
def deer_head():
    br, dk = "#8a5a32", "#5e3b1e"
    p = [ell([.5, 1.75, .07], [.34, .42, .05], WOOD_D), ell([.5, 1.75, .1], [.28, .36, .04], WOOD_L),
         ell([.5, 1.72, .26], [.17, .2, .19], br), ell([.5, 1.62, .45], [.1, .09, .14], br), ell([.5, 1.6, .58], [.05, .045, .03], "#1a1210"),
         ell([.42, 1.78, .38], [.025, .03, .02], "#111111"), ell([.58, 1.78, .38], [.025, .03, .02], "#111111"),
         ell([.33, 1.88, .24], [.08, .04, .03], br), ell([.67, 1.88, .24], [.08, .04, .03], br)]
    for sg in (-1, 1):
        x0 = .5 + sg * .1
        p += [rod([x0, 1.9, .25], [x0 + sg * .2, 2.15, .22], .025, "#e8dcc0"), rod([x0 + sg * .2, 2.15, .22], [x0 + sg * .28, 2.35, .2], .02, "#e8dcc0"),
              rod([x0 + sg * .12, 2.05, .23], [x0 + sg * .05, 2.25, .22], .018, "#e8dcc0"), rod([x0 + sg * .2, 2.15, .22], [x0 + sg * .36, 2.2, .2], .018, "#e8dcc0")]
    return p
def radio():
    return [box([.5, .22, .5], [.7, .44, .6], WOOD_D), box([.5, .58, .5], [.6, .28, .3], "#c8402e"),
            box([.36, .58, .66], [.2, .2, .02], "#3a3030"), ell([.66, .62, .66], [.06, .06, .02], "#f0e0b0"),
            box([.66, .52, .66], [.14, .03, .02], "#f0e0b0"), rod([.75, .72, .45], [.95, 1.1, .45], .012, "#cccccc"),
            box([.5, .74, .5], [.3, .04, .08], "#3a3030")]
def lantern():
    return [box([.5, .03, .5], [.32, .06, .32], "#2b2b2b"), box([.5, .36, .5], [.26, .06, .26], "#2b2b2b"),
            ell([.5, .2, .5], [.1, .13, .1], "#ffd36a", 1), rod([.38, .05, .38], [.38, .36, .38], .015, "#2b2b2b"),
            rod([.62, .05, .38], [.62, .36, .38], .015, "#2b2b2b"), rod([.38, .05, .62], [.38, .36, .62], .015, "#2b2b2b"),
            rod([.62, .05, .62], [.62, .36, .62], .015, "#2b2b2b"), cone([.5, .39, .5], .17, .1, "#2b2b2b"),
            rod([.42, .5, .5], [.58, .5, .5], .015, "#2b2b2b")]
def campfire():
    p = []
    for i in range(10):
        a = math.tau * i / 10
        p.append(ell([1 + math.cos(a) * .62, .08, 1 + math.sin(a) * .62], [.16, .11, .14], ["#8a8a86", "#a4a29c", "#7a7a76"][i % 3]))
    for a in (0, 60, 120):
        r = math.radians(a)
        dx, dz = math.cos(r) * .45, math.sin(r) * .45
        p.append(rod([1 - dx, .1, 1 - dz], [1 + dx, .1, 1 + dz], .07, WOOD_D))
    p += [cone([1, .12, 1], .32, .62, "#ff7a1a", 1), cone([.92, .12, 1.06], .2, .45, "#ffb02e", 1), cone([1.08, .12, .95], .14, .34, "#ffe27a", 1),
          ell([1, .14, 1], [.3, .05, .3], "#3a2214")]
    return p
def log_seat():
    return [rod([.12, .24, .5], [1.88, .24, .5], .24, "#7a4c28"), ell([.1, .24, .5], [.02, .22, .22], "#d8b07a"), ell([1.9, .24, .5], [.02, .22, .22], "#d8b07a"),
            rod([.6, .44, .42], [1.3, .46, .4], .025, "#5e3a1c")]

OBJECTS = {
    "bed": {"name": "Bed", "tab": "items", "size": [1, 2], "where": "both", "parts": bed()},
    "table": {"name": "Table", "tab": "items", "size": [2, 1], "where": "both", "parts": table()},
    "chair": {"name": "Chair", "tab": "items", "size": [1, 1], "where": "both", "parts": chair()},
    "deer_head": {"name": "Deer Head", "tab": "items", "size": [1, 1], "where": "inside", "mount": "wall", "parts": deer_head()},
    "radio": {"name": "Radio", "tab": "items", "size": [1, 1], "where": "both", "parts": radio()},
    "lantern": {"name": "Lantern", "tab": "items", "size": [1, 1], "where": "both", "parts": lantern(), "light": {"y": .25, "color": "#ffc870", "energy": 1.2, "range": 4.5}},
    "campfire": {"name": "Campfire", "tab": "buildings", "size": [2, 2], "where": "outside", "parts": campfire(), "light": {"y": .5, "color": "#ff9a40", "energy": 2.0, "range": 7}},
    "log_seat": {"name": "Log Seat", "tab": "buildings", "size": [2, 1], "where": "both", "parts": log_seat()},
}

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
    p.append(box([w / 2, ridge - .08, d / 2], [.2, .14, d + .52], ROOF_D))
    p += [box([w - .55, ridge + .25, 1.1], [.42, 1.0, .42], "#8a8a86"), box([w - .55, ridge + .78, 1.1], [.5, .08, .5], "#6a6a66")]   # chimney
    # windows (glowing) on the sides and front
    for z in (1.4, 3.4):
        p += [box([-.12, 1.0, z], [.04, .46, .6], "#ffd98a", e=1), box([-.15, 1.0, z], [.05, .52, .06], WOOD_D), box([-.15, 1.0, z], [.05, .06, .66], WOOD_D)]
        p += [box([w + .12, 1.0, z], [.04, .46, .6], "#ffd98a", e=1), box([w + .15, 1.0, z], [.05, .52, .06], WOOD_D), box([w + .15, 1.0, z], [.05, .06, .66], WOOD_D)]
    p += [box([.55, 1.0, d + .12], [.5, .4, .04], "#ffd98a", e=1), box([.55, 1.0, d + .15], [.56, .06, .05], WOOD_D)]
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
    # back window, rug, fireplace corner
    p += [box([3.6, 1.35, .04], [.9, .6, .04], "#9fd8ff", e=1), box([3.6, 1.35, .07], [.96, .06, .05], WOOD_D), box([3.6, 1.35, .07], [.06, .66, .05], WOOD_D)]
    p += [box([2.5, .005, 3.6], [2.2, .01, 1.6], "#7a2e2a"), box([2.5, .008, 3.6], [1.9, .01, 1.3], "#a8453a")]
    p += [box([.45, .7, .5], [.9, 1.4, .7], "#8a8a86"), box([.45, .35, .78], [.5, .45, .2], "#2a1a12"), cone([.45, .14, .8], .14, .28, "#ff8a2a", 1)]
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
        trees.append([x, z, R.randrange(2), round(R.uniform(.85, 1.25), 2)])
inner = len(trees)
for i in range(900):                     # the forest beyond the wall
    x, z = R.uniform(-16, GRID_W + 16), R.uniform(-16, GRID_D + 16)
    if -1.5 < x < GRID_W + 1.5 and -1.5 < z < GRID_D + 1.5:
        continue
    trees.append([round(x, 2), round(z, 2), R.randrange(2), round(R.uniform(.9, 1.5), 2)])

TREE_KINDS = [
    [rod([0, 0, 0], [0, .9, 0], .12, "#6a4424"), cone([0, .6, 0], .75, 1.3, "#2f7a3a"), cone([0, 1.25, 0], .58, 1.1, "#3a8c44"), cone([0, 1.85, 0], .38, .9, "#47a052")],
    [rod([0, 0, 0], [0, 1.2, 0], .14, "#7a5030"), ell([0, 1.7, 0], [.7, .65, .7], "#4a9a3e"), ell([.3, 1.45, .2], [.45, .4, .45], "#58ad48"), ell([-.3, 1.95, -.1], [.42, .4, .42], "#3f8a36")],
]

start = {
    "outside": [
        {"id": "campfire", "x": 23, "z": 37, "rot": 0},
        {"id": "log_seat", "x": 21, "z": 37, "rot": 1},
        {"id": "log_seat", "x": 26, "z": 37, "rot": 1},
        {"id": "lantern", "x": 26, "z": 34, "rot": 0},
    ],
    "inside": [
        {"id": "bed", "x": 1, "z": 0, "rot": 0},
        {"id": "bed", "x": 4, "z": 0, "rot": 0},
        {"id": "deer_head", "x": 2, "z": 0, "rot": 0},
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
    "autosave_defaults": {"enabled": True, "minutes": 5, "on_door": True, "on_build": True},
}
p = root / "data" / "game" / "homestead.json"
p.parent.mkdir(parents=True, exist_ok=True)
p.write_text(json.dumps(out, separators=(",", ":")))
print("wrote", p, len(trees), "trees (", inner, "inside the wall )", p.stat().st_size, "bytes")
