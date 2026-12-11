"""Valley Biolab: three DORFic floors. Grid layouts, props, enemies, loot and the secret wing, shared by
rendering and collision in the web build (LAB = HS.expeditions.valley_biolab).

Cells: '#' solid (walls are drawn on its edges), '.' floor, '~' flesh-covered floor, 'D' the armory seal,
'S' the flesh membrane hiding the secret wing, 'B' the scientist's barricade, '^' a stair flight going up
from this floor, 'v' the same flight seen from the floor above (a stairwell you walk down).
Stair flights rise towards -z (north): the low end is the south edge (z1 + 1), the high end the north edge (z0).
Props: [model, x, z, quarter turns, w, d] - the model sits in the middle of the w x d tiles from (x, z), which it blocks.
"""

import dungeon

WIDTH, DEPTH = 52, 64
FLOOR_H = 1.8   # tiles from one floor to the next
STAIRS = [{"bottom": 0, "top": 1, "x": [24, 26], "z": [4, 10]},   # receiving hall -> first floor
          {"bottom": 1, "top": 2, "x": [42, 44], "z": [30, 36]}]  # east lab -> top floor


def grid(build):
    return dungeon.grid(WIDTH, DEPTH, lambda room, cells: build(room))


def carve_stairs(cells, floor):
    return dungeon.carve_stairs(cells, floor, STAIRS)


def ground(room):
    room(16, 50, 35, 61)            # receiving (the way in and out)
    room(21, 11, 30, 49)            # the main hall, north to the stairs
    room(3, 38, 16, 52)             # supply stores
    room(17, 42, 20, 46)
    room(3, 16, 16, 31)             # specimen labs
    room(17, 21, 20, 26)
    room(35, 38, 48, 50)            # diagnostics
    room(31, 42, 34, 46)
    room(35, 13, 48, 30, "~")       # isolation, overrun
    room(31, 19, 34, 24, "~")
    room(3, 3, 16, 12)              # staff lounge
    room(10, 13, 13, 15)


def first(room):
    room(19, 1, 32, 3)              # landing at the top of the stairs
    room(19, 4, 22, 20)             # round the stairwell
    room(28, 4, 32, 20)
    room(19, 12, 32, 20)
    room(3, 4, 15, 18)              # records
    room(16, 9, 18, 13)
    room(36, 4, 48, 16, "~")        # observation, overrun
    room(33, 8, 35, 12, "~")
    room(14, 21, 37, 38, "~")       # the heart chamber
    room(24, 39, 26, 44)            # the sealed way to the armory
    room(24, 41, 26, 41, "D")
    room(17, 45, 34, 58)            # armory
    room(39, 24, 49, 44)            # east lab with the stairs up
    room(38, 33, 38, 36, "~")


def top(room):
    room(40, 24, 48, 29)            # landing at the top of the stairs
    room(14, 24, 39, 30)            # the long corridor
    room(14, 4, 40, 20)             # the atrium lounge
    room(24, 21, 30, 23)
    room(42, 4, 49, 20)             # director's offices
    room(41, 10, 41, 13)
    room(16, 35, 36, 47, "~")       # the flesh ward
    room(24, 31, 28, 34, "~")
    room(24, 48, 28, 48, "S")       # a membrane of flesh over a doorway nobody was meant to find
    room(12, 49, 30, 61)            # the beast's lair
    room(18, 50, 24, 53, "~")
    room(13, 56, 19, 60, "~")
    room(32, 51, 39, 60)            # the office the scientist barricaded herself into
    room(31, 55, 31, 57, "B")


FLOORS = [carve_stairs(grid(f), i) for i, f in enumerate((ground, first, top))]

CHAIRS = lambda x0, z0, cols, rows, turn=0: [["lab_chair", x0 + c * 2, z0 + r * 2, turn, 1, 1] for r in range(rows) for c in range(cols)]

BIOLAB = {
    "id": "valley_biolab", "dungeon": True, "theme": "dorf", "w": WIDTH, "d": DEPTH, "floor_h": FLOOR_H, "version": 2,
    "floor_names": ["Floor 1", "Floor 2", "Floor 3"],
    "exits": [{"floor": 0, "at": [25.5, 60.3], "label": "EXTRACT"}],
    "entry": [25.5, 60.3],
    "stairs": STAIRS,
    # the tumor heart: shoot it (the infected come first); it opens the armory seal ('D' cells)
    "heart": {"floor": 1, "at": [25.5, 29.5], "tiles": [[x, z] for x in range(24, 28) for z in range(28, 32)],
              "hp": 420, "model": "lab_heart", "scale": 1, "opens": "D"},
    "secret": {"floor": 2, "breach": [[x, 48] for x in range(24, 29)], "barricade": [[31, z] for z in range(55, 58)],
               "table": [35.5, 55.5], "scientist": [36.7, 57.3], "beast": [22.5, 55.5],
               "uid": "biolab_iris",
               # she looks the same every time: a fixed character, not a random one
               "character": {"uid": "biolab_iris", "name": "Dr. Iris Vale", "gender": "female",
                             "traits": ["trait_genius", "trait_shy", "trait_nurse"], "body": {"height": -1, "width": -2},
                             "features": {"head": {"id": "head_oval", "color": "#f1d2bd"}, "hair": {"id": "hair_ponytail", "color": "#5a3622"},
                                          "eyebrows": {"id": "brow_worried", "color": "#4a2a18"}, "eyes": {"id": "eye_tired", "color": "#4a7a8a", "scale": 1},
                                          "glasses": {"id": "glasses_round", "color": "#e06a10", "scale": 1}, "nose": {"id": "nose_tiny"},
                                          "mouth": {"id": "mouth_thin", "color": "#a4545a"}, "wrinkles": {"id": "wrinkle_bags"},
                                          "top": {"id": "top_buttonup", "color": "#f6f4f1", "color2": "#f06a10"},
                                          "bottom": {"id": "bottom_trousers", "color": "#e4e0dc"}}},
               # behind the barricade, before you get her out
               "trapped": ["Is it gone? Please tell me it's gone.", "Don't open it! It's still out there... it listens at the door."],
               "rescued": "You... you're real. I'd stopped believing anyone would come.",
               "ask": "There was a cave. Under Mount Ashby. I'll tell you everything, I swear. Can I come with you?",
               # turned down: she pays for the door and shoots her own way out
               "parting": {"gold": 5, "weapon": "revolver",
                           "lines": ["Right. Of course. Here, five gold, it's all I kept. Thank you for the door.",
                                     "I put the cave on your map. Under Mount Ashby. Don't go in light."]},
               # what she tells you at the settlement, one a chat, in order
               "story": [
                   "There were nine of us when the valley went quiet. We sealed the doors and told each other we'd find a cure before the food ran out.",
                   "We were close. I still think we were close. The growth answers to temperature, to sound. We could slow it in a dish.",
                   "Tomas went first. A sample split its tank in the night. By morning he was in the isolation wing, and he was still walking.",
                   "After that it took us one at a time. Ada. The twins. Dr. Marsh. Every week the flesh had climbed a little further up the stairs.",
                   "The thing in the lair used to be our director. It kept coming back to my door. I think some part of it remembered me.",
                   "I pushed every desk I could lift against that door and lived on vending machine crackers. I counted days by the lights cycling.",
                   "We sent our worst samples east, to a cave under Mount Ashby. Somewhere nobody would ever go. That was before the phones died.",
                   "If the growth has a heart, it's down there. I know it's mad to ask. But one day... I'd like to know someone burned it out.",
               ],
               "told": "Dr. Iris Vale told you about a cave under Mount Ashby, where the lab dumped its worst samples.",
               "idle": ["I'm still writing it all down. Someone should know how close we came.",
                        "That cave under Mount Ashby. I keep thinking about what we left in it.",
                        "The light here is so warm. I'd forgotten what a sky looks like."]},
    "loot": [
        {"item": "cloth", "qty": 100, "floor": 0, "at": [5.5, 44.5], "label": "TAKE CLOTH"},
        {"item": "gold", "qty": 64, "floor": 0, "at": [45.5, 16.5], "label": "TAKE GOLD"},
        {"item": "rifle", "qty": 1, "floor": 1, "at": [25.5, 54.5], "label": "TAKE RIFLE", "needs": "heart"},
    ],
    "floors": [
        {   # ground floor
            "cells": FLOORS[0],
            "props": [["lab_desk", 22, 52, 0, 8, 2]] + CHAIRS(17, 56, 4, 2) + CHAIRS(28, 56, 4, 2)
                     + [["lab_crate", 3, 39, 0, 1, 1], ["lab_crate", 3, 41, 0, 1, 1], ["lab_crate", 7, 51, 0, 1, 1], ["lab_crate", 12, 51, 0, 1, 1],
                        ["lab_shelf", 9, 38, 0, 3, 1], ["lab_shelf", 13, 38, 0, 3, 1],
                        ["lab_bench", 5, 20, 0, 1, 1], ["lab_bench", 6, 20, 0, 1, 1], ["lab_bench", 11, 20, 0, 1, 1], ["lab_bench", 12, 20, 0, 1, 1],
                        ["lab_tank", 4, 27, 0, 1, 1], ["lab_tank", 8, 29, 0, 1, 1], ["lab_tank", 14, 27, 0, 1, 1],
                        ["lab_console", 38, 39, 0, 1, 1], ["lab_console", 44, 39, 0, 1, 1], ["lab_bench", 40, 46, 0, 1, 1], ["lab_bench", 41, 46, 0, 1, 1],
                        ["lab_tank", 37, 15, 0, 1, 1], ["lab_tank", 41, 15, 0, 1, 1], ["lab_tank", 46, 22, 0, 1, 1], ["lab_tank", 38, 27, 0, 1, 1],
                        ["lab_table", 8, 6, 0, 2, 1]] + CHAIRS(4, 4, 2, 1) + CHAIRS(12, 9, 2, 1, 2),
            "enemies": [
                ["standard", 25.5, 48.5], ["standard", 20.5, 58.5], ["sprinter", 31.5, 56.5],
                ["standard", 25.5, 40.5], ["sprinter", 27.5, 30.5], ["crawler", 23.5, 20.5],
                ["crawler", 6.5, 45.5], ["standard", 10.5, 48.5], ["spitter", 14.5, 42.5],
                ["crawler", 7.5, 24.5], ["sprinter", 12.5, 28.5], ["standard", 5.5, 17.5],
                ["standard", 40.5, 43.5], ["spitter", 46.5, 48.5],
                ["tank", 42.5, 21.5], ["spitter", 44.5, 15.5], ["crawler", 37.5, 25.5], ["standard", 9.5, 8.5],
            ],
        },
        {   # first floor
            "cells": FLOORS[1],
            "props": [["lab_shelf", 4, 4, 0, 3, 1], ["lab_shelf", 8, 4, 0, 3, 1], ["lab_shelf", 12, 4, 0, 3, 1],
                      ["lab_shelf", 4, 10, 0, 3, 1], ["lab_shelf", 8, 10, 0, 3, 1], ["lab_table", 6, 15, 0, 2, 1],
                      ["lab_console", 40, 5, 0, 1, 1], ["lab_console", 44, 5, 0, 1, 1], ["lab_tank", 47, 12, 0, 1, 1],
                      ["lab_bench", 20, 47, 0, 1, 1], ["lab_bench", 21, 47, 0, 1, 1], ["lab_crate", 31, 47, 0, 1, 1], ["lab_crate", 32, 47, 0, 1, 1],
                      ["lab_crate", 18, 57, 0, 1, 1], ["lab_crate", 33, 57, 0, 1, 1], ["lab_bench", 25, 54, 0, 1, 1],
                      ["lab_console", 40, 41, 0, 1, 1], ["lab_bench", 47, 40, 0, 1, 1], ["lab_tank", 48, 33, 0, 1, 1]],
            "enemies": [
                ["standard", 20.5, 8.5], ["sprinter", 30.5, 14.5], ["crawler", 9.5, 7.5], ["spitter", 6.5, 13.5],
                ["crawler", 42.5, 9.5], ["standard", 45.5, 13.5],
                ["tank", 19.5, 27.5, True], ["tank", 31.5, 26.5, True], ["sprinter", 18.5, 34.5, True], ["sprinter", 33.5, 34.5, True],
                ["spitter", 20.5, 23.5, True], ["spitter", 31.5, 23.5, True], ["standard", 25.5, 35.5, True], ["crawler", 28.5, 33.5, True],
                ["standard", 22.5, 31.5, True],
                ["sprinter", 25.5, 50.5], ["standard", 43.5, 40.5], ["crawler", 47.5, 26.5],
            ],
        },
        {   # top floor
            "cells": FLOORS[2],
            "props": [["lab_desk", 22, 6, 0, 8, 2]] + CHAIRS(16, 12, 4, 3) + CHAIRS(30, 12, 4, 3)
                     + [["lab_table", 44, 6, 0, 2, 1], ["lab_shelf", 46, 18, 0, 3, 1], ["lab_console", 48, 10, 1, 1, 1], ["lab_chair", 44, 8, 2, 1, 1],
                        ["lab_tank", 18, 37, 0, 1, 1], ["lab_tank", 34, 44, 0, 1, 1],
                        ["lab_crate", 13, 50, 0, 1, 1], ["lab_crate", 29, 60, 0, 1, 1],
                        ["lab_table", 35, 55, 0, 2, 1], ["lab_shelf", 33, 51, 0, 3, 1], ["lab_crate", 38, 59, 0, 1, 1]],
            "enemies": [
                ["standard", 21.5, 17.5], ["sprinter", 35.5, 9.5], ["standard", 27.5, 17.5], ["spitter", 46.5, 14.5],
                ["crawler", 18.5, 27.5], ["standard", 33.5, 27.5],
                ["crawler", 20.5, 40.5], ["crawler", 31.5, 38.5], ["spitter", 26.5, 44.5], ["tank", 22.5, 45.5], ["sprinter", 33.5, 41.5],
                ["beast", 22.5, 55.5, False, 7],
            ],
        },
    ],
}
