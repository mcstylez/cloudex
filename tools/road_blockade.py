"""Road Blockade: Highway 9 north of Ashby, choked by a jam of burnt-out and abandoned cars. Walked in person
(one floor, outdoors, on the road).

You come up the highway from the south. The first stretch is open road with a few stragglers. Past the Guard's
old sandbag checkpoint the cars start, then the jam: wrecks packed across all four lanes and the verges, a
survivor's improvised hut, and a TV someone wired to a generator in the middle of the road. At the top is the
blockade itself: a wall of burnt-out cars, two deep, right across the highway, with a few gaps. Beyond it the
road runs on north, seen over an invisible wall (WALL_Z): there's more down there than anyone wants to meet.

Crossing TRIGGER_Z starts the event (web/template.html `Blockade`): the Guard sounds the retreat, the horde
comes through the gaps in their thousands, an air strike holds them while a bomber lands on the road behind
you, and then something big rolls out of the north. Only the few hundred placed here are counted on the map.

Cells: 'T' trees, '=' road, '_' road shoulder, '.' grass, 'd' dirt.
Props: [model, x, z, quarter turns, w, d, corner, extra yaw (radians, the look only)].
"""
import math
import random

W, D = 44, 172
ROAD = (17, 26)                  # the four lanes
ENTRY = [22.5, 169.5]
WALL_Z = 15                      # the invisible wall: everything north of this row is only to look at
TRIGGER_Z = 46                   # cross this and it starts
RETREAT = [[11.5, 101.5], [33.5, 101.5]]   # the sandbag nests either side of the road the Guard falls back to
LINE_Z = 22                      # the wall of burnt-out cars (two rows, LINE_Z and LINE_Z + 3)
GAPS = [(14, 15), (21, 22), (30, 31)]   # the gaps in it the horde pours through
RUNWAY = (19, 24)                # the bomber's wheels and belly: no cars here from STOP_Z south
STOP_Z = 68                      # where its nose stops


def build_cells():
    c = [["." for _ in range(W)] for _ in range(D)]
    for z in range(D):
        for x in range(W):
            if x <= 5 or x >= W - 6:
                c[z][x] = "T"
            elif ROAD[0] <= x <= ROAD[1]:
                c[z][x] = "="
            elif x in (ROAD[0] - 1, ROAD[1] + 1):
                c[z][x] = "_"
    rng = random.Random(77)
    for _ in range(40):   # bare dirt on the verges where the cars pulled off
        cx, cz, r = rng.uniform(7, W - 8), rng.uniform(16, D - 6), rng.uniform(1, 2.6)
        for z in range(int(cz - r), int(cz + r) + 1):
            for x in range(int(cx - r), int(cx + r) + 1):
                if 0 <= z < D and c[z][x] == "." and (x - cx) ** 2 + (z - cz) ** 2 < r * r:
                    c[z][x] = "d"
    for _ in range(26):   # a few trees out on the verges
        x, z = rng.randrange(7, W - 7), rng.randrange(WALL_Z + 2, D - 12)
        if c[z][x] == "." and not (ROAD[0] - 3 <= x <= ROAD[1] + 3) and abs(z - LINE_Z) > 4 and z < STOP_Z - 3:   # none where the bomber's wings pass
            c[z][x] = "T"
    return c


CELLS = build_cells()
SOLID = "T"

LOOT = [
    {"item": "tv", "qty": 1, "floor": 0, "at": [24.0, 56.5], "label": "TAKE THE TV", "model": "tv", "corner": [2, 1], "size": [2, 1], "key": "r_tv"},
    # supply crates dotted along the road, dropped from a convoy that never made it
    {"item": "gold", "qty": 20, "floor": 0, "at": [10.5, 138.5], "label": "OPEN THE SUPPLY CRATE", "model": "supply_crate", "key": "r_c1"},
    {"item": "cooked_chicken", "qty": 10, "floor": 0, "at": [35.5, 118.5], "label": "OPEN THE SUPPLY CRATE", "model": "supply_crate", "key": "r_c2"},
    {"item": "cloth", "qty": 20, "floor": 0, "at": [8.5, 84.5], "label": "OPEN THE SUPPLY CRATE", "model": "supply_crate", "key": "r_c3"},
    {"item": "steel", "qty": 25, "floor": 0, "at": [36.5, 72.5], "label": "OPEN THE SUPPLY CRATE", "model": "supply_crate", "key": "r_c4"},
    {"item": "molotov", "qty": 4, "floor": 0, "at": [12.5, 61.5], "label": "OPEN THE SUPPLY CRATE", "model": "supply_crate", "key": "r_c5"},
    {"item": "timber", "qty": 80, "floor": 0, "at": [31.5, 46.5], "label": "OPEN THE SUPPLY CRATE", "model": "supply_crate", "key": "r_c6"},
    {"item": "gold", "qty": 30, "floor": 0, "at": [9.5, 36.5], "label": "OPEN THE SUPPLY CRATE", "model": "supply_crate", "key": "r_c7"},
    {"item": "rifle", "qty": 1, "floor": 0, "at": [35.5, 31.5], "label": "OPEN THE SUPPLY CRATE", "model": "supply_crate", "key": "r_c8"},
]


def tiles_of(l):
    sw, sd = l.get("size", [1, 1])
    if sw == 1 and sd == 1:
        return [(int(l["at"][0]), int(l["at"][1]))]
    return [(int(l["at"][0] - sw / 2 + .5) + i, int(l["at"][1] - sd / 2 + .5) + j) for i in range(sw) for j in range(sd)]


PROPS, taken = [], set()
# room round every crate and the TV: the cars are scattered round them, never on them or boxing them in
RESERVED = {(x + dx, z + dz) for l in LOOT for x, z in tiles_of(l) for dx in (-1, 0, 1) for dz in (-1, 0, 1)}


def put(model, x, z, turns=0, w=2, d=4, yaw=0.0, check=True):
    ew, ed = (d, w) if turns % 2 else (w, d)
    tiles = [(x + i, z + j) for i in range(ew) for j in range(ed)]
    if check and any(t in taken or t in RESERVED or CELLS[t[1]][t[0]] in SOLID for t in tiles):
        return False
    taken.update(tiles)
    PROPS.append([model, x, z, turns, w, d, 0, round(yaw, 3)])
    return True


def burnt(rng):
    return rng.choice(["burnt_car0", "burnt_car1", "burnt_car0", "burnt_car1", "burnt_van"])


def intact(rng):
    return rng.choice(["town_car0", "town_car1", "town_car0", "town_car1", "camp_truck"])


def build_props():
    rng = random.Random(2203)
    # the blockade: two rows of burnt-out cars across the whole width, end to end, a few stacked, gaps left open
    gap = {x for a, b in GAPS for x in range(a, b + 1)}
    for row, z in enumerate((LINE_Z, LINE_Z + 3)):
        x = 6 + row * 2
        while x <= W - 7:
            if x in gap:
                x += 1
                continue
            span = 0
            while x + span <= W - 7 and x + span not in gap and span < 4:
                span += 1
            if span == 4:
                put(rng.choice(["burnt_stack", "burnt_car0", "burnt_car1", "burnt_stack", "burnt_van"]), x, z, 1, 2, 4, rng.uniform(-.06, .06))
            elif span >= 2:
                put("burnt_car0", x, z, 0, 2, 4, rng.uniform(-.1, .1))
            x += span
    # the jam: wrecks and abandoned cars packed in at angles, thinning out to the south
    def scatter(z0, z1, n, burnt_share, verge=.35, strip=False):
        for _ in range(n * 6):
            if n <= 0:
                break
            on_road = rng.random() > verge
            x = rng.randrange(ROAD[0] - 1, ROAD[1] - 1) if on_road else rng.choice([rng.randrange(7, ROAD[0] - 3), rng.randrange(ROAD[1] + 2, W - 9)])
            z = rng.randrange(z0, z1)
            turns = 0 if on_road and rng.random() < .8 else rng.choice([0, 1])
            if strip and (x <= RUNWAY[1] and x + (4 if turns else 2) > RUNWAY[0]):
                continue   # the runway down the middle stays clear for the landing
            m = burnt(rng) if rng.random() < burnt_share else intact(rng)
            if put(m, x, z, turns, 2, 4, rng.uniform(-.35, .35)):
                n -= 1
    # the Guard's armour, parked on the verges behind their checkpoint, facing the blockade: the trucks they fall back to
    assert put("tank", 8, 106, 0, 4, 8, -.06)
    assert put("apc", 31, 107, 0, 3, 8, .05)
    scatter(LINE_Z + 6, 44, 34, .7)
    scatter(44, 62, 28, .5)
    scatter(66, 92, 12, .3, strip=True)
    scatter(108, 150, 8, .15, verge=.6, strip=True)
    # the survivor's hut on the east verge, the TV in the road, a generator and its fuel
    put("road_hut", 30, 50, 0, 4, 3, 0, check=False)
    put("road_generator", 26, 56, 0, 1, 1, .3, check=False)
    put("camp_drums", 27, 56, 0, 1, 1, check=False)
    # the Guard's old checkpoint: sandbag nests either side of the road, barriers on the shoulders
    for x in (9, 12, 31, 34):
        put("town_sandbags", x, 99, 0, 2, 1, check=False)
    for x in (8, 14, 30, 36):
        put("town_sandbags", x, 100, 1, 2, 1, check=False)
    put("town_barrier", ROAD[0] - 2, 103, 0, 2, 1, check=False)
    put("town_barrier", ROAD[1] + 1, 103, 0, 2, 1, check=False)
    # beyond the invisible wall: the road goes on, and so do the wrecks (only to look at)
    for _ in range(40):
        x, z = rng.randrange(7, W - 9), rng.randrange(1, WALL_Z - 4)
        put(burnt(rng) if rng.random() < .6 else intact(rng), x, z, rng.choice([0, 0, 1]), 2, 4, rng.uniform(-.5, .5))


build_props()

def reachable(start, blocked):
    seen, todo = {start}, [start]
    while todo:
        x, z = todo.pop()
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            p = (x + dx, z + dz)
            if p not in seen and 0 <= p[0] < W and WALL_Z <= p[1] < D and CELLS[p[1]][p[0]] not in SOLID and p not in blocked:
                seen.add(p)
                todo.append(p)
    return seen


def make():
    rng = random.Random(4517)
    loot_tiles = {t for l in LOOT for t in tiles_of(l)}
    for l in LOOT:
        for t in tiles_of(l):
            assert CELLS[t[1]][t[0]] not in SOLID, ("loot in the trees", l["key"])
            if l["key"] != "r_tv":
                assert t not in taken, ("loot under a car", l["key"], t)
    seen = reachable((int(ENTRY[0]), int(ENTRY[1])), taken | loot_tiles)
    for l in LOOT:
        lx, lz = int(l["at"][0]), int(l["at"][1])
        assert any((lx + dx, lz + dz) in seen for dx in (-1, 0, 1) for dz in (-1, 0, 1)), ("loot unreachable", l["key"])
    assert any((x, TRIGGER_Z - 1) in seen for x in range(W)), "the trigger line can't be reached"
    assert not any(x <= RUNWAY[1] and x >= RUNWAY[0] for p in PROPS if p[2] + (p[4] if p[3] % 2 else p[5]) > STOP_Z for x in range(p[1], p[1] + (p[5] if p[3] % 2 else p[4]))), "a car on the runway"
    for a, b in GAPS:   # the horde's way in stays open
        assert all((x, LINE_Z) not in taken and (x, LINE_Z + 3) not in taken for x in range(a, b + 1)), ("gap shut", a)
    # the few hundred: a handful on the open road, thicker in the cars, packed up at the blockade
    ok = sorted(p for p in seen if math.hypot(p[0] + .5 - ENTRY[0], p[1] + .5 - ENTRY[1]) > 12)
    rng.shuffle(ok)
    bands = [(110, 160, 12), (80, 110, 26), (60, 80, 44), (WALL_Z + 2, 60, 168)]
    pick = []
    for z0, z1, n in bands:
        cand = [p for p in ok if z0 <= p[1] < z1]
        for x, z in cand[:n]:
            pick.append((x + rng.uniform(.25, .75), z + rng.uniform(.25, .75)))
    enemies = [["standard", round(x, 2), round(z, 2)] for x, z in pick]
    return {
        "id": "road_blockade", "dungeon": True, "theme": "town", "outdoor": True, "version": 1, "town": "road",
        "w": W, "d": D, "floor_h": 1.8, "entry": ENTRY, "stairs": [], "floor_names": ["Highway 9"],
        "hw": list(ROAD), "runway": list(RUNWAY), "stop_z": STOP_Z, "wall_z": WALL_Z, "trigger_z": TRIGGER_Z, "retreat": RETREAT, "line_z": LINE_Z, "gaps": GAPS,
        "exits": [{"floor": 0, "at": ENTRY, "label": "EXTRACT"}],
        "buildings": [], "loot": LOOT, "objective": "r_roller",
        # the Guard comes too: the sergeant and three, doing their own thing (Allies "free" mode)
        "allies": {"faction": "guard", "squad": 3, "free": True},
        "wake": 15, "max_awake": 56,
        "floors": [{"cells": ["".join(r) for r in CELLS], "props": PROPS, "enemies": enemies}],
    }


ROAD_BLOCKADE = make()

if __name__ == "__main__":
    g = [list(r) for r in ROAD_BLOCKADE["floors"][0]["cells"]]
    for p in PROPS:
        ew, ed = (p[5], p[4]) if p[3] % 2 else (p[4], p[5])
        for i in range(ew):
            for j in range(ed):
                g[p[2] + j][p[1] + i] = "o"
    for l in LOOT:
        for t in tiles_of(l):
            g[t[1]][t[0]] = "$"
    for e in ROAD_BLOCKADE["floors"][0]["enemies"]:
        g[int(e[2])][int(e[1])] = "e"
    print("\n".join("".join(r) for r in g))
    print(len(ROAD_BLOCKADE["floors"][0]["enemies"]), "infected,", len(PROPS), "props")
