"""Cedar Hollow: an old ranger station deep in the Mossbacks rainforest, past the mountains on the far west of the map.
Walked in person (one floor, outdoors). On the map once the Civil War is over (the west opens up).

A muddy trail winds north from the road through old-growth Douglas fir, red cedar, hemlock and moss-hung bigleaf
maple, past fallen nurse logs and sword ferns, to a clearing with the ranger station. The infected wander the
trees. The rangers' stores are in the station and in crates along the trail.

The ground is the Mossbacks' own: deep emerald grass and moss (web/template.html, LAB.biome "cascadia"), and its own
trees (casc_tree0..3 in tools/blender/build_models.py).

Cells: 'T' trees (solid), '.' grass and moss, 'd' the muddy trail, ',' plank floor, '#' building wall.
Props: [model, x, z, quarter turns, w, d, corner, extra yaw (radians, the look only)].
"""
import math
import random

W, D = 44, 60
ENTRY = [22.5, 57.5]
COUNT = 34
STATION = {"id": "ranger_station", "name": "Ranger station", "kind": "house", "rect": [17, 8, 26, 15], "doors": [[21, 15], [22, 15]], "floor": ",",
           "wall": "#8a5a3a", "trim": "#e8dcc0", "roof": ["gable_x", "#3e5a3a"], "front": "s", "height": 2.0, "plate": ["CEDAR HOLLOW RANGER STATION", "#2e5a3a", "#f4ecd8"]}
CLEAR = (12, 4, 31, 21)          # the clearing round the station, x0 z0 x1 z1


def trail_x(z):
    """The trail's middle at row z: it winds as it climbs north to the clearing."""
    return 22 + 5.5 * math.sin(z / 8.5) * min(1, (D - 2 - z) / 8)


LOOT = [
    {"item": "gold", "qty": 30, "floor": 0, "at": [21.5, 10.5], "label": "OPEN THE RANGERS' STRONGBOX", "model": "supply_crate", "key": "ch_box"},
    {"item": "cloth", "qty": 14, "floor": 0, "at": [24.5, 11.5], "label": "OPEN THE SUPPLY CRATE", "model": "supply_crate", "key": "ch_c1"},
    {"item": "raw_meat", "qty": 8, "floor": 0, "at": [9.5, 33.5], "label": "OPEN THE SMOKED SALMON", "model": "supply_crate", "key": "ch_c2"},
    {"item": "timber", "qty": 150, "floor": 0, "at": [33.5, 44.5], "label": "TAKE 150 CEDAR", "model": "town_timber_stack", "size": [2, 2], "key": "ch_t"},
]


def tiles_of(l):
    w, d = l.get("size", [1, 1])
    x, z = int(l["at"][0] - (w - 1) / 2), int(l["at"][1] - (d - 1) / 2)
    return [(x + i, z + j) for i in range(w) for j in range(d)]


def build_cells():
    rng = random.Random(4127)
    c = [["." for _ in range(W)] for _ in range(D)]
    for z in range(D):
        for x in range(W):
            clear = CLEAR[0] <= x <= CLEAR[2] and CLEAR[1] <= z <= CLEAR[3]
            near = abs(x + .5 - trail_x(z)) < 3.2
            if x <= 2 or x >= W - 3 or z <= 1:
                c[z][x] = "T"
            elif not clear and not near and rng.random() < .2:
                c[z][x] = "T"
            if abs(x + .5 - trail_x(z)) < 1.2 and z > CLEAR[3] - 4:
                c[z][x] = "d"
    for z in range(CLEAR[1] + 1, CLEAR[3]):   # the yard in front of the station is trodden to mud
        for x in range(19, 25):
            if z > STATION["rect"][3]:
                c[z][x] = "d"
    x0, z0, x1, z1 = STATION["rect"]
    for z in range(z0, z1 + 1):
        for x in range(x0, x1 + 1):
            c[z][x] = "#" if x in (x0, x1) or z in (z0, z1) else STATION["floor"]
    for dx, dz in STATION["doors"]:
        c[dz][dx] = STATION["floor"]
    for l in LOOT:   # the loot sits in a little open patch
        for x, z in tiles_of(l):
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    if c[z + dz][x + dx] == "T" and 2 < x + dx < W - 3 and z + dz > 1:
                        c[z + dz][x + dx] = "."
    return c


CELLS = build_cells()
SOLID = "T#"
LOOT_TILES = {t for l in LOOT for t in tiles_of(l)}
PROPS, taken = [], set()


def put(model, x, z, turns=0, w=1, d=1, yaw=0.0):
    ew, ed = (d, w) if turns % 2 else (w, d)
    tiles = [(x + i, z + j) for i in range(ew) for j in range(ed)]
    if any(t in taken or t in LOOT_TILES or CELLS[t[1]][t[0]] in SOLID or CELLS[t[1]][t[0]] == "d" for t in tiles):
        return False
    taken.update(tiles)
    PROPS.append([model, x, z, turns, w, d, 0, round(yaw, 3)])
    return True


def build_props():
    rng = random.Random(77)
    # fallen nurse logs lying in the moss, and a few boulders
    logs = 0
    while logs < 9:
        x, z = rng.randrange(4, W - 6), rng.randrange(3, D - 4)
        if put("casc_log", x, z, 0, 3, 1, rng.uniform(-.25, .25)):
            logs += 1
    rocks = 0
    while rocks < 6:
        x, z = rng.randrange(4, W - 4), rng.randrange(3, D - 4)
        if put("rock" + str(rocks % 3), x, z):
            rocks += 1
    # the station's woodpile
    put("town_timber_stack", 27, 13, 0, 2, 2)


build_props()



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
    rng = random.Random(9)
    for l in LOOT:   # nothing else on the loot, and the loot not in the trees
        for t in tiles_of(l):
            assert CELLS[t[1]][t[0]] not in SOLID and t not in taken, ("loot on something", l["key"], t)
    loot_tiles = {t for l in LOOT for t in tiles_of(l)}
    seen = reachable((int(ENTRY[0]), int(ENTRY[1])), taken | loot_tiles)
    for l in LOOT:
        lx, lz = int(l["at"][0]), int(l["at"][1])
        assert any((lx + dx, lz + dz) in seen for dx in (-1, 0, 1) for dz in (-1, 0, 1)), ("loot unreachable", l["key"])
    ok = sorted(p for p in seen if math.hypot(p[0] + .5 - ENTRY[0], p[1] + .5 - ENTRY[1]) > 12)
    rng.shuffle(ok)
    enemies = [["standard", round(x + rng.uniform(.25, .75), 2), round(z + rng.uniform(.25, .75), 2)] for x, z in ok[:COUNT]]
    # sword ferns in the moss (only to look at: you walk through them)
    ferns = []
    for z in range(D):
        for x in range(W):
            if CELLS[z][x] == "." and (x, z) not in taken and (x, z) not in loot_tiles and rng.random() < .17:
                ferns.append(["casc_fern", round(x + rng.uniform(.2, .8), 2), round(z + rng.uniform(.2, .8), 2), round(rng.uniform(0, 6.28), 2)])
    return {
        "id": "cedar_hollow", "dungeon": True, "theme": "town", "outdoor": True, "version": 1, "town": "grove", "biome": "cascadia",
        "w": W, "d": D, "floor_h": 1.8, "entry": ENTRY, "stairs": [], "floor_names": ["The ranger trail"],
        "hw": [-40, -39], "no_north_road": True, "no_south_road": True,
        "decor": ferns,
        "exits": [{"floor": 0, "at": ENTRY, "label": "EXTRACT"}],
        "buildings": [STATION], "loot": LOOT,
        "wake": 10, "max_awake": 24,
        "floors": [{"cells": ["".join(r) for r in CELLS], "props": PROPS, "enemies": enemies}],
    }


GROVE = make()

if __name__ == "__main__":
    g = [list(r) for r in GROVE["floors"][0]["cells"]]
    for p in PROPS:
        g[p[2]][p[1]] = "o"
    for l in LOOT:
        g[int(l["at"][1])][int(l["at"][0])] = "$"
    for e in GROVE["floors"][0]["enemies"]:
        g[int(e[2])][int(e[1])] = "e"
    print("\n".join("".join(r) for r in g))
    print(len(PROPS), "props", len(GROVE["decor"]), "ferns")
