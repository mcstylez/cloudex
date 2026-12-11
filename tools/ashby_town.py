"""Ashby: a small highway town, barricaded and overrun. 116 infected, walked in person (one floor, outdoors).

Highway 9 comes up from the south and becomes Main Street, running north to the church on the town square.
Shops line both sides of Main Street; a side street crosses it with two houses at each end. The survivors
barricaded the whole place (cars, plank walls, sandbags): the ring across the highway has been breached, which is
where the squad comes in, and the alleys between the shops are boarded shut.

Cells (on top of tools/dungeon.py's): '#' a building wall, 'X' barricade, 'T' trees/hedge (solid),
'=' road, '_' pavement, '.' grass, ',' wooden floor, ':' shop tiles, 'c' church stone, 'r' the church's red carpet,
'g' the gas station's concrete forecourt. Buildings are rectangles (walls on their edge cells, doors are gaps),
drawn by the web build with windows, shopfronts, signs and roofs that lift off while you're inside.

Loot: 500 timber stacked in a house, a tactical rifle in a chest at the church altar, the church's statue of Jesus,
food on the shelves of the grocery, bakery, diner and bar, and a giant bowling pin behind a house. The statue and
the pin come home as decorations.
"""
import math
import random

W, D = 64, 74
ENTRY = [31.5, 70.5]
KINDS = [("standard", 60), ("crawler", 12), ("sprinter", 14), ("spitter", 8), ("tank", 6)]
COUNT = 116

# name, kind, rect [x0, z0, x1, z1] (walls on the edges, inclusive), doors (gap cells in the walls), floor cell,
# wall colour, trim colour, roof (kind, colour), sign (text, colours), front: the wall side the shopfront is on
BUILDINGS = [
    {"id": "church", "name": "St Mary's", "kind": "church", "rect": [25, 1, 38, 11], "doors": [[31, 11], [32, 11]], "floor": "c",
     "wall": "#efe6d4", "trim": "#b89a70", "roof": ["gable_z", "#6a4a3e"], "front": "s", "height": 2.7},
    {"id": "grocery", "name": "Ashby Grocery", "kind": "shop", "rect": [15, 17, 25, 26], "doors": [[25, 21], [25, 22]], "floor": ":",
     "wall": "#c8604a", "trim": "#f4ecd8", "roof": ["flat", "#4a4644"], "front": "e", "sign": ["GROCERY", "#2f8a3a", "#ffffff"], "awning": ["#2f8a3a", "#f4f4ec"], "height": 2.3},
    {"id": "diner", "name": "Rosie's Diner", "kind": "shop", "rect": [15, 28, 25, 35], "doors": [[25, 31]], "floor": ":",
     "wall": "#7ac8d8", "trim": "#f4f4f4", "roof": ["flat", "#4a4644"], "front": "e", "sign": ["DINER", "#d8303a", "#fff4d0"], "awning": ["#d8303a", "#f4f4ec"], "height": 2.1},
    {"id": "hardware", "name": "Hardware", "kind": "shop", "rect": [15, 41, 25, 49], "doors": [[25, 45]], "floor": ",",
     "wall": "#b88a5a", "trim": "#5a3a22", "roof": ["flat", "#4a4644"], "front": "e", "sign": ["HARDWARE", "#2a4a7a", "#ffd24a"], "awning": ["#2a4a7a", "#e8e4dc"], "height": 2.3},
    {"id": "pharmacy", "name": "Pharmacy", "kind": "shop", "rect": [15, 51, 25, 58], "doors": [[25, 54]], "floor": ":",
     "wall": "#e8e2d0", "trim": "#2f8a3a", "roof": ["flat", "#4a4644"], "front": "e", "sign": ["PHARMACY", "#ffffff", "#2f8a3a"], "awning": ["#2f8a3a", "#ffffff"], "height": 2.1},
    {"id": "bakery", "name": "Ashby Bakery", "kind": "shop", "rect": [38, 17, 48, 25], "doors": [[38, 21]], "floor": ":",
     "wall": "#f2c8a0", "trim": "#8a4a2a", "roof": ["flat", "#4a4644"], "front": "w", "sign": ["BAKERY", "#8a4a2a", "#fff0d8"], "awning": ["#e87a9a", "#fff4f4"], "height": 2.2},
    {"id": "bar", "name": "Hank's Bar", "kind": "shop", "rect": [38, 27, 48, 35], "doors": [[38, 31]], "floor": ",",
     "wall": "#7a3a32", "trim": "#e8c870", "roof": ["flat", "#3a3634"], "front": "w", "sign": ["HANK'S BAR", "#1a1a1a", "#ffb84a"], "awning": ["#1a3a2a", "#e8c870"], "height": 2.3},
    {"id": "post", "name": "Post Office", "kind": "shop", "rect": [38, 41, 48, 49], "doors": [[38, 44], [38, 45]], "floor": ":",
     "wall": "#a8b8c8", "trim": "#f4f4f4", "roof": ["flat", "#4a4644"], "front": "w", "sign": ["POST OFFICE", "#2a4a9a", "#ffffff"], "awning": ["#2a4a9a", "#d8303a"], "height": 2.2},
    {"id": "kiosk", "name": "Gas & Go", "kind": "shop", "rect": [45, 52, 51, 58], "doors": [[45, 55]], "floor": ":",
     "wall": "#f4f4f0", "trim": "#d8303a", "roof": ["flat", "#d8303a"], "front": "w", "sign": ["GAS & GO", "#d8303a", "#ffffff"], "height": 1.9},
    {"id": "house_nw", "name": "House", "kind": "house", "rect": [3, 27, 11, 34], "doors": [[7, 34]], "floor": ",",
     "wall": "#f4ecd2", "trim": "#ffffff", "roof": ["gable_x", "#3a5a7a"], "front": "s", "height": 1.9},
    {"id": "house_sw", "name": "House", "kind": "house", "rect": [3, 43, 11, 50], "doors": [[7, 43]], "floor": ",",
     "wall": "#c8d8b0", "trim": "#ffffff", "roof": ["gable_x", "#7a3a2a"], "front": "n", "height": 1.9},
    {"id": "house_ne", "name": "House", "kind": "house", "rect": [52, 27, 60, 34], "doors": [[56, 34]], "floor": ",",
     "wall": "#e8c0b0", "trim": "#ffffff", "roof": ["gable_x", "#4a4a52"], "front": "s", "height": 1.9},
    {"id": "house_se", "name": "House", "kind": "house", "rect": [52, 43, 60, 50], "doors": [[56, 43]], "floor": ",",
     "wall": "#f0e0a0", "trim": "#ffffff", "roof": ["gable_x", "#5a3a2a"], "front": "n", "height": 1.9},
]

# survivors' barricades: lines of cells, broken where the highway was forced
BARRICADE_LINES = [
    [(x, 64) for x in range(1, 63) if not 30 <= x <= 33],    # across the south of town, breached at the highway
    [(25, 27)], [(25, 36)], [(25, 40)], [(25, 50)], [(25, z) for z in range(59, 64)],   # the alleys west of Main Street
    [(38, 26)], [(38, 36)], [(38, 40)], [(38, 50)],                                      # and east of it
    [(2, z) for z in range(35, 42)], [(61, z) for z in range(35, 42)],                   # the side street's ends
    [(x, 16) for x in range(3, 14)], [(x, 16) for x in range(50, 61)],                   # behind the houses' yards
]


def build_cells():
    c = [["." for _ in range(W)] for _ in range(D)]
    for z in range(D):
        for x in range(W):
            if x == 0 or z == 0 or x == W - 1 or z == D - 1:
                c[z][x] = "T"

    def fill(x0, z0, x1, z1, m):
        for z in range(z0, z1 + 1):
            for x in range(x0, x1 + 1):
                if 0 < x < W - 1 and 0 < z < D - 1:
                    c[z][x] = m
    fill(26, 12, 37, 72, "_")            # pavements either side of Main Street
    fill(14, 12, 49, 15, "_")            # the town square in front of the church
    fill(29, 12, 34, 72, "=")            # Main Street / Highway 9
    fill(1, 37, 62, 39, "=")             # the side street
    fill(37, 51, 51, 60, "g")            # the gas station forecourt
    for b in BUILDINGS:
        x0, z0, x1, z1 = b["rect"]
        fill(x0, z0, x1, z1, b["floor"])
        for x in range(x0, x1 + 1):
            c[z0][x] = c[z1][x] = "#"
        for z in range(z0, z1 + 1):
            c[z][x0] = c[z][x1] = "#"
        for dx, dz in b["doors"]:
            c[dz][dx] = b["floor"]
    ch = BUILDINGS[0]
    fill(31, 2, 32, 10, "r")             # the aisle
    for line in BARRICADE_LINES:
        for x, z in line:
            c[z][x] = "X"
    # hedges and trees round the church yard and the backs of the yards
    for x in range(1, 25):
        c[1][x] = c[2][x] = "T"
    for x in range(39, 63):
        c[1][x] = c[2][x] = "T"
    return c


CELLS = build_cells()
SOLID = "#XT"

# props: [model, x, z, quarter turns, w, d] (the model sits in the middle of the w x d tiles from x, z, which it blocks)
PROPS = [
    # wrecks and barricades on the street
    ["town_car0", 29, 44, 0, 2, 4], ["town_car1", 33, 22, 2, 2, 4], ["town_car1", 33, 52, 2, 2, 4], ["town_car0", 29, 28, 0, 2, 4],
    ["town_car0", 34, 62, 1, 2, 4], ["town_car1", 26, 61, 1, 2, 4],                     # shoved aside in the breach
    ["town_car1", 9, 36, 1, 2, 4],
    ["town_sandbags", 31, 18, 0, 2, 1], ["town_sandbags", 26, 13, 0, 2, 1], ["town_sandbags", 36, 13, 0, 2, 1],
    ["town_barrier", 29, 33, 0, 2, 1], ["town_barrier", 33, 40, 0, 2, 1], ["town_tyres", 30, 57, 0, 1, 1], ["town_tyres", 35, 47, 0, 1, 1],
    # street furniture
    ["town_lamp", 27, 19, 0, 1, 1], ["town_lamp", 36, 19, 0, 1, 1], ["town_lamp", 27, 33, 0, 1, 1], ["town_lamp", 36, 33, 0, 1, 1],
    ["town_lamp", 27, 47, 0, 1, 1], ["town_lamp", 36, 47, 0, 1, 1], ["town_lamp", 27, 61, 0, 1, 1], ["town_lamp", 36, 61, 0, 1, 1],
    ["town_bench", 27, 24, 1, 2, 1], ["town_bench", 36, 28, 3, 2, 1], ["town_hydrant", 28, 41, 0, 1, 1], ["town_mailbox", 36, 43, 0, 1, 1],
    ["town_trash", 28, 30, 0, 1, 1], ["town_trash", 35, 52, 0, 1, 1], ["town_welcome", 36, 67, 0, 3, 1],
    ["town_pump", 40, 53, 0, 1, 1], ["town_pump", 40, 56, 0, 1, 1], ["town_canopy", 41, 55, 0, 0, 0],
    # the church
    ["town_pew", 27, 4, 0, 3, 1], ["town_pew", 27, 6, 0, 3, 1], ["town_pew", 27, 8, 0, 3, 1],
    ["town_pew", 34, 4, 0, 3, 1], ["town_pew", 34, 6, 0, 3, 1], ["town_pew", 34, 8, 0, 3, 1],
    ["town_altar", 31, 2, 0, 2, 1],
    # shops
    ["town_shelf", 16, 19, 0, 3, 1], ["town_shelf", 16, 22, 0, 3, 1], ["town_counter", 22, 24, 0, 2, 1],
    ["town_booth", 16, 29, 0, 2, 1], ["town_booth", 16, 32, 0, 2, 1], ["town_counter3", 21, 33, 0, 3, 1],
    ["town_shelf", 16, 42, 0, 3, 1], ["town_shelf", 16, 45, 0, 3, 1], ["town_counter", 21, 47, 0, 2, 1],
    ["town_shelf", 16, 52, 0, 3, 1], ["town_shelf", 16, 55, 0, 3, 1], ["town_counter", 21, 56, 0, 2, 1],
    ["town_counter3", 44, 18, 0, 3, 1], ["town_shelf", 44, 23, 2, 3, 1],
    ["town_counter3", 44, 28, 0, 3, 1], ["town_table", 40, 32, 0, 2, 1], ["town_table", 44, 33, 0, 2, 1],
    ["town_counter3", 43, 47, 2, 3, 1], ["town_shelf", 44, 42, 0, 3, 1],
    ["town_shelf", 47, 53, 0, 3, 1], ["town_counter", 48, 56, 1, 2, 1],
    # houses
    ["town_bed", 4, 28, 0, 1, 2], ["town_table", 8, 29, 0, 2, 1], ["town_sofa", 4, 32, 1, 2, 1],
    ["town_bed", 9, 48, 0, 1, 2], ["town_sofa", 4, 44, 1, 2, 1],
    ["town_bed", 53, 28, 0, 1, 2], ["town_table", 57, 29, 0, 2, 1], ["town_sofa", 58, 32, 3, 2, 1],
    ["town_bed", 58, 47, 0, 1, 2], ["town_table", 54, 47, 0, 2, 1],
]

LOOT = [
    {"item": "rifle", "qty": 1, "floor": 0, "at": [34.5, 2.6], "label": "TAKE RIFLE"},
    {"item": "jesus_statue", "qty": 1, "floor": 0, "at": [28.5, 2.6], "label": "TAKE THE STATUE", "model": "statue"},
    {"item": "timber", "qty": 500, "floor": 0, "at": [6, 47], "label": "TAKE 500 TIMBER", "model": "town_timber_stack", "size": [2, 2]},
    {"item": "bowling_pin", "qty": 1, "floor": 0, "at": [56.5, 23.5], "label": "TAKE THE BOWLING PIN", "model": "bowling_pin"},
    {"item": "potato", "qty": 24, "floor": 0, "at": [17.5, 25.3], "label": "TAKE POTATOES", "model": "town_crate_potato"},
    {"item": "carrot", "qty": 18, "floor": 0, "at": [19.5, 25.3], "label": "TAKE CARROTS", "model": "town_crate_carrot"},
    {"item": "corn", "qty": 14, "floor": 0, "at": [17.5, 20.5], "label": "TAKE CORN", "model": "town_crate_corn"},
    {"item": "bread", "qty": 15, "floor": 0, "at": [46.5, 21.5], "label": "TAKE BREAD", "model": "town_bread_rack"},
    {"item": "stew", "qty": 10, "floor": 0, "at": [23.5, 29.5], "label": "TAKE STEW", "model": "town_stew_pot"},
    {"item": "cooked_meat", "qty": 12, "floor": 0, "at": [46.5, 33.5], "label": "TAKE MEAT", "model": "town_crate_meat"},
    {"item": "cloth", "qty": 30, "floor": 0, "at": [19.5, 47.5], "label": "TAKE CLOTH", "model": "town_crate_cloth"},
    {"item": "lantern", "qty": 3, "floor": 0, "at": [49.5, 53.5], "label": "TAKE LANTERNS"},
    {"item": "gold", "qty": 15, "floor": 0, "at": [46.5, 44.5], "label": "TAKE GOLD"},
]


def reachable(start, blocked):
    seen, todo = {start}, [start]
    while todo:
        x, z = todo.pop()
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            p = (x + dx, z + dz)
            if p not in seen and 0 <= p[0] < W and 0 <= p[1] < D and CELLS[p[1]][p[0]] not in SOLID and p not in blocked:
                seen.add(p)
                todo.append(p)
    return seen


def make():
    rng = random.Random(4127)
    blocked = set()
    for m, x, z, t, w, d in PROPS:
        ew, ed = (d, w) if t % 2 else (w, d)
        for i in range(ew):
            for j in range(ed):
                assert CELLS[z + j][x + i] not in SOLID, ("prop in a wall", m, x, z)
                blocked.add((x + i, z + j))
    loot_tiles = set()
    for l in LOOT:
        sw, sd = l.get("size", [1, 1])
        for i in range(sw):
            for j in range(sd):
                t = (int(l["at"][0] - sw / 2 + .5) + i, int(l["at"][1] - sd / 2 + .5) + j) if sw > 1 else (int(l["at"][0]), int(l["at"][1]))
                loot_tiles.add(t)
    seen = reachable((int(ENTRY[0]), int(ENTRY[1])), blocked | loot_tiles)
    for l in LOOT:   # every pick-up has an open tile beside it
        lx, lz = int(l["at"][0]), int(l["at"][1])
        assert any((lx + dx, lz + dz) in seen for dx in (-2, -1, 0, 1, 2) for dz in (-2, -1, 0, 1, 2)), ("loot unreachable", l["item"])
    keep = [tuple(ENTRY)] + [tuple(l["at"]) for l in LOOT]
    cells = [(x, z) for (x, z) in seen if math.hypot(x + .5 - ENTRY[0], z + .5 - ENTRY[1]) > 10 and z < 64
             and all(math.hypot(x + .5 - kx, z + .5 - kz) > 1.5 for kx, kz in keep)]
    cells.sort()
    rng.shuffle(cells)
    inside = [p for p in cells if CELLS[p[1]][p[0]] in ",:cr"]
    outside = [p for p in cells if CELLS[p[1]][p[0]] not in ",:cr"]
    pick = inside[:30] + outside[:COUNT - 30]
    bag = [k for k, n in KINDS for _ in range(n)]
    enemies = [[rng.choice(bag), round(x + rng.uniform(.3, .7), 2), round(z + rng.uniform(.3, .7), 2)] for x, z in pick]
    assert len(enemies) == COUNT
    return {
        "id": "ashby", "dungeon": True, "theme": "town", "outdoor": True, "version": 1,
        "w": W, "d": D, "floor_h": 1.8, "entry": ENTRY, "stairs": [], "floor_names": ["Main Street"],
        "exits": [{"floor": 0, "at": ENTRY, "label": "EXTRACT"}],
        "buildings": BUILDINGS, "loot": LOOT,
        "floors": [{"cells": ["".join(r) for r in CELLS], "props": PROPS, "enemies": enemies}],
    }


ASHBY = make()

if __name__ == "__main__":
    g = [list(r) for r in ASHBY["floors"][0]["cells"]]
    for p in PROPS:
        g[p[2]][p[1]] = "o"
    for l in LOOT:
        g[int(l["at"][1])][int(l["at"][0])] = "$"
    for e in ASHBY["floors"][0]["enemies"]:
        g[int(e[2])][int(e[1])] = "e"
    print("\n".join("".join(r) for r in g))
