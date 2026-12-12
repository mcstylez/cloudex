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
from valley_biolab import BIOLAB
from fleshheart_cave import CAVE
from ashby_town import ASHBY
from starlit_mall import MALL
from guard_bunker import BUNKER
from quarantine_camp import CAMP
from road_blockade import ROAD_BLOCKADE
from ravensfell_bunker import RAVENSFELL
from cascadia_grove import GROVE
from port_alder import PORT_ALDER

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
def flame(c, r, h, sway=.25):
    """Organic flame: a column of shrinking blobs that leans sideways, coloured
    by height (bright yellow at the base, orange in the middle, deep orange tips),
    with a pale core poking out at the bottom."""
    p = []
    n = 7
    for i in range(n):
        t = i / (n - 1)
        rr = r * (1 - t * .86) ** .85
        x = c[0] + math.sin(t * 3.2 + c[2] * 7) * r * sway * t
        col = "#ffe27a" if t < .3 else "#ffb030" if t < .6 else "#ff7a1a" if t < .85 else "#ff5a10"
        p.append(ell([x, c[1] + r * .7 + t * h, c[2]], [rr, rr * 1.35, rr * .9], col, 1))
    p.append(ell([c[0], c[1] + r * .55, c[2]], [r * .8, r * .5, r * .8], "#fff3c0", 1))   # hot core at the base
    return p

def arc(cx, cy, cz, rx, ry, a0, a1, n, rad, col, plane="xy"):
    pts = []
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        pts.append([cx + math.cos(a) * rx, cy + math.sin(a) * ry, cz] if plane == "xy" else [cx + math.cos(a) * rx, cy, cz + math.sin(a) * ry])
    return [rod(pts[i], pts[i + 1], rad, col) for i in range(n)]

def bed():
    """Chunky cabin bed: log-post frame, arched headboard, puffy mattress and duvet."""
    p = []
    for x in (.08, .92):
        p += [rod([x, 0, .07], [x, .86, .07], .06, WOOD_D), ell([x, .9, .07], [.075, .065, .075], WOOD_L),
              rod([x, 0, 1.93], [x, .56, 1.93], .055, WOOD_D), ell([x, .6, 1.93], [.07, .06, .07], WOOD_L)]
    # side rails and the slatted base
    p += [box([.08, .2, 1], [.07, .12, 1.8], WOOD), box([.92, .2, 1], [.07, .12, 1.8], WOOD), box([.5, .19, 1], [.8, .06, 1.8], WOOD_D)]
    # arched headboard (stacked planks getting shorter) and footboard
    for i, (y, wdt) in enumerate([(.36, .78), (.5, .78), (.64, .76), (.76, .66), (.84, .44)]):
        p.append(box([.5, y, .07], [wdt, .13, .06], WOOD if i % 2 else WOOD_L))
    p += [box([.5, .34, 1.93], [.78, .14, .06], WOOD_L), box([.5, .47, 1.93], [.78, .12, .06], WOOD)]
    # mattress and pillow
    p += [box([.5, .3, 1.0], [.82, .16, 1.78], "#f6f3ec", ), ell([.5, .42, .32], [.3, .08, .15], "#ffffff"), ell([.5, .45, .3], [.22, .045, .1], "#f7f3ea")]
    # duvet: one soft slab draping over the sides, with a patchwork top and a folded hem
    p += [box([.5, .4, 1.22], [.86, .1, 1.34], "#c0392b"), box([.06, .3, 1.22], [.04, .22, 1.3], "#a8302a"), box([.94, .3, 1.22], [.04, .22, 1.3], "#a8302a"),
          box([.5, .3, 1.88], [.86, .22, .04], "#a8302a"), box([.5, .45, .6], [.86, .06, .14], "#f6f3ec")]
    quilt = ["#e6b52c", "#2a6aa8", "#f2ead8", "#c0392b"]
    for i in range(3):
        for j in range(4):
            p.append(box([.22 + i * .28, .456, .74 + j * .3], [.24, .016, .26], quilt[(i + j) % 4]))
    return p

def table():
    p = [box([1, .64, .5], [1.94, .08, .94], WOOD_L), box([1, .575, .5], [1.76, .1, .76], WOOD)]       # top + apron
    for x in (.16, 1.84):
        for z in (.16, .84):
            p += [rod([x, 0, z], [x, .2, z], .05, WOOD), ell([x, .22, z], [.065, .05, .065], WOOD_D), rod([x, .24, z], [x, .53, z], .042, WOOD),
                  ell([x, .45, z], [.055, .035, .055], WOOD_D)]
    p += [box([1, .687, .5], [1.0, .012, .94], "#f4ecdc"), box([1, .693, .5], [1.0, .006, .1], "#c0392b"),                      # runner
          rod([1.38, .687, .46], [1.38, .705, .46], .15, "#ecebe6"), ell([1.38, .72, .46], [.1, .035, .07], "#c98a3e"),          # plate + bread
          rod([.6, .687, .5], [.6, .71, .5], .07, "#8a8a86"), rod([.6, .71, .5], [.6, .86, .5], .03, "#f4ead0")]
    p += flame([.6, .86, .5], .022, .05)
    p += [rod([1.62, .687, .66], [1.62, .79, .66], .045, "#3a6ea8")]  # mug
    p += arc(1.665, .74, .66, .035, .03, -1.3, 1.3, 4, .009, "#3a6ea8")
    return p

def chair():
    p = [box([.5, .43, .5], [.62, .07, .58], WOOD_L), box([.5, .385, .5], [.54, .05, .5], WOOD), ell([.5, .48, .48], [.24, .04, .22], "#b8463c")]
    for x in (.24, .76):
        p += [rod([x, 0, .26], [x, .4, .26], .036, WOOD), rod([x, 0, .76], [x, 1.04, .76], .04, WOOD), ell([x, 1.06, .76], [.05, .04, .05], WOOD_L)]
    p += [rod([.24, .14, .26], [.76, .14, .26], .02, WOOD_D), rod([.24, .14, .76], [.76, .14, .76], .02, WOOD_D),
          rod([.24, .14, .26], [.24, .14, .76], .02, WOOD_D), rod([.76, .14, .26], [.76, .14, .76], .02, WOOD_D)]
    for i, y in enumerate((.62, .82, .98)):   # curved back slats
        p.append(box([.5, y, .77], [.5, .07 if i < 2 else .1, .04], WOOD_L if i % 2 else WOOD))
    return p

def deer_head():
    br, lt, dk = "#8a5a32", "#b88454", "#5e3b1e"
    p = [ell([.5, 1.72, .05], [.32, .4, .05], WOOD_D), ell([.5, 1.72, .08], [.27, .35, .04], WOOD_L), ell([.5, 1.72, .1], [.22, .3, .02], WOOD),   # shield plaque
         ell([.5, 1.52, .16], [.13, .12, .11], br), ell([.5, 1.6, .2], [.14, .13, .13], br),                                                   # neck
         ell([.5, 1.75, .27], [.16, .17, .16], br), ell([.5, 1.66, .34], [.12, .1, .14], lt),                                                  # head, cheeks
         ell([.5, 1.62, .46], [.085, .08, .12], br), ell([.5, 1.59, .53], [.075, .06, .07], lt), ell([.5, 1.6, .6], [.045, .034, .025], "#1c1410"),  # muzzle, nose
         ell([.5, 1.66, .39], [.1, .03, .06], lt)]
    for sg in (-1, 1):
        x = .5 + sg * .085
        p += [ell([x, 1.79, .385], [.032, .036, .022], "#141010"), ell([x - sg * .006, 1.8, .403], [.011, .011, .006], "#ffffff"),            # eyes
              ell([.5 + sg * .2, 1.87, .22], [.09, .04, .035], br), ell([.5 + sg * .2, 1.87, .24], [.06, .022, .018], "#e8b8a0")]           # ears
        # antlers: a curving beam with three tines
        b0, b1, b2, b3 = [.5 + sg * .08, 1.9, .26], [.5 + sg * .17, 2.05, .25], [.5 + sg * .27, 2.22, .22], [.5 + sg * .3, 2.42, .19]
        p += [ell(b0, [.04, .03, .04], "#d8c8a0"), rod(b0, b1, .03, "#efe3c6"), rod(b1, b2, .024, "#efe3c6"), rod(b2, b3, .018, "#efe3c6"), ell(b3, [.018, .018, .018], "#efe3c6"),
              rod(b1, [.5 + sg * .12, 2.24, .27], .017, "#efe3c6"), rod(b2, [.5 + sg * .42, 2.3, .21], .016, "#efe3c6"), rod(b2, [.5 + sg * .2, 2.4, .23], .015, "#efe3c6")]
    return p

def radio():
    p = [box([.5, .27, .5], [.74, .5, .62], WOOD), box([.5, .53, .5], [.8, .04, .68], WOOD_L), box([.5, .3, .815], [.6, .14, .01], WOOD_D),   # little cabinet
         ell([.5, .3, .83], [.04, .03, .02], "#d8b04a")]
    for x in (.16, .84):
        for z in (.22, .78):
            p.append(rod([x, 0, z], [x, .03, z], .04, WOOD_D))
    # radio: box body with a rounded (half-cylinder) top
    p += [box([.5, .67, .5], [.62, .24, .3], "#b8382a"), rod([.19, .79, .5], [.81, .79, .5], .15, "#b8382a"), box([.5, .56, .5], [.66, .03, .34], "#7a2018")]
    p += [box([.36, .7, .656], [.24, .24, .012], "#e8d8b0")]                     # cloth speaker
    for i in range(5):
        p.append(box([.36, .6 + i * .05, .664], [.22, .012, .006], "#9a7a4a"))
    p += [rod([.66, .74, .655], [.66, .74, .67], .07, "#f4ecd0"), box([.66, .74, .672], [.004, .1, .004], "#c0392b"),   # dial
          rod([.6, .61, .65], [.6, .61, .68], .028, "#2a2020"), rod([.72, .61, .65], [.72, .61, .68], .028, "#2a2020"),
          rod([.74, .9, .44], [.93, 1.22, .42], .01, "#d0d0d0"), ell([.93, 1.22, .42], [.02, .02, .02], "#d0d0d0")]
    return p

def lantern():
    k, gl = "#2b2b2b", "#ffd36a"
    p = [rod([.5, 0, .5], [.5, .05, .5], .17, k), rod([.5, .05, .5], [.5, .08, .5], .13, "#4a4a48"),
         ell([.5, .24, .5], [.12, .16, .12], gl, 1), ell([.5, .22, .5], [.045, .07, .045], "#fff6d0", 1),
         rod([.5, .38, .5], [.5, .42, .5], .15, k), cone([.5, .42, .5], .15, .1, k), rod([.5, .51, .5], [.5, .55, .5], .03, k)]
    for i in range(4):   # wire guards bowing around the glass
        a = math.tau * i / 4 + math.pi / 4
        pts = [[.5 + math.cos(a) * r, y, .5 + math.sin(a) * r] for y, r in ((.07, .12), (.16, .15), (.3, .15), (.39, .12))]
        p += [rod(pts[j], pts[j + 1], .011, k) for j in range(3)]
    p += arc(.5, .55, .5, .1, .1, 0, math.pi, 8, .011, k)   # carry handle
    return p

def campfire():
    p = [ell([1, .02, 1], [.7, .025, .7], "#4a3a2e"), ell([1, .035, 1], [.4, .02, .4], "#2a1a12")]   # ash bed and char
    stones = ["#8a8a86", "#a4a29c", "#7a7a76", "#96938c"]
    for i in range(11):
        a = math.tau * i / 11
        r = .66 + .02 * math.sin(i * 3)
        p += [ell([1 + math.cos(a) * r, .1, 1 + math.sin(a) * r], [.17, .13, .15], stones[i % 4]), ell([1 + math.cos(a) * r, .19, 1 + math.sin(a) * r], [.08, .03, .07], "#c4c2bc")]
    for a in (15, 75, 135, 195, 255, 315):
        r = math.radians(a)
        p += [rod([1 + math.cos(r) * .5, .05, 1 + math.sin(r) * .5], [1 + math.cos(r) * .07, .44, 1 + math.sin(r) * .07], .06, WOOD_D),
              ell([1 + math.cos(r) * .52, .05, 1 + math.sin(r) * .52], [.055, .055, .055], "#d8b07a")]
    p += [ell([1, .1, 1], [.3, .08, .3], "#ff5a14", 1)]
    p += flame([1, .06, 1], .17, .62) + flame([.84, .06, 1.08], .1, .38) + flame([1.16, .06, .94], .1, .42) + flame([.98, .06, .82], .09, .32) + flame([1.06, .06, 1.16], .08, .3)
    for i in range(4):
        p.append(ell([.94 + i * .05, .95 + i * .13, 1 + (i % 2 - .5) * .08], [.022, .022, .022], "#ffc04a", 1))
    return p

def log_seat():
    p = [rod([.1, .26, .5], [1.9, .26, .5], .25, "#7a4c28"), box([1, .5, .5], [1.66, .04, .3], "#a8784a")]
    for x, sg in ((.09, -1), (1.91, 1)):
        p += [ell([x, .26, .5], [.016, .235, .235], "#d8b07a"), ell([x + sg * .005, .26, .5], [.012, .15, .15], "#c49a64"), ell([x + sg * .01, .26, .5], [.01, .06, .06], "#a87e4c")]
    for x, z in ((.4, .27), (.9, .73), (1.45, .28)):   # bark knots
        p.append(ell([x, .3, z], [.05, .05, .03], "#5e3a1c"))
    p += [rod([.3, 0, .3], [.3, .06, .3], .05, "#5e3a1c"), rod([.3, 0, .7], [.3, .06, .7], .05, "#5e3a1c"), rod([1.7, 0, .3], [1.7, .06, .3], .05, "#5e3a1c"), rod([1.7, 0, .7], [1.7, .06, .7], .05, "#5e3a1c")]
    return p

def fireplace():
    """Stone hearth (2 x 1 tiles), back against a wall at z=0, opening facing +z."""
    st = ["#8e8c86", "#a09d96", "#7c7a75", "#b0ada6"]
    p = [box([1, .05, .62], [1.96, .1, .76], "#706e6a"), box([1, .11, .62], [1.8, .03, .64], "#7c7a76")]   # hearth
    # two stone piers either side of the firebox, then a lintel and the breast above
    for side in (0, 1):
        x0 = .08 if side == 0 else 1.46
        for row in range(4):
            off = .07 if row % 2 else 0
            for i in range(2):
                p.append(box([x0 + .12 + i * .24 + off * (1 if side == 0 else -1), .22 + row * .17, .38], [.22, .15, .44], st[(row + i + side) % 4]))
    p += [box([1, .4, .12], [.92, .6, .08], "#1a120e"), box([.57, .4, .3], [.06, .6, .36], "#241812"), box([1.43, .4, .3], [.06, .6, .36], "#241812"),
          box([1, .125, .32], [.86, .02, .36], "#3a241a")]           # firebox (soot) and grate
    for i in range(5):   # stone arch / lintel over the opening
        p.append(box([.6 + i * .2, .9, .4], [.18, .16, .46], st[i % 4]))
    p += [box([1, 1.02, .58], [1.5, .08, .26], WOOD), box([1, .97, .64], [1.38, .05, .08], WOOD_D)]          # mantel
    for row in range(4):   # chimney breast up the wall
        for i in range(3):
            p.append(box([.66 + i * .34 + (.17 if row % 2 else 0) - (.17 if row % 2 and i == 2 else 0), 1.18 + row * .17, .24], [.32, .15, .36], st[(row * 2 + i) % 4]))
    for a in (25, 155):
        r = math.radians(a)
        p.append(rod([1 - math.cos(r) * .3, .17, .3 + math.sin(r) * .05], [1 + math.cos(r) * .3, .17, .3 - math.sin(r) * .05], .055, WOOD_D))
    p += [ell([1, .16, .32], [.22, .04, .1], "#ff5a14", 1)] + flame([1, .15, .34], .09, .34) + flame([.86, .15, .35], .06, .22) + flame([1.13, .15, .33], .06, .24)
    p += [rod([.5, 1.06, .58], [.5, 1.18, .58], .04, "#8a5a32"), ell([1.5, 1.12, .58], [.06, .08, .06], "#4a7ac0"), box([1, 1.12, .62], [.22, .14, .04], "#e8dcc0")]
    return p

def tv():
    """2 x 1 flatscreen on a low media unit. The picture itself is drawn by the
    game (def.screen: centre x/y/z, width, height in tiles) and animated."""
    BLK, BLK_L = "#16171b", "#2a2c32"
    p = [box([1, .2, .5], [1.86, .34, .62], WOOD), box([1, .385, .5], [1.92, .04, .68], WOOD_L)]          # media unit
    for x in (.48, 1.52):
        p += [box([x, .2, .815], [.8, .24, .01], WOOD_D), ell([x + (.3 if x < 1 else -.3), .2, .825], [.03, .03, .015], "#d8b04a")]
    for x in (.12, 1.88):
        for z in (.24, .76):
            p.append(rod([x, 0, z], [x, .03, z], .04, WOOD_D))
    p += [box([1, .42, .46], [.5, .03, .26], BLK), box([1, .52, .44], [.1, .2, .06], BLK)]              # stand + neck
    p += [box([1, 1.0, .47], [1.72, .98, .06], BLK), box([1, 1.0, .43], [1.5, .8, .05], BLK_L)]           # bezel + back
    p += [ell([1.78, .56, .505], [.015, .015, .01], "#3ad04a", 1)]                                          # power light
    return p

OBJECTS = {
    # "tall": it stands up to the height of things hung on the wall, so it can't go under them either
    "tv": {"name": "Flatscreen TV", "tab": "items", "size": [2, 1], "where": "both", "parts": tv(), "tall": 1,
           "screen": {"x": 1, "y": 1.0, "z": .503, "w": 1.62, "h": .88}},
    "bed": {"name": "Bed", "tab": "items", "size": [1, 2], "where": "both", "parts": bed()},
    "table": {"name": "Table", "tab": "items", "size": [2, 1], "where": "both", "parts": table()},
    "chair": {"name": "Chair", "tab": "items", "size": [1, 1], "where": "both", "parts": chair()},
    "deer_head": {"name": "Deer Head", "tab": "items", "size": [1, 1], "where": "inside", "mount": "wall", "model": "deer_trophy", "parts": deer_head()},
    "radio": {"name": "Radio", "tab": "items", "size": [1, 1], "where": "both", "parts": radio()},
    "lantern": {"name": "Lantern", "tab": "items", "size": [1, 1], "where": "both", "parts": lantern(), "light": {"y": .22, "color": "#ffc870", "energy": 1.2, "range": 4.5}},
    "campfire": {"name": "Campfire", "tab": "buildings", "size": [2, 2], "where": "outside", "parts": campfire(), "light": {"y": .5, "color": "#ff9a40", "energy": 2.0, "range": 7}},
    "log_seat": {"name": "Log Seat", "tab": "buildings", "size": [2, 1], "where": "both", "parts": log_seat()},
    "fireplace": {"name": "Fireplace", "tab": "buildings", "size": [2, 1], "where": "inside", "parts": fireplace(), "light": {"y": .4, "color": "#ff9a40", "energy": 1.6, "range": 5}},
}

# The rug is a floor item: you can walk over it and put furniture on top of it
# souvenirs from Ashby: placed outside like any furniture (Blender models; the statue's figure is a character on its plinth)
OBJECTS["bowling_pin"] = {"name": "Giant bowling pin", "tab": "items", "size": [1, 1], "where": "outside", "centered": True, "parts": []}
OBJECTS["jesus_statue"] = {"name": "Statue of Jesus", "tab": "items", "size": [1, 1], "where": "outside", "statue": True, "centered": True, "model": "statue_plinth", "parts": []}
# the Radion, from the Starlit Dreams mall: a 1980s set with the radiation sign on its front and two valves glowing green
OBJECTS["radion"] = {"name": "Radion", "tab": "items", "size": [1, 1], "where": "both", "centered": True, "parts": [],
                     "light": {"y": .5, "color": "#7dff7a", "energy": .9, "range": 3.5}}
# from the National Guard bunker: Old Glory (unique, it hung in the briefing room), the Guard's own flag (the reward for
# helping them) and the radar they came for (handed straight over, it never reaches home)
# wall banners: the model is the rod; the game paints the flag on (BANNERS in web/template.html)
OBJECTS["us_flag"] = {"name": "Old Glory", "tab": "items", "size": [1, 1], "where": "inside", "mount": "wall", "unique": True, "model": "us_flag", "parts": []}
OBJECTS["guard_flag"] = {"name": "National Guard flag", "tab": "items", "size": [1, 1], "where": "inside", "mount": "wall", "model": "guard_flag", "parts": []}
OBJECTS["radar"] = {"name": "Military radar", "tab": "items", "size": [2, 2], "where": "outside", "centered": True, "model": "radar", "parts": [], "quest": True}
OBJECTS["rug"] = {"name": "Rug", "tab": "items", "size": [3, 2], "where": "both", "floor": 1, "parts": []}
# Seats (object footprint tiles, unrotated): where you sit, the seat height and the
# way you face (radians, 0 = +z). "jump" hops up onto it; "sit" sits down normally.
def lamppost():
    p = [box([.5, .04, .5], [.36, .08, .36], "#3a3a40"), rod([.5, .06, .5], [.5, 2.0, .5], .045, "#2e3036"), rod([.5, 1.9, .5], [.72, 2.02, .5], .03, "#2e3036"),
         box([.72, 2.0, .5], [.2, .04, .2], "#2e3036"), box([.72, 1.86, .5], [.16, .22, .16], "#ffe7a0", e=1), box([.72, 1.74, .5], [.2, .03, .2], "#2e3036"),
         cone([.72, 2.02, .5], .14, .1, "#2e3036")]
    return p
def park_bench():
    p = []
    for x in (.18, 1.82):
        p += [box([x, .2, .5], [.06, .4, .5], "#2e3036"), box([x, .55, .78], [.06, .5, .06], "#2e3036"), box([x, .42, .5], [.08, .04, .58], "#2e3036")]
    for i, z in enumerate((.32, .44, .56, .68)):
        p.append(box([1, .43, z], [1.84, .035, .09], "#b8783a" if i % 2 else "#a86a30"))
    for i, y in enumerate((.6, .72)):
        p.append(box([1, y, .8], [1.84, .09, .03], "#b8783a" if i % 2 else "#a86a30"))
    return p
def planter():
    p = [box([.5, .16, .5], [.8, .32, .8], "#8a5a32"), box([.5, .33, .5], [.86, .04, .86], "#6e4626"), box([.5, .33, .5], [.7, .02, .7], "#4a2e1a")]
    for i, (x, z, c) in enumerate([(.3, .3, "#e04a6a"), (.6, .35, "#f2c94c"), (.4, .62, "#ffffff"), (.7, .66, "#9a6ae0"), (.5, .48, "#e04a6a")]):
        p += [rod([x, .34, z], [x, .5, z], .012, "#3a8c44"), ell([x, .52, z], [.06, .045, .06], c), ell([x, .52, z], [.025, .03, .025], "#f2d02c")]
    return p
def scarecrow():
    p = [rod([.5, 0, .5], [.5, 1.6, .5], .035, "#8a5a32"), rod([.1, 1.2, .5], [.9, 1.2, .5], .03, "#8a5a32"), box([.5, 1.05, .5], [.36, .45, .2], "#5a7ab0"),
         ell([.5, 1.45, .5], [.15, .15, .14], "#e8c88a"), cone([.5, 1.55, .5], .26, .06, "#c8a050"), cone([.5, 1.58, .5], .12, .2, "#c8a050")]
    for x in (.12, .88):
        p.append(ell([x, 1.2, .5], [.07, .05, .05], "#e8c88a"))
    p += [ell([.45, 1.47, .63], [.02, .02, .01], "#2a2a2a"), ell([.55, 1.47, .63], [.02, .02, .01], "#2a2a2a")]
    return p
def signpost():
    return [rod([.5, 0, .5], [.5, 1.3, .5], .04, "#8a5a32"), box([.62, 1.15, .5], [.5, .16, .04], "#c8945a", rot=[0, 0, -4]), box([.38, .9, .5], [.46, .15, .04], "#b8844a", rot=[0, 0, 5]),
            cone([.88, 1.07, .5], .08, .16, "#c8945a")]
def crafting_table():
    p = [box([1, .5, .5], [1.9, .08, .9], "#b07a48"), box([1, .54, .5], [1.94, .02, .94], "#c08a54")]
    for x, z in ((.12, .12), (1.88, .12), (.12, .88), (1.88, .88)):
        p.append(box([x, .25, z], [.1, .5, .1], "#7a4a24"))
    p += [box([1, .15, .5], [1.7, .04, .7], "#8a5a32"), box([.5, .62, .4], [.4, .1, .25], "#8a8a90"), box([.5, .58, .4], [.12, .06, .3], "#5a5a60"),
          rod([1.3, .56, .3], [1.6, .58, .55], .02, "#a87040"), box([1.62, .6, .58], [.08, .06, .16], "#5a6068"), box([1.2, .56, .7], [.5, .02, .25], "#f0ead8"),
          rod([1.0, .57, .72], [1.15, .57, .66], .01, "#2a2a2a"), box([.3, .8, .9], [.5, .5, .04], "#a87040")]
    return p
def mining_pit():
    """A square pit with a timber collar, a ladder going down, a little headframe with a bucket on a rope, and a heap of spoil. 3 x 3."""
    p = [box([1.5, .012, 1.5], [2.2, .02, 2.2], "#2a1e16"), box([1.5, .016, 1.5], [1.7, .02, 1.7], "#120c08")]
    for c, s in (([1.5, .07, .34], [2.5, .14, .2]), ([1.5, .07, 2.66], [2.5, .14, .2]), ([.34, .07, 1.5], [.2, .14, 2.5]), ([2.66, .07, 1.5], [.2, .14, 2.5])):
        p.append(box(c, s, "#8a5a32"))
    p += [rod([.55, .0, .55], [1.5, 1.6, 1.5], .05, "#7a4a24"), rod([2.45, .0, .55], [1.5, 1.6, 1.5], .05, "#7a4a24"), rod([1.5, .0, 2.45], [1.5, 1.6, 1.5], .05, "#7a4a24"),
          rod([1.5, 1.6, 1.5], [1.5, .55, 1.5], .012, "#d8c8a0"), rod([1.5, .55, 1.5], [1.5, .42, 1.5], .11, "#6a6a70"), ell([1.5, 1.62, 1.5], [.1, .06, .1], "#5a5a60"),
          rod([.6, .0, 1.2], [.6, .5, 1.2], .025, "#a87040"), rod([.6, .0, 1.55], [.6, .5, 1.55], .025, "#a87040")]
    for k in range(4):
        p.append(rod([.6, .1 + k * .12, 1.2], [.6, .1 + k * .12, 1.55], .015, "#c08a54"))
    for x, z, r, col in ((2.75, 2.7, .26, "#8e8a82"), (2.55, 2.85, .18, "#a8a49c"), (2.85, 2.45, .16, "#7e7a74"), (2.7, 2.9, .08, "#b8c2cc")):
        p.append(ell([x, r * .5, z], [r, r * .55, r], col))
    return p
def farm_plot():
    return [box([.5, .03, .5], [.96, .06, .96], "#6e4a2c"), box([.5, .075, .28], [.86, .05, .16], "#5e3e24"), box([.5, .075, .72], [.86, .05, .16], "#5e3e24")]
# misc buildings: made by you with a quick minigame (no builders), then placed like furniture
OBJECTS["lamppost"] = {"cp": 4, "name": "Lamppost", "tab": "misc", "size": [1, 1], "where": "outside", "light": True, "parts": lamppost(), "craft": {"cost": {"timber": 8}, "research": "lighting"}}
OBJECTS["park_bench"] = {"cp": 6, "name": "Park bench", "tab": "misc", "size": [2, 1], "where": "outside", "parts": park_bench(), "craft": {"cost": {"timber": 12}, "research": "rudimentary"},
                         "seats": [{"x": .6, "z": .5, "y": .43, "dir": 3.14159, "kind": "sit"}, {"x": 1.4, "z": .5, "y": .43, "dir": 3.14159, "kind": "sit"}]}
OBJECTS["planter"] = {"cp": 3, "name": "Flower planter", "tab": "misc", "size": [1, 1], "where": "outside", "parts": planter(), "craft": {"cost": {"timber": 6}, "research": "rudimentary"}}
OBJECTS["scarecrow"] = {"cp": 5, "name": "Scarecrow", "tab": "misc", "size": [1, 1], "where": "outside", "parts": scarecrow(), "craft": {"cost": {"timber": 10}, "research": "woodworking"}}
OBJECTS["signpost"] = {"cp": 2, "name": "Signpost", "tab": "misc", "size": [1, 1], "where": "outside", "parts": signpost(), "craft": {"cost": {"timber": 4}, "research": "rudimentary"}}

OBJECTS["log_seat"]["seats"] = [{"x": .6, "z": .5, "y": .5, "dir": 0, "kind": "jump"}, {"x": 1.4, "z": .5, "y": .5, "dir": 0, "kind": "jump"}]
OBJECTS["chair"]["seats"] = [{"x": .5, "z": .48, "y": .46, "dir": 3.14159, "kind": "sit"}]

# ---- furniture for homes: Blender models named after the id (tools/blender/build_models.py).
# "buy": the merchant's price in gold; "craft": made from timber with the hammering minigame, from the Furniture tab inside a home
FURNITURE = {
    "piano": {"name": "Upright piano", "size": [2, 1], "buy": 7, "tall": 1},
    "ottoman": {"name": "Velvet ottoman", "size": [1, 1], "buy": 3, "seats": [{"x": .5, "z": .5, "y": .46, "dir": 0, "kind": "sit"}]},
    "writing_desk": {"name": "Writing desk", "size": [2, 1], "cp": 5, "craft": {"cost": {"timber": 18}, "research": "woodworking"}},
    "nightstand": {"name": "Bedside lamp table", "size": [1, 1], "cp": 3, "craft": {"cost": {"timber": 10}, "research": "rudimentary"},
                   "light": {"y": .96, "color": "#ffcd83", "energy": .7, "range": 3}},
    "sofa": {"name": "Sofa", "size": [2, 1], "buy": 6, "seats": [{"x": .6, "z": .56, "y": .46, "dir": 0, "kind": "sit"}, {"x": 1.4, "z": .56, "y": .46, "dir": 0, "kind": "sit"}]},
    "armchair": {"name": "Armchair", "size": [1, 1], "buy": 4, "seats": [{"x": .5, "z": .56, "y": .46, "dir": 0, "kind": "sit"}]},
    "house_plant": {"name": "House plant", "size": [1, 1], "buy": 2, "tall": 1},
    "floor_lamp": {"name": "Floor lamp", "size": [1, 1], "buy": 3, "tall": 1, "light": {"y": 1.55, "color": "#ffe7a0", "energy": 1.2, "range": 5}},
    "grandfather_clock": {"name": "Grandfather clock", "size": [1, 1], "buy": 6, "tall": 1},
    "painting": {"name": "Landscape painting", "size": [1, 1], "buy": 3, "mount": "wall"},
    "aquarium": {"name": "Fish tank", "size": [2, 1], "buy": 8, "light": {"y": 1.0, "color": "#7fdcff", "energy": .6, "range": 3}},
    "coffee_table": {"name": "Coffee table", "size": [1, 1], "cp": 3, "craft": {"cost": {"timber": 8}, "research": "rudimentary"}},
    "dresser": {"name": "Chest of drawers", "size": [1, 1], "cp": 4, "craft": {"cost": {"timber": 12}, "research": "rudimentary"}},
    "bookshelf": {"name": "Bookcase", "size": [1, 1], "cp": 4, "tall": 1, "craft": {"cost": {"timber": 15}, "research": "woodworking"}},
    "wardrobe": {"name": "Wardrobe", "size": [2, 1], "cp": 5, "tall": 1, "craft": {"cost": {"timber": 20}, "research": "woodworking"}},
}
for _id, _f in FURNITURE.items():
    OBJECTS[_id] = {"tab": "items", "where": "inside", "furniture": True, "parts": [], **{k: v for k, v in _f.items() if k != "buy"}}

# Particle fires (game space: x across, y up, z depth): position, spread radius, flame height, particle count
OBJECTS["campfire"]["fire"] = {"x": 1, "y": .12, "z": 1, "r": .22, "h": .85, "n": 70}
OBJECTS["fireplace"]["fire"] = {"x": 1, "y": .16, "z": .34, "r": .16, "h": .5, "n": 45}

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
def frange(a, b, step):
    out, x = [], a
    while x < b:
        out.append(x); x += step
    return out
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
    # dark timber core behind the logs and a floor, so the gaps between logs never show grass
    p += [box([w / 2, h / 2, .02], [w, h, .1], "#3a2414"), box([w / 2, h / 2, d - .02], [w, h, .1], "#3a2414"),
          box([.02, h / 2, d / 2], [.1, h, d], "#3a2414"), box([w - .02, h / 2, d / 2], [.1, h, d], "#3a2414"), box([w / 2, .03, d / 2], [w, .06, d], "#2a1a10")]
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
            p.append(box([cx + sg * dx, cy + dy + .07, d / 2], [slope / 5 * 1.06, .03, d + .5], "#6a4632" if k % 2 else "#5e3e2c", rot=[0, 0, -sg * ang]))
    p.append(box([w / 2, ridge - .08, d / 2], [.2, .14, d + .52], ROOF_D))
    # attic fill: dark blocks under the roof so nothing shows through the gable ends
    for i in range(6):
        y = h + .1 + i * .16
        half = (ridge - .32 - (y + .085)) / math.tan(math.radians(ang))   # stays under the roof boards
        if half < .08:
            break
        p.append(box([w / 2, y, d / 2], [half * 2, .17, d - .02], "#2a1a10"))
    # chimney: stone stack rising from inside the walls up through the roof
    cxh, czh = w - .6, 1.1
    top = ridge + .7
    for i, y in enumerate(frange(h - .1, top - .05, .17)):
        p.append(box([cxh + (.015 if i % 2 else -.015), y + .085, czh], [.46, .16, .46], ["#8e8c86", "#a09d96", "#7c7a75"][i % 3]))
    p += [box([cxh, top + .04, czh], [.56, .08, .56], "#6a6864"), box([cxh, top + .02, czh], [.3, .1, .3], "#1a1410")]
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
    """Plank door hinged at x=0 (local), closed along +x. Detailed on both faces."""
    p = [box([local_w / 2, h / 2, 0], [local_w, h, .08], "#7a4a24")]
    for side in (1, -1):
        z = side * .045
        for i in range(5):   # vertical planks with grooves
            p.append(box([.09 + i * .18, h / 2, z], [.165, h - .04, .012], "#8a5630" if i % 2 else "#7e4c28"))
        p += [box([local_w / 2, h * .82, z + side * .01], [local_w * .9, .09, .015], "#5e3a1c"), box([local_w / 2, h * .18, z + side * .01], [local_w * .9, .09, .015], "#5e3a1c"),
              box([local_w / 2, h / 2, z + side * .012], [.08, h * .78, .012], "#5e3a1c", rot=[0, 0, -32]),
              box([.12, h * .82, z + side * .02], [.2, .05, .01], "#2b2b2b"), box([.12, h * .18, z + side * .02], [.2, .05, .01], "#2b2b2b"),
              ell([local_w - .13, h * .48, z + side * .03], [.035, .035, .03], "#d8b04a"), box([local_w - .13, h * .48, z + side * .015], [.06, .16, .01], "#2b2b2b")]
    return p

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
    # side windows on the inner wall face: frame, cross bars, sill and curtains
    for x, sx in ((.08, 1), (w - .08, -1)):
        p += [box([x, 1.3, 4.6], [.03, .6, .78], "#a8e0ff", e=1)]
        for dz in (-.41, .41):
            p.append(box([x + sx * .03, 1.3, 4.6 + dz], [.06, .7, .06], WOOD_L))
        p += [box([x + sx * .03, 1.63, 4.6], [.06, .06, .88], WOOD_L), box([x + sx * .03, .97, 4.6], [.06, .06, .88], WOOD_L),
              box([x + sx * .04, 1.3, 4.6], [.03, .6, .03], WOOD_L), box([x + sx * .04, 1.3, 4.6], [.03, .03, .78], WOOD_L),
              box([x + sx * .08, .93, 4.6], [.14, .04, .96], WOOD), rod([x + sx * .1, 1.72, 4.0], [x + sx * .1, 1.72, 5.2], .015, WOOD_D)]
        for dz in (-.5, .5):   # gathered curtains
            for k in range(3):
                p.append(ell([x + sx * .12, 1.32, 4.6 + dz + (k - 1) * .05 * (1 if dz > 0 else -1)], [.035, .42, .06], "#c0392b" if k != 1 else "#a8302a"))
    # oval braided rug: rings of alternating colour
    for i, (rx, rz, col) in enumerate([(1.25, .85, "#7a2e2a"), (1.1, .72, "#c8a050"), (.92, .58, "#a8453a"), (.72, .42, "#2a5a8a"), (.5, .26, "#a8453a")]):
        p.append(ell([2.5, .004 + i * .002, 3.5], [rx, .006, rz], col))
    # wall shelf on the right wall: brackets, jars with lids, books and a potted plant
    sx = w - .12
    p += [box([sx - .12, 1.42, 3.2], [.3, .05, 1.1], WOOD_L)]
    for z in (2.8, 3.6):
        p += [box([sx - .03, 1.32, z], [.06, .16, .05], WOOD_D), box([sx - .1, 1.36, z], [.16, .05, .05], WOOD_D, rot=[0, 0, 35])]
    for z, hh, col, lid in ((2.82, .2, "#bfe6f0", "#c0392b"), (3.02, .16, "#f0c860", "#3a6ea8"), (3.2, .24, "#a8d890", "#e6b52c")):
        p += [rod([sx - .14, 1.445, z], [sx - .14, 1.445 + hh, z], .055, col), rod([sx - .14, 1.445 + hh, z], [sx - .14, 1.47 + hh, z], .06, lid)]
    for k, col in enumerate(("#2a6aa8", "#c0392b", "#3a8c44")):
        p.append(box([sx - .14, 1.56, 3.42 + k * .07], [.18, .24 - k * .02, .06], col))
    p += [rod([sx - .14, 1.445, 3.68], [sx - .14, 1.56, 3.68], .07, "#c87a4a"), ell([sx - .14, 1.66, 3.68], [.1, .1, .1], "#4a9a3e"), ell([sx - .1, 1.72, 3.64], [.06, .06, .06], "#62b852")]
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
# a glade round the monolith and a cleared approach to the gate (filtered afterwards, so the random stream is unchanged)
MONO_X, MONO_Z = 4, -27
def in_glade(x, z): return (x - MONO_X) ** 2 + (z - MONO_Z) ** 2 < 8 ** 2
# the Guard's humvee drives down to the gate along x ~21.3 (GuardCut in the web game): a lane kept clear for it
def in_lane(x, z): return 17.6 < x < 25.2 and z < 0
trees[inner:] = [t for t in trees[inner:] if not in_glade(t[0], t[1]) and not (21 < t[0] < 36 and -12 < t[1] < 0) and not in_lane(t[0], t[1])]

# ------------------------------------------------------------ the wild forest beyond (own random stream, so
# nothing above moves). An invisible border far out; meadows where deer and cattle graze; trees in between.
RW = random.Random(77)
BORDER = [-45, -45, GRID_W + 45, GRID_D + 45]
MEADOWS = []
while len(MEADOWS) < 9:
    x, z, r = RW.uniform(BORDER[0] + 8, BORDER[2] - 8), RW.uniform(BORDER[1] + 8, BORDER[3] - 8), RW.uniform(4.5, 7.5)
    if -18 - r < x < GRID_W + 18 + r and -18 - r < z < GRID_D + 18 + r: continue        # out past the old forest
    if all((x - m[0]) ** 2 + (z - m[1]) ** 2 > (r + m[2] + 6) ** 2 for m in MEADOWS): MEADOWS.append([round(x, 1), round(z, 1), round(r, 1)])
WILD_TREES = []
for i in range(5200):
    x, z = RW.uniform(BORDER[0] - 6, BORDER[2] + 6), RW.uniform(BORDER[1] - 6, BORDER[3] + 6)
    if -17 < x < GRID_W + 17 and -17 < z < GRID_D + 17: continue                          # the old forest is already there
    if any((x - m[0]) ** 2 + (z - m[1]) ** 2 < m[2] ** 2 for m in MEADOWS): continue
    if RW.random() > (.55 if x < BORDER[0] or z < BORDER[1] or x > BORDER[2] or z > BORDER[3] else .32): continue   # thicker past the border
    WILD_TREES.append([round(x, 2), round(z, 2), RW.randrange(3), round(RW.uniform(.9, 1.6), 2)])
WILD_TREES = [t for t in WILD_TREES if not in_glade(t[0], t[1]) and not in_lane(t[0], t[1])]
WILD = {"border": BORDER, "meadows": MEADOWS, "trees": WILD_TREES,
        # herds graze in the meadows; a herd comes back the morning after it's hunted down
        "animals": {"deer": {"name": "Deer", "hp": 40, "meat": [4, 6], "herds": 4, "size": [2, 4], "walk": 1.3, "run": 5.6, "shy": 4.5, "hips": [[.12, .3], [.12, -.3]], "hip_y": .8, "head": [0, .98, .44], "graze": .95},
                    "cattle": {"name": "Cattle", "hp": 90, "meat": [8, 12], "herds": 3, "size": [2, 3], "walk": .9, "run": 3.2, "shy": 2.5, "hips": [[.2, .44], [.2, -.5]], "hip_y": .8, "head": [0, 1.1, .55], "graze": 1.05}}}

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
        {"id": "log_seat", "x": 21, "z": 37, "rot": 3},
        {"id": "log_seat", "x": 26, "z": 37, "rot": 1},
        {"id": "lantern", "x": 26, "z": 34, "rot": 0},
    ],
    "inside": [
        {"id": "rug", "x": 1, "z": 2, "rot": 0},
        {"id": "bed", "x": 0, "z": 0, "rot": 0},
        {"id": "bed", "x": 4, "z": 0, "rot": 0},
        {"id": "fireplace", "x": 1, "z": 0, "rot": 0},
        {"id": "deer_head", "x": 3, "z": 0, "rot": 0},
        {"id": "radio", "x": 3, "z": 0, "rot": 0},          # beside the right-hand bed
        {"id": "table", "x": 0, "z": 5, "rot": 1},          # in the front-left corner, long side to the wall
        {"id": "chair", "x": 1, "z": 5, "rot": 3},          # chairs face the table and the wall
        {"id": "chair", "x": 1, "z": 6, "rot": 3},
    ],
    "storage": {"house": {}, "settlement": {}},
}

rocks = []                               # [x, z, size 1-3, ore 0/1]; size x 3 chips to mine away
for i in range(400):
    if len(rocks) >= 24: break
    x, z = R.randrange(2, GRID_W - 2), R.randrange(3, GRID_D - 2)
    if not free_spot(x, z) or any(abs(x - t[0]) + abs(z - t[1]) < 2 for t in trees[:inner]) or any(abs(x - r[0]) + abs(z - r[1]) < 3 for r in rocks):
        continue
    if 18 <= x <= 32 and 26 <= z <= 46: continue
    rocks.append([x, z, R.choice([1, 1, 2, 2, 3])])
for i, r in enumerate(rocks): r.append(1 if i % 4 == 3 else 0)   # every fourth is an ore vein: steel, once you know Steelmaking

flowers = []
taken = {(int(t[0]), int(t[1])) for t in trees[:inner]} | {(r[0], r[1]) for r in rocks}
for o in start["outside"]:
    sz = OBJECTS[o["id"]]["size"]
    w_, h_ = (sz[1], sz[0]) if o["rot"] % 2 else (sz[0], sz[1])
    for xx in range(o["x"] - 1, o["x"] + w_ + 1):
        for zz in range(o["z"] - 1, o["z"] + h_ + 1):
            taken.add((xx, zz))
while len(flowers) < 70:
    x, z = R.randrange(1, GRID_W - 1), R.randrange(1, GRID_D - 1)
    if (x, z) in taken or not free_spot(x, z) and abs(x - CAB_X - 1) < 6 and z < CAB_Z + CAB_D + 3:
        continue
    if CAB_X - 1 <= x <= CAB_X + CAB_W and CAB_Z - 1 <= z <= CAB_Z + CAB_D + 1:
        continue
    taken.add((x, z))
    flowers.append([x, z, R.randrange(4), R.randrange(4)])
    if R.random() < .45 and (x + 1, z) not in taken:      # some patches spread over two tiles
        taken.add((x + 1, z)); flowers.append([x + 1, z, R.randrange(4), R.randrange(4)])

# ------------------------------------------------------------ time of day and work
# Sleeping moves the clock on one step: morning -> midday -> night -> next morning.
TIME = {"phases": [["morning", "Morning", "06:00"], ["midday", "Midday", "12:00"], ["night", "Night", "20:00"]],   # name, label, when it starts
        "minutes_per_second": 1, "sleep_after_seconds": 120,
        "work_ends": "midday"}   # the day's work is counted when you sleep through midday into the night

def res_parts(kind):
    """Small models for resources (inventory thumbnails and the props settlers carry)."""
    if kind == "timber":
        p = []
        for i, (x, y) in enumerate([(-.16, .08), (0, .08), (.16, .08), (-.08, .22), (.08, .22), (0, .36)]):
            p += [rod([x, y, -.4], [x, y, .4], .075, LOG if i % 2 else LOG_D), ell([x, y, .405], [.07, .07, .012], "#e8c48a"), ell([x, y, -.405], [.07, .07, .012], "#e8c48a")]
        return p
    if kind == "wheat":
        p = [rod([0, 0, 0], [0, .55, 0], .07, "#d8b24a"), box([0, .28, 0], [.18, .05, .18], "#a0702a")]
        for a in range(7):
            ang = a / 7 * 6.283
            p.append(rod([math.cos(ang) * .03, .5, math.sin(ang) * .03], [math.cos(ang) * .12, .78, math.sin(ang) * .12], .025, "#e8c45a"))
            p.append(ell([math.cos(ang) * .13, .8, math.sin(ang) * .13], [.035, .07, .035], "#f2d06a"))
        return p
    if kind == "potato":
        return [ell([-.08, .1, 0], [.14, .1, .1], "#b8864a"), ell([.1, .09, .06], [.12, .09, .09], "#c49456"), ell([0, .17, -.06], [.1, .08, .08], "#a87840")]
    if kind == "carrot":
        return [cone([dx, .05, i * .05], .05, .34, "#f07a1a") for i, dx in enumerate((-.1, .02, .14))] + [ell([dx, .4, i * .05], [.05, .08, .05], "#3aa040") for i, dx in enumerate((-.1, .02, .14))]
    if kind == "lettuce":
        return [ell([0, .12, 0], [.2, .12, .2], "#7ac84a"), ell([.05, .16, .04], [.13, .1, .12], "#9ad860"), ell([-.06, .17, -.03], [.1, .08, .1], "#6ab83a")]
    if kind == "corn":
        return [ell([0, .1, 0], [.07, .2, .07], "#f2cc3a"), ell([.05, .08, 0], [.04, .19, .07], "#8ac04a"), ell([-.05, .08, 0], [.04, .18, .07], "#7ab03a")]
    if kind == "pumpkin":
        return [ell([0, .16, 0], [.24, .16, .24], "#f08a1a"), ell([.1, .16, 0], [.13, .15, .2], "#e07a10"), ell([-.1, .16, 0], [.13, .15, .2], "#e07a10"), rod([0, .3, 0], [.02, .38, .01], .025, "#6a8a2a")]
    if kind == "raw_meat":
        return [ell([0, .08, 0], [.22, .07, .15], "#c8404a"), ell([.05, .12, .02], [.12, .03, .08], "#e0707a"), rod([.18, .08, 0], [.3, .08, 0], .025, "#f4ead8"), ell([.31, .08, 0], [.04, .04, .04], "#f4ead8")]
    if kind == "bread":
        return [ell([0, .12, 0], [.26, .12, .14], "#c8842e"), ell([0, .17, 0], [.22, .07, .11], "#d8983c")] + [box([x, .22, 0], [.025, .02, .16], "#f0d090", rot=[0, 25, 0]) for x in (-.12, 0, .12)]
    if kind == "cooked_meat":
        return [ell([0, .09, 0], [.22, .08, .15], "#7a3a1a"), ell([.03, .14, .01], [.14, .035, .09], "#9a5226"), rod([.18, .09, 0], [.3, .09, 0], .025, "#f4ead8"), ell([.31, .09, 0], [.04, .04, .04], "#f4ead8"),
                ell([-.08, .155, -.04], [.04, .01, .03], "#3aa040")]
    if kind == "cooked_chicken":
        return [ell([0, .1, 0], [.2, .1, .15], "#c8782e"), ell([0, .15, -.01], [.15, .06, .11], "#dc9442"), rod([.14, .07, .07], [.27, .1, .12], .03, "#b86a28"),
                ell([.28, .1, .12], [.035, .035, .035], "#f4ead8"), rod([.14, .07, -.07], [.27, .1, -.12], .03, "#b86a28"), ell([.28, .1, -.12], [.035, .035, .035], "#f4ead8")]
    if kind == "stew":
        return [rod([0, 0, 0], [0, .14, 0], .2, "#8a5a32"), ell([0, .14, 0], [.18, .02, .18], "#b0602a"), ell([.06, .155, .04], [.04, .02, .04], "#f07a1a"), ell([-.06, .155, -.02], [.045, .022, .04], "#e0c890")]
    return []

RESOURCES = {
    # nutrition: how much a settler gets from eating one. Cooked meals give more than their raw ingredients.
    "timber":      {"name": "Timber", "tab": "materials", "nutrition": 0, "parts": res_parts("timber")},
    "wheat":       {"name": "Wheat", "tab": "food", "nutrition": 1, "parts": res_parts("wheat")},
    "potato":      {"plural": "Potatoes", "name": "Potato", "tab": "food", "nutrition": 3, "parts": res_parts("potato")},
    "carrot":      {"plural": "Carrots", "name": "Carrot", "tab": "food", "nutrition": 2, "parts": res_parts("carrot")},
    "raw_meat":    {"name": "Raw meat", "tab": "food", "nutrition": 4, "parts": res_parts("raw_meat")},
    "lettuce":     {"name": "Lettuce", "tab": "food", "nutrition": 1, "parts": res_parts("lettuce")},
    "corn":        {"name": "Corn", "tab": "food", "nutrition": 4, "parts": res_parts("corn")},
    "pumpkin":     {"plural": "Pumpkins", "name": "Pumpkin", "tab": "food", "nutrition": 6, "parts": res_parts("pumpkin")},
    "stew":        {"name": "Vegetable stew", "tab": "food", "nutrition": 18, "meal": True, "parts": res_parts("stew")},
    "stone":       {"name": "Stone", "tab": "materials", "nutrition": 0, "parts": [ell([0, .12, 0], [.2, .13, .17], "#9a968e"), ell([.12, .08, .1], [.12, .08, .1], "#8a867e"), ell([-.1, .2, -.04], [.1, .07, .08], "#aaa69e")]},
    "steel":       {"name": "Steel", "tab": "materials", "nutrition": 0, "parts": [box([0, .04 + k * .07, 0], [.5 - k * .04, .07, .12 + (k % 2) * .16], ["#9aa4ae", "#b8c2cc", "#848e98"][k % 3]) for k in range(4)]},
    "cloth":       {"name": "Cloth", "tab": "materials", "nutrition": 0, "parts": [box([0, .05, 0], [.5, .1, .34], "#e8e0cc"), box([0, .15, 0], [.46, .1, .3], "#d8cfb8"), box([0, .25, 0], [.42, .1, .28], "#f0e8d6")]},
    "bread":       {"name": "Bread", "tab": "food", "nutrition": 10, "meal": True, "parts": res_parts("bread")},
    "cooked_meat": {"name": "Cooked meat", "tab": "food", "nutrition": 12, "meal": True, "parts": res_parts("cooked_meat")},
    "cooked_chicken": {"name": "Cooked chicken", "tab": "food", "nutrition": 12, "meal": True, "parts": res_parts("cooked_chicken")},
    "gold":        {"name": "Gold", "tab": "materials", "nutrition": 0, "parts": [ell([x, .03 + k * .045, z], [.13, .025, .13], ["#f2b828", "#ffd24a"][k % 2]) for (x, z, n) in ((-.12, 0, 4), (.13, .05, 3), (0, -.14, 2)) for k in range(n)]},
    "shotgun":     {"name": "Shotgun", "tab": "items"},
    "rifle":       {"name": "Tactical rifle", "plural": "Tactical rifles", "tab": "items", "sell_gold": 12},
    "assault_rifle": {"name": "Assault rifle", "plural": "Assault rifles", "tab": "items", "sell_gold": 20},
    "comet":       {"name": "Comet carbine", "tab": "items", "sell_gold": 9},
    "cinder":      {"name": "Cinder scattergun", "tab": "items", "sell_gold": 7},
    "arc":         {"name": "Arc repeater", "tab": "items", "sell_gold": 11},
    "sniper_rifle": {"name": "Sniper rifle", "tab": "items", "sell_gold": 10},
    "service_pistol": {"name": "Service pistol", "tab": "items", "sell_gold": 8},
    "compact_smg": {"name": "Compact SMG", "plural": "Compact SMGs", "tab": "items", "sell_gold": 12},
    "revolver":    {"name": "Revolver", "tab": "items", "sell_gold": 6},
    "six_shooter": {"name": "Six shooter", "tab": "items", "sell_gold": 8},
    "golden_revolver": {"name": "Golden revolver", "tab": "items", "unique": True},
    "molotov":     {"name": "Molotov cocktail", "plural": "Molotov cocktails", "tab": "items", "sell_gold": 10},
    "rpg":         {"name": "RPG", "plural": "RPGs", "tab": "items", "sell_gold": 40},
    # The Mossbacks: what the squad brings out of the State Courthouse (the papers go to the Guard, the computer home)
    "stem_papers": {"name": "Classified stem cell research", "tab": "items"},
    "napalm_pc":   {"name": "Courthouse computer", "tab": "items"},
}
WORK = {
    "jobs": [
        {"id": "none", "name": "No job", "desc": "Wanders about the settlement."},
        {"id": "lumber", "name": "Lumber", "desc": "Fells one tree inside the fence each day for 25-75 timber."},
        {"id": "farm", "name": "Farming", "desc": "Sows, waters and harvests the field, one step a day."},
        {"id": "build", "name": "Building", "desc": "Puts up buildings such as new log cabins, using timber."},
        {"id": "research", "name": "Research", "desc": "Works on the project picked in the FingerRaised app, at a crafting table."},
        {"id": "mine", "name": "Mining", "desc": "Chips away at rocks for stone (ore veins give steel, after Steelmaking), or works a mining pit. Needs Extraction research.", "research": "extraction"},
        {"id": "doctor", "name": "Doctor", "desc": "Tends the injured in a hospital tent. Needs Basic healthcare research.", "research": "healthcare"},
        {"id": "cook", "name": "Cooking", "desc": "Cooks meals at the campfire from the assigned bill. Meals feed more than raw food."},
    ],
    "timber": [25, 75],
    # where old saves (from before fields were built) get their field
    "legacy_farm": {"x": 21, "z": 41},
    # crops: the more nutritious, the longer they take (days = 2 + nutrition): sow, water every day between, harvest.
    # Each has its own yield per harvest. Crop ids are the resource ids they produce.
    "crops": {k: {"name": n, "days": 2 + RESOURCES[k]["nutrition"], "yield": [max(1, round(y[0] / 6)), max(2, round(y[1] / 6))], "colors": c} for k, n, y, c in [
        ("lettuce", "Lettuce", [28, 40], ["#6ab83a", "#9ad860"]),
        ("wheat", "Wheat", [24, 36], ["#7aa83a", "#e0c050"]),
        ("carrot", "Carrots", [18, 26], ["#3aa040", "#f07a1a"]),
        ("potato", "Potatoes", [14, 20], ["#3a8a34", "#5aa848"]),
        ("corn", "Corn", [11, 16], ["#5a9a3a", "#f2cc3a"]),
        ("pumpkin", "Pumpkins", [8, 12], ["#4a8a2a", "#f08a1a"]),
    ]},
    # not food: cotton grown for cloth, three days a crop (added below)
    # build menu categories, in order (terraforming and storage are added by the game)
    "build_cats": [["homes", "Homes"], ["farming", "Farming"], ["crafting", "Crafting"], ["health", "Health"], ["defence", "Defence"], ["misc", "Misc"], ["terraform", "Terraform"], ["storage", "Storage"]],
    # terraforming: dig a path (a shovel, no builders); tap a path again to grass it back over
    "paths": {"dirt": {"name": "Dirt path", "color": "#9a7448"}, "stone": {"name": "Stone path", "color": "#a8a49c", "research": "masonry", "cost": {"stone": 1}}, "speed": 1.25},
    # the research tree, drawn left to right like a tech tree: a project's column is how many steps it is from the root.
    # Ids are kept from old saves; "req" is every project that has to be done first.
    # research: projects in five branches, each taking days of a researcher's time (a researcher makes about 1 RP a
    # day; you add up to 0.5 RP a part of the day with the RESEARCH minigame). "tag" is the short effect on its card.
    "research_branches": [
        {"id": "craft", "name": "Crafting", "color": "#0288d1", "icon": "hand"},
        {"id": "food", "name": "Food & health", "color": "#34c759", "icon": "leaf"},
        {"id": "industry", "name": "Industry", "color": "#8a6a3a", "icon": "pick"},
        {"id": "defence", "name": "Defence", "color": "#5a5ad8", "icon": "shield"},
        {"id": "roads", "name": "Expeditions", "color": "#e08a1a", "icon": "boot"},
    ],
    "research": [
        {"id": "rudimentary", "branch": "craft", "name": "Rudimentary crafting", "cost": 4, "req": [], "tag": "Benches, planters", "unlocks": "Park benches, planters and signposts; coffee tables and chests of drawers", "icon": "hand"},
        {"id": "woodworking", "branch": "craft", "name": "Woodworking", "cost": 8, "req": ["rudimentary"], "tag": "Building +20%", "unlocks": "Scarecrows, bookcases and wardrobes; building +20%", "icon": "saw"},
        {"id": "lighting", "branch": "craft", "name": "Lighting", "cost": 6, "req": ["rudimentary"], "tag": "Lampposts", "unlocks": "Lampposts", "icon": "bulb"},
        {"id": "farming", "branch": "food", "name": "Better tools", "cost": 6, "req": ["rudimentary"], "tag": "Harvests +25%", "unlocks": "Harvests +25%", "icon": "hoe"},
        {"id": "cooking", "branch": "food", "name": "Kitchen craft", "cost": 10, "req": ["farming"], "tag": "Cooking +25%", "unlocks": "Cooking +25%", "icon": "pot"},
        {"id": "healthcare", "branch": "food", "name": "Basic healthcare", "cost": 12, "req": ["rudimentary"], "tag": "Hospital tents", "unlocks": "Hospital tents and the Doctor job", "icon": "cross"},
        {"id": "medicine", "branch": "food", "name": "Herbal medicine", "cost": 16, "req": ["cooking", "healthcare"], "tag": "Faster healing", "unlocks": "Faster healing; a day longer without food", "icon": "leaf"},
        {"id": "extraction", "branch": "industry", "name": "Extraction", "cost": 8, "req": ["rudimentary"], "tag": "Mining job", "unlocks": "The Mining job: chip rocks into stone", "icon": "pick"},
        {"id": "masonry", "branch": "industry", "name": "Stonecutting", "cost": 12, "req": ["woodworking", "extraction"], "tag": "Stone +50%", "unlocks": "Stone paths; +50% stone from rocks", "icon": "brick"},
        {"id": "smelting", "branch": "industry", "name": "Steelmaking", "cost": 16, "req": ["extraction", "lighting"], "tag": "Steel from ore", "unlocks": "Mine steel from ore veins", "icon": "anvil"},
        {"id": "deep_mining", "branch": "industry", "name": "Deep mining", "cost": 22, "req": ["masonry", "smelting"], "tag": "Mining pits", "unlocks": "Mining pits: stone every day, steel now and then", "icon": "pit"},
        {"id": "gunsmith", "branch": "defence", "name": "Gunsmithing", "cost": 16, "req": ["smelting"], "tag": "Reload & damage", "unlocks": "Faster reloads, harder hits", "icon": "shell"},
        {"id": "sandbags", "branch": "defence", "name": "Sandbags", "cost": 12, "req": ["smelting"], "tag": "Turret nests", "unlocks": "Sandbag a turret (15 cloth, 2 stone): a steadier, more accurate gun", "icon": "sandbag"},
        {"id": "rangefinders", "branch": "defence", "name": "Rangefinders", "cost": 20, "req": ["sandbags", "gunsmith"], "tag": "Turrets see further", "unlocks": "Turrets reach further and turn faster", "icon": "target"},
        {"id": "scouting", "branch": "roads", "name": "Pathfinding", "cost": 8, "req": ["lighting"], "tag": "Travel faster", "unlocks": "Parties travel a quarter faster", "icon": "boot"},
        {"id": "scavenging", "branch": "roads", "name": "Scavenging", "cost": 14, "req": ["scouting"], "tag": "Loot +25%", "unlocks": "Parties bring back a quarter more loot", "icon": "sack"},
    ],
    "creation_per_builder_day": 10,   # creation points a builder takes off a project each day (x how hard they work)
    "step_names": {"sow": "Sowing", "water": "Watering", "harvest": "Harvesting"},
    "bills": {
        "bread": {"name": "Bake bread", "makes": "bread", "uses": {"wheat": 3}, "per_day": 4},
        "meat":  {"name": "Cook meat", "makes": "cooked_meat", "uses": {"raw_meat": 1}, "per_day": 4},
        "stew":  {"name": "Make stew", "makes": "stew", "uses": {"carrot": 2, "potato": 2}, "per_day": 3},
    },
    "projects": {
        # placed with the hammer from the Work app; builders then put them up over "days" builder-days
        "log_cabin": {"name": "Log cabin", "cost": {"timber": 100}, "cp": 20, "days": 2, "beds": 2, "size": [3, 5], "cat": "homes"},
        # level 2 housing, once you can make steel: a two-storey brick house on a 5 x 5 plot, 7 x 7 inside, up to 4 beds
        "brick_house": {"name": "Brick house", "cost": {"steel": 25, "stone": 200}, "cp": 40, "days": 3, "beds": 4, "size": [4, 4], "cat": "homes", "research": "smelting"},
        # one-tile farm plots, placed instantly; plots that touch form a patch growing the same crop
        "farm_plot": {"name": "Farm plot", "cost": {"timber": 5}, "cp": 0, "days": 0, "beds": 0, "size": [1, 1], "field": True, "instant": True, "cat": "farming"},
        # where research happens (FingerRaised app); built by builders
        "crafting_table": {"name": "Crafting table", "cost": {"timber": 75}, "cp": 10, "days": 1, "beds": 0, "size": [2, 1], "cat": "crafting", "hidden": True},   # old saves; research moved to the faith buildings
        # crafted, not built: ready after one time skip (one sleep), no builders needed. Cooks work here.
        "cooking_station": {"name": "Cooking station", "cost": {"timber": 20}, "cp": 6, "days": 1, "beds": 0, "size": [2, 1], "cat": "crafting"},
        # (faith buildings are added below: where research happens)
    # where the injured are brought back and tended by a doctor (or you); needs Basic healthcare
        "hospital_tent": {"name": "Hospital tent", "cost": {"timber": 200, "cloth": 50}, "cp": 25, "days": 3, "beds": 0, "size": [3, 3], "cat": "health", "research": "healthcare", "cots": 3},
        # a pit dug down to the seams: miners work it every day for stone (and now and then steel); never runs out
        "mining_pit": {"name": "Mining pit", "cost": {"timber": 80, "stone": 40, "steel": 6}, "cp": 24, "days": 2, "beds": 0, "size": [3, 3], "cat": "crafting", "research": "deep_mining",
                       "stone": [6, 12], "steel_chance": .35, "steel": [1, 3]},
        "farm_field": {"name": "Farm field", "cost": {"timber": 10}, "cp": 10, "days": 1, "beds": 0, "size": [6, 4], "field": True, "hidden": True},   # old saves only
        # a tactical rifle on a swivel behind sandbags: shoots any enemy in range (inaccurately; it can hit your own people)
        "turret": {"name": "Turret", "cost": {"rifle": 1, "steel": 25}, "cp": 8, "days": 1, "beds": 0, "size": [1, 1], "cat": "defence"},
    },
    # what a settlement starts with (also given once to saves from before work existed)
    # 300 nutrition of mixed food: 30 days for one person
    "supplies": {"bread": 6, "cooked_meat": 5, "raw_meat": 6, "potato": 12, "carrot": 20, "wheat": 12, "lettuce": 20, "corn": 6, "pumpkin": 4, "timber": 20},
    # everyone eats from settlement storage each morning; "need" is nutrition a day, scaled by the hunger stat
    "hunger": {"need": 10, "per_hunger": 0.18, "starve_days": 4},
    # settlers sometimes ask for a food; bringing it makes them work harder for a few days
    "requests": {"chance": 0.22, "qty": [3, 6], "boost_days": 3, "boost": 0.6},
    # how strongly trait stats count (per point of the stat)
    "stat_effects": {"drive_work": 0.18, "social_talk": 1.6, "social_often": 0.1, "looks_love": 0.18, "looks_first": 3},
}

def field_parts(w, d):
    p = []
    for x in range(w):
        for z in range(d):
            p.append(box([x + .5, .03, z + .5], [.96, .06, .96], "#6e4a2c"))
            for fz in (.28, .72):
                p.append(box([x + .5, .075, z + fz], [.86, .05, .16], "#5e3e24"))
    return p
def cooking_station():
    """A wooden counter with a cutting board (left) and a stone stove with a pot and a chimney pipe (right). Front = +z."""
    p = [box([.5, .2, .5], [.92, .4, .82], WOOD), box([.5, .42, .5], [.98, .05, .9], WOOD_L), box([.42, .455, .52], [.42, .025, .32], "#d8b080"),
         box([.5, .2, .92], [.84, .3, .02], WOOD_D), rod([.72, .47, .45], [.86, .5, .62], .012, "#b8c0c8"), rod([.68, .47, .4], [.72, .47, .45], .02, "#5a3a20")]
    p += [box([1.5, .26, .5], [.92, .52, .86], "#8e8a84"), box([1.5, .54, .5], [.96, .05, .9], "#5a5650")]
    for i in range(5):
        p.append(box([1.1 + i * .2, .1 + (i % 2) * .2, .935], [.17, .16, .02], "#a8a49c" if i % 2 else "#7e7a74"))
    p += [box([1.5, .16, .93], [.36, .2, .03], "#2a1a12")]
    p += flame([1.5, .06, .9], .07, .12, .2)
    p += [rod([1.45, .57, .45], [1.45, .78, .45], .19, "#3a3a40"), ell([1.45, .77, .45], [.17, .02, .17], "#b0602a"), rod([1.25, .76, .45], [1.17, .8, .45], .02, "#3a3a40"),
          rod([1.82, .57, .2], [1.82, 1.5, .2], .06, "#4a4a50"), ell([1.82, 1.52, .2], [.08, .03, .08], "#3a3a40")]
    return p

def hospital_tent():
    p = [box([1.5, .02, 1.5], [3, .04, 3], "#c8b890")]
    for x in (.1, 2.9):
        p += [rod([x, 0, .1], [x, 1.5, .1], .04, "#7a5a3a"), rod([x, 0, 2.9], [x, 1.5, 2.9], .04, "#7a5a3a")]
    p += [rod([.1, 1.9, 1.5], [2.9, 1.9, 1.5], .04, "#7a5a3a")]
    for sg in (-1, 1):   # the two canvas slopes, open at the front
        p.append(box([1.5 + sg * .72, 1.55, 1.5], [1.62, .05, 3.0], "#f2ece0", rot=[0, 0, sg * -28]))
    p += [box([1.5, 1.2, .04], [3.0, 1.4, .05], "#ece4d4"), box([1.5, 1.5, 3.02], [.5, .14, .02], "#d8322e"), box([1.5, 1.5, 3.03], [.14, .5, .02], "#d8322e")]
    for i in range(3):   # three cots
        x = .55 + i * .95
        p += [box([x, .3, 1.6], [.6, .06, 1.7], "#f6f2ea"), box([x, .34, .9], [.4, .06, .22], "#ffffff"), box([x, .15, .8], [.04, .3, .04], "#8a8a90"), box([x, .15, 2.4], [.04, .3, .04], "#8a8a90"), box([x, .36, 1.9], [.62, .04, .9], "#7a9ac8")]
    p += [box([2.7, .35, 2.7], [.36, .7, .36], "#d8d0c0"), box([2.7, .72, 2.7], [.2, .04, .2], "#d8322e")]
    return p


# ------------------------------------------------------------ faith buildings (single room; research happens here)
# Footprint x 0..W, z 0..D; the front (door) faces +z like the cabin. Which one you can build depends on your character.
import math
def _arch_window(p, x, y, z, w, h, glass, frame, axis="z"):
    """An arched window: glowing glass, a round top and a frame, set in a wall facing along axis."""
    if axis == "z":
        p += [box([x, y, z], [w, h, .04], glass, e=1), ell([x, y + h / 2, z], [w / 2, w / 2.2, .02], glass, e=1),
              box([x, y - h / 2 - .03, z + .02], [w + .1, .05, .08], frame), box([x - w / 2 - .03, y, z + .01], [.05, h, .06], frame), box([x + w / 2 + .03, y, z + .01], [.05, h, .06], frame)]
    else:
        p += [box([x, y, z], [.04, h, w], glass, e=1), ell([x, y + h / 2, z], [.02, w / 2.2, w / 2], glass, e=1),
              box([x + (.02 if x > 1 else -.02), y - h / 2 - .03, z], [.08, .05, w + .1], frame)]
def _door(p, x, z, w, h, col, trim):
    p += [box([x, h / 2, z], [w, h, .06], col), ell([x, h, z], [w / 2, w / 2.4, .03], col), box([x, h / 2, z + .035], [.025, h * .95, .01], "#2a1a10"),
          box([x - w * .3, h * .3, z + .04], [w * .3, .025, .01], "#3a3a40"), box([x - w * .3, h * .75, z + .04], [w * .3, .025, .01], "#3a3a40"),
          ell([x + w * .18, h * .5, z + .045], [.025, .025, .02], "#e6b52c"), ell([x - w * .18, h * .5, z + .045], [.025, .025, .02], "#e6b52c")]
    p += [box([x - w / 2 - .05, h / 2, z + .02], [.08, h + .05, .1], trim), box([x + w / 2 + .05, h / 2, z + .02], [.08, h + .05, .1], trim)]
def _steps(p, x, z, w, n, col):
    for i in range(n):
        p.append(box([x, .04 + i * .08, z + .18 * (n - i)], [w - i * .1, .08, .2], col))
def _shrub(p, x, z, s=1.0):
    p += [ell([x, .16 * s, z], [.2 * s, .18 * s, .2 * s], "#3a8c44"), ell([x + .08 * s, .24 * s, z - .05 * s], [.12 * s, .11 * s, .12 * s], "#4aa050")]

def church():
    W, D, H = 4, 6, 2.2; p = [box([W / 2, .06, D / 2 - .1], [W + .3, .12, D + .4], "#9a948a")]
    p += [box([W / 2, .2, D / 2], [W - .3, .4, D - .3], "#b8b0a2"), box([W / 2, H / 2 + .2, D / 2], [W - .4, H, D - .4], "#ece6da")]
    for x in (.2, W - .2):                      # quoins on the corners
        for z in (.2, D - .2):
            for k in range(6):
                p.append(box([x, .5 + k * .34, z], [.26 if k % 2 else .22, .15, .22 if k % 2 else .26], "#d4ccbe"))
    for z in (1.4, 2.8, 4.2):                   # buttresses along the sides
        for x, sg in ((.12, -1), (W - .12, 1)):
            p += [box([x + sg * .08, .8, z], [.22, 1.6, .26], "#d4ccbe"), box([x + sg * .02, 1.65, z], [.16, .2, .22], "#c8c0b2", rot=[0, 0, sg * -25])]
    for sg in (-1, 1):                          # roof: slopes, tile ribs, a ridge cap
        p.append(box([W / 2 + sg * .98, H + .82, D / 2], [2.35, .1, D + .1], "#7a4a34", rot=[0, 0, sg * -32]))
        for k in range(7):
            p.append(box([W / 2 + sg * .98, H + .89, .55 + k * .82], [2.3, .03, .05], "#6a3e2a", rot=[0, 0, sg * -32]))
    p.append(box([W / 2, H + 1.45, D / 2], [.14, .1, D + .14], "#5a3424"))
    for z in (.22, D - .22):                    # gable ends
        for k in range(5):
            wd = 3.4 - k * .68; p.append(box([W / 2, H + .3 + k * .25, z], [wd, .25, .06], "#ece6da"))
    p += [ell([W / 2, H + .55, D - .17], [.32, .32, .03], "#a87ad8", e=1), ell([W / 2, H + .55, D - .15], [.36, .36, .02], "#c8c0b2")]   # rose window
    for k in range(6):
        a = k / 6 * 6.283; p.append(box([W / 2 + math.cos(a) * .16, H + .55 + math.sin(a) * .16, D - .14], [.03, .03, .02], "#6a4a9a"))
    for z in (1.0, 2.1, 3.2, 4.3):              # stained-glass lancets
        for x in (.18, W - .18):
            _arch_window(p, x, 1.3, z, .3, .75, "#6aa0e8" if z < 2 or z > 4 else "#e8a04a", "#c8c0b2", axis="x")
    # belfry over the front gable: open bell chamber, louvres, bell, spire, cross
    tz = D - .45
    p += [box([W / 2, H + 1.1, tz], [.7, .5, .7], "#e2dccf"), box([W / 2, H + 1.55, tz], [.8, .1, .8], "#c8c0b2")]
    for sx, sz in ((-.3, -.3), (.3, -.3), (-.3, .3), (.3, .3)):
        p.append(box([W / 2 + sx, H + 1.9, tz + sz], [.1, .6, .1], "#e2dccf"))
    p += [ell([W / 2, H + 1.85, tz], [.16, .2, .16], "#b88a30"), box([W / 2, H + 2.25, tz], [.85, .1, .85], "#c8c0b2"),
          cone([W / 2, H + 2.3, tz], .45, 1.3, "#5a6a7a"), ell([W / 2, H + 3.62, tz], [.05, .05, .05], "#e6b52c"),
          box([W / 2, H + 3.85, tz], [.04, .42, .04], "#e6b52c"), box([W / 2, H + 3.92, tz], [.22, .04, .04], "#e6b52c")]
    _door(p, W / 2, D - .18, .75, 1.15, "#6a3a1a", "#c8c0b2")
    _steps(p, W / 2, D - .1, 1.3, 3, "#a8a298")
    p += [rod([.9, 0, D + .3], [.9, .9, D + .3], .025, "#2a2a30"), box([.9, .95, D + .3], [.12, .16, .12], "#ffe7a0", e=1),
          rod([W - .9, 0, D + .3], [W - .9, .9, D + .3], .025, "#2a2a30"), box([W - .9, .95, D + .3], [.12, .16, .12], "#ffe7a0", e=1)]
    _shrub(p, .45, D + .25); _shrub(p, W - .45, D + .25)
    return p

def mosque():
    W, D, H = 4, 4, 1.9; p = [box([W / 2, .06, D / 2], [W + .3, .12, D + .3], "#c8b898")]
    p += [box([W / 2, .2, D / 2], [W - .2, .4, D - .2], "#d8cbb0"), box([W / 2, H / 2 + .2, D / 2], [W - .4, H, D - .4], "#f4ecdc")]
    for side in range(4):                       # blind arcades: recessed arches all round
        for k in range(3):
            u = .9 + k * 1.1
            x, z, ax = {0: (u, D - .19, "z"), 1: (u, .19, "z"), 2: (.19, u, "x"), 3: (W - .19, u, "x")}[side]
            if side == 0 and k == 1: continue
            _arch_window(p, x, 1.15, z, .42, .8, "#5ab8a0", "#2a8a6a", axis=ax)
    for x in (.2, W - .2):
        for z in (.2, D - .2):
            p += [box([x, H / 2 + .2, z], [.26, H + .4, .26], "#e8dcc4"), ell([x, H + .5, z], [.13, .14, .13], "#2a8a6a")]
    p.append(box([W / 2, H + .25, D / 2], [W - .2, .12, D - .2], "#d8cbb0"))
    for k in range(14):                         # crenellated parapet
        u = .2 + k * (W - .4) / 13
        for z in (.12, D - .12):
            p.append(box([u, H + .42, z], [.14, .2, .1], "#e8dcc4"))
        for x in (.12, W - .12):
            p.append(box([x, H + .42, u], [.1, .2, .14], "#e8dcc4"))
    # the dome on a drum ringed with little windows, a gold finial and crescent
    p += [rod([W / 2, H + .3, D / 2], [W / 2, H + .75, D / 2], .95, "#f4ecdc")]
    for k in range(10):
        a = k / 10 * 6.283; p.append(box([W / 2 + math.cos(a) * .96, H + .53, D / 2 + math.sin(a) * .96], [.1, .22, .1], "#5ab8a0", e=1))
    p += [ell([W / 2, H + .78, D / 2], [1.0, .95, 1.0], "#2a8a6a"), box([W / 2, H + .78, D / 2], [2.02, .06, 2.02], "#e6b52c"),
          rod([W / 2, H + 1.7, D / 2], [W / 2, H + 1.95, D / 2], .03, "#e6b52c"), ell([W / 2, H + 1.98, D / 2], [.07, .07, .07], "#e6b52c"),
          ell([W / 2, H + 2.14, D / 2], [.09, .1, .02], "#e6b52c"), ell([W / 2 + .04, H + 2.16, D / 2], [.07, .08, .025], "#f4ecdc")]
    # minaret with two balconies
    mx, mz = W + .05, D - .05
    p += [rod([mx, 0, mz], [mx, 4.2, mz], .22, "#f4ecdc"), rod([mx, 0, mz], [mx, .5, mz], .3, "#d8cbb0")]
    for y in (2.4, 3.5):
        p += [rod([mx, y, mz], [mx, y + .1, mz], .34, "#d8cbb0"), rod([mx, y + .1, mz], [mx, y + .3, mz], .33, "#e8dcc4")]
        for k in range(8):
            a = k / 8 * 6.283; p.append(rod([mx + math.cos(a) * .3, y + .1, mz + math.sin(a) * .3], [mx + math.cos(a) * .3, y + .3, mz + math.sin(a) * .3], .015, "#2a8a6a"))
    for y in (1.2, 1.8, 3.0):
        p.append(ell([mx, y, mz + .21], [.06, .12, .02], "#5ab8a0", e=1))   # little minaret windows
    p += [cone([mx, 4.2, mz], .26, .7, "#2a8a6a"), ell([mx, 4.95, mz], [.05, .05, .05], "#e6b52c"), ell([mx, 5.05, mz], [.06, .07, .015], "#e6b52c")]
    # front porch: three arches on columns
    for x in (.9, 1.6, 2.4, 3.1):
        p += [rod([x, .12, D + .35], [x, 1.35, D + .35], .07, "#f4ecdc"), box([x, 1.38, D + .35], [.18, .06, .18], "#e6b52c")]
    p += [box([W / 2, 1.55, D + .3], [2.6, .3, .7], "#f4ecdc"), box([W / 2, 1.72, D + .3], [2.7, .06, .76], "#2a8a6a"), box([W / 2, .1, D + .3], [2.7, .08, .8], "#d8cbb0")]
    for k in range(3):   # pointed arches between the columns
        x = 1.25 + k * .75
        for j in range(7):
            a = math.pi * j / 6; p.append(box([x + math.cos(a) * .3, 1.12 + math.sin(a) * .22, D + .66], [.07, .07, .05], "#e6b52c"))
    _door(p, W / 2, D - .18, .7, 1.15, "#2a5a4a", "#e6b52c")
    p += [rod([.55, 0, D + 1.0], [.55, .25, D + 1.0], .22, "#d8cbb0"), ell([.55, .26, D + 1.0], [.2, .03, .2], "#6ac0e8"), rod([.55, .25, D + 1.0], [.55, .45, D + 1.0], .02, "#c8b898")]   # ablution fountain
    _shrub(p, W - .4, D + .9, .9)
    return p

def gurdwara():
    W, D, H = 4, 4, 1.9; p = [box([W / 2, .06, D / 2], [W + .3, .12, D + .3], "#e0d8c8")]
    p += [box([W / 2, .2, D / 2], [W - .2, .4, D - .2], "#ece4d4"), box([W / 2, H / 2 + .2, D / 2], [W - .4, H, D - .4], "#fdfaf2")]
    for side in range(4):
        for k in range(3):
            u = .9 + k * 1.1
            x, z, ax = {0: (u, D - .19, "z"), 1: (u, .19, "z"), 2: (.19, u, "x"), 3: (W - .19, u, "x")}[side]
            if side == 0 and k == 1: continue
            _arch_window(p, x, 1.1, z, .38, .7, "#ffd98a", "#e6b52c", axis=ax)
    p += [box([W / 2, .45, D - .19], [W - .3, .06, .06], "#e6b52c"), box([W / 2, H + .15, D / 2], [W - .2, .1, D - .2], "#e6b52c")]
    for k in range(10):                         # a row of tiny domes on the parapet
        u = .45 + k * (W - .9) / 9
        for z in (.15, D - .15):
            p += [box([u, H + .3, z], [.12, .2, .1], "#fdfaf2"), ell([u, H + .43, z], [.06, .06, .06], "#f2c23a")]
    # the central dome: drum, lotus petals, golden dome, kalash finial
    p += [rod([W / 2, H + .2, D / 2], [W / 2, H + .55, D / 2], .85, "#fdfaf2")]
    for k in range(12):
        a = k / 12 * 6.283
        p += [ell([W / 2 + math.cos(a) * .82, H + .55, D / 2 + math.sin(a) * .82], [.17, .1, .17], "#e8b030"), box([W / 2 + math.cos(a) * .86, H + .38, D / 2 + math.sin(a) * .86], [.08, .18, .08], "#ffd98a", e=1)]
    p += [ell([W / 2, H + .6, D / 2], [.92, .95, .92], "#f2c23a"), ell([W / 2, H + 1.55, D / 2], [.12, .1, .12], "#e8b030"), cone([W / 2, H + 1.6, D / 2], .1, .35, "#f2c23a"), ell([W / 2, H + 1.98, D / 2], [.05, .06, .05], "#f2c23a")]
    for x in (.35, W - .35):                    # chhatris: little pillared kiosks on the corners
        for z in (.35, D - .35):
            for sx, sz in ((-.14, -.14), (.14, -.14), (-.14, .14), (.14, .14)):
                p.append(rod([x + sx, H + .2, z + sz], [x + sx, H + .6, z + sz], .025, "#fdfaf2"))
            p += [box([x, H + .62, z], [.38, .05, .38], "#e6b52c"), ell([x, H + .68, z], [.2, .2, .2], "#f2c23a"), cone([x, H + .84, z], .04, .14, "#f2c23a")]
    # front porch with arches
    for x in (1.0, 1.65, 2.35, 3.0):
        p.append(rod([x, .12, D + .35], [x, 1.3, D + .35], .065, "#fdfaf2"))
    p += [box([W / 2, 1.45, D + .3], [2.4, .25, .7], "#fdfaf2"), box([W / 2, 1.6, D + .3], [2.5, .06, .76], "#e6b52c"), box([W / 2, .1, D + .3], [2.5, .08, .8], "#ece4d4")]
    for k in range(3):   # scalloped arches between the columns
        x = 1.32 + k * .68
        for j in range(7):
            a = math.pi * j / 6; p.append(box([x + math.cos(a) * .27, 1.08 + math.sin(a) * .2, D + .66], [.06, .06, .05], "#e6b52c"))
    _door(p, W / 2, D - .18, .7, 1.1, "#8a5a1a", "#e6b52c")
    # Nishan Sahib: tall flagpole wrapped in saffron, the flag with a khanda
    fx, fz = -.55, D + .4
    p += [box([fx, .2, fz], [.4, .4, .4], "#fdfaf2"), rod([fx, .4, fz], [fx, 4.6, fz], .05, "#f28a1a"), cone([fx, 4.6, fz], .09, .22, "#d8a020")]
    p += [box([fx + .5, 4.15, fz], [1.0, .6, .02], "#f28a1a"), ell([fx + .5, 4.15, fz + .015], [.12, .12, .01], "#1a3a8a"), box([fx + .5, 4.15, fz + .02], [.025, .3, .01], "#1a3a8a")]
    _shrub(p, W + .1, D + .8, .9)
    return p

def community_centre():
    W, D, H = 5, 3, 1.8; p = [box([W / 2, .06, D / 2], [W + .3, .12, D + .3], "#9a948a")]
    for i in range(9):                          # log walls with crossed corners
        y = .12 + i * .19
        for z in (.25, D - .25):
            p.append(rod([.05, y, z], [W - .05, y, z], .1, "#8b5a2b" if i % 2 else "#6a4220"))
        for x in (.25, W - .25):
            p.append(rod([x, y + .09, .05], [x, y + .09, D - .05], .1, "#8b5a2b" if i % 2 else "#6a4220"))
    for sg in (-1, 1):                          # roof: a long ridge across the front
        p.append(box([W / 2, H + .42, D / 2 + sg * .8], [W + .4, .1, 1.95], "#4a6a8a", rot=[sg * 28, 0, 0]))
        for k in range(8):
            p.append(box([.3 + k * .63, H + .47, D / 2 + sg * .8], [.05, .03, 1.9], "#3a5a7a", rot=[sg * 28, 0, 0]))
    p += [box([W / 2, H + .9, D / 2], [W + .45, .12, .14], "#3a5070")]
    for x in (.25, W - .25):                    # gable ends
        for k in range(4):
            p.append(box([x, H + .2 + k * .2, D / 2], [.08, .2, 2.6 - k * .6], "#7a4a24"))
    p += [box([W - .8, H + .8, .8], [.36, 1.0, .36], "#8e8a84"), box([W - .8, H + 1.32, .8], [.44, .08, .44], "#6a6864")]   # chimney
    # porch: a lean-to roof on posts across the front, with a rail
    for x in (.4, 1.6, 3.4, W - .4):
        p.append(rod([x, .12, D + .7], [x, 1.5, D + .7], .05, "#7a4a24"))
    p += [box([W / 2, 1.55, D + .4], [W + .1, .07, 1.0], "#4a6a8a", rot=[-12, 0, 0]), box([W / 2, .12, D + .4], [W, .08, .9], "#a07040")]
    for x0, x1 in ((.4, 1.6), (3.4, W - .4)):
        p += [rod([x0, .55, D + .7], [x1, .55, D + .7], .025, "#7a4a24"), rod([x0, .3, D + .7], [x1, .3, D + .7], .02, "#7a4a24")]
    # big shuttered windows and the door
    for x in (1.0, 4.0):
        p += [box([x, 1.0, D - .17], [.8, .6, .04], "#ffd98a", e=1), box([x, 1.0, D - .15], [.04, .6, .02], "#5a3a1a"), box([x, 1.0, D - .15], [.8, .04, .02], "#5a3a1a"),
              box([x - .5, 1.0, D - .14], [.18, .66, .04], "#34a058"), box([x + .5, 1.0, D - .14], [.18, .66, .04], "#34a058"), box([x, .66, D - .1], [.9, .06, .12], "#6a4220")]
    for z in (.9, 2.1):
        p += [box([.17, 1.0, z], [.04, .5, .6], "#ffd98a", e=1), box([W - .17, 1.0, z], [.04, .5, .6], "#ffd98a", e=1)]
    _door(p, W / 2, D - .18, .75, 1.15, "#3a6a9a", "#6a4220")
    p += [box([W / 2, 1.58, D - .12], [1.7, .34, .05], "#f2e6c8"), box([W / 2, 1.58, D - .14], [1.8, .42, .03], "#6a4220")]   # sign
    for k, c in enumerate(["#e04a4a", "#f2c94c", "#34c759", "#4a8ae8"]):   # bunting under the porch
        p.append(box([.7 + k * 1.2, 1.3, D + .72], [.12, .12, .01], c, rot=[0, 0, 45]))
    p += [box([.9, 1.0, D + .74], [.5, .6, .04], "#c8945a"), box([.9, 1.0, D + .77], [.4, .5, .01], "#f2ead8")]   # notice board
    p += [box([3.9, .32, D + .95], [.9, .05, .25], "#a86a30"), box([3.55, .16, D + .95], [.05, .3, .22], "#5a3a1a"), box([4.25, .16, D + .95], [.05, .3, .22], "#5a3a1a")]   # bench
    p += [rod([W + .35, 0, D + .5], [W + .35, 3.0, D + .5], .03, "#c0c8d0"), box([W + .67, 2.75, D + .5], [.6, .38, .02], "#34c759")]
    for x in (.35, W - .35):
        p += [box([x, .15, D + 1.0], [.4, .3, .3], "#8a5a32")]; _shrub(p, x, D + 1.0, .7)
    return p

FAITH = {"church": ("Church", church, "trait_christian", [4, 6]), "mosque": ("Mosque", mosque, "trait_muslim", [4, 4]),
         "gurdwara": ("Gurdwara", gurdwara, "trait_sikh", [4, 4]), "community_centre": ("Community centre", community_centre, "trait_atheist", [5, 3])}

BLUEPRINTS = {
    **{k: {"name": v[0], "tab": "buildings", "size": v[3], "where": "outside", "project": True, "parts": v[1]()} for k, v in FAITH.items()},
    "hospital_tent": {"name": "Hospital tent", "tab": "buildings", "size": [3, 3], "where": "outside", "project": True, "parts": hospital_tent()},
    "farm_plot": {"name": "Farm plot", "tab": "buildings", "size": [1, 1], "where": "outside", "project": True, "floor_like": True, "parts": farm_plot()},
    "crafting_table": {"name": "Crafting table", "tab": "buildings", "size": [2, 1], "where": "outside", "project": True, "parts": crafting_table()},
    "cooking_station": {"name": "Cooking station", "tab": "buildings", "size": [2, 1], "where": "outside", "project": True, "parts": cooking_station()},
    "mining_pit": {"name": "Mining pit", "tab": "buildings", "size": [3, 3], "where": "outside", "project": True, "parts": mining_pit()},
    "turret": {"name": "Turret", "tab": "buildings", "size": [1, 1], "where": "outside", "project": True, "centered": True, "model": "turret_base", "parts": []},
    "log_cabin": {"name": "Log cabin", "tab": "buildings", "size": [3, 5], "where": "outside", "project": True, "model": "cabin_outside", "parts": []},
    "brick_house": {"name": "Brick house", "tab": "buildings", "size": [4, 4], "where": "outside", "project": True, "model": "brick_house_outside", "parts": []},
    "farm_field": {"name": "Farm field", "tab": "buildings", "size": [6, 4], "where": "outside", "project": True, "floor_like": True, "parts": field_parts(6, 4)},
}

# infected raids and the player's shotgun
COMBAT = {
    "raid_days": [1, 3], "raid_every": [2, 4],               # the first raids come on days 1 and 3, then every 2-4 days
    "raid_size": {"1": 3, "3": 4, "later": [3, 6]},
    "raid_wealth_step": 12, "raid_wealth_max_bonus": 6,
    "first_raid_after": 35, "raid_after": 10,                 # seconds after waking before they turn up
    "outside_zone": {"x": [8, 42], "z": [-14, 0]},            # the clearing beyond the gate, in tiles
    "player_hp": 100, "regen": 2,                             # hp a second, once nothing's attacking
    "shotgun": {"name": "Double-barrelled shotgun", "range": 7, "shells": 2, "draw": .6, "holster_after": 2.5, "fire_gap": .45, "reload": 1.6,
                "damage": [[3, 70], [5, 40], [99, 22]], "pellets": 6, "spread": .1, "npc_gap": 1.4},
    # long guns: one round at a time, further and straighter than the shotgun. The assault rifle (from the Guard's
    # bunker) is a better tactical rifle: a 30-round magazine, rapid fire, a little less per hit
    "rifle": {"name": "Tactical rifle", "range": 10, "shells": 6, "draw": .6, "holster_after": 2.5, "fire_gap": .26, "reload": 1.27,
              "damage": [[4, 56], [7, 43], [99, 34]], "pellets": 1, "spread": .018, "npc_gap": .72, "model": "lab_rifle", "scale": 1.15, "tip": -.99},
    "assault_rifle": {"name": "Assault rifle", "range": 11, "shells": 30, "draw": .55, "holster_after": 2.8, "fire_gap": .11, "reload": 1.6,
                      "damage": [[4, 44], [7, 36], [99, 30]], "pellets": 1, "spread": .022, "npc_gap": .3, "model": "assault_rifle", "scale": 1.15, "tip": -1.0},
    "comet": {"name": "Comet carbine", "range": 10.5, "shells": 4, "draw": .55, "holster_after": 2.5, "fire_gap": .56, "reload": 1.5,
              "damage": [[4, 62], [7, 54], [99, 46]], "pellets": 1, "spread": .015, "npc_gap": .95, "model": "comet", "scale": 1.15, "tip": -.96},
    "cinder": {"name": "Cinder scattergun", "range": 6, "shells": 3, "draw": .48, "holster_after": 2.5, "fire_gap": .46, "reload": 1.65,
               "damage": [[3, 75], [5, 44], [99, 22]], "pellets": 6, "spread": .21, "npc_gap": 1.1, "model": "cinder", "scale": 1.15, "tip": -.74},
    "arc": {"name": "Arc repeater", "range": 7.5, "shells": 12, "draw": .4, "holster_after": 2.5, "fire_gap": .17, "reload": 1.35,
            "damage": [[4, 35], [6, 28], [99, 20]], "pellets": 1, "spread": .045, "npc_gap": .42, "model": "arc", "scale": 1.15, "tip": -.81},
    "sniper_rifle": {"name": "Sniper rifle", "range": 16, "shells": 3, "draw": .68, "holster_after": 2.5, "fire_gap": .84, "reload": 1.65,
                      "damage": [[4, 120], [10, 110], [99, 100]], "pellets": 1, "spread": .014, "npc_gap": 1.1, "model": "sniper_rifle", "scale": 1.15, "tip": -.96},
    "service_pistol": {"name": "Service pistol", "range": 8, "shells": 10, "draw": .36, "holster_after": 2.5, "fire_gap": .24, "reload": 1.25,
                       "damage": [[4, 39], [7, 32], [99, 24]], "pellets": 1, "spread": .02, "npc_gap": .52, "model": "service_pistol", "scale": 1, "tip": -.48, "six": True},
    "compact_smg": {"name": "Compact SMG", "range": 7, "shells": 18, "draw": .4, "holster_after": 2.5, "fire_gap": .13, "reload": 1.6,
                    "damage": [[4, 29], [6, 23], [99, 17]], "pellets": 1, "spread": .055, "npc_gap": .36, "model": "compact_smg", "scale": 1.15, "tip": -.81},
    # six-shooters: quick single shots, a cylinder to reload; the golden one hits harder and faster
    "revolver": {"name": "Revolver", "range": 8, "shells": 6, "draw": .5, "holster_after": 2.8, "fire_gap": .3, "reload": 1.9,
                 "damage": [[4, 46], [7, 36], [99, 26]], "pellets": 1, "spread": .02, "npc_gap": .6, "model": "revolver", "scale": .95, "tip": -.52, "six": True},
    "six_shooter": {"name": "Six shooter", "range": 8.5, "shells": 6, "draw": .45, "holster_after": 2.8, "fire_gap": .26, "reload": 1.8,
                    "damage": [[4, 52], [7, 40], [99, 30]], "pellets": 1, "spread": .016, "npc_gap": .55, "model": "six_shooter", "scale": .95, "tip": -.52, "six": True},
    "golden_revolver": {"name": "Golden revolver", "range": 9, "shells": 6, "draw": .42, "holster_after": 2.8, "fire_gap": .2, "reload": 1.5,
                        "damage": [[4, 78], [7, 62], [99, 48]], "pellets": 1, "spread": .012, "npc_gap": .45, "model": "revolver_gold", "scale": .95, "tip": -.52, "six": True},
    # molotov cocktails: thrown, never run out; the fire burns everything in it for a few seconds
    "molotov": {"name": "Molotov cocktail", "range": 8, "shells": 1, "draw": .35, "holster_after": 2.5, "fire_gap": .4, "reload": .9,
                "damage": [[99, 0]], "pellets": 0, "spread": 0, "fire": {"radius": 1.3, "seconds": 6, "dps": 34, "flight": .55},
                "npc_gap": 2.2, "model": "molotov", "scale": 1, "tip": .2},
    # the RPG (Civil War): a rocket, one at a time. Aiming paints a red circle where it'll land (warn seconds), then it
    # fires with a big kick (recoil: tiles you're pushed back) and blows up: splash damage to everything in the
    # circle, your own side included. Vehicles' armour doesn't help them against it
    "rpg": {"name": "RPG", "range": 11, "shells": 1, "draw": .7, "holster_after": 3, "fire_gap": .5, "reload": 2.4,
            "damage": [[99, 0]], "pellets": 0, "spread": 0, "rocket": {"warn": .85, "radius": 2.2, "damage": 260, "speed": 26, "recoil": .55, "shake": .8},
            "npc_gap": 4.5, "model": "rpg", "scale": 1.05, "tip": -1.15},
    # every weapon there is, in the order the Arms app lists them: each one's stats are its entry above
    "weapons": ["shotgun", "comet", "cinder", "arc", "sniper_rifle", "service_pistol", "compact_smg", "rifle", "assault_rifle", "revolver", "six_shooter", "golden_revolver", "molotov", "rpg"],
    "infected": {"hp": 100, "speed": .95, "damage": 12, "attack_every": 1.3, "reach": .85, "sight": 12},
    "infected_variants": {
        "sprinter": {"hp": 65, "speed": 3.35, "damage": 9, "attack_every": .85, "scale": .93},
        "tank": {"hp": 260, "speed": .72, "damage": 25, "attack_every": 1.9, "reach": 1.3,
                 "scale": 1.58, "gate_damage": 3, "stagger": .35},
        "crawler": {"hp": 48, "speed": 1.85, "damage": 8, "attack_every": .9, "scale": .74},
        "spitter": {"hp": 78, "speed": .8, "damage": 12, "attack_every": 2.8, "scale": 1.02, "spit_range": 4.2},
        # the thing in the biolab's hidden lair: slow to wake, hits like a falling wall, never strays far from the office door
        # the bunker's containment floor: a ball of flesh and infected that rolls wherever its weight takes it, squashing
        # whatever it goes over (allies, the squad and other infected alike), steering badly and swaying off course
        "fleshball": {"hp": 9000, "speed": 3.4, "damage": 30, "attack_every": 99, "reach": 1.6, "sight": 14, "scale": 1, "stagger": 0,
                      "roll": {"accel": 4.5, "steer": .9, "sway": 2.6, "radius": 1.25, "squish": 1.6, "squish_cd": 1.8, "infected_damage": 80, "absorb": 120, "bounce": .6}},
        # the Mega Flesh Roller (Road Blockade): a charging bull of a flesh ball. It winds up facing someone, charges dead
        # straight a long way, skids, then rolls back at them; hard to dodge, harder to stop. Health bar up top.
        "megaroller": {"hp": 18000, "speed": 10.5, "damage": 45, "attack_every": 99, "reach": 2.4, "sight": 40, "scale": 1, "stagger": 0,
                       "roll": {"radius": 2.1, "wind": 1.3, "charge": 26, "accel": 9, "skid": 1.1, "back": 2.2, "back_speed": 4.2, "squish": 1.8, "squish_cd": 1.4,
                                "infected_damage": 200, "absorb": 60, "bounce": .45, "burst": 50}},
        "beast": {"hp": 520, "speed": 1.25, "damage": 22, "attack_every": 1.5, "reach": 1.7, "sight": 9, "scale": 1, "stagger": .2},
    },
    "steal": .25,                                             # food the infected eat if they're left at the gate overnight
    # the gate: infected left at it pound it (hp a second each); untended it rots a little every day and falls down at 0.
    # Builders tend it each day (for timber); you can REPAIR it (rhythm minigame). Once down it's back up at rebuild_at.
    "gate": {"hp": 100, "pound": .5, "decay": 12, "tend": 30, "tend_cost": 5, "repair_cost": 8, "rebuild_at": 40,
             "reinforce_cost": 20, "reinforced": 2,   # steel plates bolted on: the gate holds twice as much
             "stone": 3, "stone_decay": 0},           # stone walls and a stone gate (the monolith): three times as strong, and stone doesn't rot
    # the monolith, out in a glade in the forest north-west of the gate: upgrade the palisade and the gate to stone.
    # It turns to face the gate. henge: the ring of standing stones round it (model units = tiles, angles in degrees,
    # 90 = its front); keep in step with HENGE_R / HENGE_A in tools/blender/build_models.py.
    "monolith": {"x": MONO_X, "z": MONO_Z, "cost": {"stone": 250, "steel": 50},
                 "henge": {"r": 2.4, "angles": [-90, -30, -150, 25, -205], "size": .45}},
    # a higher combat stat hits harder: x(1 + per_combat * combat), never below min
    "combat_damage": {"per_combat": .08, "min": .6},
    # turrets (built from a tactical rifle and steel): they shoot whatever enemy is nearest, but they're poor shots, and a
    # missed round flies on and can hit whoever is behind the target (you and your settlers too)
    "turret": {"range": 9, "fire_gap": 1.1, "turn": 4.5, "hit": .42, "spread": .2, "damage": [[4, 30], [99, 22]], "friendly_damage": 10,
               "sandbags": {"cost": {"cloth": 15, "stone": 2}, "hit": .58, "spread": .14},   # after Sandbags research: a steadier gun
               "rangefinders": {"range": 3, "turn": 1.6}},                                     # after Rangefinders: +3 tiles, turns 1.6x as fast
    # human raids: from human_from_day, some raids are a gang of armed raiders instead of the infected. Their size comes from
    # how rich the settlement is (one more per wealth_step, up to max) and they carry gold that you keep if they die
    "human_raid": {"from_day": 4, "chance": .35, "base": 2, "wealth_step": 40, "max": 9, "hp": 90, "gold": [1, 4], "steal_gold": .3,
                   "weapons": [["shotgun", 5], ["revolver", 4], ["rifle", 2]],
                   "shot": {"shotgun": {"every": [1.7, 2.3], "range": 4.2, "damage": [12, 20]}, "revolver": {"every": [1.1, 1.6], "range": 6, "damage": [8, 13]},
                            "rifle": {"every": [1.3, 1.8], "range": 8, "damage": [11, 17]}}},
}


# Group Activity missions (Missionary): every few days a group of survivors sets up camp somewhere on the map. The
# description is put together from these: "<group> <did>. They came to your attention when <noticed>." Smaller groups
# camp closer to home. Their key loot is gold or weapons (the golden revolver very, very rarely).
GROUPS = {
    "every": 3, "first_day": 3, "lasts": 6,
    "size": [3, 14], "dist": [1600, 520, 0.35],   # metres from home: base + per member, +/- that share of it at random
    "names_a": ["The Rusty", "The Howling", "The Hollow", "The Grim", "The Lucky", "The Barefoot", "The Velvet", "The Crooked", "The Iron",
                "The Midnight", "The Sunday", "The Polite", "The Laughing", "The Feral", "The Tin Can"],
    "names_b": ["Wolves", "Saints", "Crows", "Drifters", "Brotherhood", "Collective", "Raiders", "Pilgrims", "Gang", "Boys", "Choir",
                "Militia", "Cartel", "Book Club", "Family"],
    "leaders": ["Big Dale", "Mother Ruth", "Sly Petey", "Captain Jo", "Old Hank", "Twitch", "Doc Malone", "Sister Clem", "Razor Ray", "Granny Vee"],
    "did": [
        "raided a farmhouse near the old quarry and left nobody standing",
        "ambushed a supply convoy on Highway 9",
        "burned down a ranger station to keep warm for one night",
        "took over a hunting lodge and hung its owners' boots over the door",
        "robbed three travellers at a river crossing",
        "dug up a cemetery looking for wedding rings",
        "chased off a group of settlers and took their wagons",
        "held a two-day talent show for an audience of tied-up hostages",
        "stole every garden gnome from a closed-down garden centre",
        "crowned a raccoon their king and swear it gives orders",
        "traded a working truck for forty jars of pickles",
        "challenged a herd of the infected to a dance-off (and say they won)",
        "painted every road sign for a mile pink, for reasons they won't share",
        "built a throne out of shopping trolleys and take turns sitting on it",
        "robbed a petrol station and only took the scratch cards",
    ],
    "noticed": [
        "a scout spotted their campfire smoke from the ridge",
        "one of their scouts was seen watching your gate through binoculars",
        "a wounded trader limped in and named them",
        "their radio chatter bled onto your frequency",
        "they nailed a warning to a tree on the north road",
        "your settlers found their tyre tracks a mile from the fence",
        "they started singing sea shanties loud enough to hear from the gate",
        "a carrier pigeon landed on your fence with their shopping list",
        "someone found one of their business cards on the trail (yes, they have business cards)",
        "they left a rubber duck on your doorstep with a note saying \"soon\"",
    ],
    "weapons": [["shotgun", 5], ["revolver", 5], ["six_shooter", 3], ["rifle", 2], ["molotov", 3]],
    "weapon_chance": .45, "gold_per_member": [2, 4], "golden_revolver": .001,
}
# expeditions (Navigation app): key points in the forest a party can be sent to. The map is a 32.8 km square of
# forest with a few mountains, in metres (x east, y south). A party walks straight there; phases (travel time each way,
# in parts of the day: 3 a day) come from the distance, about 2.3 km a part of the day.
# infected: how many are there; scene: places you can walk round yourself if you go along (else it's told in the report).
MAP_BASE = [15200, 20800]
def _loc(**k):
    d = ((k["x"] - MAP_BASE[0]) ** 2 + (k["y"] - MAP_BASE[1]) ** 2) ** .5
    k["phases"] = max(1, round(d / 2300)); k["dist"] = round(d)
    return k
EXPEDITIONS = {
    "map": {"size": 32768, "seed": 4127, "base": MAP_BASE,
            # The Mossbacks: the wet west-coast country past the home woods (x below 0, the far side of the map from Ashby),
            # rainforest, a volcano and the Pacific. Under cloud on the map until the Civil War is over (the DOE bunker).
            "cascadia": {"x0": -14336, "x1": 0, "coast": -13300, "unveil": {"story": "civil_war", "done": True}},
            # mountains: peak position, height (m) and footprint radius (m); everything else is forest
            "peaks": [{"name": "Greyhorn", "x": 12100, "y": 4300, "h": 2480, "r": 5300},
                      {"name": "Kestrel Peak", "x": 16900, "y": 5300, "h": 2210, "r": 4600},
                      {"name": "Ravensfell", "x": 6600, "y": 5900, "h": 1960, "r": 4300},
                      {"name": "Mount Ashby", "x": 27400, "y": 15600, "h": 1840, "r": 4800},
                      {"name": "Old Man of Larch", "x": 5200, "y": 27100, "h": 1520, "r": 4200},
                      # The Mossbacks' volcano, snow all year
                      {"name": "Mount Kalama", "x": -6900, "y": 6800, "h": 3150, "r": 5400}],
            # area names, drawn like a map's natural-feature labels
            "labels": [{"name": "Greyhorn Range", "x": 12000, "y": 1500, "min": 0, "max": 3.2, "kind": "range"},
                       {"name": "Larchwood", "x": 6800, "y": 21500, "min": 0, "max": 4.5, "kind": "forest"},
                       {"name": "The Deepwood", "x": 23000, "y": 25500, "min": 0, "max": 4.5, "kind": "forest"},
                       {"name": "Whitepine Forest", "x": 21500, "y": 10500, "min": 0, "max": 4.5, "kind": "forest"},
                       {"name": "Hollow Wood", "x": 3800, "y": 13500, "min": .8, "max": 4.5, "kind": "forest"},
                       {"name": "Ashby Woods", "x": 28500, "y": 23000, "min": .8, "max": 4.5, "kind": "forest"},
                       {"name": "Fernmoor", "x": 15500, "y": 30000, "min": .8, "max": 4.5, "kind": "forest"},
                       {"name": "The Mossbacks", "x": -7000, "y": 14000, "min": 0, "max": 2.6, "kind": "range"},
                       {"name": "Cedar Rainforest", "x": -4600, "y": 22500, "min": .8, "max": 4.5, "kind": "forest"},
                       {"name": "Salal Coast", "x": -12200, "y": 12500, "min": .8, "max": 4.5, "kind": "forest"}],
            # roads (metres, drawn smoothed through the points): Highway 9 runs north-south through Ashby; Route 20 leaves it
            # south of Ashby and runs west the whole width of the map, through the Larchwood and over into the Mossbacks to
            # the coast at Port Alder. Your home has no road: the woods all round it are trackless (so is the way to the
            # DOE's bunker under Ravensfell). Lanes are gravel tracks off the roads.
            "roads": [{"name": "Highway 9", "kind": "highway", "pts": [[23500, 32768], [23900, 28500], [24150, 24000], [24400, 19800], [24700, 17200], [25300, 14300], [26600, 11000], [28300, 7400], [29600, 3600], [30400, 0]]},
                      {"name": "Route 20", "kind": "highway", "pts": [[24150, 24000], [21600, 24700], [18700, 24600], [15600, 25000], [12200, 23800], [9300, 22800], [6400, 21900], [3400, 20900], [0, 19900], [-2600, 19000], [-5000, 18300], [-8000, 19300], [-10400, 20500], [-12300, 21300]]},
                      # the old service road from Highway 9 north of Ashby east to the Guard's bunker
                      {"name": "Fort Road", "kind": "road", "pts": [[24600, 18300], [25300, 18150], [26000, 18000], [26500, 17700]]},
                      # Starlit Drive: off the highway just south of Ashby, east through Ashby Woods to the mall
                      {"name": "Starlit Drive", "kind": "road", "pts": [[24300, 20500], [25200, 20900], [26300, 21000], [27300, 21500], [28200, 22100], [28900, 22300]]},
                      {"name": "Logging road", "kind": "lane", "pts": [[9300, 22800], [9100, 24400], [8900, 25700], [8700, 26700]]},
                      {"name": "Lodge lane", "kind": "lane", "pts": [[23900, 28500], [22300, 27800], [20100, 26900]]},
                      {"name": "Coast road", "kind": "road", "pts": [[-12300, 21300], [-12200, 23200], [-12500, 25200], [-12400, 27100]]},
                      {"name": "Lookout road", "kind": "lane", "pts": [[-8000, 19300], [-8300, 16600], [-8000, 13600], [-7700, 11200]]},
                      {"name": "Hollow trail", "kind": "lane", "pts": [[-5000, 18300], [-5100, 17500], [-5200, 16900]]}],
            # towns: the built-up area drawn round the pin (a few streets and blocks), radius in metres
            "towns": [{"id": "ashby", "name": "Ashby", "x": 24400, "y": 19800, "r": 520},
                      {"id": "port_alder", "name": "Port Alder", "x": -12300, "y": 21300, "r": 420, "road": "Coast road", "west": True,
                       "plan": PORT_ALDER["town_plan"], "plan_m": 5}]},   # its streets drawn from the walkable level (plan_m: metres a cell)
    "gun_needed": True,                                       # someone in the party must carry a shotgun
    "join_gun_chance": .5,                                    # (old saves) chance a survivor who joins brings a shotgun
    # what newcomers bring: one roll, so at most one weapon each (the rest come empty-handed)
    "join_weapons": [["six_shooter", .10], ["revolver", .05], ["shotgun", .25]],
    "locations": [
        _loc(id="infected_cabin", name="Infected cabin", icon="cabin", x=9000, y=17500, infected=5, loot={"gold": [20, 20]}, once=True, scene="cabin_woods",
             about="An old cabin deep in the woods. The fences are broken and the infected wander round it. Something glints inside."),
        _loc(id="berry_glade", name="Berry glade", icon="berries", x=17000, y=22200, infected=0, loot={"lettuce": [3, 6], "carrot": [2, 5], "pumpkin": [0, 2]},
             about="A sunny glade full of wild greens, close to home."),
        _loc(id="ranger_tower", name="Ranger tower", icon="tower", x=25500, y=14100, infected=2, loot={"cloth": [5, 10], "timber": [15, 30], "raw_meat": [2, 5], "steel": [0, 2]},
             about="A fire lookout on the shoulder of Mount Ashby. The rangers left in a hurry."),
        _loc(id="old_quarry", name="Old quarry", icon="quarry", x=8400, y=1900, infected=4, loot={"stone": [40, 70], "steel": [0, 4], "gold": [0, 6]},
             about="A flooded quarry under Greyhorn, three days' walk north. Good stone, and they say there's still gold in the rock."),
        _loc(id="old_campsite", name="Old campsite", icon="tent", x=18600, y=18300, infected=0, loot={"potato": [2, 5], "corn": [1, 4], "cloth": [1, 3]},
             about="Tents left standing under the pines. Somebody packed food and never came back for it."),
        _loc(id="logging_camp", name="Logging camp", icon="logs", x=8700, y=26700, infected=1, loot={"timber": [60, 120]},
             about="Stacks of felled larch by a mill shed in the Larchwood. Too heavy to carry it all."),
        _loc(id="hunting_lodge", name="Hunting lodge", icon="lodge", x=20100, y=26900, infected=3, loot={"raw_meat": [4, 9], "cloth": [3, 6], "gold": [0, 4]},
             about="A timber lodge in the Deepwood with a smokehouse out the back."),
        _loc(id="mountain_hut", name="Mountain hut", icon="hut", x=15000, y=7600, infected=2, loot={"cloth": [4, 8], "bread": [2, 5], "stone": [10, 25], "steel": [0, 2]},
             about="A stone refuge below Kestrel Peak, stocked for climbers who never came."),
        _loc(id="valley_biolab", name="Valley Biolab", icon="biolab", x=13100, y=10900,
             infected=sum(len(floor["enemies"]) for floor in BIOLAB["floors"]),
             loot={loot["item"]: [loot["qty"], loot["qty"]] for loot in BIOLAB["loot"]},
             scene="valley_biolab", once=True,
             about="Orange glass and white resin up on the valley side, every light still on. Nobody answers the intercom."),
        _loc(id="ashby", name="Ashby", icon="town", x=24400, y=19800,
             infected=sum(len(floor["enemies"]) for floor in ASHBY["floors"]),
             loot={loot["item"]: [loot["qty"], loot["qty"]] for loot in ASHBY["loot"]},
             scene="ashby", once=True,
             about="The road goes quiet here. Nobody has come back from it."),
        _loc(id="quarantine_camp", name="Camp Kessler", icon="camp", x=24000, y=26800,
             infected=sum(len(floor["enemies"]) for floor in CAMP["floors"]),
             loot={loot["item"]: [loot["qty"], loot["qty"]] for loot in CAMP["loot"]},
             scene="quarantine_camp", once=True,
             about="Floodlights on poles along the highway. The siren went quiet a long time ago."),
        _loc(id="fleshheart_cave", name="Fleshheart Cave", icon="cave", x=23600, y=14800,
             infected=sum(len(floor["enemies"]) for floor in CAVE["floors"]),
             loot={loot["item"]: [loot["qty"], loot["qty"]] for loot in CAVE["loot"]},
             scene="fleshheart_cave", once=True, unveil={"loc": "valley_biolab", "flag": "rescued"},   # on the map once Dr. Vale is found
             about="A cave mouth under Mount Ashby, warm air breathing out of it. The rock around it has gone soft."),
        # on the map once you take the "Starlit Dreams" mission (Missionary, day 10)
        _loc(id="starlit_mall", name="Starlit Dreams", icon="mall", x=29150, y=22350,
             infected=sum(len(floor["enemies"]) for floor in MALL["floors"]),
             loot={item: [sum(l["qty"] for l in MALL["loot"] if l["item"] == item)] * 2 for item in dict.fromkeys(l["item"] for l in MALL["loot"])},
             scene="starlit_mall", once=True, unveil={"story": "starlit"},
             about="A 1980s shopping mall at the end of Starlit Drive. The neon never went off, and neither did the shoppers."),
        # on the map once you take Sgt. Haroldson's mission (day 7, or from the debug menu)
        # Highway 9 north of Ashby: on the map once you take the Guard's "Road Blockade" (5 days after Fort Road).
        # The map counts the few hundred placed there; the thousands behind the blockade aren't on anyone's map.
        _loc(id="road_blockade", name="Road blockade", icon="road", x=24930, y=16100,
             infected=len(ROAD_BLOCKADE["floors"][0]["enemies"]),
             loot={l["item"]: [l["qty"], l["qty"]] for l in ROAD_BLOCKADE["loot"]},
             scene="road_blockade", once=True, unveil={"story": "road_blockade"},
             about="Highway 9 north of Ashby, jammed solid with burnt-out cars. The dead have gathered round it."),
        # the Department of Energy's hangar in the cliffs under Ravensfell: on the map once you take "Civil War". Nobody's
        # counted on the map: the soldiers come out of the door when you knock
        _loc(id="ravensfell_bunker", name="Ravensfell Bunker", icon="bunker", x=9850, y=9100, infected=0,
             loot={l["item"]: [l["qty"], l["qty"]] for l in RAVENSFELL["loot"]},
             scene="ravensfell_bunker", once=True, unveil={"story": "civil_war"},
             about="A garage door in the cliffs under Ravensfell, up a track nobody's driven in years. Government plates on the trucks."),
        _loc(id="guard_bunker", name="Secret bunker", icon="bunker", x=26550, y=17650,
             infected=sum(len(floor["enemies"]) for floor in BUNKER["floors"]),
             loot={l["item"]: [l["qty"], l["qty"]] for l in BUNKER["loot"] if l["item"] != "radar"},
             scene="guard_bunker", once=True, unveil={"story": "guard_bunker"},
             about="A blast door in the hillside at the end of Fort Road. Four floors of diamond plate going down, and nobody has opened it since."),
        # The Mossbacks, past the mountains on the far west: on the map once the Civil War is over
        _loc(id="cedar_hollow", name="Cedar Hollow", icon="tower", x=-5200, y=16900,
             infected=len(GROVE["floors"][0]["enemies"]),
             loot={l["item"]: [l["qty"], l["qty"]] for l in GROVE["loot"]},
             scene="cedar_hollow", once=True, unveil={"story": "civil_war", "done": True},
             about="A ranger station in the old growth, at the end of a muddy trail. Cedars as wide as a car, moss on everything, and something moving between the trunks."),
        # the fishing town at the end of Route 20: only on the map (and only reachable, by the Guard's helicopter) once you
        # take "The Mossbacks". About 700 infected, the sheriffs and the State Courthouse
        _loc(id="port_alder", name="Port Alder", icon="town", x=-12300, y=21300, infected=len(PORT_ALDER["floors"][0]["enemies"]),
             loot={k: [sum(l["qty"] for l in PORT_ALDER["loot"] if l["item"] == k)] * 2 for k in dict.fromkeys(l["item"] for l in PORT_ALDER["loot"]) if k != "stem_papers"},
             scene="port_alder", once=True, unveil={"story": "mossbacks"}, heli=True,
             about="A fishing town where Route 20 meets the Pacific. Three storeys of brick down Main Street, burnt-out cars, barricades, and the State Courthouse at the top of town. The Guard's helicopter is the only way in."),
        _loc(id="kalama_lookout", name="Kalama lookout", icon="hut", x=-7700, y=11200, infected=2, loot={"cloth": [3, 6], "bread": [2, 4], "stone": [10, 20]},
             unveil={"story": "civil_war", "done": True},
             about="A fire lookout on the shoulder of Mount Kalama. On a clear day you can see all the way home."),
        _loc(id="driftwood_cove", name="Driftwood cove", icon="logs", x=-12400, y=27100, infected=1, loot={"timber": [60, 110], "raw_meat": [1, 4]},
             unveil={"story": "civil_war", "done": True},
             about="A grey beach piled high with bleached driftwood logs, at the end of the coast road."),
    ],
    # the infected cabin, walked in person: 32 x 30 tiles, entered (and left) from the trail at the bottom
    "cabin_woods": {"w": 32, "d": 30, "entry": [16, 27.5], "cabin": [13, 7], "chest": [16, 8.6], "fence": [8, 3, 24, 17], "fence_gaps": [15, 16, 9, 21],
                    "infected_at": [[11, 12], [20, 10], [17, 14], [22, 15], [12, 6]]},
    "valley_biolab": BIOLAB,
    "fleshheart_cave": CAVE,
    "ashby": ASHBY,
    "quarantine_camp": CAMP,
    "starlit_mall": MALL,
    "guard_bunker": BUNKER,
    "road_blockade": ROAD_BLOCKADE,
    "ravensfell_bunker": RAVENSFELL,
    "cedar_hollow": GROVE,
    "port_alder": PORT_ALDER,
}
# the Road Blockade's event (web/template.html Blockade, Horde, Air): the horde that comes through the blockade, the air
# strike that holds it and the landing. Times in seconds from the end of the retreat cutscene; places in tiles.
EXPEDITIONS["road_blockade"]["event"] = {
    "horde": {"total": 4200, "rate": [18, 60], "front": 48, "speed": 1.7, "promote": 11, "corpses": 900},
    "strike": {"length": 118, "jets_every": [7, 11], "bomber_at": [34, 78], "warn": 2.2, "radius": 2.6, "damage": 70, "fling": [6, 11],
               "burn": {"radius": 1.6, "seconds": 7, "dps": 55}, "safe_z": 92},
    "landing": {"at": 118, "roll": 16, "strip": 2.6},
    "pilots_rounds": 26,
}

# Civil War (web/template.html CivilWar): the Department of Energy's three waves out of the Ravensfell garage. Units are
# soldiers in gas masks and helmets with assault rifles, humvees (half of them with a gunner in the turret, who's the
# only one that shoots, and can be shot), APCs (an autocannon, a machine gun, red smoke and troops out of the back) and
# a tank (a heavy shell that lands on a red circle, and a machine gun). armor: the share of bullet damage that gets
# through (rockets and fire go straight through it). Times in seconds, distances in tiles.
EXPEDITIONS["ravensfell_bunker"]["war"] = {
    "waves": [{"soldiers": 8, "humvee": 1},
              {"soldiers": 10, "humvee": 1, "apc": 1},
              {"soldiers": 12, "apc": 1, "tank": 1}],
    "every": 1.1,                                            # a soldier out of the door this often while a wave comes out
    "soldier": {"hp": 150, "speed": 2.3, "range": 9.5, "burst": [3, 5], "gap": .13, "rest": [1.1, 2.2], "damage": [5, 8], "aim": .62, "scale": 1, "stagger": .45},
    "humvee": {"hp": 900, "armor": .45, "speed": 3.2, "gunner": .5, "mg": {"burst": [6, 9], "gap": .1, "rest": [1.4, 2.2], "damage": [6, 9], "range": 12}},
    "apc": {"hp": 1500, "armor": .35, "speed": 2.4, "troops": 4,
            "cannon": {"every": [4.5, 6], "rounds": 3, "gap": .35, "radius": 1.1, "damage": 26, "range": 14},
            "mg": {"burst": [8, 12], "gap": .09, "rest": [1.6, 2.4], "damage": [5, 8], "range": 11}, "smoke": [14, 20]},
    "tank": {"hp": 2600, "armor": .25, "speed": 1.6,
             "shell": {"every": [6.5, 8.5], "warn": 1.7, "radius": 2.5, "damage": 75, "range": 22},
             "mg": {"burst": [10, 14], "gap": .08, "rest": [1.8, 2.6], "damage": [5, 8], "range": 12}},
}

# The Mossbacks (web/template.html Moss): the sheriffs at the State Courthouse, their APCs and the waves of infected the
# shooting draws in. Sheriffs carry six shooters, revolvers and tactical rifles; there are a lot of them. The APCs come
# out when half the first lot are down and shoot only the infected, until the infected eat them. Times in seconds,
# distances in tiles, horde: billboard crowd sizes (Horde), "front" how many of them may be real at once.
EXPEDITIONS["port_alder"]["fight"] = {
    "sheriffs": 30, "reinforce": 18, "inside": [9, 7], "every": .8,
    "sheriff": {"hp": 95, "speed": 2.4, "range": 10, "scale": 1,
                "guns": {"six_shooter": {"damage": [7, 11], "aim": .5, "gap": .55, "burst": [2, 4], "rest": [1.2, 2.2]},
                         "revolver": {"damage": [8, 12], "aim": .52, "gap": .6, "burst": [2, 3], "rest": [1.2, 2.0]},
                         "rifle": {"damage": [9, 14], "aim": .6, "gap": .45, "burst": [1, 3], "rest": [1.4, 2.4]}},
                "mix": ["six_shooter", "six_shooter", "revolver", "revolver", "rifle"], "vs_infected": 2.2},
    "apc": {"hp": 2400, "armor": .3, "speed": 2.2, "mg": {"gap": .09, "range": 15, "kill": .55}, "cannon": {"every": [3.5, 5], "radius": 1.6, "range": 18},
            "nibble": 1.6},
    "horde": {"trickle": [2, 5], "wave1": 360, "wave2": 760, "flood": 520, "front": 46, "promote": 9, "speed": 1.55},
}

# Factions: the other groups out there and how they feel about you, -100 (at war) to +100 (sworn allies). Shown in the
# Oral app. "goodwill" is where each starts; nothing moves it yet, but it's kept in the save (Game.state.factions) so
# quests, trade and raids can later. Bands as in a colony sim: hostile below -10, ally from 75, neutral between.
# allies: who comes along on a joint mission (an expedition whose dungeon names "allies"), looks fixed per person.
FACTIONS = {
    "bands": [[-100, "Hostile", "#e0413a"], [-10, "Neutral", "#5ab8ff"], [75, "Ally", "#34c759"]],
    "list": [
        {"id": "guard", "name": "National Guard", "leader": "Sgt. James Haroldson", "goodwill": 25, "color": "#4a6a3a", "icon": "star",
         "about": "What's left of the state's Guard: a squad, a humvee and a radio. They hold the roads round Ashby and pay in kind."},
        {"id": "raiders", "name": "Road gangs", "leader": "Nobody who'd give a name", "goodwill": -60, "color": "#b2452e", "icon": "skull",
         "about": "Armed bands working the highway. They come for whatever a settlement has the most of."},
        {"id": "drifters", "name": "Drifters", "leader": "Buck", "goodwill": -20, "color": "#c08a3a", "icon": "boot",
         "about": "Loners and small camps out in the woods. Some trade; most just want to be left alone."},
        # met on the Road Blockade: the bomber and strike jets radio in. Hidden from Oral's Factions tab until then.
        {"id": "airforce", "name": "Air Force", "leader": "Capt. Rosa Vance", "goodwill": 25, "color": "#2a6ab0", "icon": "wings", "hidden": True,
         "about": "A heavy bomber and two strike jets, still flying out of somewhere. Short on fuel and runway, never on nerve."},
    ],
    "allies": {
        "haroldson": {"name": "Sgt. James Haroldson", "gender": "male", "rank": "Sgt.", "skin": "#c8946a", "hair": "#6a4a2a", "lead": True},
        "squad": [{"name": "Pvt. Ortega", "gender": "male", "skin": "#b07a52", "hair": "#2a1a12"},
                  {"name": "Spc. Kowalski", "gender": "female", "skin": "#f0c8a8", "hair": "#c89a52"},
                  {"name": "Pfc. Reyes", "gender": "male", "skin": "#8a5a3a", "hair": "#1a120c"}],
        "hp": 220, "regen": 6, "get_up": 12, "weapon": "assault_rifle", "lead_by": 6, "damage": .5,   # they back you up: half damage
        # the bomber's crew (Road Blockade): they climb down once it's landed and pick off what's left; crack shots
        "pilots": [{"name": "Capt. Rosa Vance", "gender": "female", "skin": "#d8a882", "hair": "#3a2418", "role": "Pilot"},
                   {"name": "Lt. Marcus Bell", "gender": "male", "skin": "#7a4e32", "hair": "#141010", "role": "Co-pilot"}],
        "pilot_hp": 260, "pilot_damage": 1.4,
    },
}

# faith buildings: one per settlement, the kind follows your character (Christian: church, Muslim: mosque,
# Sikh: gurdwara, anyone else: community centre). Research happens there. Finishing one brings a newcomer of that faith.
for k, (nm, _, trait, size) in FAITH.items():
    WORK["projects"][k] = {"name": nm, "cost": {"timber": 1000}, "cp": 60, "days": 6, "beds": 0, "size": size, "cat": "community", "faith": trait}
WORK["build_cats"].insert(3, ["community", "Community"])
WORK["faith_names"] = {
    "trait_christian": {"male": ["John", "Peter", "Thomas", "Luke", "Matthew"], "female": ["Grace", "Mary", "Ruth", "Hannah", "Clare"]},
    "trait_muslim": {"male": ["Amir", "Yusuf", "Omar", "Bilal", "Karim"], "female": ["Noor", "Aisha", "Layla", "Samira", "Yasmin"]},
    "trait_sikh": {"male": ["Harpreet", "Gurpreet", "Manjit", "Jaspal", "Arjan"], "female": ["Simran", "Jaspreet", "Amrit", "Navneet", "Kiran"]},
    "trait_atheist": {"male": ["Sam", "Kai", "Ellis", "Jordan", "Max"], "female": ["Alex", "Robin", "Jo", "Frankie", "Wren"]},
}
WORK["faith_greetings"] = {
    "trait_christian": ["Peace be with you, friends.", "I saw the church spire from the road and couldn't walk past it.", "It's a lovely place you've made here. Could I join you?"],
    "trait_muslim": ["As-salamu alaykum.", "I heard there was a mosque out here in the woods and I had to see it for myself.", "You've built something good. Would you let me stay?"],
    "trait_sikh": ["Sat Sri Akal!", "A gurdwara, out here? I followed the flag all the way from the river.", "It's a beautiful place. May I join your settlement?"],
    "trait_atheist": ["Hello there.", "I saw the lights of your community centre and thought, finally, some actual people.", "Nice place you've got. Any room for one more?"],
}
WORK["crops"]["cloth"] = {"name": "Cotton", "days": 3, "yield": [3, 5], "colors": ["#4a8a3a", "#f8f6f0"]}

# Wallpapers and floor sets: bought from the merchant, applied from the Decor tab inside a home.
# The skins themselves are Blender meshes paper_<design>_<room> and floor_<design>_<room>.
DECOR = {}
for d, n in (("stripe", "Aqua stripe"), ("trellis", "Sage trellis"), ("bubbles", "Sky bubbles"), ("pine", "Pine boards")):
    DECOR["wall_" + d] = {"name": n + " wallpaper", "tab": "items", "size": [1, 1], "where": "inside", "decor": "wall", "design": d, "model": "swatch_wall_" + d, "parts": []}
for d, n in (("chequer", "Chequer tiles"), ("parquet", "Oak parquet"), ("hex", "Terracotta hex"), ("carpet", "Aqua carpet")):
    DECOR["floor_" + d] = {"name": n + " floor", "tab": "items", "size": [1, 1], "where": "inside", "decor": "floor", "design": d, "model": "swatch_floor_" + d, "parts": []}
WORK["build_cats"] += [["furniture", "Furniture"], ["decor", "Decor"]]
# exclusive designs: never sold, only earned (Road Blockade): the pilots' barracks set, the Mega Flesh Roller's tumour set
EXCLUSIVE_DECOR = {
    "wall_barracks": {"name": "Barracks wall wrap", "tab": "items", "size": [1, 1], "where": "inside", "decor": "wall", "design": "barracks", "model": "swatch_wall_barracks", "parts": [], "exclusive": True},
    "floor_barracks": {"name": "Barracks floor wrap", "tab": "items", "size": [1, 1], "where": "inside", "decor": "floor", "design": "barracks", "model": "swatch_floor_barracks", "parts": [], "exclusive": True},
    "wall_tumor": {"name": "Tumor wall wrap", "tab": "items", "size": [1, 1], "where": "inside", "decor": "wall", "design": "tumor", "model": "swatch_wall_tumor", "parts": [], "exclusive": True},
    "floor_tumor": {"name": "Tumor floor wrap", "tab": "items", "size": [1, 1], "where": "inside", "decor": "floor", "design": "tumor", "model": "swatch_floor_tumor", "parts": [], "exclusive": True},
}

CABIN_ROOM = {"w": IN_W, "d": IN_D, "door_x": 2.5, "room": "cabin_inside", "door_in": "door", "door_out": "door", "beds": 2, "bg": "#241a14", "decor": "cabin", "mount_off": .06}
HOUSES = {
    "cabin": CABIN_ROOM,
    "log_cabin": {**CABIN_ROOM, "door": [1.5, 5], "start": [o for o in start["inside"]]},
    "brick_house": {"w": 7, "d": 7, "door_x": 3.5, "room": "brick_house_inside", "door_in": "brick_door_in", "door_out": "brick_door", "beds": 4, "bg": "#2a1c18",
                    "door": [2.5, 3.2], "walk": [[2, 3]], "decor": "brick", "mount_off": .02,
                    "start": [{"id": "rug", "x": 2, "z": 3, "rot": 0}, {"id": "bed", "x": 0, "z": 0, "rot": 0}, {"id": "bed", "x": 6, "z": 0, "rot": 0},
                              {"id": "fireplace", "x": 3, "z": 0, "rot": 0}, {"id": "lantern", "x": 1, "z": 0, "rot": 0},
                              {"id": "table", "x": 0, "z": 5, "rot": 1}, {"id": "chair", "x": 1, "z": 5, "rot": 3}, {"id": "chair", "x": 1, "z": 6, "rot": 3}]},
}

out = {
    "note": "Generated by tools/make_game.py. Units are grid tiles; see the docstring for the part format.",
    "tile": 1.2,
    "character_scale": 0.42,
    "outside": {"w": GRID_W, "d": GRID_D, "cabin": {"x": CAB_X, "z": CAB_Z, "w": CAB_W, "d": CAB_D, "door_x": 1.5}},
    "inside": {"w": IN_W, "d": IN_D, "door_x": 2.5},
    # every home you can walk into. w x d: the room inside; door_x: its doorway; beds: the most beds it holds.
    # door: where the front door is on the building's plot (x, z in tiles); walk: plot tiles you can walk on (the path to the door)
    "houses": HOUSES,
    "tabs": [["buildings", "BUILDINGS"], ["food", "FOOD"], ["items", "ITEMS"], ["materials", "MATERIALS"]],
    "resources": RESOURCES,
    "merchant": {
        # Units per lot. Every storable item has a sell rate, with one gold paid per lot.
        "sell_lots": {
            "timber": 50, "stone": 20, "steel": 4, "cloth": 8, "wheat": 12, "potato": 8,
            "carrot": 8, "raw_meat": 6, "lettuce": 12, "corn": 6, "pumpkin": 4,
            "stew": 2, "bread": 3, "cooked_meat": 3,
        },
        # Item, units per lot, price in gold.
        "weapons": [
            ["shotgun", 1, 8], ["revolver", 1, 10], ["cinder", 1, 12],
            ["six_shooter", 1, 14], ["comet", 1, 16], ["arc", 1, 19],
            ["service_pistol", 1, 15], ["sniper_rifle", 1, 18], ["compact_smg", 1, 21],
        ],
        "materials": [["timber", 150, 5], ["stone", 60, 5], ["steel", 15, 10], ["cloth", 24, 5]],
        # Only regular designs enter Marlow's rotation. Quest rewards stay exclusive.
        "walls": [[k, 1, 3] for k, d in DECOR.items() if d["decor"] == "wall"],
        "floors": [[k, 1, 3] for k, d in DECOR.items() if d["decor"] == "floor"],
        "stock": [
            ["timber", 50, 2], ["stone", 20, 2], ["steel", 5, 4], ["cloth", 8, 2],
            ["potato", 8, 2], ["wheat", 12, 2], ["bread", 3, 2],
            ["cooked_meat", 3, 2], ["stew", 2, 3],
            ["lantern", 1, 2], ["chair", 1, 2], ["bed", 1, 4], ["tv", 1, 5],
        ] + [[k, 1, f["buy"]] for k, f in FURNITURE.items() if "buy" in f],
    },
    "work": WORK,
    "time": TIME,
    "combat": COMBAT,
    "groups": GROUPS,
    "factions": FACTIONS,
    "expeditions": EXPEDITIONS,
    "objects": {**OBJECTS, **BLUEPRINTS, **DECOR, **EXCLUSIVE_DECOR},
    "cabin_outside": cabin_outside(),
    "cabin_inside": cabin_inside(),
    "door": door(),
    "tree_kinds": TREE_KINDS,
    "trees": trees,
    "inner_trees": inner,
    "wild": WILD,
    "flowers": flowers,
    "rocks": rocks,      # [x, z, size 1-3, ore vein 0/1]
    "start": start,
    "autosave_defaults": {"enabled": True, "minutes": 5},
    "wallpapers": [["meadow", "Meadow"], ["aquarium", "Aquarium"], ["dewdrops", "Dewdrops"]],
}
p = root / "data" / "game" / "homestead.json"
p.parent.mkdir(parents=True, exist_ok=True)
p.write_text(json.dumps(out, separators=(",", ":")))
print("wrote", p, len(trees), "trees (", inner, "inside the wall )", p.stat().st_size, "bytes")
