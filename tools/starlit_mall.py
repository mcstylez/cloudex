"""Starlit Dreams: an overrun 1980s shopping mall at the end of Starlit Drive, east of Ashby. 2250 infected, two floors.

Neon halls in pink, aqua and violet, checkerboard and diamond tile floors, palm trees in planters, a fountain under
a glass atrium you can look down through from the upper floor, and a pair of escalators (stair flights) joining the
two levels. Some shops are packed with the infected, some are eerily quiet; the upper floor's department store is
buried in flesh and crawling with them. The electronics shop upstairs is barricaded shut: tear the barricade down
(it's loud) to reach the Radion on its display stand and the TV behind the counter.

Cells (on top of tools/dungeon.py's '#', '^' and 'v'):
'.' mall tiles (the halls), ',' food court checkerboard, 'a' arcade carpet, 'c' carpet (furniture, toys),
't' shop tiles, 'e' electronics tiles, 'm' cinema carpet, '~' flesh, '-' the atrium void (looks down to the floor
below, solid), 'X' the survivors' barricade (solid until torn down).
Props: [model, x, z, quarter turns, w, d(, 1 = the model's origin is its corner, like home furniture)].
"""
import math
import random

import dungeon

W, D = 96, 72
FLOOR_H = 1.8
ENTRY = [47.5, 67.5]
STAIRS = [{"bottom": 0, "top": 1, "x": [36, 37], "z": [26, 32]},   # the escalators either side of the atrium
          {"bottom": 0, "top": 1, "x": [58, 59], "z": [26, 32]}]
VOID = [40, 26, 55, 41]   # the atrium: open to the floor below


def lower(room):
    room(4, 4, 28, 28, ",")          # food court
    room(12, 29, 20, 29, ","); room(29, 22, 29, 27, ",")
    room(4, 30, 29, 37)              # west hall
    room(30, 22, 65, 45)             # centre court, under the atrium
    room(66, 30, 91, 37)             # east hall
    room(67, 4, 91, 28, "a")         # arcade
    room(75, 29, 82, 29, "a"); room(66, 22, 66, 27, "a")
    room(42, 6, 53, 21)              # north hall
    room(31, 4, 40, 20, "t"); room(41, 10, 41, 14, "t")    # video rental
    room(55, 4, 64, 20, "t"); room(54, 10, 54, 14, "t")    # candy
    room(4, 39, 28, 66, "c"); room(12, 38, 20, 38, "c")    # furniture store
    room(30, 47, 40, 66, "t"); room(41, 52, 41, 56, "t")   # shoes
    room(42, 46, 53, 61)             # south hall
    room(55, 47, 65, 66, "t"); room(54, 52, 54, 56, "t")   # records
    room(67, 39, 91, 66, "t"); room(75, 38, 82, 38, "t")   # fashion
    room(43, 62, 52, 69)             # the entrance


def upper(room):
    room(4, 4, 28, 28, "~"); room(12, 29, 20, 29, "~")     # the department store, buried in flesh
    room(4, 30, 29, 37); room(4, 30, 15, 37, "~")          # west hall, the flesh spilling out into it
    room(30, 22, 65, 45)             # the gallery round the atrium
    room(*VOID, "-")
    room(66, 30, 91, 37)             # east hall
    room(67, 4, 91, 28, "e"); room(75, 29, 82, 29, "X")    # electronics, barricaded
    room(42, 6, 53, 21)              # north hall
    room(31, 4, 40, 20, "t"); room(41, 10, 41, 14, "t")    # beauty
    room(55, 4, 64, 20, "t"); room(54, 10, 54, 14, "t")    # books
    room(4, 39, 28, 61, "c"); room(12, 38, 20, 38, "c")    # toys
    room(30, 47, 40, 61, "t"); room(41, 52, 41, 56, "t")   # sports
    room(42, 46, 53, 61)             # south hall
    room(55, 47, 65, 61, "t"); room(54, 52, 54, 56, "t")   # pets
    room(67, 39, 91, 61, "m"); room(66, 40, 66, 44, "m")   # cinema


FLOORS = [dungeon.carve_stairs(dungeon.grid(W, D, lambda room, cells, f=f: f(room)), i, STAIRS) for i, f in enumerate((lower, upper))]
SOLID = "#X-"

# ---------------------------------------------------------------- props
def row(key, xs, z, t=0, w=1, d=1, corner=0):
    return [[key, x, z, t, w, d] + ([1] if corner else []) for x in xs]


def hall(x0, x1, z, step=6):   # palms and benches down the middle of a long hall
    out = []
    for x in range(x0, x1, step):
        out.append(["mall_palm", x, z, 0, 1, 1])
        if x + 2 + 1 < x1:
            out.append(["mall_bench", x + 2, z, 0, 2, 1])
    return out


COURT = (row("mall_pillar", (33, 62), 24) + row("mall_pillar", (33, 62), 43)
         + row("mall_palm", (31, 64), 30) + row("mall_palm", (31, 64), 37))

PROPS0 = (
    # food court: kiosks along the back, pillars with neon rings, tables
    row("mall_kiosk", (6, 12, 18, 24), 4, 0, 3, 1)
    + row("mall_pillar", (9, 16, 23), 10) + row("mall_pillar", (9, 16, 23), 19)
    + [["mall_table", x, z, 0, 2, 2] for x in (5, 12, 19, 25) for z in (13, 22, 25)]
    + [["mall_trash", 4, 16, 0, 1, 1], ["mall_trash", 28, 16, 0, 1, 1]]
    # the court under the atrium: the fountain, palms reaching up through the glass, benches
    + [["mall_fountain", 46, 32, 0, 4, 4]]
    + row("mall_palm", (41, 54), 27) + row("mall_palm", (41, 54), 40)
    + row("mall_bench", (44, 50), 29, 0, 2, 1) + row("mall_bench", (44, 50), 38, 2, 2, 1)
    + COURT
    + hall(7, 28, 33) + hall(70, 91, 33)
    + row("mall_palm", (43, 52), 9) + row("mall_palm", (43, 52), 15) + [["mall_bench", 47, 12, 0, 2, 1]]
    + row("mall_palm", (43, 52), 48) + row("mall_palm", (43, 52), 55) + row("mall_trash", (43, 52), 60)
    # arcade: cabinets round the walls and back to back down the middle, the prize counter
    + [["mall_arcade%d" % (i % 3), x, 4, 0, 1, 1] for i, x in enumerate(range(68, 91, 2))]
    + [["mall_arcade%d" % ((i + 1) % 3), x, z, t, 1, 1] for z, t in ((12, 2), (13, 0), (19, 2), (20, 0)) for i, x in enumerate(range(70, 89, 2))]
    + [["town_counter3", 84, 26, 0, 3, 1]]
    # video rental and candy
    + [["town_shelf", x, z, 0, 3, 1] for x in (32, 36) for z in (6, 10, 14)] + [["town_counter", 37, 18, 0, 2, 1]]
    + [["town_shelf", x, z, 0, 3, 1] for x in (56, 60) for z in (6, 10, 14)] + [["town_counter", 56, 18, 0, 2, 1]]
    # furniture store: little room sets, real furniture you could take home
    + row("sofa", (5, 22), 41, 0, 2, 1, 1) + row("armchair", (8, 25), 41, 0, 1, 1, 1) + row("coffee_table", (6, 23), 43, 0, 1, 1, 1)
    + row("bed", (5, 7, 22, 24), 47, 0, 1, 2, 1) + row("dresser", (9, 26), 47, 0, 1, 1, 1)
    + row("bookshelf", (5, 6, 7), 52, 0, 1, 1, 1) + row("wardrobe", (22, 25), 52, 0, 2, 1, 1)
    + row("floor_lamp", (5, 9, 27), 56, 0, 1, 1, 1) + row("aquarium", (6,), 56, 0, 2, 1, 1)
    + row("grandfather_clock", (22,), 56, 0, 1, 1, 1) + row("house_plant", (24, 25), 56, 0, 1, 1, 1)
    + row("sofa", (13, 17), 52, 0, 2, 1, 1) + row("armchair", (15,), 55, 2, 1, 1, 1)
    + [["town_counter3", 14, 64, 0, 3, 1]]
    # shoes and records
    + [["town_shelf", x, z, 0, 3, 1] for x in (31, 36) for z in (50, 54, 58, 62)]
    + [["town_shelf", x, z, 0, 3, 1] for x in (57, 61) for z in (50, 54, 58)] + [["town_counter", 62, 64, 0, 2, 1]]
    # fashion: racks in rows
    + [["mall_rack", x, z, 0, 2, 1] for x in (69, 73, 77, 81, 85, 89) for z in (42, 46, 50, 54, 58, 62)]
)

PROPS1 = (
    [["mall_rack", x, z, 1, 2, 1] for x, z in ((7, 8), (14, 12), (22, 7), (9, 20), (19, 22), (25, 16))]
    + COURT + row("mall_bench", (33, 60), 34, 1, 2, 1)
    + hall(18, 28, 33) + hall(70, 91, 33)
    # electronics: a wall of TVs, TVs on show, shelves of stereos, the counter, the Radion's stand
    + row("mall_tvwall", (68, 72, 76, 80, 84, 88), 4, 0, 3, 1)
    + row("tv", (70, 74, 78, 82, 86), 9, 0, 2, 1, 1) + row("tv", (70, 74, 86), 13, 0, 2, 1, 1)
    + row("mall_eshelf", (69, 87), 18, 0, 3, 1) + [["mall_desk", 77, 24, 0, 3, 1], ["mall_pedestal", 84, 22, 0, 1, 1]]
    + row("mall_palm", (43, 52), 9) + row("mall_palm", (43, 52), 15)
    + row("mall_palm", (43, 52), 48) + row("mall_palm", (43, 52), 55)
    # beauty, books, toys, sports, pets
    + [["town_counter3", 32, 6, 0, 3, 1], ["town_counter3", 36, 6, 0, 3, 1], ["town_shelf", 32, 14, 0, 3, 1], ["town_shelf", 36, 14, 0, 3, 1]]
    + [["bookshelf", x, z, 0, 1, 1, 1] for x in range(56, 64) for z in (6, 10, 14)]
    + [["town_shelf", x, z, 0, 3, 1] for x in (6, 22) for z in (42, 46, 50, 54)] + [["town_counter3", 14, 58, 0, 3, 1]]
    + [["town_shelf", x, z, 0, 3, 1] for x in (31, 36) for z in (49, 53)]
    + row("aquarium", (56, 59, 62), 49, 0, 2, 1, 1) + row("aquarium", (56, 59), 54, 0, 2, 1, 1)
    # cinema: rows of seats facing the screen on the north wall
    + [["mall_seats", x, z, 2, 4, 1] for x in (70, 75, 80, 85) for z in (44, 47, 50, 53, 56)]
)

# neon signs: text, the centre of the sign (x, z, height), width, colour
SIGNS = [
    [["FOOD COURT", 16.5, 29.95, 1.3, 4.6, "#ff4fd8"], ["ARCADE", 79, 29.95, 1.3, 3.6, "#3fe8ff"], ["STARLIT VIDEO", 41, 12.5, 1.3, 2.6, "#ffe14a"],
     ["CANDY LAND", 54.95, 12.5, 1.3, 2.6, "#ff7ab8"], ["HOME & HEARTH", 16.5, 38.6, .95, 4.4, "#ffb84a"], ["STEP OUT", 41, 54.5, 1.3, 2.2, "#3fe8ff"],
     ["RECORD WAVE", 55, 54.5, 1.3, 2.4, "#9a7bff"], ["GALAXY FASHION", 78.5, 38.6, .95, 5.2, "#ff4fd8"], ["STARLIT DREAMS", 47.5, 6, 1.45, 6.4, "#3fe8ff"]],
    [["MOONBEAM DEPT.", 16.5, 29.95, 1.3, 4.6, "#9a7bff"], ["NEON CIRCUIT", 78.5, 29.95, 1.3, 4.6, "#3fe8ff"], ["GLAMOUR", 41, 12.5, 1.3, 2.2, "#ff7ab8"],
     ["BOOK NOOK", 54.95, 12.5, 1.3, 2.2, "#ffe14a"], ["TOY PLANET", 16.5, 38.6, .95, 4, "#34c759"], ["SPORTS", 41, 54.5, 1.3, 2.2, "#ff9a3a"],
     ["PET PALACE", 55, 54.5, 1.3, 2.4, "#3fe8ff"], ["STARLIT CINEMA", 66.5, 42.5, 1.3, 2.8, "#ff4fd8"]],
]

# the cinema screen plays whatever the TVs play: [x0, x1] along the north wall of the cinema (z), height
CINEMA = {"floor": 1, "x": [70, 89], "z": 39.08, "y": [.35, 1.6]}

LOOT = [
    {"item": "stew", "qty": 12, "floor": 0, "at": [7.5, 6.6], "label": "TAKE STEW", "model": "town_stew_pot"},
    {"item": "bread", "qty": 15, "floor": 0, "at": [13.5, 6.6], "label": "TAKE BREAD", "model": "town_bread_rack"},
    {"item": "cooked_meat", "qty": 10, "floor": 0, "at": [19.5, 6.6], "label": "TAKE MEAT", "model": "town_crate_meat"},
    {"item": "gold", "qty": 25, "floor": 0, "at": [88.5, 26.5], "label": "TAKE THE PRIZE GOLD"},
    {"item": "lantern", "qty": 2, "floor": 0, "at": [33.5, 18.5], "label": "TAKE LANTERNS"},
    {"item": "sofa", "qty": 1, "floor": 0, "at": [13.5, 62.5], "label": "TAKE A SOFA"},
    {"item": "armchair", "qty": 1, "floor": 0, "at": [16.5, 62.5], "label": "TAKE AN ARMCHAIR"},
    {"item": "floor_lamp", "qty": 2, "floor": 0, "at": [19.5, 62.5], "label": "TAKE LAMPS"},
    {"item": "cloth", "qty": 20, "floor": 0, "at": [38.5, 64.5], "label": "TAKE CLOTH"},
    {"item": "radio", "qty": 1, "floor": 0, "at": [58.5, 64.5], "label": "TAKE A RADIO"},
    {"item": "cloth", "qty": 60, "floor": 0, "at": [88.5, 65.3], "label": "TAKE CLOTH", "model": "town_crate_cloth", "key": "cloth2"},
    {"item": "gold", "qty": 10, "floor": 0, "at": [62.5, 18.5], "label": "TAKE GOLD", "key": "gold2"},
    {"item": "radion", "qty": 1, "floor": 1, "at": [84.5, 22.5], "label": "TAKE THE RADION", "model": "radion", "y": .74, "reach": 1.9},
    {"item": "tv", "qty": 1, "floor": 1, "at": [78.0, 22.5], "label": "TAKE A TV", "model": "tv", "corner": [2, 1], "size": [2, 1]},
    {"item": "gold", "qty": 40, "floor": 1, "at": [6.5, 6.5], "label": "TAKE GOLD", "key": "gold3"},
    {"item": "steel", "qty": 6, "floor": 1, "at": [26.5, 6.5], "label": "TAKE STEEL"},
    {"item": "gold", "qty": 12, "floor": 1, "at": [26.5, 59.5], "label": "TAKE GOLD", "key": "gold4"},
    {"item": "shotgun", "qty": 1, "floor": 1, "at": [38.5, 59.5], "label": "TAKE THE SHOTGUN"},
    {"item": "raw_meat", "qty": 8, "floor": 1, "at": [63.5, 59.5], "label": "TAKE MEAT"},
    {"item": "corn", "qty": 20, "floor": 1, "at": [89.5, 59.5], "label": "TAKE POPCORN"},
    {"item": "gold", "qty": 8, "floor": 1, "at": [62.5, 18.5], "label": "TAKE GOLD", "key": "gold5"},
]
for _l in LOOT:   # every pick-up has its own key (there are several lots of gold and cloth)
    _l["key"] = "m_" + _l.get("key", _l["item"])

# the barricade over the electronics shop door: tear it down (loud: everything near comes running)
BARRICADES = [{"floor": 1, "tiles": [[x, 29] for x in range(75, 83)], "label": "TEAR DOWN THE BARRICADE", "alarm": "barricade"}]
ALARMS = {"barricade": {"radius": 22, "max": 56, "text": "⚠ The barricade crashes down. Every head in the mall turns."}}

# where the infected are: [x0, z0, x1, z1, how many, mix]. Packed shops, quiet shops, and the flesh
MIX = {"mall": [("standard", 58), ("crawler", 12), ("sprinter", 15), ("spitter", 9), ("tank", 6)],
       "flesh": [("standard", 40), ("crawler", 24), ("spitter", 16), ("tank", 12), ("sprinter", 8)],
       "dark": [("standard", 48), ("crawler", 20), ("sprinter", 22), ("spitter", 10)],
       "quiet": [("crawler", 1), ("standard", 1)]}
ZONES = [
    [[4, 4, 28, 28, 260, "mall"], [30, 22, 65, 45, 120, "mall"], [4, 30, 29, 37, 90, "mall"], [66, 30, 91, 37, 90, "mall"],
     [67, 4, 91, 28, 6, "quiet"], [4, 39, 28, 66, 5, "quiet"], [67, 39, 91, 66, 234, "dark"], [42, 6, 53, 21, 60, "mall"],
     [31, 4, 40, 20, 20, "mall"], [55, 4, 64, 20, 20, "mall"], [30, 47, 40, 66, 40, "mall"], [55, 47, 65, 66, 40, "mall"], [42, 46, 53, 61, 15, "mall"]],
    [[4, 4, 28, 28, 570, "flesh"], [4, 30, 15, 37, 60, "flesh"], [30, 22, 65, 45, 80, "mall"], [16, 30, 29, 37, 40, "mall"], [66, 30, 91, 37, 70, "mall"],
     [67, 4, 91, 28, 2, "quiet"], [4, 39, 28, 61, 4, "quiet"], [67, 39, 91, 61, 230, "dark"], [31, 4, 40, 20, 30, "mall"], [55, 4, 64, 20, 30, "mall"],
     [30, 47, 40, 61, 40, "mall"], [55, 47, 65, 61, 40, "mall"], [42, 6, 53, 21, 30, "mall"], [42, 46, 53, 61, 24, "mall"]],
]
COUNT = 2250


def footprint(p):
    m, x, z, t, w, d = p[:6]
    ew, ed = (d, w) if t % 2 else (w, d)
    return [(x + i, z + j) for i in range(ew) for j in range(ed)]


def loot_tiles(l):
    sw, sd = l.get("size", [1, 1])
    if sw > 1 or sd > 1:
        return [(int(l["at"][0] - sw / 2 + .5) + i, int(l["at"][1] - sd / 2 + .5) + j) for i in range(sw) for j in range(sd)]
    return [(int(l["at"][0]), int(l["at"][1]))]


def reachable(cells, start, blocked, through="X"):
    seen, todo = {start}, [start]
    while todo:
        x, z = todo.pop()
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            p = (x + dx, z + dz)
            if p in seen or not (0 <= p[0] < W and 0 <= p[1] < D) or p in blocked:
                continue
            c = cells[p[1]][p[0]]
            if c in "#-" or (c == "X" and "X" not in through):
                continue
            seen.add(p)
            todo.append(p)
    return seen


def make():
    rng = random.Random(1985)
    floors = []
    starts = [(int(ENTRY[0]), int(ENTRY[1])), (36, 24)]
    for f, (cells, props) in enumerate(zip(FLOORS, (PROPS0, PROPS1))):
        blocked = set()
        for p in props:
            for (x, z) in footprint(p):
                assert cells[z][x] not in SOLID + "^v", ("prop in a wall", f, p)
                assert (x, z) not in blocked, ("props overlap", f, p)
                blocked.add((x, z))
        lt = set()
        for l in LOOT:
            if l["floor"] == f:
                for t in loot_tiles(l):
                    assert cells[t[1]][t[0]] not in SOLID, ("loot in a wall", l)
                    lt.add(t)
        seen = reachable(cells, starts[f], blocked | lt)
        for l in LOOT:
            if l["floor"] != f:
                continue
            lx, lz = int(l["at"][0]), int(l["at"][1])
            assert any((lx + dx, lz + dz) in seen for dx in (-1, 0, 1) for dz in (-1, 0, 1)), ("loot unreachable", l["key"])
        for s in STAIRS:   # the escalators can be walked from both ends
            assert (s["x"][0], s["z"][1] + 1) in reachable(FLOORS[0], starts[0], set()) and (s["x"][0], s["z"][0] - 1) in reachable(FLOORS[1], starts[1], set())
        keep = [tuple(ENTRY)] if f == 0 else [((s["x"][0] + s["x"][1] + 1) / 2, s["z"][0] - .5) for s in STAIRS]
        enemies = []
        for x0, z0, x1, z1, n, mix in ZONES[f]:
            spots = sorted(p for p in seen if x0 <= p[0] <= x1 and z0 <= p[1] <= z1 and p not in blocked and p not in lt
                           and cells[p[1]][p[0]] not in "^v" and all(math.hypot(p[0] + .5 - kx, p[1] + .5 - kz) > (12 if f == 0 else 7) for kx, kz in keep))
            assert spots, ("empty zone", f, x0, z0)
            bag = [k for k, w in MIX[mix] for _ in range(w)]
            rng.shuffle(spots)
            for i in range(n):   # packed places hold more than one a tile
                x, z = spots[i % len(spots)]
                enemies.append([rng.choice(bag), round(x + rng.uniform(.15, .85), 2), round(z + rng.uniform(.15, .85), 2)])
        floors.append({"cells": cells, "props": props, "enemies": enemies, "signs": SIGNS[f]})
    assert sum(len(fl["enemies"]) for fl in floors) == COUNT, sum(len(fl["enemies"]) for fl in floors)
    return {
        "id": "starlit_mall", "dungeon": True, "theme": "mall", "version": 1,
        "w": W, "d": D, "floor_h": FLOOR_H, "entry": ENTRY, "stairs": STAIRS, "void": VOID,
        "floor_names": ["Lower level", "Upper level"],
        "exits": [{"floor": 0, "at": ENTRY, "label": "EXTRACT"}],
        "loot": LOOT, "barricades": BARRICADES, "alarms": ALARMS, "cinema": CINEMA,
        "max_awake": 50, "wake": 14,
        "floors": floors,
    }


MALL = make()

if __name__ == "__main__":
    for f, fl in enumerate(MALL["floors"]):
        g = [list(r) for r in fl["cells"]]
        for p in fl["props"]:
            for x, z in footprint(p):
                g[z][x] = "o"
        for l in LOOT:
            if l["floor"] == f:
                g[int(l["at"][1])][int(l["at"][0])] = "$"
        print("\n".join("".join(r) for r in g))
        print(len(fl["enemies"]), "infected")
