"""Civil War: the Ravensfell Bunker, the Department of Energy's hangar cut into the cliffs under Ravensfell. Walked in
person (one floor, outdoors) with the Guard.

You come up the access road from the south onto a concrete apron under a sheer cliff. In the cliff face is a heavy
garage door; a helicopter sits on the pad to the east. The Guard knocks (KNOCK_Z): the Department of Energy answers
with three waves out of the garage, soldiers in gas masks and helmets with humvees, APCs and finally a tank (web/
template.html `CivilWar`). Then the cutscenes: the helicopter, the garage, the weapons crate and the RPG.

Everything north of WALL_Z is the cliff (the rf_cliff model, placed from "decor"): blocked, only to look at. The
garage opening is DOOR (x range) on the WALL_Z line; the hangar bay and the bay behind its barricaded back door are
in the model, past the wall (the cutscenes walk the Guard in there).

Cells: '=' road, '_' shoulder, '.' grass, 'T' trees, 'd' dirt, 'c' concrete.
Props: [model, x, z, quarter turns, w, d, corner, extra yaw (radians, the look only)].
"""
import math
import random

W, D = 40, 62
WALL_Z = 12                       # the cliff face: rows north of it are rock
DOOR = (16, 24)                   # the garage opening, x from..to (centre 20)
ROAD = (18, 22)                   # the access road's lanes
APRON_Z = 34                      # the concrete apron, from the cliff down to here
ENTRY = [20.5, 59.5]
KNOCK_Z = 17                      # the Guard knocks once someone gets this close to the door
HELI = [31.5, 22.5]               # the helicopter's cabin (on the pad), its nose to the north, its cargo door open to the east
CRATE = [34.5, 21.5]              # the crate of bricks by its open door
LINE_Z = 30                       # where the squad falls back to once the shooting starts (cover)


def build_cells():
    c = [["." for _ in range(W)] for _ in range(D)]
    rng = random.Random(512)
    for z in range(D):
        for x in range(W):
            if z < WALL_Z:
                c[z][x] = "c"
            elif z < APRON_Z and 5 <= x <= 35:
                c[z][x] = "c"
            elif ROAD[0] <= x <= ROAD[1]:
                c[z][x] = "="
            elif x in (ROAD[0] - 1, ROAD[1] + 1):
                c[z][x] = "_"
            elif x <= 3 or x >= W - 4:
                c[z][x] = "T"
    for _ in range(30):   # trees and bare dirt either side of the road
        x, z = rng.randrange(4, W - 4), rng.randrange(APRON_Z + 2, D - 4)
        if c[z][x] == "." and abs(x - 20) > 5:
            c[z][x] = "T" if rng.random() < .55 else "d"
    return c


CELLS = build_cells()
SOLID = "T"
PROPS, taken = [], set()


def put(model, x, z, turns=0, w=1, d=1, yaw=0.0):
    ew, ed = (d, w) if turns % 2 else (w, d)
    tiles = [(x + i, z + j) for i in range(ew) for j in range(ed)]
    assert not any(t in taken or CELLS[t[1]][t[0]] in SOLID or t[1] < WALL_Z for t in tiles), (model, x, z)
    taken.update(tiles)
    PROPS.append([model, x, z, turns, w, d, 0, round(yaw, 3)])


def build_props():
    # the DOE's sandbag line across the apron in front of the door, with gaps for the vehicles to come through
    for x in (6, 9, 26):
        put("town_sandbags", x, 20, 0, 2, 1)
    put("town_barrier", 14, 23, 0, 2, 1); put("town_barrier", 24, 23, 0, 2, 1)
    # the helicopter on its pad (it fills the pad), and the crate of bricks by its open door
    put("doe_heli", 30, 17, 0, 3, 11)
    put("coke_crate", int(CRATE[0]), int(CRATE[1]), 0, 1, 1, .3)
    # cover for the squad lower down the apron: concrete barriers and a burnt-out car
    put("town_barrier", 10, 28, 0, 2, 1); put("town_barrier", 16, 29, 0, 2, 1, .1); put("town_barrier", 23, 29, 0, 2, 1, -.08); put("town_barrier", 27, 31, 0, 2, 1)
    put("burnt_car0", 6, 24, 0, 2, 4, .3)
    put("camp_drums", 5, 22, 0, 1, 1)
    put("town_sandbags", 33, 31, 1, 2, 1); put("town_sandbags", 5, 31, 1, 2, 1)
    # the access road: an old checkpoint barrier
    put("town_barrier", ROAD[0] - 3, 44, 0, 2, 1); put("town_barrier", ROAD[1] + 2, 44, 0, 2, 1)


build_props()

LOOT = [
    {"item": "molotov", "qty": 3, "floor": 0, "at": [8.5, 40.5], "label": "OPEN THE SUPPLY CRATE", "model": "supply_crate", "key": "cw_c1"},
    {"item": "cooked_chicken", "qty": 8, "floor": 0, "at": [32.5, 41.5], "label": "OPEN THE SUPPLY CRATE", "model": "supply_crate", "key": "cw_c2"},
]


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
    seen = reachable((int(ENTRY[0]), int(ENTRY[1])), taken)
    for x in range(DOOR[0], DOOR[1]):
        assert (x, WALL_Z) in seen, ("the door can't be reached", x)
    for l in LOOT:
        assert (int(l["at"][0]), int(l["at"][1])) in seen, ("loot unreachable", l["key"])
    return {
        "id": "ravensfell_bunker", "dungeon": True, "theme": "town", "outdoor": True, "version": 1, "town": "road",
        "w": W, "d": D, "floor_h": 1.8, "entry": ENTRY, "stairs": [], "floor_names": ["Ravensfell Bunker"],
        "hw": list(ROAD), "wall_z": WALL_Z, "door": list(DOOR), "knock_z": KNOCK_Z, "heli": HELI, "crate": CRATE, "line_z": LINE_Z,
        "no_north_road": True,
        # the cliff and its hangar, the helipad: only to look at (rf_cliff's origin is the middle of the door on the cliff line)
        "decor": [["rf_cliff", (DOOR[0] + DOOR[1]) / 2, WALL_Z, math.pi], ["rf_cliff_w", (DOOR[0] + DOOR[1]) / 2 + 18, WALL_Z, math.pi],
                  ["rf_cliff_e", (DOOR[0] + DOOR[1]) / 2 - 18, WALL_Z, math.pi], ["rf_bay", (DOOR[0] + DOOR[1]) / 2, WALL_Z - 9.8, math.pi], ["rf_helipad", HELI[0], HELI[1], 0]],
        "exits": [{"floor": 0, "at": ENTRY, "label": "EXTRACT"}],
        "buildings": [], "loot": LOOT, "objective": "cw_rpg", "civil": True,
        "allies": {"faction": "guard", "squad": 3, "free": True},
        "wake": 15, "max_awake": 40,
        "floors": [{"cells": ["".join(r) for r in CELLS], "props": PROPS, "enemies": []}],
    }


RAVENSFELL = make()

if __name__ == "__main__":
    g = [list(r) for r in RAVENSFELL["floors"][0]["cells"]]
    for p in PROPS:
        ew, ed = (p[5], p[4]) if p[3] % 2 else (p[4], p[5])
        for i in range(ew):
            for j in range(ed):
                g[p[2] + j][p[1] + i] = "o"
    for l in LOOT:
        g[int(l["at"][1])][int(l["at"][0])] = "$"
    print("\n".join("".join(r) for r in g))
