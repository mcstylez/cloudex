"""Camp Kessler: an army quarantine camp on Highway 9 that was overrun. Walked in person (one floor, outdoors).

The camp sits west of the highway inside a high chain-link fence topped with barbed wire. The checkpoint gate
on the highway side was forced and hangs open. North of the camp's main avenue are the quarantine pens: fenced
squares of tents with narrow fenced runs between them, packed with the people who were held there (tight
spaces and dense crowds of ordinary infected). An inner fence with a few narrow gaps keeps them off the avenue.
South of the avenue are the barracks (a soldier is locked inside), the command post, the armoury shed, the
supply depot, the mess hall and the motor pool.

Two things set off the camp siren, which wakes everything in earshot and sends it at the squad in a rush:
taking the rifles from the shed, and breaking the barracks lock.

Cells: 'F' high chain fence (solid, you can see through it), '#' building wall, 'X' barricade, 'T' trees,
'=' road, '_' road shoulder, 'g' concrete, 'd' packed dirt, '.' grass, ',' wooden floor, ':' tiled floor.
"""
import math
import random

W, D = 62, 72
ENTRY = [52.5, 69.5]
COUNT = 280                      # all ordinary infected: the danger is how many and how close
GATE = [(46, z) for z in range(33, 37)]

BUILDINGS = [
    {"id": "barracks", "name": "Barracks", "kind": "barracks", "rect": [4, 39, 16, 47], "doors": [[10, 39]], "floor": ",",
     "wall": "#8a9470", "trim": "#e8e4d4", "roof": ["gable_x", "#4a5236"], "front": "n", "height": 2.0, "plate": ["BARRACKS B", "#3a4428", "#f4f0e0"]},
    {"id": "hq", "name": "Command post", "kind": "office", "rect": [20, 39, 30, 46], "doors": [[25, 39]], "floor": ":",
     "wall": "#c8c0a8", "trim": "#4a5236", "roof": ["flat", "#5a5a54"], "front": "n", "height": 2.1, "plate": ["COMMAND", "#3a4428", "#f4f0e0"]},
    {"id": "shed", "name": "Armoury shed", "kind": "shed", "rect": [35, 39, 41, 44], "doors": [[38, 39]], "floor": ",",
     "wall": "#6a7452", "trim": "#d8d4c4", "roof": ["gable_x", "#3a4030"], "front": "n", "height": 2.0, "plate": ["ARMOURY", "#8a2a22", "#ffffff"]},
    {"id": "depot", "name": "Supply depot", "kind": "warehouse", "rect": [4, 51, 17, 62], "doors": [[17, 56], [17, 57]], "floor": "g",
     "wall": "#9aa090", "trim": "#4a5236", "roof": ["flat", "#6a6e64"], "front": "e", "height": 2.4, "plate": ["SUPPLY", "#3a4428", "#f4f0e0"]},
    {"id": "mess", "name": "Mess hall", "kind": "office", "rect": [21, 51, 31, 60], "doors": [[26, 51]], "floor": ":",
     "wall": "#b8b098", "trim": "#4a5236", "roof": ["gable_z", "#4a5236"], "front": "n", "height": 2.0, "plate": ["MESS", "#3a4428", "#f4f0e0"]},
]

# the soldier locked in the barracks: always the same person
SURVIVOR = {
    "uid": "camp_reyes", "role": "Soldier", "door": [[10, 39]], "at": [10.5, 44.2], "label": "BREAK THE LOCK", "weapon": "rifle",
    "character": {"uid": "camp_reyes", "name": "Sgt. Cole Reyes", "gender": "male",
                  "traits": ["trait_soldier", "trait_workaholic"], "body": {"height": 1, "width": 1},
                  "features": {"head": {"id": "head_oval", "color": "#c99a76"}, "hair": {"id": "hair_buzz", "color": "#2a2018"},
                               "eyebrows": {"id": "brow_thick", "color": "#2a2018"}, "eyes": {"id": "eye_sharp", "color": "#3a2a1a", "scale": 1},
                               "nose": {"id": "nose_tiny"}, "mouth": {"id": "mouth_straight", "color": "#8a4a3a"},
                               "beard": {"id": "beard_stubblefull", "color": "#2a2018"}, "markings": {"id": "mark_scar_cheek", "color": "#a86a5a"},
                               "hat": {"id": "hat_cap", "color": "#4a5a3a"},
                               "top": {"id": "top_military", "color": "#5a6a3e", "color2": "#3a4428"},
                               "bottom": {"id": "bottom_belted", "color": "#4a5236"}}},
    "locked": ["Who's there? Say something, or I swear...", "The lock's on the outside. They chained us in when the fever started. Get it off!"],
    "rescued": "Took you long enough. Sergeant Reyes, 4th Engineers. That siren's going to bring the whole camp down on us. Move!",
    "story": [
        "They set the camp up in a weekend. Fences, tents, floodlights. The highway was full of people wanting in.",
        "We screened everyone at the gate. Lumps, fever, the hum. Anyone who failed went into the pens to wait for the doctors.",
        "The doctors never came. Then the people in the pens started humming all at once, like a choir.",
        "When the lieutenant got the fever, the others chained the barracks shut with me still inside. I don't blame them.",
        "I heard the fence go down on the third night. After that it was just the siren, over and over, until the power died.",
        "I can build, I can shoot, and I can keep a gate standing. Point me at whatever needs doing.",
    ],
    "told": "Sgt. Cole Reyes told you how Camp Kessler fell.",
    "idle": ["Keep the gate shut at night. Always.", "The pens were the worst of it. I still hear them.", "Good fence you've got. Could be higher."],
}

# the camp siren: wakes everything within `radius` tiles (up to `max` on its feet) and sends it at the squad
ALARMS = {"rifle": {"radius": 30, "max": 72, "text": "⚠ The camp siren wails. Everything in earshot is coming."},
          "survivor": {"radius": 30, "max": 72, "text": "⚠ The lock gives with a bang and the siren starts up. They're coming."}}


def build_cells():
    c = [["." for _ in range(W)] for _ in range(D)]

    def fill(x0, z0, x1, z1, m):
        for z in range(z0, z1 + 1):
            for x in range(x0, x1 + 1):
                if 0 < x < W - 1 and 0 < z < D - 1:
                    c[z][x] = m

    def rect(x0, z0, x1, z1, m):
        for x in range(x0, x1 + 1):
            c[z0][x] = c[z1][x] = m
        for z in range(z0, z1 + 1):
            c[z][x0] = c[z][x1] = m
    for z in range(D):
        for x in range(W):
            if x == 0 or z == 0 or x == W - 1 or z == D - 1:
                c[z][x] = "T"
    fill(50, 1, 55, 70, "=")                 # Highway 9
    fill(49, 1, 49, 70, "_")
    fill(56, 1, 56, 70, "_")
    fill(47, 33, 48, 36, "g")                # the apron from the highway to the gate
    fill(3, 4, 45, 64, "d")                  # inside the wire: packed dirt
    fill(3, 33, 45, 36, "g")                 # the main avenue
    fill(23, 4, 24, 32, "g")                 # a concrete track up between the pens
    fill(35, 50, 45, 63, "g")                # the motor pool
    rect(2, 3, 46, 65, "F")                  # the outer fence
    for x, z in GATE:                        # forced open
        c[z][x] = "g"
    # the quarantine pens: 4 x 2 fenced squares, narrow runs between them, each with one gap
    gaps = {(0, 0): "s", (1, 0): "e", (2, 0): "w", (3, 0): "s", (0, 1): "e", (1, 1): "s", (2, 1): "s", (3, 1): "w"}
    for i, x0 in enumerate([3, 14, 25, 36]):
        for j, z0 in enumerate([4, 16]):
            x1, z1 = x0 + 8, z0 + 9
            rect(x0, z0, x1, z1, "F")
            side = gaps[(i, j)]
            if side == "s":
                for x in (x0 + 4, x0 + 5):
                    c[z1][x] = "d"
            elif side == "e":
                for z in (z0 + 4, z0 + 5):
                    c[z][x1] = "d"
            else:
                for z in (z0 + 4, z0 + 5):
                    c[z][x0] = "d"
    # the inner fence between the pens' yard and the avenue: a few narrow gaps
    for x in range(3, 46):
        if x not in (7, 8, 23, 24, 40, 41):
            c[32][x] = "F"
    for b in BUILDINGS:
        x0, z0, x1, z1 = b["rect"]
        fill(x0, z0, x1, z1, b["floor"])
        rect(x0, z0, x1, z1, "#")
        for dx, dz in b["doors"]:
            c[dz][dx] = b["floor"]
    # sandbag walls the soldiers threw up when the fence went: barricade cells
    for x in range(38, 46):
        if x not in (41, 42):
            c[30][x] = "X"
    for z in range(48, 50):
        c[z][20] = c[z][30] = "X"
    return c


CELLS = build_cells()
SOLID = "#XTF"

# props: [model, x, z, quarter turns, w, d]
PROPS = [
    # the highway: a stalled convoy and the checkpoint
    ["camp_truck", 50, 8, 0, 2, 4], ["camp_truck", 53, 18, 2, 2, 4], ["town_car0", 50, 46, 0, 2, 4], ["town_car1", 54, 52, 2, 2, 4],
    ["camp_truck", 51, 58, 0, 2, 4], ["town_car0", 54, 26, 2, 2, 4],
    ["town_barrier", 50, 31, 0, 2, 1], ["town_barrier", 54, 31, 0, 2, 1], ["town_barrier", 50, 39, 0, 2, 1], ["town_barrier", 54, 39, 0, 2, 1],
    ["camp_booth", 48, 38, 0, 1, 1], ["town_sandbags", 47, 31, 0, 2, 1], ["town_sandbags", 47, 38, 1, 2, 1],
    # watchtowers in the corners and floodlights
    ["camp_tower", 3, 63, 0, 2, 2], ["camp_tower", 43, 62, 0, 2, 2], ["camp_tower", 43, 4, 0, 0, 0],
    ["camp_flood", 22, 35, 0, 0, 0], ["camp_flood", 33, 35, 0, 0, 0], ["camp_flood", 12, 35, 0, 0, 0],
    # the decontamination yard between the pens and the inner fence
    ["camp_tent", 5, 27, 0, 3, 2], ["camp_tent", 15, 28, 0, 3, 2], ["camp_tent", 27, 27, 0, 3, 2], ["camp_tent", 33, 28, 0, 3, 2],
    ["camp_drums", 20, 29, 0, 1, 1], ["camp_drums", 44, 27, 0, 1, 1], ["camp_crate", 10, 30, 0, 1, 1], ["camp_crate", 30, 30, 0, 1, 1],
    # the barracks: bunks down both walls
    ["camp_bunk", 5, 41, 0, 1, 2], ["camp_bunk", 7, 41, 0, 1, 2], ["camp_bunk", 13, 41, 0, 1, 2], ["camp_bunk", 15, 41, 0, 1, 2],
    ["camp_bunk", 5, 44, 0, 1, 2], ["camp_bunk", 7, 44, 0, 1, 2], ["camp_bunk", 13, 44, 0, 1, 2], ["camp_bunk", 15, 44, 0, 1, 2],
    # the command post
    ["town_table", 22, 41, 0, 2, 1], ["town_table", 27, 41, 0, 2, 1], ["town_shelf", 21, 45, 0, 3, 1], ["camp_crate", 29, 45, 0, 1, 1],
    # the depot
    ["camp_crate", 5, 52, 0, 1, 1], ["camp_crate", 6, 52, 0, 1, 1], ["camp_crate", 5, 53, 0, 1, 1], ["camp_crate", 14, 61, 0, 1, 1],
    ["camp_crate", 15, 61, 0, 1, 1], ["town_shelf", 9, 52, 0, 3, 1], ["town_shelf", 5, 61, 0, 3, 1],
    # the mess hall
    ["town_table", 22, 53, 0, 2, 1], ["town_table", 27, 53, 0, 2, 1], ["town_table", 22, 56, 0, 2, 1], ["town_table", 27, 56, 0, 2, 1],
    ["town_counter3", 23, 59, 0, 3, 1], ["town_stew_pot", 28, 59, 0, 1, 1],
    # the motor pool
    ["camp_truck", 36, 52, 0, 2, 4], ["camp_truck", 39, 52, 0, 2, 4], ["camp_drums", 44, 51, 0, 1, 1], ["camp_drums", 44, 52, 0, 1, 1],
    ["camp_drums", 36, 61, 0, 1, 1], ["town_tyres", 42, 57, 0, 1, 1],
]

LOOT = [
    {"item": "rifle", "qty": 3, "floor": 0, "at": [38.5, 41.6], "label": "TAKE 3 RIFLES", "model": "camp_rifle_rack", "size": [2, 1], "alarm": "rifle"},
    {"item": "molotov", "qty": 1, "floor": 0, "at": [41.5, 61.5], "label": "TAKE THE MOLOTOVS", "model": "camp_molotov_crate"},
    {"item": "gold", "qty": 40, "floor": 0, "at": [25.5, 44.3], "label": "TAKE GOLD"},
    {"item": "timber", "qty": 200, "floor": 0, "at": [9, 58], "label": "TAKE 200 TIMBER", "model": "town_timber_stack", "size": [2, 2]},
    {"item": "steel", "qty": 50, "floor": 0, "at": [12.5, 58.5], "label": "TAKE 50 STEEL", "model": "camp_crate_steel"},
    {"item": "stone", "qty": 50, "floor": 0, "at": [14.5, 55.5], "label": "TAKE 50 STONE", "model": "camp_crate_stone"},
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


def tiles_of(l):
    sw, sd = l.get("size", [1, 1])
    if sw == 1 and sd == 1:
        return [(int(l["at"][0]), int(l["at"][1]))]
    return [(int(l["at"][0] - sw / 2 + .5) + i, int(l["at"][1] - sd / 2 + .5) + j) for i in range(sw) for j in range(sd)]


def make():
    rng = random.Random(9031)
    blocked = set()
    for m, x, z, t, w, d in PROPS:
        ew, ed = (d, w) if t % 2 else (w, d)
        for i in range(ew):
            for j in range(ed):
                assert CELLS[z + j][x + i] not in SOLID, ("prop in a wall", m, x, z)
                blocked.add((x + i, z + j))
    loot_tiles = {t for l in LOOT for t in tiles_of(l)}
    for t in loot_tiles:
        assert CELLS[t[1]][t[0]] not in SOLID and t not in blocked, ("loot on something", t)
    door = {tuple(d) for d in SURVIVOR["door"]}
    seen = reachable((int(ENTRY[0]), int(ENTRY[1])), blocked | loot_tiles | door)
    for l in LOOT:
        lx, lz = int(l["at"][0]), int(l["at"][1])
        assert any((lx + dx, lz + dz) in seen for dx in (-2, -1, 0, 1, 2) for dz in (-2, -1, 0, 1, 2)), ("loot unreachable", l["item"])
    for x, z in SURVIVOR["door"]:
        assert (x, z - 1) in seen, "the barracks door can't be reached"
    # every pen can be walked into
    for x0 in (3, 14, 25, 36):
        for z0 in (4, 16):
            assert (x0 + 4, z0 + 4) in seen, ("pen shut", x0, z0)
    keep = [tuple(ENTRY)] + [tuple(l["at"]) for l in LOOT] + [tuple(SURVIVOR["at"])]
    ok = [(x, z) for (x, z) in seen if math.hypot(x + .5 - ENTRY[0], z + .5 - ENTRY[1]) > 11
          and all(math.hypot(x + .5 - kx, z + .5 - kz) > 1.5 for kx, kz in keep)]
    ok.sort()
    rng.shuffle(ok)

    def zone(f):
        return [p for p in ok if f(*p)]
    pens = zone(lambda x, z: 4 <= z <= 25 and 3 <= x <= 44 and not (x in (12, 13, 23, 24, 34, 35) or z in (14, 15)))
    runs = zone(lambda x, z: 4 <= z <= 31 and (x in (12, 13, 23, 24, 34, 35, 45) or z in (14, 15) or z >= 26))
    south = zone(lambda x, z: 33 <= z <= 64 and 3 <= x <= 45 and not (4 <= x <= 16 and 39 <= z <= 47))   # nobody in the locked barracks
    road = zone(lambda x, z: x >= 47)
    # pens packed (two to a tile in places), the runs and yard crowded, the rest thinner
    pick = []
    for i in range(176):
        x, z = pens[i % len(pens)]
        pick.append((x + rng.uniform(.15, .85), z + rng.uniform(.15, .85)))
    for x, z in runs[:44] + south[:40] + road[:20]:
        pick.append((x + rng.uniform(.3, .7), z + rng.uniform(.3, .7)))
    assert len(pick) == COUNT, len(pick)
    enemies = [["standard", round(x, 2), round(z, 2)] for x, z in pick]
    return {
        "id": "quarantine_camp", "dungeon": True, "theme": "town", "outdoor": True, "version": 1, "town": "camp",
        "w": W, "d": D, "floor_h": 1.8, "entry": ENTRY, "stairs": [], "floor_names": ["Quarantine zone"],
        "exits": [{"floor": 0, "at": ENTRY, "label": "EXTRACT"}],
        "gate_sign": [46.66, 31.2], "buildings": BUILDINGS, "loot": LOOT, "survivor": SURVIVOR, "alarms": ALARMS,
        # a crowd: more of them up at once, and the siren's horde rushes like the cave's
        "wake": 14, "max_awake": 64, "horde": {"floor": -1, "speed": 1.05, "ring": 2.2},
        "floors": [{"cells": ["".join(r) for r in CELLS], "props": PROPS, "enemies": enemies}],
    }


CAMP = make()

if __name__ == "__main__":
    g = [list(r) for r in CAMP["floors"][0]["cells"]]
    for p in PROPS:
        if p[4]:
            g[p[2]][p[1]] = "o"
    for l in LOOT:
        g[int(l["at"][1])][int(l["at"][0])] = "$"
    for e in CAMP["floors"][0]["enemies"]:
        g[int(e[2])][int(e[1])] = "e"
    print("\n".join("".join(r) for r in g))
