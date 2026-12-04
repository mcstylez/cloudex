"""Fleshheart Cave: four floors down into a cave the growth has taken over, 500 infected in all.

Carved from chambers (ellipses) and winding tunnels with a fixed seed, so it's the same cave every time.
Marks on top of the shared cells (tools/dungeon.py): 'G' the sinew gate (the node puzzle opens it),
'P' a plasma vent. Stairs go down: each one's top floor is the one above.

The way down:
  1 The Mouth        80 infected. In from the south, the stairwell down is at the north end.
  2 The Gullet      100 infected. A sinew gate seals the way on. Three nerve nodes pulse in the side
                     caverns; the glyph wall by the stairs shows the order to wake them in. A wrong
                     order resets them and the cave sends more infected. A revolver lies in a chest here.
  3 The Boiling Vein 120 infected. A vent floods the cavern with scalding plasma from the moment you
                     arrive: it creeps over the floor, burns and slows everyone in it (the infected too)
                     until both valves are shut, then it drains away.
  4 The Heart       200 infected round the flesh heart. Shoot the heart (the infected come first): it
                     spews out its gold, a chest of 100 gold, and a root shaft opens to climb out.
Bring everyone home standing (nobody goes down anywhere in the cave) and there's a golden revolver.
"""
import math
import random

import dungeon

W, D = 60, 60
FLOOR_H = 1.8
STAIRS = [{"bottom": 1, "top": 0, "x": [28, 30], "z": [6, 12]},
          {"bottom": 2, "top": 1, "x": [44, 46], "z": [40, 46]},
          {"bottom": 3, "top": 2, "x": [12, 14], "z": [14, 20]}]
ENTRY = [29.5, 57.3]
COUNTS = [80, 100, 120, 200]
KINDS = [("standard", 50), ("crawler", 18), ("sprinter", 15), ("spitter", 10), ("tank", 7)]


def blob(cells, cx, cz, rx, rz, rng, m="."):
    for z in range(int(cz - rz - 2), int(cz + rz + 3)):
        for x in range(int(cx - rx - 2), int(cx + rx + 3)):
            if not (1 <= x < W - 1 and 1 <= z < D - 1):
                continue
            a = math.atan2(z - cz, x - cx)
            wob = 1 + .14 * math.sin(a * 3 + cx) + .09 * math.sin(a * 5 + cz)
            if ((x - cx) / rx) ** 2 + ((z - cz) / rz) ** 2 <= wob * wob:
                cells[z][x] = m


def tunnel(cells, a, b, rng, r=2.2):
    (x0, z0), (x1, z1) = a, b
    n = int(math.hypot(x1 - x0, z1 - z0) * 2) + 1
    bend = rng.uniform(-4, 4)
    for i in range(n + 1):
        t = i / n
        x = x0 + (x1 - x0) * t + math.sin(t * math.pi) * bend * (z1 - z0) / max(1, math.hypot(x1 - x0, z1 - z0))
        z = z0 + (z1 - z0) * t - math.sin(t * math.pi) * bend * (x1 - x0) / max(1, math.hypot(x1 - x0, z1 - z0))
        rr = r + .5 * math.sin(t * 9 + x0)
        for zz in range(int(z - rr - 1), int(z + rr + 2)):
            for xx in range(int(x - rr - 1), int(x + rr + 2)):
                if 1 <= xx < W - 1 and 1 <= zz < D - 1 and (xx + .5 - x) ** 2 + (zz + .5 - z) ** 2 <= rr * rr:
                    cells[zz][xx] = "."


def flesh(cells, rng, amount):
    """Flesh grows in patches over the cave floor."""
    seeds = [(rng.uniform(0, W), rng.uniform(0, D), rng.uniform(3, 7)) for _ in range(amount)]
    for z in range(D):
        for x in range(W):
            if cells[z][x] == "." and any((x - sx) ** 2 + (z - sz) ** 2 < r * r for sx, sz, r in seeds):
                cells[z][x] = "~"


CHAMBERS = [
    # The Mouth
    {"rooms": [(29, 52, 10, 6), (30, 33, 14, 10), (29, 4, 8, 3.5), (11, 40, 8, 7), (48, 23, 8, 9), (14, 17, 7, 6)],
     "links": [((29, 52), (30, 33)), ((30, 33), (29, 6)), ((30, 33), (11, 40)), ((30, 33), (48, 23)), ((11, 40), (14, 17)), ((14, 17), (29, 6))],
     "flesh": 14},
    # The Gullet
    {"rooms": [(29, 18, 9, 5.5), (36, 30, 9, 6), (10, 27, 7, 7), (51, 13, 6, 7), (24, 49, 8, 6), (45, 34, 6, 4.5)],
     "links": [((29, 18), (36, 30)), ((29, 18), (10, 27)), ((29, 18), (51, 13)), ((36, 30), (24, 49)), ((10, 27), (24, 49))],
     "flesh": 16},
    # The Boiling Vein
    {"rooms": [(45, 52, 8, 5), (31, 36, 15, 9), (19, 49, 7, 5), (52, 28, 5, 7), (13, 10, 7, 4), (22, 22, 7, 5)],
     "links": [((45, 52), (31, 36)), ((31, 36), (19, 49)), ((31, 36), (52, 28)), ((31, 36), (22, 22)), ((22, 22), (13, 10))],
     "flesh": 12},
    # The Heart
    {"rooms": [(14, 26, 8, 5), (37, 37, 18, 15), (12, 46, 8, 7), (48, 12, 8, 6), (26, 10, 7, 5)],
     "links": [((14, 26), (37, 37)), ((14, 26), (12, 46)), ((12, 46), (37, 37)), ((37, 37), (48, 12)), ((48, 12), (26, 10)), ((26, 10), (14, 26))],
     "flesh": 26},
]

PUZZLE = {"floor": 1, "gate": [[x, z] for x in range(38, 42) for z in range(34, 35)],
          "nodes": [[10.5, 24.5, "#5ab8ff"], [52.5, 11.5, "#34c759"], [23.5, 51.5, "#ffb020"]],
          "glyph": [31.5, 13.4], "extra": 6}
# the plasma creeps out (rate cells a second) to a tide line that surges and ebbs: at its lowest (cap) there is
# always a dry way round the vein to both valves and the stairs down; at a surge (cap + surge) the crossings
# flood for a few seconds, so you wait for the ebb. Each valve shut pulls the tide back (shrink); both drain it.
PLASMA = {"floor": 2, "vents": [[31, 38]], "valves": [[18.5, 50.5], [53.5, 26.5]], "rate": .5, "cap": 8, "surge": 8, "period": 14,
          "shrink": .6, "burn": 3.5, "enemy_burn": 12, "slow": .6, "drain": 3}
# the bottom floor: a few seconds after you arrive the whole heart chamber comes at you at once, up to `max` on
# their feet at a time (the rest keep pouring in as those fall), faster than usual, spreading out to surround the squad
HORDE = {"floor": 3, "max": 70, "speed": 1.3, "delay": 3, "ring": 1.7}
HEART = {"floor": 3, "at": [38.5, 36.5], "tiles": [[x, z] for x in range(36, 41) for z in range(34, 39)],
         "hp": 1600, "model": "cave_heart", "scale": 1, "opens": "exit", "spew": True}


def build_floor(i):
    rng = random.Random(900 + i)
    spec = CHAMBERS[i]

    def build(room, cells):
        for cx, cz, rx, rz in spec["rooms"]:
            blob(cells, cx, cz, rx, rz, rng)
        for a, b in spec["links"]:
            tunnel(cells, a, b, rng)
        if i == 0:
            tunnel(cells, (29, 52), (29, 58), rng, 2.4)
        flesh(cells, rng, spec["flesh"])
        for s in STAIRS:   # clear round the flights so their landings are open
            (x0, x1), (z0, z1) = s["x"], s["z"]
            if i == s["top"]:
                room(x0 - 2, z0 - 4, x1 + 2, z0 - 1)
            if i == s["bottom"]:
                room(x0 - 2, z1 + 1, x1 + 2, z1 + 4)
        if i == PUZZLE["floor"]:   # the gate seals the only way from the hub to the stairs down
            room(36, 34, 43, 36)
            room(40, 30, 43, 33)
            # the vault round the stairs down (x >= 26, z >= 35) is walled off: the gate is the only way in
            for x in range(25, W):
                cells[34][x] = "#"
            for z in range(34, D):
                cells[z][25] = "#"
            for x, z in PUZZLE["gate"]:
                cells[z][x] = "G"
        if i == PLASMA["floor"]:
            room(16, 11, 20, 18)   # the way from the vein up to the stairwell down
            for x, z in PLASMA["vents"]:
                cells[z][x] = "P"
        if i == HEART["floor"]:
            for x, z in HEART["tiles"]:
                cells[z][x] = "~"
    cells = dungeon.grid(W, D, build)
    return dungeon.carve_stairs(cells, i, STAIRS)


FLOORS = [build_floor(i) for i in range(4)]


def reachable(cells, start):   # cells: rows of strings
    seen, todo = {start}, [start]
    while todo:
        x, z = todo.pop()
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            p = (x + dx, z + dz)
            if p not in seen and 0 <= p[0] < W and 0 <= p[1] < D and cells[p[1]][p[0]] in ".~^vG":
                seen.add(p)
                todo.append(p)
    return seen


def arrival(i):
    if i == 0:
        return ENTRY
    s = next(s for s in STAIRS if s["bottom"] == i)
    return [(s["x"][0] + s["x"][1] + 1) / 2, s["z"][1] + 1.55]


def props_for(i, rng, keep):
    """Stalagmites and glowing pods in the open: never on a path's narrowest cells or near anything that matters."""
    cells, out = FLOORS[i], []
    for z in range(2, D - 2):
        for x in range(2, W - 2):
            if cells[z][x] not in ".~" or any(math.hypot(x + .5 - kx, z + .5 - kz) < 4 for kx, kz in keep):
                continue
            if all(cells[z + dz][x + dx] in ".~" for dx in (-2, -1, 0, 1, 2) for dz in (-2, -1, 0, 1, 2)) and rng.random() < .045:
                out.append([rng.choice(("cave_spire", "cave_spire", "cave_pod", "cave_pillar")), x, z, rng.randrange(4), 1, 1])
    return out


def enemies_for(i, rng, keep, blocked):
    cells, start = FLOORS[i], arrival(i)
    open_cells = [(x, z) for z in range(D) for x in range(W) if cells[z][x] in ".~" and (x, z) not in blocked
                  and math.hypot(x + .5 - start[0], z + .5 - start[1]) > 9 and all(math.hypot(x + .5 - kx, z + .5 - kz) > 1.5 for kx, kz in keep)]
    rng.shuffle(open_cells)
    bag = [k for k, n in KINDS for _ in range(n)]
    out = []
    for x, z in open_cells[:COUNTS[i]]:
        out.append([rng.choice(bag), round(x + rng.uniform(.3, .7), 2), round(z + rng.uniform(.3, .7), 2)])
    assert len(out) == COUNTS[i], (i, len(out))
    return out


def plasma_ok():
    """At low tide there must be a dry way from the arrival to both valves and to the stairs down."""
    from collections import deque
    cells, (vx, vz) = FLOORS[PLASMA["floor"]], PLASMA["vents"][0]
    def bfs(start, ok):
        d, q = {start: 0}, deque([start])
        while q:
            x, z = q.popleft()
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                p = (x + dx, z + dz)
                if p not in d and 0 <= p[0] < W and 0 <= p[1] < D and cells[p[1]][p[0]] in ".~^vGP" and ok(p):
                    d[p] = d[(x, z)] + 1
                    q.append(p)
        return d
    dv = bfs((vx, vz), lambda p: True)
    a = arrival(PLASMA["floor"])
    dry = bfs((int(a[0]), int(a[1])), lambda p: dv.get(p, 99) > PLASMA["cap"] + 1)
    s = next(s for s in STAIRS if s["top"] == PLASMA["floor"])
    for x, z in [(int(v[0]), int(v[1])) for v in PLASMA["valves"]] + [(s["x"][0] + 1, s["z"][1])]:
        assert (x, z) in dry, ("plasma blocks", x, z)


plasma_ok()


def make():
    floors = []
    loot = [{"item": "revolver", "qty": 1, "floor": 1, "at": [8.5, 30.5], "label": "TAKE REVOLVER"},
            {"item": "gold", "qty": 100, "floor": 3, "at": [38.5, 40.6], "label": "TAKE GOLD", "needs": "heart"}]
    for i in range(4):
        rng = random.Random(1300 + i)
        keep = [tuple(arrival(i)), tuple(ENTRY)] + [tuple(l["at"]) for l in loot if l["floor"] == i]
        for s in STAIRS:
            cx = (s["x"][0] + s["x"][1] + 1) / 2
            keep += [(cx, s["z"][0] - 1), (cx, s["z"][1] + 1), (cx, (s["z"][0] + s["z"][1]) / 2)]
        if i == PUZZLE["floor"]:
            keep += [tuple(n[:2]) for n in PUZZLE["nodes"]] + [tuple(PUZZLE["glyph"]), (40, 34), (40, 31)]
        if i == PLASMA["floor"]:
            keep += [tuple(v) for v in PLASMA["valves"]] + [(x + .5, z + .5) for x, z in PLASMA["vents"]]
        if i == HEART["floor"]:
            keep += [(38.5, 36.5), (38.5, 41), (38.5, 44)]
        props = props_for(i, rng, keep + [(x, z) for x in range(36, 42) for z in range(30, 37)] if i == 1 else keep)
        blocked = {(p[1], p[2]) for p in props}
        if i == HEART["floor"]:
            blocked |= {tuple(t) for t in HEART["tiles"]}
        floors.append({"cells": FLOORS[i], "props": props, "enemies": enemies_for(i, rng, keep, blocked)})
        # every floor must be crossable: from where you arrive to the way on (the gate counts as open)
        seen = reachable(FLOORS[i], (int(arrival(i)[0]), int(arrival(i)[1])))
        if i == PUZZLE["floor"]:
            shut = reachable([r.replace("G", "#") for r in FLOORS[i]], (int(arrival(i)[0]), int(arrival(i)[1])))
            s2 = next(s for s in STAIRS if s["top"] == i)
            assert (s2["x"][0], s2["z"][0] - 1) not in shut, "the sinew gate can be walked round"
        for s in STAIRS:
            if s["top"] == i:
                assert (s["x"][0], s["z"][0] - 1) in seen, ("no way to the stairs down", i)
        for l in loot:
            if l["floor"] == i:
                assert (int(l["at"][0]), int(l["at"][1])) in seen, ("loot unreachable", l)
    return {
        "id": "fleshheart_cave", "dungeon": True, "theme": "cave", "descend": True, "version": 1,
        "w": W, "d": D, "floor_h": FLOOR_H, "entry": ENTRY, "stairs": STAIRS,
        "floor_names": ["The Mouth", "The Gullet", "The Boiling Vein", "The Heart"],
        "exits": [{"floor": 0, "at": ENTRY, "label": "EXTRACT"},
                  {"floor": 3, "at": [38.5, 44.5], "label": "CLIMB OUT", "needs": "heart"}],
        "heart": HEART, "puzzle": PUZZLE, "plasma": PLASMA, "horde": HORDE, "loot": loot,
        "reward": {"item": "golden_revolver", "qty": 1},
        "floors": floors,
    }


CAVE = make()

if __name__ == "__main__":
    for i, f in enumerate(CAVE["floors"]):
        g = [list(r) for r in f["cells"]]
        for p in f["props"]:
            g[p[2]][p[1]] = "o"
        for e in f["enemies"]:
            g[int(e[2])][int(e[1])] = "e"
        print(CAVE["floor_names"][i], len(f["enemies"]), "enemies", len(f["props"]), "props")
        print("\n".join("".join(r) for r in g))
