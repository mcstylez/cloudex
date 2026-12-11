"""The secret bunker near Ashby: four floors down into a sealed National Guard installation, 1200 infected in all.

Sgt. James Haroldson and three of his soldiers come in with the squad (LAB "allies"): they lead the way to the
objective, the advanced radar on the bottom floor. Laid out from rectangles (rooms, 3-wide corridors) so it reads as
military: diamond-plate floors, steel walls, hazard stripes. Stairs go down: each flight's top floor is the one above.

  1 Motor pool    250 infected. The ramp in from the south, the Guard's humvee in the bay. Old Glory hangs in the
                  briefing room (a unique flag you can take home).
  2 Armory        350 infected. Racks and lockers; an assault rifle in the armory cage.
  3 Containment   300 infected and the thing they were keeping: a rolling ball of flesh (the boss).
  4 Command       300 infected round the operations room and the advanced radar. Take it and the freight lift
                  takes everyone back up to the motor pool.
"""
import math
import random

import dungeon

W, D = 64, 64
FLOOR_H = 1.8
STAIRS = [{"bottom": 1, "top": 0, "x": [31, 33], "z": [8, 14]},
          {"bottom": 2, "top": 1, "x": [52, 54], "z": [40, 46]},
          {"bottom": 3, "top": 2, "x": [9, 11], "z": [12, 18]}]
ENTRY = [32.5, 62.3]
LIFT = [56.5, 9.5]     # the freight lift on the bottom floor, once the radar is out
COUNTS = [250, 350, 300, 300]
MIX = {"base": [("standard", 52), ("crawler", 14), ("sprinter", 18), ("spitter", 9), ("tank", 7)],
       "lab": [("standard", 40), ("crawler", 24), ("spitter", 16), ("tank", 12), ("sprinter", 8)]}
BOSS = {"floor": 2, "kind": "fleshball", "at": [40.5, 28.5], "hp": 9000}
NAMES = ["Motor pool", "Armory", "Containment", "Command"]

# rooms: (x0, z0, x1, z1, kind). Corridors are rooms too ("hall"). Kinds pick the props along the walls.
ROOMS = [
    [(26, 50, 38, 63, "hall"), (12, 34, 52, 52, "bay"), (30, 26, 34, 34, "hall"), (6, 22, 58, 26, "hall"),
     (5, 5, 21, 19, "brief"), (43, 5, 59, 19, "barracks"), (25, 3, 39, 21, "store"), (21, 9, 25, 12, "hall"), (39, 13, 43, 16, "hall"),
     (6, 27, 10, 33, "hall"), (54, 27, 58, 33, "hall")],
    [(26, 18, 38, 24, "hall"), (4, 20, 26, 23, "hall"), (38, 20, 60, 23, "hall"), (4, 4, 22, 17, "armory"), (42, 4, 60, 17, "barracks"),
     (26, 4, 38, 15, "store"), (4, 24, 7, 58, "hall"), (8, 28, 30, 58, "range"), (34, 28, 60, 38, "store"), (44, 34, 60, 58, "hall"),
     (32, 48, 43, 58, "office"), (30, 52, 32, 54, "hall"), (13, 18, 15, 19, "hall"), (49, 18, 51, 19, "hall"), (31, 16, 33, 17, "hall")],
    [(46, 48, 60, 58, "hall"), (24, 16, 58, 40, "cells"), (50, 41, 54, 47, "hall"), (4, 3, 20, 10, "hall"), (4, 20, 22, 36, "lab"),
     (8, 37, 12, 58, "hall"), (13, 46, 44, 58, "lab"), (21, 4, 58, 13, "office"), (14, 11, 18, 19, "hall"), (23, 26, 23, 30, "hall")],
    [(4, 20, 16, 26, "hall"), (17, 22, 44, 26, "hall"), (45, 4, 60, 30, "command"), (20, 4, 40, 18, "office"), (4, 30, 26, 58, "barracks"),
     (30, 30, 60, 58, "store"), (27, 40, 29, 44, "hall"), (41, 8, 44, 12, "hall"), (35, 19, 38, 21, "hall"), (50, 31, 54, 32, "hall")],
]
# flesh grows over containment and seeps up and down from it
FLESH = [0, 4, 18, 8]
PROPS_FOR = {"bay": ["bunker_crate", "bunker_barrels", "bunker_crate"], "brief": ["bunker_desk", "bunker_locker"],
             "barracks": ["bunker_bunk", "bunker_locker", "bunker_bunk"], "store": ["bunker_crate", "bunker_shelf", "bunker_barrels"],
             "armory": ["bunker_rack", "bunker_rack", "bunker_crate"], "range": ["bunker_crate", "bunker_barrels"],
             "office": ["bunker_desk", "bunker_console", "bunker_locker"], "cells": ["bunker_tank", "bunker_crate"],
             "lab": ["bunker_tank", "bunker_console", "bunker_desk"], "command": ["bunker_console", "bunker_console", "bunker_desk"]}

LOOT = [
    {"item": "us_flag", "qty": 1, "floor": 0, "at": [13.5, 5.66], "corner": [1, 1], "label": "TAKE OLD GLORY", "model": "us_flag", "key": "b_flag", "reach": 1.9},  # on the briefing room's north wall, proud of its trim bands
    {"item": "gold", "qty": 12, "floor": 0, "at": [57.5, 17.5], "label": "TAKE GOLD", "key": "b_gold"},
    {"item": "assault_rifle", "qty": 1, "floor": 1, "at": [13.5, 6.5], "label": "TAKE THE ASSAULT RIFLE", "key": "b_rifle"},
    {"item": "cloth", "qty": 20, "floor": 1, "at": [57.5, 6.5], "label": "TAKE CLOTH", "key": "b_cloth"},
    {"item": "radar", "qty": 1, "floor": 3, "at": [53.0, 8.0], "label": "TAKE THE RADAR", "model": "radar", "key": "b_radar", "size": [2, 2], "reach": 2.2},
]


def build_floor(i):
    rng = random.Random(4400 + i)

    def build(room, cells):
        for x0, z0, x1, z1, _ in ROOMS[i]:
            room(x0, z0, x1, z1)
        for s in STAIRS:   # landings round the flights
            (x0, x1), (z0, z1) = s["x"], s["z"]
            if i == s["top"]:
                room(x0 - 2, z0 - 3, x1 + 2, z0 - 1)
            if i == s["bottom"]:
                room(x0 - 2, z1 + 1, x1 + 2, z1 + 4)
        for _ in range(FLESH[i]):   # flesh patches
            cx, cz, r = rng.uniform(4, W - 4), rng.uniform(4, D - 4), rng.uniform(2, 5)
            for z in range(int(cz - r), int(cz + r) + 1):
                for x in range(int(cx - r), int(cx + r) + 1):
                    if 0 < x < W - 1 and 0 < z < D - 1 and cells[z][x] == "." and (x - cx) ** 2 + (z - cz) ** 2 < r * r:
                        cells[z][x] = "~"
    return dungeon.carve_stairs(dungeon.grid(W, D, build), i, STAIRS)


FLOORS = [build_floor(i) for i in range(4)]


def arrival(i):
    if i == 0:
        return ENTRY
    s = next(s for s in STAIRS if s["bottom"] == i)
    return [(s["x"][0] + s["x"][1] + 1) / 2, s["z"][1] + 1.55]


def reachable(cells, start, blocked):
    seen, todo = {start}, [start]
    while todo:
        x, z = todo.pop()
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            p = (x + dx, z + dz)
            if p not in seen and 0 <= p[0] < W and 0 <= p[1] < D and p not in blocked and cells[p[1]][p[0]] in ".~^v":
                seen.add(p)
                todo.append(p)
    return seen


def loot_tiles(l):
    sw, sd = l.get("size", [1, 1])
    if sw > 1 or sd > 1:
        return [(int(l["at"][0] - sw / 2 + .5) + a, int(l["at"][1] - sd / 2 + .5) + b) for a in range(sw) for b in range(sd)]
    return [(int(l["at"][0]), int(l["at"][1]))]


def room_of(i, x, z):
    for r in ROOMS[i]:
        if r[0] <= x <= r[2] and r[1] <= z <= r[3]:
            return r
    return None


def props_for(i, rng, keep):
    """Kit along the walls of each room (never in a corridor), set back so a 2-wide way stays open past it."""
    cells, out, used = FLOORS[i], [], set()
    if i == 0:   # the Guard's humvee, parked in the bay facing the ramp
        out.append(["humvee", 30, 38, 0, 3, 5])
        used |= {(30 + a, 38 + b) for a in range(3) for b in range(5)}
    for z in range(2, D - 2):
        for x in range(2, W - 2):
            r = room_of(i, x, z)
            if not r or r[4] == "hall" or cells[z][x] not in ".~" or (x, z) in used:
                continue
            walls = [(dx, dz) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)) if cells[z + dz][x + dx] == "#"]
            if len(walls) != 1 or any(math.hypot(x + .5 - kx, z + .5 - kz) < 3.5 for kx, kz in keep):
                continue
            dx, dz = walls[0]
            if not all(cells[z - dz * k][x - dx * k] in ".~" for k in (1, 2, 3)):
                continue
            if rng.random() < .3:
                yaw = {(0, -1): 0, (0, 1): 2, (1, 0): 3, (-1, 0): 1}[(dx, dz)]   # back to the wall
                out.append([rng.choice(PROPS_FOR[r[4]]), x, z, yaw, 1, 1])
                used.add((x, z))
    return out


def make():
    rng = random.Random(1776)
    floors = []
    for i in range(4):
        keep = [tuple(arrival(i)), tuple(ENTRY), tuple(LIFT)] + [tuple(l["at"]) for l in LOOT if l["floor"] == i]
        for s in STAIRS:
            cx = (s["x"][0] + s["x"][1] + 1) / 2
            keep += [(cx, s["z"][0] - 1), (cx, s["z"][1] + 1)]
        if i == BOSS["floor"]:
            keep.append(tuple(BOSS["at"]))
        props = props_for(i, rng, keep)
        blocked = {(p[1] + a, p[2] + b) for p in props for a in range(p[4]) for b in range(p[5])}
        lt = {t for l in LOOT if l["floor"] == i for t in loot_tiles(l)}
        start = (int(arrival(i)[0]), int(arrival(i)[1]))
        seen = reachable(FLOORS[i], start, blocked | lt)
        for s in STAIRS:
            if s["top"] == i:
                assert (s["x"][0], s["z"][0] - 1) in seen, ("no way to the stairs down", i)
        for l in LOOT:
            if l["floor"] == i:
                lx, lz = int(l["at"][0]), int(l["at"][1])
                assert any((lx + a, lz + b) in seen for a in (-1, 0, 1, 2) for b in (-1, 0, 1, 2)), ("loot unreachable", l["key"])
        if i == 3:
            assert (int(LIFT[0]), int(LIFT[1])) in seen
        for x0, z0, x1, z1, _ in ROOMS[i]:
            assert any((x, z) in seen for x in range(x0, x1 + 1) for z in range(z0, z1 + 1)), ("room cut off", i, x0, z0)
        spots = sorted(p for p in seen if p not in lt and FLOORS[i][p[1]][p[0]] in ".~"
                       and math.hypot(p[0] + .5 - start[0], p[1] + .5 - start[1]) > 11
                       and all(math.hypot(p[0] + .5 - kx, p[1] + .5 - kz) > 1.5 for kx, kz in keep[1:]))
        rng.shuffle(spots)
        bag = [k for k, n in MIX["lab" if i >= 2 else "base"] for _ in range(n)]
        enemies = [[rng.choice(bag), round(x + rng.uniform(.15, .85), 2), round(z + rng.uniform(.15, .85), 2)]
                   for x, z in (spots[k % len(spots)] for k in range(COUNTS[i]))]
        if i == BOSS["floor"]:
            enemies.append([BOSS["kind"], BOSS["at"][0], BOSS["at"][1]])
        floors.append({"cells": FLOORS[i], "props": props, "enemies": enemies})
    assert sum(len(f["enemies"]) for f in floors) == sum(COUNTS) + 1
    return {
        "id": "guard_bunker", "dungeon": True, "theme": "bunker", "descend": True, "version": 1,
        "w": W, "d": D, "floor_h": FLOOR_H, "entry": ENTRY, "stairs": STAIRS, "floor_names": NAMES,
        "exits": [{"floor": 0, "at": ENTRY, "label": "EXTRACT"},
                  {"floor": 3, "at": LIFT, "label": "RIDE THE LIFT UP", "needs": "b_radar", "model": "bunker_lift"}],
        "loot": LOOT, "boss": BOSS, "objective": "b_radar",
        "allies": {"faction": "guard", "lead": "haroldson", "squad": 3},
        "max_awake": 60, "wake": 13,
        "floors": floors,
    }


BUNKER = make()

if __name__ == "__main__":
    for f, fl in enumerate(BUNKER["floors"]):
        g = [list(r) for r in fl["cells"]]
        for p in fl["props"]:
            for a in range(p[4]):
                for b in range(p[5]):
                    g[p[2] + b][p[1] + a] = "o"
        for l in LOOT:
            if l["floor"] == f:
                g[int(l["at"][1])][int(l["at"][0])] = "$"
        print(NAMES[f], len(fl["enemies"]), "enemies", len(fl["props"]), "props")
        print("\n".join("".join(r) for r in g))
