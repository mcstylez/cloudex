"""The Mossbacks: Port Alder, the fishing town where Route 20 meets the Pacific, walked in person with the Guard.
Reached only by the Guard's helicopter (the "The Mossbacks" mission), which sets the squad down on the car park at
the south end of town.

Main Street runs north from the landing zone between two long blocks of three-storey brick businesses (shops below,
offices and flats above), crossed by 2nd Street and, at the top, State Street. Houses sit off the side streets. The
whole town is barricaded and burnt out: wrecks on every street, planks over the alleys, and about 700 infected.
At the top of Main Street, across State Street, is the State Courthouse: a white stone giant with a portico, steps
and a dome (the court_house model), its plaza walled off with the sheriffs' sandbags. The sheriffs ambush the squad
there; what follows (APCs, the waves, the alley breach) is web/template.html `Moss`.

Three floors: 0 the town (outdoors), 1 the courthouse's ground floor (rotunda, courtroom, offices), 2 its second
floor (records and the chief clerk's office, where the papers and the computer are). Floor 1 is reached through the
front doors in a cutscene, floor 2 by the stair in the east wing; the way out is the back door on floor 1, onto
the rear lawn, where the helicopter comes in (floor 0 again, in the last cutscene).

Cells: '#' a building wall (or the courthouse, solid), 'X' barricade, 'T' trees, '=' road, '_' pavement,
'.' grass, ',' wooden floor, ':' shop tiles, 'c' stone paving, 'g' the car park's concrete, '^'/'v' the stair.
Props: [model, x, z, quarter turns, w, d, corner, extra yaw].
"""
import math
import random

import dungeon

W, D = 76, 150
FLOOR_H = 1.8
ENTRY = [37.5, 140.5]                 # off the helicopter on the car park
HELI = [37.5, 135.0]                  # where it sets down (its cabin, nose north)
COURT = [21, 9, 54, 24]               # the courthouse (solid on the street floor)
DOOR = [36, 39]                       # its front doors, x, on the south wall (z = 24)
STEPS = [30, 25, 45, 28]              # the steps up to the portico
LINE_Z = 31                           # the sheriffs' sandbag line across the plaza
AMBUSH_Z = 48                         # anyone this far up Main Street and the sheriffs come out
ALLEY_GATE = [[11, z] for z in range(27, 31)]   # the barricade across Court Alley, west off the plaza: the infected break it
APC_BAYS = [[16.5, 12.0], [59.5, 12.0]]          # the sheriffs' APCs, parked in the alleys beside the courthouse
APC_STOPS = [[17.5, 29.5], [58.5, 29.5]]         # where they roll out to, either side of the plaza
REAR = [37.5, 4.5]                    # the rear lawn, where the helicopter picks everyone up
STAIRS = [{"bottom": 1, "top": 2, "x": [48, 50], "z": [13, 19]}]
NAMES = ["Port Alder", "State Courthouse", "Courthouse · Second floor"]
INSIDE = [37.5, 22.3]                 # where the squad comes in on the ground floor (inside the front doors)
BACK = [37.5, 10.6]                   # the back door, on the ground floor
COUNT = 700
KINDS = [("standard", 62), ("crawler", 10), ("sprinter", 16), ("spitter", 6), ("tank", 6)]

# the businesses: three storeys of brick down both sides of Main Street, a shop on each ground floor
SHOPS = [("PORT ALDER HARDWARE", "#2a4a7a", "#ffd24a", "#a2523e"), ("SALMON CANNERY OUTLET", "#2a6a7a", "#ffffff", "#8a4a3a"),
         ("ALDER BANK", "#1a3a2a", "#e6c46a", "#c8c0a8"), ("PACIFIC TV & RADIO", "#d8303a", "#ffffff", "#7a5a4a"),
         ("THE ANCHOR DINER", "#1a5aa0", "#fff4d0", "#b87a5a"), ("JEWELLERS", "#2a1a3a", "#ffd87a", "#e0d4bc"),
         ("GENERAL STORE", "#3a6a2a", "#ffffff", "#9a5a3e"), ("PHARMACY", "#ffffff", "#2f8a3a", "#d8cfbc"),
         ("HOTEL ALDER", "#5a1a2a", "#f2d08a", "#8a3a32"), ("PAWN & GOLD", "#1a1a1a", "#ffc84a", "#6a5a52"),
         ("BAKERY", "#8a4a2a", "#fff0d8", "#e8b896"), ("GROCERY", "#2f8a3a", "#ffffff", "#b4583e")]
TRIMS = ["#f4ecd8", "#e8e0cc", "#ffffff", "#d8cdb4"]


def blocks():
    out = []
    rows = [(42, 51), (53, 62), (64, 72), (81, 90), (92, 101), (103, 113)]
    k = 0
    for side, (x0, x1), front, door_x in (("w", (18, 30), "e", 30), ("e", (45, 57), "w", 45)):
        for z0, z1 in rows:
            name, bg, fg, wall = SHOPS[k % len(SHOPS)]
            mid = (z0 + z1) // 2
            out.append({"id": "shop%d" % k, "name": name.title(), "kind": "shop", "rect": [x0, z0, x1, z1], "doors": [[door_x, mid], [door_x, mid + 1]],
                        "floor": ":" if k % 3 else ",", "wall": wall, "trim": TRIMS[k % 4], "roof": ["flat", "#4a4644"], "front": front,
                        "sign": [name, bg, fg], "awning": [bg, "#f4f4ec"], "height": 2.3, "storeys": 3})
            k += 1
    return out


HOUSES = [
    {"id": "house_w1", "rect": [2, 44, 10, 51], "doors": [[6, 44]], "front": "n", "wall": "#f4ecd2", "roof": "#3a5a7a"},
    {"id": "house_w2", "rect": [2, 55, 10, 62], "doors": [[10, 58]], "front": "e", "wall": "#c8d8b0", "roof": "#7a3a2a"},
    {"id": "house_w3", "rect": [2, 82, 10, 89], "doors": [[6, 82]], "front": "n", "wall": "#e8c0b0", "roof": "#4a4a52"},
    {"id": "house_w4", "rect": [2, 94, 10, 101], "doors": [[10, 97]], "front": "e", "wall": "#f0e0a0", "roof": "#5a3a2a"},
    {"id": "house_e1", "rect": [65, 44, 73, 51], "doors": [[69, 44]], "front": "n", "wall": "#dce8f0", "roof": "#6a3a2a"},
    {"id": "house_e2", "rect": [65, 55, 73, 62], "doors": [[65, 58]], "front": "w", "wall": "#f4d8c8", "roof": "#3a4a3a"},
    {"id": "house_e3", "rect": [65, 82, 73, 89], "doors": [[69, 82]], "front": "n", "wall": "#e4e4d4", "roof": "#7a4a2a"},
    {"id": "house_e4", "rect": [65, 94, 73, 101], "doors": [[65, 97]], "front": "w", "wall": "#c8b8d8", "roof": "#3a3a4a"},
]
# off Main Street at the south end, either side of the car park: the gas station and St Peter's (the fishermen's church)
EXTRA = [
    {"id": "gas", "name": "Alder Gas & Go", "kind": "shop", "rect": [4, 121, 14, 129], "doors": [[14, 125], [14, 126]], "floor": ":", "wall": "#f4ecd8",
     "trim": "#c8302a", "roof": ["flat", "#4a4644"], "front": "e", "sign": ["ALDER GAS & GO", "#c8302a", "#ffffff"], "awning": ["#c8302a", "#f4f4ec"], "height": 2.1},
    {"id": "church", "name": "St Peter's", "kind": "church", "rect": [58, 118, 70, 130], "doors": [[63, 130], [64, 130]], "floor": "c", "label": "ST PETER'S",
     "wall": "#efe6d4", "trim": "#b89a70", "roof": ["gable_z", "#3a4a5a"], "front": "s", "height": 2.7},
]
BUILDINGS = blocks() + [{**h, "name": "House", "kind": "house", "floor": ",", "trim": "#ffffff", "roof": ["gable_x", h["roof"]], "height": 1.9} for h in HOUSES] + EXTRA


def street_floor():
    c = [["." for _ in range(W)] for _ in range(D)]

    def fill(x0, z0, x1, z1, m):
        for z in range(max(0, z0), min(D - 1, z1) + 1):
            for x in range(max(0, x0), min(W - 1, x1) + 1):
                c[z][x] = m
    for z in range(D):
        for x in range(W):
            if x == 0 or z == 0 or x == W - 1 or z == D - 1:
                c[z][x] = "T"
    fill(1, 1, 12, 26, "T"); fill(63, 1, 74, 33, "T")              # woods behind the courthouse's corners
    fill(13, 9, 20, 24, "_"); fill(55, 9, 62, 24, "_")              # the alleys either side of it (the APCs' bays)
    fill(13, 1, 62, 8, ".")                                         # the rear lawn
    fill(30, 2, 45, 8, "c")                                         # the path round the back and the helicopter's spot
    fill(*COURT, "#")
    fill(12, 25, 63, 34, "c")                                       # the plaza
    fill(1, 27, 11, 30, "_")                                        # Court Alley, west off the plaza
    fill(1, 35, 74, 40, "=")                                        # State Street
    fill(1, 41, 74, 41, "_"); fill(1, 34, 11, 34, "_"); fill(64, 34, 74, 34, "_")
    fill(34, 41, 41, 124, "=")                                      # Main Street
    fill(31, 41, 33, 116, "_"); fill(42, 41, 44, 116, "_")          # its pavements
    fill(15, 41, 17, 116, "_"); fill(58, 41, 60, 116, "_")          # the service alleys behind the blocks
    fill(1, 74, 74, 79, "=")                                        # 2nd Street
    fill(1, 73, 74, 73, "_"); fill(1, 80, 74, 80, "_")
    fill(23, 118, 52, 147, "g")                                     # the car park at the south end (the landing zone)
    fill(1, 137, 22, 148, "T"); fill(53, 137, 74, 148, "T")
    for b in BUILDINGS:
        x0, z0, x1, z1 = b["rect"]
        fill(x0, z0, x1, z1, b["floor"])
        for x in range(x0, x1 + 1):
            c[z0][x] = c[z1][x] = "#"
        for z in range(z0, z1 + 1):
            c[z][x0] = c[z][x1] = "#"
        for dx, dz in b["doors"]:
            c[dz][dx] = b["floor"]
    # the gaps between the businesses are boarded up at both ends; the survivors' wall across Main Street (forced in
    # the middle); planks across the side streets' far ends
    for zg in (52, 63, 91, 102):
        for x in (18, 30, 45, 57):
            c[zg][x] = "X"
        for x in list(range(19, 30)) + list(range(46, 57)):
            c[zg][x] = "_"
    for x in range(31, 45):
        if x not in (37, 38):
            c[116][x] = "X"
    for z in range(74, 80):
        c[z][1] = c[z][74] = "X"
    for z in range(35, 41):
        c[z][74] = "X"
    for x in range(34, 42):   # Route 20 out of town, south through the woods, barricaded at the town line
        c[148][x] = "="; c[149][x] = "X"
    return c


CELLS = street_floor()
SOLID = "#XT"


def inside_floor(i):
    """The courthouse inside: marble ('m') halls, a carpeted courtroom ('r'), offices with wooden floors (',')."""
    def build(room, cells):
        if i == 1:
            room(31, 13, 44, 23, "m")        # the rotunda and the lobby, in from the front doors
            room(31, 11, 44, 12, "m")        # the back corridor to the rear doors
            room(37, 10, 38, 10, "m")        # the back doors
            room(23, 11, 29, 23, "r")        # the courtroom, west
            room(30, 17, 30, 18, "m")
            room(46, 11, 52, 23, ",")        # the clerk's offices, east, with the stair up
            room(45, 20, 45, 21, "m")
        else:
            room(23, 10, 52, 12, "m")        # the upstairs corridor
            room(23, 14, 33, 23, ",")        # the records room
            room(27, 13, 28, 13, ",")
            room(35, 14, 44, 23, ",")        # the chief clerk's office
            room(39, 13, 40, 13, ",")
    return dungeon.carve_stairs(dungeon.grid(W, D, build), i, STAIRS)


PROPS = [[], [], []]


def put(f, model, x, z, turns=0, w=1, d=1, yaw=0.0):
    PROPS[f].append([model, x, z, turns, w, d, 0, round(yaw, 3)])


def free(f, x, z, w, d):
    """Is a w x d footprint at (x, z) open ground: no wall, no prop, not a doorway or the cell inside one, not a loot spot?"""
    cells = CELLS
    taken = blocked_by(f)
    keep = set()
    for b in BUILDINGS:
        for dx, dz in b["doors"]:
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    keep.add((dx + i, dz + j))
    for i in range(w):
        for j in range(d):
            c = (x + i, z + j)
            if not (0 <= c[0] < W and 0 <= c[1] < D) or cells[c[1]][c[0]] in SOLID + "^v" or c in taken or c in keep or c in LOOT_CELLS:
                return False
    return True


SKIPPED = []


def deco(model, x, z, turns=0, w=1, d=1, yaw=0.0, corner=0):
    """A prop for the look of the place: dropped (and noted) if it would land on something."""
    ew, ed = (d, w) if turns % 2 else (w, d)
    if not free(0, x, z, ew, ed):
        SKIPPED.append((model, x, z)); return
    PROPS[0].append([model, x, z, turns, w, d, corner, round(yaw, 3)])


def shop_interior(k, b, rng):
    """Each business furnished for what it sold: the back wall opposite the door, the counter by it."""
    x0, z0, x1, z1 = b["rect"]
    west = b["front"] == "e"
    bx = (lambda dx, w=1: x0 + 1 + dx) if west else (lambda dx, w=1: x1 - dx - w)   # dx cells in from the back wall
    name = b["name"].upper()
    mz = (z0 + z1) // 2
    deco("town_counter3", bx(7, 1), z0 + 2, 1, 3, 1)
    if "HARDWARE" in name:
        for z in (z0 + 1, z1 - 2): deco("town_shelf", bx(0, 3), z, 0, 3, 1)
        deco("town_timber_stack", bx(4, 2), z0 + 1, 0, 2, 2); deco("town_tyres", bx(0, 1), mz, 0); deco("camp_crate", bx(1, 1), mz + 1, 0)
    elif "CANNERY" in name:
        for z in (z0 + 1, z0 + 3, z1 - 2): deco("town_crate_meat", bx(0, 1), z, 0)
        deco("town_crate_meat", bx(1, 1), z1 - 2, 0); deco("town_shelf", bx(3, 3), z1 - 1, 0, 3, 1)
    elif "BANK" in name:
        deco("town_counter3", bx(4, 1), mz - 1, 1, 3, 1); deco("bunker_desk", bx(0, 2), z0 + 1, 0, 2, 1); deco("bunker_desk", bx(0, 2), z1 - 1, 0, 2, 1)
        deco("camp_crate_steel", bx(0, 1), mz, 0); deco("court_cabinet", bx(1, 1), mz, 0)
    elif "TV" in name:
        for i, z in enumerate((z0 + 1, z0 + 3, z1 - 2)): deco("tv", bx(0, 2), z, 0, 2, 1, corner=1)
        deco("radio", bx(3, 1), z0 + 1, 0); deco("town_shelf", bx(3, 3), z1 - 1, 0, 3, 1)
    elif "DINER" in name:
        for z in (z0 + 1, z0 + 3, z1 - 2): deco("town_booth", bx(0, 2), z, 0, 2, 1)
        deco("town_table", bx(4, 2), z1 - 2, 0, 2, 1); deco("town_stew_pot", bx(7, 1), z1 - 1, 0)
    elif "JEWEL" in name or "PAWN" in name:
        deco("town_counter3", bx(3, 1), mz - 1, 1, 3, 1); deco("town_shelf", bx(0, 3), z0 + 1, 0, 3, 1); deco("town_shelf", bx(0, 3), z1 - 1, 0, 3, 1)
        if "PAWN" in name: deco("tv", bx(0, 2), mz + 1, 0, 2, 1, corner=1); deco("town_tyres", bx(5, 1), z1 - 1, 0)
    elif "GENERAL" in name or "GROCERY" in name:
        for z in (z0 + 1, z1 - 1): deco("town_shelf", bx(2, 3), z, 0, 3, 1)
        for i, kind in enumerate(("potato", "carrot", "corn", "cloth" if "GENERAL" in name else "potato")): deco("town_crate_" + kind, bx(i % 2, 1), mz - 1 + i // 2, 0)
    elif "PHARMACY" in name:
        for z in (z0 + 1, mz, z1 - 1): deco("town_shelf", bx(0, 3), z, 0, 3, 1)
    elif "HOTEL" in name:
        deco("town_sofa", bx(0, 2), z0 + 1, 0, 2, 1); deco("town_sofa", bx(0, 2), z1 - 1, 0, 2, 1); deco("town_table", bx(1, 2), mz, 0, 2, 1); deco("town_bed", bx(4, 1), z1 - 2, 0, 1, 2)
    elif "BAKERY" in name:
        for z in (z0 + 1, z0 + 3, z1 - 2): deco("town_bread_rack", bx(0, 1), z, 0)
        deco("town_table", bx(3, 2), z1 - 2, 0, 2, 1)
    elif "GAS" in name:
        deco("town_shelf", bx(0, 3), z0 + 1, 0, 3, 1); deco("town_shelf", bx(0, 3), z1 - 1, 0, 3, 1); deco("camp_drums", bx(0, 1), mz, 0)


def town_fill(rng):
    """Everything that makes it a town and not a test map: the evacuation point on the car park, the gas station's
    pumps, the church's pews, cars in the driveways, gardens and yards, the shops furnished, the side streets lit."""
    for k, b in enumerate(BUILDINGS):
        if b["kind"] == "shop":
            shop_interior(k, b, rng)
        elif b["kind"] == "house":
            x0, z0, x1, z1 = b["rect"]
            deco("town_bed", x0 + 1, z0 + 2, 0, 1, 2); deco("town_sofa", x1 - 3, z1 - 2, 0, 2, 1); deco("town_table", x0 + 3, z1 - 2, 0, 2, 1)
            east = x0 > 40   # the yard on the side toward Main Street: the car in the drive, a planter, a bench
            yx = x0 - 4 if east else x1 + 2
            deco(rng.choice(["town_car0", "town_car1", "burnt_car0"]), yx, z0 + 1, 0, 2, 4, rng.uniform(-.15, .15))
            deco("planter", yx, z1 - 1, 0); deco("planter", yx + 1, z1 - 1, 0)
        elif b["kind"] == "church":
            x0, z0, x1, z1 = b["rect"]
            for z in range(z0 + 4, z1 - 1, 2):
                deco("town_pew", x0 + 2, z, 0, 3, 1); deco("town_pew", x1 - 4, z, 0, 3, 1)
            deco("town_altar", (x0 + x1) // 2, z0 + 1, 0, 2, 1)
    # the evacuation point on the car park, overrun: tents, cots, the field hospital, the trucks that never left
    for x, z in ((24, 119), (24, 122)): deco("camp_tent", x, z, 0, 3, 2)
    deco("hospital_tent", 28, 119, 0, 3, 3)
    for x in (24, 25.0, 26, 28, 29):
        deco("camp_bunk", int(x), 125, 0, 1, 2)
    deco("camp_truck", 44, 118, 0, 2, 4, .05); deco("camp_truck", 47, 118, 0, 2, 4, -.08)
    for x, z, m in ((50, 118, "camp_crate"), (51, 118, "camp_crate"), (50, 119, "camp_crate"), (50, 121, "camp_drums"), (51, 122, "camp_drums"),
                    (44, 123, "camp_crate"), (45, 124, "camp_drums"), (31, 121, "camp_crate")):
        deco(m, x, z, 0)
    for x, z in ((31, 118), (43, 125), (31, 125)): deco("town_sandbags", x, z, 0, 2, 1)
    deco("camp_flood", 32, 123, 0, 0, 0); deco("camp_flood", 43, 121, 0, 0, 0)
    # the cars left in the car park, down both sides (the landing zone clear)
    for x, z, m in ((24, 129, "town_car0"), (24, 134, "burnt_car0"), (24, 139, "town_car1"), (27, 131, "police_car"), (24, 144, "town_car0"),
                    (50, 128, "town_car1"), (50, 133, "town_car0"), (50, 138, "burnt_car1"), (47, 143, "town_car0"), (50, 143, "burnt_car0")):
        deco(m, x, z, 0, 2, 4, rng.uniform(-.2, .2))
    # the gas station: pumps under the canopy, a car still at one of them
    deco("town_pump", 18, 123, 0); deco("town_pump", 18, 127, 0); deco("town_canopy", 19, 125, 0, 0, 0); deco("town_car1", 20, 122, 0, 2, 4, .05)
    deco("camp_drums", 3, 131, 0); deco("camp_drums", 4, 131, 0); deco("town_trash", 15, 120, 0)
    # St Peter's: the graveyard's benches, a planter at the door
    for x in (60, 66): deco("park_bench", x, 133, 0, 2, 1)
    deco("planter", 61, 131, 0); deco("planter", 66, 131, 0)
    # gardens between the houses: vegetable plots and a scarecrow (west), picnic tables and benches (east)
    for x in range(3, 11, 2):
        for z in (65, 67, 69):
            deco("farm_plot", x, z, 0)
    deco("scarecrow", 11, 67, 0); deco("town_table", 3, 106, 0, 2, 1); deco("town_table", 7, 109, 0, 2, 1); deco("park_bench", 3, 112, 0, 2, 1)
    for x, z in ((66, 66), (70, 69), (66, 106), (70, 109)): deco("town_table", x, z, 0, 2, 1)
    deco("park_bench", 68, 113, 0, 2, 1); deco("burnt_car1", 63, 65, 0, 2, 4, .3); deco("town_car0", 9, 104, 0, 2, 4, -.4)
    # the service alleys behind the blocks: bins, drums, a van
    for z in (47, 58, 69, 86, 97, 108):
        deco("town_trash", 16, z, 0); deco("camp_drums", 59, z, 0)
    # the side streets: lamps along State Street and 2nd Street, benches, mailboxes, hydrants
    for x in range(4, 72, 8):
        if 30 <= x <= 45: continue
        deco("town_lamp", x, 41, 0); deco("town_lamp", x, 73, 0); deco("town_lamp", x + 4, 80, 0)
    for x, z, m in ((14, 41, "town_bench"), (54, 41, "town_bench"), (22, 73, "town_mailbox"), (54, 80, "town_hydrant"), (26, 80, "town_trash"),
                    (66, 41, "town_hydrant"), (48, 73, "town_bench")):
        deco(m, x, z, 0, 2 if m == "town_bench" else 1, 1)
    # the plaza: the sheriffs' cruisers parked at its corners, planters along the courthouse front
    deco("police_car", 25, 27, 1, 2, 4, -.15); deco("police_car", 46, 27, 1, 2, 4, .2)
    for x in (22, 27, 48, 53):
        deco("planter", x, 25, 0)
    # down Main Street: cruisers in the wreckage, the bus stop, papers and bins
    deco("police_car", 39, 58, 0, 2, 4, .4); deco("police_car", 35, 100, 0, 2, 4, -.3)
    deco("town_canopy", 32, 77, 0, 0, 0); deco("town_bench", 31, 86, 1, 2, 1)
    for x, z in ((43, 46), (32, 59), (43, 70), (32, 93), (43, 99), (32, 110)):
        deco("town_trash", x, z, 0)


def build_props():
    rng = random.Random(2077)
    # the sheriffs' line across the plaza: sandbags and barriers with gaps, a burnt car pushed into it
    for x in (14, 19, 25, 48, 54, 59):
        put(0, "town_sandbags", x, LINE_Z, 0, 2, 1)
    put(0, "town_barrier", 30, LINE_Z, 0, 2, 1); put(0, "town_barrier", 44, LINE_Z, 0, 2, 1)
    put(0, "town_sandbags", 34, LINE_Z - 2, 0, 2, 1); put(0, "town_sandbags", 40, LINE_Z - 2, 0, 2, 1)
    put(0, "burnt_car1", 22, 33, 1, 2, 4, .2)
    # the street the squad holds: wrecks on State Street and up Main Street (cover, and the road's blocked for good)
    for x, z, t, m in [(4, 36, 1, "burnt_car0"), (12, 37, 1, "burnt_van"), (27, 36, 1, "burnt_car1"), (47, 37, 1, "burnt_car0"), (53, 35, 1, "burnt_stack"),
                       (63, 36, 1, "burnt_car1"), (69, 37, 1, "burnt_van"), (35, 44, 0, "burnt_car0"), (39, 49, 0, "burnt_car1"), (34, 56, 0, "burnt_van"),
                       (38, 64, 0, "town_car0"), (35, 71, 0, "burnt_car0"), (39, 84, 0, "burnt_car1"), (34, 92, 0, "town_car1"), (38, 99, 0, "burnt_car0"),
                       (35, 107, 0, "burnt_stack"), (39, 111, 0, "town_car0"), (9, 75, 1, "burnt_car0"), (24, 76, 1, "town_car1"), (52, 75, 1, "burnt_van"),
                       (65, 77, 1, "burnt_car1")]:
        put(0, m, x, z, t, 2, 4 if m != "burnt_van" else 5, rng.uniform(-.12, .12))
    for x, z in [(31, 50), (44, 61), (31, 71), (44, 89), (31, 100), (44, 112)]:
        put(0, "town_tyres", x, z, 0, 1, 1)
    put(0, "town_barrier", 32, 120, 0, 2, 1); put(0, "town_barrier", 42, 120, 0, 2, 1)
    # street furniture
    for z in (44, 55, 66, 83, 94, 105):
        put(0, "town_lamp", 31, z, 0, 1, 1); put(0, "town_lamp", 44, z, 0, 1, 1)
    for x, z, m in [(32, 48, "town_hydrant"), (43, 65, "town_mailbox"), (32, 88, "town_trash"), (43, 104, "town_trash"), (32, 114, "town_bench")]:
        put(0, m, x, z, 0, 1, 1)
    for x in (14, 24, 50, 60):
        put(0, "town_lamp", x, 26, 0, 1, 1)
    town_fill(rng)
    # the courthouse, ground floor: columns round the rotunda, benches in the courtroom, the judge's bench, the clerks'
    # desks and cabinets
    for x, z in [(32, 14), (43, 14), (32, 21), (43, 21)]:
        put(1, "court_column", x, z, 0, 1, 1)
    put(1, "town_counter3", 36, 15, 0, 3, 1)
    for z in (15, 17, 19, 21):
        put(1, "town_pew", 24, z, 0, 3, 1)
    put(1, "court_judge", 24, 11, 0, 4, 2)
    put(1, "court_cabinet", 52, 11, 0, 1, 1); put(1, "court_cabinet", 46, 11, 0, 1, 1)
    put(1, "bunker_desk", 46, 21, 0, 2, 1); put(1, "court_desk", 51, 21, 0, 2, 1)
    # upstairs: records shelves and the chief clerk's office
    for x in (24, 26, 28, 30, 32):
        put(2, "court_cabinet", x, 14, 0, 1, 1)
    for z in (17, 20):
        for x in (24, 25, 26, 29, 30, 31):   # rows of filing cabinets, back to back
            put(2, "court_cabinet", x, z, 0, 1, 1)
    put(2, "court_desk_bare", 39, 19, 0, 2, 1)   # the computer on it is its own model (court_pc, web: Moss.floor)
    put(2, "court_cabinet", 35, 14, 0, 1, 1); put(2, "court_cabinet", 44, 14, 0, 1, 1)
    put(2, "town_sofa", 36, 22, 0, 2, 1)





LOOT = [
    # Main Street's shops, each with what it sold: TVs, gold, food, steel and cloth
    {"item": "tv", "qty": 1, "floor": 0, "at": [24.0, 87.5], "label": "TAKE THE TV", "model": "tv", "corner": [2, 1], "size": [2, 1], "key": "pa_tv1"},
    {"item": "tv", "qty": 1, "floor": 0, "at": [51.0, 87.5], "label": "TAKE THE TV", "model": "tv", "corner": [2, 1], "size": [2, 1], "key": "pa_tv2"},
    {"item": "gold", "qty": 20, "floor": 0, "at": [23.5, 68.5], "label": "TAKE GOLD", "key": "pa_gold1"},
    {"item": "gold", "qty": 15, "floor": 0, "at": [23.5, 109.5], "label": "TAKE GOLD", "key": "pa_gold2"},
    {"item": "gold", "qty": 12, "floor": 0, "at": [51.5, 84.5], "label": "TAKE GOLD", "key": "pa_gold3"},
    {"item": "cooked_meat", "qty": 14, "floor": 0, "at": [23.5, 97.5], "label": "TAKE MEAT", "model": "town_crate_meat", "key": "pa_meat"},
    {"item": "bread", "qty": 16, "floor": 0, "at": [51.5, 97.5], "label": "TAKE BREAD", "model": "town_bread_rack", "key": "pa_bread"},
    {"item": "raw_meat", "qty": 20, "floor": 0, "at": [23.5, 58.5], "label": "TAKE SALMON", "model": "town_crate_meat", "key": "pa_fish"},
    {"item": "potato", "qty": 20, "floor": 0, "at": [51.5, 109.5], "label": "TAKE POTATOES", "model": "town_crate_potato", "key": "pa_potato"},
    {"item": "cloth", "qty": 20, "floor": 0, "at": [51.5, 47.5], "label": "TAKE CLOTH", "model": "town_crate_cloth", "key": "pa_cloth"},
    {"item": "steel", "qty": 15, "floor": 0, "at": [23.5, 47.5], "label": "TAKE STEEL", "model": "camp_crate_steel", "key": "pa_steel"},
    {"item": "corn", "qty": 15, "floor": 0, "at": [8.5, 125.5], "label": "TAKE CORN", "model": "town_crate_corn", "key": "pa_corn"},
    {"item": "gold", "qty": 8, "floor": 0, "at": [69.5, 86.5], "label": "TAKE GOLD", "key": "pa_gold4"},
    {"item": "gold", "qty": 10, "floor": 0, "at": [64.5, 121.5], "label": "TAKE THE COLLECTION", "key": "pa_gold5"},
    {"item": "carrot", "qty": 12, "floor": 0, "at": [5.5, 98.5], "label": "TAKE CARROTS", "model": "town_crate_carrot", "key": "pa_carrot"},
    # the courthouse: the papers (the objective, the Guard keep them)
    {"item": "stem_papers", "qty": 1, "floor": 2, "at": [26.5, 22.4], "label": "TAKE THE PAPERS", "model": "stem_papers", "key": "ma_papers", "reach": 1.8},
]
LOOT_CELLS = {(int(l["at"][0]) + i, int(l["at"][1]) + j) for l in LOOT if l["floor"] == 0 for i in (-1, 0, 1) for j in (-1, 0, 1)}

def reachable(cells, start, blocked):
    seen, todo = {start}, [start]
    while todo:
        x, z = todo.pop()
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            p = (x + dx, z + dz)
            if p not in seen and 0 <= p[0] < W and 0 <= p[1] < D and p not in blocked and cells[p[1]][p[0]] not in SOLID:
                seen.add(p)
                todo.append(p)
    return seen


def blocked_by(f):
    out = set()
    for m, x, z, t, w, d, *_ in PROPS[f]:
        ew, ed = (d, w) if t % 2 else (w, d)
        for i in range(ew):
            for j in range(ed):
                out.add((x + i, z + j))
    return out


build_props()
PC = [40.0, 19.5]           # the computer on the chief clerk's desk (floor 2)


def make():
    rng = random.Random(9131)
    floors = [CELLS, [list(r) for r in inside_floor(1)], [list(r) for r in inside_floor(2)]]
    for f in range(3):
        for m, x, z, t, w, d, *_ in PROPS[f]:
            ew, ed = (d, w) if t % 2 else (w, d)
            for i in range(ew):
                for j in range(ed):
                    assert floors[f][z + j][x + i] not in SOLID + "^v", ("prop in a wall", f, m, x, z)
    seen = reachable(CELLS, (int(ENTRY[0]), int(ENTRY[1])), blocked_by(0))
    for x in range(DOOR[0], DOOR[1] + 1):
        assert (x, 25) in seen, ("the courthouse doors can't be reached", x)
    for f in (1, 2):
        start = (int(INSIDE[0]), int(INSIDE[1])) if f == 1 else (48, 12)
        s2 = reachable(floors[f], start, blocked_by(f))
        if f == 1:
            assert (int(BACK[0]), int(BACK[1])) in s2, "the back door can't be reached"
            assert (49, 20) in s2, "the stair can't be reached"
        for l in LOOT:
            if l["floor"] == f:
                lx, lz = int(l["at"][0]), int(l["at"][1])
                assert any((lx + dx, lz + dz) in s2 for dx in (-1, 0, 1) for dz in (-1, 0, 1)), ("loot unreachable", l["key"])
    for l in LOOT:
        if l["floor"] == 0:
            lx, lz = int(l["at"][0]), int(l["at"][1])
            assert any((lx + dx, lz + dz) in seen for dx in (-2, -1, 0, 1, 2) for dz in (-2, -1, 0, 1, 2)), ("loot unreachable", l["key"])
    # the 700: through the town, in the shops and houses, thickest round the courthouse; none near the landing zone
    loot_at = [tuple(l["at"]) for l in LOOT]
    cells = sorted(p for p in seen if p[1] < 114 and not (12 <= p[0] <= 63 and p[1] <= 34)
                   and all(math.hypot(p[0] + .5 - a, p[1] + .5 - b) > 1.2 for a, b in loot_at))
    rng.shuffle(cells)
    bag = [k for k, n in KINDS for _ in range(n)]
    enemies = [[rng.choice(bag), round(x + rng.uniform(.25, .75), 2), round(z + rng.uniform(.25, .75), 2)] for x, z in cells[:COUNT]]
    assert len(enemies) == COUNT
    plan = {"w": W, "d": D, "streets": [], "buildings": [b["rect"] for b in BUILDINGS] + [COURT], "court": COURT, "lz": [23, 118, 52, 147]}
    for z in range(D):   # the roads as runs of cells, for the map in Navigation
        x = 0
        while x < W:
            if CELLS[z][x] in "=g":
                x1 = x
                while x1 + 1 < W and CELLS[z][x1 + 1] == CELLS[z][x]:
                    x1 += 1
                plan["streets"].append([x, z, x1, CELLS[z][x]])
                x = x1 + 1
            else:
                x += 1
    return {
        "id": "port_alder", "dungeon": True, "theme": "town", "outdoor": True, "version": 1, "biome": "cascadia",
        "w": W, "d": D, "floor_h": FLOOR_H, "entry": ENTRY, "stairs": STAIRS, "floor_names": NAMES, "hw": [34, 41],
        "no_north_road": True, "no_south_road": True, "town_plan": plan, "sea": "west",
        "exits": [{"floor": 0, "at": ENTRY, "label": "EXTRACT"},
                  {"floor": 1, "at": BACK, "label": "OUT THE BACK", "needs": "ma_pc"}],
        "arrivals": {"1": INSIDE},
        "buildings": BUILDINGS, "loot": LOOT, "objective": "ma_papers",
        "allies": {"faction": "guard", "squad": 3, "free": True},
        "wake": 13, "max_awake": 34,
        "moss": {"court": COURT, "door": DOOR, "steps": STEPS, "line_z": LINE_Z, "ambush_z": AMBUSH_Z, "alley": ALLEY_GATE, "bays": APC_BAYS, "stops": APC_STOPS,
                 "heli": HELI, "rear": REAR, "inside": INSIDE, "back": BACK, "pc": PC},
        "floors": [{"cells": ["".join(r) for r in CELLS], "props": PROPS[0], "enemies": enemies},
                   {"cells": ["".join(r) for r in floors[1]], "props": PROPS[1], "enemies": [], "theme": "court"},
                   {"cells": ["".join(r) for r in floors[2]], "props": PROPS[2], "enemies": [], "theme": "court"}],
    }


PORT_ALDER = make()

if __name__ == "__main__":
    for f in range(3):
        g = [list(r) for r in PORT_ALDER["floors"][f]["cells"]]
        for p in PROPS[f]:
            g[p[2]][p[1]] = "o"
        for l in LOOT:
            if l["floor"] == f:
                g[int(l["at"][1])][int(l["at"][0])] = "$"
        rows = g if f == 0 else g[6:27]
        print("\n".join("".join(r) for r in rows)); print()
