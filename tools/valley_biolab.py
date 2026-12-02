"""Grid and encounter layout shared by Biolab rendering and collision."""

WIDTH, DEPTH = 29, 36


def layout(lower):
    cells = [["#" for _ in range(WIDTH)] for _ in range(DEPTH)]

    def room(x0, z0, x1, z1, material="."):
        for z in range(z0, z1 + 1):
            for x in range(x0, x1 + 1):
                cells[z][x] = material

    if lower:
        room(12, 3, 16, 33)
        room(9, 29, 19, 33)  # receiving
        room(3, 23, 10, 30)  # supply stores
        room(10, 25, 12, 26)
        room(18, 22, 25, 28)  # diagnostics
        room(16, 24, 18, 25)
        room(3, 12, 10, 19)  # specimen labs
        room(10, 16, 12, 17)
        room(18, 10, 25, 19)  # isolation
        room(16, 14, 18, 15)
        room(12, 9, 16, 13, "~")
        room(18, 10, 25, 14, "~")
        room(9, 3, 19, 8)  # stairwell landing
    else:
        room(9, 28, 19, 33)  # upper stairwell
        room(12, 20, 16, 29)
        room(3, 24, 9, 30)  # records
        room(9, 26, 12, 27)
        room(19, 23, 25, 29, "~")  # overrun observation
        room(16, 24, 19, 25, "~")
        room(7, 12, 21, 21, "~")  # heart chamber
        room(13, 6, 15, 12, "~")
        room(13, 10, 15, 10, "D")  # the sole route into the armory
        room(9, 3, 19, 7)  # armory
    return ["".join(row) for row in cells]


BIOLAB = {
    "w": WIDTH,
    "d": DEPTH,
    "entry": [14.5, 32.3],
    "stairs": [[14.5, 5.5], [14.5, 31.5]],
    "heart": [14.5, 15.5],
    "heart_tiles": [[14, 15], [13, 15], [15, 15], [14, 14], [14, 16]],
    "loot": [
        {"item": "cloth", "qty": 100, "floor": 0, "at": [5.5, 27.5], "mesh": "lab_crate", "label": "TAKE CLOTH"},
        {"item": "gold", "qty": 64, "floor": 0, "at": [23.5, 12.5], "mesh": "gold_pile", "label": "TAKE GOLD"},
        {"item": "rifle", "qty": 1, "floor": 1, "at": [14.5, 4.5], "mesh": "lab_rifle", "label": "TAKE RIFLE"},
    ],
    "floors": [
        {
            "cells": layout(True),
            "props": [
                ["lab_console", 10, 32, 0], ["lab_console", 18, 32, 0],
                ["lab_crate", 3, 24, 0], ["lab_crate", 7, 29, 1],
                ["lab_bench", 20, 23, 0], ["lab_console", 24, 23, 3],
                ["lab_bench", 5, 13, 0], ["lab_tank", 9, 14, 0], ["lab_tank", 4, 17, 0],
                ["lab_tank", 19, 11, 0], ["lab_tank", 22, 11, 0], ["lab_tank", 25, 15, 0],
                ["lab_console", 11, 4, 0],
            ],
            "signs": [
                ["01  RECEIVING", 14.5, 32.9], ["SUPPLY", 10.8, 25.5],
                ["DIAGNOSTICS", 18.9, 24.6], ["SPECIMEN LAB", 9.6, 16.5],
                ["ISOLATION", 18.4, 14.5], ["02  STAIRWELL", 14.5, 4.4],
            ],
            "enemies": [
                ["standard", 14.5, 27.5], ["sprinter", 15.5, 22.5],
                ["crawler", 6.5, 26.5], ["standard", 8.5, 28.5],
                ["standard", 19.5, 25.5], ["spitter", 23.5, 26.5],
                ["crawler", 7.5, 17.5], ["sprinter", 9.5, 17.5],
                ["tank", 23.5, 16.5], ["spitter", 21.5, 12.5],
                ["crawler", 13.5, 10.5], ["standard", 16.5, 7.5],
            ],
        },
        {
            "cells": layout(False),
            "props": [
                ["lab_console", 18, 31, 0], ["lab_bench", 5, 25, 0],
                ["lab_crate", 8, 29, 0], ["lab_tank", 24, 24, 0],
                ["lab_tank", 8, 13, 0], ["lab_tank", 20, 13, 0],
                ["lab_console", 11, 4, 0], ["lab_crate", 17, 4, 0],
            ],
            "signs": [
                ["02  STAIRWELL", 14.5, 32.9], ["RECORDS", 9.6, 26.5],
                ["OBSERVATION", 19.9, 24.5], ["CONTAINMENT", 14.5, 21.8],
                ["ARMORY", 14.5, 9.3], ["AUTHORIZED STAFF", 14.5, 3.1],
            ],
            "enemies": [
                ["standard", 15.5, 26.5], ["sprinter", 13.5, 24.5],
                ["crawler", 7.5, 27.5], ["spitter", 23.5, 25.5], ["crawler", 21.5, 27.5],
                ["tank", 11.5, 17.5, True], ["tank", 17.5, 16.5, True],
                ["sprinter", 12.5, 14.5, True], ["sprinter", 16.5, 19.5, True],
                ["spitter", 10.5, 13.5, True], ["spitter", 19.5, 13.5, True],
                ["standard", 14.5, 12.5, True], ["crawler", 18.5, 19.5, True],
                ["standard", 12.5, 19.5, True], ["sprinter", 15.5, 6.5],
            ],
        },
    ],
}
