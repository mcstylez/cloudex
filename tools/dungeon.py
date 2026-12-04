"""Shared helpers for the walk-through expeditions built on grids (Valley Biolab, Fleshheart Cave).

Cells: '#' solid, '.' floor, '~' flesh-covered floor, '^' a stair flight going up out of this floor,
'v' a stairwell going down from this floor, plus each place's own marks (see its module).
A stair is {"bottom": floor, "top": floor, "x": [x0, x1], "z": [z0, z1]}: it rises towards -z (north),
so its foot (on the bottom floor) is the south edge z1 + 1 and its head (on the top floor) the north edge z0 - 1.
"""


def grid(w, d, build):
    cells = [["#"] * w for _ in range(d)]

    def room(x0, z0, x1, z1, m="."):
        for z in range(max(0, z0), min(d - 1, z1) + 1):
            for x in range(max(0, x0), min(w - 1, x1) + 1):
                cells[z][x] = m
    build(room, cells)
    return cells


def carve_stairs(cells, floor, stairs):
    """Cut each flight into the floors it joins: '^' on its bottom floor (open at the foot, a wall past the head),
    'v' on its top floor (open at the head, a wall past the foot), walled along both sides."""
    for s in stairs:
        (x0, x1), (z0, z1) = s["x"], s["z"]
        if floor not in (s["bottom"], s["top"]):
            continue
        mark, end = ("^", z0 - 1) if floor == s["bottom"] else ("v", z1 + 1)
        for z in range(z0, z1 + 1):
            for x in range(x0, x1 + 1):
                cells[z][x] = mark
            cells[z][x0 - 1] = cells[z][x1 + 1] = "#"
        for x in range(x0 - 1, x1 + 2):
            cells[end][x] = "#"
    return ["".join(r) for r in cells]
