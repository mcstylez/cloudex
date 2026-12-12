"""Models every homestead object in Blender (run headless with the `bpy` module):

    /path/to/python-with-bpy tools/blender/build_models.py

Writes data/game/meshes.json, read by the Godot game (WorldBuilder.gd) and the
web build. Each mesh is a list of parts {glow, pal, p, n, c, i, i32}:
  p  base64 Int16 positions, units of 1/2000 tile (x across, y up, z depth)
  n  base64 Int8 normals (x127)
  c  base64 Uint8 per-vertex index into pal (list of "#rrggbb")
  i  base64 Uint16 (or Uint32 if i32) triangle indices
Modelling uses Blender's own tools: bevels, smooth shading with sharp edges by
angle, metaballs (deer head, flames, pillow, tree canopies), curves (antlers,
handles, antenna) and lathed profiles (turned legs, jars, the lantern).
"""
import base64, json, math, pathlib, random, struct
import bpy, bmesh
from mathutils import Matrix, Vector

ROOT = pathlib.Path(__file__).resolve().parents[2]
R = random.Random(11)
SHARP = math.radians(38)

# ---------------------------------------------------------------- scene reset
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
SCENE = bpy.context.scene

# ---------------------------------------------------------------- output buffers
def _shade(col, f):
    r, g, b = (int(col[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(v * f))) for v in (r, g, b))

SUBTLE = [0.0]   # set per model by the build loop below
TEXTURED = {"deer_body", "cow_body", "cabin_outside", "cabin_inside", "cabin_inside_walls", "cabin_inside_floor", "cabin_ruin", "campfire", "rock0", "rock1", "rock2", "fence", "gate_frame", "gate_leaf", "door", "church", "mosque", "gurdwara", "community_centre", "hospital_tent", "cooking_station", "fence_stone", "fence_post_stone", "gate_frame_stone", "gate_leaf_stone"}

class Model:
    def __init__(self, subtle=0.0):
        self.parts = {}   # glow -> {verts: {key: idx}, p, n, c, i, pal}
        self.subtle = subtle or SUBTLE[0]   # minimal texture: plain surfaces get a faint, soft light/dark wash

    def add_mesh(self, me, color, glow=False, matrix=None, gradient=None, colorfn=None):
        """Append a Blender mesh: triangulated, split normals (sharp by angle)."""
        part = self.parts.setdefault(glow, {"verts": {}, "p": [], "n": [], "c": [], "i": [], "pal": []})
        if matrix is not None:
            me.transform(matrix)
        try:
            me.set_sharp_from_angle(angle=SHARP)
        except Exception:
            pass
        me.calc_loop_triangles()
        cn = me.corner_normals
        zs = [v.co.z for v in me.vertices] or [0]
        z0, z1 = min(zs), max(zs)
        for tri in me.loop_triangles:
            ids = []
            if colorfn:   # painted surfaces: one colour per triangle from its centre and normal
                cen = sum((me.vertices[me.loops[li].vertex_index].co for li in tri.loops), Vector()) / 3
                tcol = colorfn(cen, tri.normal)
            for li in tri.loops:
                vi = me.loops[li].vertex_index
                co = me.vertices[vi].co
                nv = cn[li].vector
                col = tcol if colorfn else color
                if colorfn and self.subtle: col = colorfn(co, tri.normal)   # minimal look: paint per corner so patches blend, no triangle edges
                if self.subtle and not glow and not gradient:   # 3 shades from smooth noise, per vertex, so faces blend softly
                    v = vnoise(co.x * 1.7 + co.z * .9, co.y * 1.7 - co.z * .7)
                    col = _shade(col, 1 - self.subtle if v < .36 else 1 + self.subtle if v > .64 else 1)
                if gradient:   # flames: colour by height
                    t = (co.z - z0) / max(1e-6, z1 - z0)
                    col = gradient[min(len(gradient) - 1, int(t * len(gradient)))]
                if col not in part["pal"]:
                    part["pal"].append(col)
                ci = part["pal"].index(col)
                # Blender Z-up -> game Y-up: (x, z, y) (a mirror, so winding flips below)
                key = (round(co.x * 2000), round(co.z * 2000), round(co.y * 2000), round(nv.x * 127), round(nv.z * 127), round(nv.y * 127), ci)
                if key not in part["verts"]:
                    part["verts"][key] = len(part["p"]) // 3
                    part["p"] += key[0:3]
                    part["n"] += key[3:6]
                    part["c"].append(ci)
                ids.append(part["verts"][key])
            part["i"] += [ids[0], ids[2], ids[1]]

    def add_bm(self, bm, color, glow=False, smooth=True, colorfn=None, dense=None):
        if dense:   # fine enough triangles for a painted texture to show (like the cabin's logs)
            bmesh.ops.triangulate(bm, faces=bm.faces)
            for _ in range(7):
                long = [e for e in bm.edges if e.calc_length() > dense]
                if not long: break
                bmesh.ops.subdivide_edges(bm, edges=long, cuts=1, use_grid_fill=True)
                bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
        for f in bm.faces:
            f.smooth = smooth
        me = bpy.data.meshes.new("t")
        bm.to_mesh(me)
        bm.free()
        self.add_mesh(me, color, glow, colorfn=colorfn)
        bpy.data.meshes.remove(me)

    def add_object(self, ob, color, glow=False, gradient=None, keep=.45, colorfn=None):
        dg = bpy.context.evaluated_depsgraph_get()
        ev = ob.evaluated_get(dg)
        me = bpy.data.meshes.new_from_object(ev)
        me.transform(ob.matrix_world)
        if len(me.polygons) > 300 and keep < 1:
            # Blender's Decimate (collapse) keeps the silhouette with far fewer triangles
            tmp = bpy.data.objects.new("d", me)
            SCENE.collection.objects.link(tmp)
            mod = tmp.modifiers.new("dec", 'DECIMATE')
            mod.ratio = keep
            dg = bpy.context.evaluated_depsgraph_get()
            me2 = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
            bpy.data.objects.remove(tmp, do_unlink=True)
            bpy.data.meshes.remove(me)
            me = me2
        for poly in me.polygons:
            poly.use_smooth = True
        self.add_mesh(me, color, glow, gradient=gradient, colorfn=colorfn)
        bpy.data.meshes.remove(me)
        data = ob.data
        bpy.data.objects.remove(ob, do_unlink=True)
        if isinstance(data, bpy.types.MetaBall):
            bpy.data.metaballs.remove(data)
        elif isinstance(data, bpy.types.Curve):
            bpy.data.curves.remove(data)

    def export(self):
        out = []
        for glow, part in self.parts.items():
            n = len(part["p"]) // 3
            i32 = n > 65535
            out.append({"glow": 1 if glow else 0, "pal": part["pal"],
                        "p": base64.b64encode(struct.pack("<%dh" % len(part["p"]), *[max(-32767, min(32767, v)) for v in part["p"]])).decode(),
                        "n": base64.b64encode(struct.pack("<%db" % len(part["n"]), *[max(-127, min(127, v)) for v in part["n"]])).decode(),
                        "c": base64.b64encode(bytes(part["c"])).decode(),
                        "i": base64.b64encode(struct.pack("<%d%s" % (len(part["i"]), "I" if i32 else "H"), *part["i"])).decode(),
                        "i32": 1 if i32 else 0})
        return out

    def tris(self):
        return sum(len(p["i"]) // 3 for p in self.parts.values())

# ---------------------------------------------------------------- primitives (bmesh)
def bevel_edges(bm, width, segs=3, min_angle=math.radians(30)):
    bm.edges.ensure_lookup_table()
    edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > min_angle]
    if edges and width > 0:
        bmesh.ops.bevel(bm, geom=edges, offset=width, segments=segs, profile=0.5, affect='EDGES', clamp_overlap=True)

def rbox(M, c, s, col, b=None, rot=(0, 0, 0), segs=2, glow=False, cuts=0, colorfn=None):
    """Rounded box: centre c, size s (Blender axes: x, y=depth, z=up). cuts subdivides it (for painted grain)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    if cuts:
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    bmesh.ops.scale(bm, vec=Vector(s), verts=bm.verts)
    b = min(s) * .3 if b is None else b
    bevel_edges(bm, min(b, min(s) * .49), segs)
    m = Matrix.Translation(Vector(c)) @ Matrix.Rotation(math.radians(rot[2]), 4, 'Z') @ Matrix.Rotation(math.radians(rot[1]), 4, 'Y') @ Matrix.Rotation(math.radians(rot[0]), 4, 'X')
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    M.add_bm(bm, col, glow, colorfn=colorfn)

def cyl(M, a, b, r, col, segs=16, bev=None, r2=None, glow=False):
    """Cylinder (or cone with r2) between points a and b, rounded caps."""
    a, b = Vector(a), Vector(b)
    d = b - a
    L = d.length
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r if r2 is None else r2, depth=L)
    bev = min(r * .35, L * .3) if bev is None else bev
    if bev > 0:
        bevel_edges(bm, bev, 2, math.radians(50))
    q = Vector((0, 0, 1)).rotation_difference(d.normalized()) if L > 1e-6 else Matrix().to_quaternion()
    bmesh.ops.transform(bm, matrix=Matrix.Translation((a + b) / 2) @ q.to_matrix().to_4x4(), verts=bm.verts)
    M.add_bm(bm, col, glow)

def ell(M, c, r, col, segs=16, rings=10, glow=False):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0)
    bmesh.ops.scale(bm, vec=Vector(r), verts=bm.verts)
    bmesh.ops.translate(bm, vec=Vector(c), verts=bm.verts)
    M.add_bm(bm, col, glow)

def lathe(M, c, prof, col, segs=20, glow=False):
    """Surface of revolution around the vertical axis at c. prof: [(radius, z)...]."""
    bm = bmesh.new()
    rings = []
    for (r, z) in prof:
        ring = []
        for k in range(segs):
            a = math.tau * k / segs
            ring.append(bm.verts.new((c[0] + math.cos(a) * r, c[1] + math.sin(a) * r, c[2] + z)))
        rings.append(ring)
    for j in range(len(rings) - 1):
        for k in range(segs):
            bm.faces.new((rings[j][k], rings[j][(k + 1) % segs], rings[j + 1][(k + 1) % segs], rings[j + 1][k]))
    for ring, top in ((rings[0], False), (rings[-1], True)):
        if prof[0 if not top else -1][0] > 1e-4:
            f = bm.faces.new(ring if top else list(reversed(ring)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    M.add_bm(bm, col, glow)

def tube(M, pts, r, col, r_end=None, res=3, segs=10, bev_res=2):
    """Smooth round tube along points (Blender curve with bevel), optional taper."""
    cu = bpy.data.curves.new("c", 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = r
    cu.bevel_resolution = bev_res
    cu.resolution_u = res
    cu.use_fill_caps = True
    sp = cu.splines.new('BEZIER')
    sp.bezier_points.add(len(pts) - 1)
    for k, p in enumerate(pts):
        bp = sp.bezier_points[k]
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = 'AUTO'
        if r_end is not None:
            bp.radius = 1 + (r_end / r - 1) * k / max(1, len(pts) - 1)
    ob = bpy.data.objects.new("c", cu)
    SCENE.collection.objects.link(ob)
    M.add_object(ob, col)

def blobs(M, elems, col, res=.02, thresh=.6, glow=False, gradient=None, colorfn=None):
    """Metaball shape: elems = [(type, centre, radius, scale xyz)] -> one smooth mesh."""
    mb = bpy.data.metaballs.new("m")
    mb.resolution = res
    mb.render_resolution = res
    mb.threshold = thresh
    for e in elems:
        el = mb.elements.new()
        el.type = e[0]
        el.co = e[1]
        el.radius = e[2]
        if len(e) > 3:
            if e[0] == 'ELLIPSOID':
                el.size_x, el.size_y, el.size_z = e[3]
            else:
                el.size_x, el.size_y, el.size_z = e[3]
        if len(e) > 4:
            el.stiffness = e[4]
    ob = bpy.data.objects.new("m", mb)
    SCENE.collection.objects.link(ob)
    M.add_object(ob, col, glow, gradient, colorfn=colorfn)

FLAME = ["#fff1b0", "#ffd450", "#ffae2a", "#ff8a1e", "#ff6a14", "#ff5410"]
def flame(M, c, r, h, n=7):
    """Organic flame: a metaball column that narrows and sways, coloured by height."""
    els = []
    for i in range(n):
        t = i / (n - 1)
        rr = r * (1 - t * .8)
        els.append(('BALL', (c[0] + math.sin(t * 3.0 + c[1] * 9) * r * .3 * t, c[1], c[2] + r * .6 + t * h), rr * 1.9, None, 2.0))
    blobs(M, [e[:3] + ((1, 1, 1), e[4]) for e in els], FLAME[0], res=max(.012, r * .2), glow=True, gradient=FLAME)

def hash2(a, b):
    h = (int(a) * 374761393 + int(b) * 668265263) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
    return (h & 0xffff) / 65535.0

def vnoise(x, y):
    """Smooth value noise in 2D."""
    xi, yi = math.floor(x), math.floor(y)
    fx, fy = x - xi, y - yi
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b, c, d = hash2(xi, yi), hash2(xi + 1, yi), hash2(xi, yi + 1), hash2(xi + 1, yi + 1)
    return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy

def voxel_solid(M, parts, cutters, voxel, colorfn, smooth_iter=6, keep=.5):
    """Union of boxes/cylinders -> Blender voxel remesh (one continuous, softly
    rounded surface) -> boolean cut-outs -> smooth -> decimate -> painted."""
    def obj_from_bm(bm):
        me = bpy.data.meshes.new("v")
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new("v", me)
        SCENE.collection.objects.link(ob)
        return ob
    bm = bmesh.new()
    for (c, s) in parts:
        t = bmesh.new()
        bmesh.ops.create_cube(t, size=1.0)
        bmesh.ops.scale(t, vec=Vector(s), verts=t.verts)
        bmesh.ops.translate(t, vec=Vector(c), verts=t.verts)
        me = bpy.data.meshes.new("x")
        t.to_mesh(me)
        t.free()
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    ob = obj_from_bm(bm)
    rm = ob.modifiers.new("remesh", 'REMESH')
    rm.mode = 'VOXEL'
    rm.voxel_size = voxel
    cut_obs = []
    for (c, s, kind) in cutters:
        t = bmesh.new()
        if kind == "cyl":
            bmesh.ops.create_cone(t, cap_ends=True, segments=32, radius1=1, radius2=1, depth=1)
            bmesh.ops.transform(t, matrix=Matrix.Translation(Vector(c)) @ Matrix.Rotation(math.radians(90), 4, 'X') @ Matrix.Diagonal((s[0], s[2], s[1], 1)), verts=t.verts)
        elif kind == "cylx":   # a round cutter whose axis runs along x (for side walls); s = (length, radius y, radius z)
            bmesh.ops.create_cone(t, cap_ends=True, segments=32, radius1=1, radius2=1, depth=1)
            bmesh.ops.transform(t, matrix=Matrix.Translation(Vector(c)) @ Matrix.Rotation(math.radians(90), 4, 'Y') @ Matrix.Diagonal((s[2], s[1], s[0], 1)), verts=t.verts)
        elif kind == "cylz":   # vertical round cutter; s = (radius x, radius y, height)
            bmesh.ops.create_cone(t, cap_ends=True, segments=32, radius1=1, radius2=1, depth=1)
            bmesh.ops.transform(t, matrix=Matrix.Translation(Vector(c)) @ Matrix.Diagonal((s[0], s[1], s[2], 1)), verts=t.verts)
        else:
            bmesh.ops.create_cube(t, size=1.0)
            bmesh.ops.scale(t, vec=Vector(s), verts=t.verts)
            bmesh.ops.translate(t, vec=Vector(c), verts=t.verts)
        co = obj_from_bm(t)
        co.hide_render = True
        cut_obs.append(co)
        bo = ob.modifiers.new("cut", 'BOOLEAN')
        bo.operation = 'DIFFERENCE'
        bo.solver = 'EXACT'
        bo.object = co
    sm = ob.modifiers.new("smooth", 'SMOOTH')
    sm.iterations = smooth_iter
    sm.factor = .5
    dec = ob.modifiers.new("dec", 'DECIMATE')
    dec.ratio = keep
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    for poly in me.polygons:
        poly.use_smooth = True
    M.add_mesh(me, "#888888", colorfn=colorfn)
    bpy.data.meshes.remove(me)
    for o in [ob] + cut_obs:
        bpy.data.objects.remove(o, do_unlink=True)

def stonework(sw=.27, sh=.15, mortar=.014, cols=None):
    """Colour function: staggered stones with darker mortar joints on any face."""
    cols = cols or ["#8e8c86", "#a09d96", "#7c7a75", "#b0ada6", "#96938c"]
    def fn(c, n):
        a = abs(n.x) > abs(n.y)                       # which wall plane the face is in
        u = c.y if a else c.x
        if abs(n.z) > .8:                              # tops: a flagstone grid
            u, v = c.x, c.y * 1.6
        else:
            v = c.z
        row = math.floor(v / sh)
        u2 = u / sw + (.5 if row % 2 else 0)
        col_i = math.floor(u2)
        fu, fv = u2 - col_i, v / sh - row
        if min(fu, 1 - fu) * sw < mortar or min(fv, 1 - fv) * sh < mortar:
            return "#5e5c58"
        return cols[int(hash2(col_i + 31 * row, row * 7) * len(cols)) % len(cols)]
    return fn


# ---------------------------------------------------------------- building helpers
def prism(M, pts, y0, y1, col, colorfn=None):
    """A flat polygon in the x-z plane (e.g. a gable triangle) extruded from depth y0 to y1."""
    bm = bmesh.new()
    a = [bm.verts.new((x, y0, z)) for x, z in pts]
    b = [bm.verts.new((x, y1, z)) for x, z in pts]
    bm.faces.new(a); bm.faces.new(list(reversed(b)))
    for i in range(len(pts)):
        j = (i + 1) % len(pts); bm.faces.new((a[i], b[i], b[j], a[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    M.add_bm(bm, col, smooth=False, colorfn=colorfn)

def arch_pts(cx, z0, w, h, pointed=False, n=9):
    """Outline of an arch (left jamb, head, right jamb) as (u, z) pairs."""
    out = [(cx - w / 2, z0), (cx - w / 2, z0 + h)]
    for k in range(1, n):
        t = k / n
        if pointed:   # two arcs meeting in a point
            a = math.pi * t; out.append((cx - w / 2 * math.cos(a), z0 + h + w * .62 * math.sin(a) ** .75))
        else:
            a = math.pi * (1 - t); out.append((cx + w / 2 * math.cos(a), z0 + h + w / 2 * math.sin(a)))
    out += [(cx + w / 2, z0 + h), (cx + w / 2, z0)]
    return out

def arch_trim(M, cx, at, z0, w, h, r, col, axis="y", pointed=False):
    """A round moulding following an arch. axis y: in a front/back wall at depth `at`; axis x: in a side wall at x = at."""
    pts = arch_pts(cx, z0, w, h, pointed)
    tube(M, [(u, at, z) if axis == "y" else (at, u, z) for u, z in pts], r, col, res=1, segs=6, bev_res=1)

def arch_glass(M, cx, at, z0, w, h, col, axis="y", pointed=False):
    """Glowing glass filling an arch (a flat polygon), with a cross of glazing bars."""
    pts = arch_pts(cx, z0, w, h, pointed, 12)
    bm = bmesh.new(); vs = [bm.verts.new((u, at, z) if axis == "y" else (at, u, z)) for u, z in pts]
    bm.faces.new(vs); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    M.add_bm(bm, col, glow=True, smooth=False)   # one face: the game draws both sides (a reversed copy on top would fight it)

def wavy_cloth(M, origin, w, h, col, amp=.06, waves=1.5, axis="x", sag=0.0, nu=14, nv=6, colorfn=None):
    """A sheet of cloth (flag, canvas): a grid rippled with a sine wave, double-sided."""
    bm = bmesh.new(); grid = []
    for j in range(nv + 1):
        row = []
        for i in range(nu + 1):
            u, v = i / nu, j / nv
            off = math.sin(u * math.tau * waves) * amp * u - sag * math.sin(u * math.pi)
            if axis == "x": co = (origin[0] + u * w, origin[1] + off, origin[2] + v * h)
            else: co = (origin[0] + off, origin[1] + u * w, origin[2] + v * h)
            row.append(bm.verts.new(co))
        grid.append(row)
    for j in range(nv):
        for i in range(nu):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    M.add_bm(bm, col, colorfn=colorfn)   # one sheet: the game draws both sides

def shingles(M, x0, x1, y0, y1, z0, z1, rows, cols_a, cols_b, slope_axis="x"):
    """Rows of overlapping shingles on a roof slope from (x0, z0) up to (x1, z1) along x, running y0..y1 in depth,
    on a solid deck so nothing shows through the cracks between them."""
    Ld, angd = math.hypot(x1 - x0, z1 - z0), math.degrees(math.atan2(z1 - z0, x1 - x0))
    rbox(M, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 - .02), (Ld + .04, y1 - y0, .06), "#2e2a26", 0, rot=(0, -angd, 0), segs=1)
    for r in range(rows):
        t0, t1 = r / rows, (r + 1.1) / rows
        xa, xb = x0 + (x1 - x0) * t0, x0 + (x1 - x0) * t1
        za, zb = z0 + (z1 - z0) * t0, z0 + (z1 - z0) * t1
        L = math.hypot(xb - xa, zb - za); ang = math.degrees(math.atan2(zb - za, xb - xa))
        n = int((y1 - y0) / .32); off = .16 if r % 2 else 0
        for k in range(n + 1):
            ya, yb = y0 + k * .32 - off, y0 + k * .32 - off + .31
            ya, yb = max(y0, ya), min(y1, yb)
            if yb - ya < .05: continue
            col = cols_a if (k + r) % 3 else cols_b
            rbox(M, ((xa + xb) / 2, (ya + yb) / 2, (za + zb) / 2 + .035 + (r % 2) * .02), (L, yb - ya - .015, .045), col, 0, rot=(0, -ang, 0), segs=1)

def plaster(base, alt, dark=None):
    """Colour function: a lime-washed wall with soft patches (and darker plinth up to z = .35)."""
    def fn(c, n):
        if dark and c.z < .36: return dark
        return alt if vnoise(c.x * 2.2 + c.z * 1.7, c.y * 2.2 + c.z * 1.3) > .66 else base
    return fn

def onion(M, c, r, h, col, segs=28, tip=.25):
    """An onion dome: swells out past its base, then sweeps up to a point."""
    prof = [(r * .92, 0), (r * 1.08, h * .18), (r * 1.12, h * .32), (r * 1.02, h * .5), (r * .78, h * .66), (r * .48, h * .8), (r * .22, h * .9), (r * .08, h * .97), (.0001, h + tip * r)]
    lathe(M, c, prof, col, segs)

def column(M, x, y, z0, z1, r, col, cap="#e6b52c"):
    """A turned column: base, slightly tapering shaft, capital."""
    lathe(M, (x, y, z0), [(r * 1.5, 0), (r * 1.5, .06), (r * 1.15, .1), (r, .14), (r * .9, z1 - z0 - .14), (r * 1.3, z1 - z0 - .06), (r * 1.6, z1 - z0), (.0001, z1 - z0)], col, 14)
    rbox(M, (x, y, z1 + .03), (r * 3.4, r * 3.4, .06), cap, .015, segs=1)

def shrub(M, x, y, s=1.0, col="#3a8c44"):
    els = [('BALL', (x + R.uniform(-.12, .12) * s, y + R.uniform(-.12, .12) * s, (.12 + R.uniform(0, .12)) * s), (.12 + R.uniform(0, .06)) * s) for _ in range(6)]
    blobs(M, [e + ((1, 1, 1),) for e in els], col, res=.03 * s)
    for _ in range(4):
        ell(M, (x + R.uniform(-.15, .15) * s, y + R.uniform(-.15, .15) * s, R.uniform(.2, .32) * s), (.03, .03, .03), R.choice(["#f2c94c", "#e04a6a", "#ffffff"]), 6, 4)

def lamp_post(M, x, y, h=1.0):
    lathe(M, (x, y, 0), [(.07, 0), (.07, .05), (.035, .09), (.025, h - .2), (.04, h - .15), (.0001, h - .15)], "#2a2a30", 10)
    rbox(M, (x, y, h - .05), (.13, .13, .18), "#ffe7a0", .02, glow=True)
    lathe(M, (x, y, h + .04), [(.1, 0), (.06, .06), (.0001, .1)], "#2a2a30", 10)

# ---------------------------------------------------------------- colours
WOOD, WOOD_D, WOOD_L = "#9a6a3e", "#6e4626", "#c08a54"
STONE = ["#8e8c86", "#a09d96", "#7c7a75", "#b0ada6"]

# ================================================================ furniture
def bed():
    M = Model()
    for x in (.08, .92):
        for y, h in ((.07, .9), (1.93, .6)):
            lathe(M, (x, y, 0), [(.055, 0), (.06, .02), (.055, h * .5), (.065, h * .52), (.055, h * .55), (.055, h - .06), (.0001, h - .06)], WOOD_D, 14)
            ell(M, (x, y, h - .02), (.075, .075, .065), WOOD_L, 16, 10)
    rbox(M, (.08, 1, .22), (.07, 1.8, .13), WOOD, .025)
    rbox(M, (.92, 1, .22), (.07, 1.8, .13), WOOD, .025)
    rbox(M, (.5, 1, .2), (.8, 1.8, .05), WOOD_D, .015)
    # headboard: a framed panel with a gently arched top rail
    rbox(M, (.5, .07, .55), (.78, .055, .46), WOOD_L, .02)
    rbox(M, (.5, .07, .55), (.6, .065, .3), WOOD, .02)
    tube(M, [(.08, .07, .82), (.3, .07, .9), (.5, .07, .92), (.7, .07, .9), (.92, .07, .82)], .04, WOOD)
    rbox(M, (.5, 1.93, .4), (.78, .05, .28), WOOD_L, .02)
    tube(M, [(.08, 1.93, .56), (.5, 1.93, .6), (.92, 1.93, .56)], .035, WOOD)
    # mattress, pillow, plain duvet with a folded sheet edge
    rbox(M, (.5, 1.0, .3), (.82, 1.78, .16), "#f4f0e6", .06, segs=4)
    blobs(M, [('ELLIPSOID', (.5, .32, .43), .2, (1.6, .75, .38))], "#ffffff", res=.018)
    rbox(M, (.5, 1.23, .37), (.9, 1.38, .16), "#4f7fb8", .07, segs=4)
    rbox(M, (.5, .58, .44), (.9, .14, .07), "#f4f0e6", .035, segs=3)
    return M

def table():
    M = Model()
    rbox(M, (1, .5, .64), (1.94, .94, .08), WOOD_L, .03, segs=4)
    rbox(M, (1, .5, .57), (1.76, .76, .1), WOOD, .02)
    for x in (.16, 1.84):
        for y in (.16, .84):
            lathe(M, (x, y, 0), [(.045, 0), (.05, .02), (.04, .12), (.06, .2), (.04, .26), (.04, .44), (.055, .48), (.05, .53), (.0001, .53)], WOOD, 16)
    return M

def chair():
    M = Model()
    rbox(M, (.5, .5, .43), (.62, .58, .07), WOOD_L, .03, segs=4)
    for x in (.24, .76):
        lathe(M, (x, .27, 0), [(.035, 0), (.04, .02), (.03, .12), (.045, .2), (.032, .26), (.034, .4), (.0001, .4)], WOOD, 14)
        lathe(M, (x, .76, 0), [(.035, 0), (.04, .02), (.032, .4), (.04, .44), (.032, .5), (.034, .98), (.0001, .98)], WOOD, 14)
        ell(M, (x, .76, 1.0), (.048, .048, .045), WOOD_L, 14, 8)
    for (a, b) in (((.24, .27, .15), (.76, .27, .15)), ((.24, .76, .15), (.76, .76, .15)), ((.24, .27, .15), (.24, .76, .15)), ((.76, .27, .15), (.76, .76, .15))):
        cyl(M, a, b, .018, WOOD_D, 10)
    # curved back rails (bent toward the sitter)
    for z, hh in ((.6, .07), (.78, .07), (.95, .1)):
        tube(M, [(.25, .77, z), (.5, .8, z), (.75, .77, z)], hh * .38, WOOD_L if z < .9 else WOOD)
    return M

def deer_trophy():
    """The mounted deer head that hangs on a wall (the wild deer's own head is deer_head)."""
    M = Model()
    br, lt = "#8a5a32", "#b88454"
    # shield-shaped plaque: lathed disc squashed into an oval
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=36, radius1=1, radius2=.9, depth=1)
    bevel_edges(bm, .12, 3, math.radians(20))
    bmesh.ops.transform(bm, matrix=Matrix.Translation((.5, .045, 1.72)) @ Matrix.Rotation(math.radians(90), 4, 'X') @ Matrix.Diagonal((.3, .38, .07, 1)), verts=bm.verts)
    M.add_bm(bm, WOOD_D)
    # one continuous head: neck flowing into the skull and muzzle (metaballs)
    blobs(M, [('ELLIPSOID', (.5, .12, 1.52), .24, (1.0, .9, 1.1)),          # neck from the plaque
              ('ELLIPSOID', (.5, .2, 1.63), .25, (1.0, 1.0, 1.0)),
              ('ELLIPSOID', (.5, .28, 1.75), .25, (.95, 1.0, 1.0)),            # skull
              ('ELLIPSOID', (.5, .4, 1.68), .17, (.85, 1.3, .85)),             # face tapering forward
              ('ELLIPSOID', (.5, .5, 1.62), .13, (.9, 1.0, .85)),              # muzzle
              ('ELLIPSOID', (.34, .25, 1.88), .1, (1.5, .5, .6)),              # ears grow out of the head
              ('ELLIPSOID', (.66, .25, 1.88), .1, (1.5, .5, .6))], br, res=.016)
    ell(M, (.5, .58, 1.6), (.045, .03, .034), "#1c1410", 16, 10)
    for sg in (-1, 1):
        ell(M, (.5 + sg * .095, .39, 1.79), (.032, .024, .036), "#141010", 14, 10)
        ell(M, (.5 + sg * .09, .41, 1.8), (.01, .006, .01), "#ffffff", 8, 6)
        ell(M, (.5 + sg * .19, .28, 1.885), (.06, .02, .028), "#e8b8a0", 12, 8)
        # antlers: tapering curved tubes, a beam with three tines
        b0, b1, b2, b3 = (.5 + sg * .07, .26, 1.88), (.5 + sg * .16, .25, 2.04), (.5 + sg * .26, .22, 2.22), (.5 + sg * .3, .19, 2.42)
        tube(M, [b0, b1, b2, b3], .032, "#efe3c6", r_end=.012)
        tube(M, [b1, (.5 + sg * .13, .27, 2.16), (.5 + sg * .12, .28, 2.26)], .018, "#efe3c6", r_end=.008)
        tube(M, [b2, (.5 + sg * .36, .22, 2.27), (.5 + sg * .43, .21, 2.31)], .016, "#efe3c6", r_end=.007)
        tube(M, [b2, (.5 + sg * .22, .23, 2.34), (.5 + sg * .2, .23, 2.42)], .015, "#efe3c6", r_end=.006)
        ell(M, b0, (.042, .04, .03), "#d8c8a0", 14, 8)
    return M

def radio():
    M = Model()
    rbox(M, (.5, .5, .28), (.74, .62, .5), WOOD, .04, segs=4)
    rbox(M, (.5, .5, .54), (.8, .68, .04), WOOD_L, .018)
    rbox(M, (.5, .815, .3), (.6, .02, .14), WOOD_D, .008)
    ell(M, (.5, .83, .3), (.035, .02, .03), "#d8b04a", 12, 8)
    for x in (.16, .84):
        for y in (.22, .78):
            cyl(M, (x, y, 0), (x, y, .04), .04, WOOD_D, 12)
    # radio: rounded cabinet (large top bevel), cloth grille, dial and knobs
    rbox(M, (.5, .5, .7), (.62, .3, .3), "#b8382a", .1, segs=6)
    rbox(M, (.37, .655, .7), (.24, .02, .2), "#e8d8b0", .01)
    for i in range(5):
        rbox(M, (.37, .668, .62 + i * .04), (.22, .008, .01), "#9a7a4a", .003, segs=1)
    cyl(M, (.66, .64, .74), (.66, .67, .74), .065, "#f4ecd0", 24)
    rbox(M, (.66, .675, .74), (.004, .004, .1), "#c0392b", 0, segs=1)
    for x in (.6, .72):
        cyl(M, (x, .64, .61), (x, .68, .61), .026, "#2a2020", 14)
    tube(M, [(.74, .44, .84), (.84, .43, 1.04), (.93, .42, 1.22)], .009, "#d0d0d0")
    ell(M, (.93, .42, 1.22), (.02, .02, .02), "#d0d0d0", 10, 6)
    return M

def lantern():
    M = Model()
    k = "#2b2b2b"
    # base and collar as one turned piece; the glass sits in the collar
    lathe(M, (.5, .5, 0), [(.0001, 0), (.17, 0), (.18, .015), (.17, .035), (.14, .05), (.125, .07), (.125, .1), (.135, .11), (.0001, .11)], k, 28)
    lathe(M, (.5, .5, .1), [(.0001, 0), (.115, 0), (.135, .07), (.14, .16), (.12, .24), (.07, .28), (.0001, .28)], "#ffd36a", 28, glow=True)
    ell(M, (.5, .5, .22), (.04, .04, .065), "#fff6d0", 12, 8, glow=True)
    # cap: a collar that holds the top of the glass, then the hood and chimney
    lathe(M, (.5, .5, .35), [(.0001, 0), (.1, 0), (.12, .02), (.16, .04), (.165, .06), (.1, .12), (.045, .15), (.04, .2), (.05, .21), (.0001, .21)], k, 28)
    for i in range(4):   # guard wires run from the base collar to the cap collar
        a = math.tau * i / 4 + math.pi / 4
        pts = [(.5 + math.cos(a) * r, .5 + math.sin(a) * r, z) for z, r in ((.1, .128), (.18, .155), (.3, .155), (.37, .118))]
        tube(M, pts, .011, k)
    tube(M, [(.4, .5, .56), (.42, .5, .64), (.5, .5, .68), (.58, .5, .64), (.6, .5, .56)], .011, k)
    for x in (.4, .6):
        ell(M, (x, .5, .56), (.018, .018, .018), k, 10, 6)
    return M

def campfire():
    """A camp hearth: scorched earth, a ring of chunky fieldstones sooted on the inside, a bed of ash and
    glowing coals, a teepee of split logs charred at the tips, and a few spare logs by the ring."""
    M = Model(); rr = random.Random(21); C = Vector((1, 1, 0))
    # scorched ground and the ash bed (irregular edges)
    for rad, z, col in ((.86, .004, "#3e3026"), (.5, .016, "#6e6862")):
        bm = bmesh.new(); ring = []
        for k in range(36):
            a = math.tau * k / 36; r2 = rad * (1 + .1 * (vnoise(math.cos(a) * 2 + 4, math.sin(a) * 2) - .5))
            ring.append(bm.verts.new((1 + math.cos(a) * r2, 1 + math.sin(a) * r2, z)))
        c0 = bm.verts.new((1, 1, z + .012))
        for k in range(36): bm.faces.new((c0, ring[k], ring[(k + 1) % 36]))
        M.add_bm(bm, col, smooth=False, colorfn=(lambda c, n: "#5a5650" if vnoise(c.x * 9, c.y * 9) > .6 else "#7a746c") if z > .01 else None)
    # glowing coals and charcoal lumps on the ash
    for k in range(16):
        a = rr.random() * math.tau; d = rr.random() ** .7 * .3; s2 = rr.uniform(.035, .07)
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1)
        bmesh.ops.transform(bm, matrix=Matrix.Translation((1 + math.cos(a) * d, 1 + math.sin(a) * d, .03)) @ Matrix.Diagonal((s2 * 1.3, s2, s2 * .6, 1)), verts=bm.verts)
        if k % 3: M.add_bm(bm, ["#ff5a10", "#ff8a20", "#e8400a"][k % 3], glow=True, smooth=False)
        else: M.add_bm(bm, "#1e1612", smooth=False)
    # the stone ring: chunky, flat-topped stones, sooty where they face the fire
    for i in range(13):
        a = math.tau * i / 13 + rr.uniform(-.06, .06); rad = .64 + rr.uniform(-.03, .03); s0 = rr.uniform(.11, .15)
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
        ox = rr.random() * 9
        for v in bm.verts:
            p0 = v.co.normalized(); v.co = p0 * (.82 + .32 * vnoise(p0.x * 1.8 + ox, p0.y * 1.8 + p0.z))
            if v.co.z > .45: v.co.z = .45 + (v.co.z - .45) * .3
        bmesh.ops.transform(bm, matrix=Matrix.Translation((1 + math.cos(a) * rad, 1 + math.sin(a) * rad, s0 * .45)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Diagonal((s0 * .95, s0 * 1.35, s0 * .95, 1)), verts=bm.verts)
        def soot(c, n, a=a):
            inward = -(n.x * math.cos(a) + n.y * math.sin(a))
            if inward > .35 and c.z < .14: return "#3a3632" if inward > .7 else "#5a5650"
            if n.z > .6 and vnoise(c.x * 8, c.y * 8) > .7: return "#7a8a4a"
            return STONE[int(vnoise(c.x * 6 + 2, c.y * 6 + c.z * 4) * 4) % 4]
        M.add_bm(bm, STONE[i % 4], colorfn=soot)
    # a teepee of split logs leaning together, charred black (with glowing cracks) towards the top
    n = 6
    for k in range(n):
        a = math.tau * k / n + .3; foot = Vector((1 + math.cos(a) * .36, 1 + math.sin(a) * .36, .04)); top = Vector((1 + math.cos(a) * .05, 1 + math.sin(a) * .05, .5 + (k % 2) * .05))
        mid = foot.lerp(top, .55)
        log(M, tuple(foot), tuple(mid), .045, LOG if k % 2 else LOG_D, segs=8, step=.1)
        cyl(M, tuple(mid), tuple(top), .042, "#1e1612", 8, r2=.03)
        for q in range(3):   # a few glowing cracks in the char
            c = mid.lerp(top, .15 + q * .22); side = Vector((math.cos(a + 1.6 + q * 2.1), math.sin(a + 1.6 + q * 2.1), 0)) * .036
            ell(M, tuple(c + side), (.018, .018, .012), ["#ff6a1a", "#ffa040", "#e84a10"][q], 8, 5, glow=True)
    # spare firewood stacked by the ring
    for k, (x, y, z) in enumerate(((1.62, .3, .06), (1.62, .44, .06), (1.62, .37, .17))):
        log(M, (x - .3, y, z), (x + .3, y, z), .06, LOG if k % 2 else LOG_D, segs=8, step=.12)
    return M

def log_seat():
    """A fallen log resting on the ground: gentle taper and bend, deep bark
    grooves running along its length, moss on top, ringed and cracked cut ends."""
    M = Model()
    x0, x1, cy, r0 = .08, 1.92, .5, .26
    segs, steps = 32, 36
    bm = bmesh.new()
    rings = []
    def rad(t, a):
        groove = .045 * (vnoise(a * 5.5, t * 2.0) - .5) + .02 * (vnoise(a * 14, t * 6) - .5)
        return r0 * (1.04 - .1 * t) * (1 + groove)
    for j in range(steps + 1):
        t = j / steps
        x = x0 + (x1 - x0) * t
        cz = r0 * (1.04 - .1 * t) + .025 * math.sin(t * math.pi)       # rests on the ground, slight bow
        ring = []
        for k in range(segs):
            a = math.tau * k / segs
            rr = rad(t, a)
            ring.append(bm.verts.new((x, cy + math.cos(a) * rr, cz + math.sin(a) * rr)))
        rings.append((ring, x, cz))
    for j in range(steps):
        for k in range(segs):
            bm.faces.new((rings[j][0][k], rings[j][0][(k + 1) % segs], rings[j + 1][0][(k + 1) % segs], rings[j + 1][0][k]))
    for ring, x, cz in (rings[0], rings[-1]):
        cen = bm.verts.new((x + (-.012 if x == x0 else .012), cy, cz))
        for k in range(segs):
            bm.faces.new((cen, ring[k], ring[(k + 1) % segs]) if x == x1 else (cen, ring[(k + 1) % segs], ring[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    def bark(c, n):
        if abs(n.x) > .6:   # cut ends: bark rim, growth rings, a dark crack
            cz = r0
            d = math.hypot(c.y - cy, c.z - cz) / r0
            ang = math.atan2(c.z - cz, c.y - cy)
            if d > .9:
                return "#5e3a1c"
            if abs(ang - .9) < .06 and d > .2:
                return "#7a5030"
            return "#c9975f" if int(d * 8) % 2 else "#ddb37a"
        a = math.atan2(c.z - r0, c.y - cy)
        if n.z > .55 and vnoise(c.x * 4, 3.3) > .55:      # moss on the top
            return "#6a9a3a" if vnoise(c.x * 11, c.y * 11) > .45 else "#7fb04a"
        g = vnoise(a * 5.5, c.x * 1.1) + .45 * vnoise(a * 14, c.x * 3.3)
        return "#4e3018" if g > 1.0 else ("#6e4424" if g > .72 else "#845530")
    M.add_bm(bm, "#6e4424", colorfn=bark)
    tube(M, [(1.28, cy - .2, .4), (1.34, cy - .33, .5), (1.37, cy - .4, .6)], .05, "#5e3a1c", r_end=.032)   # branch stub
    ell(M, (1.37, cy - .4, .6), (.034, .034, .02), "#ddb37a", 10, 6)
    for x, a in ((.5, 2.1), (1.62, 1.0)):   # knots
        rr = r0 * .98
        ell(M, (x, cy + math.cos(a) * rr, r0 + math.sin(a) * rr), (.05, .05, .05), "#3e2410", 12, 8)
    return M

def rug():
    """Oval braided rug, 3 x 2 tiles: coloured rings with a soft rolled edge."""
    M = Model()
    rings = [(1.36, .9, "#7a2e2a"), (1.2, .78, "#c8a050"), (1.02, .64, "#a8453a"), (.82, .5, "#2a5a8a"), (.6, .34, "#c8a050"), (.38, .18, "#a8453a")]
    for i, (rx, ry, col) in enumerate(rings):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=56, radius1=1, radius2=.97, depth=.014 + i * .003)
        bevel_edges(bm, .004, 1, math.radians(40))
        bmesh.ops.transform(bm, matrix=Matrix.Translation((1.5, 1, .007 + i * .0015)) @ Matrix.Diagonal((rx, ry, 1, 1)), verts=bm.verts)
        M.add_bm(bm, col)
    return M

FLOWER_COLS = [("#f06a9a", "#ffd84a"), ("#ffd84a", "#c8701a"), ("#ffffff", "#ffd84a"), ("#8a6ae0", "#fff2a0")]
def flowers(variant):
    """A tile-wide patch of little flowers with leaves and a few grass blades (kept light:
    the patches are instanced all over the meadow)."""
    M = Model()
    rr = random.Random(100 + variant)
    pet, mid = FLOWER_COLS[variant % len(FLOWER_COLS)]
    alt = FLOWER_COLS[(variant + 2) % len(FLOWER_COLS)]
    for f in range(6):
        x, y = .5 + (rr.random() - .5) * .8, .5 + (rr.random() - .5) * .8
        h = .26 + rr.random() * .2
        p_col, m_col = (pet, mid) if f < 4 else alt
        cyl(M, (x, y, 0), (x + .01, y, h), .013, "#4a8a2a", 4, bev=0)
        ell(M, (x + .05, y, h * .35), (.065, .025, .018), "#5aa03a", 5, 3)
        for k in range(5):
            a = math.tau * k / 5 + f
            ell(M, (x + math.cos(a) * .052 + .01, y + math.sin(a) * .052, h + .008), (.05, .05, .016), p_col, 5, 3)
        ell(M, (x + .01, y, h + .02), (.026, .026, .018), m_col, 5, 3)
    for g in range(9):
        x, y = .5 + (rr.random() - .5) * .9, .5 + (rr.random() - .5) * .9
        cyl(M, (x, y, 0), (x + (rr.random() - .5) * .05, y + (rr.random() - .5) * .05, .1 + rr.random() * .08), .012, "#5aa83a", 4, bev=0, r2=.001)
    return M

_stones = stonework(sw=.34, sh=.19, mortar=.011, cols=["#9a9790", "#a6a39c", "#928f88", "#aeaba4", "#a09d96"])
def fire_stone(c, n):
    # inside the firebox opening: soot; elsewhere soft, low-contrast stonework
    if abs(c.x - 1) < .45 and c.y > .2 and c.z < .78 and c.z > -.05:
        return "#2a201a" if c.z > .2 else "#3a2c22"
    col = _stones(c, n)
    return "#86837d" if col == "#5e5c58" else col

def fireplace():
    M = Model()
    # one continuous stone mass (hearth + firebox surround + chimney breast), arch cut out
    voxel_solid(M,
        parts=[((1, .6, .06), (1.96, .78, .12)),        # hearth slab
               ((1, .34, .55), (1.84, .52, .9)),        # surround
               ((1, .25, 1.55), (1.1, .4, 1.2))],       # chimney breast up the wall
        cutters=[((1, .5, .3), (.86, .6, .5), "box"),   # firebox opening...
                 ((1, .5, .55), (.43, .6, .2), "cyl")], # ...with a rounded arch top
        voxel=.028, colorfn=fire_stone, smooth_iter=5, keep=.6)
    rbox(M, (1, .12, .4), (.9, .06, .6), "#1a120e", .02)                     # soot at the back
    rbox(M, (1, .62, 1.03), (1.6, .26, .08), WOOD, .025)                    # mantel
    rbox(M, (1, .69, .97), (1.44, .08, .05), WOOD_D, .015)
    for a in (25, 155):
        r = math.radians(a)
        cyl(M, (1 - math.cos(r) * .3, .32 + math.sin(r) * .05, .17), (1 + math.cos(r) * .3, .32 - math.sin(r) * .05, .17), .055, WOOD_D, 12)
    ell(M, (1, .34, .14), (.24, .1, .035), "#ff5a14", 20, 8, glow=True)    # embers
    return M

def door(local_w=.9, h=1.3):
    M = Model()
    rbox(M, (local_w / 2, 0, h / 2), (local_w, .08, h), "#7a4a24", .01)
    for side in (1, -1):
        y = side * .045
        for i in range(5):
            rbox(M, (.09 + i * .18, y, h / 2), (.165, .014, h - .04), "#8a5630" if i % 2 else "#7e4c28", .006, segs=1, cuts=3,
                 colorfn=lambda c, n, i=i: ["#6e4222", "#7e4c28", "#8a5630", "#94603a"][min(3, int(vnoise(c.x * 60 + i * 3, c.z * 1.5) * 4.4))])
        rbox(M, (local_w / 2, y + side * .012, h * .82), (local_w * .9, .016, .09), "#5e3a1c", .008)
        rbox(M, (local_w / 2, y + side * .012, h * .18), (local_w * .9, .016, .09), "#5e3a1c", .008)
        rbox(M, (local_w / 2, y + side * .014, h / 2), (.08, .014, h * .76), "#5e3a1c", .006, rot=(0, -32 * side * -1, 0))
        for z in (.82, .18):
            rbox(M, (.12, y + side * .022, h * z), (.2, .01, .05), "#2b2b2b", .004, segs=1)
        rbox(M, (local_w - .13, y + side * .016, h * .48), (.06, .01, .16), "#2b2b2b", .004, segs=1)
        ell(M, (local_w - .13, y + side * .04, h * .48), (.035, .03, .035), "#d8b04a", 12, 8)
    return M

# ================================================================ cabin
CAB_W, CAB_D, WALL_H, LR = 3, 5, 1.7, .11
LOG, LOG_D = "#8b5a2b", "#6a4220"
BARK = [["#4a2c14", "#5e3a1c", "#74482a", "#8a5a32", "#9c6a3c"], ["#42260f", "#553218", "#683f22", "#7c4f2c", "#8e5e36"]]
def log(M, a, b, r, col, segs=9, step=.17):
    """A painted log like the log seat's: irregular bark with deep grooves, knots and a little moss on top,
    and cut ends showing a bark rim and growth rings."""
    a, b = Vector(a), Vector(b); L = (b - a).length; ax = (b - a).normalized()
    side = Vector((0, 0, 1)); right = ax.cross(side).normalized()
    pal = BARK[0 if col == LOG else 1]; seed = a.x * 3.1 + a.y * 5.7 + a.z * 11.3
    bm = bmesh.new(); steps = max(3, int(L / step)); rings = []
    for j in range(steps + 1):
        t = j / steps; ring = []
        for k in range(segs):
            th = math.tau * k / segs; rr = r * (1 + .08 * (vnoise(th * 2.2 + seed, t * L * 3) - .5) + .03 * math.sin(th * 7 + seed))
            ring.append(bm.verts.new(a + ax * (t * L) + (right * math.cos(th) + side * math.sin(th)) * rr))
        rings.append(ring)
    for j in range(steps):
        for k in range(segs):
            bm.faces.new((rings[j][k], rings[j][(k + 1) % segs], rings[j + 1][(k + 1) % segs], rings[j + 1][k]))
    for ring, end, sgn in ((rings[0], a, -1), (rings[-1], b, 1)):   # ends: bands for a bark rim and growth rings
        prev = ring
        for f, dz in ((.86, .003), (.6, .005), (.32, .006)):
            cur = [bm.verts.new(end + ax * sgn * dz + (v.co - end) * f) for v in ring]
            for k in range(segs):
                k2 = (k + 1) % segs; bm.faces.new((prev[k], prev[k2], cur[k2], cur[k]))
            prev = cur
        cen = bm.verts.new(end + ax * sgn * .008)
        for k in range(segs):
            bm.faces.new((prev[k], prev[(k + 1) % segs], cen))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    def fn(c, n):
        rel = c - a; along = rel.dot(ax)
        if abs(n.dot(ax)) > .75:   # a cut end
            d = (rel - ax * along).length / r
            return "#4e3018" if d > .82 else ("#c9975f" if d > .5 else "#e0b87e" if d > .25 else "#b8834a")   # bark rim, sapwood, heartwood, pith
        th = math.atan2(rel.dot(side), rel.dot(right))
        if rel.dot(side) > r * .65 and vnoise(along * 1.4 + seed, 2.7) > .7: return "#5a7a34" if vnoise(along * 5, th * 3) > .5 else "#4a6a2c"   # moss
        if vnoise(along * .8 + seed * .3, th * 1.3 + 4.1) > .88: return "#3a2210"   # a knot
        g = .65 * vnoise(th * 4 + seed, along * 1.8) + .35 * vnoise(th * 11, along * 6 + seed)
        return pal[min(4, int(g * 5.2))]
    M.add_bm(bm, col, colorfn=fn)

def grain(base, dark, light, along="x", scale=7):
    """Colour function for planks: lengthwise grain streaks."""
    def fn(c, n):
        u = c.y if along == "x" else c.x
        if abs(n.z) < .3 and along == "x": u = c.z + c.y
        v = vnoise(u * scale * 3, (c.x if along == "x" else c.y) * 1.2)
        return dark if v < .3 else light if v > .74 else base
    return fn

def mottle(cols, k=4.0):
    """Colour function: stone or plaster with patchy colour."""
    def fn(c, n):
        v = vnoise(c.x * k + c.z * 1.3, c.y * k + c.z * 2.1)
        return cols[min(len(cols) - 1, int(v * len(cols)))]
    return fn

def log_courses(M, a, b, h, r, skip=None):
    n = int(h / (r * 1.8))
    for i in range(n):
        z = r + i * r * 1.8
        if skip and skip[0] <= z <= skip[1]:
            continue
        log(M, (a[0], a[1], z), (b[0], b[1], z), r, LOG if i % 2 == 0 else LOG_D)

def cabin_outside():
    M = Model()
    w, d, h, r = CAB_W, CAB_D, WALL_H, LR
    # foundation and dark timber core (no gaps to the grass), floor
    rbox(M, (w / 2, d / 2, .03), (w + .36, d + .36, .06), "#6e6c66", .02)
    for (x0, y0, x1, y1) in ((-.18, -.18, w + .18, -.18), (-.18, d + .18, w + .18, d + .18), (-.18, -.18, -.18, d + .18), (w + .18, -.18, w + .18, d + .18)):
        n = int(max(abs(x1 - x0), abs(y1 - y0)) / .26)
        for k in range(n):   # a footing of fieldstones
            t = (k + .5) / n; x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            rbox(M, (x, y, .08), (.27 if x0 != x1 else .2, .2 if x0 != x1 else .27, .16 + .04 * hash2(k, x0 + y0)), STONE[int(hash2(k, 3 + x0) * 4) % 4], .05, segs=2)
    rbox(M, (w / 2, d / 2, h / 2), (w - .04, d - .04, h), "#3a2414", .02)
    # log walls with crossing ends at the corners
    log_courses(M, (-.16, 0), (w + .16, 0), h, r)
    log_courses(M, (0, -.16), (0, d + .16), h, r)
    log_courses(M, (w, -.16), (w, d + .16), h, r)
    log_courses(M, (-.16, d), (1.05, d), h, r)
    log_courses(M, (1.95, d), (w + .16, d), h, r)
    log_courses(M, (1.05, d), (1.95, d), h, r, skip=(0, 1.32))
    n_logs = int(h / (r * 1.8))
    ang = 34
    ridge = h + math.tan(math.radians(ang)) * (w / 2) + .12
    # gables: shortening logs, each stopping under the roof slope
    for y in (0, d):
        for i in range(6):
            z = r + (n_logs + i) * r * 1.8
            inset = (z + r - h) / math.tan(math.radians(ang)) + .02
            if inset > w / 2 - .1:
                break
            log(M, (inset, y, z), (w - inset, y, z), r, LOG if i % 2 else LOG_D)
        # solid gable triangle behind the logs
        bm = bmesh.new()
        vs = [bm.verts.new((0, y + (.03 if y == 0 else -.03), h)), bm.verts.new((w, y + (.03 if y == 0 else -.03), h)), bm.verts.new((w / 2, y + (.03 if y == 0 else -.03), ridge - .15))]
        bm.faces.new(vs)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        M.add_bm(bm, "#3a2414", smooth=False)   # one triangle: the game draws both sides
    # roof: two thick bevelled planes of overlapping shingle boards, a ridge cap
    run = w / 2 + .38
    slope = run / math.cos(math.radians(ang))
    for sg in (-1, 1):
        cx = w / 2 + sg * (run / 2 - .17)
        cz = ridge - math.tan(math.radians(ang)) * (run / 2 - .17) - .1
        rbox(M, (cx, d / 2, cz), (slope, d + .5, .1), "#3e2a1c", .03, rot=(0, sg * ang, 0))
        # rows of hand-split shingles, every one a slightly different shade
        x0, z0 = w / 2 + sg * (w / 2 + .38) , ridge - math.tan(math.radians(ang)) * (w / 2 + .38) - .02
        for rr in range(10):
            t0, t1 = rr / 10, (rr + 1.25) / 10
            xa, xb = x0 + (w / 2 - x0) * t0, x0 + (w / 2 - x0) * t1; za, zb = z0 + (ridge - .05 - z0) * t0, z0 + (ridge - .05 - z0) * t1
            L = math.hypot(xb - xa, zb - za); a2 = math.degrees(math.atan2(zb - za, xb - xa)); off = .11 if rr % 2 else 0
            yy = -.26 - off
            while yy < d + .26:
                wdt = .18 + .08 * hash2(int(yy * 50), rr); y1 = min(d + .26, yy + wdt)
                if y1 - max(-.26, yy) > .04:
                    col = ["#5a3a26", "#6a4630", "#4e3220", "#735038", "#5e4028", "#664229"][int(hash2(int(yy * 37), rr * 7 + sg) * 6)]
                    rbox(M, ((xa + xb) / 2, (max(-.26, yy) + y1) / 2, (za + zb) / 2 + .08 + (rr % 2) * .035), (L, y1 - max(-.26, yy) - .012, .03), col, 0, rot=(0, -a2, 0), segs=1)
                yy += wdt
    cyl(M, (w / 2, -.3, ridge + .02), (w / 2, d + .3, ridge + .02), .09, "#3e2a1c", 10)
    # stone chimney rising from inside the walls through the roof
    cx, cy = w - .6, 1.1
    z = h - .1
    i = 0
    # a solid core so no roof boards show between the stones, and stones that overlap a little
    rbox(M, (cx, cy, (h - .1 + ridge + .62) / 2), (.42, .42, ridge + .72 - h), "#6e6a64", .01, segs=1)
    while z < ridge + .62:
        rbox(M, (cx + (.015 if i % 2 else -.015), cy, z + .085), (.46, .46, .19), STONE[i % 3], .035, cuts=2, colorfn=mottle([STONE[i % 3], STONE[(i + 1) % 4], "#7a7872"], 9))
        z += .17
        i += 1
    rbox(M, (cx, cy, z + .04), (.58, .58, .08), "#6a6864", .025)
    rbox(M, (cx, cy, z + .03), (.3, .3, .1), "#1a1410", .02)
    # windows: glowing panes, frames, sills; shutters and a flower box at the front
    for y in (1.4, 3.4):
        for x, sx in ((-.1, -1), (w + .1, 1)):
            rbox(M, (x, y, 1.0), (.04, .6, .46), "#ffd98a", 0, segs=1, glow=True)
            for dy in (-.31, .31):
                rbox(M, (x + sx * .03, y + dy, 1.0), (.06, .06, .56), WOOD_D, .015)
            rbox(M, (x + sx * .03, y, 1.26), (.06, .68, .06), WOOD_D, .015)
            rbox(M, (x + sx * .04, y, 1.0), (.04, .04, .46), WOOD_D, .01)
            rbox(M, (x + sx * .06, y, .74), (.12, .74, .05), WOOD_L, .015)
    rbox(M, (.55, d + .1, 1.0), (.5, .04, .4), "#ffd98a", 0, segs=1, glow=True)
    rbox(M, (.55, d + .13, 1.0), (.56, .05, .05), WOOD_D, .015)
    rbox(M, (.55, d + .13, 1.0), (.05, .05, .46), WOOD_D, .015)
    for x in (.18, .92):
        rbox(M, (x, d + .14, 1.0), (.13, .03, .48), "#2f6a3a", .01)
    rbox(M, (.55, d + .2, .74), (.62, .16, .1), WOOD_D, .02)
    for i, col in enumerate(["#e04a6a", "#f2c94c", "#e04a6a", "#ffffff", "#e04a6a"]):
        ell(M, (.31 + i * .12, d + .2, .83), (.05, .05, .05), col, 12, 8)
        ell(M, (.31 + i * .12, d + .22, .79), (.06, .04, .03), "#3a8c44", 12, 8)
    # door frame, void behind the doorway, porch step
    rbox(M, (1.04, d + .06, .7), (.08, .1, 1.4), WOOD_D, .02)
    rbox(M, (1.96, d + .06, .7), (.08, .1, 1.4), WOOD_D, .02)
    rbox(M, (1.5, d + .06, 1.38), (1.0, .1, .08), WOOD_D, .02)
    rbox(M, (1.5, d - .3, .67), (.92, .36, 1.34), "#000000", 0, segs=1, glow=True)   # set back from the door so the two never fight
    rbox(M, (1.5, d + .35, .05), (1.3, .5, .1), "#8a8a86", .03)
    # woodpile against the right wall
    for row in range(3):
        for i in range(5 - row):
            yy = 1.0 + i * .2 + row * .1
            cyl(M, (w + .2, yy, .1 + row * .17), (w + .62, yy, .1 + row * .17), .085, "#7a4c28" if (i + row) % 2 else "#8a5a32", 12)
            cyl(M, (w + .62, yy, .1 + row * .17), (w + .63, yy, .1 + row * .17), .075, "#d8b07a", 12, bev=0)
    # the void and window glows are drawn unlit
    M_glow = Model()
    return M

IN_W, IN_D = 5, 7
_ROOM_CACHE = {}
def room_part(fn, part):
    """Rooms come in three meshes so a wallpaper or floor set can take the place of the walls or floor:
    <room> (windows, shelves, door posts...), <room>_walls and <room>_floor."""
    if fn not in _ROOM_CACHE: _ROOM_CACHE[fn] = fn()
    return _ROOM_CACHE[fn][part]

def cabin_inside():
    M, MW, MF = Model(), Model(), Model()
    w, d, h, r = IN_W, IN_D, 2.2, .12
    for i in range(int(w / .5)):
        rbox(MF, (.25 + i * .5, d / 2, -.03), (.49, d, .06), "#b07a48" if i % 2 else "#a06a3c", .012, segs=2)
    log_courses(MW, (-.1, -.05), (w + .1, -.05), h, r)
    log_courses(MW, (-.05, -.1), (-.05, d + .1), h, r)
    log_courses(MW, (w + .05, -.1), (w + .05, d + .1), h, r)
    log_courses(MW, (-.1, d + .05), (2.05, d + .05), .5, r)
    log_courses(MW, (2.95, d + .05), (w + .1, d + .05), .5, r)
    rbox(M, (2.0, d + .05, .45), (.08, .12, .9), WOOD_D, .02)
    rbox(M, (3.0, d + .05, .45), (.08, .12, .9), WOOD_D, .02)
    # side windows on the inner wall face: frame, bars, sill, curtains on a rod
    for x, sx in ((.08, 1), (w - .08, -1)):
        rbox(M, (x, 4.6, 1.3), (.03, .78, .6), "#a8e0ff", 0, segs=1, glow=True)
        for dy in (-.41, .41):
            rbox(M, (x + sx * .03, 4.6 + dy, 1.3), (.06, .06, .7), WOOD_L, .015)
        rbox(M, (x + sx * .03, 4.6, 1.63), (.06, .88, .06), WOOD_L, .015)
        rbox(M, (x + sx * .03, 4.6, .97), (.06, .88, .06), WOOD_L, .015)
        rbox(M, (x + sx * .04, 4.6, 1.3), (.03, .03, .6), WOOD_L, .008)
        rbox(M, (x + sx * .04, 4.6, 1.3), (.03, .78, .03), WOOD_L, .008)
        rbox(M, (x + sx * .08, 4.6, .93), (.14, .96, .04), WOOD, .015)
        cyl(M, (x + sx * .1, 4.0, 1.72), (x + sx * .1, 5.2, 1.72), .015, WOOD_D, 10)
        for dy in (-.5, .5):
            blobs(M, [('ELLIPSOID', (x + sx * .12, 4.6 + dy + k * .05 * (1 if dy > 0 else -1), 1.32), .06, (.6, 1, 7)) for k in (-1, 0, 1)], "#b8433a", res=.02)
    # wall shelf: brackets, jars with lids, books, a potted plant
    sx = w - .12
    rbox(M, (sx - .12, 3.2, 1.42), (.3, 1.1, .05), WOOD_L, .015)
    for y in (2.8, 3.6):
        rbox(M, (sx - .03, y, 1.32), (.06, .05, .16), WOOD_D, .012)
        rbox(M, (sx - .1, y, 1.36), (.16, .05, .05), WOOD_D, .012, rot=(0, -35, 0))
    for y, hh, col, lid in ((2.82, .2, "#bfe6f0", "#c0392b"), (3.02, .16, "#f0c860", "#3a6ea8"), (3.2, .24, "#a8d890", "#e6b52c")):
        lathe(M, (sx - .14, y, 1.445), [(.0001, 0), (.05, 0), (.056, .02), (.056, hh - .02), (.04, hh), (.0001, hh)], col, 16)
        lathe(M, (sx - .14, y, 1.445 + hh), [(.0001, 0), (.045, 0), (.05, .02), (.045, .035), (.0001, .035)], lid, 16)
    for k, col in enumerate(("#2a6aa8", "#c0392b", "#3a8c44")):
        rbox(M, (sx - .14, 3.42 + k * .07, 1.56), (.18, .06, .24 - k * .02), col, .01)
    lathe(M, (sx - .14, 3.68, 1.445), [(.0001, 0), (.05, 0), (.07, .12), (.075, .13), (.0001, .13)], "#c87a4a", 16)
    blobs(M, [('BALL', (sx - .14, 3.68, 1.66), .1), ('BALL', (sx - .1, 3.64, 1.73), .07), ('BALL', (sx - .18, 3.7, 1.7), .07)], "#4a9a3e", res=.015)
    for y in (1.4, 2.8, 4.2, 5.6):
        rbox(MF, (w / 2, y, .002), (w, .02, .004), "#7a5030", 0, segs=1)
    return {"rest": M, "walls": MW, "floor": MF}

# ================================================================ trees
def tree_pine():
    M = Model()
    lathe(M, (0, 0, 0), [(.0001, 0), (.14, 0), (.12, .3), (.09, .9), (.0001, .9)], "#6a4424", 12)
    for i, (z, r, hh, col) in enumerate([(.45, .82, 1.2, "#2a6e34"), (.95, .68, 1.1, "#2f7a3a"), (1.45, .52, 1.0, "#3a8c44"), (1.95, .34, .85, "#47a052")]):
        lathe(M, (0, 0, z), [(.0001, -.02), (r * .9, 0), (r, .06), (r * .55, hh * .5), (.0001, hh)], col, 18)
    return M

def tree_round():
    M = Model()
    lathe(M, (0, 0, 0), [(.0001, 0), (.17, 0), (.13, .3), (.11, 1.3), (.0001, 1.3)], "#7a5030", 12)
    tube(M, [(0, 0, 1.0), (.18, .05, 1.2), (.3, .1, 1.4)], .05, "#7a5030", r_end=.03)
    blobs(M, [('BALL', (0, 0, 1.7), .7), ('BALL', (.35, .2, 1.45), .45), ('BALL', (-.3, -.1, 1.95), .42), ('BALL', (.1, .25, 2.15), .32), ('BALL', (-.25, .3, 1.55), .4)], "#4a9a3e", res=.06)
    return M

def tree_birch():
    M = Model()
    lathe(M, (0, 0, 0), [(.0001, 0), (.11, 0), (.09, .2), (.07, 2.0), (.0001, 2.0)], "#f0ece0", 12)
    for z, a in ((.45, 0), (1.0, 2.2), (1.5, 4.1)):
        rbox(M, (math.cos(a) * .085, math.sin(a) * .085, z), (.05, .05, .07), "#2a2a2a", .01, rot=(0, 0, math.degrees(a)))
    blobs(M, [('BALL', (0, 0, 2.0), .5), ('BALL', (.2, .15, 1.7), .35), ('BALL', (-.18, -.1, 2.3), .32)], "#9ccc5a", res=.05)
    return M

def fence():
    """One tile of tall palisade: sharpened log posts on two rails (x 0..1, along the wall)."""
    M = Model()
    for i in range(3):
        x, h = .17 + i * .33, 2.1 + (i % 2) * .12
        lathe(M, (x, 0, 0), [(.0001, 0), (.16, 0), (.155, h * .5), (.15, h), (.0001, h + .22)], "#8a5a32" if i % 2 else "#7a4c28", 10)
    for z in (.5, 1.6):
        rbox(M, (.5, -.16, z), (1.02, .07, .12), "#5e3a1c", .02)
    return M

def gate_frame():
    """Gateway 3 tiles wide: two tall posts and a crossbeam with a little roof."""
    M = Model()
    for x in (-.08, 3.08):
        lathe(M, (x, 0, 0), [(.0001, 0), (.2, 0), (.19, 2.9), (.0001, 3.0)], "#6e4424", 12)
    rbox(M, (1.5, 0, 2.75), (3.6, .26, .22), "#5e3a1c", .04)
    rbox(M, (1.5, 0, 3.0), (3.9, .7, .08), "#4a3122", .03, rot=(0, 0, 0))
    return M

def gate_leaf():
    """One gate door, 1.5 tiles wide, hinged at x=0: planks with a Z brace."""
    M = Model()
    for i in range(5):
        lathe(M, (.15 + i * .3, 0, 0), [(.0001, 0), (.13, 0), (.13, 2.0), (.0001, 2.15)], "#8a5a32" if i % 2 else "#7a4c28", 8)
    rbox(M, (.75, 0, 1.0), (1.42, .14, 1.98), "#6a4224", .01)          # boards behind the planks: no gaps to see through
    for z in (.45, 1.6):
        rbox(M, (.75, .14, z), (1.5, .06, .14), "#5e3a1c", .02)
    rbox(M, (.75, .15, 1.02), (.1, .05, 1.3), "#5e3a1c", .015, rot=(0, 48, 0))
    return M

# ================================================================ settlement buildings
# Footprint x 0..W (across), y 0..D (depth), z up; the front with the door faces +y (y = D), like the cabin.
def sheet(M, fn, nu, nv, col, colorfn=None, both=True):
    """A cloth or board surface from a function (u, v) -> (x, y, z), u, v in 0..1."""
    bm = bmesh.new(); g = [[bm.verts.new(fn(i / nu, j / nv)) for i in range(nu + 1)] for j in range(nv + 1)]
    for j in range(nv):
        for i in range(nu):
            bm.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))
    M.add_bm(bm, col, colorfn=colorfn)   # `both` is kept for callers: the game's material draws both sides of one sheet

def ring(M, c, r, rad, col, n=24):
    tube(M, [(c[0] + math.cos(math.tau * k / n) * r, c[1] + math.sin(math.tau * k / n) * r, c[2]) for k in range(n + 1)], rad, col, res=1, bev_res=1)

def crescent(M, c, s, col):
    tube(M, [(c[0] + math.sin(a) * s, c[1], c[2] + math.cos(a) * s) for a in [math.radians(d) for d in range(40, 330, 25)]], s * .22, col, res=2)

def church():
    """A small stone church: crisp limestone walls on a plinth, stepped buttresses, quoins, lancet windows with
    stone surrounds and leaded stained glass, a shingled roof with bargeboards, a rose window, a bellcote and spire,
    and an arched oak door in a moulded surround."""
    M = Model(); W, D, H = 4.0, 6.0, 2.1; T = H + .14; ang = 33
    WALL = mottle(["#e6dfcf", "#ddd5c3", "#e9e3d6", "#d7cfbd"], 2.5); TRIM = "#cfc5b0"
    rbox(M, (W / 2, D / 2 - .05, .05), (W + .4, D + .3, .1), "#8e8a82", .02)
    rbox(M, (W / 2, D / 2, .2), (W - .26, D - .26, .22), "#bdb5a5", .03, cuts=4, colorfn=mottle(["#b8b0a0", "#c4bcac", "#aea696"], 6))   # plinth
    rbox(M, (W / 2, D / 2, H / 2 + .2), (W - .4, D - .4, H - .1), "#e4dccc", .015, cuts=6, colorfn=WALL)   # the walls
    for z in (.33, H + .12):   # string courses
        for (c, sz) in (((W / 2, .2, z), (W - .32, .06, .06)), ((W / 2, D - .2, z), (W - .32, .06, .06)), ((.2, D / 2, z), (.06, D - .32, .06)), ((W - .2, D / 2, z), (.06, D - .32, .06))):
            rbox(M, c, sz, TRIM, .015, segs=1)
    for x in (.2, W - .2):   # quoins
        for y in (.2, D - .2):
            for k in range(6):
                rbox(M, (x, y, .48 + k * .3), (.25 if k % 2 else .21, .21 if k % 2 else .25, .14), TRIM, .02, segs=1)
    bays = [.8, 2.2, 3.8, 5.2]
    for y in (1.5, 3.0, 4.5):   # stepped buttresses between the windows
        for x, sg in ((.2, -1), (W - .2, 1)):
            rbox(M, (x + sg * .1, y, .62), (.22, .3, 1.0), "#d8d0be", .02)
            rbox(M, (x + sg * .07, y, 1.32), (.16, .26, .5), "#d8d0be", .02)
            rbox(M, (x + sg * .1, y, 1.13), (.26, .32, .05), TRIM, .01, rot=(0, -sg * 30, 0), segs=1)
            rbox(M, (x + sg * .07, y, 1.6), (.2, .28, .05), TRIM, .01, rot=(0, -sg * 30, 0), segs=1)
    for y in bays:   # lancet windows: glass, lead bars, stone surround and sill
        for x, xo in ((.2, .185), (W - .2, W - .185)):
            arch_glass(M, y, xo, .78, .34, .72, "#5a8ae0" if y in (.8, 5.2) else "#e0904a", axis="x", pointed=True)
            tube(M, [(xo, y, .78), (xo, y, 1.62)], .01, "#3a3a44", res=1, segs=5, bev_res=1)
            for z in (1.0, 1.25):
                tube(M, [(xo, y - .17, z), (xo, y + .17, z)], .01, "#3a3a44", res=1, segs=5, bev_res=1)
            arch_trim(M, y, xo + (-.01 if x < 1 else .01), .74, .44, .76, .04, TRIM, axis="x", pointed=True)
            rbox(M, (x + (-.04 if x < 1 else .04), y, .72), (.12, .52, .06), TRIM, .015, segs=1)
    # gables with coping, a rose window at the front
    ridge = T + math.tan(math.radians(ang)) * (W / 2 - .2)
    for y0, y1 in ((.2, .34), (D - .34, D - .2)):
        prism(M, [(.2, T), (W - .2, T), (W / 2, ridge)], y0, y1, "#e4dccc", WALL)
    rbox(M, (W / 2, D - .2, T + .45), (.7, .1, .7), TRIM, .3, segs=3)
    cyl(M, (W / 2, D - .16, T + .45), (W / 2, D - .19, T + .45), .29, "#a874e0", 28, 0, glow=True)
    ring(M, (W / 2, D - .14, T + .45), .17, .013, "#3a3a44", 18)
    for k in range(8):
        a2 = math.tau * k / 8; tube(M, [(W / 2 + math.cos(a2) * .05, D - .14, T + .45 + math.sin(a2) * .05), (W / 2 + math.cos(a2) * .29, D - .14, T + .45 + math.sin(a2) * .29)], .012, "#3a3a44", res=1, segs=5, bev_res=1)
    # roof: boards under, rows of shingles, bargeboards along the gable edges, a ridge
    for sg in (-1, 1):
        ex = W / 2 + sg * (W / 2 + .2); ez = T - (.2 + .2) * math.tan(math.radians(ang)) + .05
        cx, cz = (ex + W / 2) / 2, (ez + ridge) / 2 + .02; Ls = math.hypot(W / 2 + .2, ridge - ez)
        rbox(M, (cx, D / 2, cz), (Ls, D + .3, .07), "#4a2e20", .015, rot=(0, sg * ang, 0), segs=1)
        shingles(M, ex, W / 2, -.15, D + .15, ez + .02, ridge + .02, 10, "#7a4a34", "#6a3e2a")
        for y in (-.16, D + .16):
            rbox(M, (cx, y, cz + .02), (Ls + .05, .05, .14), "#5a3424", .015, rot=(0, sg * ang, 0), segs=1)
    cyl(M, (W / 2, -.18, ridge + .1), (W / 2, D + .18, ridge + .1), .075, "#4a2e20", 10)
    # bellcote on the front gable: a little stone tower with an open arch, a bell, a spire and a cross
    by = D - .32; bz = ridge - .05
    rbox(M, (W / 2, by, bz + .12), (.62, .44, .34), "#e4dccc", .03, cuts=2, colorfn=WALL)
    for sx in (-.24, .24):
        rbox(M, (W / 2 + sx, by, bz + .58), (.14, .42, .6), "#e4dccc", .03)
    arch_trim(M, W / 2, by + .21, bz + .3, .34, .32, .025, TRIM)
    arch_trim(M, W / 2, by - .21, bz + .3, .34, .32, .025, TRIM)
    lathe(M, (W / 2, by, bz + .38), [(.0001, 0), (.15, .015), (.13, .08), (.09, .24), (.04, .3), (.0001, .32)], "#b88a30", 16)
    rbox(M, (W / 2, by, bz + .92), (.7, .5, .08), TRIM, .02)
    cyl(M, (W / 2, by, bz + .96), (W / 2, by, bz + 2.0), .33, "#56636f", 8, .01, r2=.015)
    ell(M, (W / 2, by, bz + 2.02), (.04, .04, .04), "#e6b52c", 10, 6)
    rbox(M, (W / 2, by, bz + 2.24), (.04, .04, .36), "#e6b52c", .01, segs=1); rbox(M, (W / 2, by, bz + 2.3), (.2, .04, .04), "#e6b52c", .01, segs=1)
    # the door: oak planks with iron straps in a moulded arch; steps, lamps, shrubs
    for k in range(6):
        x = W / 2 - .3 + k * .12
        rbox(M, (x, D - .2, .7), (.115, .05, 1.0), "#6a3a1a", .008, segs=1, cuts=5,
             colorfn=lambda c, n, k=k: ["#5a3016", "#6a3a1a", "#7a4424", "#6e3e1e"][min(3, int(vnoise(c.x * 70 + k, c.z * 2) * 4.4))])
    arch_glass(M, W / 2, D - .2, 1.2, .72, .001, "#5a3016")
    for z in (.42, 1.02):
        rbox(M, (W / 2, D - .17, z), (.66, .02, .045), "#2e2e34", .006, segs=1)
    for dx in (-.08, .08):
        ring(M, (W / 2 + dx, D - .15, .72), .045, .009, "#c8a030", 10)
    arch_trim(M, W / 2, D - .17, .22, .82, .98, .05, TRIM)
    arch_trim(M, W / 2, D - .15, .22, .96, 1.0, .035, "#d8d0be")
    for i in range(3):
        rbox(M, (W / 2, D + .32 - i * .14, .05 + i * .08), (1.5 - i * .14, .22, .1), "#a8a298", .02, cuts=2, colorfn=mottle(["#a8a298", "#9a948a", "#b2ac a2".replace(" ", "")], 7))
    for x in (.7, W - .7):
        lamp_post(M, x, D + .42)
    shrub(M, .3, D + .3, .9); shrub(M, W - .3, D + .3, .9)
    return M

def mosque():
    M = Model(); W, D, H = 4.0, 4.0, 1.9; T = H + .12
    PL = plaster("#f6eedd", "#ede3cd", "#d8cbb0")
    rbox(M, (W / 2, D / 2, .06), (W + .3, D + .3, .12), "#c8b898", .03)
    parts = [((W / 2, D / 2, H / 2 + .12), (W - .4, D - .4, H))]
    for x in (.22, W - .22):
        for y in (.22, D - .22):
            parts.append(((x, y, H / 2 + .27), (.4, .4, H + .3)))
    cut = [((W / 2, D - .2, .64), (.72, .32, 1.04), "box"), ((W / 2, D - .2, 1.16), (.36, .32, .36), "cyl")]
    bays = [1.05, 2.0, 2.95]
    for u in bays:
        if u != 2.0: cut += [((u, D - .2, 1.1), (.44, .2, .8), "box"), ((u, D - .2, 1.5), (.22, .2, .22), "cyl")]
        cut += [((u, .2, 1.1), (.44, .2, .8), "box"), ((u, .2, 1.5), (.22, .2, .22), "cyl")]
        for x in (.2, W - .2):
            cut += [((x, u, 1.1), (.2, .44, .8), "box"), ((x, u, 1.5), (.2, .22, .22), "cylx")]
    voxel_solid(M, parts, cut, .06, PL, smooth_iter=3, keep=.1)
    for u in bays:   # glass and green-and-gold pointed mouldings
        if u != 2.0:
            arch_glass(M, u, D - .29, .72, .4, .74, "#5ac8a8", pointed=True); arch_trim(M, u, D - .19, .7, .5, .76, .03, "#2a8a6a", pointed=True)
        for x, xi in ((.2, .29), (W - .2, W - .29)):
            arch_glass(M, u, xi, .72, .4, .74, "#5ac8a8", axis="x", pointed=True); arch_trim(M, u, x - (.01 if x < 1 else -.01), .7, .5, .76, .03, "#2a8a6a", axis="x", pointed=True)
    # parapet: cornice and stepped merlons; little domes on the corner towers
    for (c, s2) in (((W / 2, .2, T), (W - .2, .14, .1)), ((W / 2, D - .2, T), (W - .2, .14, .1)), ((.2, D / 2, T), (.14, D - .2, .1)), ((W - .2, D / 2, T), (.14, D - .2, .1))):
        rbox(M, c, s2, "#2a8a6a", .02, segs=1)
    for k in range(12):
        u = .45 + k * (W - .9) / 11
        for (x, y) in ((u, .2), (u, D - .2), (.2, u), (W - .2, u)):
            rbox(M, (x, y, T + .14), (.14, .14, .18), "#efe5d0", .02, segs=1); rbox(M, (x, y, T + .27), (.08, .08, .08), "#efe5d0", .02, segs=1)
    for x in (.22, W - .22):
        for y in (.22, D - .22):
            lathe(M, (x, y, T + .15), [(.22, 0), (.22, .06), (.0001, .06)], "#d8cbb0", 14); onion(M, (x, y, T + .2), .16, .22, "#2a8a6a", 16)
    # drum with windows, the dome, gold band, finial and crescent
    lathe(M, (W / 2, D / 2, T), [(1.0, 0), (1.0, .08), (.94, .1), (.94, .55), (1.0, .58), (1.0, .64), (.0001, .64)], "#f2e9d6", 32)
    for k in range(12):
        a = math.tau * k / 12; rbox(M, (W / 2 + math.cos(a) * .95, D / 2 + math.sin(a) * .95, T + .33), (.1, .1, .26), "#5ac8a8", .02, rot=(0, 0, math.degrees(a)), glow=True)
    onion(M, (W / 2, D / 2, T + .62), .92, 1.3, "#2a8a6a", 36, tip=.3)
    ring(M, (W / 2, D / 2, T + .66), .94, .035, "#e6b52c", 40)
    lathe(M, (W / 2, D / 2, T + 2.15), [(.06, 0), (.06, .06), (.03, .08), (.05, .14), (.0001, .2)], "#e6b52c", 12)
    crescent(M, (W / 2, D / 2, T + 2.48), .13, "#e6b52c")
    # minaret: square base, tapering shaft, two railed balconies, pointed cap and crescent
    mx, my = W + .1, D - .1
    rbox(M, (mx, my, .35), (.55, .55, .7), "#ece2cc", .04)
    lathe(M, (mx, my, .7), [(.24, 0), (.22, 1.6), (.2, 2.8), (.19, 3.3), (.0001, 3.3)], "#f6eedd", 20)
    for z in (2.2, 3.2):
        lathe(M, (mx, my, z), [(.2, 0), (.36, .12), (.36, .16), (.0001, .16)], "#d8cbb0", 20)
        ring(M, (mx, my, z + .38), .34, .015, "#2a8a6a", 20)
        for k in range(10):
            a = math.tau * k / 10; cyl(M, (mx + math.cos(a) * .34, my + math.sin(a) * .34, z + .16), (mx + math.cos(a) * .34, my + math.sin(a) * .34, z + .38), .012, "#2a8a6a", 6, 0)
    for z in (1.2, 1.8, 2.8):
        rbox(M, (mx, my + .23, z), (.08, .02, .18), "#5ac8a8", .01, glow=True)
    lathe(M, (mx, my, 4.0), [(.22, 0), (.24, .05), (.16, .3), (.06, .6), (.0001, .75)], "#2a8a6a", 18)
    crescent(M, (mx, my, 4.92), .08, "#e6b52c")
    # front porch: turned columns, pointed arches, a flat roof with a green edge
    xs = [.85, 1.62, 2.38, 3.15]
    for x in xs:
        column(M, x, D + .45, .12, 1.3, .07, "#f6eedd")
    rbox(M, (W / 2, D + .3, 1.48), (2.8, .85, .22), "#f2e9d6", .03); rbox(M, (W / 2, D + .3, 1.63), (2.9, .92, .07), "#2a8a6a", .02)
    rbox(M, (W / 2, D + .3, .1), (2.8, .9, .1), "#d8cbb0", .02)
    for k in range(3):
        arch_trim(M, (xs[k] + xs[k + 1]) / 2, D + .8, .12, .6, .82, .035, "#e6b52c", pointed=True)
    # door, fountain, shrubs
    for k in range(5):
        rbox(M, (W / 2 - .24 + k * .12, D - .34, .62), (.115, .05, 1.0), "#2a5a4a" if k % 2 else "#336a58", .01, segs=1)
    arch_trim(M, W / 2, D - .19, .12, .82, 1.04, .045, "#e6b52c")
    lathe(M, (.55, D + 1.1, 0), [(.3, 0), (.32, .2), (.26, .22), (.26, .12), (.0001, .12)], "#d8cbb0", 22)
    cyl(M, (.55, D + 1.1, .14), (.55, D + 1.1, .19), .25, "#6ac8f0", 22, 0, glow=True)
    lathe(M, (.55, D + 1.1, .19), [(.05, 0), (.03, .25), (.08, .3), (.0001, .33)], "#d8cbb0", 12)
    shrub(M, W - .3, D + 1.0, .85)
    return M

def gurdwara():
    M = Model(); W, D, H = 4.0, 4.0, 1.9; T = H + .12
    PL = plaster("#fdfaf2", "#f4eee0", "#ece4d4")
    rbox(M, (W / 2, D / 2, .06), (W + .3, D + .3, .12), "#e0d8c8", .03)
    parts = [((W / 2, D / 2, H / 2 + .12), (W - .4, D - .4, H))]
    cut = [((W / 2, D - .2, .64), (.72, .32, 1.04), "box"), ((W / 2, D - .2, 1.16), (.36, .32, .36), "cyl")]
    bays = [1.05, 2.0, 2.95]
    for u in bays:
        if u != 2.0: cut += [((u, D - .2, 1.05), (.4, .2, .7), "box"), ((u, D - .2, 1.4), (.2, .2, .2), "cyl")]
        cut += [((u, .2, 1.05), (.4, .2, .7), "box"), ((u, .2, 1.4), (.2, .2, .2), "cyl")]
        for x in (.2, W - .2):
            cut += [((x, u, 1.05), (.2, .4, .7), "box"), ((x, u, 1.4), (.2, .2, .2), "cylx")]
    voxel_solid(M, parts, cut, .06, PL, smooth_iter=3, keep=.1)
    for u in bays:
        if u != 2.0:
            arch_glass(M, u, D - .29, .7, .36, .7, "#ffd98a"); arch_trim(M, u, D - .19, .68, .46, .72, .03, "#e6b52c")
        for x, xi in ((.2, .29), (W - .2, W - .29)):
            arch_glass(M, u, xi, .7, .36, .7, "#ffd98a", axis="x"); arch_trim(M, u, x - (.01 if x < 1 else -.01), .68, .46, .72, .03, "#e6b52c", axis="x")
    for (c, s2) in (((W / 2, .2, T), (W - .2, .14, .1)), ((W / 2, D - .2, T), (W - .2, .14, .1)), ((.2, D / 2, T), (.14, D - .2, .1)), ((W - .2, D / 2, T), (.14, D - .2, .1)), ((W / 2, D - .19, .45), (W - .3, .04, .06))):
        rbox(M, c, s2, "#e6b52c", .02, segs=1)
    for k in range(10):   # a parapet of tiny gold domes
        u = .5 + k * (W - 1.0) / 9
        for (x, y) in ((u, .2), (u, D - .2)):
            rbox(M, (x, y, T + .12), (.12, .12, .16), "#fdfaf2", .02, segs=1); onion(M, (x, y, T + .2), .055, .09, "#f2c23a", 10)
    # the central dome: drum with lights, a ring of lotus petals, a golden dome, kalash
    lathe(M, (W / 2, D / 2, T), [(.92, 0), (.92, .45), (.98, .5), (.0001, .5)], "#fdfaf2", 32)
    for k in range(14):
        a = math.tau * k / 14; rbox(M, (W / 2 + math.cos(a) * .9, D / 2 + math.sin(a) * .9, T + .24), (.09, .09, .2), "#ffd98a", .02, rot=(0, 0, math.degrees(a)), glow=True)
    blobs(M, [('ELLIPSOID', (W / 2 + math.cos(math.tau * k / 16) * .86, D / 2 + math.sin(math.tau * k / 16) * .86, T + .56), .22, (1, 1, .5)) for k in range(16)], "#e8b030", res=.03)
    onion(M, (W / 2, D / 2, T + .5), .86, 1.25, "#f2c23a", 36, tip=.15)
    lathe(M, (W / 2, D / 2, T + 1.78), [(.1, 0), (.14, .06), (.08, .14), (.12, .22), (.05, .3), (.07, .36), (.0001, .5)], "#e8b030", 14)
    # chhatris: little pillared, domed kiosks on the corners
    for x in (.38, W - .38):
        for y in (.38, D - .38):
            rbox(M, (x, y, T + .04), (.5, .5, .08), "#fdfaf2", .02)
            for sx in (-.17, .17):
                for sy in (-.17, .17):
                    cyl(M, (x + sx, y + sy, T + .08), (x + sx, y + sy, T + .5), .025, "#fdfaf2", 8, .005)
            rbox(M, (x, y, T + .53), (.48, .48, .06), "#e6b52c", .02); onion(M, (x, y, T + .56), .2, .3, "#f2c23a", 18)
    # porch with scalloped arches
    xs = [.95, 1.65, 2.35, 3.05]
    for x in xs:
        column(M, x, D + .45, .12, 1.25, .065, "#fdfaf2")
    rbox(M, (W / 2, D + .3, 1.42), (2.5, .85, .2), "#fdfaf2", .03); rbox(M, (W / 2, D + .3, 1.56), (2.6, .92, .07), "#e6b52c", .02)
    rbox(M, (W / 2, D + .3, .1), (2.6, .9, .1), "#ece4d4", .02)
    for k in range(3):
        cx = (xs[k] + xs[k + 1]) / 2
        tube(M, [(cx - .3 + .6 * j / 12, D + .8, 1.08 + .2 * math.sin(math.pi * j / 12) + .03 * math.sin(math.pi * j / 2)) for j in range(13)], .03, "#e6b52c", res=2)
    for k in range(5):
        rbox(M, (W / 2 - .24 + k * .12, D - .34, .62), (.115, .05, 1.0), "#8a5a1a" if k % 2 else "#9a6a2a", .01, segs=1)
    arch_trim(M, W / 2, D - .19, .12, .82, 1.04, .045, "#e6b52c")
    # Nishan Sahib: a tall pole wrapped in saffron cloth, the flag with a khanda
    fx, fy = -.6, D + .45
    rbox(M, (fx, fy, .22), (.5, .5, .44), "#fdfaf2", .04); rbox(M, (fx, fy, .47), (.55, .55, .06), "#e6b52c", .02)
    lathe(M, (fx, fy, .5), [(.06, 0), (.05, 4.0), (.0001, 4.0)], "#f28a1a", 10)
    for k in range(14):
        tube(M, [(fx + .055 * math.cos(a), fy + .055 * math.sin(a), .6 + k * .27 + a / math.tau * .27) for a in [math.tau * j / 8 for j in range(9)]], .008, "#d86a10", res=1)
    lathe(M, (fx, fy, 4.5), [(.09, 0), (.04, .25), (.0001, .3)], "#e6b52c", 10)
    wavy_cloth(M, (fx + .05, fy, 3.75), 1.05, .62, "#f28a1a", amp=.07, waves=1.3)
    ring(M, (fx + .58, fy + .03, 4.06), .1, .018, "#1a3a8a", 18)
    rbox(M, (fx + .58, fy + .03, 4.06), (.025, .02, .3), "#1a3a8a", .005, segs=1)
    tube(M, [(fx + .44, fy + .03, 3.94), (fx + .5, fy + .03, 4.1), (fx + .58, fy + .03, 4.2)], .012, "#1a3a8a"); tube(M, [(fx + .72, fy + .03, 3.94), (fx + .66, fy + .03, 4.1), (fx + .58, fy + .03, 4.2)], .012, "#1a3a8a")
    shrub(M, W + .15, D + .85, .85)
    return M

def community_centre():
    M = Model(); W, D, H = 5.0, 3.0, 1.75
    rbox(M, (W / 2, D / 2, .06), (W + .3, D + .3, .12), "#9a948a", .03)
    for i in range(9):   # log walls with crossed, overhanging corners
        z = .2 + i * .19
        for y in (.25, D - .25):
            cyl(M, (-.08, y, z), (W + .08, y, z), .1, "#8b5a2b" if i % 2 else "#6e4424", 10, .03)
        for x in (.25, W - .25):
            cyl(M, (x, -.08, z + .095), (x, D + .08, z + .095), .1, "#8b5a2b" if i % 2 else "#6e4424", 10, .03)
    rbox(M, (W / 2, D / 2, .9), (W - .5, D - .5, 1.6), "#5a3a20", .02)   # inside, seen through the windows
    # gable ends of vertical boards
    ridge = H + 1.0
    for x0, x1 in ((.18, .33), (W - .33, W - .18)):
        bm_pts = [(.25, H + .12), (D - .25, H + .12), (D / 2, ridge)]
        bm = bmesh.new(); a = [bm.verts.new((x0, y, z)) for y, z in bm_pts]; b = [bm.verts.new((x1, y, z)) for y, z in bm_pts]
        bm.faces.new(a); bm.faces.new(list(reversed(b)))
        for i2 in range(3):
            j2 = (i2 + 1) % 3; bm.faces.new((a[i2], b[i2], b[j2], a[j2]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        M.add_bm(bm, "#7a4a24", smooth=False, colorfn=lambda c, n: "#6a3e1c" if (c.y * 6) % 1 < .12 else "#7e4c26")
    # roof: shingle rows down both slopes (ridge along x), on a solid deck so the sky never shows between them
    for sg in (-1, 1):
        y0 = D / 2 + sg * (D / 2 + .3)
        Ld, angd = math.hypot(D / 2 - y0, ridge - H), math.degrees(math.atan2(ridge - H, abs(D / 2 - y0)))
        rbox(M, (W / 2, (y0 + D / 2) / 2, (H + .02 + ridge) / 2 - .02), (W + .5, Ld + .06, .06), "#2c3e52", 0, rot=(-sg * angd, 0, 0), segs=1)
        for r in range(8):
            t0, t1 = r / 8, (r + 1.12) / 8
            ya, yb = y0 + (D / 2 - y0) * t0, y0 + (D / 2 - y0) * t1
            za, zb = H + .02 + (ridge - H) * t0, H + .02 + (ridge - H) * t1
            L = math.hypot(yb - ya, zb - za); ang = math.degrees(math.atan2(zb - za, abs(yb - ya)))
            for k in range(17):
                off = .16 if r % 2 else 0; xa = -.25 + k * .32 - off; xb = xa + .31
                xa, xb = max(-.25, xa), min(W + .25, xb)
                if xb - xa < .05: continue
                rbox(M, ((xa + xb) / 2, (ya + yb) / 2, (za + zb) / 2 + .04 + (r % 2) * .02), (xb - xa - .015, L, .045), "#4a6a8a" if (k + r) % 3 else "#3e5c7a", 0, rot=(-sg * ang, 0, 0), segs=1)
    cyl(M, (-.28, D / 2, ridge + .05), (W + .28, D / 2, ridge + .05), .07, "#33465e", 10)
    # chimney of stones
    for i in range(9):
        rbox(M, (W - .9 + (.015 if i % 2 else -.015), .8, H + .3 + i * .17), (.42, .42, .18), STONE[i % 4], .03)
    rbox(M, (W - .9, .8, H + 1.85), (.52, .52, .08), "#6a6864", .02)
    # porch: lean-to roof on posts, deck, rails with balusters
    py = D + .75
    for x in (.35, 1.55, 3.45, W - .35):
        lathe(M, (x, py, .12), [(.07, 0), (.06, .08), (.055, 1.2), (.075, 1.27), (.0001, 1.27)], "#7a4a24", 10)
    rbox(M, (W / 2, D + .45, .1), (W + .1, 1.0, .08), "#a07040", .02)
    for k in range(14):
        rbox(M, (.2 + k * .36, D + .45, .145), (.34, .95, .01), "#8a5a32" if k % 2 else "#9a6a3e", .004, segs=1)
    for sg2 in range(6):
        rbox(M, (W / 2, D + .15 + sg2 * .18, 1.6 - sg2 * .045 + (sg2 % 2) * .018), (W + .3, .2, .045), "#4a6a8a" if sg2 % 2 else "#3e5c7a", .012, rot=(-14, 0, 0), segs=1)
    for x0, x1 in ((.35, 1.55), (3.45, W - .35)):
        tube(M, [(x0, py, .6), (x1, py, .6)], .03, "#7a4a24"); tube(M, [(x0, py, .25), (x1, py, .25)], .022, "#7a4a24")
        n = int((x1 - x0) / .16)
        for k in range(1, n):
            cyl(M, (x0 + k * (x1 - x0) / n, py, .25), (x0 + k * (x1 - x0) / n, py, .6), .016, "#8a5a32", 6, 0)
    # windows with frames, mullions, green shutters; the door; the sign
    for x in (1.0, 4.0):
        rbox(M, (x, D - .18, 1.0), (.8, .04, .6), "#ffd98a", .01, glow=True)
        for (c, s3) in (((x, D - .14, 1.31), (.9, .06, .06)), ((x, D - .14, .69), (.96, .1, .07)), ((x - .44, D - .14, 1.0), (.06, .06, .66)), ((x + .44, D - .14, 1.0), (.06, .06, .66)), ((x, D - .14, 1.0), (.03, .03, .6)), ((x, D - .14, 1.0), (.8, .03, .03))):
            rbox(M, c, s3, "#5a3a1a", .01, segs=1)
        for sx in (-.62, .62):
            rbox(M, (x + sx, D - .12, 1.0), (.26, .04, .66), "#34a058", .015)
            for k in range(4):
                rbox(M, (x + sx, D - .1, .78 + k * .15), (.24, .01, .03), "#2a8048", .004, segs=1)
    for y in (.9, 2.1):
        for x in (.14, W - .14):
            rbox(M, (x, y, 1.0), (.04, .6, .5), "#ffd98a", .01, glow=True); rbox(M, (x, y, .72), (.1, .7, .06), "#5a3a1a", .01, segs=1)
    for k in range(5):
        rbox(M, (W / 2 - .28 + k * .14, D - .16, .66), (.135, .05, 1.1), "#3a6a9a" if k % 2 else "#4a7aaa", .01, segs=1)
    rbox(M, (W / 2, D - .14, 1.24), (.86, .08, .08), "#5a3a1a", .01, segs=1); ell(M, (W / 2 + .22, D - .12, .66), (.03, .03, .03), "#e6b52c", 8, 6)
    rbox(M, (W / 2, D - .1, 1.52), (1.8, .05, .36), "#f2e6c8", .02); rbox(M, (W / 2, D - .12, 1.52), (1.92, .04, .46), "#6a4220", .02)
    for k in range(9):   # painted letters on the sign
        rbox(M, (W / 2 - .64 + k * .16, D - .07, 1.52), (.08, .01, .16 if k % 3 else .1), "#3a6a9a", .005, segs=1)
    # bunting along the porch, notice board, bench, flagpole with a flag, planters
    tube(M, [(.35, py, 1.3), (1.55, py, 1.18), (2.5, py, 1.3), (3.45, py, 1.18), (W - .35, py, 1.3)], .006, "#ffffff")
    for k in range(12):
        x = .45 + k * .38; z = 1.24 - .05 * math.sin((x - .35) / 1.2 * math.pi) ** 2
        prism(M, [(x - .07, z), (x + .07, z), (x, z - .16)], py - .005, py + .005, ["#e04a4a", "#f2c94c", "#34c759", "#4a8ae8"][k % 4])
    rbox(M, (.95, D + .78, .95), (.55, .05, .6), "#a87040", .02); rbox(M, (.95, D + .8, .95), (.45, .02, .5), "#f2ead8", .01)
    for (px, pz, pc) in ((.82, 1.08, "#ffffff"), (1.05, 1.02, "#f2c94c"), (.9, .85, "#8ad0f0")):
        rbox(M, (px, D + .82, pz), (.14, .01, .12), pc, .003, segs=1)
    rbox(M, (3.95, D + 1.0, .36), (.95, .3, .05), "#a86a30", .015)
    for sx in (-.4, .4):
        rbox(M, (3.95 + sx, D + 1.0, .18), (.06, .26, .34), "#4a3018", .01)
    rbox(M, (3.95, D + 1.13, .55), (.95, .05, .28), "#a86a30", .015)
    lathe(M, (W + .4, D + .5, 0), [(.06, 0), (.035, .1), (.03, 3.0), (.0001, 3.0)], "#c0c8d0", 10)
    ell(M, (W + .4, D + .5, 3.04), (.05, .05, .05), "#e6b52c", 10, 6)
    wavy_cloth(M, (W + .42, D + .5, 2.5), .7, .42, "#34c759", amp=.05, waves=1.2)
    for x in (.3, W - .3):
        rbox(M, (x, D + 1.15, .16), (.42, .32, .3), "#8a5a32", .03); shrub(M, x, D + 1.15, .7)
    return M

def hospital_tent():
    M = Model(); W, D = 3.0, 3.0; eave, ridge = 1.05, 1.95
    CANVAS = lambda c, n: "#ece4d2" if (c.y * 3.2) % 1 < .93 else "#d8ceb8"   # seams in the canvas
    rbox(M, (W / 2, D / 2, .03), (W + .2, D + .2, .06), "#b8aa88", .02)   # groundsheet
    for sg in (-1, 1):   # the two sagging canvas slopes
        sheet(M, lambda u, v, sg=sg: (W / 2 + sg * (1 - v) * (W / 2 + .12), -.08 + u * (D + .16), ridge - (ridge - eave + .05) * (1 - v) - .07 * math.sin(math.pi * u * 3) ** 2 * (1 - abs(v - .5) * 2)), 18, 8, "#ece4d2", CANVAS)
    # back wall, front gable with a red cross, rolled-up door flaps
    sheet(M, lambda u, v: (u * W, .02, v * (eave + (ridge - eave) * (1 - abs(u - .5) * 2))), 12, 8, "#e4dcc8", CANVAS)
    for sx in (0, W):
        sheet(M, lambda u, v, sx=sx: (sx + (.02 if sx == 0 else -.02), .02 + u * (D - .04), v * eave), 10, 5, "#e4dcc8", CANVAS)
    sheet(M, lambda u, v: (u * W, D - .02, eave - .05 + v * ((ridge - eave) * (1 - abs(u - .5) * 2) + .05)), 12, 6, "#e4dcc8", CANVAS)
    rbox(M, (W / 2, D - .01, 1.45), (.36, .02, .1), "#d8322e", .01, segs=1); rbox(M, (W / 2, D - .01, 1.45), (.1, .02, .36), "#d8322e", .01, segs=1)
    for sx in (.35, W - .35):
        cyl(M, (sx, D - .02, .25), (sx, D - .02, eave - .05), .07, "#ddd4be", 12, .02)
    # poles, ridge pole, guy ropes to pegs
    for y in (0, D):
        cyl(M, (W / 2, y, 0), (W / 2, y, ridge + .15), .04, "#7a5a3a", 8, .01)
    cyl(M, (W / 2, -.05, ridge + .02), (W / 2, D + .05, ridge + .02), .03, "#7a5a3a", 8, .01)
    for (gx, gy, tx, ty, tz) in ((-.7, -.4, -.05, .1, eave), (W + .7, -.4, W + .05, .1, eave), (-.7, D + .4, -.05, D - .1, eave), (W + .7, D + .4, W + .05, D - .1, eave), (W / 2, -.9, W / 2, -.05, ridge + .1), (W / 2, D + .9, W / 2, D + .05, ridge + .1)):
        tube(M, [(gx, gy, .03), (tx, ty, tz)], .008, "#c8b890", res=1); cyl(M, (gx, gy, -.02), (gx, gy, .1), .025, "#5a4a3a", 6, 0)
    # three cots: frames, mattresses, pillows, blankets
    for k in range(3):
        x = .55 + k * .95
        for sx in (-.27, .27):
            tube(M, [(x + sx, .75, .3), (x + sx, 2.45, .3)], .02, "#8a8a90"); cyl(M, (x + sx, .8, 0), (x + sx, .8, .3), .02, "#8a8a90", 6, 0); cyl(M, (x + sx, 2.4, 0), (x + sx, 2.4, .3), .02, "#8a8a90", 6, 0)
        rbox(M, (x, 1.6, .33), (.56, 1.66, .08), "#f6f2ea", .03)
        blobs(M, [('ELLIPSOID', (x, .95, .41), .1, (1.8, 1.0, .5))], "#ffffff", res=.02)
        sheet(M, lambda u, v, x=x: (x - .3 + u * .6, 1.4 + v * .95, .38 + .02 * math.sin(u * math.pi) - (.12 if u < .06 or u > .94 else 0)), 8, 6, "#7a9ac8")
    # medicine cabinet and a hanging lantern
    rbox(M, (2.7, 2.7, .4), (.4, .35, .8), "#d8d0c0", .03)
    rbox(M, (2.7, 2.88, .62), (.18, .01, .05), "#d8322e", .005, segs=1); rbox(M, (2.7, 2.88, .62), (.05, .01, .18), "#d8322e", .005, segs=1)
    for k in range(3):
        lathe(M, (2.58 + k * .12, 2.66, .8), [(.04, 0), (.04, .1), (.02, .13), (.02, .16), (.0001, .16)], ["#8ad0f0", "#e8b05a", "#a8e08a"][k], 10)
    tube(M, [(W / 2, 1.5, ridge), (W / 2, 1.5, 1.6)], .006, "#3a3a40")
    rbox(M, (W / 2, 1.5, 1.5), (.12, .12, .16), "#ffe7a0", .02, glow=True)
    return M

def cooking_station():
    M = Model()
    # the counter: planked top, legs, a shelf of jars, cutting board with a loaf and a knife
    for k in range(5):
        rbox(M, (.5, .1 + k * .18, .45), (.96, .17, .05), "#b88a58" if k % 2 else "#c8965e", .01, segs=1)
    for (x, y) in ((.08, .1), (.92, .1), (.08, .9), (.92, .9)):
        rbox(M, (x, y, .22), (.08, .08, .44), "#7a4a24", .015)
    rbox(M, (.5, .5, .12), (.88, .8, .04), "#8a5a32", .01)
    for k in range(3):
        lathe(M, (.25 + k * .25, .5, .14), [(.06, 0), (.07, .08), (.05, .14), (.055, .16), (.0001, .17)], ["#c8d8a0", "#e0b070", "#a8c8e0"][k], 12)
    rbox(M, (.45, .55, .49), (.4, .3, .03), "#d8b080", .01)
    blobs(M, [('ELLIPSOID', (.42, .55, .54), .07, (1.8, 1.0, .8))], "#c8842e", res=.015)
    rbox(M, (.75, .45, .49), (.2, .03, .01), "#c0c8d0", .004, segs=1); rbox(M, (.62, .45, .49), (.07, .035, .02), "#4a3018", .005, segs=1)
    # the stove: one stone mass with an arched firebox, a fire inside, a pot, a chimney pipe, hanging pans
    voxel_solid(M, [((1.5, .5, .28), (.9, .84, .56)), ((1.5, .5, .6), (.96, .9, .08))], [((1.5, .95, .18), (.34, .4, .22), "box"), ((1.5, .95, .3), (.17, .4, .17), "cyl")], .03, stonework(.18, .1, .01), smooth_iter=3, keep=.3)
    flame(M, (1.5, .72, .06), .07, .12, 6)
    for k in range(4):
        cyl(M, (1.38 + k * .08, .6, .08), (1.4 + k * .08, .9, .09), .025, "#4a2a14", 8, .005)
    lathe(M, (1.45, .45, .64), [(.0001, 0), (.16, .01), (.2, .06), (.21, .2), (.23, .22), (.0001, .22)], "#3a3a40", 22)
    cyl(M, (1.45, .45, .8), (1.45, .45, .82), .19, "#b0602a", 20, 0)
    tube(M, [(1.24, .45, .84), (1.2, .45, .9), (1.13, .45, .92)], .015, "#3a3a40")
    cyl(M, (1.82, .2, .62), (1.82, .2, 1.55), .06, "#4a4a50", 12, .01)
    lathe(M, (1.82, .2, 1.55), [(.07, 0), (.1, .04), (.1, .08), (.0001, .1)], "#3a3a40", 12)
    tube(M, [(1.2, .05, 1.05), (1.75, .05, 1.05)], .012, "#5a5a60")
    for k, r2 in enumerate((.09, .07, .06)):
        x = 1.3 + k * .18; tube(M, [(x, .05, 1.05), (x, .05, .95)], .006, "#5a5a60"); cyl(M, (x, .04, .85 - r2), (x, .06, .85 - r2), r2, "#5a5a62", 16, .005)
    return M

# ================================================================ headwear (hats, glasses)
# Modelled on the "Classic" head in head units (top of head y = 1, face towards +z in the game,
# so towards +y here). The game fits each one to the character's own head shape at runtime.
# Each item exports up to three meshes: _m (white base, tinted with the main colour), _t (tinted
# with the trim / second colour) and _f (fixed colours). Glasses: _m frame, _l lenses, _f fixed.
HEAD = dict(fw=1.0, cw=1.0, jw=.93, chw=.67, chin=1.6, W=.74, H=1.0, depth=.86)

def _cat(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return .5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)

def h_profile(y):
    h = HEAD
    if y >= .40:
        e = (y - .40) / .60; return h["fw"] * math.sqrt(max(0, 1 - e * e))
    if y <= -.62:
        e = (-.62 - y) / .38; return h["chw"] * max(0, 1 - e * e) ** h["chin"]
    ys, ws = [.40, .02, -.32, -.62], [h["fw"], h["cw"], h["jw"], h["chw"]]
    seg = 0
    if y < ys[1]: seg = 1
    if y < ys[2]: seg = 2
    t = (ys[seg] - y) / (ys[seg] - ys[seg + 1])
    p0 = h["fw"] if seg == 0 else ws[seg - 1]
    p3 = h["chw"] * .75 if seg == 2 else ws[seg + 2]
    return _cat(p0, ws[seg], ws[seg + 1], p3, t)

def h_point(th, t):
    """Game coordinates (x, y, z) of the head surface; th = 0 is the face, t = 0 the top."""
    h = HEAD; ny = math.cos(max(0, min(1, t)) * math.pi); w = h_profile(ny) * h["W"]
    c, s = math.cos(th), math.sin(th); e = 2.7 if c > 0 else 2.15
    wd = w
    if ny < 0:
        k = max(0, min(1, ny / -.6)); k = k * k * (3 - 2 * k)
        wd = w + (math.sqrt(max(0, w) * h["cw"] * h["W"]) - w) * .55 * k
    d = wd * h["depth"] * (.93 if c > 0 else 1.04)
    se = lambda v: math.copysign(abs(v) ** (2 / e), v)
    return Vector((w * se(s), ny * h["H"], d * se(c)))

def h_normal(th, t):
    eps = .004; tt = max(eps, min(1 - eps, t))
    du = h_point(th + eps, tt) - h_point(th - eps, tt); dv = h_point(th, tt + eps) - h_point(th, tt - eps)
    n = dv.cross(du)
    if n.length < 1e-9: return Vector((0, 1, 0))
    n.normalize()
    if n.dot(h_point(th, tt)) < 0: n = -n
    return n

def h_surf(th, t, off):
    return h_point(th, t) + h_normal(th, t) * (.02 + off)

def G(v):   # game (x, y, z) -> Blender (x, z, y)
    return (v[0], v[2], v[1])

def hat_line(line, th):
    a = abs(((th + math.pi) % math.tau + math.tau) % math.tau - math.pi) / math.pi; a = a * a * (3 - 2 * a)
    return line[0] + (line[1] - line[0]) * a

def grid_mesh(M, rows, col, closed=True, top=None, thick=0.0, colorfn=None, smooth=True):
    """rows: list of rings (lists of Blender points). closed: rings wrap round. top: optional pole point
    before the first ring. thick: solidify inwards."""
    bm = bmesh.new(); vs = [[bm.verts.new(p) for p in r] for r in rows]; n = len(rows[0])
    cols = n if closed else n - 1
    for j in range(len(vs) - 1):
        for i in range(cols):
            i2 = (i + 1) % n
            bm.faces.new((vs[j][i], vs[j][i2], vs[j + 1][i2], vs[j + 1][i]))
    if top is not None:
        tv = bm.verts.new(top)
        for i in range(n):
            bm.faces.new((tv, vs[0][(i + 1) % n], vs[0][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if thick:
        bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=thick)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    M.add_bm(bm, col, smooth=smooth, colorfn=colorfn)

NU = 48
def ths(n=NU): return [-math.pi + math.tau * i / n for i in range(n)]

def dome(M, col, line, off, lift=0.0, rows=12, thick=.022, colorfn=None, shape=None, t0=None):
    """A crown over the head from the top down to the hat line; lift raises the top; shape(p, kf) edits points."""
    out = []
    for k in range(1, rows + 1):
        kf = k / rows; ring = []
        for th in ths():
            t = (hat_line(line, th) if t0 is None else t0(th)) * kf
            p = h_surf(th, t, off); p.y += lift * (1 - kf * kf)
            if shape: p = shape(p, kf, th)
            ring.append(G(p))
        out.append(ring)
    top = h_surf(0, 0, off); top.y += lift
    if shape: top = shape(top, 0, 0)
    grid_mesh(M, out, col, top=G(top), thick=thick, colorfn=colorfn)
    return out[-1]

def band(M, col, ta, tb, off, rows=3, thick=.02, colorfn=None):
    rings = []
    for k in range(rows + 1):
        f = k / rows; rings.append([G(h_surf(th, ta(th) + (tb(th) - ta(th)) * f, off)) for th in ths()])
    grid_mesh(M, rings, col, thick=thick, colorfn=colorfn)

def brim(M, col, base, width, droop, thick=.025, steps=5, curl=None, colorfn=None):
    """A brim out from a ring of Blender points: width(th) outwards, droop (down per unit out), curl(th, f) extra lift."""
    rings = []
    cx = sum(p[0] for p in base) / len(base); cy = sum(p[1] for p in base) / len(base)
    for s in range(steps + 1):
        f = s / steps; ring = []
        for i, p in enumerate(base):
            th = -math.pi + math.tau * i / len(base); dx, dy = p[0] - cx, p[1] - cy; L = math.hypot(dx, dy) or 1
            w = width(th) * f
            z = p[2] - droop * w + (curl(th, f) if curl else 0)
            ring.append((p[0] + dx / L * w, p[1] + dy / L * w, z))
        rings.append(ring)
    grid_mesh(M, rings, col, thick=thick, colorfn=colorfn)

def knit(c, n):   # vertical ribs
    a = math.atan2(c.x, c.y); return "#ffffff" if int((a + math.pi) / math.tau * 64) % 2 else "#e4e4e4"

def felt(c, n):
    v = vnoise(c.x * 14 + c.z * 5, c.y * 14 - c.z * 3); return "#ffffff" if v < .55 else "#f0f0f0"

def tweed(c, n):
    v = hash2(int(c.x * 90 + 300), int(c.y * 90 + c.z * 70 + 300)); return "#ffffff" if v < .5 else "#ececec" if v < .85 else "#d8d8d8"

def hw_beret():
    """Asymmetric felt crown, bound edge and a two-chevron brass cap badge."""
    m, t, f = Model(), Model(), Model()
    def line(th):
        return hat_line((.33, .53), th) + .023 * math.sin(th)
    def fold(p, k, th):
        lean = math.sin(th)
        roll = math.sin(math.pi * k) ** 2
        p.x += .18 * (1 - k * k) + .065 * roll * lean
        p.z *= 1 + .095 * roll
        p.y += roll * (.035 - .21 * lean) + .035 * (1 - k)
        return p
    dome(m, "#ffffff", (.33, .53), .075, shape=fold, t0=line, rows=18, colorfn=felt)
    band(t, "#ffffff", lambda a: line(a) - .025, lambda a: line(a) + .016, .083, thick=.023)
    # A sewn leather flash behind the gold stripes.
    x, z = -.22, .76
    outline = [(-.119, .125), (.119, .125), (.119, -.034), (0, -.14), (-.119, -.034)]
    prism(f, [(x + u, z + v) for u, v in outline], .49, .706, "#252c23")
    for h in (.03, -.045):
        for side in (-1, 1):
            rbox(f, (x + .046 * side, .718, z + h), (.12, .025, .037), "#f5c765",
                 .008, rot=(0, 32 * side, 0), segs=1)
    return {"m": m, "t": t, "f": f}


def hw_beanie():
    m, t, f = Model(), Model(), Model(); L = [.32, .62]
    dome(m, "#ffffff", L, .05, .07, colorfn=knit)
    band(t, "#ffffff", lambda th: hat_line(L, th) - .08, lambda th: hat_line(L, th) + .012, .085, thick=.03, colorfn=knit)
    tp = h_surf(0, 0, .05); tp.y += .07
    pom = [('BALL', (tp.x + math.cos(a) * .06, tp.z + math.sin(a) * .06, tp.y + .1 + (k % 2) * .04), .17) for k, a in enumerate([i * 1.26 for i in range(5)])] + [('BALL', (tp.x, tp.z, tp.y + .13), .18)]
    blobs(t, pom, "#ffffff", res=.012)
    return {"m": m, "t": t}

def hw_cap():   # flat cap: a soft crown pulled forward onto a short stiff peak
    m, t = Model(), Model(); L = [.34, .58]
    def shape(p, kf, th):
        top = 1 - kf; p.y = .45 + (p.y - .45) * .78; p.z += .1 * top * top; return p
    ring = dome(m, "#ffffff", L, .04, .02, colorfn=tweed, shape=shape)
    brim(m, "#ffffff", ring, lambda th: .26 * max(0, math.cos(min(1, abs(th) / 1.1) * math.pi / 2)) ** .7, .25, thick=.022, colorfn=tweed)
    tp = shape(h_surf(0, 0, .04), 0, 0); ell(t, (tp.x, tp.z + .06, tp.y + .005), (.05, .05, .025), "#ffffff", 12, 6)
    return {"m": m, "t": t}

def hw_baseball():
    m, t = Model(), Model(); L = [.33, .6]
    ring = dome(m, "#ffffff", L, .035, .05)
    for k in range(6):   # stitched seams between the six panels
        th0 = -math.pi + math.tau * k / 6
        pts = []
        for j in range(0, 9):
            kf = 1 - j / 8; p = h_surf(th0, hat_line(L, th0) * kf, .05); p.y += .05 * (1 - kf * kf); pts.append(G(p))
        tube(t, pts, .008, "#ffffff", res=2, segs=6, bev_res=1)
    tp = h_surf(0, 0, .05); tp.y += .05; ell(t, G(tp), (.045, .045, .025), "#ffffff", 12, 6)
    # curved peak at the front (rolled down at the sides)
    brim(t, "#ffffff", ring, lambda th: .5 * max(0, math.cos(min(1, abs(th) / 1.2) * math.pi / 2)) ** .55, .12, thick=.026,
         curl=lambda th, f: -.09 * (math.sin(min(1, abs(th) / 1.2) * math.pi / 2) ** 2) * f, steps=7)
    for k in (-1, 1):   # little air eyelets
        p = h_surf(k * .9, .22, .052); ell(t, G(p), (.016, .016, .016), "#ffffff", 8, 5)
    return {"m": m, "t": t}

def hw_bowler():
    m, t = Model(), Model(); L = [.33, .55]
    ring = dome(m, "#ffffff", L, .04, .2, colorfn=felt)
    band(t, "#ffffff", lambda th: hat_line(L, th) - .055, lambda th: hat_line(L, th), .055, thick=.012)
    brim(m, "#ffffff", ring, lambda th: .14, -.05, thick=.022, curl=lambda th, f: .07 * f * f * abs(math.sin(th)), colorfn=felt)
    return {"m": m, "t": t}

def _ring_stats(ring):
    cx = sum(p[0] for p in ring) / len(ring); cy = sum(p[1] for p in ring) / len(ring)
    rx = max(abs(p[0] - cx) for p in ring); ry = max(abs(p[1] - cy) for p in ring); zb = max(p[2] for p in ring)
    return cx, cy, rx, ry, zb

def hw_tophat():
    m, t = Model(), Model(); L = [.33, .52]
    base = [G(h_surf(th, hat_line(L, th), .04)) for th in ths()]
    cx, cy, rx, ry, _ = _ring_stats(base); top = max(G(h_surf(th, 0, .04))[2] for th in ths())
    zb = G(h_surf(0, hat_line(L, 0), .04))[2]; tall = top - zb + .62
    prof = [(1.0, 0), (1.0, .12), (1.02, tall * .5), (1.06, tall)]
    rings = [[(cx + math.sin(a) * rx * k, cy + math.cos(a) * ry * k, zb + z) for a in [math.tau * i / NU for i in range(NU)]] for k, z in prof]
    grid_mesh(m, rings, "#ffffff", top=(cx, cy, zb + tall), colorfn=felt)
    bandr = [[(cx + math.sin(a) * rx * 1.012, cy + math.cos(a) * ry * 1.012, zb + z) for a in [math.tau * i / NU for i in range(NU)]] for z in (.03, .17)]
    grid_mesh(t, bandr, "#ffffff", thick=.01)
    brim(m, "#ffffff", rings[0], lambda th: .17, 0, thick=.022, curl=lambda th, f: .08 * f * f * abs(math.sin(th)) ** 1.5, colorfn=felt)
    return {"m": m, "t": t}

def straw(c, n):
    a = math.atan2(c.x, c.y); r = math.hypot(c.x, c.y)
    return "#ffffff" if (int(r * 60) + int((a + math.pi) * 9)) % 2 else "#ebe6dc"

def hw_sunhat():
    m, t = Model(), Model(); L = [.33, .52]
    ring = dome(m, "#ffffff", L, .04, .06, colorfn=straw)
    band(t, "#ffffff", lambda th: hat_line(L, th) - .07, lambda th: hat_line(L, th), .05, thick=.012)
    brim(m, "#ffffff", ring, lambda th: .46, .18, thick=.02, steps=8, curl=lambda th, f: .05 * math.sin(th * 5) * f * f, colorfn=straw)
    p = h_surf(-1.9, hat_line(L, -1.9) - .04, .07); b = G(p)   # a bow on the left side
    for s in (-1, 1):
        ell(t, (b[0] - .02, b[1] + s * .07, b[2] + .02), (.035, .07, .045), "#ffffff", 12, 8)
    ell(t, (b[0] - .03, b[1], b[2] + .01), (.035, .035, .035), "#ffffff", 10, 6)
    for s in (-1, 1):
        rbox(t, (b[0] - .02, b[1] + s * .05, b[2] - .1), (.012, .04, .16), "#ffffff", .005, rot=(s * 12, 0, 0), segs=1)
    return {"m": m, "t": t}

def hw_crown():
    m, f = Model(), Model(); n = 10; TC = .27; N = n * 8
    rows = []
    for layer in range(4):   # a band round the head with tall and short points
        r = []
        for i in range(N):
            th = -math.pi + math.tau * i / N; q = G(h_surf(th, TC, .025)); L = math.hypot(q[0], q[1]) or 1
            ph = (i % 8) / 8; big = (i // 8) % 2 == 0; spike = max(0, 1 - abs(ph - .5) * 2.2) * (.26 if big else .13)
            h = [0, .1, .11 + spike * .25, .11 + spike][layer]; o = .015 * min(layer, 2)
            r.append((q[0] + q[0] / L * o, q[1] + q[1] / L * o, q[2] + h - .03))
        rows.append(r)
    grid_mesh(m, rows, "#ffffff", thick=.02)
    for i in range(n):
        th = -math.pi + math.tau * (i * 8 + 4) / N; q = G(h_surf(th, TC, .025)); L = math.hypot(q[0], q[1]) or 1; big = i % 2 == 0
        o = .03
        ell(m, (q[0] + q[0] / L * o, q[1] + q[1] / L * o, q[2] - .03 + .11 + (.26 if big else .13) * (1 - .5 * .2) + .012), (.026, .026, .026), "#ffffff", 10, 6)
        if big:
            ell(f, (q[0] + q[0] / L * .055, q[1] + q[1] / L * .055, q[2] + .025), (.032, .02, .032), ["#e0203a", "#2a6ae0", "#22b04a"][(i // 2) % 3], 12, 8)
    return {"m": m, "f": f}

def terry(c, n):
    return "#ffffff" if int(c.z * 220) % 2 else "#eeeeee"

def hw_headband():
    m, t = Model(), Model()
    L0 = [.27, .4]
    band(m, "#ffffff", lambda th: hat_line(L0, th), lambda th: hat_line(L0, th) + .085, .018, rows=4, thick=.02, colorfn=terry)
    for tc in (.025, .055):
        band(t, "#ffffff", lambda th, a=tc: hat_line(L0, th) + a, lambda th, a=tc: hat_line(L0, th) + a + .01, .042, rows=1, thick=.004)
    return {"m": m, "t": t}

def hw_party():
    m, t = Model(), Model()
    a = h_surf(.3, .05, .02); dn = Vector((.12, 1, .05)).normalized(); base = a - dn * .04
    def P(f, ang, r): # point on the cone: f along, ang round
        u = dn.cross(Vector((1, 0, 0))).normalized(); v = dn.cross(u)
        return base + dn * (.72 * f) + (u * math.cos(ang) + v * math.sin(ang)) * r
    rings = [[G(P(f, math.tau * i / 32, .27 * (1 - f) + .004)) for i in range(32)] for f in [k / 10 for k in range(11)]]
    grid_mesh(m, rings, "#ffffff", top=None, thick=.012)
    for s in range(3):   # spiral stripes in the trim colour
        pts = [G(P(f, f * 9 + s * math.tau / 3, (.27 * (1 - f) + .004) * 1.04)) for f in [k / 24 * .92 for k in range(25)]]
        tube(t, pts, .016, "#ffffff", res=2, segs=6, bev_res=1)
    tip = G(base + dn * .74); blobs(t, [('BALL', (tip[0] + math.cos(k) * .04, tip[1] + math.sin(k) * .04, tip[2] + (k % 2) * .03), .1) for k in range(5)] + [('BALL', tip, .11)], "#ffffff", res=.01)
    return {"m": m, "t": t}

def hw_hardhat():
    """A hard helmet: a high glossy shell with three raised ribs and a short brim all round, deeper over the eyes."""
    m, t, f = Model(), Model(), Model(); L = [.3, .44]
    ring = dome(m, "#ffffff", L, .07, .14, rows=14, thick=.03)
    for th0, h in ((0, .03), (-.35, .018), (.35, .018)):
        pts = []
        for j in range(13):
            kf = 1 - j / 12; tt = hat_line(L, 0) * kf; p = h_surf(th0 * kf + (0 if j < 12 else 0), tt, .07 + h * .5); p.y += .14 * (1 - kf * kf)
            q = h_surf(math.pi, hat_line(L, math.pi) * kf, .07 + h * .5); q.y += .14 * (1 - kf * kf)
            pts.append(G(p))
        for j in range(12, -1, -1):
            kf = 1 - j / 12; q = h_surf(math.pi - th0 * kf, hat_line(L, math.pi) * kf, .07 + h * .5); q.y += .14 * (1 - kf * kf); pts.append(G(q))
        tube(t, pts, .03 if th0 == 0 else .018, "#ffffff", res=2, segs=8, bev_res=2)
    brim(m, "#ffffff", ring, lambda th: .08 + .14 * max(0, math.cos(min(1, abs(th) / 1.3) * math.pi / 2)), .2, thick=.028, steps=4,
         curl=lambda th, f: .03 * f * f)
    band(f, "#3a3a40", lambda th: hat_line(L, th) - .03, lambda th: hat_line(L, th) + .015, .025, rows=1, thick=.015)   # suspension band under the shell
    return {"m": m, "t": t, "f": f}

# ---- glasses: built at the default height (GY) on the classic head; the game shifts and fits them
GY, GPX = -.02, 1.5 / 64
def face_z(x, y):
    t = math.acos(max(-1, min(1, y / HEAD["H"]))) / math.pi; best, bd = 0, 1e9
    for i in range(41):
        p = h_point(math.pi * .5 * i / 40, t); d = abs(p.x - abs(x))
        if d < bd: bd, best = d, p.z
    return best

def g_path(kind, cx, cy, rx, ry, n=36):
    pts = []
    for i in range(n):
        a = math.tau * i / n; c, s = math.cos(a), math.sin(a)
        if kind == "rect": c = math.copysign(abs(c) ** .35, c); s = math.copysign(abs(s) ** .35, s)
        pts.append((cx + c * rx, cy + s * ry))
    return pts

def hw_glasses(d):
    m, l, f = Model(), Model(), Model(); u = GPX
    rx, ry, r = d["rx"] * u, d["ry"] * u, d["th"] * u * .6; off = .05 + r; cxs = 16 * u
    fz0 = lambda x, y: face_z(x, y) + off
    plane = face_z(0, GY) + off * .6
    for sg in (-1, 1):
        for p in g_path(d["kind"], sg * cxs, GY, rx * 1.15, ry * 1.15, 18): plane = max(plane, fz0(p[0], p[1]))
    span = cxs + rx; fz = lambda x, y: max(plane - .04 * (abs(x) / span) ** 2, fz0(x, y))
    thick = d["th"] >= 2
    for sg in (-1, 1):
        cx = sg * cxs; path = g_path(d["kind"], cx, GY, rx, ry)
        if thick or d["kind"] == "rect":   # acetate rims: a flat ring with depth, wider along the top
            wout = [r * (1.9 if thick else 1.3) * (1.35 if math.sin(math.tau * i / len(path)) > .3 else 1) for i in range(len(path))]
            inner = [(x, y, fz(x, y)) for x, y in path]
            outer = []
            for i, (x, y) in enumerate(path):
                dx, dy = x - cx, y - GY; L = math.hypot(dx, dy) or 1; outer.append((x + dx / L * wout[i], y + dy / L * wout[i], fz(x, y)))
            depth = r * 1.4
            rings = [[(p[0], p[2] - depth / 2, p[1]) for p in inner], [(p[0], p[2] + depth / 2, p[1]) for p in inner], [(p[0], p[2] + depth / 2, p[1]) for p in outer], [(p[0], p[2] - depth / 2, p[1]) for p in outer]]
            rings.append(rings[0])
            grid_mesh(m, rings, "#ffffff")
        else:   # thin round wire rims
            pts = [(x, fz(x, y), y) for x, y in path]; pts += pts[:2]; tube(m, pts, r, "#ffffff", res=2, segs=8, bev_res=1)
        # lens: a gently domed disc just behind the rim
        bm = bmesh.new(); c0 = bm.verts.new((cx, fz(cx, GY) - r * .3 + .006, GY)); ring = [bm.verts.new((x, fz(x, y) - r * .3, y)) for x, y in path]
        for i in range(len(ring)): bm.faces.new((c0, ring[i], ring[(i + 1) % len(ring)]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); l.add_bm(bm, "#ffffff")
        # hinge block and arm back to the ear
        ox = cx + sg * rx; hw = h_profile(GY) * HEAD["W"] + .03; oz = fz(ox, GY); sx = max(abs(ox), hw)
        rbox(m, (ox + sg * r * 1.2, oz - r * .6, GY + ry * .3), (r * 2.6, r * 2.4, r * 2.2), "#ffffff", r * .5, segs=1)
        tube(m, [(ox + sg * r * 1.5, oz - r, GY + ry * .3), (sg * (sx + .012), max(oz - .15, fz0(hw * .98, GY)), GY + ry * .3), (sg * (hw + .008), -.12, GY + ry * .22), (sg * (hw + .002), -.22, GY + ry * .05)],
             r * (1.0 if thick else .75), "#ffffff", res=3, segs=8, bev_res=1)
        # nose pad
        ell(f, (sg * (cxs - rx * .92), fz(sg * (cxs - rx), GY - ry * .3) - .03, GY - ry * .3), (.012, .02, .03), "#e8edf2", 8, 6)
    bx = cxs - rx
    tube(m, [(-bx, fz(-bx, GY + ry * .35), GY + ry * .35), (0, max(plane, fz0(0, GY + ry * .55)) + .012, GY + ry * .58), (bx, fz(bx, GY + ry * .35), GY + ry * .35)], r * (1.1 if thick else .8), "#ffffff", res=3, segs=8, bev_res=1)
    return {"m": m, "l": l, "f": f}

GLASSES = {"glasses_round": dict(kind="ellipse", rx=8.5, ry=8.0, th=1.3), "glasses_square": dict(kind="rect", rx=10, ry=6.5, th=1.3),
           "glasses_thick": dict(kind="rect", rx=10.5, ry=7, th=2.4), "glasses_sun": dict(kind="rect", rx=11, ry=6.5, th=1.8)}
HEADWEAR = {"hat_beret": hw_beret, "hat_cap": hw_cap, "hat_beanie": hw_beanie, "hat_bowler": hw_bowler, "hat_tophat": hw_tophat, "hat_sunhat": hw_sunhat, "hat_crown": hw_crown,
            "hat_headband": hw_headband, "hat_party": hw_party, "hat_baseball": hw_baseball, "hat_hardhat": hw_hardhat}
for _k, _d in GLASSES.items(): HEADWEAR[_k] = (lambda d: (lambda: hw_glasses(d)))(_d)

# ================================================================ rocks and fence corners
def rock(seed):
    """A weathered boulder (about 1 unit across, sitting on z = 0): a noisy, faceted icosphere with
    flat-ish facets, lichen and moss on the top, and a few loose stones at its foot."""
    M = Model(); rr = random.Random(seed)
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
    ox, oy = rr.random() * 50, rr.random() * 50
    for v in bm.verts:
        p = v.co.normalized()
        n1 = vnoise(p.x * 1.6 + ox, p.y * 1.6 + p.z * 1.1 + oy); n2 = vnoise(p.x * 4.2 + oy, p.z * 4.2 + p.y * 2 + ox)
        k = .78 + .32 * n1 + .1 * n2
        v.co = p * k
        v.co.x *= 1.0 + seed * .07; v.co.y *= .85; v.co.z = (v.co.z * .95 if v.co.z > 0 else v.co.z * .2)
    # chop flat planes (cleaved faces) by snapping a few directions
    for _ in range(3):
        d = Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(-.2, .8))).normalized(); lim = rr.uniform(.55, .7)
        for v in bm.verts:
            s = v.co.dot(d)
            if s > lim: v.co -= d * (s - lim)
    bmesh.ops.translate(bm, vec=Vector((0, 0, .14)), verts=bm.verts)
    def paint(c, n):
        v = vnoise(c.x * 3 + ox, c.y * 3 + c.z * 2 + oy)
        if n.z > .55 and v > .52: return "#6a8a3c" if v > .66 else "#7e9a4a"
        if n.z > .3 and vnoise(c.x * 7, c.y * 7 + oy) > .74: return "#c8c6a0"   # pale lichen
        return ["#7a766e", "#86827a", "#928e86", "#9e9a92"][min(3, int(v * 4))]
    M.add_bm(bm, "#8e8a82", smooth=True, colorfn=paint)
    for k in range(4):   # loose stones round the foot
        a = rr.random() * math.tau; d = rr.uniform(1.0, 1.25); s = rr.uniform(.08, .16)
        b2 = bmesh.new(); bmesh.ops.create_icosphere(b2, subdivisions=1, radius=1.0)
        for v in b2.verts: v.co *= .85 + .3 * hash2(int(v.co.x * 9 + k), int(v.co.y * 9))
        bmesh.ops.scale(b2, vec=Vector((s * 1.2, s, s * .6)), verts=b2.verts); bmesh.ops.translate(b2, vec=Vector((math.cos(a) * d, math.sin(a) * d * .82, s * .4)), verts=b2.verts)
        M.add_bm(b2, ["#8a867e", "#9a968e", "#7e7a72"][k % 3], smooth=False)
    return M

def fence_post():
    """A stout corner post where two palisade walls meet: thicker log, bound with rope, sharpened top."""
    M = Model(); h = 2.35
    lathe(M, (0, 0, 0), [(.0001, 0), (.24, 0), (.23, h * .5), (.22, h), (.0001, h + .3)], "#7a4c28", 14)
    for z in (.5, 1.6):
        cyl(M, (0, 0, z - .05), (0, 0, z + .05), .245, "#c8a870", 14)
    return M

# ================================================================ the infected cabin (expedition location)
def cabin_ruin():
    """A ruined log cabin, 6 x 5 tiles. Walls run through the middle of the edge tiles (x .5..5.5, y .5..4.5);
    the doorway is in the front wall (y = 4.5) over x 2..4. Broken walls, a half-fallen roof, debris."""
    M = Model(); rr = random.Random(5); r = .12; step = r * 1.85
    x0, x1, y0, y1 = .5, 5.5, .5, 4.5
    rbox(M, (3, 2.5, .025), (5.3, 4.3, .05), "#4a3826", .01)   # rotten floor
    for k in range(17):   # floor boards, some missing
        if k in (4, 11): continue
        rbox(M, (.62 + k * .29, 2.5, .055), (.27, 3.9, .02), ["#5e4630", "#54402a", "#665038"][k % 3], .005, segs=1)
    def wall(a, b, heights, gap=None):
        """courses of logs from a to b; heights(t) gives how many courses stand at t (broken tops)."""
        ax = Vector(b) - Vector(a); L = ax.length
        for i in range(9):
            z = r + i * step; segs = []; t0 = None
            for k in range(41):
                t = k / 40; up = heights(t) > i and not (gap and gap[0] < t * L < gap[1] and i < 7)
                if up and t0 is None: t0 = t
                if (not up or k == 40) and t0 is not None:
                    t1 = t if up else (k - 1) / 40
                    if (t1 - t0) * L > .2: segs.append((t0, t1))
                    t0 = None
            for (ta, tb) in segs:
                pa = Vector(a) + ax * ta; pb = Vector(a) + ax * tb
                ext = .16 if (ta == 0 or tb == 1) else 0
                d = ax.normalized()
                log(M, (pa - d * (ext if ta == 0 else 0)).to_tuple() if False else tuple(pa - d * (ext if ta == 0 else 0)) [:2] + (z,), tuple(pb + d * (ext if tb == 1 else 0))[:2] + (z,), r, LOG if (i + int(a[0])) % 2 else LOG_D)
    wall((x0, y0), (x1, y0), lambda t: 8 - (2 if .55 < t < .8 else 0))                        # back: a chunk knocked out
    wall((x0, y0), (x0, y1), lambda t: 8 - int(3 * max(0, t - .5) * 2))                        # left: slumping to the front
    wall((x1, y0), (x1, y1), lambda t: 8 if t < .3 else 3 + int(2 * math.sin(t * 9)) if t < .85 else 6)   # right: caved in
    wall((x0, y1), (x1, y1), lambda t: 8 - (4 if t > .8 else 0), gap=(1.5, 3.5))              # front with the doorway
    # door frame and the door hanging off one hinge
    for x in (2.0, 4.0):
        rbox(M, (x, y1, .8), (.12, .3, 1.6), "#5a3a1c", .02)
    rbox(M, (3, y1, 1.62), (2.2, .3, .14), "#5a3a1c", .02)
    rbox(M, (2.35, y1 + .45, .5), (.7, .06, 1.25), "#6a4a2a", .02, rot=(20, 0, -38), cuts=2, colorfn=grain("#6a4a2a", "#563a20", "#7a5832"))
    # roof: one slope half there, rafters, the other side fallen in
    ang = 30; h = 9 * step; ridge = h + math.tan(math.radians(ang)) * 2.5
    for y in (y0, 1.6, 2.7, 3.8):
        tube(M, [(x0 - .2, y, h - .05), (3, y, ridge)], .07, "#4a2e18", res=1, segs=8, bev_res=1)
    tube(M, [(3, y0 - .2, ridge), (3, 3.0, ridge - .1), (3.3, 4.2, ridge - 1.2)], .09, "#4a2e18", res=2, segs=8, bev_res=1)   # snapped ridge beam
    for k in range(7):   # surviving boards on the left slope
        y = y0 - .2 + k * .32
        if y > 2.9: break
        L = 2.7 * (1 - .12 * rr.random()); cx = x0 - .2 + math.cos(math.radians(ang)) * L / 2
        rbox(M, (cx, y + .15, h + math.sin(math.radians(ang)) * L / 2 + .04), (L, .3, .05), ["#5e4430", "#6a4e36", "#54402c"][k % 3], .01, rot=(0, -ang, 0), segs=1)
    for k in range(4):   # boards that fell in
        rbox(M, (3.6 + rr.uniform(-.6, .8), 2.2 + rr.uniform(-1, 1.2), .2 + k * .06), (2.2, .3, .05), "#5a4230", .01, rot=(rr.uniform(-12, 12), rr.uniform(-20, 20), rr.uniform(0, 180)), segs=1)
    # fallen logs and debris round the walls
    for (a, b) in (((5.7, 1.4, .12), (6.7, 3.2, .12)), ((5.4, 3.3, .14), (4.4, 4.0, .35)), ((.2, 4.6, .12), (1.3, 5.3, .12)), ((4.2, 1.5, .12), (4.9, 2.8, .12))):
        log(M, a, b, r, LOG_D)
    # a table on its side, a broken chair, and stains
    rbox(M, (1.4, 1.4, .4), (1.0, .06, .7), "#7a5232", .02, rot=(90, 0, 15))
    for (x, y) in ((1.0, 1.2), (1.8, 1.25)):
        cyl(M, (x, y, .7), (x + .02, y + .4, .7), .035, "#6a4426", 8)
    rbox(M, (4.6, 3.6, .2), (.4, .4, .05), "#7a5232", .01, rot=(0, 0, 30))
    for (x, y, s) in ((2.6, 2.0, .5), (4.0, 3.2, .35), (1.5, 3.4, .3)):
        bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=10, radius=s); bmesh.ops.translate(bm, vec=Vector((x, y, .068)), verts=bm.verts)
        for v in bm.verts: v.co.x += (hash2(int(v.co.x * 40), int(v.co.y * 40)) - .5) * s * .4
        M.add_bm(bm, "#3a2a1e", smooth=False)
    return M

def fence_broken(v):
    """A tile of palisade gone to ruin: snapped and leaning posts, a rail hanging off."""
    M = Model(); rr = random.Random(30 + v)
    for i in range(3):
        if (v == 1 and i == 1): continue
        x = .17 + i * .33; h = [2.1, .6 + rr.random() * .5, 1.2 + rr.random() * .6][(i + v) % 3]; lean = [0, 14, -9][(i + v * 2) % 3]
        bm = bmesh.new(); prof = [(.0001, 0), (.15, 0), (.145, h * .5), (.14, h)]
        rings = []
        for (rad, z) in prof:
            rings.append([bm.verts.new((math.cos(math.tau * k / 10) * rad, math.sin(math.tau * k / 10) * rad, z + (rr.uniform(-.12, .08) if z == h and h < 2 else 0))) for k in range(10)])
        for j in range(len(rings) - 1):
            for k in range(10): bm.faces.new((rings[j][k], rings[j][(k + 1) % 10], rings[j + 1][(k + 1) % 10], rings[j + 1][k]))
        top = bm.verts.new((0, 0, h + (.22 if h >= 2 else -.02)))
        for k in range(10): bm.faces.new((rings[-1][k], rings[-1][(k + 1) % 10], top))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(lean), 3, 'Y'))
        bmesh.ops.translate(bm, vec=Vector((x, 0, 0)), verts=bm.verts)
        M.add_bm(bm, "#7a4c28" if i % 2 else "#6a4224", smooth=True)
        if h < 2:   # splinters
            for s in range(3): cyl(M, (x + rr.uniform(-.1, .1), 0, h - .05), (x + rr.uniform(-.15, .15), rr.uniform(-.1, .1), h + .15), .018, "#a07848", 5)
    rbox(M, (.5, -.16, .5), (1.02, .07, .12), "#5e3a1c", .02)
    rbox(M, (.65, -.2, .9), (.8, .07, .12), "#5e3a1c", .02, rot=(0, 38 if v == 0 else -30, 0))   # hanging rail
    for k in range(4):
        rbox(M, (rr.uniform(.1, .9), rr.uniform(-.5, .4), .04), (.5, .1, .06), "#6a4224", .02, rot=(0, 0, rr.uniform(0, 180)), segs=1)
    return M

def chest():
    """An old iron-banded chest with its lid thrown back (gold goes in separately)."""
    M = Model(); W, D, H = .9, .55, .45
    rbox(M, (0, 0, H / 2), (W, D, H), "#7a4e2a", .03, cuts=2, colorfn=grain("#7a4e2a", "#664024", "#8a5a32"))
    rbox(M, (0, 0, H - .02), (W - .08, D - .08, .04), "#2a1a10", .01)   # the dark inside
    for x in (-.3, .3):
        rbox(M, (x, 0, H / 2), (.06, D + .02, H + .02), "#5a5650", .01)
    lid = bmesh.new()
    bmesh.ops.create_cube(lid, size=1.0); bmesh.ops.scale(lid, vec=Vector((W, D * .9, .12)), verts=lid.verts)
    bevel_edges(lid, .03, 2)
    bmesh.ops.rotate(lid, verts=lid.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(-105), 3, 'X'))
    bmesh.ops.translate(lid, vec=Vector((0, -D / 2 - .06, H + .25)), verts=lid.verts)
    M.add_bm(lid, "#7a4e2a")
    ell(M, (0, D / 2 + .01, H - .08), (.05, .03, .06), "#c8a040", 10, 6)
    return M

def gold_pile():
    """Gold coins heaped in the chest and spilt on the floor in front of it."""
    M = Model(); rr = random.Random(9)
    cols = ["#ffd24a", "#f2b828", "#ffe27a", "#e0a020"]
    for k in range(46):
        a = rr.random() * math.tau; d = rr.random() ** .6 * .3
        x, y = math.cos(a) * d * 1.3, math.sin(a) * d * .7; z = .4 + (1 - d / .3) * .14 + rr.random() * .03
        cyl(M, (x, y, z), (x + rr.uniform(-.01, .01), y + rr.uniform(-.01, .01), z + .018), .045, cols[k % 4], 10, bev=.006)
    for k in range(9):
        x, y = rr.uniform(-.5, .5), rr.uniform(.35, .7)
        cyl(M, (x, y, .005), (x, y, .023), .045, cols[k % 4], 10, bev=.006)
    return M

# ================================================================ wildlife (outer forest)
# Each animal is a body, a head and one leg (the game uses it four times), so it can walk and graze.
# Units are tiles; the animal faces +y. The body sits round the origin at its real height; the head is
# modelled about its neck joint (at the origin) and the leg hangs down from its hip joint (at the origin).
def deer_body():
    M = Model(); br, lt, wh = "#9a6a3e", "#b8865a", "#f2ece0"
    def coat(c, n):   # tan back, pale belly, white rump
        if c.y < -.36 and c.z > .7: return wh
        if n.z < -.45: return "#e8dcc8"
        return br if vnoise(c.x * 5 + c.y * 3, c.z * 6) > .4 else lt
    blobs(M, [('ELLIPSOID', (0, .22, .86), .26, (.85, 1.0, .9)), ('ELLIPSOID', (0, -.02, .84), .27, (.85, 1.1, .85)), ('ELLIPSOID', (0, -.28, .86), .25, (.85, 1.0, .9)),
              ('ELLIPSOID', (0, .38, .98), .17, (.8, 1.0, 1.1))], br, res=.022, colorfn=coat)
    tube(M, [(0, -.46, .96), (0, -.53, .9)], .045, wh, r_end=.02)   # tail
    return M

def deer_head():
    M = Model(); br = "#9a6a3e"
    blobs(M, [('ELLIPSOID', (0, .04, .06), .12, (.9, 1.0, 1.1)), ('ELLIPSOID', (0, .1, .2), .11, (.85, 1.0, 1.1)), ('ELLIPSOID', (0, .16, .34), .13, (.95, 1.0, 1.0)),
              ('ELLIPSOID', (0, .29, .3), .09, (.8, 1.4, .8)), ('ELLIPSOID', (-.1, .12, .43), .06, (1.6, .5, .6)), ('ELLIPSOID', (.1, .12, .43), .06, (1.6, .5, .6))], br, res=.014)
    ell(M, (0, .41, .28), (.03, .02, .025), "#1c1410", 12, 8)
    for sg in (-1, 1):
        ell(M, (sg * .07, .25, .37), (.022, .017, .024), "#141010", 10, 8)
        b0, b1, b2 = (sg * .05, .14, .44), (sg * .12, .12, .58), (sg * .18, .1, .72)
        tube(M, [b0, b1, b2], .018, "#efe3c6", r_end=.008, res=2, segs=6, bev_res=1)
        tube(M, [b1, (sg * .1, .16, .7)], .011, "#efe3c6", r_end=.005, res=2, segs=6, bev_res=1)
        tube(M, [b2, (sg * .26, .1, .8)], .01, "#efe3c6", r_end=.005, res=2, segs=6, bev_res=1)
    return M

def deer_leg():
    M = Model()
    lathe(M, (0, 0, -.78), [(.0001, 0), (.028, 0), (.03, .06), (.022, .12), (.024, .34), (.032, .44), (.05, .62), (.07, .74), (.065, .8), (.0001, .82)], "#8a5a34", 10)
    lathe(M, (0, 0, -.78), [(.0001, 0), (.032, 0), (.03, .05), (.0001, .06)], "#2a1e16", 8)
    return M

# The cow: a Holstein. The neck belongs to the head (its joint sits at the shoulders, COW_NECK) so it can drop
# all the way to the grass; the legs' tops are buried in the body so the joints never show. Metaballs come out
# much smaller than their radius (about .4 of it on their own), so the elements are big and overlap a lot.
# Everything stuck on (udder, teats, tail, eyes, ears, horns, nostrils) is found on the real surface (a BVH of the
# metaballs) and sunk into it, so nothing floats.
COW_NECK = (0, .55, 1.1)
COW_PINK = "#f0a8a8"
def cow_hide(c, n):
    """Black and white patches (big, soft-edged), white legs and belly, a pink udder."""
    if c.z < .7 and -.62 < c.y < .02 and abs(c.x) < .26: return COW_PINK
    if c.z < .74: return "#f4f2ee"
    k = vnoise(c.x * 2.2 + 5.3, c.y * 1.9 + c.z * 1.4) + .35 * vnoise(c.x * 6 + 1.7, c.y * 5 - c.z * 4)
    return "#1c1a1a" if k > .74 else "#f4f2ee"

def _sunk(tree, p, depth):
    loc, nrm, _, _ = tree.find_nearest(Vector(p))
    return loc - nrm * depth, nrm

def cow_body():
    M = Model()
    els = [('ELLIPSOID', (0, 0, .97), .62, (1.35, 1.55, 1.08)),           # the barrel
           ('ELLIPSOID', (0, .44, 1.0), .56, (1.3, 1.0, 1.15)),          # chest
           ('ELLIPSOID', (0, -.46, 1.02), .56, (1.3, 1.0, 1.1)),         # rump
           ('ELLIPSOID', (0, .38, 1.22), .3, (1.1, 1.4, .8)),            # withers
           ('ELLIPSOID', (0, -.72, 1.14), .26, (1.2, 1.0, 1.0)),         # tail head / pin bones
           ('ELLIPSOID', (0, .7, .98), .4, (1.1, 1.0, 1.2)),             # the base of the neck
           ('ELLIPSOID', (0, -.3, .6), .36, (1.15, 1.2, .85))]          # udder, grown on to the belly
    for sx in (-1, 1):
        els += [('ELLIPSOID', (sx * .26, -.44, 1.2), .17, (1, 1, 1)),    # hip bones
                ('ELLIPSOID', (sx * .22, .44, .8), .32, (.9, 1.0, 1.3)),  # shoulders down to the legs
                ('ELLIPSOID', (sx * .22, -.5, .82), .36, (.9, 1.15, 1.3))]   # thighs
    blobs(M, els, "#f4f2ee", res=.026, colorfn=cow_hide)
    T = surface_bvh(els, res=.03)
    for sx in (-1, 1):
        for sy in (-1, 1):
            top, nrm = _sunk(T, (sx * .08, -.3 + sy * .09, .25), .03)
            cyl(M, tuple(top), (top.x + sx * .005, top.y, top.z - .1), .022, "#e89090", 8, r2=.015)
    root, nrm = _sunk(T, (0, -.95, 1.2), .05)
    tube(M, [tuple(root), (0, root.y - .06, root.z - .1), (0, root.y - .07, .86), (0, root.y - .06, .66)], .03, "#f4f2ee", r_end=.018, res=3, segs=8, bev_res=1)
    blobs(M, [('ELLIPSOID', (0, root.y - .06, .6), .09, (.8, .8, 1.6)), ('ELLIPSOID', (0, root.y - .06, .54), .08, (.9, .9, 1.2))], "#1c1a1a", res=.012)   # the switch
    return M

def cow_head():
    """A thick neck and a broad, blunt head, modelled round the neck joint at the shoulders (origin), looking along +y."""
    M = Model()
    def coat(c, n):
        if c.y > .47 and c.z < -.04: return "#f2b0a8"                    # the muzzle
        if c.y > .27:   # the face: a white blaze down the middle, dark round the eyes and ears
            return "#f4f2ee" if abs(c.x) < .07 + (c.y - .27) * .35 else "#1c1a1a"
        return cow_hide(Vector(c) + Vector(COW_NECK), n)
    els = [('ELLIPSOID', (0, .02, 0), .4, (1.1, 1.0, 1.15)), ('ELLIPSOID', (0, .18, .04), .34, (1.05, 1.0, 1.1)),     # neck
           ('ELLIPSOID', (0, .18, -.15), .2, (.55, 1.6, 1.2)),                                                      # dewlap
           ('ELLIPSOID', (0, .34, .08), .32, (1.15, 1.0, 1.1)),                                                       # skull
           ('ELLIPSOID', (0, .45, -.03), .27, (1.1, 1.0, 1.0)),                                                     # face
           ('ELLIPSOID', (0, .52, -.11), .24, (1.2, .85, .95))]                                                     # muzzle
    blobs(M, els, "#f4f2ee", res=.014, colorfn=coat)
    T = surface_bvh(els, res=.02)
    for sx in (-1, 1):
        p, nrm = _sunk(T, (sx * .09, .62, -.11), .006)
        ell(M, tuple(p), (.026, .016, .028), "#5a2a2a", 10, 8)                                                   # nostrils
        p, nrm = _sunk(T, (sx * .3, .4, .08), .014)
        ell(M, tuple(p), (.05, .042, .055), "#18100e", 12, 10)                                                    # eyes
        ell(M, tuple(p + nrm * .04 + Vector((0, .008, .012))), (.015, .013, .016), "#ffffff", 8, 6)
        p, nrm = _sunk(T, (sx * .3, .28, .16), .03)
        out = Vector((sx, -.15, -.05)).normalized()
        ell(M, tuple(p + out * .09), (.11, .04, .06), "#1c1a1a", 14, 8)                                         # ears, held out sideways
        ell(M, tuple(p + out * .1 + Vector((0, .02, 0))), (.085, .022, .04), "#e8a0a0", 12, 6)
        p, nrm = _sunk(T, (sx * .17, .3, .3), .05)                                                              # horns: rooted in the poll
        tube(M, [tuple(p), (p.x + sx * .1, p.y, p.z + .06), (p.x + sx * .17, p.y + .05, p.z + .16)], .05, "#efe4c8", r_end=.014, res=3, segs=8, bev_res=1)
        ell(M, (p.x + sx * .172, p.y + .052, p.z + .165), (.02, .02, .024), "#4a3a2a", 8, 6)
    p, nrm = _sunk(T, (0, .32, .36), .03)
    blobs(M, [('ELLIPSOID', tuple(p), .14, (1.4, .8, .7)), ('ELLIPSOID', (p.x + .03, p.y + .04, p.z - .01), .1, (1, 1, .8))], "#1c1a1a", res=.01)   # forelock
    return M

def cow_leg():
    """One leg from the hip joint (origin) to the ground at z -.8: forearm, knee, cannon, fetlock, a cloven hoof."""
    M = Model()
    lathe(M, (0, 0, -.8), [(.0001, .06), (.066, .06), (.07, .1), (.08, .14), (.072, .2), (.07, .3), (.078, .36), (.1, .43), (.104, .48),
                           (.13, .56), (.155, .66), (.165, .74), (.14, .84), (.09, .92), (.0001, .95)], "#f4f2ee", 14)
    for sx in (-1, 1):
        ell(M, (sx * .036, .016, -.775), (.04, .074, .034), "#2a2422", 12, 8)
        ell(M, (sx * .03, -.045, -.7), (.014, .014, .014), "#2a2422", 8, 6)          # dewclaws
    lathe(M, (0, 0, -.8), [(.0001, 0), (.076, 0), (.078, .03), (.07, .062), (.0001, .066)], "#2a2422", 14)
    return M


def merchant_pickup(hauler=False):
    M = Model()
    paint, trim, glass = "#1b2027", "#343c46", "#4a6578"
    if hauler:
        paint, trim = "#e99328", "#27575a"
        # High slatted cargo rack and a strapped load of lumber.
        for y in (-.72, .72):
            for x in (.79, 1.42, 2.03):
                rbox(M, (x, y, 1.36), (.075, .08, 1.02), trim, .012)
            for z in (1.22, 1.47, 1.72):
                rbox(M, (1.41, y, z), (1.34, .055, .15), WOOD_L, .01)
        for k in range(4):
            for j in range(4):
                rbox(M, (1.41, -.45 + j * .3, 1.02 + k * .285), (1.32, .28, .27), WOOD, .018)
        for x in (1, 1.8):
            rbox(M, (x, 0, 2.02), (.1, 1.26, .035), trim, .008)
            for y in (-.61, .61):
                rbox(M, (x, y, 1.46), (.1, .04, 1.15), trim, .01)
        cyl(M, (0, 0, 1.59), (0, 0, 1.76), .115, "#ffb333", glow=True)
    rbox(M, (0, 0, .62), (4.16, 1.56, .47), paint, b=.12, segs=3)
    rbox(M, (-1.45, 0, .93), (1.26, 1.55, .31), paint, b=.11, segs=3)
    # Slanted windscreen, single cab and an open cargo bed.
    prism(M, [(-.94, .78), (-.88, 1.04), (-.53, 1.56), (.49, 1.56),
              (.71, 1.39), (.77, .78)], -.69, .69, paint)
    rbox(M, (.01, 0, 1.55), (1.13, 1.41, .085), paint, b=.04)
    rbox(M, (-.713, 0, 1.31), (.48, 1.27, .028), glass, b=.012, rot=(0, -56, 0))
    rbox(M, (.689, 0, 1.29), (.025, 1.23, .31), glass, b=.01, rot=(0, -15, 0))
    rbox(M, (1.36, 0, .846), (1.44, 1.33, .06), "#252a2f", b=.02)
    for side in (-1, 1):
        edge = side * .69
        y0, y1 = sorted((edge, edge + side * .016))
        prism(M, [(-.735, 1.087), (-.48, 1.467), (.45, 1.467),
                  (.57, 1.373), (.60, 1.087)], y0, y1, glass)
        rbox(M, (.48, side * .728, 1.01), (.19, .042, .042), trim, b=.017)
        rbox(M, (-.82, side * .79, 1.17), (.21, .2, .12), paint, b=.043)
        rbox(M, (1.38, side * .722, .985), (1.42, .15, .28), paint, b=.042)
        rbox(M, (-2.037, side * .54, .86), (.112, .36, .17), "#dcecf1", b=.038)
        rbox(M, (2.083, side * .64, .93), (.09, .2, .21), "#a52d37", b=.035)
        for x in (-1.29, 1.33):
            cyl(M, (x, side * .62, .365), (x, side * .92, .365), .365, "#16191e", segs=24, bev=.07)
            cyl(M, (x, side * .914, .365), (x, side * .936, .365), .234, "#757e87", segs=20, bev=.007)
            cyl(M, (x, side * .935, .365), (x, side * .956, .365), .105, "#333c45", segs=12)
    rbox(M, (2.025, 0, .966), (.14, 1.47, .33), paint, b=.042)
    rbox(M, (-2.07, 0, .84), (.115, .73, .185), "#14191e", b=.035)
    for z in (.79, .85, .91):
        rbox(M, (-2.13, 0, z), (.022, .64, .014), "#6a747d", b=.004)
    for x in (-2.04, 2.05):
        rbox(M, (x, 0, .59), (.23, 1.56, .16), trim, b=.046)
    rbox(M, (2.17, 0, .75), (.022, .24, .1), "#c0c9c8", b=.008)
    return M


# ---- Valley Biolab, DORFic style: glossy orange walls and glass, white resin floors and furniture with
# orange edges, glowing white ring lights in clusters, light coves along the ceiling line, big round light windows.
DORF_OR, DORF_OR2, DORF_OR3, DORF_W, DORF_W2 = "#f06a10", "#ff8a2a", "#c84e08", "#f6f4f1", "#e4e0dc"


def vring(M, c, r, rad, col, n=28, glow=True, m=6):
    """A torus standing up in the x-z plane (on a wall facing +y): n segments round, m round the tube."""
    bm = bmesh.new()
    rows = []
    for k in range(n):
        a = math.tau * k / n
        ca, sa = math.cos(a), math.sin(a)
        row = []
        for j in range(m):
            b = math.tau * j / m
            rr = r + rad * math.cos(b)
            row.append(bm.verts.new((c[0] + ca * rr, c[1] + rad * math.sin(b), c[2] + sa * rr)))
        rows.append(row)
    for k in range(n):
        for j in range(m):
            k2, j2 = (k + 1) % n, (j + 1) % m
            bm.faces.new((rows[k][j], rows[k2][j], rows[k2][j2], rows[k][j2]))
    M.add_bm(bm, col, glow)


def lab_tile(variant):
    M = Model()
    # poured white resin with faint joints; variant 3 lines the main corridor with an orange inlay
    glaze = ["#f2f0ec", "#ebe8e3", "#f6f4f0", "#efece8"][variant]
    rbox(M, (0, 0, -.046), (.997, .997, .089), "#d6d1cb", b=.012, segs=1)
    rbox(M, (0, 0, -.012), (.985, .985, .045), glaze, b=.01, segs=1)
    if variant == 3:
        rbox(M, (0, 0, .006), (.12, .995, .02), DORF_OR, b=.006, segs=1)
    if variant == 2:
        rbox(M, (0, 0, .004), (.36, .36, .012), "#ffe2c8", b=.18, segs=3)
    return M


def lab_flesh(variant):
    M = Model(subtle=.025)
    rng = random.Random(40 + variant)
    bm = bmesh.new()
    n = 11
    verts = []
    for j in range(n):
        row = []
        for i in range(n):
            x, y = i / (n - 1) - .5, j / (n - 1) - .5
            fade = max(0, 1 - (max(abs(x), abs(y)) * 2) ** 4)
            z = .018 + fade * (.035 + .09 * vnoise(x * 9 + variant, y * 9))
            row.append(bm.verts.new((x, y, z)))
        verts.append(row)
    for j in range(n - 1):
        for i in range(n - 1):
            bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
    colors = ["#683043", "#87374d", "#a14359", "#b95768", "#923748"]
    M.add_bm(bm, colors[0], colorfn=lambda p, _: colors[min(4, int(vnoise(p.x * 8 + variant, p.y * 8) * 5))])
    for i in range(3):
        x = -.34 + i * .29 + rng.uniform(-.08, .08)
        path = [(x - .12, -.48, .029), (x + .08, -.22, .067), (x, .05, .105),
                (x + .15, .25, .092), (x + .06, .46, .026)]
        tube(M, path, rng.uniform(.024, .042), rng.choice(("#5a2338", "#bb5b6c", "#712740")), r_end=.011, res=2, segs=6)
    return M


def lab_wall():
    M = Model()
    # a glossy orange panel with a rounded white skirting and a white ceiling cove with a light strip in it
    rbox(M, (0, 0, .82), (1.0, .16, 1.65), DORF_OR3, b=.02)
    rbox(M, (0, .012, .86), (.985, .16, 1.32), DORF_OR, b=.05, segs=3)
    rbox(M, (0, .03, .9), (.985, .13, .5), DORF_OR2, b=.05, segs=3)
    rbox(M, (0, .02, .1), (1.0, .2, .2), DORF_W, b=.06, segs=3)
    rbox(M, (0, .02, 1.58), (1.0, .26, .16), DORF_W, b=.06, segs=3)
    rbox(M, (0, .155, 1.5), (1.0, .03, .035), "#fff8ec", b=.012, glow=True)
    return M


def lab_window():
    M = Model()
    # a big round window: warm light through the orange glass, with louvres across it
    vring(M, (0, .12, .86), .42, .028, DORF_W, n=32, glow=False)
    cyl(M, (0, .1, .86), (0, .115, .86), .41, "#ffd8a8", segs=32, glow=True)
    cyl(M, (0, .116, .86), (0, .12, .86), .3, "#fff4e2", segs=28, glow=True)
    for z in (.62, .74, .86, .98, 1.1):
        w = 2 * math.sqrt(max(0, .41 ** 2 - (z - .86) ** 2))
        rbox(M, (0, .13, z), (w, .012, .02), "#ffb066", b=.005)
    return M


def lab_wall_clot():
    M = Model()
    rng = random.Random(120)
    for i in range(6):
        x, z = rng.uniform(-.4, .4), rng.uniform(.08, .74)
        ell(M, (x, .093, z), (rng.uniform(.13, .24), .12, rng.uniform(.1, .24)),
            rng.choice(("#7f3949", "#a34b60", "#612b41")), segs=10, rings=7)
    tube(M, [(-.48, .1, .1), (-.28, .12, .39), (.02, .19, .36), (.25, .1, .67), (.49, .09, .54)],
         .049, "#9e4d65", r_end=.012, segs=7)
    return M


def lab_beacon(emergency):
    M = Model()
    # glowing white rings set in a diamond, the DORFic wall light; the emergency one burns red-orange
    col = "#ff5a3a" if emergency else "#fffaf0"
    for x, z, r in ((0, 1.18, .13), (-.2, .9, .13), (.2, .9, .13), (0, .62, .13)) if not emergency else ((0, .9, .17),):
        vring(M, (x, .12, z), r, .017, col)
        vring(M, (x, .11, z), r + .02, .012, "#ffc890", glow=False)
    return M


def lab_console():
    M = Model()
    # a white console bent from one sheet with an orange edge (like the lounge chairs), a white-glowing screen
    rbox(M, (0, .04, .4), (.84, .6, .8), DORF_W, b=.09, segs=3)
    rbox(M, (0, .04, .4), (.86, .56, .72), DORF_OR, b=.05)
    rbox(M, (0, .12, .82), (.92, .58, .1), DORF_W, b=.045, segs=3)
    rbox(M, (0, -.2, 1.04), (.8, .1, .48), DORF_W2, b=.05, segs=3, rot=(12, 0, 0))
    rbox(M, (0, -.145, 1.05), (.66, .03, .34), "#fff3e4", b=.012, rot=(12, 0, 0), glow=True)
    for i in range(3):
        vring(M, (-.18 + i * .18, .22, .79), .045, .008, "#ff9a3a", n=12)
    return M


def lab_bench():
    M = Model()
    # the lounge-chair shape: a white slab top on a bent white leg with an orange inner edge
    rbox(M, (0, 0, .74), (.94, .84, .12), DORF_W, b=.05, segs=3)
    rbox(M, (0, 0, .67), (.9, .8, .04), DORF_OR, b=.015)
    for x in (-.38, .38):
        rbox(M, (x, 0, .36), (.12, .72, .68), DORF_W, b=.05, segs=3)
        rbox(M, (x * .87, 0, .36), (.03, .7, .64), DORF_OR, b=.01)
    for i, x in enumerate((-.26, -.07, .2)):
        cyl(M, (x, -.16, .8), (x, -.16, .98 + .11 * i), .056, ["#ffb066", "#f06a10", "#ffe0c0"][i], segs=12)
        cyl(M, (x, -.16, .99 + .11 * i), (x, -.16, 1.032 + .11 * i), .046, DORF_W, segs=12)
    rbox(M, (.16, .21, .83), (.42, .24, .06), "#fff6ea", b=.02)
    return M


def lab_tank():
    M = Model()
    # a specimen column: orange glass between glossy white collars, ringed with light
    for z in (.04, 1.42):
        cyl(M, (0, 0, z), (0, 0, z + .2), .43, DORF_W, segs=28, bev=.06)
    cyl(M, (0, 0, .24), (0, 0, 1.42), .37, "#ff8a2a", segs=28)
    cyl(M, (0, 0, .3), (0, 0, 1.36), .3, "#ffb066", segs=24)
    ell(M, (0, 0, .82), (.14, .14, .2), "#c84a5a", segs=12, rings=8)
    for z in (.3, 1.36):
        ring(M, (0, 0, z), .38, .016, "#fff6e8", n=28)
    rbox(M, (0, .41, .14), (.28, .08, .1), "#fff2e0", b=.02, glow=True)
    return M


def lab_crate():
    M = Model()
    rbox(M, (0, 0, .23), (.83, .69, .46), DORF_W, b=.07, segs=3)
    rbox(M, (0, 0, .45), (.86, .72, .06), DORF_OR, b=.025)
    for x in (-.26, .26):
        rbox(M, (x, .01, .25), (.06, .71, .38), DORF_W2, b=.02)
    rbox(M, (0, .35, .25), (.26, .03, .1), DORF_OR2, b=.02)
    return M


def lab_stairs():
    M = Model()
    # floating white treads on orange stringers, thin white rails with glass between
    for i in range(7):
        y, z = -.8 + i * .25, .04 + i * .12
        rbox(M, (0, y, z), (1.5, .26, .06), DORF_W, b=.02, segs=2)
        rbox(M, (0, y - .118, z - .01), (1.46, .02, .04), DORF_OR, b=.006)
    for x in (-.76, .76):
        rbox(M, (x, -.05, .4), (.06, 1.7, .08), DORF_OR, b=.02, rot=(25.6, 0, 0))
        for y, z in ((-.8, .04), (-.05, .4), (.7, .76)):
            cyl(M, (x, y, z), (x, y, z + .7), .014, DORF_W, segs=8)
        tube(M, [(x, -.83, .74), (x, .73, 1.48)], .022, DORF_W, res=1, segs=8)
        rbox(M, (x, -.05, .78), (.012, 1.6, .42), "#ffe4c8", b=.004, rot=(25.6, 0, 0))
    return M


def lab_door():
    M = Model()
    # sliding white doors with an orange frame and round portholes
    rbox(M, (0, 0, .88), (2.99, .24, 1.76), DORF_OR, b=.05, segs=3)
    for x in (-.72, .72):
        rbox(M, (x, .116, .9), (1.36, .09, 1.5), DORF_W, b=.06, segs=3)
        vring(M, (x, .17, 1.12), .2, .02, DORF_OR2, n=20, glow=False)
        cyl(M, (x, .16, 1.12), (x, .166, 1.12), .19, "#ffd9b0", segs=20)
    rbox(M, (0, .179, 1.62), (.38, .043, .09), "#ff4a3a", b=.015, glow=True)
    return M


def lab_heart():
    M = Model()
    rng = random.Random(501)
    for j in range(9):
        a = j * math.tau / 9
        x, y = math.cos(a), math.sin(a)
        tube(M, [(x * 1.82, y * 1.65, .04), (x * 1.15, y * .95, .15),
                 (x * .8, y * .62, .55), (x * .37, y * .42, 1.35)],
             .079, rng.choice(("#7b2e44", "#a84658", "#792a48")), r_end=.16, res=3, segs=10)
    ell(M, (0, 0, 1.04), (.81, .65, .99), "#8f2c47", segs=26, rings=20)
    for x, y, z, a in [(-.43, .07, 1.48, .58), (.4, .11, 1.52, .57), (.03, .46, 1.04, .49),
                       (-.28, -.37, .84, .48), (.37, -.33, .82, .44)]:
        ell(M, (x, y, z), (a, a * .74, a * 1.19), rng.choice(("#9e3750", "#b94660", "#7e2946")), segs=22, rings=14)
    for i in range(15):
        a = rng.random() * math.tau
        x, y = math.sin(a) * .65, math.cos(a) * .58
        z, s = rng.uniform(.54, 1.7), rng.uniform(.13, .29)
        ell(M, (x, y, z), (s, s, s * 1.19), rng.choice(("#b94362", "#aa3854", "#702b4c")), segs=12, rings=8)
    for x in (-.42, -.05, .46):
        tube(M, [(x * .45, .15, 1.22), (x, .42, 1.77), (x * 1.1, .53, 2.11),
                 (x * 1.6, .54, 2.31)], .1, "#d46c78", r_end=.062, segs=9)
    tube(M, [(-.5, .52, 1.39), (-.14, .69, 1.16), (.18, .58, .82), (.46, .43, .62)],
         .057, "#e08089", r_end=.022, segs=8)
    return M


def lab_rifle():
    M = Model()
    # Stylized expedition loot. Its long axis matches the existing hand rig.
    rbox(M, (0, 0, .12), (.13, .2, .53), "#384953", b=.024)
    rbox(M, (0, 0, -.33), (.12, .145, .4), "#60716c", b=.02)
    cyl(M, (0, 0, -.51), (0, 0, -.94), .033, "#2d353c", segs=12)
    rbox(M, (0, 0, -.928), (.086, .088, .11), "#484c55", b=.017)
    rbox(M, (0, 0, .48), (.1, .17, .26), "#505f5f", b=.018)
    rbox(M, (0, .016, .62), (.112, .21, .081), "#222e33", b=.017)
    rbox(M, (0, .147, .11), (.11, .18, .19), "#323c41", b=.024, rot=(15, 0, 0))
    rbox(M, (0, -.151, .018), (.14, .14, .15), "#242f36", b=.03)
    rbox(M, (0, -.192, -.052), (.08, .055, .035), "#61b1b9", b=.012, glow=True)
    return M


def lab_flight():
    M = Model()
    # one walkable flight, 3 tiles wide and 7 long, climbing 1.8 tiles towards -y: floating white treads with
    # orange nosings on solid glossy orange stringers, a white rail on glass panels down each side
    n, H, L = 14, 1.8, 7.0
    for i in range(n):
        y0 = L / 2 - i * L / n
        z = (i + 1) * H / n
        rbox(M, (0, y0 - L / n / 2, z - .03), (2.86, L / n + .02, .06), DORF_W, b=.02, segs=2)
        rbox(M, (0, y0 - .02, z - .045), (2.82, .04, .05), DORF_OR2, b=.012, segs=1)
    for x in (-1.46, 1.46):
        bm_pts = [(L / 2 + .02, 0), (L / 2 + .02, .16), (-L / 2, H + .16), (-L / 2, 0)]
        # the stringer as a sloped slab: a prism in the y-z plane, extruded across x
        bm = bmesh.new()
        a = [bm.verts.new((x - .07, y, z)) for y, z in bm_pts]
        b = [bm.verts.new((x + .07, y, z)) for y, z in bm_pts]
        bm.faces.new(a); bm.faces.new(list(reversed(b)))
        for k in range(4):
            j = (k + 1) % 4
            bm.faces.new((a[k], b[k], b[j], a[j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        M.add_bm(bm, DORF_OR, smooth=False)
        for t in (0.0, .25, .5, .75, 1.0):
            y = L / 2 - .25 - t * (L - .5)
            z = .16 + (L / 2 - y) / L * H
            cyl(M, (x, y, z), (x, y, z + .62), .02, DORF_W, segs=8)
        tube(M, [(x, L / 2 - .25, .8), (x, -L / 2 + .25, H + .78)], .035, DORF_W, res=1, segs=10)
        glass = bmesh.new()
        q = [(L / 2 - .25, .2), (L / 2 - .25, .76), (-L / 2 + .25, H + .74), (-L / 2 + .25, H + .18)]
        vs = [glass.verts.new((x, y, z)) for y, z in q]
        glass.faces.new(vs)
        M.add_bm(glass, "#ffe0c0", smooth=False)
    return M


def lab_chair():
    M = Model()
    # a DORFic lounge chair: one glossy white shell bent round an orange seat, on a white pedestal
    lathe(M, (0, 0, 0), [(.26, 0), (.27, .02), (.08, .05), (.06, .3), (.0001, .3)], DORF_W, segs=24)
    rbox(M, (0, .02, .38), (.74, .7, .14), DORF_W, b=.065, segs=3)
    rbox(M, (0, .05, .46), (.6, .54, .06), DORF_OR, b=.028, segs=3)
    rbox(M, (0, -.31, .72), (.74, .12, .66), DORF_W, b=.055, segs=3, rot=(-12, 0, 0))
    rbox(M, (0, -.25, .72), (.6, .03, .5), DORF_OR, b=.014, segs=2, rot=(-12, 0, 0))
    for x in (-.36, .36):
        rbox(M, (x, -.02, .56), (.1, .62, .3), DORF_W, b=.045, segs=3)
        rbox(M, (x * .86, -.02, .56), (.02, .58, .24), DORF_OR2, b=.008)
    return M


def lab_desk():
    M = Model()
    # the reception counter: a long glossy orange pill with a white top, a glowing band and round lamps
    rbox(M, (0, 0, .5), (7.6, 1.5, 1.0), DORF_OR, b=.5, segs=5)
    rbox(M, (0, 0, .55), (7.3, 1.25, .5), DORF_OR2, b=.24, segs=4)
    rbox(M, (0, 0, 1.04), (7.9, 1.8, .1), DORF_W, b=.05, segs=3)
    rbox(M, (0, .79, .26), (7.0, .03, .05), "#fff2e0", b=.012, glow=True)
    rbox(M, (0, 0, .03), (7.4, 1.3, .06), DORF_W2, b=.03, segs=2)
    for x in (-2.6, 0, 2.6):
        rbox(M, (x, -.1, 1.33), (.7, .08, .44), DORF_W2, b=.04, segs=3, rot=(-10, 0, 0))
        rbox(M, (x, -.05, 1.34), (.58, .02, .32), "#fff3e4", b=.01, rot=(-10, 0, 0), glow=True)
    for x in (-3.4, 3.4):
        vring(M, (x, .9, .55), .2, .025, "#fffaf0", n=20)
    return M


def lab_table():
    M = Model()
    # a white oval table on one fluted orange column
    lathe(M, (0, 0, 0), [(.42, 0), (.44, .03), (.2, .07), (.11, .12), (.1, .66), (.24, .7), (.0001, .7)], DORF_OR, segs=28)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=40, radius1=1, radius2=1, depth=.08)
    bmesh.ops.scale(bm, vec=Vector((.98, .47, 1)), verts=bm.verts)
    bevel_edges(bm, .03, 3)
    bmesh.ops.translate(bm, vec=Vector((0, 0, .76)), verts=bm.verts)
    M.add_bm(bm, DORF_W)
    rng = random.Random(77)
    for i in range(5):
        x, y = rng.uniform(-.7, .7), rng.uniform(-.25, .25)
        rbox(M, (x, y, .81), (.3, .22, .012), "#fffdf8", b=.004, rot=(0, 0, rng.uniform(-30, 30)))
    lathe(M, (.55, .12, .8), [(.05, 0), (.055, .14), (.0001, .14)], "#ffb066", segs=12)
    return M


def lab_shelf():
    M = Model()
    # white open shelving 3 tiles long with an orange back and jars
    rbox(M, (0, .2, .75), (2.9, .1, 1.5), DORF_OR, b=.04)
    for z in (.06, .55, 1.04, 1.5):
        rbox(M, (0, 0, z), (2.96, .5, .06), DORF_W, b=.025, segs=2)
    for x in (-1.45, 0, 1.45):
        rbox(M, (x, 0, .78), (.07, .5, 1.5), DORF_W, b=.03, segs=2)
    rng = random.Random(9)
    for z in (.09, .58, 1.07):
        x = -1.3
        while x < 1.25:
            h = rng.uniform(.18, .34)
            if abs(x) > .1:
                lathe(M, (x, 0, z), [(.08, 0), (.085, h * .8), (.05, h), (.0001, h)], rng.choice(("#ffb066", "#fff0dc", "#c84a5a", "#ffd2a8")), segs=12)
            x += rng.uniform(.22, .34)
    return M


def lab_barricade():
    M = Model()
    # what she dragged across the doorway: desks on end, a lounge chair, crates and a bent wall panel
    rng = random.Random(31)
    rbox(M, (-.9, 0, .55), (1.1, .14, 1.1), DORF_W, b=.05, rot=(0, 8, 4))
    rbox(M, (.6, .05, .5), (1.4, .16, 1.0), DORF_OR, b=.06, rot=(0, -6, -8))
    rbox(M, (0, -.18, .25), (.8, .6, .5), DORF_W, b=.07, rot=(0, 0, 14))
    rbox(M, (0, -.18, .47), (.82, .62, .05), DORF_OR, b=.02, rot=(0, 0, 14))
    rbox(M, (1.15, -.15, .2), (.7, .55, .4), DORF_W2, b=.06, rot=(0, 0, -20))
    rbox(M, (-1.2, -.1, .9), (.7, .5, .4), DORF_W, b=.06, rot=(18, 0, 30))
    rbox(M, (.1, .12, 1.18), (2.6, .12, .14), DORF_W, b=.05, rot=(0, -9, 0))
    for i in range(3):
        x = -1.1 + i * 1.1 + rng.uniform(-.2, .2)
        cyl(M, (x, .2, .05), (x + rng.uniform(-.3, .3), .2, 1.3), .04, DORF_W2, segs=8)
    rbox(M, (-.3, .02, 1.42), (.6, .5, .12), DORF_W, b=.05, rot=(0, 25, 10))
    return M


def lab_breach():
    M = Model()
    # a membrane of flesh across a 5-tile doorway, veined and slit down the middle
    bm = bmesh.new()
    nu, nv = 26, 12
    verts = []
    for j in range(nv):
        row = []
        for i in range(nu):
            u, v = i / (nu - 1), j / (nv - 1)
            x, z = (u - .5) * 5.0, v * 1.66
            edge = min(u, 1 - u, v, 1 - v)
            bulge = .1 + .22 * min(1, edge * 4) * (.6 + .4 * vnoise(x * 2.2, z * 2.5))
            gap = math.exp(-((u - .5) * 30) ** 2) * min(1, edge * 6)
            row.append(bm.verts.new((x, bulge - gap * .25, z)))
        verts.append(row)
    for j in range(nv - 1):
        for i in range(nu - 1):
            bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
    cols = ["#6a2840", "#8a3550", "#a8475f", "#7a2c48"]
    M.add_bm(bm, cols[0], colorfn=lambda p, _: cols[min(3, int(vnoise(p.x * 3, p.z * 3) * 4))])
    rng = random.Random(8)
    for k in range(9):
        x0 = rng.uniform(-2.4, 2.4)
        pts = [(x0, .3, rng.uniform(0, .2))]
        for s in range(3):
            pts.append((pts[-1][0] + rng.uniform(-.5, .5), .34, pts[-1][2] + rng.uniform(.35, .55)))
        tube(M, pts, rng.uniform(.03, .05), rng.choice(("#4e1a30", "#c25c72", "#5e2038")), r_end=.012, res=2, segs=6)
    for k in range(7):
        ell(M, (rng.uniform(-2.3, 2.3), .3, rng.uniform(.1, 1.5)), (rng.uniform(.12, .26), .12, rng.uniform(.1, .22)),
            rng.choice(("#9b3c55", "#7f2d46", "#b5506a")), segs=10, rings=7)
    return M


def lab_beast():
    M = Model(subtle=.03)
    # the thing in the lair: a long low knot of flesh dragging itself on its front limbs, one open maw,
    # ribs of tumour along its back. Its legs are separate (lab_beast_leg) so the game can crawl them.
    blobs(M, [('ELLIPSOID', (0, .1, .55), .9, (1.0, 1.5, .55)), ('ELLIPSOID', (0, -.7, .62), .7, (1.0, .9, .7)),
              ('ELLIPSOID', (0, .95, .4), .6, (.8, .9, .5)), ('BALL', (.4, -.2, .9), .35), ('BALL', (-.35, .3, .85), .4),
              ('BALL', (.1, .6, .78), .32), ('ELLIPSOID', (0, -1.25, .55), .45, (1.0, .8, .75))],
          "#8d3650", res=.05, colorfn=lambda p, _: ("#6c2840", "#8d3650", "#a84560", "#c35c72")[min(3, int(vnoise(p.x * 2.5, p.y * 2.5 + p.z) * 4))])
    rbox(M, (0, -1.55, .5), (.6, .2, .34), "#3a0f1e", b=.12, segs=3)
    rng = random.Random(66)
    for i in range(9):
        x = rng.uniform(-.25, .25)
        for sgn in (-1, 1):
            if i < 4: cyl(M, (sgn * .22 + x * .2, -1.6, .66 - (sgn + 1) * .16), (sgn * .2 + x * .2, -1.62, .55 - (sgn + 1) * .04), .025, "#f3e6d0", segs=6, r2=.003)
    for k in range(14):
        y = -1.0 + k * .16
        ell(M, (rng.uniform(-.5, .5), y, .95 + rng.uniform(-.1, .15)), (rng.uniform(.1, .2),) * 3, rng.choice(("#e47a92", "#c85a78", "#f09aac", "#b4485e")), segs=10, rings=7)
    for k in range(5):
        a = rng.uniform(0, math.tau)
        tube(M, [(math.cos(a) * .5, -.2 + math.sin(a), .5), (math.cos(a) * .9, -.1 + math.sin(a) * 1.3, .1), (math.cos(a) * 1.2, math.sin(a) * 1.5, .02)],
             .06, "#6a2a40", r_end=.015, segs=7)
    ell(M, (-.28, -1.38, .82), (.07, .07, .07), "#ffe36a", segs=10, rings=7, glow=True)
    ell(M, (.3, -1.33, .76), (.05, .05, .05), "#ffe36a", segs=10, rings=7, glow=True)
    ell(M, (.1, -1.4, .95), (.04, .04, .04), "#ffe36a", segs=8, rings=6, glow=True)
    return M


def lab_beast_leg():
    M = Model()
    # one dragging limb, pivoting at the shoulder (origin), reaching out along +x and down to a clawed hand
    tube(M, [(0, 0, 0), (.45, 0, .22), (.95, 0, .05), (1.25, 0, -.45)], .16, "#8d3650", r_end=.07, res=3, segs=10)
    ell(M, (.45, 0, .22), (.2, .18, .18), "#a84560", segs=12, rings=8)
    for a in (-35, 0, 35):
        r = math.radians(a)
        cyl(M, (1.25, 0, -.45), (1.25 + math.cos(r) * .05, math.sin(r) * .25, -.62), .035, "#f0dcc4", segs=6, r2=.006)
    return M


# ---- loot chests: every quest item sits in the same chest (Frutiger Aero: glossy aqua shell, a white
# highlight band, silver trim). The lid is its own mesh, hinged along the back at the origin, so it opens.
CH_BLUE, CH_BLUE2, CH_PALE, CH_SILVER = "#0288d1", "#5ab8ff", "#aee6fb", "#e8eef2"


def loot_chest():
    M = Model()
    rbox(M, (0, 0, .2), (.86, .6, .4), CH_BLUE, b=.09, segs=4)
    rbox(M, (0, 0, .29), (.88, .62, .1), CH_BLUE2, b=.05, segs=3)
    rbox(M, (0, 0, .03), (.9, .64, .06), CH_SILVER, b=.03, segs=2)
    for x in (-.3, .3):
        rbox(M, (x, 0, .2), (.07, .64, .38), CH_SILVER, b=.03, segs=2)
    rbox(M, (0, .31, .36), (.16, .04, .14), CH_SILVER, b=.03, segs=3)
    cyl(M, (0, .33, .34), (0, .345, .34), .035, "#34c759", segs=14)
    rbox(M, (0, 0, .41), (.8, .54, .02), "#04283a", b=.008)
    return M


def loot_chest_lid():
    M = Model()
    # modelled closed with the hinge (back top edge) at the origin
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=1, radius2=1, depth=.88)
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'Y'))
    bmesh.ops.scale(bm, vec=Vector((1, .31, .2)), verts=bm.verts)
    bm.verts.ensure_lookup_table()
    for v in bm.verts:
        if v.co.z < 0:
            v.co.z = 0
    bevel_edges(bm, .03, 2)
    bmesh.ops.translate(bm, vec=Vector((0, .3, .02)), verts=bm.verts)
    M.add_bm(bm, CH_BLUE)
    rbox(M, (0, .3, .03), (.9, .64, .05), CH_SILVER, b=.02, segs=2)
    for x in (-.3, .3):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=28, radius1=1, radius2=1, depth=.075)
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'Y'))
        bmesh.ops.scale(bm, vec=Vector((1, .325, .215)), verts=bm.verts)
        bm.verts.ensure_lookup_table()
        for v in bm.verts:
            if v.co.z < 0:
                v.co.z = 0
        bmesh.ops.translate(bm, vec=Vector((x, .3, .02)), verts=bm.verts)
        M.add_bm(bm, CH_SILVER)
    # the glassy highlight across the top half of the lid
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=1, radius2=1, depth=.5)
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'Y'))
    bmesh.ops.scale(bm, vec=Vector((1, .2, .12)), verts=bm.verts)
    bm.verts.ensure_lookup_table()
    for v in bm.verts:
        if v.co.z < 0:
            v.co.z = 0
    bmesh.ops.translate(bm, vec=Vector((-.12, .24, .1)), verts=bm.verts)
    M.add_bm(bm, "#dff6ff")
    return M


# ---- Fleshheart Cave: dark rock run through with growth, glowing pustules, a heart full of gold
ROCK, ROCK2, ROCK3 = "#3b2e30", "#4d3b3c", "#2a2023"
FLESH = ("#6c2840", "#8d3650", "#a84560", "#c35c72")


def flesh_col(k=2.5):
    return lambda p, _: FLESH[min(3, int(vnoise(p.x * k, p.y * k + p.z) * 4))]


def rock_col(k=3.0):
    """Cave rock: dark strata in bands up the height, mottled, with the odd wet highlight."""
    cols = (ROCK3, ROCK, ROCK2, "#5e4a48")
    def fn(c, n):
        band = vnoise(c.z * 5.5 + vnoise(c.x * k, c.y * k) * 1.4, c.x * .3)
        wet = n.z > .55 and vnoise(c.x * 9, c.y * 9) > .82
        return "#7a6562" if wet else cols[min(3, int(band * 4))]
    return fn


def veined_flesh(k=2.4):
    """Flesh with darker veins wandering across it and pale wet patches."""
    def fn(c, n):
        v = vnoise(c.x * k * 2.3 + c.z, c.y * k * 2.3 - c.z)
        if abs(v - .5) < .045:
            return "#4a1426"
        w = vnoise(c.x * k, c.y * k + c.z * 1.7)
        return FLESH[min(3, int(w * 4))] if n.z < .7 or w < .8 else "#d77a8c"
    return fn


def vein_wrap(M, rng, r0, z0, z1, turns, rad, col, cx=0.0, cy=0.0, taper=.6):
    """A vein spiralling up round a column."""
    pts = []
    a0 = rng.uniform(0, math.tau)
    for k in range(9):
        t = k / 8
        r = r0 * (1 - taper * t)
        a = a0 + t * turns * math.tau
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r, z0 + (z1 - z0) * t))
    tube(M, pts, rad, col, r_end=rad * .4, res=3, segs=7)


def organic_lathe(M, c, prof, col, segs=28, wob=.12, seed=0.0, colorfn=None, bvh=False, glow=False):
    """A lathe whose rings wobble (value noise round and up), so rock and flesh don't look turned on a lathe.
    Returns a BVH of the surface when asked (to lay veins along it)."""
    from mathutils.bvhtree import BVHTree
    bm = bmesh.new()
    rings = []
    for (r, z) in prof:
        ring_ = []
        for k in range(segs):
            a = math.tau * k / segs
            n = 1 + wob * (vnoise(math.cos(a) * 1.7 + seed, z * 2.6 + math.sin(a) * 1.7) - .5) * 2
            ring_.append(bm.verts.new((c[0] + math.cos(a) * r * n, c[1] + math.sin(a) * r * n, c[2] + z)))
        rings.append(ring_)
    for j in range(len(rings) - 1):
        for k in range(segs):
            bm.faces.new((rings[j][k], rings[j][(k + 1) % segs], rings[j + 1][(k + 1) % segs], rings[j + 1][k]))
    for ring_, top in ((rings[0], False), (rings[-1], True)):
        if prof[-1 if top else 0][0] > 1e-4:
            bm.faces.new(ring_ if top else list(reversed(ring_)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    tree = BVHTree.FromBMesh(bm) if bvh else None
    M.add_bm(bm, col, glow, colorfn=colorfn)
    return tree


def surface_bvh(elems, res=.05, thresh=.6):
    """The surface a set of metaballs makes, as a BVH (the geometry itself is added separately with blobs)."""
    from mathutils.bvhtree import BVHTree
    mb = bpy.data.metaballs.new("s")
    mb.resolution = res
    mb.threshold = thresh
    for e in elems:
        el = mb.elements.new()
        el.type, el.co, el.radius = e[0], e[1], e[2]
        if len(e) > 3:
            el.size_x, el.size_y, el.size_z = e[3]
    ob = bpy.data.objects.new("s", mb)
    SCENE.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bm = bmesh.new()
    bm.from_mesh(me)
    tree = BVHTree.FromBMesh(bm)
    bm.free()
    bpy.data.meshes.remove(me)
    bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.metaballs.remove(mb)
    return tree


def on_surface(tree, ctrl, lift, n=16):
    """A path through control points, resampled and pressed onto a surface (lifted off it a little)."""
    pts = []
    for k in range(n):
        t = k / (n - 1) * (len(ctrl) - 1)
        i = min(int(t), len(ctrl) - 2)
        f = t - i
        p0, p1, p2, p3 = (ctrl[max(i - 1, 0)], ctrl[i], ctrl[i + 1], ctrl[min(i + 2, len(ctrl) - 1)])
        q = [_cat(p0[d], p1[d], p2[d], p3[d], f) for d in range(3)]
        loc, nrm, _, _ = tree.find_nearest(Vector(q))
        if loc is None:
            continue
        pts.append(tuple(loc + nrm * lift))
    return pts


def stud(tree, p, r, col, glow=True, sink=.4):
    """A round growth set into a surface at the point nearest p."""
    loc, nrm, _, _ = tree.find_nearest(Vector(p))
    return loc + nrm * r * (1 - sink), r, col, glow


def cave_spire():
    M = Model(subtle=.04)
    rng = random.Random(3)
    # a stalagmite of banded rock built up in drip ledges, a flowstone apron at its foot, two younger ones grown
    # against it, a still puddle; flesh roots creep up out of the ground and over the apron, amber growths in the cracks
    organic_lathe(M, (0, 0, 0), [(.85, 0), (.8, .04), (.62, .1), (.5, .16)], ROCK3, segs=30, wob=.2, seed=1, colorfn=rock_col(2))
    prof = [(.52, .1), (.47, .25), (.5, .32), (.4, .42), (.35, .62), (.38, .7), (.29, .82), (.24, 1.0), (.26, 1.07), (.18, 1.2), (.12, 1.36), (.07, 1.48), (.0001, 1.62)]
    tree = organic_lathe(M, (0, 0, 0), prof, ROCK2, segs=26, wob=.16, seed=4, colorfn=rock_col(), bvh=True)
    organic_lathe(M, (.38, .18, .05), [(.2, 0), (.16, .18), (.15, .25), (.1, .42), (.05, .58), (.0001, .7)], ROCK, segs=16, wob=.15, seed=7, colorfn=rock_col())
    organic_lathe(M, (-.3, -.32, .05), [(.14, 0), (.11, .14), (.06, .3), (.0001, .4)], ROCK, segs=14, wob=.15, seed=9, colorfn=rock_col())
    organic_lathe(M, (-.62, .38, .005), [(.26, 0), (.25, .012), (.0001, .016)], "#2c3a46", segs=20, wob=.25, seed=3)
    for i in range(4):
        a = rng.uniform(0, math.tau)
        ctrl = [(math.cos(a) * 1.05, math.sin(a) * 1.05, 0), (math.cos(a) * .7, math.sin(a) * .7, .08), (math.cos(a + .25) * .5, math.sin(a + .25) * .5, .3),
                (math.cos(a + .5) * .4, math.sin(a + .5) * .4, rng.uniform(.5, .8))]
        tube(M, on_surface(tree, ctrl, .03, n=12), .045, rng.choice(FLESH[:3]), r_end=.012, res=2, segs=7)
    for i in range(5):
        a = rng.uniform(0, math.tau)
        c, r, col, g = stud(tree, (math.cos(a), math.sin(a), rng.uniform(.3, 1.1)), rng.uniform(.04, .07), rng.choice(("#ffb24a", "#ffcf6a")))
        ell(M, tuple(c), (r, r, r * 1.2), col, segs=10, rings=7, glow=g)
    for i in range(9):
        a = rng.uniform(0, math.tau)
        rr = rng.uniform(.75, 1.05)
        ell(M, (math.cos(a) * rr, math.sin(a) * rr, .02), (rng.uniform(.05, .1), rng.uniform(.04, .08), .045), rng.choice((ROCK, ROCK2, ROCK3)), segs=7, rings=5)
    return M


def cave_pod():
    M = Model()
    rng = random.Random(5)
    # a clutch of egg sacs on a bed of flesh: veins run over each sac, the top splits open on a glowing yolk
    blobs(M, [('ELLIPSOID', (0, 0, .04), .5, (1.1, 1, .2))], FLESH[0], res=.04, colorfn=veined_flesh())
    for (x, y, sz) in ((0, 0, 1.0), (.26, .14, .75), (-.2, -.16, .7), (.05, -.3, .55)):
        h = .42 * sz
        blobs(M, [('ELLIPSOID', (x, y, h * .55), .3 * sz, (1, 1, 1.35))], FLESH[2], res=.03, colorfn=veined_flesh(3))
        for k in range(4):
            a = rng.uniform(0, math.tau)
            pts = [(x + math.cos(a) * .2 * sz, y + math.sin(a) * .2 * sz, .05), (x + math.cos(a) * .26 * sz, y + math.sin(a) * .26 * sz, h * .5),
                   (x + math.cos(a + .6) * .14 * sz, y + math.sin(a + .6) * .14 * sz, h * .95)]
            tube(M, pts, .018 * sz + .006, "#4a1426", r_end=.006, res=2, segs=5)
        ell(M, (x, y, h * 1.02), (.13 * sz, .13 * sz, .07 * sz), rng.choice(("#ffcf5a", "#ffe08a")), segs=12, rings=7, glow=True)
        ring(M, (x, y, h * .99), .14 * sz, .025 * sz, FLESH[3], n=18)
    return M


def cave_pillar():
    M = Model(subtle=.04)
    rng = random.Random(8)
    # a column where a stalactite met a stalagmite: banded rock, pinched in the middle, ledged with drips. Flesh
    # has taken one side of it: a lumpy growth with veins spreading out over the rock, glowing pustules, and
    # strands hanging off it
    prof = [(.78, 0), (.72, .06), (.58, .14), (.5, .3), (.52, .38), (.42, .55), (.36, .75), (.3, .95), (.29, 1.05), (.33, 1.2), (.4, 1.4), (.38, 1.47), (.48, 1.65), (.62, 1.85), (.75, 2.0)]
    tree = organic_lathe(M, (0, 0, 0), prof, ROCK2, segs=30, wob=.14, seed=2, colorfn=rock_col(2.4), bvh=True)
    growth = [('ELLIPSOID', (.3, .05, 1.05), .42, (.8, 1.1, 1.6)), ('BALL', (.32, .22, .7), .3), ('BALL', (.36, -.15, 1.4), .32), ('BALL', (.28, .25, 1.3), .25), ('BALL', (.4, -.05, .55), .26)]
    blobs(M, growth, FLESH[1], res=.035, colorfn=veined_flesh(2.6))
    flesh = surface_bvh(growth, res=.05)
    for i in range(7):
        a = rng.uniform(-1.2, 1.2)
        z0 = rng.uniform(.6, 1.45)
        ctrl = [(.5, math.sin(a) * .2, z0), (math.cos(a + .9) * .5, math.sin(a + .9) * .5, z0 + rng.uniform(-.3, .3)), (math.cos(a + 1.7) * .5, math.sin(a + 1.7) * .5, z0 + rng.uniform(-.5, .5))]
        tube(M, on_surface(tree, ctrl, .02, n=12), .03, rng.choice(("#4a1426", FLESH[0])), r_end=.008, res=2, segs=6)
    for i in range(5):
        c, r, col, g = stud(flesh, (.8, rng.uniform(-.4, .4), rng.uniform(.6, 1.5)), rng.uniform(.06, .09), rng.choice(("#ffe36a", "#ffcf3a")), sink=.5)
        ell(M, tuple(c), (r, r, r), col, segs=10, rings=7, glow=g)
    for i in range(3):
        y = rng.uniform(-.25, .25)
        z = rng.uniform(1.0, 1.5)
        tube(M, [(.62, y, z), (.72, y + .03, z - .3), (.7, y, z - .55 - rng.uniform(0, .2))], .018, FLESH[2], r_end=.03, res=2, segs=6)
    for i in range(8):
        a = rng.uniform(0, math.tau)
        rr = rng.uniform(.8, 1.05)
        ell(M, (math.cos(a) * rr, math.sin(a) * rr, .02), (rng.uniform(.05, .1), rng.uniform(.04, .08), .045), rng.choice((ROCK, ROCK2, ROCK3)), segs=7, rings=5)
    return M


def cave_heart():
    M = Model(subtle=.03)
    rng = random.Random(77)
    # the heart of the cave, grown into the floor: a great knotted heart in chambers (two swollen atria on top of a
    # ventricle), coronary veins and gold seams running over it, gold pustules set in it, an aorta and a second
    # trunk arching out of the top, roots heaving out across the floor, and curved spurs of bone rising round it
    body = [('ELLIPSOID', (0, 0, 1.75), 2.45, (1.0, .85, 1.0)), ('ELLIPSOID', (.15, -.1, .95), 1.6, (1, .9, .8)),
            ('BALL', (-.75, .25, 2.8), 1.45), ('BALL', (.8, .2, 2.85), 1.4), ('BALL', (.05, .8, 2.0), 1.25), ('BALL', (-.2, -.75, 1.6), 1.2)]
    blobs(M, body, FLESH[1], res=.055, colorfn=veined_flesh(1.3))
    tree = surface_bvh(body, res=.08)
    # the groove between the chambers and the veins branching from it
    tube(M, on_surface(tree, [(-1.5, -.2, 2.3), (-.4, -.9, 1.9), (.5, -.85, 1.6), (1.4, -.3, 1.4)], .03, n=18), .08, "#4a1426", r_end=.05, res=2, segs=7)
    for i in range(9):
        a = i * math.tau / 9 + rng.uniform(-.2, .2)
        ctrl = [(math.cos(a) * 1.3, math.sin(a) * 1.1, 2.9), (math.cos(a + .2) * 1.6, math.sin(a + .2) * 1.4, 2.0), (math.cos(a + .35) * 1.5, math.sin(a + .35) * 1.3, 1.1), (math.cos(a + .4) * 1.1, math.sin(a + .4) * 1.0, .4)]
        tube(M, on_surface(tree, ctrl, .05, n=16), .065 if i % 3 else .09, "#5a1030" if i % 2 else "#4a1426", r_end=.02, res=2, segs=7)
    for i in range(6):
        a = rng.uniform(0, math.tau)
        ctrl = [(math.cos(a) * 1.4, math.sin(a) * 1.2, rng.uniform(1.0, 1.4)), (math.cos(a + .3) * 1.6, math.sin(a + .3) * 1.4, 1.9), (math.cos(a + .1) * 1.5, math.sin(a + .1) * 1.3, 2.6)]
        tube(M, on_surface(tree, ctrl, .04, n=14), .05, "#ffd24a", r_end=.015, res=2, segs=6)
    for i in range(12):
        a = rng.uniform(0, math.tau)
        c, r, col, g = stud(tree, (math.cos(a) * 3, math.sin(a) * 3, rng.uniform(.9, 3.0)), rng.uniform(.1, .17), rng.choice(("#ffd24a", "#ffe58a")), sink=.45)
        ell(M, tuple(c), (r, r, r), col, segs=12, rings=8, glow=g)
    # the great vessels: an arch to one side, a trunk to the other, and three stubs open at the top
    tube(M, [(.2, .1, 3.2), (.4, .2, 3.9), (1.0, .15, 4.3), (1.6, 0, 4.0), (1.9, -.1, 3.3)], .3, FLESH[3], r_end=.24, res=4, segs=12)
    tube(M, [(-.3, -.1, 3.1), (-.5, -.2, 3.8), (-1.1, -.3, 4.0), (-1.5, -.2, 3.6)], .24, FLESH[2], r_end=.2, res=4, segs=12)
    for (x, y, z, dx) in ((.55, .2, 4.1, .15), (.95, .15, 4.3, .05), (1.35, .05, 4.2, -.05)):
        tube(M, [(x, y, z), (x + dx, y, z + .35), (x + dx * 1.5, y, z + .55)], .09, FLESH[3], r_end=.08, res=2, segs=9)
        ring(M, (x + dx * 1.5, y, z + .56), .08, .025, "#4a1426", n=14)
    for (x, y, z) in ((1.9, -.1, 3.3), (-1.5, -.2, 3.6)):
        ell(M, (x, y, z - .05), (.22, .22, .16), "#ffd24a", segs=12, rings=7, glow=True)
    # roots: out of the base and down into the floor
    for j in range(12):
        a = j * math.tau / 12 + rng.uniform(-.12, .12)
        x, y = math.cos(a), math.sin(a)
        far = rng.uniform(3.0, 3.8)
        tube(M, [(x * 1.0, y * .9, 1.0), (x * 1.8, y * 1.6, .55), (x * 2.6, y * 2.4, .15), (x * far, y * far, -.05)], .2, rng.choice(FLESH[:3]), r_end=.04, res=3, segs=10)
        if j % 2 == 0:
            b = a + rng.choice((-.35, .35))
            tube(M, [(x * 2.5, y * 2.3, .15), (math.cos(b) * 3.2, math.sin(b) * 3.0, .06), (math.cos(b) * 3.9, math.sin(b) * 3.7, -.02)], .07, FLESH[0], r_end=.015, res=2, segs=7)
    # spurs of bone: thick at the floor, curling in over the heart
    for k in range(6):
        a = k * math.tau / 6 + .3
        x, y = math.cos(a), math.sin(a)
        tube(M, [(x * 2.5, y * 2.3, -.05), (x * 2.55, y * 2.35, 1.0), (x * 2.2, y * 2.0, 2.1), (x * 1.6, y * 1.45, 2.8)], .17, "#e9dcc2", r_end=.03, res=4, segs=10)
        ring(M, (x * 2.52, y * 2.32, .3), .2, .05, FLESH[1], n=18)
    return M


def cave_node(col):
    M = Model()
    rng = random.Random(12)
    # a fleshy stalk rising from roots to a cradle of petals that holds a glowing orb
    for i in range(5):
        a = i * math.tau / 5 + .4
        tube(M, [(math.cos(a) * .55, math.sin(a) * .55, .02), (math.cos(a) * .25, math.sin(a) * .25, .18), (0, 0, .4)], .055, rng.choice(FLESH), r_end=.03, segs=7)
    tube(M, [(0, 0, 0), (.06, .03, .35), (-.04, 0, .7), (0, 0, .95)], .15, FLESH[1], r_end=.08, segs=12)
    vein_wrap(M, rng, .16, .1, .9, 1.2, .025, "#4a1426", taper=.4)
    for i in range(6):
        a = i * math.tau / 6
        tube(M, [(0, 0, .95), (math.cos(a) * .22, math.sin(a) * .22, 1.02), (math.cos(a) * .34, math.sin(a) * .34, 1.22), (math.cos(a) * .3, math.sin(a) * .3, 1.38)],
             .05, FLESH[2], r_end=.015, res=3, segs=7)
    ell(M, (0, 0, 1.18), (.26, .26, .26), col, segs=22, rings=16, glow=True)
    ell(M, (-.08, -.12, 1.3), (.07, .05, .05), "#ffffff", segs=10, rings=6, glow=True)
    return M


def cave_glyph():
    M = Model(subtle=.04)
    rng = random.Random(31)
    # a standing slab of banded rock, carved with a ring of grooves round three sockets (the game lights them in
    # order), flesh overgrowing its corners and dripping down its face
    rbox(M, (0, 0, .85), (2.4, .4, 1.7), ROCK2, b=.22, segs=3, cuts=6, colorfn=rock_col(2))
    rbox(M, (0, .02, .12), (2.7, .55, .24), ROCK3, b=.1, segs=2)
    for x in (-.7, 0, .7):
        vring(M, (x, .22, 1.0), .22, .045, "#6f5a58", n=24, glow=False)
        cyl(M, (x, .18, 1.0), (x, .23, 1.0), .17, ROCK3, segs=22)
        for k in range(6):
            a = k * math.tau / 6
            rbox(M, (x + math.cos(a) * .3, .21, 1.0 + math.sin(a) * .3), (.05, .03, .05), "#8a7470", b=.01)
    tube(M, [(-.95, .21, .6), (-.35, .22, .55), (.35, .22, .55), (.95, .21, .6)], .03, "#6f5a58", res=2, segs=6)
    blobs(M, [('ELLIPSOID', (-.95, .15, 1.5), .5, (1, .5, 1)), ('ELLIPSOID', (1.0, .18, .4), .5, (1, .5, .8)), ('BALL', (-.6, .2, 1.75), .25)], FLESH[1], res=.045, colorfn=veined_flesh())
    for i in range(5):
        x = rng.uniform(-1, 1)
        top = rng.uniform(1.3, 1.65)
        tube(M, [(x, .26, top), (x + rng.uniform(-.03, .03), .27, top - rng.uniform(.25, .55))], .025, FLESH[2], r_end=.04, res=2, segs=6)
    return M


def cave_valve():
    M = Model()
    rng = random.Random(14)
    # an old steam valve the cave has swallowed: a riser pipe out of a cracked concrete plinth, flanged and bolted,
    # a pressure gauge, a hazard band, the valve body on top with its stem and gland reaching out to the wheel
    # (the wheel is its own mesh at y .36, z .86); flesh has climbed the plinth and veins wind up the pipe
    rust = lambda c, n: "#8a4a2a" if vnoise(c.x * 16 + c.z * 3, c.z * 7) > .74 else "#7c858e" if vnoise(c.y * 8, c.z * 9) > .4 else "#646c74"
    concrete = mottle(("#6a6660", "#7a766e", "#86827a", "#5a5650"), 6)
    rbox(M, (0, 0, .09), (.62, .62, .18), "#7a766e", b=.05, segs=2, cuts=3, colorfn=concrete)
    cyl(M, (0, 0, .16), (0, 0, .7), .13, "#7c858e", segs=22)
    for z in (.2, .5):
        cyl(M, (0, 0, z - .03), (0, 0, z + .03), .19, "#8f98a1", segs=24)
        for k in range(8):
            q = k * math.tau / 8
            cyl(M, (math.cos(q) * .165, math.sin(q) * .165, z - .045), (math.cos(q) * .165, math.sin(q) * .165, z + .045), .016, "#cfd4da", segs=6)
    for z in (.33, .38):
        cyl(M, (0, 0, z - .022), (0, 0, z + .022), .136, "#ff9a1a" if z < .35 else "#1a1a1a", segs=22)
    ell(M, (0, 0, .82), (.2, .2, .17), "#7c858e", segs=22, rings=12)
    rbox(M, (0, 0, .82), (.42, .1, .12), "#7c858e", b=.04, segs=2, colorfn=rust)
    cyl(M, (0, .05, .86), (0, .2, .86), .1, "#8f98a1", segs=20)
    cyl(M, (0, .2, .86), (0, .27, .86), .075, "#cfd4da", segs=6)
    cyl(M, (0, .27, .86), (0, .37, .86), .025, "#cfd4da", segs=10)
    for k in range(6):
        q = k * math.tau / 6
        cyl(M, (math.cos(q) * .085, .2, .86 + math.sin(q) * .085), (math.cos(q) * .085, .23, .86 + math.sin(q) * .085), .014, "#cfd4da", segs=6)
    cyl(M, (.13, 0, .58), (.22, 0, .58), .022, "#8f98a1", segs=8)
    cyl(M, (.22, -.03, .58), (.22, .04, .58), .085, "#2a2e34", segs=22)
    cyl(M, (.22, .04, .58), (.22, .047, .58), .07, "#f6f6f2", segs=22)
    rbox(M, (.235, .05, .6), (.04, .004, .008), "#e03a2a", b=.002, rot=(0, -40, 0))
    growth = [('ELLIPSOID', (.12, -.08, .2), .26, (1.2, 1, .55)), ('BALL', (-.18, .12, .2), .17), ('BALL', (.2, -.18, .27), .14)]
    blobs(M, growth, FLESH[1], res=.03, colorfn=veined_flesh(3))
    for i in range(3):
        a0 = rng.uniform(0, math.tau)
        pts = [(math.cos(a0 + t * 2.2) * .145, math.sin(a0 + t * 2.2) * .145, .25 + t * .42) for t in [k / 8 for k in range(9)]]
        tube(M, pts, .02, rng.choice(("#4a1426", FLESH[0])), r_end=.006, res=2, segs=6)
    for i in range(3):
        ell(M, (rng.uniform(-.25, .25), rng.uniform(-.25, .25), .32), (.045, .045, .045), "#ffcf3a", segs=9, rings=6, glow=True)
    return M


def cave_valve_wheel():
    M = Model()
    # round its own axis (y): a thick red rim with grip knobs, steel spokes and hub
    vring(M, (0, 0, 0), .32, .045, "#e03a2a", n=32, glow=False)
    for k in range(8):
        a = k * math.tau / 8 + math.tau / 16
        ell(M, (math.cos(a) * .32, 0, math.sin(a) * .32), (.055, .055, .055), "#ff5a3a", segs=10, rings=6)
    for k in range(4):
        a = k * math.pi / 4
        cyl(M, (math.cos(a) * -.32, 0, math.sin(a) * -.32), (math.cos(a) * .32, 0, math.sin(a) * .32), .025, "#c8ccd2", segs=8)
    cyl(M, (0, -.06, 0), (0, .06, 0), .08, "#c8ccd2", segs=16)
    ell(M, (0, .07, 0), (.04, .02, .04), "#ffffff", segs=10, rings=5)
    return M


def cave_vent():
    M = Model(subtle=.04)
    rng = random.Random(16)
    # a crater of scorched rock round a pool of boiling plasma, the rim cracked and glowing from inside
    # (the bubbles, embers and steam are particles in the game)
    organic_lathe(M, (0, 0, 0), [(1.15, 0), (1.05, .06), (.88, .2), (.72, .34), (.58, .38), (.5, .3), (.44, .16), (.0001, .12)], ROCK3, segs=32, wob=.2, seed=5, colorfn=rock_col(3))
    organic_lathe(M, (0, 0, 0), [(.47, .14), (.3, .155), (.0001, .16)], "#ffb02a", segs=28, wob=.05, seed=2, glow=True)
    organic_lathe(M, (0, 0, 0), [(.3, .162), (.0001, .17)], "#fff0a0", segs=24, wob=.12, seed=8, glow=True)
    for i in range(8):
        a = i * math.tau / 8 + rng.uniform(-.2, .2)
        pts = [(math.cos(a) * .56, math.sin(a) * .56, .37)]
        for k in range(3):
            b = a + rng.uniform(-.3, .3)
            r = .72 + k * .2
            pts.append((math.cos(b) * r, math.sin(b) * r, max(.03, .33 - k * .12)))
        tube(M, pts, .022, "#ff8a1a", r_end=.006, res=2, segs=5)
    for i in range(10):
        a = rng.uniform(0, math.tau)
        rr = rng.uniform(.62, .95)
        ell(M, (math.cos(a) * rr, math.sin(a) * rr, .3 - (rr - .6) * .5), (rng.uniform(.07, .13), rng.uniform(.06, .1), .06), rng.choice((ROCK, ROCK2, ROCK3)), segs=8, rings=5)
    return M


def cave_gate():
    M = Model()
    rng = random.Random(44)
    # a sinew gate strung across the passage (4 tiles wide): two swollen posts ringed with folds, a veined membrane
    # stretched taut between them and bulging, and sinew cords laced across it in a net, knotted where they cross
    for x in (-1.95, 1.95):
        organic_lathe(M, (x, 0, 0), [(.42, 0), (.4, .1), (.33, .3), (.36, .5), (.28, .75), (.32, .95), (.26, 1.2), (.3, 1.42), (.24, 1.62), (.14, 1.8), (.0001, 1.88)],
                      FLESH[0], segs=26, wob=.12, seed=x, colorfn=flesh_col(1.4))
        for z in (.42, .88, 1.36):
            ring(M, (x, 0, z), .31, .045, FLESH[3], n=22)
        for i in range(3):
            a = rng.uniform(0, math.tau)
            ell(M, (x + math.cos(a) * .3, math.sin(a) * .3, rng.uniform(.3, 1.5)), (.07, .07, .07), "#ffe36a", segs=9, rings=6, glow=True)
    def membrane(u, v):
        x = -1.75 + 3.5 * u
        z = .05 + 1.62 * v
        bulge = math.sin(math.pi * u) * math.sin(math.pi * v)
        return (x, .16 * bulge + .015 * math.sin(u * 23 + v * 7), z)
    sheet(M, membrane, 64, 30, FLESH[2], colorfn=veined_flesh(1.6))
    surf = lambda x, z: membrane((x + 1.75) / 3.5, (z - .05) / 1.62)
    # sinew cords laced across it in a diamond net, sitting on the bulge
    for slope in (.62, -.62):
        for o in range(-5, 6):
            run = []
            for j in range(41):
                x = -1.75 + 3.5 * j / 40
                z = .86 + slope * x + o * .32
                if .08 < z < 1.64:
                    run.append(x)
            if len(run) < 4:
                continue
            pts = [surf(x, .86 + slope * x + o * .32) for x in run[::3] + ([run[-1]] if (len(run) - 1) % 3 else [])]
            pts = [(px, py + .035, pz) for px, py, pz in pts]
            tube(M, pts, .03, rng.choice((FLESH[0], "#4a1426", FLESH[0])), res=2, segs=6)
    # knots where cords cross, and a few glowing pustules in the membrane
    for i in range(14):
        u, v = rng.uniform(.12, .88), rng.uniform(.12, .88)
        px, py, pz = membrane(u, v)
        ell(M, (px, py + .04, pz), (.05, .04, .05), FLESH[3], segs=9, rings=6)
    for i in range(6):
        u, v = rng.uniform(.15, .85), rng.uniform(.15, .85)
        px, py, pz = membrane(u, v)
        ell(M, (px, py + .03, pz), (.06, .04, .06), "#ffe36a", segs=9, rings=6, glow=True)
    return M


def cave_shaft():
    M = Model(subtle=.04)
    # the way out from the bottom: a lip of rock round a pool of daylight, roots and vines hanging down the
    # shaft, a knotted root rope to climb, and moss where the light falls
    rng = random.Random(9)
    lathe(M, (0, 0, 0), [(1.15, 0), (1.05, .14), (.85, .18), (.72, .09), (.0001, .06)], ROCK, segs=28)
    cyl(M, (0, 0, .07), (0, 0, .1), .7, "#fff6d0", segs=28, glow=True)   # the daylight pool; the shaft itself is a soft beam drawn in the game
    for i in range(10):
        a = rng.uniform(0, math.tau)
        r = rng.uniform(.75, .95)
        ell(M, (math.cos(a) * r, math.sin(a) * r, .14), (.12, .1, .05), rng.choice(("#5a8a3a", "#7ab04a")), segs=8, rings=5)
    for k in range(2):
        x = (-.18, .2)[k]
        pts = [(x + rng.uniform(-.05, .05), .2, z) for z in (2.0, 1.5, 1.0, .5, .05)]
        tube(M, pts, .05, "#7a5a32", res=2, segs=7)
        for z in (1.6, 1.1, .6):
            ell(M, (x, .2, z), (.085, .085, .07), "#5a3a1a", segs=8, rings=5)
    for j in range(10):
        a = j * math.tau / 10
        tube(M, [(math.cos(a) * 1.0, math.sin(a) * 1.0, .1), (math.cos(a) * .88, math.sin(a) * .88, .7), (math.cos(a) * .8, math.sin(a) * .8, 1.6)], .06, rng.choice(FLESH + ("#5a7a3a",)), r_end=.02, segs=6)
    return M


def cave_flight():
    M = Model(subtle=.05)
    # the cave's way down: rough rock steps, each a little off true, flesh roots creeping down both sides
    # (same footprint and climb as the lab flight: 3 wide, 7 long, 1.8 up towards -y)
    n, H, L = 14, 1.8, 7.0
    rng = random.Random(21)
    for i in range(n):
        y0 = L / 2 - i * L / n
        z = (i + 1) * H / n
        rbox(M, (rng.uniform(-.04, .04), y0 - L / n / 2, z / 2), (2.9, L / n + .04, z), rng.choice((ROCK, ROCK2, ROCK3)), b=.05, segs=2, rot=(0, 0, rng.uniform(-1.5, 1.5)))
    for x in (-1.42, 1.42):
        pts = [(x, L / 2 - t * L, .2 + t * H + rng.uniform(-.05, .08)) for t in (0, .25, .5, .75, 1.0)]
        tube(M, pts, .1, rng.choice(FLESH), res=3, segs=8)
        for k in range(4):
            t = .1 + k * .25
            tube(M, [(x, L / 2 - t * L, .15 + t * H), (x * .8, L / 2 - t * L - .2, .1 + t * H + .05)], .05, rng.choice(FLESH), r_end=.015, segs=6)
    return M


def six_shooter():
    M = Model()
    # the frontier six-gun: a long nickel barrel with an ejector rod under it, a fluted cylinder, a hammer with a
    # wide spur, and a curved ivory grip; barrel down -z like the revolver
    nickel, dark, ivory = "#c9d1d8", "#5a6068", "#f1e7cf"
    cyl(M, (0, 0, -.02), (0, 0, -.62), .026, nickel, segs=16)
    cyl(M, (0, -.042, -.05), (0, -.042, -.42), .011, dark, segs=8)
    cyl(M, (0, -.042, -.42), (0, -.042, -.44), .018, nickel, segs=10)
    rbox(M, (0, .028, -.32), (.016, .014, .58), nickel, b=.006)
    rbox(M, (0, .04, -.6), (.01, .022, .02), dark, b=.004)
    rbox(M, (0, 0, .04), (.06, .12, .2), nickel, b=.025, segs=3)
    cyl(M, (0, 0, -.12), (0, 0, .03), .062, nickel, segs=6)
    for k in range(6):
        a = k * math.tau / 6
        cyl(M, (math.cos(a) * .043, math.sin(a) * .043, -.125), (math.cos(a) * .043, math.sin(a) * .043, .035), .013, dark, segs=8)
        rbox(M, (math.cos(a + .52) * .062, math.sin(a + .52) * .062, -.045), (.008, .008, .1), dark, b=.003)
    rbox(M, (0, -.035, .22), (.05, .1, .2), ivory, b=.03, segs=3, rot=(-32, 0, 0))
    rbox(M, (0, -.085, .31), (.055, .06, .07), nickel, b=.025, segs=2, rot=(-32, 0, 0))
    tube(M, [(0, -.07, .02), (0, -.115, .06), (0, -.085, .115)], .008, nickel, res=2, segs=6)
    rbox(M, (0, .07, .13), (.018, .04, .05), dark, b=.008, rot=(35, 0, 0))
    rbox(M, (0, .095, .16), (.03, .012, .04), dark, b=.005, rot=(35, 0, 0))
    for z in (.16, .26):
        cyl(M, (-.03, -.04, z), (.03, -.04, z), .008, nickel, segs=8)
    return M


def revolver(gold):
    M = Model()
    # a six-shooter, barrel down -z (the hand rig's long axis): long barrel, fluted cylinder, curved grip
    steel, dark, grip = ("#f2c14a", "#c8902a", "#f6efe0") if gold else ("#8a9098", "#4a4f56", "#7a4a24")
    cyl(M, (0, 0, -.02), (0, 0, -.5), .028, steel, segs=14)
    rbox(M, (0, .03, -.27), (.03, .02, .44), dark, b=.008)
    rbox(M, (0, 0, .03), (.06, .13, .22), steel, b=.025, segs=3)
    cyl(M, (0, 0, -.1), (0, 0, .03), .06, steel, segs=6)
    for k in range(6):
        a = k * math.tau / 6
        cyl(M, (math.cos(a) * .042, math.sin(a) * .042, -.105), (math.cos(a) * .042, math.sin(a) * .042, .035), .013, dark, segs=8)
    rbox(M, (0, -.03, .2), (.055, .1, .22), grip, b=.03, segs=3, rot=(-28, 0, 0))
    rbox(M, (0, -.075, .3), (.06, .07, .07), steel, b=.025, segs=2, rot=(-28, 0, 0))
    tube(M, [(0, -.07, .02), (0, -.11, .06), (0, -.08, .11)], .008, steel, res=2, segs=6)
    rbox(M, (0, .065, .14), (.018, .04, .05), dark, b=.008, rot=(30, 0, 0))
    rbox(M, (0, .04, -.49), (.012, .02, .02), dark, b=.004)
    if gold:
        for z in (-.2, -.35):
            ring(M, (0, 0, z), .031, .006, "#fff4c0", n=16)
    return M


# ================================================================ Ashby: a barricaded highway town
# Every model is centred on its footprint (tiles), front towards +y (south, the camera), standing on z 0.
def _rng(k): return random.Random(k)
def town_car(paint, k):
    """A dusty sedan, left where it died: one flat tyre, a smashed side window, rust round the arches."""
    M = Model(); r = _rng(k); L, Wd = 3.5, 1.5
    def body(c, n):
        if vnoise(c.x * 6 + k, c.y * 5) > .78 and c.z < .7: return "#7a4a2a"          # rust
        if n.z > .6 and vnoise(c.x * 3 + 2, c.y * 3 + k) > .6: return _shade(paint, .82)   # dust on top
        return paint
    rbox(M, (0, 0, .5), (Wd, L, .46), paint, b=.16, segs=3, cuts=4, colorfn=body)
    rbox(M, (0, -.15, .9), (Wd * .86, 1.7, .5), paint, b=.16, segs=3, cuts=3, colorfn=body)
    glass = "#4a6a7e"
    for sy, w in ((1, 1), (-1, 1)):
        rbox(M, (0, -.15 + sy * .86, .92), (Wd * .78, .05, .36), glass, b=.02, rot=(sy * -28, 0, 0))
    for sx in (-1, 1):
        rbox(M, (sx * Wd * .43, -.15, .93), (.04, 1.4, .3), glass if sx > 0 else "#1a1e22", b=.015)   # the left one smashed
        for sy in (-1, 1):
            flat = sx < 0 and sy > 0
            z = .26 if flat else .32
            cyl(M, (sx * .62, sy * 1.12, z), (sx * .8, sy * 1.12, z), .3 if not flat else .3, "#1a1a1c", 20, bev=.06)
            cyl(M, (sx * .79, sy * 1.12, z), (sx * .81, sy * 1.12, z), .16, "#8a8a86", 14, bev=.01)
            if flat: rbox(M, (sx * .72, sy * 1.12, .05), (.22, .5, .08), "#1a1a1c", b=.03)
        rbox(M, (sx * .52, L / 2 + .02, .58), (.28, .05, .14), "#f4ecc0", b=.03)         # headlights
        rbox(M, (sx * .55, -L / 2 - .02, .6), (.26, .05, .12), "#c8282a", b=.03)        # tail lights
    for sy in (-1, 1):
        rbox(M, (0, sy * (L / 2 + .05), .38), (Wd * .96, .12, .14), "#b8bcc0", b=.05)   # bumpers
    rbox(M, (0, L / 2 + .03, .52), (.6, .03, .14), "#2a2a2c", b=.02)                     # grille
    return M

def town_sandbags():
    M = Model(); r = _rng(5); cols = ["#b8a878", "#a89a6c", "#c4b484", "#9c8e62"]
    for row, (n, z, w) in enumerate(((5, .12, 1.9), (4, .34, 1.6), (3, .55, 1.25))):
        for i in range(n):
            x = -w / 2 + (i + .5) * w / n
            rbox(M, (x + r.uniform(-.03, .03), r.uniform(-.04, .04), z), (w / n * .98, .55, .24), cols[r.randrange(4)], b=.11, segs=3, rot=(0, r.uniform(-4, 4), r.uniform(-6, 6)))
    return M

def town_barrier():
    M = Model()
    prof = [(-.36, 0), (.36, 0), (.36, .12), (.14, .3), (.11, .78), (-.11, .78), (-.14, .3), (-.36, .12)]
    def conc(c, n):
        if .5 < c.z < .66 and int((c.x + 2) * 4) % 2: return "#e8a020"
        if .5 < c.z < .66: return "#f4f4f0"
        return "#b4b0a8" if vnoise(c.x * 8, c.z * 8) > .4 else "#a8a49c"
    bm_pts = [(y, z) for y, z in prof]
    # extrude the profile along x
    bm = bmesh.new()
    a = [bm.verts.new((-.95, y, z)) for y, z in bm_pts]; b = [bm.verts.new((.95, y, z)) for y, z in bm_pts]
    bm.faces.new(a); bm.faces.new(list(reversed(b)))
    for i in range(len(a)):
        j = (i + 1) % len(a); bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.x - e.verts[1].co.x) > 1], cuts=8)
    M.add_bm(bm, "#b4b0a8", smooth=False, colorfn=conc)
    return M

def town_tyres():
    M = Model(); r = _rng(3)
    for i in range(4):
        lathe(M, (r.uniform(-.04, .04), r.uniform(-.04, .04), i * .17), [(.16, 0), (.3, 0), (.34, .03), (.35, .085), (.34, .14), (.3, .17), (.16, .17), (.16, 0)], "#222224", 24)
    return M

def town_barricade(v):
    """One tile of the survivors' wall: posts and boards, sandbags at its foot; or sheet metal and a tyre; or pallets and crates."""
    M = Model(); r = _rng(40 + v)
    wood = ["#9a7048", "#8a5e38", "#a87c50", "#7a5230", "#b08a5c"]
    for x in (-.45, .45):
        rbox(M, (x, 0, .7), (.12, .12, 1.4), "#6a4a2a", b=.03, rot=(r.uniform(-4, 4), r.uniform(-4, 4), 0))
    if v == 0:
        for i in range(6):
            rbox(M, (r.uniform(-.04, .04), .08, .25 + i * .2), (1.15, .05, .17), r.choice(wood), b=.02, rot=(0, r.uniform(-7, 7), 0))
        rbox(M, (0, .12, .75), (1.3, .05, .14), r.choice(wood), b=.02, rot=(0, 38, 0))
        for i in range(3):
            rbox(M, (-.3 + i * .3, .3, .12), (.32, .3, .22), "#b8a878", b=.1, segs=3)
    elif v == 1:
        def corr(c, n): return "#8a8e90" if int((c.x + 1) * 14) % 2 else "#a4a8aa" if vnoise(c.x * 5, c.z * 5) < .7 else "#8a5a3a"
        rbox(M, (0, .08, .62), (1.1, .04, 1.2), "#9a9ea0", b=.01, cuts=8, colorfn=corr, rot=(0, r.uniform(-3, 3), 0))
        lathe(M, (.1, .32, 0), [(.14, 0), (.28, 0), (.31, .03), (.32, .08), (.31, .13), (.28, .16), (.14, .16), (.14, 0)], "#222224", 20)
        rbox(M, (-.3, .3, .14), (.36, .3, .26), "#b8a878", b=.11, segs=3)
    else:
        for i, z in enumerate((.08, .22, .36)):
            rbox(M, (0, .05, z), (1.1, .9, .05), "#b89868", b=.01)
            for x in (-.45, 0, .45):
                rbox(M, (x, .05, z - .05), (.1, .9, .08), "#9a7a4a", b=.01)
        rbox(M, (-.2, .05, .7), (.55, .55, .55), "#a87a48", b=.03)
        rbox(M, (.28, .1, .58), (.4, .4, .38), "#8a6438", b=.03, rot=(0, 0, 12))
    for i in range(2):   # a strand of barbed wire along the top
        tube(M, [(-.55, .1, 1.3 + i * .05), (-.2, .14, 1.36), (.2, .06, 1.32), (.55, .1, 1.3 + i * .05)], .008, "#5a5a5c", res=2, segs=4, bev_res=1)
    return M

def town_lamp():
    M = Model()
    lathe(M, (0, 0, 0), [(.12, 0), (.12, .08), (.08, .14), (.05, .2), (.045, 2.2), (.0001, 2.2)], "#2e3a36", 14)
    tube(M, [(0, 0, 2.1), (0, .12, 2.3), (0, .4, 2.32), (0, .5, 2.26)], .03, "#2e3a36", res=3, segs=8)
    lathe(M, (0, .52, 2.06), [(.0001, 0), (.1, .02), (.13, .1), (.16, .18), (.06, .22), (.0001, .23)], "#2e3a36", 16)
    ell(M, (0, .52, 2.1), (.09, .09, .06), "#fff2b0", 14, 8, glow=True)
    return M

def town_bench():
    M = Model()
    for x in (-.85, .85):
        rbox(M, (x, 0, .22), (.06, .5, .44), "#2e3a36", b=.02)
        rbox(M, (x, -.22, .62), (.06, .06, .5), "#2e3a36", b=.02)
    for i, y in enumerate((-.14, -.02, .1, .22)):
        rbox(M, (0, y, .44), (1.86, .1, .04), "#b8783a" if i % 2 else "#a86a30", b=.015)
    for i, z in enumerate((.6, .74)):
        rbox(M, (0, -.24, z), (1.86, .03, .1), "#b8783a" if i % 2 else "#a86a30", b=.012)
    return M

def town_hydrant():
    M = Model()
    lathe(M, (0, 0, 0), [(.16, 0), (.16, .05), (.12, .07), (.11, .5), (.13, .52), (.13, .56), (.1, .6), (.07, .7), (.0001, .72)], "#d8302a", 18)
    for sx in (-1, 1):
        cyl(M, (sx * .1, 0, .4), (sx * .19, 0, .4), .05, "#d8302a", 12)
    cyl(M, (0, .1, .36), (0, .2, .36), .07, "#e8c040", 12)
    return M

def town_mailbox():
    M = Model()
    for x in (-.17, .17):
        rbox(M, (x, 0, .12), (.06, .3, .24), "#1e3a7a", b=.02)
    rbox(M, (0, 0, .62), (.46, .4, .76), "#2a4a9a", b=.06)
    cyl(M, (0, -.2, .99), (0, .2, .99), .23, "#2a4a9a", 20)
    rbox(M, (0, .21, .9), (.3, .02, .06), "#c8d0d8", b=.01)
    return M

def town_trash():
    M = Model()
    lathe(M, (0, 0, 0), [(.0001, 0), (.2, 0), (.23, .7), (.25, .72), (.25, .76), (.0001, .76)], "#2f6a3e", 18)
    ell(M, (.08, .32, .04), (.12, .08, .04), "#c8c0a8", 10, 6)
    ell(M, (-.18, .3, .03), (.08, .06, .03), "#8a7a5a", 10, 6)
    return M

def town_welcome():
    """The town sign on two posts (the web build paints the words on its face)."""
    M = Model()
    for x in (-1.2, 1.2):
        rbox(M, (x, 0, .75), (.14, .14, 1.5), "#7a5230", b=.03)
    rbox(M, (0, 0, 1.08), (2.92, .08, 1.02), "#f4ecd8", b=.04)
    rbox(M, (0, .05, 1.08), (2.7, .04, .86), "#2a6a3a", b=.015)
    for x in (-.9, .9):
        shrub(M, x, .2, .5)
    return M

def town_pump():
    M = Model()
    rbox(M, (0, 0, .04), (.7, .5, .08), "#b4b0a8", b=.02)
    rbox(M, (0, 0, .7), (.5, .36, 1.2), "#f4f4f0", b=.05)
    rbox(M, (0, 0, 1.36), (.54, .4, .14), "#d8302a", b=.04)
    rbox(M, (0, .185, .95), (.3, .02, .2), "#1a3a2a", b=.01)
    rbox(M, (0, .19, .95), (.24, .01, .1), "#8af0a0", b=.005, glow=True)
    tube(M, [(.25, 0, .9), (.4, .05, .6), (.38, .1, .3), (.3, .14, .5)], .022, "#1a1a1c", res=3, segs=6)
    rbox(M, (.28, .14, .55), (.06, .12, .16), "#2a2a2c", b=.02)
    return M

def town_canopy():
    """The gas station canopy over the pumps, centred on the forecourt (6 x 7 tiles)."""
    M = Model()
    for x in (-2.2, 2.2):
        for y in (-2.6, 2.6):
            rbox(M, (x, y, 1.1), (.22, .22, 2.2), "#e8e4dc", b=.04)
    rbox(M, (0, 0, 2.32), (5.4, 6.6, .3), "#f4f4f0", b=.06)
    rbox(M, (0, 0, 2.32), (5.46, 6.66, .12), "#d8302a", b=.03)
    for x in (-1.2, 1.2):
        for y in (-1.8, 0, 1.8):
            rbox(M, (x, y, 2.16), (.8, .3, .02), "#fff8d8", b=.01, glow=True)
    return M

def town_pew():
    M = Model(); wood, dark = "#8a5a32", "#6a4224"
    rbox(M, (0, 0, .42), (2.6, .42, .07), wood, b=.02)
    rbox(M, (0, -.2, .75), (2.6, .07, .6), wood, b=.02, rot=(-8, 0, 0))
    for x in (-1.3, 1.3):
        prism(M, [(-.25, 0), (.25, 0), (.25, .45), (.05, .9), (-.25, 1.0)], x - .05, x + .05, dark) if False else None
        rbox(M, (x, -.02, .46), (.08, .5, .92), dark, b=.03)
        ell(M, (x, -.02, .94), (.06, .14, .06), dark, 10, 6)
    rbox(M, (0, .16, .12), (2.5, .08, .06), dark, b=.02)
    return M

def town_altar():
    M = Model()
    rbox(M, (0, 0, .5), (1.8, .8, 1.0), "#e8dcc4", b=.04)
    rbox(M, (0, 0, 1.0), (1.92, .9, .05), "#ffffff", b=.02)
    rbox(M, (0, .43, .8), (1.0, .02, .38), "#c8303a", b=.01)                      # the frontal
    for x in (-.7, .7):
        lathe(M, (x, -.1, 1.02), [(.0001, 0), (.07, 0), (.03, .05), (.02, .3), (.05, .32), (.0001, .34)], "#e6b52c", 12)
        cyl(M, (x, -.1, 1.36), (x, -.1, 1.52), .025, "#fffaf0", 10)
        ell(M, (x, -.1, 1.56), (.02, .02, .035), "#ffd060", 8, 6, glow=True)
    rbox(M, (0, -.32, 1.55), (.08, .06, 1.1), "#e6b52c", b=.02)                    # a standing cross behind
    rbox(M, (0, -.32, 1.75), (.5, .06, .08), "#e6b52c", b=.02)
    return M

def town_shelf():
    """Shop shelving, picked over: tins, boxes and bottles, some knocked down."""
    M = Model(); r = _rng(11); cols = ["#d8302a", "#2a6ab0", "#f2c94c", "#3a9a4a", "#f4f0e4", "#e87a2a", "#8a4ab0"]
    rbox(M, (0, 0, .85), (2.7, .06, 1.7), "#c8ccd0", b=.02)
    for x in (-1.35, 1.35):
        rbox(M, (x, 0, .85), (.06, .6, 1.7), "#a8acb0", b=.02)
    for z in (.1, .55, 1.0, 1.45):
        rbox(M, (0, 0, z), (2.7, .6, .04), "#d8dce0", b=.01)
        for side in (-1, 1):
            x = -1.25
            while x < 1.2:
                if r.random() < .62:
                    w = r.uniform(.08, .2); h = r.uniform(.12, .3); col = r.choice(cols)
                    if r.random() < .5: cyl(M, (x + w / 2, side * .16, z + .02), (x + w / 2, side * .16, z + .02 + h), w / 2, col, 10)
                    else: rbox(M, (x + w / 2, side * .16, z + .02 + h / 2), (w, .2, h), col, b=.015)
                x += r.uniform(.1, .26)
    for i in range(5):
        rbox(M, (r.uniform(-1.2, 1.2), r.choice((-.5, .5)), .06), (.18, .12, .12), r.choice(cols), b=.02, rot=(0, 90, r.uniform(0, 90)))
    return M

def town_counter(n):
    M = Model(); L = n * .95
    rbox(M, (0, 0, .46), (L, .7, .92), "#8a5a32", b=.03, cuts=8, colorfn=grain("#8a5a32", "#6a4224", "#9a6a3e"))
    rbox(M, (0, 0, .94), (L + .08, .78, .06), "#e8e4dc", b=.02)
    rbox(M, (L / 2 - .3, -.1, 1.07), (.34, .28, .2), "#3a3e42", b=.03)            # the till
    rbox(M, (L / 2 - .3, -.02, 1.22), (.26, .04, .14), "#8ad0a0", b=.01, rot=(-25, 0, 0))
    return M

def town_booth():
    M = Model(); red, chrome = "#c8303a", "#c8ccd0"
    for y in (-.32, .32):
        rbox(M, (0, y, .3), (1.7, .3, .18), red, b=.07)
        rbox(M, (0, y + (y > 0 and .16 or -.16), .62), (1.7, .12, .6), red, b=.06)
    rbox(M, (0, 0, .7), (1.5, .4, .05), "#f4f0e4", b=.02)
    cyl(M, (0, 0, 0), (0, 0, .68), .05, chrome, 10)
    ell(M, (.3, 0, .76), (.08, .08, .03), "#ffffff", 10, 6); ell(M, (-.25, .05, .75), (.04, .04, .06), "#d8302a", 8, 6)
    return M

def town_sofa():
    M = Model(); c = "#6a7a9a"
    rbox(M, (0, .05, .28), (1.8, .8, .32), c, b=.12, segs=3)
    rbox(M, (0, -.32, .6), (1.8, .22, .55), c, b=.1, segs=3)
    for x in (-.88, .88):
        rbox(M, (x, .02, .48), (.2, .84, .4), c, b=.09, segs=3)
    for x in (-.42, .42):
        rbox(M, (x, .08, .48), (.78, .62, .12), _shade(c, 1.1), b=.05, segs=3)
    return M

def town_bed():
    M = Model()
    rbox(M, (0, 0, .25), (.95, 1.95, .3), "#8a5a32", b=.04)
    rbox(M, (0, .05, .46), (.9, 1.8, .16), "#f4f0e8", b=.06)
    rbox(M, (0, .35, .55), (.92, 1.2, .06), "#5a8ac8", b=.03)
    rbox(M, (0, -.7, .58), (.6, .3, .12), "#ffffff", b=.05, segs=3)
    rbox(M, (0, -.98, .55), (.95, .08, .7), "#6a4224", b=.03)
    return M

def town_table():
    M = Model()
    rbox(M, (0, 0, .72), (1.8, .9, .06), "#a87444", b=.02)
    for x in (-.8, .8):
        for y in (-.36, .36):
            rbox(M, (x, y, .36), (.07, .07, .7), "#7a4e2a", b=.02)
    ell(M, (.3, 0, .77), (.1, .1, .03), "#ffffff", 12, 6)
    return M

def town_timber_stack():
    """500 timber: bundles of sawn planks stacked on bearers, strapped, in the corner of the house (2 x 2)."""
    M = Model(); r = _rng(21)
    woods = ["#d8aa70", "#c89a60", "#e0b880", "#c48e54"]
    for y in (-.6, 0, .6):
        rbox(M, (0, y, .05), (1.9, .12, .1), "#7a5230", b=.02)
    for layer in range(5):
        z = .14 + layer * .2
        for i in range(9):
            x = -.84 + i * .21
            rbox(M, (x, r.uniform(-.03, .03), z), (.19, 1.85 - layer * .05, .17), r.choice(woods), b=.02)
        if layer % 2:
            for y in (-.5, .5):
                rbox(M, (0, y, z + .1), (1.95, .05, .02), "#3a3a3a", b=.005)
    return M

def town_crate(kind):
    M = Model(); r = _rng(len(kind))
    rbox(M, (0, 0, .25), (.8, .7, .5), "#b08a5c", b=.02, cuts=8, colorfn=grain("#b08a5c", "#8a6a40", "#c09a68"))
    rbox(M, (0, 0, .47), (.7, .6, .05), "#4a3a2a", b=.01)
    for i in range(22 if kind in ("potato", "carrot", "corn") else 8):
        x, y = r.uniform(-.3, .3), r.uniform(-.24, .24)
        if kind == "potato": ell(M, (x, y, .54 + r.uniform(0, .06)), (.08, .065, .055), r.choice(("#b8885a", "#a87a4e", "#c8986a")), 10, 6)
        elif kind == "carrot":
            a = r.uniform(0, 6.28); d = Vector((math.cos(a), math.sin(a), .1)) * .22
            cyl(M, (x, y, .56), (x + d.x, y + d.y, .58), .035, "#f08a2a", 8, r2=.008)
            ell(M, (x - d.x * .2, y - d.y * .2, .58), (.04, .04, .05), "#4aa040", 8, 6)
        elif kind == "corn":
            a = r.uniform(0, 6.28); d = Vector((math.cos(a), math.sin(a), 0)) * .14
            ell(M, (x, y, .58), (abs(d.x) + .04, abs(d.y) + .04, .04), "#f2c84c", 10, 6)
            ell(M, (x - d.x, y - d.y, .58), (.06, .06, .04), "#8ab45a", 8, 6)
        elif kind == "meat":
            rbox(M, (x * .8, y * .8, .58 + i * .015), (.26, .2, .07), r.choice(("#f4e8d8", "#e8dcc8")), b=.03)
            rbox(M, (x * .8, y * .8, .62 + i * .015), (.18, .12, .02), r.choice(("#a8543a", "#8a4430")), b=.01)
        elif kind == "cloth":
            rbox(M, (0, -.2 + (i % 4) * .13, .56 + (i // 4) * .1), (.66, .12, .09), r.choice(("#e8e0cc", "#c8303a", "#3a6ab0", "#f2c94c")), b=.04, segs=3)
    return M

def town_bread_rack():
    M = Model(); r = _rng(7)
    for x in (-.4, .4):
        for y in (-.25, .25):
            cyl(M, (x, y, 0), (x, y, 1.3), .02, "#a8acb0", 8)
    for z in (.3, .7, 1.1):
        rbox(M, (0, 0, z), (.86, .56, .02), "#c8ccd0", b=.005)
        for i in range(4):
            x = -.3 + i * .2
            ell(M, (x + r.uniform(-.02, .02), r.uniform(-.1, .1), z + .08), (.08, .2, .07), r.choice(("#c88a4a", "#d89a54", "#b87a3a")), 12, 8)
    return M

def town_stew_pot():
    M = Model()
    rbox(M, (0, 0, .4), (.8, .7, .8), "#3a3e42", b=.04)
    for x in (-.18, .18):
        cyl(M, (x, 0, .8), (x, 0, .83), .14, "#1a1a1c", 14)
    lathe(M, (0, 0, .82), [(.0001, 0), (.3, 0), (.33, .05), (.34, .42), (.37, .44), (.0001, .44)], "#9aa0a6", 22)
    ell(M, (0, 0, 1.24), (.31, .31, .02), "#a8603a", 20, 6)
    for x in (-.37, .37):
        tube(M, [(x * .95, 0, 1.15), (x * 1.15, 0, 1.17), (x * 1.15, 0, 1.08)], .02, "#7a8086", res=2, segs=6)
    return M

def bowling_pin():
    """A giant bowling pin from a roadside attraction: about 3 m tall, white with red neck stripes, weathered."""
    M = Model(subtle=.04)
    prof = [(.0001, 0), (.42, 0), (.5, .1), (.62, .45), (.66, .75), (.6, 1.1), (.44, 1.45), (.28, 1.75), (.24, 1.92), (.25, 2.1), (.3, 2.3),
            (.31, 2.45), (.26, 2.62), (.15, 2.74), (.0001, 2.78)]
    def paint(c, n):
        if 1.86 < c.z < 1.97 or 2.03 < c.z < 2.14: return "#d8202a"
        if vnoise(c.x * 4 + 3, c.z * 3) > .82 or (c.z < .35 and vnoise(c.y * 6, c.z * 9) > .5): return "#b8a888"   # chips and grime
        return "#f8f6f0"
    bm = bmesh.new(); segs = 40; rings = []
    pts = []
    for r0, z0 in prof:   # resample for smooth bands
        pts.append((r0, z0))
    fine = []
    for i in range(len(pts) - 1):
        for k in range(6):
            t = k / 6
            fine.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t))
    fine.append(pts[-1])
    for r0, z0 in fine:
        rings.append([bm.verts.new((r0 * math.cos(math.tau * j / segs), r0 * math.sin(math.tau * j / segs), z0)) for j in range(segs)])
    for a, b in zip(rings, rings[1:]):
        for j in range(segs):
            bm.faces.new((a[j], a[(j + 1) % segs], b[(j + 1) % segs], b[j]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    M.add_bm(bm, "#f8f6f0", colorfn=paint)
    for i in range(6):   # weeds round the base
        a = i * 1.1
        shrub(M, math.cos(a) * .55, math.sin(a) * .55, .28)
    return M

def statue_plinth():
    M = Model()
    def stone(c, n): return "#d8d2c4" if vnoise(c.x * 7 + c.z * 3, c.y * 7) > .45 else "#cac4b6"
    rbox(M, (0, 0, .08), (.9, .9, .16), "#bcb6a8", b=.03, cuts=2, colorfn=stone)
    rbox(M, (0, 0, .4), (.66, .66, .5), "#d8d2c4", b=.03, cuts=3, colorfn=stone)
    rbox(M, (0, 0, .7), (.8, .8, .12), "#bcb6a8", b=.03)
    rbox(M, (0, .335, .42), (.36, .02, .16), "#e6b52c", b=.01)
    return M

def town_steeple():
    """The church tower above the door: a white belfry with louvres, a slate spire and a gold cross."""
    M = Model()
    rbox(M, (0, 0, 2.9), (1.5, 1.5, 1.2), "#efe6d4", b=.03)
    for sx, sy in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        c = (sx * .76, sy * .76, 3.0)
        rbox(M, c, (.5 if sy else .03, .03 if sy else .5, .6), "#3a3430", b=.01)
        for k in range(4):
            rbox(M, (c[0] + sx * .01, c[1] + sy * .01, 2.78 + k * .14), (.48 if sy else .04, .04 if sy else .48, .03), "#8a8478", b=.005)
    rbox(M, (0, 0, 3.55), (1.62, 1.62, .12), "#b89a70", b=.02)
    bm = bmesh.new()
    base = [bm.verts.new((x, y, 3.6)) for x, y in ((-.72, -.72), (.72, -.72), (.72, .72), (-.72, .72))]
    tip = bm.verts.new((0, 0, 5.3))
    for i in range(4):
        bm.faces.new((base[i], base[(i + 1) % 4], tip))
    bm.faces.new(list(reversed(base)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    M.add_bm(bm, "#4a5560", smooth=False)
    rbox(M, (0, 0, 5.55), (.06, .06, .5), "#e6b52c", b=.015)
    rbox(M, (0, 0, 5.65), (.3, .06, .06), "#e6b52c", b=.015)
    ell(M, (0, .76, 2.55), (.32, .04, .32), "#f4f0e4", 20, 8)                         # the clock face
    rbox(M, (0, .79, 2.6), (.03, .02, .22), "#2a2a2a", b=.005); rbox(M, (.06, .79, 2.55), (.14, .02, .03), "#2a2a2a", b=.005)
    return M



# ---- Camp Kessler: the overrun quarantine camp on Highway 9
OLIVE, OLIVE_D, CANVAS = "#5a6a3e", "#3e4a2a", "#7a7a58"

def camp_truck():
    """An army cargo truck: a blunt cab, a canvas tilt over the bed, big knobbly tyres, dust on everything."""
    M = Model(); Wd, L = 1.7, 3.8
    def paint(c, n):
        if n.z > .6 and vnoise(c.x * 3, c.y * 3) > .55: return "#8a8a64"
        return OLIVE if vnoise(c.x * 5 + 1, c.y * 5) > .25 else OLIVE_D
    rbox(M, (0, 0, .55), (Wd * .9, L, .16), "#2a2c26", b=.03)                                     # the chassis
    rbox(M, (0, L / 2 - .55, 1.0), (Wd, 1.0, .9), OLIVE, b=.1, segs=3, cuts=3, colorfn=paint)     # the cab
    rbox(M, (0, L / 2 - .02, .78), (Wd * .96, .12, .5), OLIVE_D, b=.05)                            # the bonnet front
    rbox(M, (0, L / 2 - .07, 1.25), (Wd * .8, .05, .34), "#4a6a7e", b=.02)                          # windscreen
    for sx in (-1, 1):
        rbox(M, (sx * Wd * .5, L / 2 - .5, 1.25), (.04, .5, .3), "#4a6a7e", b=.01)
        rbox(M, (sx * .6, L / 2 + .02, .82), (.2, .04, .14), "#f4ecc0", b=.03)
    rbox(M, (0, -.55, .78), (Wd, 2.6, .3), OLIVE_D, b=.04, cuts=3, colorfn=paint)                  # the bed
    # the canvas tilt: hoops under a cloth roof
    def tilt(c, n): return CANVAS if vnoise(c.x * 4, c.y * 4) > .3 else "#6a6a4c"
    rbox(M, (0, -.55, 1.45), (Wd * .98, 2.5, 1.05), CANVAS, b=.28, segs=4, cuts=4, colorfn=tilt)
    for sx in (-1, 1):
        for sy in (L / 2 - .9, -.2, -1.5):
            z = .42
            cyl(M, (sx * .7, sy, z), (sx * .92, sy, z), .42, "#1a1a1c", 22, bev=.08)
            cyl(M, (sx * .9, sy, z), (sx * .93, sy, z), .2, "#4a4c44", 14, bev=.02)
    rbox(M, (0, L / 2 - .45, 1.5), (.5, .3, .03), "#e8e4d4", b=.005)                               # a star on the cab roof
    return M

def camp_tent():
    """A white quarantine tent with a red cross: canvas walls, a ridged roof, the door flap tied back."""
    M = Model(); W2, L2, H = 2.8, 1.8, 1.0
    def cloth(c, n): return "#f2f0e8" if vnoise(c.x * 4, c.y * 4 + c.z * 3) > .3 else "#e0ddd0"
    rbox(M, (0, 0, H / 2), (W2, L2, H), "#f2f0e8", b=.06, cuts=4, colorfn=cloth)
    rise = .62
    for sx in (-1, 1):   # the two roof slopes, ridge running front to back
        ang = math.degrees(math.atan2(rise, W2 / 2))
        rbox(M, (sx * W2 / 4, 0, H + rise / 2), (math.hypot(W2 / 2, rise) + .12, L2 + .16, .05), "#e8e6da", b=.02, rot=(0, sx * ang, 0), cuts=3, colorfn=cloth)
    for sy in (-1, 1):   # the gable ends
        y = sy * L2 / 2
        prism(M, [(-W2 / 2, H), (W2 / 2, H), (0, H + rise)], y - .02, y + .02, "#f2f0e8")
    for sy in (-1, 1):   # red crosses on the sides
        rbox(M, (0, sy * (L2 / 2 + .02), .6), (.36, .03, .1), "#d8202a", b=.005)
        rbox(M, (0, sy * (L2 / 2 + .02), .6), (.1, .03, .36), "#d8202a", b=.005)
    rbox(M, (W2 / 2 + .02, 0, .45), (.03, .5, .9), "#2a2a26", b=.005)                                # the door, dark inside
    rbox(M, (W2 / 2 + .06, .3, .45), (.05, .16, .9), "#e0ddd0", b=.02, rot=(0, 0, 18))               # the flap tied back
    for x in (-W2 / 2 - .4, W2 / 2 + .4):
        for y in (-L2 / 2 - .3, L2 / 2 + .3):
            cyl(M, (x, y, 0), (x, y, .12), .025, "#8a7a5a", 6)
    return M

def camp_booth():
    M = Model()
    rbox(M, (0, 0, .05), (.9, .9, .1), "#8a8a84", b=.02)
    rbox(M, (0, 0, .5), (.86, .86, .8), "#e8e4d4", b=.04, cuts=2)
    for sx, sy, w, d in ((0, .44, .7, .04), (0, -.44, .7, .04), (.44, 0, .04, .7), (-.44, 0, .04, .7)):
        rbox(M, (sx, sy, 1.15), (w, d, .5), "#4a6a7e", b=.01)
    rbox(M, (0, 0, 1.45), (1.0, 1.0, .1), OLIVE, b=.03)
    rbox(M, (0, .45, .62), (.7, .03, .12), "#e8a020", b=.005)
    return M

def camp_tower():
    """A wooden watchtower: four legs, braces, a sandbagged platform under a tin roof, a searchlight."""
    M = Model(); h = 2.6; wood = "#8a6a44"
    for sx in (-1, 1):
        for sy in (-1, 1):
            cyl(M, (sx * .85, sy * .85, 0), (sx * .7, sy * .7, h + .9), .07, wood, 8)
    for z in (.8, 1.7):
        for a, b in (((-.82, -.82), (.82, .82)), ((-.82, .82), (.82, -.82))):
            cyl(M, (a[0], a[1], z), (b[0], b[1], z + .7), .035, "#7a5a38", 6)
    rbox(M, (0, 0, h), (1.8, 1.8, .1), wood, b=.02, cuts=4, colorfn=grain(wood, "#6a4a2a", "#9a7a50"))
    r = _rng(3)
    for sx, sy, w, d in ((0, .82, 1.7, .3), (0, -.82, 1.7, .3), (.82, 0, .3, 1.4), (-.82, 0, .3, 1.4)):
        rbox(M, (sx, sy, h + .25), (w, d, .4), "#b8a878", b=.1, segs=3, cuts=3, colorfn=lambda c, n: "#b8a878" if vnoise(c.x * 6, c.y * 6 + c.z * 4) > .4 else "#a89a6c")
    rbox(M, (0, 0, h + 1.0), (2.0, 2.0, .06), "#9aa0a4", b=.02, rot=(6, 0, 0))
    cyl(M, (.5, .6, h + .5), (.62, .78, h + .7), .14, "#3a3e42", 14, bev=.02)
    cyl(M, (.62, .78, h + .7), (.64, .81, h + .73), .12, "#fff4c0", 14, glow=True)
    for i in range(7):   # the ladder
        rbox(M, (-.95, 0, .3 + i * .36), (.05, .5, .04), wood, b=.01)
    for sy in (-.25, .25):
        cyl(M, (-.95, sy, 0), (-.95, sy, h), .03, wood, 6)
    return M

def camp_flood():
    M = Model()
    cyl(M, (0, 0, 0), (0, 0, 3.2), .06, "#6a6e72", 8)
    rbox(M, (0, 0, 3.2), (.9, .08, .08), "#5a5e62", b=.01)
    for sx in (-.32, .32):
        rbox(M, (sx, .05, 3.12), (.3, .18, .22), "#3a3e42", b=.03, rot=(-25, 0, 0))
        rbox(M, (sx, .15, 3.08), (.24, .02, .16), "#fff6d0", b=.01, rot=(-25, 0, 0))
    rbox(M, (0, 0, .1), (.3, .3, .2), "#8a8a84", b=.02)
    return M

def camp_drums():
    M = Model(); r = _rng(9)
    for i, (x, y) in enumerate(((-.17, -.15), (.18, -.12), (0, .18))):
        col = ("#a8302a", OLIVE, "#2a4a6a")[i]
        cyl(M, (x, y, 0), (x, y, .62), .17, col, 18, bev=.02)
        for z in (.2, .42):
            cyl(M, (x, y, z), (x, y, z + .025), .175, _shade(col, .7), 18)
        cyl(M, (x + .07, y, .62), (x + .07, y, .64), .03, "#8a8a84", 8)
    return M

def camp_crate():
    M = Model()
    rbox(M, (0, 0, .28), (.8, .7, .56), OLIVE, b=.03, cuts=3, colorfn=lambda c, n: OLIVE if vnoise(c.x * 6, c.y * 6 + c.z * 5) > .3 else OLIVE_D)
    for z in (.1, .46):
        rbox(M, (0, 0, z), (.82, .72, .05), OLIVE_D, b=.01)
    rbox(M, (0, -.36, .3), (.44, .02, .1), "#e8e4d4", b=.003)
    return M

def camp_bunk():
    M = Model(); steel = "#7a8088"
    for sx in (-.38, .38):
        for sy in (-.85, .85):
            cyl(M, (sx, sy, 0), (sx, sy, 1.55), .025, steel, 8)
    for z in (.35, 1.15):
        rbox(M, (0, 0, z), (.8, 1.75, .06), steel, b=.01)
        rbox(M, (0, 0, z + .08), (.72, 1.66, .1), "#e8e4d8", b=.04)
        rbox(M, (0, -.15, z + .15), (.74, 1.2, .05), OLIVE, b=.02)
        rbox(M, (0, .68, z + .17), (.5, .22, .08), "#f4f2ea", b=.04)
    return M

def _rifle(M, x, y, z0, lean):
    """a little tactical rifle standing on its butt"""
    rot = (lean, 0, 0)
    rbox(M, (x, y, z0 + .12), (.07, .05, .26), "#2a2e32", b=.01, rot=rot)
    rbox(M, (x, y, z0 + .42), (.08, .07, .36), "#384953", b=.015, rot=rot)
    cyl(M, (x, y, z0 + .6), (x, y + math.sin(math.radians(lean)) * -.4, z0 + 1.0), .016, "#2d353c", 8)
    rbox(M, (x, y - .05, z0 + .38), (.05, .1, .08), "#242f36", b=.01, rot=rot)

def camp_rifle_rack():
    M = Model(); wood = "#8a6a44"
    rbox(M, (0, 0, .04), (1.7, .5, .08), wood, b=.01)
    for sx in (-.8, .8):
        rbox(M, (sx, .15, .55), (.06, .06, 1.1), wood, b=.01)
    rbox(M, (0, .15, .95), (1.66, .06, .08), wood, b=.01)
    for i, x in enumerate((-.45, 0, .45)):
        _rifle(M, x, 0, .08, 8)
        rbox(M, (x, .12, .95), (.12, .04, .1), "#5a4a3a", b=.005)
    return M

def molotov():
    """a bottle of fuel with a rag stuffed in the neck (held in the hand: long axis down -y like the guns)"""
    M = Model()
    lathe(M, (0, 0, -.42), [(.0001, 0), (.085, 0), (.09, .04), (.09, .26), (.05, .34), (.03, .38), (.03, .44), (.0001, .44)], "#7a9a4a", 18)
    lathe(M, (0, 0, -.42), [(.0001, .01), (.08, .01), (.08, .17), (.0001, .17)], "#d8a030", 14)     # fuel inside
    cyl(M, (0, 0, .0), (.02, .03, .16), .03, "#e8e0cc", 8, r2=.02)                                  # the rag
    flame(M, (.025, .035, .2), .05, .14, n=5)
    return M

def camp_molotov_crate():
    M = Model(); r = _rng(4)
    rbox(M, (0, 0, .2), (.8, .6, .4), "#9a7a50", b=.02, cuts=6, colorfn=grain("#9a7a50", "#7a5a38", "#aa8a5e"))
    for i in range(6):
        x, y = -.24 + (i % 3) * .24, -.12 + (i // 3) * .24
        lathe(M, (x, y, .3), [(.0001, 0), (.07, 0), (.07, .2), (.04, .27), (.025, .32), (.0001, .32)], r.choice(("#7a9a4a", "#5a7a3a", "#8a6a3a")), 12)
        cyl(M, (x, y, .6), (x + .02, y, .7), .025, "#e8e0cc", 6, r2=.015)
    cyl(M, (.55, .1, 0), (.55, .1, .62), .17, "#a8302a", 16, bev=.02)                                 # a fuel drum beside it
    return M

def camp_crate_steel():
    M = Model(); r = _rng(5)
    rbox(M, (0, 0, .22), (.9, .7, .44), OLIVE, b=.02, cuts=3)
    rbox(M, (0, 0, .42), (.82, .62, .04), "#2a2c26", b=.01)
    for k in range(4):
        for i in range(4 - k % 2):
            rbox(M, (-.27 + i * .18 + (k % 2) * .09, 0, .48 + k * .07), (.16, .58, .065), r.choice(("#9aa4ae", "#b8c2cc", "#848e98")), b=.01)
    return M

def camp_crate_stone():
    M = Model(); r = _rng(6)
    rbox(M, (0, 0, .22), (.9, .7, .44), "#9a7a50", b=.02, cuts=6, colorfn=grain("#9a7a50", "#7a5a38", "#aa8a5e"))
    for i in range(9):
        x, y = -.25 + (i % 3) * .25, -.18 + (i // 3) * .18
        rbox(M, (x + r.uniform(-.02, .02), y, .5 + r.uniform(0, .05)), (.22, .16, .14), r.choice(("#a8a49c", "#9a968e", "#b4b0a8")), b=.03, rot=(0, 0, r.uniform(-8, 8)))
    return M

def camp_fence_post():
    """a chain fence post: a steel pole with an outward arm carrying three strands of barbed wire"""
    M = Model()
    cyl(M, (0, 0, 0), (0, 0, 2.2), .045, "#8a9096", 8)
    cyl(M, (0, 0, 2.15), (0, -.35, 2.5), .025, "#8a9096", 6)
    cyl(M, (0, 0, -.02), (0, 0, .06), .09, "#9a9890", 10)
    return M

def camp_door_locked():
    """a steel door, a chain looped through the handles and a padlock: the barracks"""
    M = Model()
    rbox(M, (0, 0, .82), (.94, .08, 1.62), "#6a7452", b=.02, cuts=2)
    for z in (.4, 1.25):
        rbox(M, (0, -.05, z), (.8, .02, .5), "#5a6446", b=.01)
    for i in range(9):
        a = i / 8
        cyl(M, (-.3 + a * .6, -.08, .95 + math.sin(a * math.pi) * -.18), (-.3 + (a + .12) * .6, -.08, .95 + math.sin((a + .12) * math.pi) * -.18), .022, "#a8acb0", 6)
    rbox(M, (0, -.1, .7), (.13, .05, .15), "#c8a030", b=.02)
    cyl(M, (0, -.1, .78), (0, -.1, .84), .04, "#a8acb0", 8)
    return M

# ================================================================ level 2 housing: the brick house
# Built course by course like the log cabin is built log by log: every brick is
# its own slab standing a little proud of a lime-mortar backing, so the joints
# read as real recesses. Bricks are gathered per colour into one mesh each.
BRICK = ["#a8452e", "#b4523a", "#9a3e2a", "#c0603f", "#8e3a28", "#b84a34", "#a65a3e", "#b0563c"]
BRICK_BURNT = "#6e2e22"
MORTAR = "#d6ccbc"
DRESSED = ["#e8e0cf", "#ddd4c2", "#efe8d8"]          # dressed stone: quoins, lintels, sills, coping
SLATE = ["#4e5866", "#5a6472", "#465060", "#626c7a", "#525c6a", "#3e4856"]
WHITE_P, GREEN_P = "#f4f2ea", "#1e6b46"               # painted joinery, the front door
BH, BL, MJ = .085, .26, .014                           # brick course height, brick length, mortar joint

class Slabs:
    """Axis-aligned boxes gathered by colour, written as one bmesh per colour (fast for thousands of bricks)."""
    def __init__(self): self.by = {}
    def add(self, c, s, col, hide=()):
        self.by.setdefault(col, []).append((c, s, hide))
    def flush(self, M):
        for col, boxes in self.by.items():
            bm = bmesh.new()
            for (c, s, hide) in boxes:
                hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
                v = [bm.verts.new((c[0] + dx * hx, c[1] + dy * hy, c[2] + dz * hz)) for dx in (-1, 1) for dy in (-1, 1) for dz in (-1, 1)]
                for k, f in enumerate(((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))):   # -x +x -y +y -z +z
                    if k not in hide: bm.faces.new([v[i] for i in f])
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            M.add_bm(bm, col, smooth=False)
        self.by = {}

def _minus(segs, a, b):
    out = []
    for (s0, s1) in segs:
        if b <= s0 or a >= s1: out.append((s0, s1)); continue
        if a > s0: out.append((s0, a))
        if b < s1: out.append((b, s1))
    return out

def brick_face(S, axis, at, out, span, z0, z1, holes=(), seed=0, proud=.012, depth=.03, bl=BL, bh=BH, cols=BRICK):
    """Bricks in running bond on one wall face.
    axis "y": a wall in the x-z plane at y = at; "x": a wall in the y-z plane at x = at.
    out: +1/-1, the side the face looks to. span(z) -> (u0, u1) the wall's extent on that course
    (a gable narrows as it rises). holes: openings [(u0, u1, z0, z1)] the courses stop at."""
    r = random.Random(seed)
    n = int((z1 - z0) / bh + .001)
    base = span(z0 + .001)[0]
    for k in range(n):
        za, zb = z0 + k * bh, z0 + (k + 1) * bh
        u0, u1 = span((za + zb) / 2)
        if u1 - u0 < .05: continue
        segs = [(u0, u1)]
        for (h0, h1, hz0, hz1) in holes:
            if za < hz1 - .01 and zb > hz0 + .01: segs = _minus(segs, h0, h1)
        off = base + (bl / 2 if k % 2 else 0)
        for (s0, s1) in segs:
            u = s0 - ((s0 - off) % bl)
            while u < s1 - 1e-6:
                a, b = max(u, s0), min(u + bl, s1)
                if b - a > .03:
                    col = BRICK_BURNT if r.random() < .05 else cols[int(r.random() * len(cols))]
                    pz = proud + r.uniform(-.003, .003)
                    cu, lu = (a + b) / 2, b - a - MJ
                    cz, lz = (za + zb) / 2, bh - MJ
                    dpos = at + out * (pz - depth / 2)
                    hide = (4, (2 if out > 0 else 3) if axis == "y" else (0 if out > 0 else 1))   # the back (in the mortar) and the underside never show
                    if axis == "y": S.add((cu, dpos, cz), (lu, depth, lz), col, hide)
                    else: S.add((dpos, cu, cz), (depth, lu, lz), col, hide)
                u += bl

def sash_window(M, S, axis, at, out, cu, z0, w, h, glass="#ffd98a", lintel=True, sill=True, bars=(1, 2), box=False):
    """A painted sash window set into a brick reveal: dark reveal, glowing glass, frame,
    meeting rail and glazing bars, a stone sill below and a lintel with a keystone above."""
    def P(u, d, z): return (u, at + out * d, z) if axis == "y" else (at + out * d, u, z)
    def Sz(su, sd, sz): return (su, sd, sz) if axis == "y" else (sd, su, sz)
    rbox(M, P(cu, 0, z0 + h / 2), Sz(w, .006, h), "#3a2a22", 0, segs=1)                       # the reveal
    rbox(M, P(cu, .006, z0 + h / 2), Sz(w - .06, .004, h - .06), glass, 0, segs=1, glow=True)  # glass
    fr = .045
    for su in (-1, 1):
        rbox(M, P(cu + su * (w / 2 - fr / 2), 0, z0 + h / 2), Sz(fr, .05, h), WHITE_P, .01, segs=1)
    for zz in (z0 + fr / 2, z0 + h - fr / 2):
        rbox(M, P(cu, 0, zz), Sz(w, .05, fr), WHITE_P, .01, segs=1)
    rbox(M, P(cu, .006, z0 + h * .5), Sz(w - .04, .055, .04), WHITE_P, .01, segs=1)                     # meeting rail
    nv, nh = bars
    for i in range(1, nv + 1):
        rbox(M, P(cu - w / 2 + w * i / (nv + 1), -.004, z0 + h / 2), Sz(.014, .03, h - .06), WHITE_P, .004, segs=1)
    for half in (0, 1):
        for j in range(1, nh):
            rbox(M, P(cu, -.004, z0 + h * half / 2 + h / 2 * j / nh), Sz(w - .06, .03, .014), WHITE_P, .004, segs=1)
    if sill:
        rbox(M, P(cu, .05, z0 - .035), Sz(w + .14, .12, .06), DRESSED[0], .015)
    if lintel:
        rbox(M, P(cu, .02, z0 + h + .05), Sz(w + .16, .05, .1), DRESSED[1], .012)
        rbox(M, P(cu, .035, z0 + h + .055), Sz(.09, .05, .13), DRESSED[2], .012)               # keystone
    if box:   # a window box of flowers
        rbox(M, P(cu, .16, z0 - .12), Sz(w + .04, .16, .12), WOOD_D, .02, colorfn=grain(WOOD_D, "#5a3a1e", "#7e5430", "x" if axis == "y" else "y"))
        rbox(M, P(cu, .16, z0 - .055), Sz(w - .02, .12, .02), "#4a2e1a", 0, segs=1)
        for i, col in enumerate(["#e04a6a", "#ffffff", "#f2c94c", "#9a6ae0", "#e04a6a", "#ffffff"]):
            uu = cu - w / 2 + .06 + i * (w - .12) / 5
            ell(M, P(uu, .16 + (.02 if i % 2 else -.02), z0 - .02), (.045, .045, .04), col, 10, 6)
            ell(M, P(uu + .03, .18, z0 - .045), (.05, .035, .025), "#3a8c44", 10, 6)
        tube(M, [P(cu - w / 2, .2, z0 - .05), P(cu - w / 2 - .02, .22, z0 - .14), P(cu - w / 2 + .03, .24, z0 - .22)], .012, "#4a9a3e", r_end=.006)

BX0, BX1, BY0, BY1 = 1.0, 4.0, .2, 3.2           # the house body: 3 x 3 tiles on a 4 x 4 plot (a side garden on the left)
GW = 3.86                                          # the front garden wall
EAVE, PITCH = 3.2, 40
BYC = (BY0 + BY1) / 2
RIDGE = EAVE + math.tan(math.radians(PITCH)) * (BY1 - BY0) / 2
PLINTH = .22

def brick_house_outside():
    M = Model(); S = Slabs(); r = random.Random(41)
    x0, x1, y0, y1 = BX0, BX1, BY0, BY1
    tn = math.tan(math.radians(PITCH))
    # ---- ground: a lawn, beds and the flagstone path
    rbox(M, (2.0, 2.0, .012), (4.0, 4.0, .024), "#6cbf55", 0, segs=1, cuts=8, colorfn=mottle(["#62b24c", "#6cbf55", "#78c860", "#66b850"], 3.0))
    zz = y1 + .45
    yy = 3.98
    while yy > zz:   # irregular flagstones up to the steps
        L = .2 + .1 * r.random()
        for half in (0, 1):
            w = .36 if r.random() < .5 else .3
            cx = 2.5 + (-.17 if half == 0 else .17) + r.uniform(-.02, .02)
            rbox(M, (cx, yy - L / 2, .035), (w, L - .03, .04), r.choice(["#b8b2a6", "#c4beb2", "#a8a296", "#cfc9bc"]), .012, segs=1)
        yy -= L
    for bx in ((x0 + .05, 2.0), (3.0, x1 - .05)):   # flower beds along the front wall
        rbox(M, ((bx[0] + bx[1]) / 2, y1 + .2, .04), (bx[1] - bx[0], .34, .06), "#5a3a22", .015)
        for k in range(5):
            u = bx[0] + .1 + k * (bx[1] - bx[0] - .2) / 4
            shrub(M, u, y1 + .2 + r.uniform(-.04, .04), .55, r.choice(["#3a8c44", "#4a9a3e", "#2f7a3a"]))
    # ---- the house body: a solid core, a stone plinth, brick on every face
    rbox(M, ((x0 + x1) / 2, (y0 + y1) / 2, EAVE / 2), (x1 - x0 - .03, y1 - y0 - .03, EAVE), "#5a3a2e", .01, segs=1)
    for (cx, cy, sx, sy) in (((x0 + x1) / 2, y1, x1 - x0 + .1, .1), ((x0 + x1) / 2, y0, x1 - x0 + .1, .1), (x0, (y0 + y1) / 2, .1, y1 - y0 + .1), (x1, (y0 + y1) / 2, .1, y1 - y0 + .1)):
        n = int(max(sx, sy) / .3)
        for k in range(n):   # dressed plinth blocks
            t = (k + .5) / n
            px = cx - sx / 2 + sx * t if sx > sy else cx
            py = cy - sy / 2 + sy * t if sy > sx else cy
            rbox(M, (px, py, PLINTH / 2), ((sx / n - .012) if sx > sy else .1, (sy / n - .012) if sy > sx else .1, PLINTH), r.choice(["#b8ae9c", "#a89e8c", "#c2b8a6", "#b0a694"]), .02, segs=1)
    rbox(M, ((x0 + x1) / 2, (y0 + y1) / 2, PLINTH + .015), (x1 - x0 + .14, y1 - y0 + .14, .03), DRESSED[0], .01, segs=1)   # plinth cap
    door = (2.05, 2.95, PLINTH, 1.9)
    gw = [(1.22, 1.78, .7, 1.5), (3.22, 3.78, .7, 1.5)]
    uw = [(1.25, 1.75, 2.25, 2.95), (2.25, 2.75, 2.25, 2.95), (3.25, 3.75, 2.25, 2.95)]
    full = lambda z: (x0, x1)
    band = (1.72, 1.82)   # a stone string course between the floors
    def courses(axis, at, out, span, holes, seed):
        brick_face(S, axis, at, out, span, PLINTH + .03, band[0], holes, seed)
        brick_face(S, axis, at, out, span, band[1], EAVE, holes, seed + 1)
    courses("y", y1, 1, full, [(h[0] - .01, h[1] + .01, h[2] - .02, h[3] + .12) for h in [door] + gw + uw], 1)
    courses("y", y0, -1, full, [(h[0] - .01, h[1] + .01, h[2] - .02, h[3] + .12) for h in gw + [uw[0], uw[2]]], 3)
    sw = [(1.55, 2.15, .7, 1.5), (1.6, 2.1, 2.25, 2.95)]
    side = lambda z: (y0, y1)
    courses("x", x0, -1, side, [(h[0] - .01, h[1] + .01, h[2] - .02, h[3] + .12) for h in sw], 5)
    courses("x", x1, 1, side, [(h[0] - .01, h[1] + .01, h[2] - .02, h[3] + .12) for h in sw], 7)
    # gables on the two sides: courses narrowing under the roof, a round window in each
    gable = lambda z: (y0 + (z - EAVE) / tn + .02, y1 - (z - EAVE) / tn - .02)
    for gx, out, sd in ((x0, -1, 9), (x1, 1, 11)):
        bm = bmesh.new()   # gable core
        a = [bm.verts.new((gx - out * .02, y, z)) for y, z in ((y0, EAVE), (y1, EAVE), (BYC, RIDGE - .05))]
        b = [bm.verts.new((gx - out * .2, y, z)) for y, z in ((y0, EAVE), (y1, EAVE), (BYC, RIDGE - .05))]
        bm.faces.new(a); bm.faces.new(list(reversed(b)))
        for i in range(3):
            j = (i + 1) % 3; bm.faces.new((a[i], b[i], b[j], a[j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); M.add_bm(bm, "#5a3a2e", smooth=False)
        brick_face(S, "x", gx, out, gable, EAVE, RIDGE - .1, [(BYC - .2, BYC + .2, EAVE + .25, EAVE + .65)], sd)
        cyl(M, (gx + out * .0, BYC, EAVE + .45), (gx + out * .05, BYC, EAVE + .45), .2, DRESSED[0], 24, bev=.01)
        cyl(M, (gx + out * .03, BYC, EAVE + .45), (gx + out * .06, BYC, EAVE + .45), .15, "#ffd98a", 24, bev=0, glow=True)
        for a2 in (0, 90):
            rbox(M, (gx + out * .065, BYC, EAVE + .45), (.02, .3 if a2 == 0 else .025, .025 if a2 == 0 else .3), WHITE_P, .004, segs=1)
    # quoins: dressed stone blocks at every corner, long and short in turn
    for (qx, qy, ox, oy) in ((x0, y1, -1, 1), (x1, y1, 1, 1), (x0, y0, -1, -1), (x1, y0, 1, -1)):
        z = PLINTH + .03; k = 0
        while z + BH * 2 < EAVE - .06:
            hgt = BH * 2
            la, lb = (.32, .18) if k % 2 == 0 else (.18, .32)
            col = DRESSED[k % 3]
            rbox(M, (qx - ox * (la / 2 - .03), qy + oy * .035, z + hgt / 2), (la, .07, hgt - .014), col, .012, segs=1)
            rbox(M, (qx + ox * .035, qy - oy * (lb / 2 - .03), z + hgt / 2), (.07, lb, hgt - .014), col, .012, segs=1)
            z += hgt; k += 1
    # string course and a dentil cornice under the eaves
    for (cx, cy, sx, sy) in (((x0 + x1) / 2, y1 + .03, x1 - x0 + .1, .08), ((x0 + x1) / 2, y0 - .03, x1 - x0 + .1, .08), (x0 - .03, (y0 + y1) / 2, .08, y1 - y0 + .1), (x1 + .03, (y0 + y1) / 2, .08, y1 - y0 + .1)):
        rbox(M, (cx, cy, (band[0] + band[1]) / 2), (sx, sy, band[1] - band[0]), DRESSED[0], .015)
    for yy, out in ((y1, 1), (y0, -1)):
        rbox(M, ((x0 + x1) / 2, yy + out * .05, EAVE - .1), (x1 - x0 + .2, .1, .07), WHITE_P, .015)
        for k in range(22):
            rbox(M, (x0 + .07 + k * (x1 - x0 - .14) / 21, yy + out * .035, EAVE - .17), (.05, .05, .05), WHITE_P, .008, segs=1)
    # windows
    for (u0, u1, z0, z1) in gw:
        sash_window(M, S, "y", y1, 1, (u0 + u1) / 2, z0, u1 - u0, z1 - z0, box=True)
    for (u0, u1, z0, z1) in uw:
        sash_window(M, S, "y", y1, 1, (u0 + u1) / 2, z0, u1 - u0, z1 - z0)
    for (u0, u1, z0, z1) in gw + [uw[0], uw[2]]:
        sash_window(M, S, "y", y0, -1, (u0 + u1) / 2, z0, u1 - u0, z1 - z0)
    for gx, out in ((x0, -1), (x1, 1)):
        for (u0, u1, z0, z1) in sw:
            sash_window(M, S, "x", gx, out, (u0 + u1) / 2, z0, u1 - u0, z1 - z0)
    # ---- the front door's surround: a fanlight, pilasters, an entablature and a pediment on columns
    rbox(M, (2.5, y1 - .005, (PLINTH + 1.64) / 2), (.92, .01, 1.64 - PLINTH), "#000000", 0, segs=1, glow=True)   # the void (behind the door)
    rbox(M, (2.5, y1 - .004, 1.77), (.92, .008, .26), "#3a2a22", 0, segs=1)
    rbox(M, (2.5, y1 + .002, 1.76), (.86, .004, .2), "#ffd98a", 0, segs=1, glow=True)                          # fanlight glass
    for k in range(7):   # sunburst bars
        a = math.radians(15 + k * 25)
        cyl(M, (2.5, y1 + .005, 1.66), (2.5 + math.cos(a) * .4, y1 + .005, 1.66 + math.sin(a) * .2), .01, WHITE_P, 6, bev=0)
    rbox(M, (2.5, y1 + .01, 1.65), (.9, .05, .04), WHITE_P, .01)
    rbox(M, (2.5, y1 + .01, 1.875), (.9, .05, .04), WHITE_P, .01)
    for sx in (-1, 1):
        rbox(M, (2.5 + sx * .5, y1 + .035, (PLINTH + 1.92) / 2), (.1, .07, 1.92 - PLINTH), WHITE_P, .015)
    rbox(M, (2.5, y1 + .04, 1.96), (1.16, .08, .1), WHITE_P, .015)
    # porch: stone steps, two turned columns, an entablature and a slate-topped pediment
    rbox(M, (2.5, y1 + .23, .05), (1.24, .46, .1), "#c8c0b0", .02, segs=2)
    rbox(M, (2.5, y1 + .14, .15), (1.12, .28, .1), "#d2cabb", .02, segs=2)
    rbox(M, (2.5, y1 + .055, .2), (1.0, .11, .05), "#bcb4a4", .01, segs=1)
    py = y1 + .38
    for cx in (1.94, 3.06):
        rbox(M, (cx, py, .13), (.16, .16, .06), DRESSED[1], .012, segs=1)
        column(M, cx, py, .16, 1.98, .045, WHITE_P, cap=WHITE_P)
    rbox(M, (2.5, (y1 + py) / 2 + .03, 2.07), (1.34, py - y1 + .14, .12), WHITE_P, .02)
    rbox(M, (2.5, (y1 + py) / 2 + .03, 2.0), (1.24, py - y1 + .06, .03), "#e6e2d8", .008, segs=1)
    peak = 2.46
    for sgn in (-1, 1):   # the pediment's raking cornices and slate covering
        ang = math.degrees(math.atan2(peak - 2.13, .7))
        rbox(M, (2.5 + sgn * .35, (y1 + py) / 2 + .05, (2.13 + peak) / 2 + .02), (.8, py - y1 + .2, .05), "#3e4856", .012, rot=(0, sgn * ang, 0))
        rbox(M, (2.5 + sgn * .35, py + .1, (2.13 + peak) / 2), (.8, .05, .06), WHITE_P, .012, rot=(0, sgn * ang, 0))
    prism(M, [(1.85, 2.13), (3.15, 2.13), (2.5, peak - .02)], py + .06, y1 + .02, WHITE_P)
    cyl(M, (2.5, py + .075, 2.27), (2.5, py + .09, 2.27), .07, "#e6b52c", 20, bev=.005)                   # a brass roundel
    # a coach lantern beside the door, a boot scraper, a house number plaque
    rbox(M, (3.3, y1 + .02, 1.25), (.08, .04, .12), "#24262a", .01)
    cyl(M, (3.3, y1 + .03, 1.25), (3.3, y1 + .14, 1.25), .012, "#24262a", 6)
    lathe(M, (3.3, y1 + .17, 1.12), [(.0001, 0), (.05, 0), (.07, .14), (.075, .16), (.0001, .16)], "#ffe7a0", 12, glow=True)
    lathe(M, (3.3, y1 + .17, 1.28), [(.09, 0), (.05, .05), (.015, .1), (.0001, .1)], "#24262a", 12)
    rbox(M, (1.75, y1 + .02, 1.25), (.16, .02, .12), "#e6b52c", .01)
    rbox(M, (1.75, y1 + .032, 1.25), (.11, .01, .07), "#1e3a5a", 0, segs=1)
    # ---- roof: a boarded deck, rows of slates (each one its own shade), a ridge and lead flashings
    run = (y1 - y0) / 2 + .32
    slope = run / math.cos(math.radians(PITCH))
    for sg in (-1, 1):
        cy = BYC + sg * (run / 2 - .02)
        cz = RIDGE - tn * (run / 2 - .02) - .06
        rbox(M, (2.5, cy, cz), (x1 - x0 + .54, slope, .08), "#3a3430", .02, rot=(-sg * PITCH, 0, 0))
        ya, za = BYC + sg * run, RIDGE - tn * run
        rows = 13
        for rr in range(rows):
            t0, t1 = rr / rows, (rr + 1.3) / rows
            yA, yB = ya + (BYC - ya) * t0, ya + (BYC - ya) * t1
            zA, zB = za + (RIDGE - za) * t0, za + (RIDGE - za) * t1
            L = math.hypot(yB - yA, zB - zA)
            off = .1 if rr % 2 else 0
            xx = x0 - .27 - off
            while xx < x1 + .27:
                wdt = .2 + .05 * r.random(); xb = min(x1 + .27, xx + wdt); xa = max(x0 - .27, xx)
                if xb - xa > .04:
                    col = SLATE[int(r.random() * len(SLATE))]
                    nrm = Vector((0, sg * math.sin(math.radians(PITCH)), math.cos(math.radians(PITCH))))
                    c = Vector(((xa + xb) / 2, (yA + yB) / 2, (zA + zB) / 2)) + nrm * (.05 + (rr % 2) * .012)
                    rbox(M, tuple(c), (xb - xa - .014, L, .024), col, 0, rot=(-sg * PITCH, 0, 0), segs=1)
                xx += wdt
        # gutters and their brackets
        gy = BYC + sg * (run - .02)
        cyl(M, (x0 - .3, gy, za - .04), (x1 + .3, gy, za - .04), .05, "#2e3238", 10, bev=.01)
    for k in range(int((x1 - x0 + .5) / .22)):   # half-round ridge tiles
        x = x0 - .25 + k * .22
        cyl(M, (x, BYC, RIDGE + .03), (x + .22, BYC, RIDGE + .03), .075, "#7a4a3a" if k % 2 else "#844f3e", 10, bev=.01)
    for gx, out in ((x0 - .27, -1), (x1 + .27, 1)):   # white bargeboards and finials on the gables
        for sg in (-1, 1):
            ln = run / math.cos(math.radians(PITCH)) + .04
            rbox(M, (gx, BYC + sg * run / 2, RIDGE - tn * run / 2 - .04), (.05, ln, .16), WHITE_P, .015, rot=(-sg * PITCH, 0, 0))
        lathe(M, (gx, BYC, RIDGE + .06), [(.04, 0), (.05, .05), (.025, .12), (.035, .16), (.0001, .22)], WHITE_P, 10)
    # downpipes with hoppers, shoes at the foot, and a water butt at the back corner
    for (dx, dy) in ((x0 + .12, y1 + .3), (x0 + .12, y0 - .3)):
        rbox(M, (dx, dy, EAVE - .32), (.12, .1, .12), "#2e3238", .02)
        cyl(M, (dx, dy, EAVE - .38), (dx, dy, .12), .03, "#2e3238", 8, bev=0)
        tube(M, [(dx, dy, .16), (dx, dy, .06), (dx, dy + (.08 if dy > 2 else -.08), .04)], .032, "#2e3238")
        for z in (.6, 1.4, 2.2):
            rbox(M, (dx, dy - (.04 if dy > 2 else -.04), z), (.08, .03, .03), "#2e3238", .006, segs=1)
    lathe(M, (x0 - .32, y0 + .08, 0), [(.0001, 0), (.2, 0), (.22, .08), (.23, .3), (.22, .5), (.2, .56), (.0001, .56)], "#4a7a3a", 18)
    for z in (.12, .44):
        lathe(M, (x0 - .32, y0 + .08, z), [(.225, 0), (.235, .015), (.225, .03)], "#2e3238", 18)
    # ---- chimneys rising from the gable apexes: brick stacks, corbelled caps, clay pots
    for cx in (x0 + .22, x1 - .22):
        zb, zt = RIDGE - .6, RIDGE + .8
        rbox(M, (cx, BYC, (zb + zt) / 2), (.42, .56, zt - zb), "#5a3a2e", .01, segs=1)
        for (axis, at, out, lo, hi) in (("y", BYC + .28, 1, cx - .21, cx + .21), ("y", BYC - .28, -1, cx - .21, cx + .21), ("x", cx + .21, 1, BYC - .28, BYC + .28), ("x", cx - .21, -1, BYC - .28, BYC + .28)):
            brick_face(S, axis, at, out, lambda z, lo=lo, hi=hi: (lo, hi), zb, zt - .12, (), int(cx * 13) + int(at * 7), proud=.01, depth=.026, bl=.21)
        rbox(M, (cx, BYC, zt - .08), (.52, .66, .08), "#9a3e2a", .012)
        rbox(M, (cx, BYC, zt), (.58, .72, .08), DRESSED[0], .015)
        for py2 in (BYC - .14, BYC + .14):
            lathe(M, (cx, py2, zt + .04), [(.08, 0), (.085, .02), (.065, .05), (.06, .2), (.075, .23), (.075, .26), (.0001, .26)], "#b8643a", 14)
            cyl(M, (cx, py2, zt + .29), (cx, py2, zt + .3), .05, "#1a1410", 12, bev=0)
        rbox(M, (cx, BYC, RIDGE - .02), (.5, .64, .05), "#6a6e72", .01, segs=1)   # lead flashing
    # ---- the garden: a low front wall with coping, gate piers with stone balls, an open iron gate,
    # clipped hedges down the sides, a log store, a bench and a lamp by the gate
    for (a, b) in ((.05, 1.84), (3.16, 3.98)):
        rbox(M, ((a + b) / 2, GW, .2), (b - a - .02, .14, .4), "#5a3a2e", 0, segs=1)
        for out in (1, -1):
            brick_face(S, "y", GW + out * .07, out, lambda z, a=a, b=b: (a, b), 0, .43, (), int(a * 17) + out, proud=.008, depth=.02)
        rbox(M, ((a + b) / 2, GW, .48), (b - a + .02, .22, .07), DRESSED[0], .02)
    for px in (1.95, 3.05):
        rbox(M, (px, GW, .32), (.24, .24, .64), "#5a3a2e", 0, segs=1)
        for (axis, at, out, lo, hi) in (("y", GW + .12, 1, px - .12, px + .12), ("y", GW - .12, -1, px - .12, px + .12), ("x", px + .12, 1, GW - .12, GW + .12), ("x", px - .12, -1, GW - .12, GW + .12)):
            brick_face(S, axis, at, out, lambda z, lo=lo, hi=hi: (lo, hi), 0, .6, (), int(px * 31) + int(at * 5), proud=.008, depth=.02, bl=.12)
        rbox(M, (px, GW, .68), (.3, .3, .08), DRESSED[0], .02)
        ell(M, (px, GW, .83), (.1, .1, .1), DRESSED[2], 16, 10)
    for sgn, px in ((1, 2.07), (-1, 2.93)):   # gate leaves swung open into the garden
        ang = math.radians(sgn * -70)
        d = Vector((math.cos(ang), math.sin(ang), 0)) * sgn
        base = Vector((px, GW, 0))
        for zrail in (.1, .5):
            cyl(M, base + Vector((0, 0, zrail)), base + d * .42 + Vector((0, 0, zrail)), .012, "#24262a", 6, bev=0)
        for k in range(6):
            p = base + d * (.03 + k * .075)
            cyl(M, p + Vector((0, 0, .06)), p + Vector((0, 0, .58 + .04 * math.sin(k / 5 * math.pi))), .009, "#24262a", 6, bev=0)
            ell(M, tuple(p + Vector((0, 0, .6 + .04 * math.sin(k / 5 * math.pi)))), (.016, .016, .025), "#24262a", 6, 4)
    for hx in (.14,):   # a hedge down the side garden
        els = []
        yy = .2
        while yy < 3.7:
            els.append(('ELLIPSOID', (hx + r.uniform(-.02, .02), yy, .3), .2, (1, 1.2, 1.5)))
            yy += .22
        blobs(M, [e + (2.0,) for e in els], "#3f8f40", res=.05, colorfn=mottle(["#357a36", "#3f8f40", "#4a9a44", "#2f7034"], 6))
    els = [('ELLIPSOID', (xx, .12, .28), .2, (1.2, 1, 1.4)) for xx in [x * .24 + .3 for x in range(3)]]
    blobs(M, [e + (2.0,) for e in els], "#3f8f40", res=.05, colorfn=mottle(["#357a36", "#3f8f40", "#4a9a44"], 6))
    # a lean-to log store against the left wall
    lx0, lx1 = .4, .95
    for (py2) in (.8, 2.2):
        cyl(M, (lx0, py2, 0), (lx0, py2, .95), .035, WOOD_D, 8)
    rbox(M, ((lx0 + lx1) / 2 + .02, 1.5, 1.02), (lx1 - lx0 + .2, 1.6, .05), "#3e4856", .01, rot=(0, -14, 0))
    for row in range(4):
        for i in range(7 - row):
            yy = .9 + i * .19 + row * .095
            cyl(M, (lx0 + .05, yy, .09 + row * .15), (lx1 - .02, yy, .09 + row * .15), .075, "#7a4c28" if (i + row) % 2 else "#8a5a32", 10)
            cyl(M, (lx0 + .04, yy, .09 + row * .15), (lx0 + .05, yy, .09 + row * .15), .066, "#d8b07a", 10, bev=0)
    # a garden bench and a potted bay tree each side of the steps
    for y in (2.6, 3.3):   # a bench in the side garden, facing across the lawn
        rbox(M, (.6, y, .14), (.26, .05, .28), "#24262a", .01)
    for i in range(3):
        rbox(M, (.52 + i * .075, 2.95, .29), (.065, .82, .03), WOOD_L, .008)
    for i in range(2):
        rbox(M, (.35, 2.95, .4 + i * .1), (.03, .82, .07), WOOD_L, .008)
    for px in (1.78, 3.22):
        lathe(M, (px, y1 + .44, 0), [(.0001, 0), (.1, 0), (.13, .22), (.14, .24), (.0001, .24)], "#b8643a", 14)
        cyl(M, (px, y1 + .44, .2), (px, y1 + .44, .55), .015, "#6a4424", 6)
        blobs(M, [('BALL', (px, y1 + .44, .7), .2), ('BALL', (px, y1 + .44, .82), .14)], "#2f7a3a", res=.025)
    lamp_post(M, .75, GW - .25, 1.2)
    blobs(M, [('ELLIPSOID', (x1 - .1, yy, .3), .2, (1, 1.2, 1.5), 2.0) for yy in (3.35, 3.55, 3.72)], "#3f8f40", res=.05)   # a clipped hedge closing the corner
    S.flush(M)
    return M

def drape(M, x, out, yc, half, ztop, zbot, col, fold_col):
    """A pleated curtain hanging in the y-z plane: deep folds, gathered at the top, flaring to the hem."""
    bm = bmesh.new(); nu, nv = 18, 10; grid = []
    for j in range(nv + 1):
        v = j / nv; z = ztop + (zbot - ztop) * v; wdt = half * (.7 + .45 * v * v)
        grid.append([bm.verts.new((x + out * (.035 + .03 * math.sin(i / nu * math.pi * 6)) * (.6 + .4 * v), yc - wdt + 2 * wdt * i / nu, z)) for i in range(nu + 1)])
    for j in range(nv):
        for i in range(nu):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    fn = lambda c, n: fold_col if math.sin(((c.y - yc) / half * .5 + .5) * math.pi * 6 * 18 / 18) < -.3 else col
    M.add_bm(bm, col, colorfn=fn)

BIN_W, BIN_D, BIN_H = 7, 7, 2.4
def brick_house_inside():
    """The brick house's ground floor, 7 x 7 tiles: oak boards, a painted panelled dado
    under exposed brick, timber wall plates and joist ends, four tall sash windows with
    curtains, brass wall lamps, a shelf of jars and plants, and a doormat."""
    M, MW, MF = Model(), Model(), Model(); S, SW = Slabs(), Slabs(); r = random.Random(77)
    w, d, h = BIN_W, BIN_D, BIN_H
    # oak floorboards with staggered joints, every board its own shade
    pw = .35
    for i in range(int(w / pw)):
        x = pw / 2 + i * pw
        y = -.1 - r.uniform(0, 1.2)
        while y < d + .1:
            L = r.uniform(1.3, 2.4); ya, yb = max(-.1, y), min(d + .1, y + L)
            if yb - ya > .1:
                col = r.choice(["#b98a58", "#a87a4a", "#c49464", "#9e7044", "#b0804e"])
                rbox(MF, (x, (ya + yb) / 2, -.03), (pw - .012, yb - ya - .012, .06), col, .008, segs=1)
            y += L
    # walls: a dark core behind brick on the inner faces
    for (c, sz) in (((w / 2, -.2, h / 2), (w + .6, .3, h)), ((-.2, d / 2, h / 2), (.3, d + .6, h)), ((w + .2, d / 2, h / 2), (.3, d + .6, h))):
        rbox(MW, c, sz, "#7a3a2a", 0, segs=1)
        rbox(MW, (c[0], c[1], h + .03), (sz[0] + .02, sz[1] + .02, .06), DRESSED[1], .015, segs=1)   # stone coping on the wall tops
    dado = .95
    win = [(1.95, 2.85), (4.7, 5.6)]
    wz = (1.1, 1.95)
    brick_face(SW, "y", -.05, 1, lambda z: (-.05, w + .05), dado + .05, h - .12, (), 101)
    for gx, out, sd in ((-.05, 1, 103), (w + .05, -1, 107)):
        brick_face(SW, "x", gx, out, lambda z: (-.05, d + .05), dado + .05, h - .12, [(a - .02, b + .02, wz[0] - .06, wz[1] + .14) for a, b in win], sd)
    # the painted dado: tongue-and-groove boards, a moulded rail, a skirting board
    PAINT = ["#e9e1cc", "#efe8d6", "#e3dac4"]
    def dado_run(axis, at, out, u0, u1):
        n = int((u1 - u0) / .14)
        for k in range(n):
            u = u0 + (k + .5) * (u1 - u0) / n
            c = (u, at + out * .02, dado / 2 + .02) if axis == "y" else (at + out * .02, u, dado / 2 + .02)
            s = ((u1 - u0) / n - .012, .03, dado - .04) if axis == "y" else (.03, (u1 - u0) / n - .012, dado - .04)
            rbox(MW, c, s, PAINT[k % 3], .006, segs=1)
        for (zc, sz, dd, col) in ((dado + .02, .06, .06, WOOD_D), (.07, .14, .05, WOOD_D)):
            c = ((u0 + u1) / 2, at + out * dd / 2, zc) if axis == "y" else (at + out * dd / 2, (u0 + u1) / 2, zc)
            s = (u1 - u0, dd, sz) if axis == "y" else (dd, u1 - u0, sz)
            rbox(MW, c, s, col, .015, colorfn=grain(col, "#5a3a1e", "#7e5430", "x" if axis == "y" else "y"))
    dado_run("y", -.05, 1, -.05, w + .05)
    dado_run("x", -.05, 1, -.05, d + .05)
    dado_run("x", w + .05, -1, -.05, d + .05)
    # timber wall plates along the top, joist ends showing on the back wall, posts in the corners
    for (c, s) in (((w / 2, .0, h - .06), (w + .1, .12, .12)), ((.0, d / 2, h - .06), (.12, d + .1, .12)), ((w, d / 2, h - .06), (.12, d + .1, .12))):
        rbox(MW, c, s, WOOD_D, .02, cuts=3, colorfn=grain(WOOD_D, "#4e3018", "#7e5430", "x" if s[0] > s[1] else "y"))
    for k in range(10):
        rbox(MW, (.35 + k * .7, .09, h - .2), (.12, .12, .14), WOOD, .015)
    for (cx, cy) in ((.04, .04), (w - .04, .04)):
        rbox(MW, (cx, cy, h / 2), (.14, .14, h), WOOD_D, .02, cuts=4, colorfn=grain(WOOD_D, "#4e3018", "#7e5430", "y"))
    # tall sash windows on both side walls: sky-blue light, white frames, stone sills, curtains on a rod
    for gx, out in ((-.05, 1), (w + .05, -1)):
        for (a, b) in win:
            cu = (a + b) / 2
            sash_window(M, S, "x", gx, out, cu, wz[0], b - a, wz[1] - wz[0], glass="#a8e0ff", bars=(1, 2), lintel=False)
            rbox(MW, (gx + out * .02, cu, wz[1] + .05), (.05, b - a + .16, .1), DRESSED[1], .012)          # the stone lintel belongs to the brick wall
            rbox(MW, (gx + out * .035, cu, wz[1] + .055), (.05, .09, .13), DRESSED[2], .012)
            rz = wz[1] + .14
            cyl(M, (gx + out * .12, a - .35, rz), (gx + out * .12, b + .35, rz), .016, "#c8a040", 10)
            for k in (a - .35, b + .35):
                ell(M, (gx + out * .12, k, rz), (.03, .03, .03), "#c8a040", 10, 6)
            for sd in (-1, 1):   # curtains: gathered drapes from the rod to below the sill, tied back
                yc = cu + sd * ((b - a) / 2 + .13)
                drape(M, gx + out * .1, out, yc, .16, rz - .02, wz[0] - .12, "#3a7ab8", "#2f6aa0")
                tube(M, [(gx + out * .17, yc - .1, wz[0] + .3), (gx + out * .19, yc, wz[0] + .26), (gx + out * .17, yc + .1, wz[0] + .3)], .014, "#e6b52c")
            # a pot plant on each sill
            lathe(M, (gx + out * .09, cu + .25, wz[0] - .005), [(.0001, 0), (.045, 0), (.06, .09), (.065, .1), (.0001, .1)], "#c87a4a", 12)
            blobs(M, [('BALL', (gx + out * .09, cu + .25, wz[0] + .17), .08), ('BALL', (gx + out * .1, cu + .21, wz[0] + .22), .06)], "#4a9a3e", res=.015)
    # brass wall lamps between the windows
    for gx, out in ((-.05, 1), (w + .05, -1)):
        yl = (win[0][1] + win[1][0]) / 2
        rbox(M, (gx + out * .02, yl, 1.75), (.03, .1, .16), "#c8a040", .01)
        tube(M, [(gx + out * .03, yl, 1.75), (gx + out * .12, yl, 1.78), (gx + out * .18, yl, 1.86)], .012, "#c8a040")
        lathe(M, (gx + out * .18, yl, 1.84), [(.0001, 0), (.04, 0), (.08, .12), (.0001, .12)], "#ffe7a0", 14, glow=True)
    # a shelf high on the left wall near the door: jars, books and a trailing plant
    sx = .1
    rbox(M, (sx + .1, 6.0, 1.6), (.26, 1.1, .05), WOOD_L, .015)
    for y in (5.6, 6.4):
        rbox(M, (sx + .02, y, 1.5), (.05, .05, .16), WOOD_D, .012)
    for y, hh, col, lid in ((5.6, .2, "#bfe6f0", "#c0392b"), (5.78, .16, "#f0c860", "#3a6ea8")):
        lathe(M, (sx + .12, y, 1.625), [(.0001, 0), (.05, 0), (.056, .02), (.056, hh - .02), (.04, hh), (.0001, hh)], col, 16)
        lathe(M, (sx + .12, y, 1.625 + hh), [(.0001, 0), (.045, 0), (.05, .02), (.045, .035), (.0001, .035)], lid, 16)
    for k, col in enumerate(("#2a6aa8", "#c0392b", "#3a8c44", "#e6b52c")):
        rbox(M, (sx + .12, 5.98 + k * .065, 1.74), (.17, .055, .22 - k * .015), col, .01)
    lathe(M, (sx + .12, 6.38, 1.625), [(.0001, 0), (.05, 0), (.07, .12), (.075, .13), (.0001, .13)], "#c87a4a", 16)
    blobs(M, [('BALL', (sx + .12, 6.38, 1.82), .09), ('BALL', (sx + .14, 6.34, 1.88), .06)], "#4a9a3e", res=.015)
    for k in range(4):
        tube(M, [(sx + .16, 6.32 + k * .04, 1.78), (sx + .2, 6.3 + k * .05, 1.6 - k * .05), (sx + .21, 6.28 + k * .06, 1.35 - k * .08)], .01, "#3a8c44", r_end=.005)
    # the low front wall (both faces brick) with the doorway, a stone coping, and a doormat
    for (a, b) in ((-.1, 3.05), (3.95, w + .1)):
        rbox(MW, ((a + b) / 2, d + .05, .25), (b - a, .16, .5), "#5a3a2e", 0, segs=1)
        for out in (1, -1):
            brick_face(SW, "y", d + .05 + out * .08, out, lambda z, a=a, b=b: (a, b), 0, .51, (), int(a * 7) + out + 200, proud=.008, depth=.02)
        rbox(MW, ((a + b) / 2, d + .05, .54), (b - a, .22, .06), DRESSED[0], .015)
    for x in (3.0, 4.0):
        rbox(M, (x, d + .05, .45), (.1, .18, .9), WHITE_P, .02)
    rbox(M, (3.5, d - .45, .006), (.9, .55, .012), "#8a6a3a", .02, segs=2, cuts=6, colorfn=lambda c, n: "#7a5a2e" if (int(c.x * 30) + int(c.y * 30)) % 2 else "#9a7a44")
    rbox(M, (3.5, d - .45, .008), (.78, .43, .012), "#a8844c", .01, segs=1)
    S.flush(M); SW.flush(MW)
    return {"rest": M, "walls": MW, "floor": MF}

def door_brick(local_w=.9, z0=PLINTH, h=1.42):
    """The brick house's front door: glossy green, six raised and fielded panels, brass furniture."""
    M = Model()
    rbox(M, (local_w / 2, 0, z0 + h / 2), (local_w, .07, h), GREEN_P, .01)
    for side in (1, -1):
        y = side * .036
        for (u, zc, pw, ph) in [(c, z0 + zz, .3, hh) for c in (.24, .66) for (zz, hh) in ((.24, .3), (.66, .42), (1.13, .38))]:
            rbox(M, (u, y, zc), (pw, .02, ph), "#1a5c3c", .012)
            rbox(M, (u, y + side * .006, zc), (pw - .1, .018, ph - .1), "#23774e", .01)
        if side == 1:
            ell(M, (local_w - .12, y + .03, z0 + .72), (.035, .03, .035), "#e6b52c", 14, 8)
            rbox(M, (local_w / 2, y + .01, z0 + .95), (.2, .02, .05), "#e6b52c", .008)             # letterbox
            tube(M, [(local_w / 2 - .06, y + .03, z0 + 1.15), (local_w / 2, y + .05, z0 + 1.08), (local_w / 2 + .06, y + .03, z0 + 1.15)], .012, "#e6b52c")   # knocker
            ell(M, (local_w / 2, y + .02, z0 + 1.17), (.03, .015, .03), "#e6b52c", 10, 6)
        else:
            ell(M, (local_w - .12, y - .03, z0 + .72), (.035, .03, .035), "#e6b52c", 14, 8)
    return M

# ================================================================ older parts-built objects, now Blender models
def tv():
    """2 x 1 flatscreen on a low media unit. The picture itself is drawn by the game (def.screen) and animated."""
    M = Model(); BLK, BLK_L = "#16171b", "#2a2c32"
    rbox(M, (1, .5, .2), (1.86, .62, .34), WOOD, .03, cuts=4, colorfn=grain(WOOD, "#86592f", "#ab7a4a"))
    rbox(M, (1, .5, .385), (1.92, .68, .04), WOOD_L, .015, colorfn=grain(WOOD_L, "#a8784a", "#d09a62"))
    for x in (.48, 1.52):
        rbox(M, (x, .815, .2), (.8, .02, .24), WOOD_D, .01)
        ell(M, (x + (.3 if x < 1 else -.3), .83, .2), (.03, .02, .03), "#d8b04a", 12, 8)
    for x in (.12, 1.88):
        for y in (.24, .76):
            lathe(M, (x, y, 0), [(.035, 0), (.042, .01), (.036, .03), (.0001, .03)], WOOD_D, 10)
    rbox(M, (1, .46, .42), (.5, .26, .03), BLK, .012)
    rbox(M, (1, .44, .52), (.1, .06, .2), BLK, .02)
    rbox(M, (1, .47, 1.0), (1.72, .06, .98), BLK, .025, segs=3)
    rbox(M, (1, .43, 1.0), (1.5, .05, .8), BLK_L, .03)
    ell(M, (1.78, .505, .56), (.015, .01, .015), "#3ad04a", 8, 6, glow=True)
    cyl(M, (1.3, .4, .43), (1.5, .3, .2), .008, BLK, 6)
    return M

def lamppost():
    M = Model(); k = "#2e3036"
    lathe(M, (.5, .5, 0), [(.0001, 0), (.18, 0), (.18, .05), (.12, .08), (.07, .14), (.05, .2), (.045, 1.9), (.06, 1.92), (.0001, 1.92)], k, 14)
    tube(M, [(.5, .5, 1.88), (.6, .5, 1.98), (.72, .5, 2.02)], .028, k)
    tube(M, [(.5, .5, 1.7), (.6, .5, 1.78), (.66, .5, 1.92)], .014, k)
    lathe(M, (.72, .5, 1.72), [(.0001, 0), (.07, 0), (.1, .05), (.09, .25), (.0001, .25)], "#ffe7a0", 14, glow=True)
    lathe(M, (.72, .5, 1.7), [(.0001, 0), (.1, 0), (.11, .03), (.0001, .03)], k, 14)
    lathe(M, (.72, .5, 1.96), [(.0001, 0), (.15, 0), (.13, .04), (.05, .1), (.015, .14), (.03, .16), (.0001, .19)], k, 14)
    return M

def park_bench():
    M = Model(); IRON = "#2e3036"
    for x in (.18, 1.82):
        tube(M, [(x, .25, 0), (x, .3, .25), (x, .32, .42)], .025, IRON)
        tube(M, [(x, .78, 0), (x, .74, .3), (x, .8, .62), (x, .84, .82)], .025, IRON)
        tube(M, [(x, .22, .42), (x, .5, .44), (x, .78, .42)], .022, IRON)
        tube(M, [(x, .26, .45), (x, .24, .6), (x, .4, .64), (x, .6, .6)], .02, IRON)
    for i, y in enumerate((.3, .42, .54, .66)):
        rbox(M, (1, y, .46), (1.84, .1, .035), "#b8783a" if i % 2 else "#a86a30", .01, colorfn=grain("#b0703a", "#946030", "#c48448"))
    for i, z in enumerate((.6, .72)):
        rbox(M, (1, .78 + i * .03, z), (1.84, .03, .09), "#b8783a" if i % 2 else "#a86a30", .01, rot=(-12, 0, 0), colorfn=grain("#b0703a", "#946030", "#c48448"))
    return M

def planter():
    M = Model()
    rbox(M, (.5, .5, .16), (.8, .8, .32), "#8a5a32", .03, cuts=4, colorfn=grain("#8a5a32", "#6e4626", "#9a6a3e", "y"))
    rbox(M, (.5, .5, .33), (.86, .86, .04), "#6e4626", .015)
    rbox(M, (.5, .5, .33), (.7, .7, .02), "#4a2e1a", 0, segs=1)
    for (x, y, c) in [(.3, .3, "#e04a6a"), (.6, .35, "#f2c94c"), (.4, .62, "#ffffff"), (.7, .66, "#9a6ae0"), (.5, .48, "#e04a6a")]:
        tube(M, [(x, y, .34), (x + .01, y, .43), (x, y, .5)], .012, "#3a8c44")
        for k in range(5):
            a = math.tau * k / 5
            ell(M, (x + math.cos(a) * .035, y + math.sin(a) * .035, .52), (.03, .03, .015), c, 8, 5)
        ell(M, (x, y, .53), (.022, .022, .02), "#f2d02c", 8, 5)
        ell(M, (x + .04, y, .4), (.04, .02, .012), "#4a9a3e", 8, 4)
    return M

def scarecrow():
    M = Model()
    cyl(M, (.5, .5, 0), (.5, .5, 1.6), .035, "#8a5a32", 8)
    cyl(M, (.1, .5, 1.2), (.9, .5, 1.2), .03, "#8a5a32", 8)
    plaid = lambda c, n: "#3e5e94" if (int(c.x * 18) + int(c.z * 18)) % 2 else "#5a7ab0"
    rbox(M, (.5, .5, 1.02), (.36, .2, .42), "#5a7ab0", .08, segs=3, cuts=4, colorfn=plaid)              # an old flannel shirt
    rbox(M, (.5, .5, .8), (.32, .18, .06), "#6a4a2a", .02)                                              # rope belt
    for sx in (-1, 1):
        tube(M, [(.5 + sx * .14, .5, 1.17), (.5 + sx * .3, .5, 1.2), (.5 + sx * .38, .5, 1.19)], .055, "#5a7ab0", r_end=.045)
        cyl(M, (.5 + sx * .07, .5, .8), (.5 + sx * .1, .5, .62), .03, "#e8c88a", 6)
        for k in range(3):   # straw poking out of the cuffs
            tube(M, [(.5 + sx * .4, .5, 1.2), (.5 + sx * (.45 + k * .01), .48 + k * .02, 1.15 - k * .03)], .008, "#e8c88a")
    rbox(M, (.5, .61, 1.12), (.1, .02, .08), "#c84a3a", .01)                                            # a patch
    blobs(M, [('BALL', (.5, .5, 1.45), .15)], "#e8c88a", res=.015)
    for sx in (-1, 1):
        ell(M, (.5 + sx * .05, .62, 1.48), (.02, .01, .02), "#2a2a2a", 8, 6)
    tube(M, [(.44, .62, 1.41), (.5, .63, 1.39), (.56, .62, 1.41)], .006, "#2a2a2a")
    lathe(M, (.5, .5, 1.53), [(.0001, 0), (.26, 0), (.25, .02), (.13, .04), (.12, .2), (.0001, .22)], "#c8a050", 18)
    for k in range(9):
        a = math.tau * k / 9
        tube(M, [(.5 + math.cos(a) * .12, .5 + math.sin(a) * .12, .88), (.5 + math.cos(a) * .15, .5 + math.sin(a) * .15, .78)], .008, "#e8c88a")
    return M

def signpost():
    M = Model()
    cyl(M, (.5, .5, 0), (.5, .5, 1.32), .04, "#8a5a32", 8)
    ell(M, (.5, .5, 1.33), (.045, .045, .03), "#8a5a32", 8, 5)
    for (cx, z, rz, w, col) in ((.62, 1.15, -4, .5, "#c8945a"), (.38, .9, 5, .46, "#b8844a")):
        prism(M, [(cx - w / 2, z - .08), (cx + w / 2 - .06, z - .08), (cx + w / 2 + .06 if cx > .5 else cx + w / 2 - .06, z), (cx + w / 2 - .06, z + .08), (cx - w / 2, z + .08)] if cx > .5 else
              [(cx + w / 2, z - .08), (cx - w / 2 + .06, z - .08), (cx - w / 2 - .06, z), (cx - w / 2 + .06, z + .08), (cx + w / 2, z + .08)], .48, .52, col,
              colorfn=grain(col, _shade(col, .85), _shade(col, 1.1)))
        for k in range(3):
            rbox(M, (cx - .12 + k * .1, .525, z), (.06, .006, .02), "#3a2a1a", .003, segs=1)
    return M

def crafting_table():
    M = Model()
    rbox(M, (1, .5, .5), (1.9, .9, .08), "#b07a48", .02, cuts=4, colorfn=grain("#b07a48", "#946032", "#c48a54"))
    rbox(M, (1, .5, .545), (1.94, .94, .02), "#c08a54", .008)
    for x, y in ((.12, .12), (1.88, .12), (.12, .88), (1.88, .88)):
        rbox(M, (x, y, .25), (.1, .1, .5), "#7a4a24", .015)
    rbox(M, (1, .5, .15), (1.7, .7, .04), "#8a5a32", .01)
    rbox(M, (.5, .4, .62), (.4, .25, .1), "#8a8a90", .02)
    rbox(M, (.5, .4, .58), (.12, .3, .06), "#5a5a60", .01)
    cyl(M, (1.3, .3, .56), (1.6, .55, .58), .02, "#a87040", 8)
    rbox(M, (1.62, .58, .6), (.08, .16, .06), "#5a6068", .01)
    rbox(M, (1.2, .7, .56), (.5, .25, .02), "#f0ead8", .004)
    cyl(M, (1.0, .72, .57), (1.15, .66, .57), .01, "#2a2a2a", 6)
    rbox(M, (.3, .9, .8), (.5, .04, .5), "#a87040", .01)
    for k, (x, z) in enumerate(((.15, .95), (.3, .9), (.45, .98))):
        cyl(M, (x, .86, z), (x, .84, z - .2), .012, "#5a5a60", 6)
    return M

def mining_pit():
    M = Model(); r = random.Random(5)
    rbox(M, (1.5, 1.5, .01), (2.2, 2.2, .02), "#2a1e16", 0, segs=1)
    rbox(M, (1.5, 1.5, .016), (1.7, 1.7, .02), "#120c08", 0, segs=1)
    for c, s in (((1.5, .34, .07), (2.5, .2, .14)), ((1.5, 2.66, .07), (2.5, .2, .14)), ((.34, 1.5, .07), (.2, 2.5, .14)), ((2.66, 1.5, .07), (.2, 2.5, .14))):
        rbox(M, c, s, "#8a5a32", .02, cuts=4, colorfn=grain("#8a5a32", "#6e4626", "#9a6a3e", "x" if s[0] > s[1] else "y"))
    for (a, b) in (((.55, .55, 0), (1.5, 1.5, 1.6)), ((2.45, .55, 0), (1.5, 1.5, 1.6)), ((1.5, 2.45, 0), (1.5, 1.5, 1.6))):
        cyl(M, a, b, .05, "#7a4a24", 8)
    cyl(M, (1.5, 1.5, 1.6), (1.5, 1.5, .55), .012, "#d8c8a0", 6, bev=0)
    lathe(M, (1.5, 1.5, .42), [(.0001, 0), (.09, 0), (.11, .13), (.0001, .13)], "#6a6a70", 12)
    cyl(M, (1.4, 1.5, 1.62), (1.6, 1.5, 1.62), .07, "#5a5a60", 12)
    for y in (1.2, 1.55):
        cyl(M, (.6, y, 0), (.6, y, .5), .025, "#a87040", 6)
    for k in range(5):
        cyl(M, (.6, 1.2, .1 + k * .1), (.6, 1.55, .1 + k * .1), .015, "#c08a54", 6)
    for (x, y, rr, col) in ((2.75, 2.7, .26, "#8e8a82"), (2.55, 2.85, .18, "#a8a49c"), (2.85, 2.45, .16, "#7e7a74"), (2.7, 2.9, .08, "#b8c2cc")):
        blobs(M, [('BALL', (x + r.uniform(-.05, .05), y + r.uniform(-.05, .05), rr * .3), rr * 1.1) for _ in range(3)], col, res=.03)
    return M

def farm_plot():
    M = Model()
    rbox(M, (.5, .5, .03), (.96, .96, .06), "#6e4a2c", .015)
    for y in (.28, .72):
        rbox(M, (.5, y, .075), (.86, .16, .05), "#5e3e24", .02)
    return M

# ================================================================ interior decor: wallpapers and floors
# Each design is laid over a room's own walls/floor as a thin skin, so the room underneath never changes.
# Patterns are real geometry (stripes, diamonds, bubbles, boards, tiles) cut to the walls with
# bmesh bisect, and windows are cut out of the paper with an architrave round each opening.
ROOMS = {   # w, d, wall top, wall face offset from the wall line, wall thickness T, side windows: (y centre, width, z0, z1),
            # the low front wall: centre line y, thickness t, height h, and the doorway gap in x
    "cabin": dict(w=5, d=7, top=2.2, off=.085, T=.255, win=[(4.6, .78, 1.0, 1.6)], front=dict(y=7.05, t=.24, h=.5, gap=(2.05, 2.95))),
    "brick": dict(w=7, d=7, top=2.4, off=.02, T=.3, win=[(2.4, .9, 1.1, 1.95), (5.15, .9, 1.1, 1.95)], front=dict(y=7.05, t=.22, h=.51, gap=(3.05, 3.95))),
}

def _bm_polys(polys, up=(0, 1, 0)):
    bm = bmesh.new()
    for poly in polys:
        bm.faces.new([bm.verts.new(p) for p in poly])
    bm.normal_update()
    upv = Vector(up)
    for f in bm.faces:
        if f.normal.dot(upv) < 0: f.normal_flip()
    return bm

def _cut(bm, planes):
    """planes: [(point, normal)] - everything on the normal's side is removed."""
    for co, no in planes:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_outer=True)

def _hole(bm, a, b, c, d):
    for co, no in (((a, 0, 0), (1, 0, 0)), ((b, 0, 0), (1, 0, 0)), ((0, 0, c), (0, 0, 1)), ((0, 0, d), (0, 0, 1))):
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no)
    dead = [f for f in bm.faces if a < f.calc_center_median().x < b and c < f.calc_center_median().z < d]
    bmesh.ops.delete(bm, geom=dead, context='FACES')

def _rect(u0, u1, v0, v1, dz): return [(u0, dz, v0), (u1, dz, v0), (u1, dz, v1), (u0, dz, v1)]
def _ngon(cu, cv, ru, rv, dz, n=14, a0=0): return [(cu + ru * math.cos(a0 + math.tau * k / n), dz, cv + rv * math.sin(a0 + math.tau * k / n)) for k in range(n)]
def _box(u0, u1, v0, v1, d0, d1):   # a moulding: front, top, bottom and ends (the back is against the paper)
    return [_rect(u0, u1, v0, v1, d1), [(u0, d0, v1), (u1, d0, v1), (u1, d1, v1), (u0, d1, v1)], [(u0, d0, v0), (u1, d0, v0), (u1, d1, v0), (u0, d1, v0)],
            [(u0, d0, v0), (u0, d1, v0), (u0, d1, v1), (u0, d0, v1)], [(u1, d0, v0), (u1, d1, v0), (u1, d1, v1), (u1, d0, v1)]]

def paper_stripe(L, H, r):
    P = {}; add = lambda c, p: P.setdefault(c, []).append(p)
    u, k = 0, 0
    while u < L:
        add("#aee6fb" if k % 2 else "#f4fbff", _rect(u, u + .2, 0, H, .001))
        add("#5ab8ff", _rect(u + .2 - .008, u + .2 + .008, 0, H, .002))
        u += .2; k += 1
    T = {"#ffffff": _box(0, L, 0, .14, 0, .03) + _box(0, L, .86, .92, 0, .035) + _box(0, L, H - .1, H - .05, 0, .02) + _box(0, L, H - .05, H, 0, .04)}
    return P, T, "#ffffff"

def paper_trellis(L, H, r):
    P = {}; add = lambda c, p: P.setdefault(c, []).append(p)
    W, D = .36, .5
    for i in range(-1, int(L / W) + 2):
        for j in range(-1, int(H / D) + 2):
            for (cu, cv, col) in ((i * W, j * D, "#f6f1df"), ((i + .5) * W, (j + .5) * D, "#b9d9a4")):
                add(col, [(cu - W / 2, .001, cv), (cu, .001, cv - D / 2), (cu + W / 2, .001, cv), (cu, .001, cv + D / 2)])
            cu, cv = (i + .5) * W, j * D   # little leaves where the diamonds meet
            add("#6fae5a", [(cu - .03, .002, cv), (cu, .002, cv - .04), (cu + .03, .002, cv), (cu, .002, cv + .04)])
    add("#9ccc88", _rect(0, L, 0, .88, .003))   # a painted dado below the rail, with boarded grooves
    u = .15
    while u < L:
        add("#7fae6c", _rect(u - .006, u + .006, .14, .88, .004)); u += .3
    T = {"#f6f1df": _box(0, L, .86, .92, 0, .035) + _box(0, L, H - .06, H, 0, .04), "#4f7f45": _box(0, L, 0, .14, 0, .03)}
    return P, T, "#f6f1df"

def _mix(a, b, t):
    ca, cb = [int(a[i:i + 2], 16) for i in (1, 3, 5)], [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(ca, cb))

def _arc(cu, cv, r0, r1, dz, a0, a1, n=16, sq=1.0):
    """A band between radii r0 and r1 from angle a0 to a1, as quads (sq squashes it vertically)."""
    out = []
    for k in range(n):
        t0, t1 = a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n
        out.append([(cu + r1 * math.cos(t0), dz, cv + r1 * sq * math.sin(t0)), (cu + r0 * math.cos(t0), dz, cv + r0 * sq * math.sin(t0)),
                    (cu + r0 * math.cos(t1), dz, cv + r0 * sq * math.sin(t1)), (cu + r1 * math.cos(t1), dz, cv + r1 * sq * math.sin(t1))])
    return out

def _crescent(cu, cv, r, dz, a0, a1, w, n=12):
    """A glint: a band that is thickest in the middle of its arc and tapers to points."""
    out = []
    for k in range(n):
        t0, t1 = a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n
        w0, w1 = w * math.sin(math.pi * k / n), w * math.sin(math.pi * (k + 1) / n)
        out.append([(cu + r * math.cos(t0), dz, cv + r * math.sin(t0)), (cu + (r - w0) * math.cos(t0), dz, cv + (r - w0) * math.sin(t0)),
                    (cu + (r - w1) * math.cos(t1), dz, cv + (r - w1) * math.sin(t1)), (cu + r * math.cos(t1), dz, cv + r * math.sin(t1))])
    return out

def paper_bubbles(L, H, r):
    """Sky bubbles: a sky gradient over rolling green hills, with glossy soap bubbles floating up out of the
    grass. Each bubble is see-through (its body is the sky behind it, a little paler), with a bright rim,
    a soft inner glow, a rainbow sheen along the bottom, a big curved glint and a sparkle."""
    P = {}; add = lambda c, p: P.setdefault(c, []).append(p); addm = lambda c, ps: P.setdefault(c, []).extend(ps)
    key = ["#3fa3e8", "#53afec", "#68baf0", "#7dc5f3", "#93d0f6", "#a8daf8", "#bde4fa", "#d0ecfc", "#e2f4fd", "#f0f9fe"]
    sky = [_mix(key[k // 3], key[min(9, k // 3 + 1)], (k % 3) / 3) for k in range(28)] + ["#f0f9fe"]   # fine steps: no visible banding
    n = len(sky)
    for k in range(n):   # a sky gradient, deep aqua at the floor to near white at the top
        add(sky[k], _rect(0, L, H * k / n, H * (k + 1) / n, .001))
    hills = ((.07, .36, "#7ed67a", 1.3, .002), (.06, .24, "#34c759", 0.0, .0025))
    for (amp, base, col, ph, dz) in hills:   # rolling green hills
        pts = [(L * t / 40, dz, base + amp * math.sin(L * t / 40 * 2.1 + ph) + amp * .6 * math.sin(L * t / 40 * 5.3 + ph)) for t in range(41)]
        add(col, [(0, dz, 0)] + pts + [(L, dz, 0)])
    def behind(u, v):   # the colour behind a point: hills low down, sky above
        for (amp, base, col, ph, _) in reversed(hills):
            if v < base + amp * math.sin(u * 2.1 + ph) + amp * .6 * math.sin(u * 5.3 + ph): return col
        return sky[max(0, min(n - 1, int(v / H * n)))]
    lo = .5 if H > 1.2 else H * .3
    placed = []
    def fits(cu, cv, rr): return all(math.hypot(cu - a, cv - b) > rr + q + .025 for (a, b, q) in placed)
    tries = int(L * (H - lo) * 60)
    for i in range(tries):   # big ones first, then smaller ones fill in round them; more of them low down, as if rising from the grass
        rr = r.uniform(.13, .22) if i < tries * .08 else r.uniform(.06, .12) if i < tries * .35 else r.uniform(.025, .055)
        cu, cv = r.uniform(rr, L - rr), lo + (H - lo - .1 - rr) * r.random() ** 1.3 + rr * .5
        if cv + rr > H - .08 or not fits(cu, cv, rr): continue
        if len(placed) > L * (H - lo) * 7: break
        placed.append((cu, cv, rr))
        base = behind(cu, cv)
        add(_mix(base, "#ffffff", .22), _ngon(cu, cv, rr, rr, .003, 22))                                     # the body: the sky behind, paler
        add(_mix(base, "#ffffff", .42), _ngon(cu - rr * .18, cv + rr * .2, rr * .62, rr * .62, .0035, 18))    # a soft glow toward the light
        add(_mix(base, "#ffffff", .58), _ngon(cu - rr * .26, cv + rr * .3, rr * .32, rr * .32, .0038, 14))
        for (a0, a1, col) in ((math.radians(200), math.radians(250), "#ffd6f0"), (math.radians(250), math.radians(300), "#d8fff0"), (math.radians(300), math.radians(345), "#fff6c8")):
            addm(col, _arc(cu, cv, rr * .8, rr * .93, .0042, a0, a1, 6))                                     # a rainbow sheen along the bottom
        addm("#ffffff", _arc(cu, cv, rr * .93, rr, .0045, 0, math.tau, 22))                                  # the bright rim
        addm(_mix(base, "#ffffff", .75), _arc(cu, cv, rr * .9, rr * .93, .0044, math.radians(20), math.radians(160), 10))
        addm("#ffffff", _crescent(cu, cv, rr * .84, .005, math.radians(100), math.radians(175), rr * .2))   # the big curved glint, top left
        add("#ffffff", _ngon(cu + rr * .38, cv + rr * .46, rr * .09, rr * .09, .005, 10))                   # a sparkle
        addm("#ffffff", _crescent(cu, cv, rr * .82, .005, math.radians(-60), math.radians(-25), rr * .1, 6)) # a little bounce light, bottom right
    T = {"#ffffff": _box(0, L, 0, .14, 0, .03) + _box(0, L, H - .06, H, 0, .04)}
    return P, T, "#ffffff"

def paper_pine(L, H, r):
    P = {}; add = lambda c, p: P.setdefault(c, []).append(p)
    add("#7a4c24", _rect(0, L, 0, H, .001))
    u = 0
    while u < L:   # knotty pine boards, tongue and groove, each its own shade, a knot here and there
        bw = .16; col = r.choice(["#d9a35e", "#cf9852", "#e2ae6a", "#c88e4a", "#dca866"])
        add(col, _rect(u + .006, u + bw - .006, 0, H, .004))
        for _ in range(r.randint(0, 2)):
            add("#8a5a2c", _ngon(u + r.uniform(.04, bw - .04), r.uniform(.2, H - .2), .018, .028, .005, 10))
        if r.random() < .5:
            add(_shade(col, .9), _rect(u + bw * .55, u + bw * .62, 0, H, .0045))   # a grain streak
        u += bw
    T = {"#9a6a3a": _box(0, L, 0, .14, 0, .03) + _box(0, L, H - .08, H, 0, .045)}
    return P, T, "#b07a40"

def paper_barracks(L, H, r):
    """Barracks: olive-painted cinder blocks over a darker dado with a white stencil line, stencilled stars,
    a steel rail at shoulder height and a duct band along the top."""
    P = {}; add = lambda c, p: P.setdefault(c, []).append(p)
    add("#3a4228", _rect(0, L, 0, H, .001))                                   # the mortar
    bw, bh, v, row = .4, .2, .9, 0
    while v < H - .12:
        u = -bw / 2 if row % 2 else 0
        while u < L:
            add(r.choice(["#6a7a48", "#64744a", "#6e7e4c", "#687848"]), _rect(u + .012, u + bw - .012, v + .012, v + bh - .012, .003))
            add("#7e8e5a", _rect(u + .02, u + bw - .02, v + bh - .045, v + bh - .02, .004))   # the lit top edge of each block
            u += bw
        v += bh; row += 1
    add("#4a5636", _rect(0, L, 0, .9, .003))                                   # the dado
    add("#f2f0e4", _rect(0, L, .78, .81, .004))                                # its white stencil line
    u = .75
    while u < L - .3:   # stencilled stars on the blocks
        add("#e8ecd8", [(u + .13 * math.cos(math.radians(90 + k * 36)) * (1 if k % 2 == 0 else .42), .005, 1.45 + .13 * math.sin(math.radians(90 + k * 36)) * (1 if k % 2 == 0 else .42)) for k in range(10)])
        u += 1.5
    T = {"#2e3424": _box(0, L, 0, .14, 0, .03), "#9aa4ac": _box(0, L, 1.18, 1.23, 0, .045), "#56643c": _box(0, L, H - .16, H, 0, .05)}
    return P, T, "#56643c"

def paper_tumor(L, H, r):
    """The Mega Flesh Roller's hide: mottled pink flesh, swollen lumps with wet highlights, dark veins
    branching up the wall and pale pustules, over a dark red skirting."""
    P = {}; add = lambda c, p: P.setdefault(c, []).append(p)
    s = .12
    for i in range(int(L / s) + 1):
        for j in range(int(H / s) + 1):
            w = vnoise(i * .35 + 3, j * .35)
            add(("#b84a66", "#c45672", "#cf6580", "#d97590")[min(3, int(w * 4))], _rect(i * s, (i + 1) * s, j * s, (j + 1) * s, .001))
    for _ in range(int(L * H * 7)):   # lumps
        cu, cv, rr = r.uniform(0, L), r.uniform(.15, H), r.uniform(.04, .14)
        add(r.choice(["#e88aa0", "#a43a58", "#f0a0b4"]), _ngon(cu, cv, rr, rr * r.uniform(.7, 1), .003, 12))
        add("#ffd8e2", _ngon(cu - rr * .3, cv + rr * .35, rr * .22, rr * .16, .004, 8))
    for _ in range(int(L * 2.2)):   # veins: wandering lines that fork
        u, v, a = r.uniform(0, L), 0.1, r.uniform(-.4, .4) + math.pi / 2
        for k in range(int(H / .06)):
            nu, nv = u + math.cos(a) * .06, v + math.sin(a) * .06; w = .014 * (1 - k * .04 / H)
            if w <= .003: break
            add("#5a1428", [(u - w, .0045, v), (u + w, .0045, v), (nu + w, .0045, nv), (nu - w, .0045, nv)])
            u, v, a = nu, nv, a + r.uniform(-.35, .35)
            if v > H: break
    for _ in range(int(L * 6)):   # pustules
        cu, cv = r.uniform(0, L), r.uniform(.2, H - .1)
        add("#f4e07a", _ngon(cu, cv, .025, .025, .005, 8))
    T = {"#5a1428": _box(0, L, 0, .14, 0, .03), "#7a2238": _box(0, L, H - .08, H, 0, .045)}
    return P, T, "#8a2a44"

PAPERS = {"stripe": paper_stripe, "trellis": paper_trellis, "bubbles": paper_bubbles, "pine": paper_pine, "barracks": paper_barracks, "tumor": paper_tumor}

def wallpaper(design, room):
    """The room's walls built in one design: solid walls (the room's own walls are hidden while it's up)
    papered on the inside, capped on top, windows cut through and framed, the low front wall too."""
    M = Model(); S = Slabs(); Rm = ROOMS[room]; w, d, H, off, T, F = Rm["w"], Rm["d"], Rm["top"], Rm["off"], Rm["T"], Rm["front"]
    fin, fout = F["y"] - F["t"] / 2, F["y"] + F["t"] / 2   # the front wall's inner and outer faces
    walls = [(off, w - off, H, Matrix.Translation((0, off, 0)), [])]
    left = Matrix(((0, 1, 0, off), (-1, 0, 0, d), (0, 0, 1, 0), (0, 0, 0, 1)))
    right = Matrix(((0, -1, 0, w - off), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
    walls.append((d - fin, d - off, H, left, [(d - y - wd / 2, d - y + wd / 2, z0, z1) for (y, wd, z0, z1) in Rm["win"]]))
    walls.append((off, fin, H, right, [(y - wd / 2, y + wd / 2, z0, z1) for (y, wd, z0, z1) in Rm["win"]]))
    for (xa, xb) in ((off - T, F["gap"][0]), (F["gap"][1], w - off + T)):   # the front wall, papered on its inside face
        walls.append((0, xb - xa, F["h"], Matrix(((-1, 0, 0, xb), (0, -1, 0, fin), (0, 0, 1, 0), (0, 0, 0, 1))), []))
    trim = None
    for k, (u0, u1, hh, mat, holes) in enumerate(walls):
        P, Tr, trim = PAPERS[design](u1 + .4, hh, random.Random("%s%s%d" % (design, room, k)))
        bounds = [((u0, 0, 0), (-1, 0, 0)), ((u1, 0, 0), (1, 0, 0)), ((0, 0, hh), (0, 0, 1))]
        for col, polys in P.items():
            bm = _bm_polys(polys); _cut(bm, bounds)
            for h in holes: _hole(bm, *h)
            bmesh.ops.transform(bm, matrix=mat @ Matrix.Diagonal((1, 3, 1, 1)), verts=bm.verts); M.add_bm(bm, col, smooth=False)   # layers 3x further apart: no depth fighting in the game
        for col, polys in Tr.items():
            bm = _bm_polys(polys); _cut(bm, bounds)
            for (a, b, c, e) in holes:   # mouldings stop at the window
                _hole(bm, a - .07, b + .07, c - .07, e + .07)
            bmesh.ops.transform(bm, matrix=mat, verts=bm.verts); M.add_bm(bm, col, smooth=False)
        frames = []
        for (a, b, c, e) in holes:   # an architrave round each window
            frames += _box(a - .07, a, c - .07, e + .07, 0, .03) + _box(b, b + .07, c - .07, e + .07, 0, .03) + _box(a, b, e, e + .07, 0, .03) + _box(a, b, c - .07, c, 0, .03)
        if frames:
            bm = _bm_polys(frames); bmesh.ops.transform(bm, matrix=mat, verts=bm.verts); M.add_bm(bm, trim, smooth=False)
    # the walls themselves: solid, in the paper's trim colour, with a darker cap along the top
    body, cap = _shade(trim, .96), _shade(trim, .86)
    def slab(x0, x1, y0, y1, z0, z1, top=False):
        S.add(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), body)
        if top: S.add(((x0 + x1) / 2, (y0 + y1) / 2, z1 + .02), (x1 - x0 + .03, y1 - y0 + .03, .04), cap)
    slab(off - T, w - off + T, off - T, off, 0, H, True)                       # back
    for (x0, x1) in ((off - T, off), (w - off, w - off + T)):                  # sides, open where the windows are
        ys = [(off, fout)]
        for (y, wd, z0, z1) in Rm["win"]:
            ys = _minus(ys, y - wd / 2, y + wd / 2); slab(x0, x1, y - wd / 2, y + wd / 2, 0, z0); slab(x0, x1, y - wd / 2, y + wd / 2, z1, H)
        for (ya, yb) in ys: slab(x0, x1, ya, yb, 0, H)
        S.add(((x0 + x1) / 2, (off + fout) / 2, H + .02), (x1 - x0 + .03, fout - off + .03, .04), cap)
    for (xa, xb) in ((off - T, F["gap"][0]), (F["gap"][1], w - off + T)):
        slab(xa, xb, fin, fout, 0, F["h"], True)
    S.flush(M)
    return M

def floor_chequer(w, d, r):
    P = {}; add = lambda c, p: P.setdefault(c, []).append(p)
    add("#9a9a96", [(0, 0, .003), (w, 0, .003), (w, d, .003), (0, d, .003)])
    s = .5
    for i in range(int(w / s) + 1):
        for j in range(int(d / s) + 1):
            col = r.choice(["#26282c", "#30333a"]) if (i + j) % 2 else r.choice(["#f1f0ea", "#e6e5de", "#ecebe4"])
            x, y = i * s, j * s
            add(col, [(x + .007, y + .007, .005), (x + s - .007, y + .007, .005), (x + s - .007, y + s - .007, .005), (x + .007, y + s - .007, .005)])
    return P

def floor_parquet(w, d, r):
    P = {}; add = lambda c, p: P.setdefault(c, []).append(p)
    add("#5a3a1e", [(0, 0, .003), (w, 0, .003), (w, d, .003), (0, d, .003)])
    s, n = .5, 4
    for i in range(int(w / s) + 1):
        for j in range(int(d / s) + 1):
            x, y = i * s, j * s
            for k in range(n):   # basket weave: each square's boards turn the other way to its neighbours'
                a, b = k * s / n + .005, (k + 1) * s / n - .005
                col = r.choice(["#c8965a", "#b9864c", "#d4a468", "#ad7a42", "#c08d52"])
                q = [(x + .005, y + a), (x + s - .005, y + a), (x + s - .005, y + b), (x + .005, y + b)] if (i + j) % 2 else [(x + a, y + .005), (x + b, y + .005), (x + b, y + s - .005), (x + a, y + s - .005)]
                add(col, [(px, py, .005) for px, py in q])
    return P

def floor_hex(w, d, r):
    P = {}; add = lambda c, p: P.setdefault(c, []).append(p)
    add("#d8cfc0", [(0, 0, .003), (w, 0, .003), (w, d, .003), (0, d, .003)])
    a = .16; hx, hy = math.sqrt(3) * a, 1.5 * a
    for row in range(int(d / hy) + 2):
        for col in range(int(w / hx) + 2):
            cx, cy = col * hx + (hx / 2 if row % 2 else 0), row * hy
            c = r.choice(["#c4643c", "#b85a34", "#cf7046", "#a9512e", "#d27a50"])
            add(c, [(cx + a * .92 * math.cos(math.radians(30 + 60 * k)), cy + a * .92 * math.sin(math.radians(30 + 60 * k)), .005) for k in range(6)])
    return P

def floor_carpet(w, d, r):
    P = {}; add = lambda c, p: P.setdefault(c, []).append(p)
    s = .25
    for i in range(int(w / s) + 1):
        for j in range(int(d / s) + 1):   # soft pile in three aqua tones
            v = vnoise(i * .7, j * .7)
            add("#4fb0e6" if v < .4 else "#58b8ec" if v < .7 else "#48a8de", [(i * s, j * s, .005), ((i + 1) * s, j * s, .005), ((i + 1) * s, (j + 1) * s, .005), (i * s, (j + 1) * s, .005)])
    def frame(m, wd, col, z):
        add(col, [(m, m, z), (w - m, m, z), (w - m, m + wd, z), (m, m + wd, z)]); add(col, [(m, d - m - wd, z), (w - m, d - m - wd, z), (w - m, d - m, z), (m, d - m, z)])
        add(col, [(m, m + wd, z), (m + wd, m + wd, z), (m + wd, d - m - wd, z), (m, d - m - wd, z)]); add(col, [(w - m - wd, m + wd, z), (w - m, m + wd, z), (w - m, d - m - wd, z), (w - m - wd, d - m - wd, z)])
    frame(.12, .22, "#f2efe4", .006); frame(.42, .05, "#0288d1", .006)
    cx, cy = w / 2, d / 2   # a medallion in the middle
    ring = lambda R1, R2, col: [add(col, [(cx + R1 * math.cos(t0), cy + R1 * math.sin(t0), .006), (cx + R2 * math.cos(t0), cy + R2 * math.sin(t0), .006), (cx + R2 * math.cos(t1), cy + R2 * math.sin(t1), .006), (cx + R1 * math.cos(t1), cy + R1 * math.sin(t1), .006)])
                                for t0, t1 in [(math.tau * k / 48, math.tau * (k + 1) / 48) for k in range(48)]]
    ring(.75, .82, "#f2efe4"); ring(.5, .54, "#0288d1")
    add("#aee6fb", [(cx + .5 * math.cos(math.tau * k / 48), cy + .5 * math.sin(math.tau * k / 48), .0058) for k in range(48)])
    return P

def floor_barracks(w, d, r):
    """Barracks floor: steel diamond plate in panels, an olive border and a white stencilled walkway line."""
    P = {}; add = lambda c, p: P.setdefault(c, []).append(p)
    add("#6a7076", [(0, 0, .003), (w, 0, .003), (w, d, .003), (0, d, .003)])
    s = 1.0
    for i in range(int(w / s) + 1):
        for j in range(int(d / s) + 1):
            x, y = i * s, j * s; col = r.choice(["#9aa2aa", "#a2aab2", "#96a0a8"])
            add(col, [(x + .01, y + .01, .005), (x + s - .01, y + .01, .005), (x + s - .01, y + s - .01, .005), (x + .01, y + s - .01, .005)])
            for a in range(8):   # the raised diamonds, in alternating directions
                for b in range(8):
                    cx, cy = x + (a + .5) * s / 8, y + (b + .5) * s / 8; l, t = .045, .012
                    if (a + b) % 2: add("#c4ccd4", [(cx - l, cy - t, .0065), (cx + t, cy - l, .0065), (cx + l, cy + t, .0065), (cx - t, cy + l, .0065)])
                    else: add("#c4ccd4", [(cx - t, cy - l, .0065), (cx + l, cy - t, .0065), (cx + t, cy + l, .0065), (cx - l, cy + t, .0065)])
            add("#5a6068", [(x + .08, y + .08, .006), (x + .12, y + .08, .006), (x + .12, y + .12, .006), (x + .08, y + .12, .006)])   # a rivet
    m, b = .1, .14
    for (x0, y0, x1, y1) in ((m, m, w - m, m + b), (m, d - m - b, w - m, d - m), (m, m, m + b, d - m), (w - m - b, m, w - m, d - m)):
        add("#56643c", [(x0, y0, .007), (x1, y0, .007), (x1, y1, .007), (x0, y1, .007)])
    add("#f2f0e4", [(w / 2 - .03, .4, .0075), (w / 2 + .03, .4, .0075), (w / 2 + .03, d - .4, .0075), (w / 2 - .03, d - .4, .0075)])
    return P

def floor_tumor(w, d, r):
    """Flesh underfoot: mottled pink, swollen lumps with a wet shine, veins running across, the odd pustule."""
    P = {}; add = lambda c, p: P.setdefault(c, []).append(p)
    s = .14
    for i in range(int(w / s) + 1):
        for j in range(int(d / s) + 1):
            v = vnoise(i * .4, j * .4 + 7)
            add(("#a83c5a", "#b84a66", "#c45672", "#d06682")[min(3, int(v * 4))], [(i * s, j * s, .004), ((i + 1) * s, j * s, .004), ((i + 1) * s, (j + 1) * s, .004), (i * s, (j + 1) * s, .004)])
    for _ in range(int(w * d * 5)):
        cx, cy, rr = r.uniform(0, w), r.uniform(0, d), r.uniform(.06, .2)
        add(r.choice(["#e88aa0", "#9a3250", "#f0a0b4"]), [(cx + rr * math.cos(math.tau * k / 12), cy + rr * .8 * math.sin(math.tau * k / 12), .006) for k in range(12)])
        add("#ffd8e2", [(cx - rr * .3 + rr * .25 * math.cos(math.tau * k / 8), cy + rr * .3 + rr * .18 * math.sin(math.tau * k / 8), .0068) for k in range(8)])
    for _ in range(int(w * 2)):
        x, y, a = r.uniform(0, w), r.uniform(0, d), r.uniform(0, math.tau)
        for k in range(30):
            nx, ny = x + math.cos(a) * .08, y + math.sin(a) * .08; t = .016
            add("#5a1428", [(x - t * math.sin(a), y + t * math.cos(a), .0072), (x + t * math.sin(a), y - t * math.cos(a), .0072), (nx + t * math.sin(a), ny - t * math.cos(a), .0072), (nx - t * math.sin(a), ny + t * math.cos(a), .0072)])
            x, y, a = nx, ny, a + r.uniform(-.4, .4)
    for _ in range(int(w * d * 2)):
        cx, cy = r.uniform(0, w), r.uniform(0, d)
        add("#f4e07a", [(cx + .03 * math.cos(math.tau * k / 8), cy + .03 * math.sin(math.tau * k / 8), .0078) for k in range(8)])
    return P

FLOORS = {"chequer": floor_chequer, "parquet": floor_parquet, "hex": floor_hex, "carpet": floor_carpet, "barracks": floor_barracks, "tumor": floor_tumor}

def floor_skin(design, room):
    M = Model(); Rm = ROOMS[room]; w, d = Rm["w"], Rm["d"] + .12
    P = FLOORS[design](w, d, random.Random(design + room))
    for col, polys in P.items():
        bm = _bm_polys(polys, up=(0, 0, 1))
        _cut(bm, [((0, 0, 0), (-1, 0, 0)), ((w, 0, 0), (1, 0, 0)), ((0, 0, 0), (0, -1, 0)), ((0, d, 0), (0, 1, 0))])
        bmesh.ops.transform(bm, matrix=Matrix.Diagonal((1, 1, 1.7, 1)), verts=bm.verts); M.add_bm(bm, col, smooth=False)
    return M

def swatch_wall(design):
    """A roll of the wallpaper with a length unrolled across the floor (shop and storage icon)."""
    M = Model(); P, T, trim = PAPERS[design](.7, .55, random.Random(3))
    main = max(P, key=lambda c: len(P[c]))
    cyl(M, (.15, .25, .13), (.85, .25, .13), .12, main, 24)
    for x in (.15, .85):
        cyl(M, (x - .002, .25, .13), (x + .002, .25, .13), .05, "#c8b89a", 16, bev=0)
    mat = Matrix.Translation((.15, .32, .012)) @ Matrix.Rotation(math.radians(-90), 4, 'X')   # lay the sheet flat, running toward the front
    for col, polys in P.items():
        bm = _bm_polys(polys); _cut(bm, [((0, 0, 0), (-1, 0, 0)), ((.7, 0, 0), (1, 0, 0)), ((0, 0, .55), (0, 0, 1))])
        bmesh.ops.transform(bm, matrix=mat, verts=bm.verts); bm.normal_update()
        for f in bm.faces:
            if f.normal.z < 0: f.normal_flip()
        M.add_bm(bm, col, smooth=False)
    return M

def swatch_floor(design):
    """A sample board of the floor (shop and storage icon)."""
    M = Model()
    rbox(M, (.5, .5, .02), (.84, .84, .04), "#6a5a4a", .01, segs=1)
    P = FLOORS[design](1.6, 1.6, random.Random(5))
    for col, polys in P.items():
        bm = _bm_polys(polys, up=(0, 0, 1)); _cut(bm, [((0, 0, 0), (-1, 0, 0)), ((1.6, 0, 0), (1, 0, 0)), ((0, 0, 0), (0, -1, 0)), ((0, 1.6, 0), (0, 1, 0))])
        bmesh.ops.transform(bm, matrix=Matrix.Translation((.1, .1, .038)) @ Matrix.Diagonal((.5, .5, 1, 1)), verts=bm.verts); M.add_bm(bm, col, smooth=False)
    return M

# ================================================================ furniture for homes (bought from the merchant or crafted)
AQUA_U, AQUA_UL, AQUA_UD = "#2f9fe0", "#5ab8ff", "#1f7fc0"   # glossy aqua upholstery

def pillow(M, c, w, h, t, col, rot=(0, 0, 0), puff=1.0, pinch=.08, cuts=3, edge=.55, button=None):
    """A soft cushion, light on triangles: a subdivided box puffed in the middle, thin and sagging at the
    edges so the corners stand out. w wide (x), h tall (z), t thick (y) before rot (degrees, x y z).
    edge near 1 gives a scatter pillow that closes to a seam all round; button: a tufted button's colour."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    for v in bm.verts:
        x, y, z = v.co.x * 2, v.co.y * 2, v.co.z * 2   # -1..1
        fall = max(.04, (1 - edge * x * x) * (1 - edge * z * z)) ** puff    # fullest in the middle
        v.co = Vector((x * w / 2 * (1 - pinch * (1 - z * z) * .6), y * t / 2 * fall, z * h / 2 * (1 - pinch * (1 - x * x) * .6)))
    m = Matrix.Translation(Vector(c)) @ Matrix.Rotation(math.radians(rot[2]), 4, 'Z') @ Matrix.Rotation(math.radians(rot[1]), 4, 'Y') @ Matrix.Rotation(math.radians(rot[0]), 4, 'X')
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    M.add_bm(bm, col)
    if button:   # pulled in a little, as tufting does
        ell(M, tuple(m @ Vector((0, t / 2 - .004, 0))), (.03, .03, .03), button, 8, 4)

def _upholstered(M, w):
    """Sofa / armchair, w tiles wide, built lean: a base, a back, rolled arms with piped fronts,
    puffy seat and back cushions and little turned feet."""
    for x in (.1, w - .1):
        for y in (.2, .84):
            lathe(M, (x, y, 0), [(.035, 0), (.045, .03), (.03, .09), (.0001, .09)], WOOD_D, 8)
    rbox(M, (w / 2, .52, .19), (w - .08, .74, .2), AQUA_UD, .05, segs=2)                             # the base
    rbox(M, (w / 2, .17, .52), (w - .1, .16, .66), AQUA_UD, .06, segs=2)                             # the back
    cyl(M, (.08, .17, .85), (w - .08, .17, .85), .075, AQUA_U, 12)                                    # a rolled top to the back
    for x in (.1, w - .1):                                                                           # rolled arms
        rbox(M, (x, .53, .37), (.16, .7, .3), AQUA_U, .05, segs=2)
        cyl(M, (x, .16, .56), (x, .9, .56), .095, AQUA_U, 12)
        cyl(M, (x, .9, .56), (x, .915, .56), .075, "#ffffff", 12)                                       # white piping on the arm front
    n = 2 if w > 1.5 else 1
    inner = w - .38
    for k in range(n):
        cx = .19 + inner * (k + .5) / n
        pillow(M, (cx, .56, .36), inner / n - .02, .62, .16, AQUA_UL, rot=(90, 0, 0), puff=.7, pinch=.05)   # seat cushion, lying flat
        pillow(M, (cx, .31, .62), inner / n - .03, .5, .2, AQUA_UL, rot=(-12, 0, 0), pinch=.06)            # back cushion, leaning back

def sofa():
    """A 2 x 1 aqua sofa with rolled arms, puffy cushions and two plump scatter pillows tossed into the corners."""
    M = Model(); _upholstered(M, 2.0)
    pillow(M, (.4, .5, .68), .4, .4, .2, "#ffffff", rot=(-16, 0, 14), puff=.5, pinch=.2, cuts=4, edge=.92)
    pillow(M, (1.6, .5, .68), .4, .4, .2, "#34c759", rot=(-16, 0, -12), puff=.5, pinch=.2, cuts=4, edge=.92)
    return M

def armchair():
    """A 1 x 1 aqua armchair to match the sofa, with a plump white scatter pillow."""
    M = Model(); _upholstered(M, 1.0)
    pillow(M, (.5, .5, .68), .36, .36, .19, "#ffffff", rot=(-16, 0, 8), puff=.5, pinch=.2, cuts=4, edge=.92)
    return M

def coffee_table():
    """A round coffee table: a turned pedestal, a lower shelf with books, a teapot and two cups on top."""
    M = Model()
    lathe(M, (.5, .5, 0), [(.0001, 0), (.3, 0), (.31, .02), (.28, .04), (.0001, .04)], WOOD_D, 32)
    lathe(M, (.5, .5, .04), [(.06, 0), (.08, .04), (.05, .12), (.07, .2), (.045, .3), (.06, .36), (.0001, .36)], WOOD, 18)
    lathe(M, (.5, .5, .2), [(.0001, 0), (.24, 0), (.25, .02), (.0001, .02)], WOOD_L, 28)              # lower shelf
    for k, col in enumerate(("#2a6aa8", "#c0392b", "#e6b52c")):
        rbox(M, (.5, .5, .235 + k * .03), (.2 - k * .02, .14, .028), col, .008, rot=(0, 0, 10 * k))
    lathe(M, (.5, .5, .4), [(.0001, 0), (.4, 0), (.42, .015), (.42, .04), (.4, .05), (.0001, .05)], WOOD_L, 40)
    for (x, y) in ((.38, .62), (.64, .4)):                                                              # cups and saucers
        lathe(M, (x, y, .45), [(.0001, 0), (.06, 0), (.065, .008), (.0001, .008)], "#ffffff", 16)
        lathe(M, (x, y, .455), [(.0001, 0), (.03, 0), (.042, .05), (.038, .05), (.0001, .045)], "#ffffff", 16)
        ell(M, (x, y, .5), (.034, .034, .004), "#8a5a32", 12, 4)
    lathe(M, (.58, .62, .45), [(.0001, 0), (.05, 0), (.08, .04), (.08, .08), (.05, .12), (.02, .13), (.0001, .13)], "#5ab8ff", 20)   # teapot
    ell(M, (.58, .62, .585), (.02, .02, .02), "#ffffff", 10, 6)
    tube(M, [(.65, .62, .5), (.7, .62, .54), (.72, .62, .58)], .012, "#5ab8ff", r_end=.008)
    tube(M, [(.5, .62, .55), (.47, .62, .52), (.5, .62, .48)], .01, "#5ab8ff")
    return M

def dresser():
    """A chest of three drawers with brass knobs; on top a framed photo, a vase of flowers and a jewellery box."""
    M = Model()
    for x in (.1, .9):
        for y in (.18, .78):
            lathe(M, (x, y, 0), [(.04, 0), (.05, .03), (.035, .08), (.0001, .08)], WOOD_D, 12)
    rbox(M, (.5, .48, .45), (.86, .62, .74), WOOD, .03)
    rbox(M, (.5, .48, .84), (.94, .68, .05), WOOD_L, .02)
    for k in range(3):
        z = .22 + k * .22
        rbox(M, (.5, .8, z), (.78, .02, .19), WOOD_L, .015)
        for x in (.3, .7):
            ell(M, (x, .82, z), (.025, .02, .025), "#e6b52c", 12, 8)
    # on top: a photo in a frame, a vase of flowers, a little box
    rbox(M, (.26, .4, .97), (.18, .03, .22), "#e6b52c", .01, rot=(-10, 0, 0))
    rbox(M, (.26, .415, .97), (.14, .02, .18), "#5ab8ff", .004, rot=(-10, 0, 0))
    rbox(M, (.26, .42, .93), (.14, .02, .07), "#34c759", .004, rot=(-10, 0, 0))
    lathe(M, (.62, .45, .865), [(.0001, 0), (.05, 0), (.07, .08), (.04, .16), (.05, .2), (.0001, .19)], "#aee6fb", 18)
    for k, col in enumerate(("#f06a9a", "#ffd84a", "#ffffff", "#8a6ae0")):
        a = k * 1.6
        tube(M, [(.62, .45, 1.04), (.62 + math.cos(a) * .05, .45 + math.sin(a) * .04, 1.15), (.62 + math.cos(a) * .08, .45 + math.sin(a) * .06, 1.24)], .006, "#3a8c44")
        ell(M, (.62 + math.cos(a) * .08, .45 + math.sin(a) * .06, 1.25), (.04, .04, .025), col, 10, 6)
    rbox(M, (.82, .5, .9), (.12, .09, .07), "#c0392b", .02)
    return M

def bookshelf():
    """A tall open bookcase: four shelves of books (each its own size and colour), a plant and a globe on top."""
    M = Model(); r = random.Random(31)
    for x in (.07, .93):                                                                             # an open carcass: sides, back
        rbox(M, (x, .3, 1.08), (.06, .44, 2.04), WOOD_D, .015)
    rbox(M, (.5, .1, 1.08), (.86, .04, 2.0), "#5a3a20", .01, segs=1)
    rbox(M, (.5, .3, 2.13), (.98, .5, .06), WOOD_L, .02)
    rbox(M, (.5, .3, .06), (.96, .48, .12), WOOD, .02)
    rbox(M, (.5, .3, 2.06), (.86, .42, .04), WOOD, .01)
    BOOKS = ["#2a6aa8", "#c0392b", "#3a8c44", "#e6b52c", "#0288d1", "#8a3a8a", "#f4f2ea", "#34c759", "#a85a2a", "#5ab8ff"]
    S = Slabs()   # books as plain boxes batched by colour: hundreds of them stay light; the hidden backs and bottoms are left out
    for k in range(4):
        z = .14 + k * .48
        rbox(M, (.5, .32, z), (.82, .38, .03), WOOD, .008, segs=1)
        x = .12
        while x < .86:
            bw, bh = r.uniform(.035, .07), r.uniform(.26, .4)
            if x + bw > .88: break
            S.add((x + bw / 2, .36, z + .015 + bh / 2), (bw, .26, bh), r.choice(BOOKS), hide=(2, 4))
            S.add((x + bw / 2, .4905, z + .015 + bh * .7), (bw * .8, .002, .02), "#e6b52c", hide=(0, 1, 2, 4, 5))   # a gilt band on the spine
            x += bw + .006
            if r.random() < .08: x += .1   # a gap now and then
    S.flush(M)
    lathe(M, (.28, .32, 2.16), [(.0001, 0), (.06, 0), (.08, .12), (.085, .13), (.0001, .13)], "#c87a4a", 16)
    blobs(M, [('BALL', (.28, .32, 2.38), .1), ('BALL', (.33, .3, 2.43), .07), ('BALL', (.22, .34, 2.42), .07)], "#4a9a3e", res=.015)
    lathe(M, (.72, .32, 2.16), [(.0001, 0), (.05, 0), (.02, .04), (.015, .1), (.0001, .1)], "#e6b52c", 14)
    ell(M, (.72, .32, 2.33), (.09, .09, .09), "#5ab8ff", 20, 12)
    ell(M, (.7, .36, 2.36), (.05, .03, .04), "#34c759", 10, 6)
    tube(M, [(.72, .32, 2.22), (.62, .32, 2.33), (.72, .32, 2.44)], .006, "#e6b52c")
    return M

def wardrobe():
    """A 2 x 1 wardrobe: two raised-panel doors, a moulded cornice, brass handles and bun feet."""
    M = Model()
    for x in (.12, 1.88):
        for y in (.14, .72):
            ell(M, (x, y, .05), (.06, .06, .05), WOOD_D, 12, 8)
    rbox(M, (1, .42, 1.12), (1.9, .62, 2.1), WOOD, .03)
    rbox(M, (1, .42, 2.2), (2.0, .7, .08), WOOD_L, .02)
    rbox(M, (1, .42, 2.27), (1.92, .64, .06), WOOD_D, .02)
    rbox(M, (1, .42, .12), (1.94, .66, .1), WOOD_D, .02)
    for x in (.53, 1.47):
        for (z, h) in ((.68, .9), (1.6, .78)):
            rbox(M, (x, .74, z), (.78, .03, h), WOOD_L, .02)
            rbox(M, (x, .755, z), (.58, .02, h - .2), WOOD, .03)
    rbox(M, (1, .74, 1.15), (.03, .04, 1.98), WOOD_D, .005)
    for x in (.9, 1.1):
        cyl(M, (x, .76, 1.05), (x, .76, 1.35), .014, "#e6b52c", 10)
        for z in (1.05, 1.35):
            cyl(M, (x, .73, z), (x, .77, z), .012, "#e6b52c", 8)
    rbox(M, (1, .45, 2.4), (.5, .4, .2), "#c8a070", .03)                                             # a hatbox on top
    rbox(M, (1, .45, 2.45), (.52, .42, .04), "#5ab8ff", .015)
    return M

def house_plant():
    """A big leafy plant in a glossy aqua pot."""
    M = Model(); r = random.Random(8)
    lathe(M, (.5, .5, 0), [(.0001, 0), (.16, 0), (.2, .06), (.24, .34), (.26, .36), (.25, .4), (.0001, .4)], "#2f9fe0", 32)
    lathe(M, (.5, .5, .2), [(.215, 0), (.235, .12), (.0001, .12)], "#5ab8ff", 32)                    # a paler band: the glaze catching the light
    ell(M, (.42, .62, .27), (.05, .02, .07), "#ffffff", 12, 6)
    lathe(M, (.5, .5, .37), [(.0001, 0), (.23, 0), (.0001, .01)], "#4a3020", 24)
    for k in range(13):   # leaves on arching stems, big and glossy
        a = k * 2.4 + r.uniform(-.2, .2); h = r.uniform(.4, 1.0); reach = r.uniform(.12, .34)
        tip = (.5 + math.cos(a) * reach, .5 + math.sin(a) * reach, .38 + h)
        tube(M, [(.5, .5, .38), (.5 + math.cos(a) * reach * .3, .5 + math.sin(a) * reach * .3, .38 + h * .6), tip], .012, "#3a7a2a", r_end=.007)
        L = r.uniform(.16, .24)
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=6, radius=1)
        bmesh.ops.transform(bm, matrix=Matrix.Translation(tip) @ Matrix.Rotation(a - math.pi / 2, 4, 'Z') @ Matrix.Rotation(math.radians(r.uniform(-30, 10)), 4, 'X') @ Matrix.Translation((0, L * .85, 0)) @ Matrix.Diagonal((L * .5, L, .014, 1)), verts=bm.verts)
        M.add_bm(bm, r.choice(["#3aa04a", "#34c759", "#2e8a3e"]))
        
    return M

def floor_lamp():
    """A brass floor lamp with a pleated cream shade that glows."""
    M = Model(); B = "#c8a040"
    lathe(M, (.5, .5, 0), [(.0001, 0), (.2, 0), (.21, .02), (.16, .05), (.06, .08), (.0001, .08)], B, 28)
    cyl(M, (.5, .5, .08), (.5, .5, 1.5), .018, B, 12)
    for z in (.5, 1.0):
        lathe(M, (.5, .5, z), [(.0001, 0), (.03, 0), (.035, .02), (.03, .04), (.0001, .04)], B, 12)
    lathe(M, (.5, .5, 1.42), [(.0001, 0), (.24, 0), (.15, .32), (.0001, .32)], "#fff3cf", 32, glow=True)
    for k in range(16):   # pleats
        a = math.tau * k / 16
        tube(M, [(.5 + math.cos(a) * .241, .5 + math.sin(a) * .241, 1.42), (.5 + math.cos(a) * .151, .5 + math.sin(a) * .151, 1.74)], .006, "#f0dca0", res=1, segs=4, bev_res=1)
    for z, rr in ((1.42, .245), (1.74, .155)):
        cyl(M, (.5, .5, z - .008), (.5, .5, z + .008), rr, B, 32)
    ell(M, (.5, .5, 1.5), (.04, .04, .06), "#ffffff", 12, 8, glow=True)
    return M

def grandfather_clock():
    """A longcase clock: a hood with a painted face and brass hands, a glazed trunk with a swinging pendulum."""
    M = Model()
    rbox(M, (.5, .45, .2), (.62, .5, .4), WOOD_D, .02)                                              # plinth
    rbox(M, (.5, .45, .95), (.46, .4, 1.1), WOOD, .02)   # trunk
    rbox(M, (.5, .45, 1.72), (.58, .46, .5), WOOD, .03)                                              # hood
    tube(M, [(.2, .45, 2.0), (.35, .45, 2.1), (.5, .45, 2.14), (.65, .45, 2.1), (.8, .45, 2.0)], .05, WOOD_L)   # arched top
    for x in (.24, .76):
        lathe(M, (x, .68, 1.48), [(.025, 0), (.03, .03), (.022, .45), (.03, .48), (.0001, .48)], WOOD_L, 12)
        ell(M, (x, .68, 1.98), (.035, .035, .035), "#e6b52c", 10, 6)
    cyl(M, (.5, .67, 1.74), (.5, .69, 1.74), .19, "#e6b52c", 32)
    cyl(M, (.5, .685, 1.74), (.5, .7, 1.74), .165, "#fbf6e6", 32)
    for k in range(12):
        a = math.tau * k / 12
        rbox(M, (.5 + math.cos(a) * .14, .705, 1.74 + math.sin(a) * .14), (.012, .004, .03), "#2a2020", 0, segs=1, rot=(0, -math.degrees(a) + 90, 0))
    rbox(M, (.5, .71, 1.78), (.012, .004, .1), "#2a2020", 0, segs=1)                                 # hands at ten past ten
    rbox(M, (.55, .712, 1.76), (.1, .004, .012), "#2a2020", 0, segs=1, rot=(0, -25, 0))
    rbox(M, (.5, .655, .95), (.3, .01, .8), "#4e3018", .005, segs=1)                                 # the trunk door: dark inside...
    rbox(M, (.5, .664, .95), (.26, .004, .74), "#aee6fb", 0, segs=1)                                 # ...behind pale glass
    cyl(M, (.5, .67, 1.28), (.5, .67, .82), .008, "#e6b52c", 8)
    cyl(M, (.5, .665, .8), (.5, .69, .8), .08, "#e6b52c", 24)
    ell(M, (.47, .695, .83), (.025, .005, .02), "#ffffff", 8, 4)
    for x in (.33, .67):
        rbox(M, (x, .665, .95), (.03, .03, .8), WOOD_L, .01)
    return M

def painting():
    """A landscape for the wall in a gilt frame: blue sky, sun, green hills, a lake (hung like the deer head)."""
    M = Model(); z0, z1, x0, x1 = 1.15, 1.85, .08, .92
    rbox(M, ((x0 + x1) / 2, .03, (z0 + z1) / 2), (x1 - x0, .04, z1 - z0), "#d8b04a", .015)
    for (a, b, c, d2) in ((x0, x1, z0, z0 + .06), (x0, x1, z1 - .06, z1), (x0, x0 + .06, z0 + .061, z1 - .061), (x1 - .06, x1, z0 + .061, z1 - .061)):
        rbox(M, ((a + b) / 2, .06, (c + d2) / 2), (b - a, .03, d2 - c), "#e6b52c", .012)
    pz, px = (z0 + .07, z1 - .07), (x0 + .07, x1 - .07)
    sky = ["#d0ecfc", "#bde4fa", "#a8dcff", "#93d0f6", "#7ec8ff", "#6abff8", "#5ab8ff"]   # pale at the horizon, deeper up top
    bm = bmesh.new()
    for k, col in enumerate(sky):
        za, zb = pz[0] + (pz[1] - pz[0]) * k / len(sky), pz[0] + (pz[1] - pz[0]) * (k + 1) / len(sky)
        q = bmesh.new(); q.faces.new([q.verts.new(v) for v in ((px[0], .052, za), (px[0], .052, zb), (px[1], .052, zb), (px[1], .052, za))]); q.normal_update()
        for f in q.faces:
            if f.normal.y < 0: f.normal_flip()
        M.add_bm(q, col, smooth=False)
    cyl(M, (.7, .054, 1.66), (.7, .056, 1.66), .06, "#fff2a0", 20)
    for k, (cx, w2, h2, col) in enumerate(((.3, .32, .2, "#7ed67a"), (.7, .36, .16, "#34c759"), (.5, .4, .1, "#2e9a4a"))):   # three rolling hills, nearer ones lower and darker
        pts = [(cx + w2 * math.cos(t), h2 * math.sin(t)) for t in [math.pi * q / 20 for q in range(21)]]
        pts = [(min(px[1], max(px[0], x)), z) for (x, z) in pts]
        bm = bmesh.new(); bm.faces.new([bm.verts.new((x, .056 + k * .002, pz[0] + z)) for (x, z) in pts]); bm.normal_update()
        for f in bm.faces:
            if f.normal.y < 0: f.normal_flip()
        M.add_bm(bm, col, smooth=False)
    rbox(M, (.42, .063, pz[0] + .03), (.3, .002, .04), "#0288d1", .01, segs=1)                       # a lake
    return M

def aquarium():
    """A 2 x 1 fish tank on a wooden stand: glowing aqua water, sand, weed, rocks, fish and rising bubbles."""
    M = Model(); r = random.Random(5)
    rbox(M, (1, .5, .3), (1.9, .7, .6), WOOD, .03)
    for x in (.53, 1.47):
        rbox(M, (x, .86, .3), (.8, .02, .46), WOOD_L, .02)
        ell(M, (x + (.3 if x < 1 else -.3), .88, .3), (.025, .02, .025), "#e6b52c", 10, 6)
    rbox(M, (1, .5, .62), (1.96, .76, .04), WOOD_L, .015)
    x0, x1, y0, y1, z0, z1 = .1, 1.9, .2, .8, .64, 1.36
    rbox(M, (1, .5, (z0 + z1) / 2 - .02), (x1 - x0 - .04, y1 - y0 - .04, z1 - z0 - .08), "#3ab8f0", .01, segs=1, glow=True)    # the water
    rbox(M, (1, .5, z0 + .05), (x1 - x0 - .04, y1 - y0 - .04, .1), "#f2dcae", .01, segs=1)             # sand
    for x in (x0, x1):   # the black frame: corner posts, top and bottom rims
        for y in (y0, y1):
            rbox(M, (x, y, (z0 + z1) / 2), (.03, .03, z1 - z0), "#1a1c20", .006, segs=1)
    for z in (z0, z1):
        rbox(M, (1, y0, z), (x1 - x0, .03, .03), "#1a1c20", .006, segs=1); rbox(M, (1, y1, z), (x1 - x0, .03, .03), "#1a1c20", .006, segs=1)
        rbox(M, (x0, .5, z), (.03, y1 - y0, .03), "#1a1c20", .006, segs=1); rbox(M, (x1, .5, z), (.03, y1 - y0, .03), "#1a1c20", .006, segs=1)
    rbox(M, (1, .5, z1 + .03), (x1 - x0 + .04, y1 - y0 + .04, .04), "#1a1c20", .01)                     # lid
    for (gx, gw) in ((.3, .025), (.36, .012)):                                                       # glints on the glass
        rbox(M, (gx, .805, 1.06), (gw, .002, .5), "#e8f8ff", 0, segs=1, rot=(0, -20, 0))
    yf = y1 - .005   # everything in the tank sits against the front glass, so it shows over the glowing water
    for (x, h) in ((.3, .5), (.42, .36), (1.62, .55), (1.75, .4), (1.0, .3)):   # weed
        tube(M, [(x, yf, z0 + .08), (x + .04, yf, z0 + h * .5), (x - .02, yf, z0 + h)], .025, "#34c759", r_end=.01)
        tube(M, [(x + .03, yf, z0 + .08), (x + .08, yf, z0 + h * .4), (x + .06, yf, z0 + h * .75)], .018, "#2e9a4a", r_end=.008)
    for (x, s) in ((.7, .09), (1.3, .12), (1.42, .07)):   # rocks
        ell(M, (x, yf - .02, z0 + .1), (s * 1.3, .05, s), "#8a8680", 14, 8)
    for (x, z, col, fin, d) in ((.65, 1.05, "#ff8a2a", "#ffffff", 1), (1.2, 1.18, "#ffd84a", "#0288d1", -1), (1.5, .92, "#ff5a8a", "#ffd84a", 1), (.9, .85, "#ff8a2a", "#ffffff", -1)):
        ell(M, (x, yf + .01, z), (.07, .015, .045), col, 16, 8)
        bm = bmesh.new(); v = [bm.verts.new(p) for p in ((x - d * .06, yf + .012, z), (x - d * .13, yf + .012, z + .045), (x - d * .13, yf + .012, z - .045))]
        bm.faces.new(v); M.add_bm(bm, col, smooth=False)
        ell(M, (x + d * .02, yf + .024, z + .002), (.016, .004, .012), fin, 8, 4)
        ell(M, (x + d * .04, yf + .026, z + .01), (.01, .004, .01), "#141010", 8, 4)
    for k in range(14):   # bubbles rising from a little air stone
        x, z = 1.62 + r.uniform(-.03, .03), z0 + .15 + k * .085
        ell(M, (x + math.sin(k) * .02, yf + .015, z), (.012 + k * .001, .004, .012 + k * .001), "#e8f8ff", 10, 4)
    return M

def piano():
    M = Model()
    walnut, ebony, brass = "#62332b", "#29202a", "#f4c56a"
    rbox(M, (1, .32, .67), (1.8, .48, 1.34), walnut, .04)
    rbox(M, (1, .32, 1.36), (1.9, .55, .085), ebony, .024)
    for x in (.46, 1, 1.54):
        rbox(M, (x, .565, 1.07), (.51, .04, .38), WOOD_D, .018)
        rbox(M, (x, .59, 1.07), (.46, .03, .33), walnut, .012)
    for x in (.16, 1.84):
        cyl(M, (x, .8, .04), (x, .8, .68), .05, walnut, r2=.072)
        rbox(M, (x, .52, .05), (.17, .86, .1), ebony, .025)
    for x in (.9, 1, 1.1):
        rbox(M, (x, .65, .09), (.06, .21, .035), brass, .014)
    rbox(M, (1, .71, .7), (1.81, .41, .14), ebony, .025)
    rbox(M, (1, .58, .86), (1.76, .04, .025), brass, .01)
    for i in range(28):
        x = .19 + .06 * i
        rbox(M, (x, .742, .785), (.057, .32, .034), "#fff6df", .004)
        if i % 7 not in (2, 6):
            rbox(M, (x + .03, .69, .817), (.036, .19, .031), ebony, .004)
    return M


def ottoman():
    M = Model()
    lathe(M, (.5, .5, 0), [(.29, 0), (.3, .08), (.39, .11), (.4, .29), (.36, .33)], "#703659", 32)
    for h in (.1, .3):
        cyl(M, (.5, .5, h), (.5, .5, h + .025), .407, "#edbf75", 32)
    lathe(M, (.5, .5, .32), [(.38, 0), (.42, .03), (.42, .08), (.37, .13), (.18, .15), (.001, .13)], "#ca5e87", 32)
    ell(M, (.5, .5, .453), (.044, .044, .013), "#853456")
    return M


def writing_desk():
    M = Model()
    for x in (.16, 1.84):
        for y in (.23, .77):
            cyl(M, (x, y, 0), (x, y, .72), .045, WOOD_D, r2=.07)
    rbox(M, (1, .5, .75), (1.9, .82, .09), WOOD_L, .028)
    rbox(M, (1.55, .5, .46), (.53, .66, .54), WOOD_D, .02)
    for z in (.33, .58):
        rbox(M, (1.55, .84, z), (.48, .06, .22), WOOD, .015)
        ell(M, (1.55, .89, z), (.044, .032, .044), "#edb546")
    rbox(M, (.73, .5, .8), (.96, .62, .018), "#256056", .008)
    for i in range(3):
        rbox(M, (.69, .5, .815 + i * .008), (.33, .41, .008), "#fff4d9", .003, rot=(0, 0, 8 * i))
    cyl(M, (1.55, .34, .79), (1.55, .34, .99), .09, "#326a94")
    for i, color in enumerate(("#dc6351", "#ffd449", "#61b48a")):
        cyl(M, (1.55, .34, .96), (1.46 + i * .09, .34, 1.14 + .04 * (i % 2)), .015, color)
    return M


def nightstand():
    M = Model()
    for z in (.1, .61):
        rbox(M, (.5, .5, z), (.8, .69, .08), WOOD_L, .02)
    for x in (.17, .83):
        rbox(M, (x, .5, .29), (.075, .6, .58), WOOD_D, .015)
    for i, color in enumerate(("#316b85", "#bc4940", "#edad44")):
        rbox(M, (.47, .52, .17 + .06 * i), (.39, .47, .058), color, .008, rot=(0, 0, i * 5))
    rbox(M, (.5, .5, .46), (.61, .63, .21), WOOD, .02)
    ell(M, (.5, .84, .46), (.04, .04, .04), "#eabb63")
    lathe(M, (.5, .5, .65), [(.12, 0), (.14, .075), (.04, .17), (.03, .29)], "#298b97")
    cyl(M, (.5, .5, .88), (.5, .5, 1.13), .23, "#ffe6aa", 24, r2=.14, glow=True)
    return M


# Stylised props. Draw profiles in the inventory view and turn them into the hand rig's space.
def silhouette(M, points, width, colour, bevel=.01, offset=0, grain=False):
    def walnut(c, n):
        wave = c.y * 130 + 2 * math.sin(10 * c.z + c.y * 18) + 3 * c.x
        return _shade(colour, 1 + .12 * math.sin(wave) + .04 * math.cos(wave * 2))
    side_body(M, [(y, -x) for x, y in points], width / 2, colour, bev=bevel,
              segs=2, at=offset, colorfn=walnut if grain else None, dense=.049 if grain else None)


def salvage_arm(kind):
    """The original three colourways, with layered armour and individual emblems."""
    M = Model()
    dark, alloy = "#252c3c", "#536176"
    paint, rim, light = {
        "comet": ("#167d90", "#49a8b6", "#7efbff"),
        "cinder": ("#aa3927", "#e66636", "#ffbb4a"),
        "arc": ("#684198", "#9565c5", "#d5ff81"),
    }[kind]
    silhouette(M, [(-.5, .074), (-.11, .072), (.01, -.06), (-.29, -.102), (-.48, -.16)],
               .129, dark, .018)
    silhouette(M, [(-.51, .077), (-.34, .077), (-.39, -.147), (-.51, -.179)],
               .151, paint, .013)
    rbox(M, (0, -.046, .508), (.16, .267, .038), dark, .013)
    rbox(M, (0, .07, .27), (.14, .042, .245), alloy, .015)
    rbox(M, (0, 0, -.124), (.157, .202, .59), dark, .03)
    silhouette(M, [(-.16, .06), (-.09, .134), (.292, .134), (.403, .045),
                   (.352, -.083), (.181, -.121), (-.096, -.107)], .18, paint, .02)
    for s in (-1, 1):
        silhouette(M, [(-.073, .093), (.268, .093), (.326, .043), (.011, .043)],
                   .014, rim, .005, .093 * s)
        for i in range(3):
            rbox(M, (.093 * s, -.027, -.09 - .049 * i), (.02, .077, .027),
                 dark, .006, rot=(-25, 0, 0))
        for x in (.44, -.29):
            ell(M, (.089 * s, -.035, x), (.012, .018, .018), "#b9bace", 8, 4)
    tube(M, [(0, -.086, .026), (0, -.2, -.025), (0, -.186, -.12), (0, -.093, -.16)], .016, alloy)
    if kind == "comet":
        cyl(M, (0, 0, -.32), (0, 0, -.96), .059, dark)
        rbox(M, (0, .16, -.117), (.1, .082, .272), dark, .019)
        silhouette(M, [(-.1, .18), (-.018, .258), (.294, .258), (.273, .157), (-.058, .157)],
                   .128, alloy, .016)
        rbox(M, (0, .208, -.287), (.101, .065, .022), light, .008, glow=True)
        rbox(M, (0, 0, -.557), (.135, .15, .403), paint, .033)
        cyl(M, (0, 0, -.846), (0, 0, -.955), .079, alloy, 10, .009)
        for s in (-1, 1):
            silhouette(M, [(-.455, .035), (-.381, .029), (-.465, -.101), (-.43, -.019)],
                       .01, light, .002, .079 * s)
    elif kind == "cinder":
        cyl(M, (0, 0, -.32), (0, 0, -.727), .12, dark, 10, .01, r2=.177)
        cyl(M, (0, 0, -.674), (0, 0, -.74), .202, paint, 10, .009)
        cyl(M, (0, 0, -.74), (0, 0, -.746), .154, dark, 10, .001)
        for s in (-1, 1):
            for j in range(2):
                rbox(M, (s * .078, -.04, .413 + .046 * j), (.01, .119, .022), rim, .004,
                     rot=(17, 0, 0))
    else:
        cyl(M, (0, 0, -.32), (0, 0, -.81), .076, dark)
        cyl(M, (0, 0, -.707), (0, 0, -.8), .09, alloy, 12, .013)
        cyl(M, (-.127, .1, -.23), (.127, .1, -.23), .16, dark)
        for s in (-1, 1):
            for x, r, col in ((.13, .138, rim), (.139, .115, dark), (.147, .089, light), (.155, .042, alloy)):
                cyl(M, (s * (x - .013), .1, -.23), (s * x, .1, -.23), r, col, 16, .003, glow=col == light)
            for j in range(5):
                a = j * math.tau / 5
                ell(M, (s * .131, .1 + .125 * math.cos(a), -.23 + .125 * math.sin(a)),
                    (.006, .01, .01), dark, 8, 4)
    for i in range(3):
        z = -.42 - .116 * i
        radius = .152 + i * .016 if kind == "cinder" else .113 - .007 * i
        cyl(M, (0, 0, z + .018), (0, 0, z - .05), radius, alloy, 12, .007)
        cyl(M, (0, 0, z), (0, 0, z - .033), radius + .006, light, 12, .004, glow=True)
    return M


def sniper_rifle():
    M = Model()
    blue, iron, gold = "#343d45", "#1c2228", "#c69648"
    silhouette(M, [(-.55, .035), (-.23, .043), (-.13, -.021), (-.04, .04), (.53, .04),
                   (.58, .005), (.55, -.047), (.14, -.08), (.06, -.073), (-.07, -.108),
                   (-.13, -.1), (-.24, -.15), (-.55, -.23)], .135, "#924f2b", .024, grain=True)
    rbox(M, (0, -.097, .556), (.151, .278, .045), iron, .014)
    rbox(M, (0, -.097, .525), (.14, .264, .014), gold, .004)
    cyl(M, (0, .061, .048), (0, .061, -.96), .044, blue, 16, .004, r2=.031)
    cyl(M, (0, .061, -.963), (0, .061, -.967), .019, "#101214", 12, 0)
    rbox(M, (0, .049, -.135), (.13, .109, .37), iron, .018)
    for x in (.04, .246):
        rbox(M, (0, .136, -x), (.078, .114, .057), blue, .009)
        cyl(M, (0, .192, -x + .023), (0, .192, -x - .023), .066, iron, 16, .004)
    cyl(M, (0, .192, .126), (0, .192, -.457), .046, blue)
    cyl(M, (0, .192, .141), (0, .192, .021), .065, iron, 16, .008)
    cyl(M, (0, .192, -.29), (0, .192, -.43), .047, blue, r2=.086)
    cyl(M, (0, .192, -.42), (0, .192, -.492), .087, iron, 20, .005)
    cyl(M, (0, .192, -.431), (0, .192, -.446), .089, gold, 20, .002)
    cyl(M, (0, .192, -.492), (0, .192, -.494), .065, "#48636c", 18, 0)
    cyl(M, (0, .217, -.139), (0, .271, -.139), .045, iron, 12, .005)
    for side in (-1, 1):
        ell(M, (.066 * side, -.087, .388), (.01, .038, .055), gold, 12, 6)
        ell(M, (.071 * side, -.087, .388), (.01, .029, .042), "#623420", 12, 6)
        rbox(M, (.066 * side, .045, -.156), (.012, .034, .144), "#858883", .005)
    tube(M, [(0, -.062, -.01), (0, -.151, -.024), (0, -.152, -.126), (0, -.071, -.15)], .012, iron)
    return M


def service_pistol():
    """Two-tone sidearm with ivory stripes and a brass medallion."""
    M = Model()
    ink, nickel, gold = "#272931", "#969b9c", "#dfb367"
    silhouette(M, [(-.146, .14), (.429, .14), (.429, .035), (.167, .015),
                   (.075, -.041), (-.008, -.237), (-.174, -.215), (-.105, .013),
                   (-.165, .044)], .132, ink, .016)
    silhouette(M, [(-.127, .102), (-.127, .196), (-.089, .235), (.446, .235),
                   (.482, .192), (.482, .098)], .144, nickel, .012)
    rbox(M, (0, .227, -.17), (.107, .024, .512), "#545965", .007)
    for x in (-.066, .424):
        rbox(M, (0, .254, -x), (.055, .049, .048), ink, .007)
    rbox(M, (0, -.22, .088), (.145, .047, .182), ink, .01, rot=(7, 0, 0))
    for s in (-1, 1):
        silhouette(M, [(-.065, .025), (.058, .006), (-.015, -.192), (-.141, -.178)],
                   .028, "#8b492e", .011, .067 * s, grain=True)
        for j in range(5):
            rbox(M, (.072 * s, .166, .085 - j * .027), (.012, .089, .014), "#454b56", .003, rot=(13, 0, 0))
        rbox(M, (.073 * s, .155, -.213), (.009, .014, .23), "#efe7cd", .003)
        ell(M, (.081 * s, -.105, .051), (.014, .033, .033), gold, 12, 6)
    tube(M, [(0, -.025, -.06), (0, -.092, -.106), (0, -.085, -.225), (0, .039, -.254)], .016, ink)
    return M


def compact_smg():
    M = Model()
    charcoal, steel, olive = "#22282b", "#4d575d", "#737755"
    # Open triangular profile and a canvas cheek pad.
    for y in (-.164, .071):
        cyl(M, (0, y, .422), (0, .044, .064), .026, steel, 10, .005)
    rbox(M, (0, -.048, .426), (.112, .297, .063), charcoal, .02)
    rbox(M, (0, .065, .29), (.102, .089, .217), olive, .024)
    silhouette(M, [(-.115, .066), (-.07, .135), (.388, .135), (.471, .088), (.47, -.052),
                   (.362, -.111), (.004, -.111), (-.11, -.055)], .179, charcoal, .019)
    rbox(M, (0, .078, -.187), (.187, .139, .528), steel, .025)
    for x in (-.032, .411):
        rbox(M, (0, .161, -x), (.118, .086, .067), charcoal, .014)
    silhouette(M, [(-.052, -.061), (.084, -.056), (.022, -.32), (-.119, -.31)], .107, olive, .016)
    silhouette(M, [(.228, -.058), (.354, -.052), (.381, -.282), (.438, -.455),
                   (.312, -.487), (.242, -.29)], .114, steel, .012)
    rbox(M, (0, -.454, -.37), (.124, .046, .152), charcoal, .008, rot=(-15, 0, 0))
    for side in (-1, 1):
        for x in (.268, .313):
            rbox(M, (.057 * side, -.207, -x), (.012, .18, .015), charcoal, .004, rot=(6, 0, 0))
        rbox(M, (.093 * side, .076, -.139), (.012, .04, .26), charcoal, .005)
        for x in (.31, .352, .394):
            rbox(M, (.093 * side, .072, -x), (.011, .076, .018), charcoal, .005)
    tube(M, [(0, -.085, -.05), (0, -.19, -.081), (0, -.189, -.19), (0, -.08, -.244)], .013, charcoal)
    cyl(M, (0, .055, -.415), (0, .055, -.81), .054, charcoal, 16, .006)
    rbox(M, (0, .025, -.545), (.17, .185, .23), olive, .043)
    for i in range(4):
        rbox(M, (0, .019, -.48 - i * .044), (.179, .189, .015), "#50553d", .007)
    cyl(M, (0, .055, -.733), (0, .055, -.811), .066, steel, 14, .007)
    cyl(M, (0, .055, -.811), (0, .055, -.813), .039, "#111419", 14, 0)
    return M


FURNITURE_BUILD = {"piano": piano, "ottoman": ottoman, "nightstand": nightstand, "writing_desk": writing_desk,
                   "sofa": sofa, "armchair": armchair, "coffee_table": coffee_table, "dresser": dresser, "bookshelf": bookshelf, "wardrobe": wardrobe,
                   "house_plant": house_plant, "floor_lamp": floor_lamp, "grandfather_clock": grandfather_clock, "painting": painting, "aquarium": aquarium}

DECOR_BUILD = {}
for _dz in PAPERS:
    DECOR_BUILD["swatch_wall_" + _dz] = lambda _dz=_dz: swatch_wall(_dz)
    for _rm in ROOMS: DECOR_BUILD["paper_%s_%s" % (_dz, _rm)] = lambda _dz=_dz, _rm=_rm: wallpaper(_dz, _rm)
for _dz in FLOORS:
    DECOR_BUILD["swatch_floor_" + _dz] = lambda _dz=_dz: swatch_floor(_dz)
    for _rm in ROOMS: DECOR_BUILD["floor_%s_%s" % (_dz, _rm)] = lambda _dz=_dz, _rm=_rm: floor_skin(_dz, _rm)

# ---------------------------------------------------------------- Starlit Dreams: the 1980s mall
# Glossy white and pastel plastics, chrome, and neon (glow parts, drawn unlit so they shine in the dim mall).
NEON_P, NEON_C, NEON_V, NEON_Y, NEON_G = "#ff4fd8", "#3fe8ff", "#9a7bff", "#ffe14a", "#7dff7a"
MALL_W, MALL_CH, MALL_DK, MALL_PK, MALL_TL = "#f4f2f8", "#c9ccd8", "#22202c", "#ff9ad8", "#2ad4c8"

def gtube(M, pts, r, col, glow=False, res=3, segs=10):
    """A round tube along points; glow=True for neon."""
    cu = bpy.data.curves.new("c", 'CURVE')
    cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 2; cu.resolution_u = res; cu.use_fill_caps = True
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for k, p in enumerate(pts):
        bp = sp.bezier_points[k]; bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    ob = bpy.data.objects.new("c", cu); SCENE.collection.objects.link(ob)
    M.add_object(ob, col, glow)

def poly(M, pts, col, glow=False):
    """One flat face through the points (both sides are drawn)."""
    bm = bmesh.new(); vs = [bm.verts.new(p) for p in pts]; bm.faces.new(vs)
    M.add_bm(bm, col, glow, smooth=False)

def prism2(M, pts2, y0, y1, col, glow=False, axis="y"):
    """A flat shape in the x-z plane (pts2 = [(x, z)]) pushed out from y0 to y1."""
    bm = bmesh.new()
    a = [bm.verts.new((x, y0, z)) for x, z in pts2]; b = [bm.verts.new((x, y1, z)) for x, z in pts2]
    bm.faces.new(a); bm.faces.new(list(reversed(b)))
    for k in range(len(pts2)):
        j = (k + 1) % len(pts2); bm.faces.new((a[k], b[k], b[j], a[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    M.add_bm(bm, col, glow, smooth=False)

def trefoil(M, cx, cz, r, y, col_bg="#ffd21a", col_fg="#141414", glow=False):
    """The radiation warning sign on a front face at depth y (facing +y): a yellow disc, three black blades, a hub."""
    disc = [(cx + math.cos(a) * r, cz + math.sin(a) * r) for a in [k * math.tau / 32 for k in range(32)]]
    prism2(M, disc, y, y + .012, col_bg, glow)
    for k in range(3):
        a0 = math.radians(90 + k * 120 - 30); a1 = math.radians(90 + k * 120 + 30)
        pts = [(cx + math.cos(a0 + (a1 - a0) * i / 8) * r * .86, cz + math.sin(a0 + (a1 - a0) * i / 8) * r * .86) for i in range(9)]
        pts += [(cx + math.cos(a1 - (a1 - a0) * i / 8) * r * .3, cz + math.sin(a1 - (a1 - a0) * i / 8) * r * .3) for i in range(9)]
        prism2(M, pts, y + .01, y + .02, col_fg)
    hub = [(cx + math.cos(a) * r * .17, cz + math.sin(a) * r * .17) for a in [k * math.tau / 16 for k in range(16)]]
    prism2(M, hub, y + .01, y + .02, col_fg)

def mall_escalator():
    M = Model()
    # 2 tiles wide, 7 long, climbing 1.8 tiles towards -y: grooved steel steps with yellow edges between glass
    # balustrades on white skirts, black rubber handrails, a pink neon strip under each rail and comb plates at both ends
    n, H, L = 16, 1.8, 7.0
    run = L - 1.2
    for i in range(n):
        y = L / 2 - .6 - (i + .5) * run / n
        z = (i + 1) * H / n
        rbox(M, (0, y, z - .04), (1.62, run / n + .01, .08), "#5a5c66", b=.01, segs=1)
        rbox(M, (0, y + run / n / 2 - .02, z - .005), (1.62, .03, .012), NEON_Y, b=.004, segs=1)
        rbox(M, (0, y + run / n / 2 - .01, z - .1), (1.6, .02, .14), "#3a3c44", b=.004, segs=1)
    rbox(M, (0, L / 2 - .3, .02), (1.7, .6, .04), "#b8bcc8", b=.01, segs=1)          # comb plates
    rbox(M, (0, -L / 2 + .3, H + .02), (1.7, .6, .04), "#b8bcc8", b=.01, segs=1)
    for x in (-.93, .93):
        prof = [(L / 2 + .02, 0), (L / 2 + .02, .4), (L / 2 - .6, .4), (-L / 2 + .6, H + .4), (-L / 2 - .02, H + .4), (-L / 2 - .02, H - .05), (L / 2 - 1.2, -.05)]
        bm = bmesh.new()
        a = [bm.verts.new((x - .07, y, z)) for y, z in prof]; b = [bm.verts.new((x + .07, y, z)) for y, z in prof]
        bm.faces.new(a); bm.faces.new(list(reversed(b)))
        for k in range(len(prof)):
            j = (k + 1) % len(prof); bm.faces.new((a[k], b[k], b[j], a[j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        M.add_bm(bm, MALL_W, smooth=False)
        gl = [(L / 2 - .25, .42), (L / 2 - .25, 1.02), (L / 2 - .7, 1.02), (-L / 2 + .7, H + 1.02), (-L / 2 + .25, H + 1.02), (-L / 2 + .25, H + .42), (-L / 2 + .7, H + .42), (L / 2 - .7, .42)]
        poly(M, [(x, y, z) for y, z in gl], "#bfefff")
        gtube(M, [(x, L / 2 - .2, 1.06), (x, L / 2 - .7, 1.06), (x, -L / 2 + .7, H + 1.06), (x, -L / 2 + .2, H + 1.06)], .045, "#141418", res=4, segs=10)
        gtube(M, [(x * .97, L / 2 - .1, .36), (x * .97, L / 2 - .6, .36), (x * .97, -L / 2 + .6, H + .36), (x * .97, -L / 2 + .1, H + .36)], .022, NEON_P, glow=True, res=4, segs=8)
    return M

def frond(M, base, ang, L, droop, w, col, col2):
    """A palm frond: a creased, tapering blade arching out and drooping, with a darker midrib."""
    bm = bmesh.new(); prev = None; n = 9
    dx, dy = math.cos(ang), math.sin(ang)
    for i in range(n + 1):
        t = i / n
        r = L * t; z = base[2] + math.sin(t * math.pi * .8) * L * .32 - t * t * droop
        cx, cy = base[0] + dx * r, base[1] + dy * r
        hw = w * math.sin(min(1, t * 1.6 + .05) * math.pi / 2) * (1 - t * .85)
        px, py = -dy * hw, dx * hw
        row = [bm.verts.new((cx + px, cy + py, z - hw * .35)), bm.verts.new((cx, cy, z + .01)), bm.verts.new((cx - px, cy - py, z - hw * .35))]
        if prev:
            bm.faces.new((prev[0], prev[1], row[1], row[0])); bm.faces.new((prev[1], prev[2], row[2], row[1]))
        prev = row
    M.add_bm(bm, col, smooth=True)

def palm(M, h, lean=(.08, .04), fronds=10):
    lathe(M, (0, 0, 0), [(.3, 0), (.38, .02), (.4, .38), (.36, .42), (.3, .42)], MALL_W, 22)                # planter
    lathe(M, (0, 0, 0), [(.401, .16), (.402, .24)], MALL_TL, 22)
    cyl(M, (0, 0, .36), (0, 0, .4), .33, "#5a4030", segs=18)                                                     # soil
    top = (lean[0], lean[1], h)
    rings = 9
    for i in range(rings):   # the trunk in rough rings, thinning upwards
        t0, t1 = i / rings, (i + 1) / rings
        a = (lean[0] * t0 * t0, lean[1] * t0 * t0, .38 + (h - .38) * t0); b = (lean[0] * t1 * t1, lean[1] * t1 * t1, .38 + (h - .38) * t1)
        cyl(M, a, b, .085 - .03 * t0, "#8a6a48" if i % 2 else "#7a5a3c", segs=10, r2=.075 - .03 * t1)
    for k in range(fronds):
        a = k * math.tau / fronds + (k % 2) * .2
        frond(M, top, a, .95 + (k % 3) * .12, .5 + (k % 2) * .2, .22, "#3aa84a" if k % 2 else "#2e9440", "#1e6a2a")
    for k in range(3):
        ell(M, (top[0] + math.cos(k * 2.1) * .08, top[1] + math.sin(k * 2.1) * .08, h - .1), (.06, .06, .07), "#6a4a2a", 10, 6)
    return M

def mall_palm():
    return palm(Model(), 2.1)

def mall_palm_tall():
    return palm(Model(), 3.5, (.12, -.06), 12)

def mall_fountain():
    M = Model()
    # 4 x 4: a wide round basin of white glossy tile with an aqua band, a pink neon ring round the lip,
    # a two-tier centre and glowing jets of water
    lathe(M, (0, 0, 0), [(1.6, 0), (1.85, 0), (1.9, .05), (1.9, .42), (1.82, .46), (1.7, .46), (1.68, .2), (.0001, .2)], MALL_W, 40)
    lathe(M, (0, 0, 0), [(1.905, .14), (1.906, .28)], MALL_TL, 40)
    poly(M, [(math.cos(a) * 1.69, math.sin(a) * 1.69, .34) for a in [k * math.tau / 40 for k in range(40)]], "#5ad0f0")   # water
    lathe(M, (0, 0, 0), [(1.83, .47), (1.86, .47)], MALL_W, 40)
    gtube(M, [(math.cos(a) * 1.78, math.sin(a) * 1.78, .5) for a in [k * math.tau / 24 for k in range(25)]], .028, NEON_P, glow=True, res=2, segs=8)
    lathe(M, (0, 0, 0), [(.3, .3), (.24, .4), (.18, .8), (.6, .85), (.7, .95), (.66, 1.0), (.2, 1.0), (.12, 1.1), (.1, 1.5), (.3, 1.55), (.34, 1.62), (.0001, 1.62)], MALL_W, 28)
    poly(M, [(math.cos(a) * .62, math.sin(a) * .62, .98) for a in [k * math.tau / 28 for k in range(28)]], "#7fe0ff")
    for k in range(8):   # arcs of water from the top bowl
        a = k * math.tau / 8
        gtube(M, [(math.cos(a) * .3, math.sin(a) * .3, 1.6), (math.cos(a) * .7, math.sin(a) * .7, 1.75), (math.cos(a) * 1.1, math.sin(a) * 1.1, .9), (math.cos(a) * 1.25, math.sin(a) * 1.25, .34)],
              .022, "#cff6ff", glow=True, res=4, segs=6)
    cyl(M, (0, 0, 1.6), (0, 0, 2.15), .03, "#e6fbff", segs=8, glow=True)
    ell(M, (0, 0, 2.18), (.08, .08, .06), "#ffffff", 10, 6, glow=True)
    return M

def mall_bench():
    M = Model()
    for x in (-.8, .8):
        rbox(M, (x, 0, .2), (.08, .46, .4), MALL_W, b=.03)
        rbox(M, (x, -.2, .55), (.08, .08, .4), MALL_W, b=.03)
    for i, y in enumerate((-.15, -.04, .07, .18)):
        rbox(M, (0, y, .42), (1.8, .09, .04), "#d0905a" if i % 2 else "#c0804a", b=.015)
    for z in (.6, .72):
        rbox(M, (0, -.22, z), (1.8, .03, .08), "#c0804a", b=.012)
    return M

def mall_pillar():
    M = Model()
    # a white column on a black tiled base with yellow corner tiles and a yellow neon ring
    rbox(M, (0, 0, .3), (.62, .62, .6), "#1c1c26", b=.03)
    for sx in (-1, 1):
        for sy in (-1, 1):
            rbox(M, (sx * .27, sy * .27, .58), (.1, .1, .05), NEON_Y, b=.01)
    lathe(M, (0, 0, 0), [(.26, .6), (.24, .66), (.22, .7), (.22, 2.2), (.0001, 2.2)], MALL_W, 22)
    lathe(M, (0, 0, 0), [(.235, 1.24), (.25, 1.27), (.25, 1.33), (.235, 1.36)], "#ffd84a", 22, glow=True)
    lathe(M, (0, 0, 0), [(.0001, 2.0), (.36, 2.0), (.38, 2.06), (.0001, 2.1)], NEON_Y, 22, glow=True)
    return M

def mall_kiosk():
    M = Model()
    # a food stall: a pink and white counter with a chrome rail, a glass sneeze guard, a glowing menu board
    rbox(M, (0, .15, .45), (2.8, .6, .9), MALL_W, b=.06)
    rbox(M, (0, .46, .3), (2.82, .02, .14), MALL_PK, b=.01)
    rbox(M, (0, .15, .92), (2.9, .7, .05), MALL_TL, b=.02)
    gtube(M, [(-1.4, .5, .7), (1.4, .5, .7)], .02, MALL_CH, res=1)
    poly(M, [(-1.3, .4, .95), (1.3, .4, .95), (1.3, .3, 1.25), (-1.3, .3, 1.25)], "#d8f6ff")
    rbox(M, (0, -.38, 1.2), (2.7, .1, 1.0), "#2a2438", b=.03)
    for i, col in enumerate((NEON_P, NEON_C, NEON_Y)):
        rbox(M, (-.9 + i * .9, -.32, 1.3), (.78, .02, .5), col, b=.01, glow=True)
    for x in (-1, 0, 1):
        cyl(M, (x * 1.1, .2, .95), (x * 1.1, .2, 1.05), .08, "#d8d0c0", segs=12)
    return M

def mall_table():
    M = Model()
    # a round white food court table and four white plastic chairs
    cyl(M, (0, 0, 0), (0, 0, .03), .3, MALL_W, segs=20)
    cyl(M, (0, 0, .03), (0, 0, .7), .04, MALL_CH, segs=10)
    cyl(M, (0, 0, .7), (0, 0, .75), .55, MALL_W, segs=28, bev=.02)
    for k in range(4):
        a = k * math.tau / 4 + math.pi / 4
        cx, cy = math.cos(a) * .78, math.sin(a) * .78
        rot = math.degrees(a) + 90
        rbox(M, (cx, cy, .42), (.4, .38, .05), MALL_W, b=.02, rot=(0, 0, rot))
        bx, by = math.cos(a) * .96, math.sin(a) * .96
        rbox(M, (bx, by, .65), (.4, .05, .4), MALL_W, b=.02, rot=(0, 0, rot))
        for lx, ly in ((-.16, -.15), (.16, -.15), (-.16, .15), (.16, .15)):
            c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
            cyl(M, (cx + lx * c - ly * s, cy + lx * s + ly * c, 0), (cx + lx * c - ly * s, cy + lx * s + ly * c, .42), .02, MALL_W, segs=6)
    return M

def mall_trash():
    M = Model()
    lathe(M, (0, 0, 0), [(.2, 0), (.22, .05), (.22, .7), (.24, .72), (.24, .78), (.0001, .82)], "#e8dcc8", 18)
    lathe(M, (0, 0, 0), [(.221, .3), (.222, .42)], MALL_TL, 18)
    rbox(M, (0, .2, .7), (.18, .06, .06), "#2a2a30", b=.01)
    return M

def mall_arcade(v):
    M = Model()
    body, art, scr, mq = [("#5a3ab0", NEON_P, "#3a8aff", NEON_Y), ("#1a8a9a", NEON_Y, "#ff4a8a", NEON_C), ("#c0303a", NEON_C, "#5aff7a", NEON_P)][v]
    # an upright cabinet facing +y: side panels with art stripes, a glowing screen and marquee, a control panel
    for x in (-.36, .36):
        prism2(M, [(-.36, 0), (.32, 0), (.32, .85), (.18, 1.1), (.18, 1.7), (-.36, 1.7)], x - .03, x + .03, body) if False else None
        bm = bmesh.new(); prof = [(-.36, 0), (.34, 0), (.34, .86), (.14, 1.12), (.2, 1.72), (-.36, 1.72)]
        a = [bm.verts.new((x - .025, y, z)) for y, z in prof]; b = [bm.verts.new((x + .025, y, z)) for y, z in prof]
        bm.faces.new(a); bm.faces.new(list(reversed(b)))
        for k in range(len(prof)):
            j = (k + 1) % len(prof); bm.faces.new((a[k], b[k], b[j], a[j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); M.add_bm(bm, body, smooth=False)
        for k, z in enumerate((.35, .55)):
            poly(M, [(x + math.copysign(.03, x), -.3, z), (x + math.copysign(.03, x), .28, z + .2), (x + math.copysign(.03, x), .28, z + .3), (x + math.copysign(.03, x), -.3, z + .1)], art if k else NEON_V)
    rbox(M, (0, -.02, .43), (.7, .7, .86), "#16141c", b=.02)
    rbox(M, (0, .22, .93), (.72, .3, .1), "#2a2834", b=.02, rot=(-18, 0, 0))
    cyl(M, (-.15, .24, .98), (-.15, .24, 1.08), .015, "#d0d0d8", segs=6); ell(M, (-.15, .24, 1.1), (.035, .035, .035), "#e02020", 10, 6)
    for i, col in enumerate(("#ffd21a", "#20a0ff", "#ff3a3a")):
        cyl(M, (.02 + i * .09, .25, .98), (.02 + i * .09, .25, 1.0), .025, col, segs=10)
    rbox(M, (0, .0, 1.38), (.66, .06, .46), "#0a0a10", b=.02, rot=(14, 0, 0))
    rbox(M, (0, .035, 1.38), (.56, .02, .38), scr, b=.01, rot=(14, 0, 0), glow=True)
    rbox(M, (0, .12, 1.64), (.7, .1, .16), mq, b=.02, glow=True)
    rbox(M, (0, -.04, 1.75), (.74, .66, .06), body, b=.02)
    return M

def mall_rack():
    M = Model()
    for x in (-.85, .85):
        cyl(M, (x, 0, 0), (x, 0, 1.25), .025, MALL_CH, segs=8)
        rbox(M, (x, 0, .02), (.08, .5, .04), MALL_CH, b=.01)
    cyl(M, (-.88, 0, 1.25), (.88, 0, 1.25), .02, MALL_CH, segs=8)
    cols = ["#ff7ab8", "#3ad0e0", "#ffe14a", "#9a7bff", "#ffffff", "#34c759", "#ff9a3a"]
    for i in range(9):
        x = -.72 + i * .18
        rbox(M, (x, 0, .85), (.05, .5, .7), cols[(i * 3) % len(cols)], b=.02)
        rbox(M, (x, 0, 1.22), (.03, .3, .04), "#e8e8ee", b=.005)
    return M

def mall_tvwall():
    M = Model()
    # a dark unit with six TV sets in two rows; the game puts the broadcast on each screen
    # (screens: x -1, 0, 1 at heights .62 and 1.2, front at y .37, .62 x .42 tiles)
    rbox(M, (0, 0, .8), (2.96, .7, 1.6), "#22202c", b=.03)
    rbox(M, (0, .34, .06), (2.9, .04, .1), NEON_C, b=.01, glow=True)
    for z in (.62, 1.2):
        for x in (-1, 0, 1):
            rbox(M, (x, .22, z), (.84, .3, .54), "#3a3842", b=.04)
            rbox(M, (x, .36, z), (.7, .02, .48), "#101014", b=.01)
            ell(M, (x + .36, .37, z - .2), (.012, .012, .008), "#ff3a3a", 6, 4, glow=True)
    rbox(M, (0, .2, 1.62), (2.96, .5, .04), "#2e2c38", b=.01)
    return M

def mall_eshelf():
    M = Model()
    rbox(M, (0, -.27, .75), (2.9, .06, 1.5), "#e8e8f0", b=.02)          # an open unit: back, sides, shelves
    for x in (-1.42, 1.42):
        rbox(M, (x, 0, .75), (.06, .6, 1.5), "#e8e8f0", b=.02)
    for z in (.05, .35, .75, 1.15, 1.5):
        rbox(M, (0, 0, z), (2.84, .58, .04), "#c8c8d4", b=.01)
    gear = [("#2a2a32", (.5, .3, .26)), ("#1a1a20", (.4, .32, .12)), ("#c8c8d0", (.36, .3, .14)), ("#3a2a20", (.3, .3, .3))]
    k = 0
    for z in (.37, .77, 1.17):
        x = -1.2
        while x < 1.2:
            col, s = gear[k % len(gear)]; k += 1
            rbox(M, (x + s[0] / 2, .02, z + s[2] / 2), s, col, b=.02)
            ell(M, (x + s[0] * .8, .24, z + s[2] * .6), (.015, .01, .015), NEON_G if k % 2 else NEON_P, 6, 4, glow=True)
            x += s[0] + .08
    return M

def mall_desk():
    M = Model()
    # the electronics counter: a white front with a glass display case and a beige cash register
    rbox(M, (0, 0, .45), (2.9, .7, .9), MALL_W, b=.05)
    rbox(M, (0, 0, .92), (3.0, .8, .05), MALL_TL, b=.02)
    rbox(M, (0, .36, .45), (2.6, .02, .5), "#bfefff", b=.01)
    rbox(M, (0, .38, .14), (2.9, .02, .06), NEON_C, b=.005, glow=True)
    rbox(M, (.8, -.05, 1.05), (.42, .36, .22), "#d8ccb0", b=.04)
    rbox(M, (.8, -.12, 1.24), (.3, .14, .12), "#c8bca0", b=.02, rot=(-20, 0, 0))
    rbox(M, (.8, -.06, 1.29), (.22, .02, .07), NEON_G, b=.005, glow=True, rot=(-20, 0, 0))
    rbox(M, (-.7, 0, 1.0), (.5, .3, .12), "#2a2a32", b=.02)
    return M

def mall_pedestal():
    M = Model()
    rbox(M, (0, 0, .35), (.6, .6, .7), MALL_W, b=.04)
    rbox(M, (0, 0, .71), (.68, .68, .03), MALL_CH, b=.01)
    rbox(M, (0, 0, .04), (.66, .66, .08), "#22202c", b=.02)
    gtube(M, [(math.cos(a) * .38, math.sin(a) * .38, .09) for a in [k * math.tau / 16 for k in range(17)]], .015, NEON_G, glow=True, res=2, segs=6)
    return M

def mall_seats():
    M = Model()
    # a row of four red velvet cinema seats (facing +y) with black arms
    for i in range(4):
        x = -1.5 + i
        rbox(M, (x, .05, .38), (.78, .5, .14), "#b0202e", b=.05)
        rbox(M, (x, -.24, .72), (.78, .12, .66), "#b0202e", b=.05)
        rbox(M, (x, -.3, .9), (.7, .04, .24), "#c8303e", b=.02)
    for i in range(5):
        x = -2 + i
        rbox(M, (x, -.02, .4), (.1, .62, .5), "#1a1a22", b=.03)
        ell(M, (x, .2, .66), (.05, .05, .02), "#c8a040", 8, 4)
    return M

def mall_barricade(v):
    M = Model()
    # one cell of the survivors' barricade across the electronics shop door
    if v == 0:   # desks on their sides and planks
        rbox(M, (0, 0, .4), (.95, .5, .8), "#c8bca8", b=.03, rot=(0, 0, 4))
        rbox(M, (.05, .05, .95), (.9, .45, .3), "#a8987c", b=.03, rot=(0, 6, -5))
        for k, z in enumerate((.3, .7, 1.05)):
            rbox(M, (0, .3, z), (1.05, .04, .14), "#a07040" if k % 2 else "#8a5a30", b=.01, rot=(0, 8 - k * 7, 0))
    elif v == 1:   # a shopping cart and plywood
        rbox(M, (0, .25, .6), (1.0, .04, 1.2), "#b89060", b=.01, rot=(0, 0, 0))
        for x in (-.3, .3):
            cyl(M, (x, -.1, .05), (x, -.1, .9), .015, MALL_CH, segs=6)
        rbox(M, (0, -.12, .55), (.7, .5, .45), MALL_CH, b=.01)
        for k in range(5):
            cyl(M, (-.35 + k * .175, -.12, .35), (-.35 + k * .175, -.12, .78), .008, "#9aa0ac", segs=4)
        for x in (-.3, .3):
            for y in (-.3, .08):
                ell(M, (x, y, .05), (.05, .05, .05), "#22222a", 8, 4)
    else:   # sandbags and a vending machine on its side
        rbox(M, (0, -.1, .3), (1.0, .7, .6), "#c0303a", b=.04)
        rbox(M, (0, .26, .3), (.8, .02, .45), "#e8e0d0", b=.01)
        for k in range(3):
            rbox(M, (-.32 + k * .32, .2, .72), (.34, .3, .16), "#b8a070", b=.07)
        rbox(M, (0, .2, .88), (.34, .3, .16), "#a89060", b=.07)
    return M

def radion():
    M = Model()
    # the Radion: a squat 1980s set in yellow enamel with chrome corners, a black front with the radiation trefoil,
    # two green valves glowing in glass on top, a tuning dial, a speaker grille, a handle and an aerial
    rbox(M, (0, 0, .2), (.56, .36, .36), "#e8b81a", b=.05)
    rbox(M, (0, .17, .2), (.5, .03, .3), "#1a1a1e", b=.02)
    trefoil(M, -.1, .2, .1, .185)
    for k in range(4):
        rbox(M, (.15, .187, .29 - k * .05), (.14, .01, .015), "#5a5a62", b=.003)
    cyl(M, (.15, .18, .1), (.15, .2, .1), .035, MALL_CH, segs=14)
    rbox(M, (.15, .201, .1), (.008, .004, .05), "#ff3a3a", b=.001)
    for sx in (-1, 1):
        for sz in (0, 1):
            ell(M, (sx * .27, .17, .03 + sz * .34), (.025, .025, .025), MALL_CH, 8, 6)
    for x in (-.12, .12):
        cyl(M, (x, -.02, .38), (x, -.02, .42), .045, MALL_CH, segs=14)
        cyl(M, (x, -.02, .42), (x, -.02, .56), .036, "#9affb0", segs=14)
        cyl(M, (x, -.02, .43), (x, -.02, .53), .018, NEON_G, segs=10, glow=True)
        ell(M, (x, -.02, .565), (.036, .036, .02), "#c8ffd8", 12, 6)
    gtube(M, [(-.22, -.12, .38), (-.22, -.12, .5), (.0, -.12, .52), (.22, -.12, .5), (.22, -.12, .38)], .016, "#2a2a30", res=3, segs=8)
    cyl(M, (.24, .1, .38), (.34, .14, .82), .006, MALL_CH, segs=6)
    ell(M, (.34, .14, .83), (.014, .014, .014), "#ff4040", 8, 4, glow=True)
    return M


# ================================================================ defences: stone walls, the monolith, turrets
def _h(*a):
    """A steady pseudo-random number in 0..1 from some numbers (the same every build)."""
    v = math.sin(sum((k + 1) * 12.9898 * x for k, x in enumerate(a)) + 78.233) * 43758.5453
    return v - math.floor(v)

STONE = ("#c4bdb0", "#b2ab9e", "#d0c9bc", "#a8a194", "#bab3a6")
def stone_block(M, c, s, k, b=.04, segs=1):
    """One dressed stone, its face pushed in or out a touch so the wall isn't flat (one bevel step: walls are many)."""
    rbox(M, (c[0], c[1] + (_h(k, 3) - .5) * .03, c[2]), s, STONE[int(_h(k) * len(STONE))], b=b, segs=segs)

def stone_rows(M, x0, x1, z0, z1, y, d, seed, rh=.42, skip=None):
    """Courses of stones filling x0..x1, z0..z1 (depth d at y), each row's joints offset from the last."""
    z, row = z0, 0
    while z < z1 - .05:
        h = min(rh, z1 - z); x = x0 - (_h(seed, row) * .35 if row % 2 else 0)
        while x < x1 - .02:
            w = .3 + _h(seed, row, x) * .32; a, b = max(x, x0), min(x + w, x1)
            if b - a > .06 and not (skip and skip((a + b) / 2, z + h / 2)):
                stone_block(M, ((a + b) / 2, y, z + h / 2), (b - a - .025, d, h - .025), seed * 31 + row * 7 + int(x * 13))
            x += w
        z += h; row += 1

def merlon(M, x, y, z, w, d, k):
    stone_block(M, (x, y, z + .19), (w, d, .38), k)
    rbox(M, (x, y, z + .41), (w + .05, d + .05, .07), "#d8d2c6", b=.02)

def fence_stone():
    """One tile of stone wall (x 0..1 along the wall, like the palisade): a footing, coursed and dressed stones over
    dark mortar, a coping and a merlon, a little moss at the foot."""
    M = Model(); y = -.12
    rbox(M, (.5, y, 1.1), (1.0, .34, 2.1), "#7e786e", b=.01)                       # the mortar behind
    rbox(M, (.5, y, .11), (1.04, .56, .22), "#9a9488", b=.04)                       # footing
    stone_rows(M, 0, 1, .22, 2.12, y, .46, 3)
    rbox(M, (.5, y, 2.17), (1.04, .56, .1), "#d8d2c6", b=.03)                       # coping
    merlon(M, .27, y, 2.22, .44, .46, 5)
    for k in range(3):
        ell(M, (.15 + _h(k, 9) * .7, y + .27, .08 + _h(k) * .08), (.07, .03, .05 + _h(k, 2) * .03), "#6aa84a" if k % 2 else "#58983c", 8, 5)
    return M

def fence_post_stone():
    """A square corner tower where two walls meet: banded, with four merlons."""
    M = Model()
    rbox(M, (0, 0, .14), (.92, .92, .28), "#9a9488", b=.05)
    rbox(M, (0, 0, 1.35), (.76, .76, 2.3), "#8a847a", b=.01)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for k in range(5):
                stone_block(M, (sx * .3, sy * .3, .4 + k * .44), (.22, .22, .4), k * 4 + sx + sy * 2)
    for z in (.95, 1.85):
        rbox(M, (0, 0, z), (.84, .84, .1), "#d8d2c6", b=.03)
    rbox(M, (0, 0, 2.54), (.88, .88, .12), "#d8d2c6", b=.03)
    for sx in (-1, 1):
        for sy in (-1, 1):
            merlon(M, sx * .26, sy * .26, 2.6, .3, .3, sx * 3 + sy)
    return M

ARCH = (1.5, 2.3, 1.5)   # the gate arch: centre x, springing height, radius (the leaves are 2.1 tall)
def gate_frame_stone():
    """A stone gatehouse over the 3-tile gateway: two octagonal towers with glossy blue roofs and green banners,
    a round arch of voussoirs with a keystone crest, an iron grille in the arch over the gate, battlements on top."""
    M = Model(); cx, sz, R = ARCH
    for tx in (-.5, 3.5):
        lathe(M, (tx, 0, 0), [(.0001, 0), (.72, 0), (.72, .3), (.62, .34), (.6, 3.4), (.0001, 3.4)], "#a8a194", 8)
        for k in range(8):                                   # dressed stones on the tower faces
            for zz in range(7):
                a = (k + .5) / 8 * math.tau; r = .6
                rbox(M, (tx + math.cos(a) * r, math.sin(a) * r, .55 + zz * .42), (.38 if zz % 2 else .3, .08, .38), STONE[(k + zz) % 5], b=.03, rot=(0, 0, math.degrees(a) + 90))
        for z in (1.4, 2.6):
            lathe(M, (tx, 0, z), [(.0001, -.05), (.67, -.05), (.67, .05), (.0001, .05)], "#d8d2c6", 8)
        lathe(M, (tx, 0, 3.4), [(.0001, 0), (.74, 0), (.74, .12), (.0001, .12)], "#d8d2c6", 8)
        for k in range(8):
            a = (k + .5) / 8 * math.tau
            if k % 2: stone_block(M, (tx + math.cos(a) * .6, math.sin(a) * .6, 3.7), (.34, .2, .36), k)
        lathe(M, (tx, 0, 3.5), [(.0001, 0), (.56, 0), (.58, .06), (.12, .95), (.0001, 1.0)], "#0288d1", 16)          # glossy roof
        lathe(M, (tx, 0, 3.62), [(.44, 0), (.46, .04), (.14, .62), (.1, .64)], "#5ab8ff", 16)                        # its highlight band
        ell(M, (tx, 0, 4.55), (.09, .09, .09), "#ffffff", 12, 8)
        for sy in (-1, 1):                                    # banners, inside and outside
            rbox(M, (tx, sy * .64, 2.35), (.5, .03, .9), "#34c759", b=.02)
            prism2(M, [(tx - .25, 1.9), (tx + .25, 1.9), (tx, 1.72)], sy * .64 - .015, sy * .64 + .015, "#34c759")
            rbox(M, (tx, sy * .66, 2.5), (.2, .02, .2), "#ffffff", b=.02, rot=(0, 45, 0))
            rbox(M, (tx, sy * .65, 2.82), (.56, .04, .05), "#5a3a22", b=.01)
    # the arch: voussoirs round the opening, the keystone with a blue crest
    for k in range(11):
        a = math.pi * (k + .5) / 11; deg = math.degrees(a)
        c = (cx + math.cos(a) * (R + .22), 0, sz + math.sin(a) * (R + .22))
        rbox(M, c, (.47, .6, .44), STONE[k % 5] if k != 5 else "#e0dace", b=.04, rot=(0, 90 - deg, 0))
    for sy in (-1, 1):
        rbox(M, (cx, sy * .31, sz + R + .3), (.36, .04, .4), "#0288d1", b=.06)
        rbox(M, (cx, sy * .33, sz + R + .38), (.26, .02, .14), "#aee6fb", b=.02)
    # stone filling round the arch up to the battlements
    out = lambda x, z: math.hypot(x - cx, z - sz) < R + .46 and z > sz - .01
    stone_rows(M, 0, 3, 0.0, 2.3, 0, .56, 41, skip=lambda x, z: x > .02 and x < 2.98)        # only the jambs (none: the towers cover them)
    stone_rows(M, -.1, 3.1, sz, 4.3, 0, .56, 43, skip=out)
    rbox(M, (cx, 0, 4.35), (3.4, .66, .12), "#d8d2c6", b=.03)
    for k, x in enumerate((.15, .75, 1.35, 1.95, 2.55)):
        merlon(M, x + .15, 0, 4.4, .36, .5, 60 + k)
    # an iron grille in the arch over the leaves
    for k in range(9):
        x = cx - R + .2 + k * (2 * R - .4) / 8; top = sz + math.sqrt(max(0, R * R - (x - cx) ** 2)) - .02
        cyl(M, (x, -.05, 2.12), (x, -.05, top), .025, "#3a4048", 6)
    cyl(M, (cx - R + .02, -.05, sz + .55), (cx + R - .02, -.05, sz + .55), .03, "#3a4048", 6)
    cyl(M, (cx - R + .02, -.05, 2.14), (cx + R - .02, -.05, 2.14), .035, "#3a4048", 6)
    return M

def gate_leaf_stone():
    """One leaf of the gatehouse doors, hinged at x=0, 1.5 wide: thick oak planks in a steel frame, iron straps with
    studs, a diagonal brace; the same both sides."""
    M = Model(); W, H = 1.5, 2.1
    rbox(M, (W / 2, 0, H / 2), (W - .04, .14, H), "#4e321c", b=.01)
    for i in range(6):
        for sy in (-1, 1):
            rbox(M, (.13 + i * .248, sy * .08, H / 2), (.23, .04, H - .1), "#8a5a32" if i % 2 else "#7a4c28", b=.015)
    for sy in (-1, 1):
        y = sy * .11
        for (c, sz) in (((W / 2, y, .05), (W, .03, .1)), ((W / 2, y, H - .05), (W, .03, .1)), ((.05, y, H / 2), (.1, .03, H)), ((W - .05, y, H / 2), (.1, .03, H))):
            rbox(M, c, sz, "#5a6470", b=.01)
        for z in (.45, 1.05, 1.65):
            rbox(M, (W / 2, y, z), (W - .1, .03, .13), "#4a525c", b=.01)
            for k in range(7):
                ell(M, (.12 + k * .21, y + sy * .02, z), (.03, .02, .03), "#9aa4ae", 8, 5)
        rbox(M, (W / 2, y, 1.05), (.09, .03, 1.95), "#4a525c", b=.01, rot=(0, 37, 0))
    ell(M, (W - .25, .15, 1.05), (.06, .02, .06), "#9aa4ae", 10, 6)
    lathe(M, (W - .25, .17, 1.05), [(.1, -.01), (.12, 0), (.1, .01), (.08, 0), (.1, -.01)], "#6a727c", 14)
    return M

# the ring of standing stones round the monolith, in model units (front +y left open for the path).
# Keep in step with HS.combat.monolith.henge in tools/make_game.py (the game collides with them).
HENGE_R, HENGE_A = 2.4, (-90, -30, -150, 25, -205)

def _standing_stone(M, x, y, h, w, seed, lean=(0, 0), front=None):
    """A weathered standing stone: a squared slab with softened edges, a little taper, a cleaved, tilted top,
    moss on the crown and the foot, flecks of lichen. front: the depth of a flat, dressed +y face."""
    rr = random.Random(seed); ox, oy = rr.random() * 50, rr.random() * 50
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=7, use_grid_fill=True)
    dep = .58 if front is None else .5
    tilt = (rr.uniform(-.18, .18), rr.uniform(-.1, .1))
    for v in bm.verts:
        q = v.co.copy(); qs = Vector((q.x, q.y, q.z * .55)).normalized() * 1.0
        c = q.lerp(Vector((qs.x, qs.y, q.z)), .42)                                  # soften the vertical edges
        if q.z > .55: c = c.lerp(q.normalized(), (q.z - .55) / .45 * .55)             # and round the shoulders
        t = (c.z + 1) / 2
        n = .94 + .1 * vnoise(q.x * 1.7 + ox, q.y * 1.7 + q.z * 1.3 + oy) + .04 * vnoise(q.x * 5 + oy, q.z * 5 + ox)
        tap = 1 - .22 * t
        X, Y, Z = c.x * w * tap * n, c.y * w * dep * tap * n, t * (h + .15) - .15
        Z += (X * tilt[0] + Y * tilt[1]) * t * t * 2                                  # the cleaved, tilted top
        if front is not None and q.y > .99: Y = front * (1 - .22 * t)
        v.co = Vector((X + lean[0] * Z, Y + lean[1] * Z, Z))
    bmesh.ops.translate(bm, vec=Vector((x, y, 0)), verts=bm.verts)
    def paint(c, n):
        v = vnoise(c.x * 3 + ox, c.y * 3 + c.z * 2 + oy)
        if n.z > .55 and v > .4: return "#6a9a3c" if v > .6 else "#7eaa4a"                       # moss on the crown
        if c.z < .12 + .32 * vnoise(c.x * 3 + ox, c.y * 3 + oy * 2) and v > .35: return "#6a9a3c" if v > .55 else "#7eaa4a"
        if front is not None and n.y > .9 and c.z > .4: return ["#b0aca2", "#b8b4aa", "#c0bcb2"][min(2, int(v * 3))]   # the dressed face
        return ["#8a867e", "#94908a", "#9e9a94", "#a8a49c"][min(3, int(v * 4))]
    M.add_bm(bm, "#9a968e", smooth=True, colorfn=paint)

def monolith():
    """An ancient standing stone in a ring of smaller ones, in the same soft low-poly style as the rocks and trees.
    Its dressed front face carries a ring of glowing aqua runes round a glossy crystal; a grassy mound, a path of
    stepping stones to the front (+y), aqua crystals, ferns, mushrooms and flowers round the foot."""
    M = Model()
    lathe(M, (0, 0, -.02), [(.0001, .2), (.9, .19), (1.6, .14), (2.1, .07), (2.6, .02), (2.8, 0)], "#78b85a", 28)   # the mound
    lathe(M, (0, 0, -.02), [(.0001, .205), (.85, .195), (1.05, .18), (.0001, .18)], "#6aa84e", 20)
    FRONT = .3
    _standing_stone(M, 0, 0, 3.4, .66, 11, front=FRONT)
    def face_y(z): t = (z + .15) / 3.55; return FRONT * (1 - .22 * t) + .012
    zc, rr0 = 2.25, .2                                                                          # the rune ring and its crystal
    for k in range(22):
        a, b = k / 22 * math.tau, (k + 1) / 22 * math.tau
        if k % 4 == 3: continue
        cyl(M, (math.cos(a) * rr0, face_y(zc + math.sin(a) * rr0), zc + math.sin(a) * rr0), (math.cos(b) * rr0, face_y(zc + math.sin(b) * rr0), zc + math.sin(b) * rr0), .018, "#5ae0ff", 6, glow=True)
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4; x1, z1 = math.cos(a) * (rr0 + .05), zc + math.sin(a) * (rr0 + .05); x2, z2 = math.cos(a) * (rr0 + .13), zc + math.sin(a) * (rr0 + .13)
        cyl(M, (x1, face_y(z1), z1), (x2, face_y(z2), z2), .016, "#aee6fb", 6, glow=True)
    ell(M, (0, face_y(zc) + .02, zc), (.09, .06, .13), "#5ab8ff", 14, 10, glow=True)          # the crystal, glossy, with a highlight
    ell(M, (-.025, face_y(zc) + .07, zc + .05), (.03, .012, .045), "#ffffff", 10, 6, glow=True)
    for k in range(5):                                                                          # runes down the face
        z = 1.75 - k * .27; w = .07 + _h(k, 3) * .07
        rbox(M, (0, face_y(z), z), (w, .014, .03), "#aee6fb", b=.006, glow=True)
        if k % 2 == 0: rbox(M, (w / 2 + .02, face_y(z), z + .05), (.025, .014, .1), "#aee6fb", b=.006, glow=True)
    for i, a in enumerate(HENGE_A):                                                              # the ring of standing stones
        r = math.radians(a); x, y = math.cos(r) * HENGE_R, math.sin(r) * HENGE_R
        _standing_stone(M, x, y, 1.0 + _h(i, 7) * .5, .34 + _h(i, 2) * .1, 40 + i, lean=((_h(i, 4) - .5) * .12, (_h(i, 5) - .5) * .12))
    for k in range(5):                                                                          # stepping stones up to the front
        y = .95 + k * .5; x = math.sin(k * 1.7) * .12
        ell(M, (x, y, .17 - k * .03 if k < 4 else .04), (.2 + _h(k) * .05, .16, .04), ("#a29e96", "#b0aca4", "#96928a")[k % 3], 10, 5)
    for k, (a, d) in enumerate(((60, .78), (110, .8), (200, .72), (330, .75))):                  # aqua crystals at the foot
        r = math.radians(a); x, y = math.cos(r) * d, math.sin(r) * d * .75
        for j in range(3):
            ang = (j - 1) * .5; hh = .14 + .07 * (j == 1)
            cyl(M, (x + j * .05 - .05, y, .16), (x + j * .05 - .05 + math.sin(ang) * hh * .6, y, .16 + hh), .035, "#5ab8ff", 6, r2=.004, glow=True)
    for k in range(10):                                                                         # ferns
        a = k / 10 * math.tau + _h(k, 9) * .4; d = 1.15 + _h(k, 8) * .9
        if abs(math.degrees(a) - 90) < 22: continue
        x, y = math.cos(a) * d, math.sin(a) * d
        for j in range(5):
            b = j / 5 * math.tau + k; tube(M, [(x, y, .1), (x + math.cos(b) * .12, y + math.sin(b) * .12, .26), (x + math.cos(b) * .24, y + math.sin(b) * .24, .2)], .03, "#4a9a3a" if j % 2 else "#5aaa44", r_end=.006, res=2, segs=5, bev_res=1)
    for k in range(4):                                                                          # mushrooms
        a = math.radians(160 + k * 23); x, y = math.cos(a) * 1.3, math.sin(a) * 1.3
        cyl(M, (x, y, .1), (x, y, .2), .022, "#f4ecd8", 6)
        ell(M, (x, y, .21), (.06, .06, .035), "#ffffff" if k % 2 else "#ff8a6a", 10, 6)
    for k in range(22):                                                                         # flowers
        a = k / 22 * math.tau + _h(k) * .3; d = 1.0 + _h(k, 5) * 1.7; x, y = math.cos(a) * d, math.sin(a) * d
        if abs(math.degrees(a) - 90) < 14 and d < 3.2: continue
        cyl(M, (x, y, .08), (x, y, .2), .008, "#4a9a3a", 4)
        ell(M, (x, y, .21), (.035, .035, .02), ("#ffffff", "#ffd24a", "#ff8ab0", "#aee6fb")[k % 4], 8, 4)
    return M

def turret_base():
    """A free-standing steel tripod: a column with a glossy blue collar, braced legs on round feet; the head turns on top (z .95)."""
    M = Model()
    lathe(M, (0, 0, 0), [(.0001, 0), (.2, 0), (.2, .05), (.16, .08), (.0001, .08)], "#5a626e", 16)
    for k in range(3):
        a = k / 3 * math.tau + math.pi / 2; fx, fy = math.cos(a) * .52, math.sin(a) * .52
        cyl(M, (0, 0, .62), (fx, fy, .05), .032, "#3a4048", 10)
        cyl(M, (math.cos(a) * .12, math.sin(a) * .12, .3), (fx * .7, fy * .7, .12), .018, "#5a626e", 8)
        lathe(M, (fx, fy, 0), [(.0001, 0), (.09, 0), (.08, .05), (.0001, .06)], "#2e3238", 12)
    cyl(M, (0, 0, .05), (0, 0, .86), .075, "#6a7280", 14)
    lathe(M, (0, 0, .48), [(.11, -.08), (.12, -.06), (.12, .06), (.11, .08)], "#0288d1", 18)
    lathe(M, (0, 0, .53), [(.121, -.012), (.125, 0), (.121, .012)], "#ffffff", 18)
    cyl(M, (0, 0, .84), (0, 0, .95), .17, "#8a929e", 18)
    lathe(M, (0, 0, .95), [(.17, -.005), (.15, .005)], "#5ab8ff", 18)
    rbox(M, (.2, .14, .22), (.22, .14, .16), "#3a6a8a", b=.03, rot=(0, 0, 30))        # an ammo box on the leg
    rbox(M, (.2, .14, .26), (.23, .15, .03), "#ffffff", b=.01, rot=(0, 0, 30))
    return M

def turret_sandbags():
    """Sandbags round a turret (after the Sandbags research): two full rings and a higher front."""
    M = Model()
    for ring, (r, z, n) in enumerate(((.7, .12, 12), (.64, .33, 11), (.6, .52, 6))):
        for k in range(n):
            a = (k + ring * .5) / (12 if ring == 2 else n) * math.tau
            if ring == 2: a = (k - 2.5) / 12 * math.tau + math.pi / 2          # the top row only across the front (+y)
            rbox(M, (math.cos(a) * r, math.sin(a) * r, z), (.36, .22, .2), ("#c8b88a", "#b8a878", "#d4c496")[(k + ring) % 3], b=.09, rot=(0, (_h(k, ring) - .5) * 8, math.degrees(a) + 90))
    return M

def turret_head():
    """The turning part, front +y: a yoke, a tactical rifle with a drum magazine and scope, a glossy blue shield."""
    M = Model()
    rbox(M, (0, 0, .05), (.28, .28, .1), "#6a7280", b=.03)
    for sx in (-1, 1):
        rbox(M, (sx * .13, 0, .2), (.04, .22, .28), "#5a626e", b=.015)
    cyl(M, (-.15, 0, .26), (.15, 0, .26), .03, "#8a929e", 10)
    rbox(M, (0, -.02, .27), (.14, .56, .16), "#2e3238", b=.04)            # receiver
    rbox(M, (0, -.36, .24), (.1, .22, .16), "#3a3e44", b=.04)             # stock
    cyl(M, (0, .26, .27), (0, .6, .27), .045, "#3a3e44", 12)               # shroud
    for y in (.33, .43, .53):
        cyl(M, (0, y - .015, .27), (0, y + .015, .27), .05, "#1e2024", 12)
    cyl(M, (0, .58, .27), (0, .8, .27), .024, "#1e2024", 10)
    cyl(M, (0, .78, .27), (0, .88, .27), .04, "#2e3238", 10)              # muzzle brake
    cyl(M, (-.075, .05, .14), (.075, .05, .14), .085, "#4a5058", 18)      # drum magazine
    lathe(M, (.076, .05, .14), [(.0001, 0), (.06, 0), (.0001, .002)], "#8a929e", 14)
    cyl(M, (0, -.12, .43), (0, .16, .43), .036, "#1e2024", 12)            # scope
    for y in (-.05, .09):
        rbox(M, (0, y, .38), (.03, .03, .08), "#2e3238", b=.01)
    ell(M, (0, .165, .43), (.03, .008, .03), "#5ab8ff", 10, 6, glow=True)
    rbox(M, (0, .22, .32), (.7, .05, .46), "#0288d1", b=.05)              # the shield
    rbox(M, (0, .245, .45), (.64, .02, .16), "#5ab8ff", b=.02)
    rbox(M, (0, .256, .52), (.56, .01, .04), "#ffffff", b=.01)
    rbox(M, (0, .25, .27), (.16, .03, .07), "#1a2a3a", b=.01)              # the slot the barrel comes through
    for sx in (-1, 1):
        ell(M, (sx * .3, .25, .14), (.025, .01, .025), "#d8e2ec", 8, 5)
        tube(M, [(sx * .08, -.3, .3), (sx * .14, -.42, .32), (sx * .1, -.5, .34)], .02, "#2e3238")
    ell(M, (.18, -.14, .12), (.035, .035, .035), "#34c759", 10, 6, glow=True)
    return M

# ---------------------------------------------------------------- the National Guard bunker (tools/guard_bunker.py)
STEEL, STEEL_D, STEEL_L, HAZ, HAZ_K = "#7a848c", "#4c565e", "#a4aeb6", "#f2c21a", "#1e2226"
GUARD_OD = "#56643c"

def plate(c, n):
    """diamond plate: raised studs catch the light in a diagonal grid"""
    return STEEL_L if (int(c.x * 14) + int(c.y * 14) + int(c.z * 14)) % 3 == 0 else STEEL

def hazard(c, n):
    return HAZ if int((c.x + c.y) * 6 + 50) % 2 else HAZ_K

def bunker_light():
    """a caged strip light on a steel bracket, cold white (wall decor: on the wall line, front +y into the room)"""
    M = Model()
    rbox(M, (0, .16, 1.28), (.62, .1, .16), STEEL_D, b=.03)               # stands proud of the wall's front (y .1) so they never fight
    rbox(M, (0, .225, 1.28), (.52, .06, .08), "#eaf6ff", b=.025, glow=True)
    for x in (-.24, -.08, .08, .24):
        rbox(M, (x, .265, 1.28), (.015, .02, .14), STEEL_D, b=.004)
    return M

def bunker_vent():
    M = Model()
    rbox(M, (0, .13, .5), (.5, .08, .36), STEEL_D, b=.03)
    for k in range(5):
        rbox(M, (0, .18, .38 + k * .06), (.44, .03, .02), "#9aa4ac", b=.006, rot=(30, 0, 0))
    return M

def bunker_desk():
    """a steel field desk: drawers with chrome pulls, a glossy green-screen terminal, a gooseneck lamp, papers, a mug"""
    M = Model()
    rbox(M, (0, -.06, .5), (.94, .6, .06), "#6c7a5c", b=.02)
    rbox(M, (0, -.06, .53), (.9, .56, .01), "#8a9878", b=.004)                       # the glossy top inlay
    rbox(M, (-.3, -.06, .25), (.3, .56, .46), "#5c6a4c", b=.03)                       # drawer pedestal
    for k in range(3):
        rbox(M, (-.3, .23, .1 + k * .15), (.26, .02, .12), "#6c7a5c", b=.012)
        rbox(M, (-.3, .25, .12 + k * .15), (.1, .02, .02), "#d8dde2", b=.006)
    for y in (-.32, .2):
        rbox(M, (.42, y, .24), (.05, .05, .48), STEEL_D, b=.012)
    rbox(M, (.12, -.2, .74), (.4, .3, .36), "#d6d2c2", b=.06, segs=3)                 # terminal
    rbox(M, (.12, -.04, .76), (.3, .03, .24), "#123a1e", b=.03)
    rbox(M, (.12, -.025, .76), (.26, .02, .2), "#3ad06a", b=.03, glow=True)
    rbox(M, (.12, -.025, .82), (.22, .015, .05), "#b8ffd0", b=.01, glow=True)          # screen highlight
    rbox(M, (.12, .1, .545), (.36, .14, .025), "#3a3a36", b=.008)                     # keyboard
    cyl(M, (-.35, -.25, .53), (-.35, -.25, .56), .07, STEEL_D, segs=16)              # lamp
    tube(M, [(-.35, -.25, .56), (-.36, -.2, .78), (-.28, -.05, .86)], .014, STEEL_D, res=2, segs=6)
    cyl(M, (-.3, -.08, .86), (-.25, .02, .8), .08, "#34c759", segs=16, r2=.03)
    rbox(M, (-.28, .12, .54), (.22, .28, .01), "#f6f2e6", b=.003, rot=(0, 0, 8))      # papers
    cyl(M, (.4, .14, .53), (.4, .14, .62), .04, "#0288d1", segs=14)                    # mug
    return M

def bunker_locker():
    """a pair of glossy olive lockers: louvred doors, name plates, chrome handles, a padlock, a helmet on top"""
    M = Model()
    rbox(M, (0, -.22, .05), (.9, .44, .1), STEEL_D, b=.02)
    for x in (-.22, .22):
        rbox(M, (x, -.22, .84), (.43, .42, 1.48), GUARD_OD, b=.035, segs=3)
        rbox(M, (x - .12, -.005, .84), (.12, .012, 1.4), "#7a8a5a", b=.005)            # glossy highlight strip
        for k in range(5):
            rbox(M, (x, .0, 1.3 + k * .045), (.26, .03, .014), "#2e3820", b=.004)
            rbox(M, (x, .0, .32 + k * .045), (.26, .03, .014), "#2e3820", b=.004)
        rbox(M, (x, .0, 1.05), (.16, .015, .05), "#f6f2e6", b=.006)                   # name plate
        rbox(M, (x + .14, .015, .84), (.035, .03, .16), "#e8eef2", b=.01)
    rbox(M, (.36, .03, .78), (.05, .03, .06), "#f2c21a", b=.012)                        # padlock
    ell(M, (-.18, -.2, 1.67), (.17, .19, .1), GUARD_OD, segs=18, rings=10)             # helmet on top
    ell(M, (-.18, -.2, 1.6), (.19, .21, .025), "#3e4a2a", segs=18, rings=6)
    return M

def bunker_bunk():
    """an army cot: a steel frame, a striped mattress, a tightly folded olive blanket and a white pillow"""
    M = Model()
    for x in (-.38, .38):
        cyl(M, (x, -.46, .34), (x, .36, .34), .03, STEEL_D, segs=10)
        for y in (-.44, .34):
            cyl(M, (x, y, 0), (x, y, .34), .028, STEEL_D, segs=8)
    rbox(M, (0, -.05, .38), (.74, .82, .1), "#e8e4d4", b=.04, cuts=3, colorfn=lambda c, n: "#c8d4e0" if int(c.x * 12 + 50) % 3 == 0 else "#e8e4d4")
    rbox(M, (0, .14, .45), (.76, .4, .06), GUARD_OD, b=.025)                             # folded blanket
    rbox(M, (0, .14, .485), (.7, .02, .012), "#f6f2e6", b=.004)
    rbox(M, (0, -.34, .47), (.52, .2, .1), "#ffffff", b=.05, segs=3)                     # pillow
    return M

def bunker_shelf():
    """a steel shelving unit stocked with ammo cans, stencilled crates and a jerrycan"""
    M = Model(); r = random.Random(7)
    for x in (-.43, .43):
        for y in (-.38, -.06):
            rbox(M, (x, y, .86), (.045, .045, 1.72), STEEL_D, b=.01)
    for z in (.1, .62, 1.14, 1.66):
        rbox(M, (0, -.22, z), (.9, .38, .035), STEEL, b=.01)
        rbox(M, (0, -.03, z + .02), (.9, .015, .012), HAZ, b=.004)
        if z > 1.6: continue
        x = -.36
        while x < .34:
            kind = r.random(); w = .2 if kind < .5 else .26
            if kind < .5:   # an ammo can with its handle
                rbox(M, (x + w / 2, -.22, z + .13), (w - .02, .26, .22), GUARD_OD, b=.025)
                rbox(M, (x + w / 2, -.22, z + .25), (w * .5, .04, .02), "#2e3820", b=.006)
                rbox(M, (x + w / 2, -.09, z + .13), (w * .5, .01, .06), "#f2c21a", b=.004)
            else:           # a stencilled crate
                rbox(M, (x + w / 2, -.22, z + .14), (w - .02, .3, .25), "#9a7a4a", b=.02)
                rbox(M, (x + w / 2, -.07, z + .14), (w * .55, .01, .05), "#2a2a26", b=.003)
            x += w
    return M

def bunker_rack():
    """a steel weapons rack: three rifles in padded cradles, a chain through the trigger guards, ammo cans below"""
    M = Model()
    rbox(M, (0, -.25, .06), (.88, .38, .12), STEEL_D, b=.02)
    rbox(M, (0, -.4, .86), (.88, .06, 1.56), STEEL, b=.02)
    rbox(M, (0, -.37, .86), (.8, .01, 1.46), "#9aa4ac", b=.004)
    for z in (.5, 1.25):
        rbox(M, (0, -.2, z), (.84, .1, .06), GUARD_OD, b=.02)
    for x in (-.28, 0, .28):
        _rifle(M, x, -.24, .12, 6)
    tube(M, [(-.4, -.13, .52), (0, -.1, .48), (.4, -.13, .52)], .012, "#c8ccd0", res=2, segs=6)
    for x in (-.2, .2):
        rbox(M, (x, .02, .1), (.24, .16, .18), GUARD_OD, b=.025)
        rbox(M, (x, .02, .2), (.12, .04, .02), "#2e3820", b=.006)
    return M

def bunker_console():
    """a radar operator's console: a big round scope glowing green with its sweep, banks of lit buttons, a mic"""
    M = Model()
    rbox(M, (0, -.15, .38), (.9, .6, .76), "#5a6650", b=.05, segs=3)
    rbox(M, (-.3, .16, .4), (.2, .01, .6), "#7a8870", b=.006)                            # glossy edge
    rbox(M, (0, -.02, .86), (.86, .44, .1), "#3a4436", b=.03, rot=(-25, 0, 0))
    rbox(M, (0, -.32, 1.12), (.86, .12, .56), "#4a5644", b=.04)                           # back panel
    cyl(M, (-.18, -.25, 1.16), (-.18, -.21, 1.16), .2, "#1a2a1a", segs=28, bev=.02)
    cyl(M, (-.18, -.215, 1.16), (-.18, -.2, 1.16), .17, "#2aa04a", segs=28, bev=.01, glow=True)
    rbox(M, (-.1, -.195, 1.2), (.17, .01, .02), "#c8ffd8", b=.004, rot=(0, 30, 0), glow=True)   # the sweep
    for i in range(4):
        ell(M, (-.25 + i * .05, -.19, 1.08 + (i % 2) * .09), (.012, .006, .012), "#d8ffe0", segs=6, rings=4, glow=True)
    for i in range(8):
        rbox(M, (.14 + (i % 4) * .08, -.2, 1.06 + (i // 4) * .1), (.05, .03, .05), ("#ff4a3a", "#ffd23a", "#4ad0ff", "#34c759")[i % 4], b=.012, glow=True)
    for i in range(12):
        rbox(M, (-.3 + (i % 6) * .12, .02 + (i // 6) * .1, .9 - (i // 6) * .05), (.08, .05, .02), "#d8dce0", b=.008, rot=(-25, 0, 0))
    tube(M, [(.36, .08, .9), (.38, .12, 1.0), (.32, .1, 1.08)], .01, "#1a1a1a", res=2, segs=6)   # the mic
    ell(M, (.32, .1, 1.09), (.03, .03, .035), "#2a2a2a", segs=10, rings=6)
    return M

def bunker_tank():
    """a containment cylinder: glossy steel collars, pipes, sickly green fluid with bubbles, something curled up inside"""
    M = Model(); r = random.Random(5)
    rbox(M, (0, 0, .05), (.96, .96, .1), HAZ, b=.02, cuts=6, colorfn=hazard)
    for z in (.1, 1.46):
        cyl(M, (0, 0, z), (0, 0, z + .2), .44, STEEL_D, segs=32, bev=.06)
        cyl(M, (0, 0, z + .17), (0, 0, z + .2), .42, STEEL_L, segs=32, bev=.01)
    cyl(M, (0, 0, .3), (0, 0, 1.46), .38, "#5ad08a", segs=32)
    cyl(M, (0, 0, .34), (0, 0, 1.42), .34, "#aef0c0", segs=28, glow=True)
    rbox(M, (-.2, .3, .88), (.06, .02, .96), "#e8fff0", b=.01, rot=(0, 0, -30))               # glass highlight
    blobs(M, [('BALL', (0, 0, .78), .24), ('BALL', (.06, .05, .98), .17), ('ELLIPSOID', (0, 0, .6), .2, (1, 1, 1.4))], "#b4485e", res=.04, colorfn=lambda p, _: FLESH[min(3, int(vnoise(p.x * 6, p.z * 6) * 4))])
    for k in range(6):
        ell(M, (r.uniform(-.2, .2), r.uniform(-.2, .2) + .1, r.uniform(.5, 1.35)), (.025,) * 3, "#e8fff0", segs=8, rings=5)
    for a in (40, 140):
        x, y = math.cos(math.radians(a)) * .42, math.sin(math.radians(a)) * .42 - .05
        tube(M, [(x, y, 1.6), (x * 1.1, y - .2, 1.75), (x * 1.1, -.45, 1.75)], .035, STEEL, res=2, segs=8)
    return M

def bunker_crate():
    """a military supply crate: olive slats, steel corners, rope handles, a white stencilled star"""
    M = Model()
    rbox(M, (0, 0, .3), (.82, .7, .58), GUARD_OD, b=.04, cuts=3, colorfn=lambda c, n: "#4e5c36" if int(c.z * 9) % 3 == 0 and abs(n.z) < .5 else GUARD_OD)
    for x in (-.41, .41):
        for y in (-.35, .35):
            rbox(M, (x * .98, y * .98, .3), (.08, .08, .6), STEEL, b=.02)
    rbox(M, (0, 0, .6), (.84, .72, .03), "#6c7a4a", b=.01)
    star = [(math.cos(math.radians(90 + k * 36)) * (.13 if k % 2 == 0 else .05), math.sin(math.radians(90 + k * 36)) * (.13 if k % 2 == 0 else .05)) for k in range(10)]
    bm = bmesh.new(); bm.faces.new([bm.verts.new((x, .36, .32 + y)) for x, y in star]); bmesh.ops.reverse_faces(bm, faces=bm.faces); M.add_bm(bm, "#f6f2e6", smooth=False)
    for x in (-.42, .42):
        tube(M, [(x, -.14, .42), (x * 1.08, 0, .36), (x, .14, .42)], .018, "#c8a870", res=2, segs=6)
    return M

def bunker_barrels():
    """two glossy steel drums: one olive, one blue, with rolling hoops, bungs and a hazard band"""
    M = Model()
    for x, y, col in ((-.17, -.08, GUARD_OD), (.2, .14, "#1f5f9a")):
        cyl(M, (x, y, 0), (x, y, .78), .2, col, segs=24, bev=.03)
        for z in (.24, .52):
            cyl(M, (x, y, z - .015), (x, y, z + .015), .208, STEEL_D, segs=24, bev=.005)
        cyl(M, (x, y, .66), (x, y, .72), .21, HAZ, segs=24, bev=.005)
        rbox(M, (x - .1, y - .12, .4), (.03, .01, .6), "#ffffff", b=.006)             # glossy highlight
        cyl(M, (x + .08, y, .78), (x + .08, y, .8), .03, STEEL_L, segs=10)
    return M

def bunker_chest():
    """the bunker's loot chest: an olive military footlocker with steel corners, rope handles and a hasp
    (same size as loot_chest, the item label goes on its clean front at y .35)"""
    M = Model()
    rbox(M, (0, 0, .2), (.86, .6, .4), GUARD_OD, b=.05, segs=3)
    rbox(M, (0, -.29, .2), (.82, .02, .36), "#6c7a4a", b=.008)                           # glossy back highlight band
    rbox(M, (0, 0, .03), (.9, .64, .06), STEEL_D, b=.02, segs=2)
    for x in (-.41, .41):
        for y in (-.29, .29):
            rbox(M, (x, y, .2), (.1, .07, .42), STEEL, b=.025)                              # corner caps
    for x in (-.45, .45):
        tube(M, [(x, -.12, .3), (x * 1.08, 0, .24), (x, .12, .3)], .02, "#c8a870", res=2, segs=6)
    rbox(M, (0, .31, .37), (.14, .04, .1), STEEL_L, b=.02)                                # hasp
    rbox(M, (0, .33, .34), (.06, .03, .06), HAZ, b=.012)
    rbox(M, (0, 0, .405), (.8, .54, .01), "#1e2620", b=.004)
    return M

def bunker_chest_lid():
    """its lid, hinged at the back top edge (the origin): flat and bevelled, steel rim, a white stencilled star"""
    M = Model()
    rbox(M, (0, .31, .07), (.9, .64, .13), GUARD_OD, b=.04, segs=3)
    rbox(M, (0, .31, .02), (.92, .66, .04), STEEL_D, b=.015)
    rbox(M, (0, .2, .137), (.7, .16, .006), "#8a9a6a", b=.003)                              # the glossy top highlight
    star = [(math.cos(math.radians(90 + k * 36)) * (.12 if k % 2 == 0 else .046), math.sin(math.radians(90 + k * 36)) * (.12 if k % 2 == 0 else .046)) for k in range(10)]
    bm = bmesh.new(); bm.faces.new([bm.verts.new((x, .36 + y, .14)) for x, y in star]); M.add_bm(bm, "#f6f2e6", smooth=False)
    for x in (-.3, .3):
        rbox(M, (x, .02, .07), (.1, .06, .12), STEEL, b=.02)                                 # hinges
    return M

def bunker_flight():
    """a steel stair: diamond-plate treads with yellow nosings on heavy channel stringers, pipe rails (3 x 7 tiles, rising 1.8 towards -y)"""
    M = Model(); n, H, L = 14, 1.8, 7.0
    for i in range(n):
        y0 = L / 2 - i * L / n; z = (i + 1) * H / n
        rbox(M, (0, y0 - L / n / 2, z - .03), (2.86, L / n + .02, .06), STEEL, b=.01, segs=1, cuts=3, colorfn=plate)
        rbox(M, (0, y0 - .02, z - .04), (2.82, .05, .06), HAZ, b=.01, segs=1)
    for x in (-1.46, 1.46):
        bm = bmesh.new(); pts = [(L / 2 + .02, 0), (L / 2 + .02, .18), (-L / 2, H + .18), (-L / 2, 0)]
        a = [bm.verts.new((x - .08, y, z)) for y, z in pts]; b = [bm.verts.new((x + .08, y, z)) for y, z in pts]
        bm.faces.new(a); bm.faces.new(list(reversed(b)))
        for k in range(4):
            j = (k + 1) % 4; bm.faces.new((a[k], b[k], b[j], a[j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); M.add_bm(bm, STEEL_D, smooth=False)
        for t in (0.0, .33, .66, 1.0):
            y = L / 2 - .25 - t * (L - .5); z = .18 + (L / 2 - y) / L * H
            cyl(M, (x, y, z), (x, y, z + .7), .03, HAZ, segs=8)
        tube(M, [(x, L / 2 - .25, .88), (x, -L / 2 + .25, H + .86)], .04, HAZ, res=1, segs=10)
    return M

def bunker_lift():
    """the freight lift out of the bottom floor: a diamond-plate platform, hazard edges, a cage, a call box"""
    M = Model()
    rbox(M, (0, 0, .04), (1.7, 1.7, .08), STEEL, b=.02)
    for i in range(5):
        for j in range(5):
            rbox(M, (-.6 + i * .3, -.6 + j * .3, .085), (.12, .03, .012), STEEL_L, b=.004, rot=(0, 0, 45 if (i + j) % 2 else -45))   # the plate's studs
    for sx in (-1, 1):
        rbox(M, (sx * .82, 0, .09), (.08, 1.7, .03), HAZ, b=.005, cuts=6, colorfn=hazard)
        rbox(M, (0, sx * .82, .09), (1.7, .08, .03), HAZ, b=.005, cuts=6, colorfn=hazard)
    for x, y in ((-.82, -.82), (.82, -.82), (-.82, .82), (.82, .82)):
        rbox(M, (x, y, 1.3), (.1, .1, 2.6), STEEL_D, b=.02)
    for z in (1.0, 2.55):
        for sx in (-1, 1):
            rbox(M, (sx * .82, 0, z), (.05, 1.6, .05), STEEL_D, b=.01)
        rbox(M, (0, -.82, z), (1.6, .05, .05), STEEL_D, b=.01)
    rbox(M, (.6, -.78, 1.1), (.22, .1, .3), "#d8d4c4", b=.03)
    ell(M, (.6, -.72, 1.16), (.05, .03, .05), "#34c759", glow=True)
    ell(M, (.6, -.72, 1.04), (.05, .03, .05), "#e0413a", glow=True)
    return M

def _banner_rod(M, metal, tip):
    """the hardware a wall banner hangs from (the banner itself is a picture the game lays on a cloth plane):
    two wall brackets, a rod across, round finials and a tasselled cord. Back against the wall at y = 0."""
    z, y = 1.53, .075
    for x in (.12, .88):
        rbox(M, (x, .012, z), (.07, .024, .12), metal, b=.01)              # wall plate
        cyl(M, (x, .02, z), (x, y, z), .014, metal, segs=8)                 # arm
        cyl(M, (x, y - .02, z), (x, y + .02, z), .034, metal, segs=12)      # ring round the rod
    cyl(M, (.03, y, z), (.97, y, z), .02, metal, segs=12)
    for x in (.02, .98):
        ell(M, (x, y, z), (.04, .04, .04), tip, segs=14, rings=8)
    for x0, x1 in ((.1, .3), (.9, .7)):   # the cord, looping up from the rod
        tube(M, [(x0, y + .01, z), ((x0 + x1) / 2, y + .015, z + .13), (x1, y + .01, z)], .007, tip, res=6, segs=6, bev_res=1)
    for x in (.05, .95):   # tassels
        cyl(M, (x, y, z - .02), (x, y, z - .16), .012, tip, segs=6)
        cyl(M, (x, y, z - .16), (x, y, z - .24), .024, tip, segs=8, r2=.03)

def us_flag():
    """Old Glory's wall hanging: a polished brass rod with gold finials (the flag is painted on in the game)"""
    M = Model(); _banner_rod(M, "#c89a3a", "#f2c21a"); return M

def guard_flag():
    """the National Guard flag's wall hanging: a steel rod with silver finials (the flag is painted on in the game)"""
    M = Model(); _banner_rod(M, "#8a9298", "#d8dce0"); return M

def assault_rifle():
    """the bunker's assault rifle: a better tactical rifle (long axis down the hand rig's -y like the others):
    a ribbed handguard, a curved 30-round magazine, carry handle with a scope, olive furniture"""
    M = Model()
    rbox(M, (0, 0, .13), (.12, .19, .5), "#2e3438", b=.024)                       # receiver
    rbox(M, (0, 0, -.32), (.13, .15, .42), GUARD_OD, b=.03)                        # handguard
    for k in range(6):
        rbox(M, (0, 0, -.16 - k * .065), (.14, .16, .02), "#3e4a2a", b=.006)
    cyl(M, (0, 0, -.53), (0, 0, -.97), .03, "#24292d", segs=12)                    # barrel
    rbox(M, (0, 0, -.95), (.07, .07, .09), "#383c42", b=.014)                      # muzzle brake
    rbox(M, (0, .03, -.56), (.03, .1, .05), "#24292d", b=.008)                     # front sight
    rbox(M, (0, 0, .5), (.09, .15, .3), GUARD_OD, b=.02)                           # stock
    rbox(M, (0, .01, .67), (.1, .2, .07), "#24292d", b=.015)
    rbox(M, (0, .14, .06), (.05, .06, .22), "#24292d", b=.012)                     # carry handle
    cyl(M, (0, .19, -.06), (0, .19, .18), .03, "#1a1e22", segs=12)                  # scope
    ell(M, (0, .19, -.065), (.022, .022, .01), "#5ab8ff", segs=10, rings=6, glow=True)
    tube(M, [(0, -.12, -.02), (0, -.26, -.06), (0, -.36, -.02)], .045, "#24292d", res=2, segs=8)   # curved magazine
    rbox(M, (0, -.14, .17), (.09, .13, .12), "#242f36", b=.03, rot=(18, 0, 0))     # grip
    return M

def flesh_ball():
    """the thing in containment: a ball of flesh 3 tiles across, the infected fused into it, arms and heads pushing
    out of the surface, tumours and veins all over. Centred on its middle (the game rolls it)."""
    M = Model(subtle=.035); R = 1.42; rng = random.Random(3110)
    els = [('BALL', (0, 0, 0), R * 1.12)]
    for k in range(16):
        a, b = rng.uniform(0, math.tau), rng.uniform(-1.3, 1.3)
        d = R * rng.uniform(.75, .9); p = (math.cos(a) * math.cos(b) * d, math.sin(a) * math.cos(b) * d, math.sin(b) * d)
        els.append(('BALL', p, rng.uniform(.35, .6)))
    blobs(M, els, "#8d3650", res=.07, colorfn=veined_flesh(1.6))
    def surf(a, b, d=R): return (math.cos(a) * math.cos(b) * d, math.sin(a) * math.cos(b) * d, math.sin(b) * d)
    skin = ("#b9c0a2", "#aab49c", "#c4bba8", "#b0a89a")
    for k in range(9):   # heads half sunk in
        a, b = rng.uniform(0, math.tau), rng.uniform(-1.1, 1.1); c = surf(a, b, R * .98); col = rng.choice(skin)
        ell(M, c, (.2, .2, .23), col, segs=14, rings=9)
        o = Vector(c).normalized()
        for sx in (-1, 1):
            side = o.cross(Vector((0, 0, 1))).normalized() if abs(o.z) < .95 else Vector((1, 0, 0))
            ell(M, tuple(Vector(c) + o * .17 + side * sx * .07 + Vector((0, 0, .04))), (.035, .035, .035), "#ffe36a", segs=8, rings=6, glow=True)
        ell(M, tuple(Vector(c) + o * .18 - Vector((0, 0, .07))), (.06, .03, .04), "#3a0f1e", segs=8, rings=6)
    for k in range(10):  # arms reaching out
        a, b = rng.uniform(0, math.tau), rng.uniform(-1.2, 1.2); o = Vector(surf(a, b, 1)); side = o.cross(Vector((0, 0, 1))).normalized() if abs(o.z) < .95 else Vector((1, 0, 0))
        p0 = o * R * .9; p1 = o * (R + .35) + side * rng.uniform(-.2, .2); p2 = o * (R + .55) + side * rng.uniform(-.35, .35) + Vector((0, 0, rng.uniform(-.2, .2)))
        tube(M, [tuple(p0), tuple(p1), tuple(p2)], .065, rng.choice(skin), r_end=.045, segs=8)
        ell(M, tuple(p2), (.07, .07, .07), rng.choice(skin), segs=10, rings=7)
    for k in range(22):  # tumours
        c = surf(rng.uniform(0, math.tau), rng.uniform(-1.4, 1.4), R * 1.02)
        ell(M, c, (rng.uniform(.08, .2),) * 3, rng.choice(("#e47a92", "#c85a78", "#f09aac", "#b4485e")), segs=10, rings=7)
    for k in range(8):   # veins wrapping round
        a0, b0 = rng.uniform(0, math.tau), rng.uniform(-1, 1)
        pts = [surf(a0 + t * 1.3, b0 + math.sin(t * 3) * .3, R * 1.05) for t in (0, .25, .5, .75, 1)]
        tube(M, pts, .03, "#4a1426", segs=6)
    return M

def radar():
    """the advanced military radar the Guard came for: a 2 x 2 armoured base, a phased-array panel tilted up on a
    turntable, a dish, status lights (front +y)"""
    M = Model()
    rbox(M, (0, 0, .2), (1.8, 1.8, .4), GUARD_OD, b=.06, cuts=3)
    rbox(M, (0, 0, .42), (1.84, 1.84, .05), HAZ, b=.01, cuts=8, colorfn=hazard)
    cyl(M, (0, 0, .44), (0, 0, .62), .55, STEEL_D, segs=32, bev=.04)
    rbox(M, (0, 0, .8), (.3, .3, .4), STEEL, b=.04)
    rbox(M, (0, .05, 1.35), (1.3, .14, .95), "#3a4436", b=.05, rot=(-20, 0, 0))   # the array panel
    for i in range(6):
        for j in range(4):
            rbox(M, (-.5 + i * .2, .14 + j * .055, 1.0 + j * .2), (.15, .03, .15), "#5a6a80", b=.015, rot=(-20, 0, 0))
    cyl(M, (.62, -.5, .62), (.62, -.5, 1.4), .03, STEEL_D, segs=10)
    lathe(M, (.62, -.5, 1.4), [(.0001, 0), (.18, .04), (.3, .12), (.32, .14), (.0001, .06)], "#d8dce0", segs=24)
    for k, col in enumerate(("#34c759", "#ffd23a", "#5ab8ff")):
        ell(M, (-.6 + k * .14, .92, .3), (.04, .03, .04), col, segs=10, rings=6, glow=True)
    rbox(M, (-.55, .9, .22), (.5, .04, .18), "#2a3024", b=.02)
    return M

BUNKER_BUILD = {"bunker_light": bunker_light, "bunker_vent": bunker_vent, "bunker_desk": bunker_desk, "bunker_locker": bunker_locker,
                "bunker_bunk": bunker_bunk, "bunker_shelf": bunker_shelf, "bunker_rack": bunker_rack, "bunker_console": bunker_console,
                "bunker_tank": bunker_tank, "bunker_flight": bunker_flight, "bunker_lift": bunker_lift, "humvee": lambda: humvee(),
                "us_flag": us_flag, "bunker_chest": bunker_chest, "bunker_chest_lid": bunker_chest_lid, "bunker_crate": bunker_crate, "bunker_barrels": bunker_barrels, "guard_flag": guard_flag, "assault_rifle": assault_rifle, "flesh_ball": flesh_ball, "radar": radar}

DEF_BUILD = {"fence_stone": fence_stone, "fence_post_stone": fence_post_stone, "gate_frame_stone": gate_frame_stone, "gate_leaf_stone": gate_leaf_stone,
             "monolith": monolith, "turret_base": turret_base, "turret_head": turret_head, "turret_sandbags": turret_sandbags}


MALL_BUILD = {"mall_escalator": mall_escalator, "mall_palm": mall_palm, "mall_palm_tall": mall_palm_tall, "mall_fountain": mall_fountain,
              "mall_bench": mall_bench, "mall_pillar": mall_pillar, "mall_kiosk": mall_kiosk, "mall_table": mall_table, "mall_trash": mall_trash,
              **{"mall_arcade%d" % v: (lambda v=v: mall_arcade(v)) for v in range(3)}, "mall_rack": mall_rack, "mall_tvwall": mall_tvwall,
              "mall_eshelf": mall_eshelf, "mall_desk": mall_desk, "mall_pedestal": mall_pedestal, "mall_seats": mall_seats,
              **{"mall_barricade%d" % v: (lambda v=v: mall_barricade(v)) for v in range(3)}, "radion": radion}


# ---------------------------------------------------------------- Road Blockade: Highway 9's jam, the air strike, the horde
def _slab(M, pts, z0, z1, col, colorfn=None, glow=False):
    """A flat shape in the x-y plane (pts = [(x, y)]) from height z0 to z1."""
    bm = bmesh.new()
    a = [bm.verts.new((x, y, z0)) for x, y in pts]; b = [bm.verts.new((x, y, z1)) for x, y in pts]
    bm.faces.new(list(reversed(a))); bm.faces.new(b)
    for k in range(len(pts)):
        j = (k + 1) % len(pts); bm.faces.new((a[k], a[j], b[j], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    M.add_bm(bm, col, glow, smooth=False, colorfn=colorfn)

def _star(cx, cy, r, inner=.4, rot=90):
    return [(cx + math.cos(math.radians(rot + k * 36)) * r * (1 if k % 2 == 0 else inner), cy + math.sin(math.radians(rot + k * 36)) * r * (1 if k % 2 == 0 else inner)) for k in range(10)]

def _ngon2(cx, cy, r, n=20): return [(cx + math.cos(math.tau * k / n) * r, cy + math.sin(math.tau * k / n) * r) for k in range(n)]

# ---- shaping helpers: real silhouettes instead of stacked boxes
def side_body(M, pts, half, col, bev=.07, segs=3, taper=None, colorfn=None, glow=False, at=0.0, dense=None):
    """A body drawn as its side view (pts = [(y, z)] going round the outline) pushed out across the width
    (x from at - half to at + half), every sharp edge bevelled round. taper(z) -> width factor (tumblehome)."""
    bm = bmesh.new()
    def w(z): return half * (taper(z) if taper else 1)
    a = [bm.verts.new((at - w(z), y, z)) for y, z in pts]; b = [bm.verts.new((at + w(z), y, z)) for y, z in pts]
    bm.faces.new(a); bm.faces.new(list(reversed(b)))
    for k in range(len(pts)):
        j = (k + 1) % len(pts); bm.faces.new((a[k], b[k], b[j], a[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bev:
        edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(25)]
        bmesh.ops.bevel(bm, geom=edges, offset=bev, segments=segs, profile=.5, affect='EDGES', clamp_overlap=True)
    M.add_bm(bm, col, glow, smooth=True, colorfn=colorfn, dense=dense)

def loft(M, secs, col, segs=28, colorfn=None, glow=False, power=2.0, dense=None):
    """A smooth body through cross-sections along y: secs = [(y, cx, cz, rx, rz)] (rounded-rectangle sections
    when power > 2). The ends are closed."""
    bm = bmesh.new(); rings = []
    def sp(v, p): return math.copysign(abs(v) ** (2 / p), v)
    for s in secs:
        y, cx, cz, rx, rz = s[:5]; p = s[5] if len(s) > 5 else power
        rings.append([bm.verts.new((cx + sp(math.cos(math.tau * k / segs), p) * rx, y, cz + sp(math.sin(math.tau * k / segs), p) * rz)) for k in range(segs)])
    for i in range(len(rings) - 1):
        for k in range(segs):
            j = (k + 1) % segs; bm.faces.new((rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k]))
    for r in (rings[0], rings[-1]):
        c = bm.verts.new(sum((v.co for v in r), Vector()) / segs)
        for k in range(segs): bm.faces.new((c, r[(k + 1) % segs], r[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    M.add_bm(bm, col, glow, smooth=True, colorfn=colorfn, dense=dense)

def plate(M, pts, z0, z1, col, bev=.05, colorfn=None, glow=False, dense=None):
    """A flat shape in plan (pts = [(x, y)]) from z0 to z1 with its rim bevelled round: wings, fins laid flat."""
    bm = bmesh.new()
    a = [bm.verts.new((x, y, z0)) for x, y in pts]; b = [bm.verts.new((x, y, z1)) for x, y in pts]
    bm.faces.new(list(reversed(a))); bm.faces.new(b)
    for k in range(len(pts)):
        j = (k + 1) % len(pts); bm.faces.new((a[k], a[j], b[j], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bev:
        edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(25)]
        bmesh.ops.bevel(bm, geom=edges, offset=bev, segments=2, profile=.5, affect='EDGES', clamp_overlap=True)
    M.add_bm(bm, col, glow, smooth=True, colorfn=colorfn, dense=dense)

def side_decal(M, pts, x, col, out=1):
    """A flat painted shape on a side (pts = [(y, z)]), facing out (+x when out > 0)."""
    bm = bmesh.new(); vs = [bm.verts.new((x, y, z)) for y, z in pts]
    bm.faces.new(vs if out > 0 else list(reversed(vs))); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        if f.normal.x * out < 0: f.normal_flip()
    M.add_bm(bm, col, smooth=False)

def _arc(cy, cz, r, a0, a1, n=10): return [(cy + math.cos(a) * r, cz + math.sin(a) * r) for a in (a0 + (a1 - a0) * k / n for k in range(n + 1))]

CHAR, CHAR2, ASH, RUST, RUST2, HOLE = "#2f2d2b", "#3a3734", "#5c5852", "#8a4e2e", "#a8653a", "#141312"

def charred(k, remnant=None):
    """Burnt paint in the game's flat style: charcoal, with pale ash settled on the flat tops."""
    def fn(c, n):
        if n.z > .55: return ASH if vnoise(c.x * 1.4 + k, c.y * 1.2) > .5 else CHAR2
        return CHAR if vnoise(c.x * .9 + k, c.y * .7 + c.z) < .55 else CHAR2
    return fn

def _blob(cy, cz, ry, rz, k, n=14, rough=.28):
    """An irregular painted patch (rust, soot) in a side's y-z plane."""
    r = _rng(k); return [(cy + math.cos(a) * ry * (1 + r.uniform(-rough, rough)), cz + math.sin(a) * rz * (1 + r.uniform(-rough, rough))) for a in (math.tau * i / n for i in range(n))]

def _rust_and_soot(M, k, half, arches, windows=(), remnant=None, low=.3, high=.6):
    """Rust creeping out from each wheel arch on both sides: one ragged band round the arch, wider over the
    top where the water sat, in a muted brown that sits into the char."""
    r = _rng(k)
    for sx in (-1, 1):
        x = sx * (half + .006)
        for wy, wz, wr in arches:
            ph, n = r.uniform(0, 6), 18
            outer = [(wy + math.cos(a) * rr, wz + math.sin(a) * rr) for a, rr in
                     ((math.pi * i / n, wr + .05 + .1 * math.sin(math.pi * i / n) + .04 * math.sin(i * 1.7 + ph)) for i in range(n + 1))]
            side_decal(M, outer + list(reversed(_arc(wy, wz, wr - .01, 0, math.pi, n))), x, "#5e3824", sx)

def _wheel(M, x, y, z, r, rim_only, side):
    if rim_only:   # the tyre burnt away: a bare steel rim, sitting low
        cyl(M, (x - side * .08, y, z), (x + side * .08, y, z), r * .8, "#5a554e", 22, bev=.05)
        cyl(M, (x + side * .06, y, z), (x + side * .09, y, z), r * .45, "#7e786c", 16, bev=.02)
        cyl(M, (x + side * .085, y, z), (x + side * .1, y, z), r * .14, "#4a463e", 10, bev=.01)
    else:
        cyl(M, (x - side * .09, y, z), (x + side * .09, y, z), r, "#1a1a1c", 22, bev=.06)
        cyl(M, (x + side * .08, y, z), (x + side * .1, y, z), r * .5, "#8a8a86", 14, bev=.01)

def burnt_car(k, remnant):
    """A sedan burnt out in the jam: the same family as the town's cars, but a real sedan outline (long bonnet,
    raked windscreen, a boot) gone to charcoal. No glass: the cabin is a black shell seen through bare pillars,
    soot streaked up from the holes, rust eating out from the arches, the bonnet buckled into a peak, the roof
    sagging, sat low on bare rims."""
    M = Model(subtle=.04); r = _rng(k + 40); half = .74; fn = charred(k)
    body = [(-1.74, .2), (1.74, .2), (1.8, .44), (1.72, .64), (.66, .74), (-1.0, .74), (-1.66, .72), (-1.78, .5)]
    side_body(M, body, half, CHAR, bev=.09, colorfn=fn)
    cab = [(.66, .72), (.1, 1.14), (-.6, 1.15), (-1.0, .72)]
    side_body(M, [(y, z - .02) for y, z in cab], half * .86, HOLE, bev=.04, taper=lambda z: 1 - (z - .7) * .3)   # the gutted cabin
    sag = r.uniform(.05, .11)
    side_body(M, [(.16, 1.13 - sag * .4), (-.62, 1.14 - sag * .2), (-.62, 1.2 - sag * .2), (.16, 1.19 - sag * .4)], half * .76, CHAR2, bev=.02, colorfn=fn)   # the roof
    for sx in (-1, 1):   # the pillars, all that's left of the glasshouse
        xw = sx * half * .74
        tube(M, [(xw * 1.08, .64, .76), (xw, .14, 1.15)], .045, CHAR2, res=1, segs=6, bev_res=1)
        tube(M, [(xw * 1.08, -.22, .76), (xw, -.24, 1.16)], .04, CHAR2, res=1, segs=6, bev_res=1)
        tube(M, [(xw * 1.08, -.98, .76), (xw, -.6, 1.16)], .05, CHAR2, res=1, segs=6, bev_res=1)
        for wy in (1.12, -1.12):   # dark wheel arches round bare rims
            side_decal(M, _arc(wy, .2, .42, 0, math.pi, 14), sx * (half + .004), HOLE, sx)
            _wheel(M, sx * (half - .1), wy, .24, .34, True, sx)
        rbox(M, (sx * .5, 1.79, .56), (.3, .06, .14), HOLE, b=.03)            # empty headlights
        rbox(M, (sx * .52, -1.8, .58), (.28, .06, .12), "#5a2a24", b=.03)     # cracked tail lights
    _rust_and_soot(M, k, half, [(1.12, .2, .42), (-1.12, .2, .42)])
    side_body(M, [(.7, .74), (1.2, .86), (1.7, .66), (1.7, .7), (1.2, .9), (.7, .78)], half * .94, CHAR2, bev=.015, colorfn=fn)   # the bonnet, buckled up into a peak
    side_body(M, [(-1.02, .74), (-1.6, .73), (-1.6, .77), (-1.02, .78)], half * .94, CHAR2, bev=.015, colorfn=fn)                 # the boot lid
    for sy in (-1, 1):
        rbox(M, (0, sy * 1.84, .34), (half * 1.94, .12, .14), "#6e6a62", b=.05, rot=(0, sy * r.uniform(3, 7), 0))   # bumpers, drooping
    for _ in range(2):   # ash on the road round it
        ell(M, (r.uniform(-.9, .9), r.uniform(-1.8, 1.8), .0), (r.uniform(.25, .4), r.uniform(.25, .45), .006), "#3e3a36", segs=12, rings=4)
    return M

def burnt_van():
    """A panel van burnt out: a tall box body with a short snout and cab, no glass, the side door gone (lying
    beside it), rust round the arches and soot up the sides, in the same flat style."""
    M = Model(subtle=.04); half = .8; fn = charred(9)
    body = [(-1.86, .24), (1.86, .24), (1.92, .5), (1.86, .86), (1.42, .96), (1.02, 1.62), (.9, 1.76), (-1.86, 1.76), (-1.9, .5)]
    side_body(M, body, half, CHAR, bev=.11, colorfn=fn)
    for sx in (-1, 1):
        side_decal(M, [(1.3, 1.02), (.98, 1.54), (.55, 1.54), (.55, 1.02)], sx * (half + .006), HOLE, sx)   # cab windows, empty
        for wy in (1.2, -1.2):
            side_decal(M, _arc(wy, .24, .42, 0, math.pi, 14), sx * (half + .004), HOLE, sx)
            _wheel(M, sx * (half - .1), wy, .28, .34, True, sx)
    _rust_and_soot(M, 9, half, [(1.2, .24, .42), (-1.2, .24, .42)])
    side_decal(M, [(.35, .32), (-.95, .32), (-.95, 1.5), (.35, 1.5)], half + .009, HOLE, 1)        # the side doorway
    p0, p1 = Vector((1.42, .96)), Vector((1.02, 1.62)); d = p1 - p0; nrm = Vector((d.y, -d.x)).normalized() * .012
    q = [p0 + d * t + nrm for t in (.14, .9)]
    bm = bmesh.new(); vs = [bm.verts.new((x, q[i].x, q[i].y)) for i, x in ((0, -half + .14), (0, half - .14), (1, half - .14), (1, -half + .14))]
    bm.faces.new(vs); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        if f.normal.y < 0: f.normal_flip()
    M.add_bm(bm, HOLE, smooth=False)                                                              # the windscreen hole
    rbox(M, (0, 1.95, .36), (half * 1.94, .12, .15), "#6e6a62", b=.05)
    rbox(M, (half + .35, -.3, .05), (.08, 1.3, 1.15), CHAR2, b=.04, colorfn=fn, rot=(0, 82, 3))  # the sliding door, fallen
    return M

def burnt_stack():
    """Two wrecks, one shoved up on top of the other at an angle: the blockade's walls (front +y)."""
    M = burnt_car(3, "#9a3a2e")
    top = burnt_car(11, "#3a5a8a")
    rot = Matrix.Translation((.08, .25, .8)) @ Matrix.Rotation(math.radians(-12), 4, 'Y') @ Matrix.Rotation(math.radians(8), 4, 'Z') @ Matrix.Rotation(math.radians(-5), 4, 'X')
    nm = rot.to_3x3()
    for glow, part in top.parts.items():   # stored in game axes, scaled ints: (x, z, y) * 2000, normals * 127
        dst = M.parts.setdefault(glow, {"verts": {}, "p": [], "n": [], "c": [], "i": [], "pal": []})
        base = len(dst["p"]) // 3
        for i in range(0, len(part["p"]), 3):
            v = rot @ Vector((part["p"][i] / 2000, part["p"][i + 2] / 2000, part["p"][i + 1] / 2000))
            dst["p"] += [round(v.x * 2000), round(v.z * 2000), round(v.y * 2000)]
            n = (nm @ Vector((part["n"][i] / 127, part["n"][i + 2] / 127, part["n"][i + 1] / 127))).normalized()
            dst["n"] += [round(n.x * 127), round(n.z * 127), round(n.y * 127)]
        for ci in part["c"]:
            col = part["pal"][ci]
            if col not in dst["pal"]: dst["pal"].append(col)
            dst["c"].append(dst["pal"].index(col))
        dst["i"] += [i + base for i in part["i"]]
    return M

def road_hut():
    """A survivor's hut on the verge, 4 x 3: a frame of posts, walls of rusty corrugated sheet, plywood and a car
    door, a blue tarp roof roped down, pallets for a floor, a stove pipe, crates and a camp chair (front +y open)."""
    M = Model(); r = _rng(5); W2, D2, H = 1.85, 1.3, 1.7
    def corr(base):
        def fn(c, n):
            k = int((c.x + c.y) * 16) % 2
            v = vnoise(c.x * 3 + 4, c.z * 3 + c.y)
            col = base if v < .55 else "#8a4a26" if v > .75 else "#9a8a72"
            return _shade(col, .86 if k else 1.0)
        return fn
    for x, y in ((-W2, -D2), (W2, -D2), (-W2, D2), (W2, D2), (0, -D2)):
        rbox(M, (x, y, H / 2), (.12, .12, H + .1), "#6a4a2a", b=.02)
    for sx in (-1, 1):   # side walls: corrugated sheet, rusting
        for k, yy in enumerate((-.7, .2, .9)):
            rbox(M, (sx * W2, yy, .75 + (k % 2) * .05), (.04, .95, 1.35), "#a8a8a0", b=.01, cuts=6, colorfn=corr(r.choice(["#a8a8a0", "#8e9290"])), rot=(r.uniform(-3, 3), 0, 0))
    for k, xx in enumerate((-1.3, -.4, .5, 1.35)):   # the back wall
        rbox(M, (xx, -D2, .78), (.95, .04, 1.4), "#a8a8a0", b=.01, cuts=6, colorfn=corr(r.choice(["#a8a8a0", "#9aa0a4", "#c0a070"])), rot=(0, r.uniform(-3, 3), 0))
    rbox(M, (-1.25, D2, .55), (1.1, .05, 1.0), "#c8a878", b=.02, cuts=3, colorfn=grain("#c8a878", "#a88a5a", "#d8bc8c"))   # plywood front left
    rbox(M, (-1.25, D2 + .03, .62), (.7, .02, .08), "#c8302a", b=.005, rot=(0, 35, 0))   # a red X sprayed on it
    rbox(M, (-1.25, D2 + .03, .62), (.7, .02, .08), "#c8302a", b=.005, rot=(0, -35, 0))
    rbox(M, (1.3, D2, .52), (1.0, .08, .8), "#3a5a7a", b=.05, rot=(0, 0, 4))             # a car door for the front right
    rbox(M, (1.3, D2 + .045, .72), (.7, .02, .3), "#4a6a7e", b=.01, rot=(0, 0, 4))
    def tarp(u, v):   # the tarp roof, sagging between the posts, overhanging the front
        x = -W2 - .2 + u * (W2 * 2 + .4); y = -D2 - .2 + v * (D2 * 2 + .6)
        return (x, y, H + .08 - math.sin(u * math.pi) * .04 - math.sin(v * math.pi) * .14 + (y - D2) * -.06 + math.sin(u * 9 + v * 4) * .015)
    sheet(M, tarp, 22, 16, "#2a6ab8", colorfn=lambda c, n: "#3a7ac8" if vnoise(c.x * 2, c.y * 2) > .6 else "#2a6ab8")
    for x in (-W2, W2):
        tube(M, [(x - .1, -D2 - .2, H + .1), (x, 0, H + .1), (x + .05, D2 + .3, H + .05), (x + .1, D2 + .5, .05)], .015, "#d8c898", res=2, segs=5, bev_res=1)
    for i in range(3):   # pallets
        for j in range(2):
            x, y = -1.2 + i * 1.2, -.6 + j * 1.1
            for k in range(5):
                rbox(M, (x, y - .4 + k * .2, .08), (1.05, .14, .03), "#b89060", b=.01)
            for k in (-1, 1):
                rbox(M, (x + k * .45, y, .04), (.1, 1.0, .07), "#9a7448", b=.01)
    cyl(M, (1.4, -1.0, .1), (1.4, -1.0, .6), .2, "#3a3a3c", 14)                           # a stove, its pipe out through the roof
    cyl(M, (1.4, -1.0, .6), (1.4, -1.0, H + .5), .06, "#5a5a5c", 10)
    cyl(M, (1.4, -1.0, H + .5), (1.4, -1.0, H + .56), .11, "#4a4a4c", 10)
    rbox(M, (-1.3, -.7, .45), (.7, .5, .5), "#8a6a3a", b=.03, cuts=2, colorfn=grain("#8a6a3a", "#6a4a24", "#a8844e"))   # crates and a bedroll
    rbox(M, (-1.2, -.7, .82), (.5, .4, .25), "#6a7a48", b=.04)
    ell(M, (.2, -.8, .25), (.55, .3, .12), "#4a6a3a", segs=12, rings=6)
    rbox(M, (2.3, .9, .3), (.55, .45, .45), "#6a7a48", b=.03)                              # outside: a crate, a jerrycan, a camp chair
    rbox(M, (2.35, .2, .2), (.2, .3, .38), "#c8302a", b=.04)
    for sx in (-1, 1):
        cyl(M, (1.0 + sx * .2, 2.0, 0), (1.0 - sx * .2, 1.7, .45), .015, "#3a3a3c", 6)
    rbox(M, (1.0, 1.85, .42), (.45, .35, .04), "#2a6ab8", b=.01, rot=(-8, 0, 0))
    return M

def road_generator():
    """A petrol generator in a yellow tube frame, its cable coiled across the road to the TV (1 x 1, centred)."""
    M = Model()
    for sx in (-1, 1):
        tube(M, [(sx * .28, -.22, .04), (sx * .28, -.22, .5), (sx * .28, .22, .5), (sx * .28, .22, .04), (sx * .28, -.22, .04)], .02, "#2a2a2c", res=2, segs=6, bev_res=1)
    rbox(M, (0, 0, .2), (.48, .38, .26), "#e8b020", b=.04)
    rbox(M, (0, 0, .37), (.5, .4, .14), "#f2c42a", b=.05)
    rbox(M, (.1, .0, .46), (.2, .22, .06), "#ffd860", b=.03)    # the shine on the tank
    cyl(M, (-.12, .0, .44), (-.12, .0, .5), .04, "#2a2a2c", 10)
    rbox(M, (0, .2, .18), (.3, .02, .14), "#2a2a2c", b=.01)
    for k in range(7):
        ring(M, (.15 + k * .005, .32, .02 + k * .012), .12, .012, "#1a1a1c", n=14)
    tube(M, [(.15, .2, .2), (.3, .35, .06), (.45, .5, .02), (.5, .7, .02)], .014, "#1a1a1c", res=3, segs=5, bev_res=1)
    return M

def supply_crate():
    """An airdropped supply crate: olive plywood strapped with white bands, steel corners, a stencilled star,
    its parachute heaped behind it (1 x 1, centred)."""
    M = Model()
    rbox(M, (0, 0, .3), (.82, .7, .6), GUARD_OD, b=.04, cuts=3, colorfn=grain(GUARD_OD, "#4a5632", "#66744a"))
    rbox(M, (0, 0, .61), (.86, .74, .05), "#4a5632", b=.02)
    rbox(M, (-.12, -.08, .64), (.4, .3, .01), "#7e8e5a", b=.005)      # the glossy highlight on the lid
    for x in (-.25, .25):
        rbox(M, (x, 0, .32), (.07, .72, .64), "#e8e4d4", b=.01)
    for sx in (-1, 1):
        for sy in (-1, 1):
            rbox(M, (sx * .41, sy * .35, .3), (.06, .06, .64), STEEL, b=.015)
    _slab(M, [(x, y) for x, y in _star(0, 0, .1)], .3, .31, "#f4f2e8")
    prism2(M, [(x, z) for x, z in _star(0, .32, .1)], .352, .356, "#f4f2e8")
    blobs(M, [('BALL', (r_x, -.55 + r_y, .12), .22) for r_x, r_y in ((-.25, 0), (0, -.1), (.25, .02), (-.05, .1), (.15, -.2))], "#e8e4d4", res=.03,
          colorfn=lambda c, n: "#c8302a" if vnoise(c.x * 6, c.y * 6) > .7 else "#e8e4d4")
    for x in (-.3, .3):
        tube(M, [(x, -.36, .5), (x * 1.2, -.55, .3), (x * 1.4, -.7, .1)], .008, "#d8c898", res=2, segs=4, bev_res=1)
    return M

AIR, AIR_U, AIR_D, GLASS, FRAME = "#7e8a6a", "#b8c0aa", "#5e6a4e", "#4a6a7e", "#5a6650"
def _air_skin(top, under, sheen, panel=1.25, grime=None):
    """Painted metal, textured like the cabin's logs (a few close shades from soft noise, painted per corner on
    fine triangles): the paint mottled light and dark, faded paler on the top surfaces, thin darker panel seams
    across the fuselage and along the wings, rivet-dark flecks, and soot streaks trailing back from the engines."""
    def pal(base):
        return [_shade(base, f) for f in (.94, .97, 1.0, 1.03, 1.06)]
    P_top, P_under, P_sheen = pal(top), pal(under), pal(sheen)
    def fn(c, n):
        g = .75 * vnoise(c.x * .55 + 3.1, c.y * .45 + c.z * .4) + .25 * vnoise(c.x * 1.4, c.y * 1.2 + c.z * 1.1)
        P = P_under if n.z < -.45 else P_top
        col = P[min(4, int(g * 5.4))]
        if panel and (abs(((c.y + 50) % panel) - panel / 2) < .028 or (n.z > .5 and abs(((c.x + 50) % (panel * 1.6)) - panel * .8) < .03)):
            col = _shade(col, .9)   # panel seams
        if grime and grime(c, n): col = _shade(col, .8 if vnoise(c.x * 3, c.y * 1.2) > .45 else .87)
        return col
    return fn

def _roundel(M, cx, cy, z, r, up=True):
    _slab(M, _ngon2(cx, cy, r, 28), z, z + .02, "#2a4a8a")
    _slab(M, _star(cx, cy, r * .9), z + .02, z + .035, "#f4f4f0")

def bomber():
    """The heavy bomber that lands on Highway 9: a long lofted fuselage that swells from a glazed nose and
    sweeps up into the tail, tapered high wings 28 tiles across with four engines in smooth nacelles (their
    propellers are bomber_prop, spun by the game), a tall rounded fin, cockpit glass, gear down, white stars.
    Olive drab, pale underneath, in the game's soft flat style. Origin on the ground under the middle of the
    fuselage; front +y."""
    M = Model(); zc = 2.6; skin = _air_skin(AIR, AIR_U, "#8c987a", panel=1.4,
        grime=lambda c, n: c.y < -.2 and c.y > -3.4 and n.z > .2 and abs(c.z - (zc + 1.9)) < .3 and any(abs(abs(c.x) - e) < .28 + (-c.y) * .05 for e in (4.6, 8.8)))
    loft(M, [(10.9, 0, zc - .35, .2, .2), (10.6, 0, zc - .3, .72, .66), (10.0, 0, zc - .2, 1.12, 1.06), (9.0, 0, zc - .05, 1.42, 1.38),
             (7.6, 0, zc, 1.55, 1.52, 2.3), (2.0, 0, zc, 1.6, 1.55, 2.4), (-3.5, 0, zc + .1, 1.55, 1.5, 2.3), (-6.5, 0, zc + .55, 1.18, 1.12),
             (-9.0, 0, zc + 1.2, .66, .7), (-11.2, 0, zc + 1.75, .22, .26)], AIR, segs=32, colorfn=skin, dense=.75)
    ell(M, (0, 10.35, zc - .32), (.86, .62, .72), GLASS, segs=24, rings=14)                                # the glazed nose
    loft(M, [(8.9, 0, zc + 1.05, .02, .02), (8.6, 0, zc + 1.2, .9, .32), (7.6, 0, zc + 1.42, 1.05, .32), (7.0, 0, zc + 1.48, .95, .26), (6.7, 0, zc + 1.48, .02, .02)], GLASS, segs=20)   # the cockpit canopy
    for x in (-.5, 0, .5):
        tube(M, [(x * .9, 8.75, zc + 1.22), (x, 8.0, zc + 1.62), (x, 7.0, zc + 1.66)], .03, FRAME, res=4, segs=6, bev_res=1)
    for sx in (-1, 1):
        for k in range(6):
            ell(M, (sx * 1.56, 4.6 - k * 1.5, zc + .35), (.03, .2, .2), "#3a4a56", segs=12, rings=6)       # portholes
        for k in range(3):   # cockpit side windows
            side_decal(M, [(8.5 - k * .55, zc + .7), (8.05 - k * .55, zc + .7), (8.05 - k * .55, zc + 1.05), (8.4 - k * .55, zc + 1.05)], sx * (1.51 - k * .015), GLASS, sx)
    # the fin: a thick rounded plate, swept back
    side_body(M, [(-7.6, zc + 1.2), (-11.0, zc + 1.6), (-11.9, zc + 6.6), (-10.6, zc + 6.7)], .2, AIR, bev=.16, segs=3, colorfn=skin, dense=.75)
    side_body(M, [(-11.1, zc + 5.9), (-11.95, zc + 6.6), (-10.6, zc + 6.7), (-10.4, zc + 6.1)], .22, "#c8302a", bev=.12, segs=3)   # its red tip
    plate(M, [(0, -9.0), (5.6, -10.4), (5.6, -11.4), (0, -11.6), (-5.6, -11.4), (-5.6, -10.4)], zc + 1.7, zc + 1.95, AIR, bev=.1, colorfn=skin, dense=.75)   # tailplane
    WZ = zc + 1.4
    wing = [(0, 2.4), (14, 1.25), (14.2, .9), (14, -.55), (0, -1.5), (-14, -.55), (-14.2, .9), (-14, 1.25)]
    plate(M, wing, WZ, WZ + .5, AIR, bev=.2, colorfn=skin, dense=.75)                                                      # the wing, tapered
    for sx in (-1, 1):
        plate(M, [(sx * 12.9, 1.44), (sx * 14, 1.25), (sx * 14.2, .9), (sx * 14, -.55), (sx * 12.9, -.6)], WZ - .01, WZ + .51, "#c8302a", bev=.18)
        for ex in (4.6, 8.8):   # the engines: smooth nacelles slung under the wing, with exhaust stubs
            x = sx * ex
            loft(M, [(3.0, x, WZ - .35, .5, .5), (2.4, x, WZ - .35, .66, .66), (0, x, WZ - .3, .62, .62), (-1.8, x, WZ - .1, .34, .3)], AIR, segs=24, colorfn=skin, dense=.75)
            cyl(M, (x, 3.02, WZ - .35), (x, 3.12, WZ - .35), .5, "#3a3e40", segs=20, bev=.04)
            cyl(M, (x + sx * .55, 0, WZ - .5), (x + sx * .75, -.6, WZ - .55), .1, "#2a2a2c", segs=8)
        _roundel(M, sx * 10.6, .5, WZ + .5, 1.05)
        side_decal(M, [(y + 2.0, z + zc + .3) for y, z in _ngon2(0, 0, .75, 28)], sx * 1.63, "#2a4a8a", sx)     # stars on the sides
        side_decal(M, [(y + 2.0, z + zc + .3) for y, z in _star(0, 0, .67)], sx * 1.645, "#f4f4f0", sx)
        loft(M, [(2.0, sx * 1.4, zc - 1.0, .02, .02), (1.7, sx * 1.4, zc - 1.0, .48, .55), (-1.4, sx * 1.4, zc - 1.0, .5, .58), (-1.8, sx * 1.4, zc - 1.0, .02, .02)], AIR, segs=20, colorfn=skin, dense=.75)   # gear blisters
        for y in (-.6, 1.0):   # the main wheels on their legs
            cyl(M, (sx * 1.55, y, zc - 1.3), (sx * 1.55, y, .55), .09, "#4a4e52", 10)
            cyl(M, (sx * 1.25, y, .5), (sx * 1.85, y, .5), .5, "#1a1a1c", 22, bev=.1)
            cyl(M, (sx * 1.83, y, .5), (sx * 1.88, y, .5), .24, "#8a8e92", 14, bev=.02)
    side_decal(M, [(6.5, zc - .9), (5.5, zc - .9), (5.5, zc + .5), (6.5, zc + .5)], -1.6, AIR_D, -1)             # the crew door (left)
    side_decal(M, [(6.4, zc - .2), (6.1, zc - .2), (6.1, zc - .1), (6.4, zc - .1)], -1.605, "#f2c21a", -1)
    rbox(M, (0, -1.0, zc - 1.52), (1.4, 4.6, .06), "#4a5440", b=.02)                                            # bomb bay doors
    cyl(M, (0, 8.0, zc - 1.1), (0, 8.0, .45), .09, "#4a4e52", 10)                                                # the nose gear
    cyl(M, (-.25, 8.0, .4), (.25, 8.0, .4), .4, "#1a1a1c", 18, bev=.08)
    return M

def bomber_prop():
    """A four-bladed propeller with a spinner, in the x-z plane facing +y (the game spins it round y)."""
    M = Model()
    loft(M, [(.75, 0, 0, .02, .02), (.55, 0, 0, .22, .22), (.15, 0, 0, .32, .32), (0, 0, 0, .32, .32)], "#e8e4d4", segs=18)
    for k in range(4):
        a = math.radians(45 + k * 90)
        rbox(M, (math.cos(a) * .95, 0, math.sin(a) * .95), (1.55, .07, .24), "#2a2c2e", b=.035, rot=(12, -math.degrees(a), 0))
        rbox(M, (math.cos(a) * 1.66, .01, math.sin(a) * 1.66), (.2, .08, .25), "#f2c21a", b=.035, rot=(12, -math.degrees(a), 0))
    return M

def strike_jet():
    """A strike jet: a lofted fuselage from a needle nose to twin exhausts, a glass bubble canopy, cheek
    intakes, cropped delta wings 10 tiles across, twin canted fins, bombs under the wings and a glowing
    exhaust. Grey, pale beneath, blue roundels, in the game's soft flat style. Built level, centred; front +y."""
    M = Model(); J, JD, JU = "#98a4b0", "#7a8692", "#c8d0d8"; skin = _air_skin(J, JU, "#a8b4c0", panel=0,
        grime=lambda c, n: c.y < -5.0 and n.y < .5); skinD = _air_skin(JD, JU, "#8a96a2", panel=0)
    loft(M, [(7.4, 0, -.05, .04, .04), (6.4, 0, 0, .3, .28), (4.6, 0, .05, .6, .55), (2.6, 0, .05, .78, .66), (0, 0, 0, .95, .62, 2.6),
             (-3.6, 0, 0, 1.15, .6, 2.8), (-5.6, 0, 0, 1.05, .52, 2.8), (-6.2, 0, 0, .9, .46, 2.8)], J, segs=30, colorfn=skin, dense=.5)
    loft(M, [(4.2, 0, .45, .02, .02), (3.8, 0, .55, .42, .32), (2.6, 0, .68, .5, .42), (1.4, 0, .62, .42, .3), (.6, 0, .5, .02, .02)], GLASS, segs=22)   # the canopy
    ell(M, (-.15, 3.0, 1.02), (.14, .55, .04), "#b8e4ff", segs=12, rings=6)                                     # a glint on it
    for sx in (-1, 1):
        loft(M, [(1.9, sx * .95, -.12, .3, .36, 3), (1.0, sx * .98, -.12, .36, .4, 3), (-2.4, sx * .9, -.05, .3, .36, 3)], JD, segs=20, colorfn=skinD, dense=.5)   # the cheek intakes
        cyl(M, (sx * .95, 1.92, -.12), (sx * .95, 1.95, -.12), .26, "#2a2e32", segs=16, bev=.02)
        plate(M, [(sx * .8, 2.0), (sx * 4.9, -2.7), (sx * 5.0, -3.5), (sx * .8, -3.9)], -.12, .06, J, bev=.07, colorfn=skin, dense=.5)
        plate(M, [(sx * .8, -4.4), (sx * 2.7, -5.8), (sx * 2.7, -6.35), (sx * .8, -6.2)], -.06, .06, J, bev=.05, colorfn=skin, dense=.5)
        side_body(M, [(-3.9, .3), (-6.3, .4), (-6.7, 2.6), (-5.8, 2.6)], .07, JD, bev=.05, at=sx * .62, colorfn=skinD, dense=.5)   # the twin fins
        for bx in (2.2, 3.5):   # bombs on pylons
            rbox(M, (sx * bx, -1.6, -.28), (.08, .8, .24), JD, b=.03)
            loft(M, [(-2.4, sx * bx, -.52, .02, .02), (-2.2, sx * bx, -.52, .16, .16), (-1.0, sx * bx, -.52, .16, .16), (-.7, sx * bx, -.52, .03, .03)], "#5e6a4e", segs=14)
            cyl(M, (sx * bx, -1.15, -.52), (sx * bx, -1.0, -.52), .165, "#f2c21a", segs=14, bev=0)
        _roundel(M, sx * 3.3, -2.5, .06, .5)
        cyl(M, (sx * .45, -6.15, 0), (sx * .45, -6.4, 0), .36, "#3a3e42", segs=18, bev=.04)
        ell(M, (sx * .45, -6.42, 0), (.28, .08, .28), "#ffb040", segs=14, rings=6, glow=True)
    return M

def bomb():
    """A falling bomb: olive drab with a yellow band and four tail fins (long axis along y, nose at -y)."""
    M = Model()
    loft(M, [(-.75, 0, 0, .03, .03), (-.55, 0, 0, .19, .19), (.3, 0, 0, .21, .21), (.62, 0, 0, .1, .1)], "#5e6a4e", segs=18, colorfn=_air_skin("#5e6a4e", "#5e6a4e", "#6a765a", panel=.45), dense=.12)
    cyl(M, (0, -.2, 0), (0, -.1, 0), .215, "#f2c21a", segs=18, bev=0)
    for k in range(4):
        a = k * math.pi / 2
        rbox(M, (math.cos(a) * .16, .62, math.sin(a) * .16), (.03 + abs(math.cos(a)) * .22, .3, .03 + abs(math.sin(a)) * .22), "#4a5638", b=.01)
    return M

def mega_roller():
    """The Mega Flesh Roller: a ball of flesh 4 tiles across that rolled through the blockade and took it with
    it. The infected fused in, arms and heads pushing out, three gaping mouths ringed with teeth, bone spikes,
    a car door, a wheel and a bumper half swallowed, and glowing pustules that pulse (glow). Centred on its middle."""
    M = Model(subtle=.04); R = 2.1; rng = random.Random(9911)
    def surf(a, b, d=R): return Vector((math.cos(a) * math.cos(b) * d, math.sin(a) * math.cos(b) * d, math.sin(b) * d))
    def frame(o):
        o = o.normalized(); side = o.cross(Vector((0, 0, 1))).normalized() if abs(o.z) < .95 else Vector((1, 0, 0)); up = side.cross(o)
        return o, side, up
    els = [('BALL', (0, 0, 0), R * 1.1)]
    for k in range(26):
        p = surf(rng.uniform(0, math.tau), rng.uniform(-1.35, 1.35), R * rng.uniform(.72, .92))
        els.append(('BALL', tuple(p), rng.uniform(.5, .85)))
    blobs(M, els, "#8d3650", res=.1, colorfn=veined_flesh(1.1))
    skin = ("#b9c0a2", "#aab49c", "#c4bba8", "#b0a89a")
    for k in range(3):   # mouths: dark pits ringed with teeth
        a, b = k * math.tau / 3 + .4, rng.uniform(-.5, .5); o, side, up = frame(surf(a, b, 1)); c = o * R * 1.02
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=18, v_segments=10, radius=1.0)
        bmesh.ops.transform(bm, matrix=Matrix.Translation(c) @ Matrix((side, up, o)).transposed().to_4x4() @ Matrix.Diagonal((.6, .32, .18, 1)), verts=bm.verts)
        M.add_bm(bm, "#2a0a14")
        for t in range(14):
            ang = math.tau * t / 14; p = c + side * math.cos(ang) * .62 + up * math.sin(ang) * .34
            tube(M, [tuple(p), tuple(p + o * .14 - (side * math.cos(ang) + up * math.sin(ang)) * .1)], .035, "#f2ead2", r_end=.004, res=1, segs=6, bev_res=1)
        for sx in (-1, 1):
            tube(M, [tuple(c + side * sx * .62), tuple(c + side * sx * .75 + o * .12)], .09, "#c45672", r_end=.04, res=2, segs=6)
    for k in range(14):   # heads half sunk in, eyes glowing
        o, side, up = frame(surf(rng.uniform(0, math.tau), rng.uniform(-1.2, 1.2), 1)); c = o * R * .98; col = rng.choice(skin)
        ell(M, tuple(c), (.26, .26, .3), col, segs=14, rings=9)
        for sx in (-1, 1):
            ell(M, tuple(c + o * .22 + side * sx * .09 + up * .05), (.045, .045, .045), "#ffe36a", segs=8, rings=6, glow=True)
        ell(M, tuple(c + o * .23 - up * .09), (.08, .04, .05), "#3a0f1e", segs=8, rings=6)
    for k in range(18):   # arms reaching out of it
        o, side, up = frame(surf(rng.uniform(0, math.tau), rng.uniform(-1.25, 1.25), 1))
        p0 = o * R * .9; p1 = o * (R + .45) + side * rng.uniform(-.25, .25); p2 = o * (R + .75) + side * rng.uniform(-.45, .45) + up * rng.uniform(-.3, .3)
        tube(M, [tuple(p0), tuple(p1), tuple(p2)], .08, rng.choice(skin), r_end=.055, segs=8)
        ell(M, tuple(p2), (.09, .09, .09), rng.choice(skin), segs=10, rings=7)
    for k in range(12):   # bone spikes
        o, side, up = frame(surf(rng.uniform(0, math.tau), rng.uniform(-1.3, 1.3), 1))
        cyl(M, tuple(o * R * .92), tuple(o * (R + rng.uniform(.5, .9)) + side * rng.uniform(-.15, .15)), .14, "#ece2c8", segs=10, r2=.01, bev=.02)
    o, side, up = frame(surf(.9, .3, 1))   # a car door, half swallowed
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(o * (R + .02)) @ Matrix((side, up, o)).transposed().to_4x4() @ Matrix.Rotation(.3, 4, 'Z') @ Matrix.Diagonal((1.1, .8, .08, 1)), verts=bm.verts)
    M.add_bm(bm, "#2a4a7a", colorfn=charred(4, "#2a4a7a"))
    o, side, up = frame(surf(3.6, -.5, 1))   # a wheel
    cyl(M, tuple(o * (R - .1)), tuple(o * (R + .25)), .45, "#1a1a1c", 20, bev=.08)
    cyl(M, tuple(o * (R + .25)), tuple(o * (R + .28)), .22, "#8a8a86", 14, bev=.02)
    o, side, up = frame(surf(5.0, .8, 1))   # a bumper
    tube(M, [tuple(o * (R + .05) - side * .9), tuple(o * (R + .18)), tuple(o * (R + .05) + side * .9)], .08, "#b8bcc0", res=3, segs=8)
    for k in range(26):   # glowing pustules (they pulse in the game)
        c = surf(rng.uniform(0, math.tau), rng.uniform(-1.4, 1.4), R * 1.03)
        ell(M, tuple(c), (rng.uniform(.08, .16),) * 3, rng.choice(("#ffb040", "#ffd860", "#ff8a3a")), segs=10, rings=7, glow=True)
    for k in range(30):   # tumours
        c = surf(rng.uniform(0, math.tau), rng.uniform(-1.4, 1.4), R * 1.02)
        ell(M, tuple(c), (rng.uniform(.1, .26),) * 3, rng.choice(("#e47a92", "#c85a78", "#f09aac", "#b4485e")), segs=10, rings=7)
    for k in range(12):   # veins wrapping round
        a0, b0 = rng.uniform(0, math.tau), rng.uniform(-1, 1)
        pts = [tuple(surf(a0 + t * 1.4, b0 + math.sin(t * 3) * .3, R * 1.05)) for t in (0, .25, .5, .75, 1)]
        tube(M, pts, .045, "#4a1426", segs=6)
    return M

# ---------------------------------------------------------------- the Guard's vehicles: humvee, APC, tank
# Painted like the aircraft and the log cabins: a few close shades from soft noise on fine triangles, here in a
# three-tone woodland camouflage (olive drab, field green, earth brown, a few black flecks), dust on the low parts
# and paler, sun-faded flat tops.
CAMO = ("#56643c", "#3e4c2c", "#6e5a3c", "#26291f")
def _camo(k=0, scale=.85, dust=.7, base=CAMO):
    def pal(c): return [_shade(c, f) for f in (.94, .97, 1.0, 1.03, 1.06)]
    P = [pal(c) for c in base]; DUST = pal("#8a7e5e")
    def fn(c, n):
        a = vnoise(c.x * scale + 11 + k, c.y * scale * .8 + c.z * scale * .7 + k)
        b = vnoise(c.x * scale * 1.2 - 7 + k, c.y * scale + c.z * scale * .9 + 5)
        d = vnoise(c.x * scale * 2.4 + 3, c.y * scale * 2.2 - c.z * scale * 2 + k)
        g = .7 * vnoise(c.x * 1.3 + 3.1, c.y * 1.1 + c.z) + .3 * vnoise(c.x * 4.1, c.y * 3.7 + c.z * 3.3)
        i = 1 if a > .6 else 2 if b > .7 else 3 if d > .82 else 0
        col = P[i][min(4, int(g * 5.4))]
        if c.z < dust and n.z < .7 and vnoise(c.x * 2.1, c.y * 1.6 + c.z * 4) > .35 + c.z * .5: col = DUST[min(4, int(g * 5.4))]
        if n.z > .75: col = _shade(col, 1.06)
        return col
    return fn

def _tyre(M, x, y, z, r, w, side, lugs=22, rim="#4a5638"):
    """A big off-road tyre: chunky tread blocks round the rubber, a stepped olive rim with its bolt ring and hub."""
    cyl(M, (x - w / 2, y, z), (x + w / 2, y, z), r * .93, "#1c1c1e", 28, bev=r * .16)
    for k in range(lugs):
        a = math.tau * k / lugs
        for s in (-1, 1):
            rbox(M, (x + s * w * .24, y + math.cos(a) * r * .93, z + math.sin(a) * r * .93), (w * .42, r * .2, r * .16), "#242426", b=0, segs=1,
                 rot=(math.degrees(a + (s * .12)) - 90, 0, 0))
    x0 = x + side * w / 2
    cyl(M, (x0 - side * .02, y, z), (x0 + side * .02, y, z), r * .6, rim, 22, bev=.025)
    cyl(M, (x0 + side * .015, y, z), (x0 + side * .05, y, z), r * .42, _shade(rim, 1.12), 20, bev=.02)
    for k in range(8):
        a = math.tau * k / 8
        cyl(M, (x0 + side * .04, y + math.cos(a) * r * .3, z + math.sin(a) * r * .3), (x0 + side * .07, y + math.cos(a) * r * .3, z + math.sin(a) * r * .3), .028, "#2a2e26", 6, bev=0)
    cyl(M, (x0 + side * .04, y, z), (x0 + side * .1, y, z), r * .16, "#3a4030", 14, bev=.02)

def _star_decal(M, x, cy, cz, r, out, ring=True):
    """A white star (in a ring) painted on a side."""
    if ring:
        side_decal(M, [(cy + math.cos(a) * r * 1.05, cz + math.sin(a) * r * 1.05) for a in (math.tau * k / 28 for k in range(28))], x, "#e8e8dc", out)
        side_decal(M, [(cy + math.cos(a) * r * .92, cz + math.sin(a) * r * .92) for a in (math.tau * k / 28 for k in range(28))], x + out * .004, CAMO[0], out)
    side_decal(M, [(cy + px, cz + py) for px, py in _star(0, 0, r * .86)], x + out * .008, "#e8e8dc", out)

def _m2(M, x, y, z, rot=0):
    """A heavy machine gun on a pintle: receiver, perforated barrel jacket, spade grips and an ammo can."""
    G, GD = "#2a2c2e", "#1a1b1c"
    rbox(M, (x, y, z), (.16, .55, .18), G, b=.03)
    cyl(M, (x, y + .27, z + .02), (x, y + .62, z + .02), .055, GD, 12, bev=.01)
    for k in range(5): cyl(M, (x, y + .3 + k * .065, z + .02), (x, y + .32 + k * .065, z + .02), .062, "#3a3c3e", 12, bev=0)
    cyl(M, (x, y + .62, z + .02), (x, y + 1.18, z + .02), .03, GD, 10, bev=0)
    cyl(M, (x, y + 1.14, z + .02), (x, y + 1.22, z + .02), .045, G, 10, bev=.01)
    for s in (-1, 1): rbox(M, (x + s * .06, y - .33, z), (.03, .12, .1), GD, b=.012)
    rbox(M, (x - .17, y + .02, z - .05), (.16, .28, .2), "#4a5638", b=.02)
    cyl(M, (x, y - .05, z - .1), (x, y - .05, z - .42), .04, G, 10, bev=.01)

def humvee():
    """The Guard's humvee, remodelled: a wide, low four-door hardtop with a slantback, its body drawn from the side
    view and bevelled round; a long flat bonnet with the grille slots and round headlights in square pods, bulging
    wheel-arch flares, big lugged tyres on olive rims, door seams, handles and windows, a gunner's ring on the roof
    with a three-plate shield and a heavy machine gun, whip antennas, jerrycans, tail lights and a white star.
    Woodland camouflage, dusty low down. Origin on the ground under its middle; front +y. About 2.2 x 4.7 tiles."""
    M = Model(); P = _camo(0); PD = _camo(4, base=("#4a5634", "#36422a", "#5e4e34", "#222419"))
    HW = .98
    # the hull: a narrow tub between the wheels (they stand out under the flares), dark chassis under it
    side_body(M, [(-2.3, .45), (2.2, .45), (2.32, .62), (2.32, 1.02), (-2.34, 1.02)], .82, CAMO[0], bev=.08, colorfn=P, dense=.42)
    rbox(M, (0, 0, .36), (1.2, 3.9, .22), "#22241e", b=.05)                                                     # chassis rails, axles
    for y in (1.62, -1.62): cyl(M, (-.8, y, .5), (.8, y, .5), .09, "#2a2c26", 10)
    # the bonnet: full width over the front wheels, sloping down to the grille
    side_body(M, [(.74, .96), (2.3, .96), (2.36, 1.08), (2.22, 1.17), (.74, 1.3)], 1.08, CAMO[0], bev=.07, colorfn=P, dense=.42)
    for k in range(5):   # the vent louvres on the bonnet
        rbox(M, (0, 1.2 + k * .14, 1.26 - k * .019), (.7, .05, .03), "#3a4428", b=.012, rot=(5, 0, 0))
    # the cabin and slantback: the roof a little narrower than the body (tumblehome)
    side_body(M, [(-2.34, .98), (.8, .98), (.8, 1.28), (.46, 1.82), (-1.45, 1.86), (-2.3, 1.42)], HW, CAMO[0], bev=.06,
              taper=lambda z: 1 - max(0, z - 1.3) * .12, colorfn=P, dense=.42)
    # wheel-arch flares: thick bands round each wheel, out past the body
    for sy in (-1, 1):
        y = sy * 1.62
        for sx in (-1, 1):
            band = _arc(y, .5, .74, 0, math.pi, 14) + list(reversed(_arc(y, .5, .6, 0, math.pi, 14)))
            side_body(M, [(a, b) for a, b in band], .2, CAMO[1], bev=.03, segs=2, at=sx * .98, colorfn=PD, dense=.42)
            _tyre(M, sx * .9, y, .5, .52, .36, sx)
    # glass: the split windscreen leaning back, and the door windows on each side
    for sx in (-1, 1):
        rbox(M, (sx * .44, .64, 1.555), (.78, .03, .6), "#4a6a7e", b=.02, rot=(34, 0, 0))
        rbox(M, (sx * .44, .645, 1.56), (.72, .02, .52), "#6a90a8", b=.01, rot=(34, 0, 0))
        rbox(M, (0, .64, 1.555), (.06, .05, .62), CAMO[0], b=.015, rot=(34, 0, 0))
        x = sx * (HW * (1 - .1 * .12) + .006)
        for y0, y1 in ((.32, -.42), (-.62, -1.3)):
            side_decal(M, [(y0, 1.36), (y1, 1.36), (y1, 1.72), (y0 - .08, 1.72)], x, "#4a6a7e", sx)
            side_decal(M, [(y0 - .06, 1.6), (y0 - .28, 1.6), (y0 - .3, 1.7), (y0 - .08, 1.7)], x + sx * .003, "#8ab4cc", sx)
        xd = sx * (HW + .006)
        for yy in (.5, -.52, -1.42):   # door seams
            side_decal(M, [(yy + .015, .58), (yy - .015, .58), (yy - .015, 1.3), (yy + .015, 1.3)], xd, "#2e3622", sx)
        side_decal(M, [(.5, 1.29), (-1.42, 1.29), (-1.42, 1.31), (.5, 1.31)], xd, "#2e3622", sx)
        for yy in (-.3, -1.22):   # handles
            rbox(M, (sx * (HW + .03), yy, 1.2), (.04, .16, .04), "#2a2c26", b=.012)
        rbox(M, (sx * 1.2, .62, 1.52), (.05, .16, .24), "#2a2c26", b=.02)                                       # mirrors
        cyl(M, (sx * 1.0, .66, 1.42), (sx * 1.18, .64, 1.5), .015, "#2a2c26", 6, bev=0)
        _star_decal(M, sx * (HW + .01), -.05, .78, .17, sx, ring=False)
        # the front: a square pod with a round headlight, an amber marker, tow shackle
        rbox(M, (sx * .76, 2.33, .86), (.3, .06, .26), "#2a2c24", b=.03)
        cyl(M, (sx * .76, 2.34, .86), (sx * .76, 2.38, .86), .1, "#f4ecc0", 16, bev=.01, glow=True)
        rbox(M, (sx * .42, 2.36, .74), (.1, .03, .06), "#ffb020", b=.01, glow=True)
        cyl(M, (sx * .55, 2.52, .52), (sx * .55, 2.52, .6), .07, "#3a3c36", 12, bev=.01)
        # the back: tail lights, a jerrycan rack
        rbox(M, (sx * .78, -2.35, .86), (.16, .04, .22), "#2a2c24", b=.02)
        rbox(M, (sx * .78, -2.37, .92), (.1, .03, .07), "#c8282a", b=.01, glow=True)
        rbox(M, (sx * .45, -2.47, 1.0), (.22, .14, .34), "#4a5634", b=.03)
        rbox(M, (sx * .45, -2.47, 1.19), (.08, .06, .05), "#2a2c26", b=.01)
        # whip antennas from the back corners, leaning back
        cyl(M, (sx * .82, -2.2, 1.42), (sx * .82, -2.2, 1.56), .04, "#2a2c26", 8)
        cyl(M, (sx * .82, -2.2, 1.56), (sx * .86, -2.85, 3.3), .009, "#1a1a1c", 5, bev=0)
    rbox(M, (0, 2.33, .86), (.86, .06, .28), "#2a2c24", b=.02)                                                   # the grille
    for k in range(9): rbox(M, (-.36 + k * .09, 2.365, .86), (.035, .02, .22), "#14150f", b=.005)
    rbox(M, (0, 2.5, .55), (2.0, .2, .22), "#2e3226", b=.05)                                                     # heavy bumper
    for k in range(4): rbox(M, (-.6 + k * .4, 2.61, .55), (.22, .02, .05), "#e8e8dc" if k % 2 else "#2e3226", b=.005)   # unit markings
    rbox(M, (0, -2.42, .55), (1.9, .14, .2), "#2e3226", b=.04)
    # the star on the bonnet
    bm = bmesh.new(); bm.faces.new([bm.verts.new((x, y + 1.55, 1.16 - (y + 1.55 - 1.55) * .14 + .02)) for x, y in _star(0, 0, .3)]); M.add_bm(bm, "#e8e8dc", smooth=False)
    # the gunner's ring, shield and gun
    cyl(M, (0, -.5, 1.82), (0, -.5, 1.98), .56, "#3e4a2c", 30, bev=.04)
    cyl(M, (0, -.5, 1.97), (0, -.5, 2.0), .5, "#26291f", 30, bev=0)
    rbox(M, (0, -.12, 2.28), (.95, .06, .52), CAMO[0], b=.03, colorfn=P, cuts=2)
    for sx in (-1, 1):
        rbox(M, (sx * .62, -.32, 2.24), (.06, .5, .46), CAMO[0], b=.03, colorfn=P, rot=(0, 0, sx * 38), cuts=2)
        rbox(M, (sx * .22, -.08, 2.36), (.18, .04, .1), "#4a6a7e", b=.01)
    _m2(M, 0, -.45, 2.3)
    # roof racks and a tarp bundle on the slantback
    rbox(M, (0, -1.8, 1.66), (1.3, .62, .12), "#6e6448", b=.05, rot=(-28, 0, 0))
    for sx in (-1, 1): tube(M, [(sx * .6, -1.42, 1.86), (sx * .6, -1.9, 1.62)], .02, "#2a2c26", res=2, segs=6, bev_res=1)
    return M

def apc():
    """An eight-wheeled armoured personnel carrier: a long angular hull with a sharply sloped glacis and trim vane,
    V-shaped belly, sides that lean in up top, sponsons with stowage bins over the four axles, big lugged tyres,
    a small turret with a 30 mm cannon and smoke dischargers, vision blocks, hatches, headlight guards, a rear
    ramp with its door, tow cables, antennas, stars on the sides. Woodland camouflage; origin on the ground under
    its middle, front +y. About 2.8 x 7.2 tiles."""
    M = Model(); P = _camo(2, scale=.7); PD = _camo(5, scale=.7, base=("#4a5634", "#36422a", "#5e4e34", "#222419"))
    def lean(z): return .78 + .22 * min(1, max(0, (z - .62) / .5)) - max(0, z - 1.55) * .28
    side_body(M, [(-3.5, .62), (2.7, .62), (3.62, 1.32), (3.55, 1.48), (2.0, 2.06), (-3.45, 2.08), (-3.58, 1.86)], 1.3, CAMO[0], bev=.08,
              taper=lean, colorfn=P, dense=.5)
    rbox(M, (0, -.2, .5), (1.4, 5.4, .2), "#22241e", b=.05)
    plate(M, [(-1.12, 3.5), (1.12, 3.5), (1.1, 3.42), (-1.1, 3.42)], 1.22, 1.6, CAMO[1], bev=.02, colorfn=PD)          # trim vane
    AX = (2.45, 1.05, -.75, -2.15)
    for sx in (-1, 1):
        # sponsons over the wheels, with bins on top
        side_body(M, [(-3.0, 1.22), (3.0, 1.22), (3.25, 1.36), (-3.1, 1.36)], .2, CAMO[0], bev=.03, at=sx * 1.3, colorfn=P, dense=.5)
        for k, (y0, y1) in enumerate(((2.8, 1.75), (1.55, .3), (-.1, -1.4), (-1.6, -2.85))):
            rbox(M, (sx * 1.32, (y0 + y1) / 2, 1.52), (.32, abs(y0 - y1) - .06, .3), CAMO[k % 2], b=.035, colorfn=P if k % 2 == 0 else PD, cuts=1)
            rbox(M, (sx * 1.49, (y0 + y1) / 2, 1.58), (.02, .08, .06), "#2a2c26", b=.008)
        for y in AX: _tyre(M, sx * 1.12, y, .58, .58, .42, sx, lugs=24)
        # vision blocks and the side door / firing ports
        for y in (2.05, 1.1, -.2, -1.5):
            side_decal(M, [(y + .14, 1.72), (y - .14, 1.72), (y - .14, 1.8), (y + .14, 1.8)], sx * (1.3 * lean(1.76) + .006), "#5a86a0", sx)
        _star_decal(M, sx * (1.3 * lean(1.15) + .01), -.4, 1.0, .26, sx)
        side_decal(M, [(-2.6, .78), (-3.2, .78), (-3.2, .84), (-2.6, .84)], sx * (1.3 * lean(.81) + .006), "#e8e8dc", sx)
        tube(M, [(sx * 1.05, 3.0, 2.0), (sx * 1.08, 1.0, 2.04), (sx * 1.08, -1.0, 2.04), (sx * 1.04, -3.0, 2.0)], .025, "#3a3c36", res=3, segs=6, bev_res=1)   # tow cable
        # headlights in their wire guards, on the glacis
        cyl(M, (sx * .95, 3.32, 1.44), (sx * .95, 3.46, 1.44), .1, "#2a2c24", 14, bev=.02)
        cyl(M, (sx * .95, 3.46, 1.44), (sx * .95, 3.48, 1.44), .08, "#f4ecc0", 14, bev=0, glow=True)
        for dx in (-.1, 0, .1): tube(M, [(sx * .95 + dx, 3.3, 1.58), (sx * .95 + dx, 3.56, 1.5), (sx * .95 + dx, 3.56, 1.34)], .008, "#2a2c26", res=2, segs=5, bev_res=1)
        rbox(M, (sx * .7, 2.98, .86), (.2, .16, .14), "#2e3226", b=.03)                                            # tow hooks
        cyl(M, (sx * .7 - .06, 3.06, .86), (sx * .7 + .06, 3.06, .86), .07, "#3a3c36", 12, bev=.01)
        cyl(M, (sx * .7, -3.55, .95), (sx * .7, -3.65, .95), .06, "#c8282a", 10, bev=.01, glow=True)              # tail lights
        cyl(M, (sx * .9, -3.0, 2.08), (sx * .9, -3.0, 2.2), .04, "#2a2c26", 8)                                    # antennas
        cyl(M, (sx * .9, -3.0, 2.2), (sx * .95, -3.6, 4.2), .01, "#1a1a1c", 5, bev=0)
    # the driver's hatch and periscopes up front, troop hatches on the roof
    cyl(M, (-.55, 1.85, 2.06), (-.55, 1.85, 2.13), .3, CAMO[1], 22, bev=.03)
    for k in range(3): rbox(M, (-.55 + (k - 1) * .18, 2.13, 2.05), (.12, .08, .08), "#5a86a0", b=.01, rot=(-30, 0, 0))
    for x, y in ((-.5, -1.6), (.5, -1.6), (-.5, -2.6), (.5, -2.6)):
        cyl(M, (x, y, 2.08), (x, y, 2.13), .26, CAMO[1], 20, bev=.02); rbox(M, (x, y - .2, 2.14), (.18, .06, .04), "#2a2c26", b=.01)
    # rear ramp and its door
    rbox(M, (0, -3.53, 1.3), (1.9, .05, 1.2), CAMO[1], b=.02, colorfn=PD, cuts=2)
    rbox(M, (.45, -3.56, 1.35), (.55, .03, .9), CAMO[0], b=.015, colorfn=P)
    rbox(M, (.2, -3.59, 1.35), (.04, .03, .14), "#2a2c26", b=.008)
    for k in range(3): rbox(M, (-.55, -3.58, .85 + k * .3), (.36, .05, .04), "#2a2c26", b=.01)                   # steps
    # the turret: base ring, angled box, cannon with its mantlet, smoke dischargers, sight
    cyl(M, (.25, .35, 2.06), (.25, .35, 2.2), .72, CAMO[1], 30, bev=.04)
    side_body(M, [(-.45, 2.18), (.85, 2.18), (1.15, 2.4), (.95, 2.72), (-.35, 2.72), (-.6, 2.45)], .58, CAMO[0], bev=.06, at=.25,
              taper=lambda z: 1 - max(0, z - 2.45) * .5, colorfn=P, dense=.42)
    rbox(M, (.25, 1.18, 2.46), (.42, .2, .3), "#3a4428", b=.05)
    cyl(M, (.25, 1.25, 2.46), (.25, 3.6, 2.46), .055, "#2a2c2e", 14, bev=.01)
    cyl(M, (.25, 1.6, 2.46), (.25, 2.2, 2.46), .085, "#3a4428", 14, bev=.02)
    cyl(M, (.25, 3.5, 2.46), (.25, 3.72, 2.46), .08, "#2a2c2e", 12, bev=.02)
    rbox(M, (-.18, .9, 2.82), (.26, .34, .2), "#2a2c2e", b=.04); rbox(M, (-.18, 1.08, 2.82), (.18, .02, .12), "#5ab8ff", b=.01, glow=True)
    _m2(M, .55, .2, 2.86)
    for sx in (-1, 1):
        for k in range(3):
            cyl(M, (.25 + sx * .62, .9 - k * .14, 2.5), (.25 + sx * .82, 1.1 - k * .14, 2.62), .05, "#2a2c26", 10, bev=.01)
        _star_decal(M, .25 + sx * (.58 * (1 - .05) + .01), .2, 2.48, .14, sx, ring=False)
    return M

def _track(M, side_x, w, path, shoe=.22, col="#2a2a2a", pad="#3e3c3a"):
    """A tank track: steel shoes with rubber pads laid round a closed path (y, z) in the side plane, each
    turned to follow it, with a guide horn on each."""
    seg = []; L = 0
    for i in range(len(path)):
        a, b = path[i], path[(i + 1) % len(path)]; d = math.hypot(b[0] - a[0], b[1] - a[1]); seg.append((a, b, d, L)); L += d
    n = int(L / shoe); step = L / n
    for k in range(n):
        s = k * step
        for a, b, d, l0 in seg:
            if l0 <= s < l0 + d or (a, b, d, l0) == seg[-1]:
                u = (s - l0) / d if d else 0; y, z = a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u
                ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])); break
        # outward normal of a clockwise loop (seen from +x, y right, z up) is the direction turned right
        rbox(M, (side_x, y, z), (w, step * .86, .07), col, b=0, segs=1, rot=(ang, 0, 0))
        nz = math.cos(math.radians(ang)); ny = -math.sin(math.radians(ang))
        rbox(M, (side_x, y + ny * .045, z + nz * .045), (w * .7, step * .5, .03), pad, b=0, segs=1, rot=(ang, 0, 0))

def tank():
    """A main battle tank: a long, low hull with a sloped glacis, wide tracks of individual shoes running round
    seven road wheels, a toothed drive sprocket and an idler, return rollers, side skirts with their panel lines,
    a big angular turret with a long gun (thermal sleeve, bore evacuator, muzzle), commander's cupola with a
    machine gun, sights, smoke dischargers, a stowage basket of bags and cans at the back, engine deck grilles,
    tow cables, headlights, antennas and white stars. Woodland camouflage; origin on the ground under the hull's
    middle, front +y. About 3.5 x 7.8 tiles, the gun reaching out to 10 tiles in front."""
    M = Model(); P = _camo(7, scale=.6); PD = _camo(9, scale=.6, base=("#4a5634", "#36422a", "#5e4e34", "#222419"))
    TX, TW = 1.42, .62           # track centre and width
    RW = (2.85, 1.9, .95, 0, -.95, -1.9, -2.85)
    # the lower hull between the tracks, and the upper hull out over them (the fenders)
    side_body(M, [(-3.75, .55), (3.05, .55), (3.8, 1.05), (3.8, 1.2), (-3.85, 1.2)], 1.05, CAMO[0], bev=.06, colorfn=P, dense=.55)
    side_body(M, [(-3.9, 1.18), (3.95, 1.18), (3.95, 1.26), (2.75, 1.58), (-3.8, 1.6), (-3.95, 1.45)], 1.76, CAMO[0], bev=.06, colorfn=P, dense=.55)
    for sx in (-1, 1):
        x = sx * TX
        # running gear: road wheels (doubled), idler, sprocket, return rollers
        for y in RW:
            for dx in (-.17, .17):
                cyl(M, (x + dx - .1, y, .46), (x + dx + .1, y, .46), .4, "#3e4a2c", 22, bev=.04)
                cyl(M, (x + dx - .11, y, .46), (x + dx + .11, y, .46), .3, "#2e3622", 18, bev=.02)
            cyl(M, (x + sx * .3, y, .46), (x + sx * .34, y, .46), .1, "#2a2c26", 10, bev=.01)
        for dx in (-.17, .17):
            cyl(M, (x + dx - .09, 3.62, .78), (x + dx + .09, 3.62, .78), .34, "#3e4a2c", 20, bev=.03)
        cyl(M, (x - .26, -3.62, .8), (x + .26, -3.62, .8), .3, "#2e3226", 18, bev=.02)
        for k in range(12):   # the sprocket's teeth
            a = math.tau * k / 12
            rbox(M, (x, -3.62 + math.cos(a) * .4, .8 + math.sin(a) * .4), (.42, .1, .12), "#3a3e32", b=.02, segs=1, rot=(math.degrees(a) - 90, 0, 0))
        for y in (2.0, 0, -2.0): cyl(M, (x - .12, y, 1.05), (x + .12, y, 1.05), .12, "#2a2c26", 12, bev=.02)
        # the track: along the ground, up round the idler, back along the top, round the sprocket
        # the track, clockwise seen from the side: back along the ground, up round the sprocket, forward along the
        # top over the return rollers, down round the idler
        loop = [(3.1, .06), (-3.1, .06)]
        loop += [(-3.62 + math.cos(a) * .46, .8 + math.sin(a) * .46) for a in (math.radians(250 - 160 * k / 9) for k in range(10))]
        loop += [(-2.0, 1.21), (0, 1.2), (2.0, 1.21)]
        loop += [(3.62 + math.cos(a) * .44, .78 + math.sin(a) * .44) for a in (math.radians(90 - 150 * k / 9) for k in range(10))]
        _track(M, x, TW, loop)
        # the side skirt over the top of the track, in panels, with a bolted edge
        for k in range(6):
            y0 = 3.45 - k * 1.2
            side_body(M, [(y0, .72), (y0 - 1.16, .72), (y0 - 1.16, 1.24), (y0, 1.24)] if k else [(y0 + .25, .95), (y0 - 1.16, .72), (y0 - 1.16, 1.24), (y0 + .4, 1.24)],
                      .035, CAMO[k % 3 == 1], bev=.015, segs=1, at=sx * 1.8, colorfn=P if k % 2 == 0 else PD, dense=.5)
            for j in range(4): cyl(M, (sx * 1.83, y0 - .15 - j * .28, 1.16), (sx * 1.85, y0 - .15 - j * .28, 1.16), .02, "#2a2c26", 6, bev=0)
        _star_decal(M, sx * 1.84, .4, .98, .17, sx)
        side_decal(M, [(-1.6, .86), (-2.6, .86), (-2.6, .92), (-1.6, .92)], sx * 1.84, "#e8e8dc", sx)
        # headlights with guards, tow cable along the fender, tow hooks at the back
        cyl(M, (sx * 1.25, 3.3, 1.42), (sx * 1.25, 3.46, 1.4), .09, "#2a2c24", 14, bev=.02)
        cyl(M, (sx * 1.25, 3.46, 1.4), (sx * 1.25, 3.48, 1.4), .07, "#f4ecc0", 14, bev=0, glow=True)
        for dx in (-.09, .09): tube(M, [(sx * 1.25 + dx, 3.28, 1.56), (sx * 1.25 + dx, 3.56, 1.48), (sx * 1.25 + dx, 3.56, 1.3)], .008, "#2a2c26", res=2, segs=5, bev_res=1)
        tube(M, [(sx * 1.6, 2.6, 1.3), (sx * 1.62, 0, 1.31), (sx * 1.6, -2.8, 1.3), (sx * 1.3, -3.3, 1.34)], .03, "#3a3c36", res=3, segs=6, bev_res=1)
        rbox(M, (sx * .75, -3.92, .9), (.22, .12, .16), "#2e3226", b=.03)
        cyl(M, (sx * 1.3, -3.9, 1.32), (sx * 1.3, -3.96, 1.32), .06, "#c8282a", 10, bev=.01, glow=True)
    # the engine deck: grilles and access panels behind the turret
    for k in range(9): rbox(M, (0, -1.85 - k * .17, 1.6), (2.1, .07, .03), "#2a3020", b=.01)
    for sx in (-1, 1): rbox(M, (sx * 1.2, -2.45, 1.6), (.6, 1.6, .02), "#3a4428", b=.01)
    # the driver's hatch and periscopes
    cyl(M, (0, 2.35, 1.45), (0, 2.35, 1.53), .3, CAMO[1], 22, bev=.03)
    for k in range(3): rbox(M, ((k - 1) * .17, 2.62, 1.48), (.11, .07, .08), "#5a86a0", b=.01, rot=(-30, 0, 0))
    # the turret
    TZ0, TZ1 = 1.6, 2.32
    cyl(M, (0, -.2, 1.56), (0, -.2, 1.68), 1.25, CAMO[1], 36, bev=.04)
    tur = [(0, 1.95), (.75, 1.6), (1.38, .85), (1.48, -.4), (1.32, -1.75), (.9, -2.05), (-.9, -2.05), (-1.32, -1.75), (-1.48, -.4), (-1.38, .85), (-.75, 1.6)]
    plate(M, tur, TZ0, TZ1 - .1, CAMO[0], bev=.09, colorfn=P, dense=.5)
    plate(M, [(x * .92, y * .95 - .05) for x, y in tur], TZ1 - .12, TZ1, CAMO[0], bev=.05, colorfn=P, dense=.5)
    # the mantlet and the long gun
    rbox(M, (0, 1.85, 1.98), (.62, .45, .46), "#4a5634", b=.08, colorfn=PD)
    cyl(M, (0, 2.0, 1.98), (0, 3.6, 1.98), .13, "#3e4a2c", 18, bev=.02)
    for k in range(3): cyl(M, (0, 2.3 + k * .55, 1.98), (0, 2.34 + k * .55, 1.98), .14, "#2e3622", 18, bev=0)
    cyl(M, (0, 3.6, 1.98), (0, 4.4, 1.98), .2, "#3e4a2c", 20, bev=.06)
    cyl(M, (0, 4.4, 1.98), (0, 6.7, 1.98), .11, "#3e4a2c", 16, bev=.02)
    cyl(M, (0, 6.6, 1.98), (0, 6.85, 1.98), .14, "#2e3226", 16, bev=.03)
    cyl(M, (0, 6.85, 1.98), (0, 6.87, 1.98), .08, "#101010", 12, bev=0)
    # the gunner's sight, the commander's cupola with its gun and periscopes, the loader's hatch
    rbox(M, (.75, 1.05, TZ1 + .12), (.42, .55, .3), "#3a4428", b=.06); rbox(M, (.75, 1.33, TZ1 + .14), (.3, .02, .16), "#5ab8ff", b=.01, glow=True)
    cyl(M, (-.6, -.5, TZ1), (-.6, -.5, TZ1 + .28), .42, CAMO[1], 26, bev=.05)
    for k in range(6):
        a = math.tau * k / 6
        rbox(M, (-.6 + math.cos(a) * .4, -.5 + math.sin(a) * .4, TZ1 + .18), (.1, .1, .08), "#5a86a0", b=.01, rot=(0, 0, math.degrees(a)))
    cyl(M, (-.6, -.5, TZ1 + .28), (-.6, -.5, TZ1 + .34), .36, "#3e4a2c", 24, bev=.02)
    _m2(M, -.6, -.3, TZ1 + .62)
    cyl(M, (.55, -.7, TZ1), (.55, -.7, TZ1 + .07), .3, CAMO[1], 22, bev=.02)
    # smoke dischargers, antennas, a wind sensor
    for sx in (-1, 1):
        for k in range(4):
            cyl(M, (sx * (1.1 + k * .06), .95 - k * .12, TZ1 - .02), (sx * (1.25 + k * .06), 1.15 - k * .12, TZ1 + .1), .055, "#2a2c26", 10, bev=.01)
        cyl(M, (sx * .9, -1.85, TZ1), (sx * .9, -1.85, TZ1 + .14), .05, "#2a2c26", 8)
        cyl(M, (sx * .9, -1.85, TZ1 + .14), (sx * .95, -2.5, TZ1 + 2.2), .01, "#1a1a1c", 5, bev=0)
        side_decal(M, [(y, z) for y, z in [(.1, TZ0 + .2), (-.9, TZ0 + .2), (-.9, TZ0 + .26), (.1, TZ0 + .26)]], sx * (1.48 + .09), "#2a3020", sx)
        _star_decal(M, sx * (1.49 + .08), -1.05, TZ0 + .32, .17, sx, ring=False)
    cyl(M, (.3, -1.6, TZ1), (.3, -1.6, TZ1 + .5), .025, "#2a2c26", 6)
    rbox(M, (.3, -1.6, TZ1 + .52), (.12, .04, .06), "#2a2c26", b=.01)
    # the stowage basket at the back of the turret: a rail frame, bags, a box and a jerrycan
    for z in (TZ0 + .1, TZ1 + .1):
        tube(M, [(-1.25, -1.95, z), (-1.3, -2.75, z), (1.3, -2.75, z), (1.25, -1.95, z)], .025, "#2a2c26", res=2, segs=6, bev_res=1)
    for x in (-1.3, -.45, .45, 1.3): cyl(M, (x, -2.75, TZ0 + .1), (x, -2.75, TZ1 + .1), .025, "#2a2c26", 6, bev=0)
    rng = random.Random(31)
    for x in (-.95, -.3, .35, .95):
        ell(M, (x, -2.38, TZ0 + .38), (.3, .3, .26), rng.choice(("#6e6448", "#5e5a3c", "#4a5634")), segs=14, rings=8)
    rbox(M, (.35, -2.4, TZ1 + .02), (.5, .4, .24), "#4a5634", b=.04)
    return M


# ================================================================ Civil War: the Ravensfell Bunker (Department of Energy)
def _cliff_rock(k=1.0):
    ROCKS = ("#6e6862", "#7a746c", "#857e74", "#625c56", "#8e877c")
    def fn(c, n):
        band = vnoise(c.z * .55 + vnoise(c.x * .13 * k, c.y * .2) * 1.3, c.x * .05)
        if n.z > .62 and vnoise(c.x * .9, c.y * .9 + c.z * .3) > .38: return ("#5e8a3a", "#6e9a44", "#4e7a30")[int(vnoise(c.x * 2.3, c.y * 2.1) * 2.99)]
        if n.z > .35 and vnoise(c.x * 1.1, c.y * 1.2 + c.z * .5) > .74: return "#a8a888"
        return ROCKS[min(4, int(band * 5))]
    return fn

RF_OW, RF_OH = 4.3, 4.9
def _rf_face_y(x, z):                      # how far the rock bulges out (-y) or recedes, by height and noise
    OW, OH = RF_OW, RF_OH
    n = vnoise(x * .23 + 3, z * .3) * 1.6 + vnoise(x * .7, z * .8 + 9) * .5 + vnoise(x * 2.1, z * 2.3) * .12
    flat = max(0, 1 - max(0, abs(x) - OW - 1.8) / 3.5) * max(0, 1 - max(0, z - OH - 1.5) / 3)   # flat round the portal
    return (-n + .9) * (1 - flat) - .25 * flat + z * .22 + (abs(x) > 18) * (abs(x) - 18) * -.35

def _rf_rock(M, X0, X1, xc):
    """The cliff face and the grassy top for x in [X0, X1] (cliff coordinates), shifted by -xc so every vertex stays
    inside the +-16 units a model can hold."""
    OW, OH, face_y, paint = RF_OW, RF_OH, _rf_face_y, _cliff_rock()
    bm = bmesh.new(); Z1, S = 10.8, .6
    nx, nz = int(round((X1 - X0) / S)), int(Z1 / S)
    vs = {}
    for i in range(nx + 1):
        for j in range(nz + 1):
            x, z = X0 + i * S, j * S
            vs[i, j] = bm.verts.new((x - xc, face_y(x, z), z - .4))
    for i in range(nx):
        for j in range(nz):
            x, z = X0 + (i + .5) * S, (j + .5) * S
            if abs(x) < OW + .9 and z < OH + .9: continue
            bm.faces.new((vs[i, j], vs[i + 1, j], vs[i + 1, j + 1], vs[i, j + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        if f.normal.y > 0: f.normal_flip()
    M.add_bm(bm, "#7a746c", smooth=True, colorfn=paint)
    bm = bmesh.new(); vs = {}; ny = 14
    for i in range(nx + 1):
        for j in range(ny + 1):
            x = X0 + i * S; t = j / ny; y0 = face_y(x, Z1)
            y = y0 + t * 11; z = Z1 - .4 + t * 2.2 + vnoise(x * .3, t * 6) * 1.2 * t + vnoise(x * .9 + 4, t * 14) * .4
            vs[i, j] = bm.verts.new((x - xc, min(15.5, y), min(15.8, z)))
    for i in range(nx):
        for j in range(ny):
            bm.faces.new((vs[i, j], vs[i, j + 1], vs[i + 1, j + 1], vs[i + 1, j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        if f.normal.z < 0: f.normal_flip()
    M.add_bm(bm, "#5e8a3a", smooth=True, colorfn=paint)
    rr = random.Random(41 + int(xc))
    for k in range(10):   # boulders and scree along the foot of the cliff
        x = rr.uniform(X0 + 1, X1 - 1)
        if abs(x) < OW + 2.4: continue
        s = rr.uniform(.4, 1.3)
        b2 = bmesh.new(); bmesh.ops.create_icosphere(b2, subdivisions=2, radius=1.0)
        for v in b2.verts: v.co *= .8 + .35 * vnoise(v.co.x * 2 + k, v.co.y * 2 + v.co.z)
        bmesh.ops.scale(b2, vec=Vector((s * 1.3, s, s * .75)), verts=b2.verts)
        bmesh.ops.translate(b2, vec=Vector((x - xc, face_y(x, .5) - s * .7, s * .35)), verts=b2.verts)
        M.add_bm(b2, "#7a746c", smooth=True, colorfn=paint)

def rf_cliff_w(): M = Model(); _rf_rock(M, -27, -9, -18); return M
def rf_cliff_e(): M = Model(); _rf_rock(M, 9, 27, 18); return M

def rf_cliff():
    """The Ravensfell bunker: a sheer granite cliff 52 tiles across, the Department of Energy's hangar cut into it.
    A concrete portal with hazard stripes frames the garage opening (8 x 4.6 tiles, centred on x = 0); behind it the
    hangar bay (12 wide, 9.5 deep) with ceiling lights, pipes, floor lines and a doorway in the back wall into a second
    bay (where the barricade and the tank go). The cliff faces -y (the game's south); origin on the ground at the
    middle of the opening, on the line of the cliff face."""
    M = Model()
    OW, OH = RF_OW, RF_OH
    _rf_rock(M, -9, 9, 0)
    # the portal: a concrete frame, set into the rock, with hazard stripes down the jambs
    CON, COND = "#b8b2a6", "#9a948a"
    rbox(M, (0, -.25, OH + .9), (2 * OW + 3.4, 1.0, 1.8), CON, b=.12, cuts=2)                       # lintel
    for sx in (-1, 1):
        rbox(M, (sx * (OW + .85), -.25, (OH + .9) / 2), (1.7, 1.0, OH + .9), CON, b=.12, cuts=2)     # jambs
        for k in range(9):   # yellow and black chevrons down the inside of each jamb
            rbox(M, (sx * (OW + .04), -.55, .3 + k * .52), (.06, .3, .46), "#f2c21a" if k % 2 else "#1a1a1a", b=.01, rot=(0, sx * 25, 0))
        cyl(M, (sx * (OW + .85), -.82, OH + .3), (sx * (OW + .85), -.92, OH + .3), .2, "#e8302a", 14, glow=True)   # warning lamps
        rbox(M, (sx * (OW + 2.3), -.15, 1.2), (1.2, .7, 2.4), COND, b=.1)                           # wing walls
    rbox(M, (0, -.8, OH + 1.15), (5.6, .12, 1.0), "#2a2c30", b=.04)                                  # the sign board (the game paints the name on it)
    # the hangar bay behind the opening
    HW, HD, HH = 6.0, 9.6, 5.8
    rbox(M, (0, HD / 2, -.05), (2 * HW, HD, .1), "#8a867e", b=.01)                                    # floor
    for x in (-2.2, 2.2): rbox(M, (x, HD / 2, .01), (.12, HD - .4, .02), "#f2c21a", b=.0)            # yellow lane lines
    rbox(M, (0, HD / 2, HH + .2), (2 * HW + .6, HD, .4), "#5a5e62", b=.02)                            # ceiling
    for sx in (-1, 1):
        rbox(M, (sx * (HW + .2), HD / 2, HH / 2), (.4, HD, HH), "#7e7a74", b=.02, cuts=3)             # side walls
        for k in range(4):
            rbox(M, (sx * (HW - .02), 1.4 + k * 2.3, 2.6), (.06, .6, 4.6), "#66625c", b=.01)            # pilasters
        tube(M, [(sx * (HW - .25), .2, HH - .5), (sx * (HW - .25), HD - .2, HH - .5)], .12, "#c8302a", res=2, segs=8, bev_res=1)   # pipes
        tube(M, [(sx * (HW - .5), .2, HH - .3), (sx * (HW - .5), HD - .2, HH - .3)], .08, "#3a6ab0", res=2, segs=8, bev_res=1)
        rbox(M, (sx * (HW - .6), 7.2, .6), (.9, 1.4, 1.2), "#4a4e52", b=.05)                         # equipment cabinets
        rbox(M, (sx * (HW - .6), 7.2, 1.0), (.92, 1.0, .12), "#5ab8ff", b=.01, glow=True)
    for k in range(3):
        rbox(M, (0, 1.6 + k * 3, HH - .02), (3.6, .35, .1), "#fff8e0", b=.02, glow=True)              # ceiling lights
    # the back wall, a doorway in it, the back bay behind
    BD, BW = 12.0, 3.6
    for sx in (-1, 1):
        rbox(M, (sx * (HW + 2.3) / 2 + sx * 0, HD + .2, HH / 2), (HW - 2.3 + .4, .4, HH), "#7e7a74", b=.02, cuts=2)
    rbox(M, (0, HD + .2, (3.6 + HH) / 2), (4.6, .4, HH - 3.6), "#7e7a74", b=.02)
    rbox(M, (0, HD - .05, 3.7), (4.9, .12, .2), "#f2c21a", b=.02)
    return M

def rf_bay():
    """The back bay behind the hangar's back wall, where the tank waits: origin on the back wall's line."""
    M = Model(); BD, BW = 12.0, 3.6
    rbox(M, (0, BD / 2, -.05), (2 * BW, BD, .1), "#7a766e", b=.01)
    rbox(M, (0, BD / 2, 4.4), (2 * BW + .6, BD, .4), "#4a4e52", b=.02)
    for sx in (-1, 1): rbox(M, (sx * (BW + .2), BD / 2, 2.1), (.4, BD, 4.2), "#6e6a64", b=.02)
    rbox(M, (0, BD + .2, 2.1), (2 * BW + .4, .4, 4.2), "#6e6a64", b=.02)
    rbox(M, (0, BD / 2, 4.18), (2.2, .3, .08), "#fff0c8", b=.01, glow=True)
    return M

def rf_door():
    """The Ravensfell garage door: a heavy sectional steel door 8.6 x 5 tiles, ribbed panels, bolted seams, a hazard
    band along the bottom and a row of small windows. Front -y; origin at the bottom middle."""
    M = Model(); W, H = 8.7, 5.0
    rbox(M, (0, 0, H / 2), (W, .22, H), "#5a6066", b=.03)
    for k in range(9):
        z = .55 + k * .52
        rbox(M, (0, -.12, z), (W - .1, .06, .07), "#464c52", b=.01)
        for x in range(-4, 5): cyl(M, (x * .98, -.14, z + .1), (x * .98, -.17, z + .1), .035, "#8a9096", 6, bev=0)
    for k in range(-3, 4):
        rbox(M, (k * 1.15, -.13, 3.6), (.7, .04, .32), "#2a3a48", b=.01)
    for k in range(12):
        rbox(M, (-W / 2 + .36 + k * .725, -.13, .22), (.36, .04, .4), "#f2c21a" if k % 2 else "#1a1a1a", b=.005, rot=(0, 30, 0))
    rbox(M, (0, -.13, .02), (W, .06, .05), "#2a2a2a", b=.01)
    return M

def rf_barricade():
    """The barricade over the back doorway: steel plates welded across, I-beams braced against it, sandbags and a
    hand-painted KEEP OUT. 4.8 wide, 3.7 tall; front -y, origin on the ground in the middle."""
    M = Model(); rr = random.Random(7)
    for k in range(4):
        rbox(M, (rr.uniform(-.2, .2), -.05 - k * .02, .5 + k * .85), (4.6 + rr.uniform(-.3, .3), .1, .95), ("#6a6e72", "#5a5e62", "#767a7e", "#62666a")[k], b=.02, rot=(0, rr.uniform(-4, 4), 0))
    for sx in (-1, 1):
        rbox(M, (sx * 1.3, -.4, 1.6), (.22, .14, 3.6), "#7a3a2a", b=.02, rot=(18, sx * 6, 0))      # rusty I-beams braced against it
        rbox(M, (sx * 1.3, -.4, 1.6), (.06, .3, 3.6), "#7a3a2a", b=.01, rot=(18, sx * 6, 0))
    rbox(M, (0, -.15, 2.4), (4.8, .16, .2), "#5a3a26", b=.02, rot=(0, 14, 0))
    rbox(M, (0, -.17, 1.2), (4.8, .16, .2), "#5a3a26", b=.02, rot=(0, -12, 0))
    for k in range(7):   # a row of sandbags along the foot
        ell(M, (-1.95 + k * .65, -.45, .18), (.36, .24, .18), ("#b8a47a", "#a8946a", "#c2ae84")[k % 3], segs=12, rings=8)
    for k in range(5): ell(M, (-1.3 + k * .65, -.45, .46), (.36, .24, .17), ("#a8946a", "#c2ae84")[k % 2], segs=12, rings=8)
    rbox(M, (.2, -.13, 3.15), (1.8, .03, .4), "#e8e4d8", b=.01)                                 # the painted board
    for k in range(6): rbox(M, (-.55 + k * .25, -.15, 3.15), (.12, .02, .26), "#c8302a", b=.005)
    return M

def rf_debris():
    """A buckled steel plate off the barricade, thrown by the blast."""
    M = Model()
    rbox(M, (0, 0, 0), (1.4, .1, .8), "#62666a", b=.02, rot=(0, 8, 4)); rbox(M, (.4, -.05, .2), (.5, .08, .4), "#3a2a20", b=.02)
    return M

def rf_helipad():
    """A helipad on the apron: a concrete disc, a yellow ring, a white H, a few landing lights. 6 tiles across."""
    M = Model()
    cyl(M, (0, 0, 0), (0, 0, .04), 3.0, "#a8a49c", 48, bev=.01)
    cyl(M, (0, 0, .04), (0, 0, .05), 2.6, "#f2c21a", 48, bev=0); cyl(M, (0, 0, .045), (0, 0, .055), 2.4, "#a8a49c", 48, bev=0)
    for x in (-.65, .65): rbox(M, (x, 0, .06), (.3, 2.2, .02), "#f4f2ec", b=0)
    rbox(M, (0, 0, .06), (1.0, .3, .02), "#f4f2ec", b=0)
    for k in range(8):
        a = math.tau * k / 8; cyl(M, (math.cos(a) * 2.8, math.sin(a) * 2.8, .04), (math.cos(a) * 2.8, math.sin(a) * 2.8, .12), .07, "#9adcff", 10, glow=True)
    return M

HELI, HELI2, HGLASS = "#1c1e22", "#2a2c31", "#3a5a72"
def doe_heli():
    """The Department of Energy's helicopter: a sleek black utility helicopter on skids. A smooth lofted cabin with a
    blue-and-yellow DOE band down each side, framed cockpit glazing with chin windows and wipers, cockpit doors, the
    right cargo door slid back on its rails (troop seats and the hold showing), an engine cowling with intakes and
    angled exhausts, the rotor head, a tapering tail boom with the drive-shaft fairing, a swept fin with its tail rotor,
    a tailplane with end plates, a tail skid, nav lights and beacons. The main rotor is doe_heli_rotor (spun by the
    game, mast top at z 3.3). Origin on the ground under the cabin; front +y. About 2.4 x 11 tiles."""
    M = Model(); zc = 1.45
    BODY, BELLY, BAND, PIN, TRIM, GLASS = "#1d2026", "#2c3038", "#2a64b0", "#f2c21a", "#3a3e46", "#47708e"
    def paint(co, nrm):   # the DOE band and a yellow pinstripe along the sides, a lighter belly
        if co.z < zc - .62: return BELLY
        if abs(co.x) > .55 and -2.3 < co.y < 2.3:
            dz = co.z - (zc - .22 + co.y * .025)
            if abs(dz) < .13: return BAND
        return BODY
    def fine(secs, n=4):   # extra sections between each pair so the painted band runs clean
        out = []
        for s0, s1 in zip(secs, secs[1:]):
            p0 = s0[5] if len(s0) > 5 else 2.0; p1 = s1[5] if len(s1) > 5 else 2.0
            for k in range(n): t = k / n; out.append(tuple(a + (b - a) * t for a, b in zip(s0[:5], s1[:5])) + (p0 + (p1 - p0) * t,))
        return out + [tuple(secs[-1][:5]) + ((secs[-1][5] if len(secs[-1]) > 5 else 2.0),)]
    loft(M, fine([(3.25, 0, zc - .18, .08, .08), (3.1, 0, zc - .14, .42, .4), (2.8, 0, zc - .06, .74, .7), (2.3, 0, zc + .02, .94, .88, 2.6),
             (1.6, 0, zc + .1, 1.03, .98, 2.8), (.4, 0, zc + .12, 1.06, 1.02, 3.0), (-1.0, 0, zc + .14, 1.05, 1.0, 3.0),
             (-1.8, 0, zc + .22, .92, .92, 2.8), (-2.4, 0, zc + .42, .62, .66, 2.4), (-2.9, 0, zc + .66, .36, .38)]), BODY, segs=72, colorfn=paint)
    # the cockpit glazing, its frame (a centre post and two side frames), chin windows, wipers
    loft(M, [(3.06, 0, zc + .02, .12, .1), (2.82, 0, zc + .26, .6, .44), (2.35, 0, zc + .6, .88, .54), (1.75, 0, zc + .8, .95, .45), (1.45, 0, zc + .85, .32, .2)], GLASS, segs=28)
    tube(M, [(0, 3.0, zc + .2), (0, 2.82, zc + .72), (0, 2.35, zc + 1.12), (0, 1.75, zc + 1.24), (0, 1.48, zc + 1.06)], .035, TRIM, res=3, segs=6, bev_res=1)
    for sx in (-1, 1):
        tube(M, [(sx * .45, 2.98, zc + .12), (sx * .62, 2.7, zc + .55), (sx * .72, 2.3, zc + .95), (sx * .76, 1.75, zc + 1.12)], .03, TRIM, res=3, segs=6, bev_res=1)
        tube(M, [(sx * .9, 2.32, zc + .2), (sx * .92, 2.3, zc + .9)], .03, TRIM, res=2, segs=6, bev_res=1)
        ell(M, (sx * .36, 2.92, zc - .34), (.22, .1, .16), GLASS, segs=14, rings=8)
        rbox(M, (sx * .28, 2.98, zc + .36), (.03, .03, .42), "#101114", b=.008, rot=(-35, 0, sx * 18))
        # cockpit doors: a window and the door seam, a step below
        side_decal(M, [(2.15, zc - .1), (1.35, zc - .1), (1.35, zc + .55), (2.05, zc + .62)], sx * 1.045, GLASS, sx)
        side_decal(M, [(2.28, zc - .62), (2.24, zc - .62), (2.24, zc + .7), (2.28, zc + .7)], sx * 1.05, TRIM, sx)
        side_decal(M, [(1.28, zc - .62), (1.24, zc - .62), (1.24, zc + .74), (1.28, zc + .74)], sx * 1.065, TRIM, sx)
        rbox(M, (sx * 1.0, 1.8, zc - .86), (.22, .4, .04), TRIM, b=.01)
        cyl(M, (sx * .98, 1.15, zc + .8), (sx * 1.03, 1.15, zc + .8), .05, "#e8302a" if sx < 0 else "#36d46a", 8, glow=True)   # nav lights
    # the open cargo door on the right (+x): the dark hold with its troop seats, the door slid back on its rails
    side_decal(M, [(1.05, zc - .66), (-1.05, zc - .66), (-1.05, zc + .66), (1.05, zc + .66)], 1.085, "#0d0e10", 1)
    for k in range(4):
        y = .72 - k * .48
        side_decal(M, [(y + .17, zc - .2), (y - .17, zc - .2), (y - .17, zc + .42), (y + .17, zc + .42)], 1.09, "#4a4f58", 1)     # seat backs
        side_decal(M, [(y + .03, zc - .18), (y - .03, zc - .18), (y - .03, zc + .4), (y + .03, zc + .4)], 1.095, "#b03a2a", 1)    # harness
        side_decal(M, [(y + .2, zc - .3), (y - .2, zc - .3), (y - .2, zc - .2), (y + .2, zc - .2)], 1.092, "#5a606a", 1)         # seat pans
    rbox(M, (.95, 0, zc - .7), (.3, 2.2, .07), TRIM, b=.01)                                       # the hold's floor lip
    for z in (zc - .72, zc + .7): rbox(M, (1.1, -.6, z), (.05, 3.2, .05), "#555a62", b=.01)       # door rails
    rbox(M, (1.16, -1.6, zc), (.06, 1.15, 1.32), BODY, b=.03)                                     # the door, slid back
    rbox(M, (1.19, -1.5, zc + .25), (.02, .62, .42), GLASS, b=.01)
    rbox(M, (1.19, -1.6, zc - .22), (.02, 1.15, .1), BAND, b=.005); rbox(M, (1.195, -1.6, zc - .1), (.02, 1.15, .03), PIN, b=.003)
    rbox(M, (1.2, -1.15, zc - .1), (.03, .14, .05), "#8a9098", b=.01)                             # handle
    side_decal(M, [(1.25, zc - .1), (.95, zc - .1), (.95, zc + .5), (1.25, zc + .5)], -1.075, GLASS, -1)   # left cabin windows
    side_decal(M, [(.2, zc - .1), (-.5, zc - .1), (-.5, zc + .5), (.2, zc + .5)], -1.075, GLASS, -1)
    # the engine cowling: intakes, panel seams, angled exhausts, the mast fairing and rotor head, beacons
    loft(M, [(1.3, 0, zc + 1.05, .2, .08), (1.0, 0, zc + 1.16, .72, .3, 2.8), (-1.3, 0, zc + 1.14, .7, .34, 2.8), (-2.1, 0, zc + .98, .32, .16)], BODY, segs=24)
    for sx in (-1, 1):
        ell(M, (sx * .42, 1.02, zc + 1.2), (.2, .06, .14), "#08090a", segs=12, rings=6)
        for k in range(3): rbox(M, (sx * .42, 1.05, zc + 1.12 + k * .08), (.3, .02, .02), "#3a3e46", b=.003)
        cyl(M, (sx * .5, -1.45, zc + 1.22), (sx * .78, -2.05, zc + 1.38), .15, "#3c3a38", 14, bev=.02, r2=.13)
        cyl(M, (sx * .77, -2.03, zc + 1.38), (sx * .79, -2.07, zc + 1.39), .1, "#0a0a0a", 12, bev=0)
        rbox(M, (sx * .69, -.2, zc + 1.18), (.02, 1.6, .02), "#33363c", b=.004)
    cyl(M, (0, .1, zc + 1.4), (0, .1, zc + 1.7), .3, BODY, 18, bev=.06, r2=.18)                  # mast fairing
    cyl(M, (0, .1, zc + 1.7), (0, .1, zc + 1.95), .1, "#4a4e56", 12)                               # mast
    cyl(M, (0, .1, zc + 1.62), (0, .1, zc + 1.7), .24, "#5a5e66", 16, bev=.01)                     # swashplate
    cyl(M, (0, -.9, zc + 1.48), (0, -.9, zc + 1.56), .06, "#e8302a", 8, glow=True)                 # beacons
    cyl(M, (0, -.4, zc - .99), (0, -.4, zc - 1.05), .06, "#e8302a", 8, glow=True)
    rbox(M, (0, -1.5, zc - 1.0), (.06, .5, .14), TRIM, b=.02, rot=(0, 0, 0))                       # belly antenna
    # the tail boom with its drive-shaft fairing and DOE roundel, the fin and tail rotor, the tailplane, the tail skid
    loft(M, [(-2.6, 0, zc + .66, .42, .44), (-5.0, 0, zc + .86, .24, .27), (-7.3, 0, zc + 1.05, .15, .17)], BODY, segs=20)
    loft(M, [(-2.5, 0, zc + 1.0, .1, .06), (-6.8, 0, zc + 1.2, .06, .04)], TRIM, segs=10)
    for sx in (-1, 1):
        rr = [(math.cos(a) * .2, math.sin(a) * .2) for a in [i * math.tau / 16 for i in range(16)]]
        side_decal(M, [(-4.1 + dy, zc + .88 + dz) for dy, dz in rr], sx * .295, "#f4f4f4", sx)
        side_decal(M, [(-4.1 + dy * .7, zc + .88 + dz * .7) for dy, dz in rr], sx * .3, BAND, sx)
        side_decal(M, [(-4.1 + dy * .3, zc + .88 + dz * .3) for dy, dz in rr], sx * .305, PIN, sx)
        side_decal(M, [(-5.0, zc + .82), (-6.2, zc + .92), (-6.2, zc + .98), (-5.0, zc + .9)], sx * (.26 - .04), "#f4f4f4", sx)
    side_body(M, [(-6.5, zc + .95), (-7.45, zc + 1.0), (-8.05, zc + 2.75), (-7.6, zc + 2.8), (-7.15, zc + 1.6)], .07, BODY, bev=.04)
    side_body(M, [(-7.3, zc + .95), (-7.7, zc + .95), (-7.9, zc + .3), (-7.75, zc + .3)], .05, BODY, bev=.03)   # ventral fin
    tube(M, [(0, -7.6, zc + .32), (0, -8.0, zc + .12), (0, -8.25, zc + .14)], .03, TRIM, res=3, segs=6, bev_res=1)   # tail skid
    plate(M, [(0, -6.2), (1.15, -6.5), (1.15, -6.85), (0, -6.8), (-1.15, -6.85), (-1.15, -6.5)], zc + .97, zc + 1.03, BODY, bev=.02)
    for sx in (-1, 1): side_body(M, [(-6.4, zc + .85), (-6.95, zc + .85), (-6.95, zc + 1.2), (-6.5, zc + 1.2)], .02, BODY, bev=.01, at=sx * 1.15)
    cyl(M, (-.08, -7.78, zc + 2.2), (-.28, -7.78, zc + 2.2), .1, "#4a4e56", 10)                    # tail rotor (left side)
    for k in range(4):
        a = math.tau * k / 4 + .4
        rbox(M, (-.3, -7.78 + math.cos(a) * .44, zc + 2.2 + math.sin(a) * .44), (.025, .14, .86), "#25272b", b=.01, rot=(math.degrees(a) + 90, 0, 0))
        rbox(M, (-.31, -7.78 + math.cos(a) * .82, zc + 2.2 + math.sin(a) * .82), (.03, .15, .1), PIN, b=.005, rot=(math.degrees(a) + 90, 0, 0))
    cyl(M, (-.05, -7.85, zc + 2.78), (-.05, -7.85, zc + 2.86), .06, "#f4f4f4", 8, glow=True)
    # skids: curled up at the front, arched cross tubes, a boarding step
    for sx in (-1, 1):
        tube(M, [(sx * 1.08, 2.45, .32), (sx * 1.08, 2.25, .12), (sx * 1.08, 1.9, .07), (sx * 1.08, -1.9, .07), (sx * 1.08, -2.05, .1)], .065, "#2a2c30", res=5, segs=10, bev_res=1)
        for y in (1.25, -1.05): tube(M, [(sx * 1.08, y, .07), (sx * 1.02, y, .4), (sx * .8, y, .62), (sx * .55, y, zc - .85)], .055, "#2a2c30", res=4, segs=8, bev_res=1)
        rbox(M, (sx * 1.22, .1, .38), (.2, .55, .04), "#3a3e46", b=.01)
        for y in (-.1, .3): rbox(M, (sx * 1.13, y, .23), (.03, .03, .3), "#2a2c30", b=.008)
    return M

def doe_heli_rotor():
    """The main rotor: a rounded hub with blade grips and pitch links, four long tapered blades (radius 5.2) with
    yellow tips, centred on the mast; spun about z."""
    M = Model()
    cyl(M, (0, 0, -.14), (0, 0, .1), .26, "#3a3c40", 16, bev=.04)
    ell(M, (0, 0, .14), (.16, .16, .1), "#4a4e56", segs=12, rings=6)
    for k in range(4):
        a = math.radians(k * 90); c, s = math.cos(a), math.sin(a)
        rbox(M, (c * .42, s * .42, 0), (.42, .16, .12), "#4a4e56", b=.03, rot=(0, 0, k * 90))                    # grip
        cyl(M, (c * .3 - s * .14, s * .3 + c * .14, -.14), (c * .3 - s * .14, s * .3 + c * .14, .02), .025, "#8a9098", 6)   # pitch link
        bm = bmesh.new(); L0, L1 = .6, 5.2
        pts = [(L0, -.18), (L1 - .2, -.14), (L1, -.1), (L1, .1), (L1 - .2, .14), (L0, .2)]
        vs = [bm.verts.new((x * c - y * s, x * s + y * c, .025)) for x, y in pts]
        f = bm.faces.new(vs); bmesh.ops.solidify(bm, geom=[f], thickness=.05)
        M.add_bm(bm, "#16171a", smooth=False)
        rbox(M, (c * 5.0, s * 5.0, .03), (.38, .3, .06), PIN_Y, b=.01, rot=(0, 0, k * 90))
    return M

PIN_Y = "#f2c21a"

def coke_brick():
    """A brick of cocaine: a white block wrapped in clear tape, a stamped logo. 0.42 x 0.26 x 0.1 tiles, centred."""
    M = Model()
    rbox(M, (0, 0, 0), (.42, .26, .1), "#f4f2ee", b=.03)
    for x in (-.12, .12): rbox(M, (x, 0, 0), (.04, .27, .11), "#d8e4e8", b=.01)
    rbox(M, (0, 0, .051), (.1, .08, .005), "#c8302a", b=0)
    return M

def coke_crate():
    """A wooden crate stencilled ENERGY, lid off, packed with taped white bricks. 1 x 1, on the ground."""
    M = Model()
    rbox(M, (0, 0, .3), (.9, .76, .6), "#9a7048", b=.03, cuts=2, colorfn=grain("#9a7048", "#7a5230", "#b08458"))
    rbox(M, (0, 0, .58), (.8, .66, .04), "#3a2a1a", b=.01)
    for i in range(3):
        for j in range(2):
            rbox(M, (-.27 + i * .27, -.15 + j * .3, .63), (.24, .26, .09), "#f4f2ee", b=.025)
    rbox(M, (0, -.39, .32), (.6, .01, .14), "#2a2a2a", b=0)
    rbox(M, (.55, .1, .03), (.6, .5, .06), "#9a7048", b=.01, rot=(0, 0, 25))                      # the lid on the ground
    return M

def weapons_crate():
    """A long olive weapons crate on the hangar floor: rope handles, stencilled markings, steel catches. The lid is
    weapons_crate_lid (the game opens it). 2.2 x 0.9, origin on the ground in the middle; long axis x."""
    M = Model()
    rbox(M, (0, 0, .3), (2.2, .9, .6), GUARD_OD, b=.04, cuts=3, colorfn=grain(GUARD_OD, "#4a5632", "#66744a"))
    for sx in (-1, 1):
        tube(M, [(sx * 1.1, -.2, .42), (sx * 1.22, 0, .38), (sx * 1.1, .2, .42)], .03, "#c8b48a", res=3, segs=6, bev_res=1)
        rbox(M, (sx * .7, -.46, .5), (.12, .04, .14), STEEL, b=.01)
    rbox(M, (0, -.455, .3), (1.2, .01, .16), "#e8e4d4", b=0)
    return M

def weapons_crate_lid():
    """The weapons crate's lid, its hinge line along y = +0.45 (the game swings it open about x there)."""
    M = Model()
    rbox(M, (0, -.45, .05), (2.24, .92, .1), "#4a5632", b=.03)
    rbox(M, (0, -.45, .1), (1.4, .4, .01), "#e8e4d4", b=0)
    return M

def rpg():
    """An RPG: a launcher tube with its flared back blast cone, two grips, a sight and wooden heat guards, and the
    pointed warhead loaded in the front. Long axis down the hand rig's -y like the other guns."""
    M = Model()
    cyl(M, (0, 0, .55), (0, 0, -.55), .055, "#3a4230", 16)                       # the tube
    cyl(M, (0, 0, .55), (0, 0, .82), .055, "#3a4230", 16, r2=.11)                # the blast cone
    cyl(M, (0, 0, .82), (0, 0, .85), .11, "#2a2e24", 16, bev=0)
    for z in (-.25, .05): rbox(M, (0, 0, z), (.13, .13, .22), "#8a5a2e", b=.03)  # wooden heat guards
    rbox(M, (0, -.12, .12), (.05, .12, .09), "#24292d", b=.015, rot=(15, 0, 0))   # grips
    rbox(M, (0, -.12, -.12), (.05, .12, .09), "#24292d", b=.015, rot=(15, 0, 0))
    rbox(M, (.06, .09, -.15), (.04, .06, .12), "#24292d", b=.01)                  # the sight
    cyl(M, (0, 0, -.55), (0, 0, -.72), .045, "#4a5638", 12)                      # the rocket's motor
    cyl(M, (0, 0, -.72), (0, 0, -.82), .045, "#4a5638", 14, r2=.085)
    cyl(M, (0, 0, -.82), (0, 0, -.98), .085, "#4a5638", 14)                      # the warhead
    cyl(M, (0, 0, -.98), (0, 0, -1.12), .085, "#4a5638", 14, r2=.012)
    cyl(M, (0, 0, -1.12), (0, 0, -1.16), .012, "#c8b048", 8)
    return M

def rpg_rocket():
    """The rocket in flight: warhead, motor and four tail fins; front +y."""
    M = Model()
    cyl(M, (0, -.35, 0), (0, .05, 0), .045, "#4a5638", 12)
    cyl(M, (0, .05, 0), (0, .15, 0), .045, "#4a5638", 12, r2=.085)
    cyl(M, (0, .15, 0), (0, .32, 0), .085, "#4a5638", 14)
    cyl(M, (0, .32, 0), (0, .46, 0), .085, "#4a5638", 14, r2=.012)
    for k in range(4):
        a = k * 90; rbox(M, (math.cos(math.radians(a)) * .07, -.3, math.sin(math.radians(a)) * .07), (.1, .14, .01), "#2a2e24", b=.004, rot=(0, -a, 0))
    cyl(M, (0, -.36, 0), (0, -.4, 0), .035, "#ffb040", 10, glow=True)
    return M

def jerrycan():
    """A jerrycan: pressed steel with the X ribs, three handles, the spout cap. About .5 tall, on the ground."""
    M = Model()
    rbox(M, (0, 0, .25), (.34, .17, .46), "#3e4a2c", b=.04)
    for sx in (-1, 1):
        rbox(M, (0, sx * .088, .25), (.3, .01, .05), "#34402a", b=.005, rot=(0, 52, 0)); rbox(M, (0, sx * .088, .25), (.3, .01, .05), "#34402a", b=.005, rot=(0, -52, 0))
    for x in (-.09, 0, .09): rbox(M, (x, 0, .52), (.04, .06, .08), "#3e4a2c", b=.01)
    cyl(M, (.12, 0, .48), (.16, 0, .56), .03, "#2a2c26", 10)
    return M

# the DOE's soldiers wear these over a black uniform (the game puts them on the head and chest bones)
def doe_helmet():
    """A ballistic helmet: a smooth black shell with side rails, a night-vision mount on the front, a strap.
    Fitted round a head of radius ~1 centred on the origin; front +y (the face)."""
    M = Model()
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=16, radius=1.0)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -.12 + max(0, v.co.y) * .25], context='VERTS')
    bmesh.ops.scale(bm, vec=Vector((1.13, 1.18, 1.08)), verts=bm.verts)
    bmesh.ops.translate(bm, vec=Vector((0, -.04, .18)), verts=bm.verts)
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=.08)
    M.add_bm(bm, "#1a1c1f", smooth=True)
    for sx in (-1, 1): rbox(M, (sx * 1.06, -.1, .3), (.1, .9, .14), "#2a2c30", b=.03, rot=(0, sx * -12, 0))
    rbox(M, (0, 1.12, .62), (.32, .14, .26), "#2a2c30", b=.04, rot=(-20, 0, 0))
    return M

def doe_mask():
    """A full-face respirator fitted to a head of radius ~1 (front +y): a dark rubber facepiece from brow to chin with
    a raised sealing rim, two big tinted lenses in steel rims (a green glint on each), the round voicemitter at the
    mouth with its grille, an olive filter canister screwed in at the left cheek, and the head harness: temple and
    cheek straps round to a pad at the back."""
    M = Model(); RUB, RUB2, RIM, LENS, OLIVE = "#2b2e33", "#1d1f23", "#7a7f88", "#16302c", "#5a6a3e"
    def keep(v): return v.co.y > .28 and -.92 < v.co.z < .5 and abs(v.co.x) < .86
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=1.0)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep(v)], context='VERTS')
    for v in bm.verts:   # a little proud of the face, pushed out more round the nose and mouth
        k = 1.06 + .1 * max(0, v.co.y - .7) * max(0, .3 - v.co.z)
        v.co *= k
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=.07)
    M.add_bm(bm, RUB, smooth=True)
    # the sealing rim round the edge
    pts = []
    for i in range(33):
        t = math.tau * i / 32; x, z = math.sin(t) * .84, .05 + math.cos(t) * .62
        z = max(-.9, min(.5, z)); y = math.sqrt(max(0.05, 1 - x * x - z * z)) * 1.07
        pts.append((x, y, z))
    tube(M, pts, .045, RUB2, res=2, segs=8, bev_res=1)
    for sx in (-1, 1):   # the lenses: a steel rim, the tinted glass, a glint
        c0, c1 = Vector((sx * .36, .88, .2)), Vector((sx * .43, 1.08, .22))
        cyl(M, tuple(c0), tuple(c1), .27, RIM, 24, bev=.03)
        cyl(M, tuple(c1 - Vector((sx * .005, .02, 0))), tuple(c1 + Vector((sx * .01, .025, 0))), .22, LENS, 24, bev=.02)
        ell(M, (sx * .37 + .04, 1.1, .3), (.07, .02, .045), "#a8f0dc", segs=8, rings=5, glow=True)
        # the harness: a temple strap and a cheek strap round to the back pad
        for z0, z1 in ((.32, .42), (-.35, -.2)):
            st = []
            for i in range(9):
                t = math.radians(52 + i * (150 - 52) / 8); z = z0 + (z1 - z0) * i / 8; R = math.sqrt(max(.1, 1 - z * z)) * 1.04
                st.append((sx * math.sin(t) * R, math.cos(t) * R, z))
            tube(M, st, .04, RUB2, res=2, segs=6, bev_res=1)
            cyl(M, (sx * .8, .52, z0), (sx * .84, .55, z0), .07, RIM, 10, bev=.01)   # buckle
    rbox(M, (0, -.98, .05), (.5, .1, .55), RUB2, b=.08, rot=(8, 0, 0))                          # back pad
    # the voicemitter at the mouth: a round housing, a grille, a front cap
    cyl(M, (0, .98, -.42), (0, 1.22, -.52), .24, RUB2, 20, bev=.04, r2=.21)
    for k in range(3): cyl(M, (0, 1.2 + k * .01, -.51), (0, 1.22 + k * .01, -.515), .2 - k * .055, RIM if k % 2 == 0 else RUB2, 18, bev=0)
    # the filter canister on the left cheek, screwed in, angled down and out, ribbed
    a, b = Vector((-.52, .86, -.38)), Vector((-.98, 1.12, -.62))
    cyl(M, tuple(a), tuple(a + (b - a) * .18), .16, RIM, 16, bev=.02)
    cyl(M, tuple(a + (b - a) * .15), tuple(b), .21, OLIVE, 22, bev=.05)
    for k in range(3):
        u = .35 + k * .2; cyl(M, tuple(a + (b - a) * (u - .03)), tuple(a + (b - a) * (u + .03)), .222, "#4a5832", 22, bev=.01)
    cyl(M, tuple(b), tuple(b + (b - a).normalized() * .03), .17, "#1a1b1d", 18, bev=0)
    return M

def doe_vest():
    """A plate carrier over the chest: front and back plates, magazine pouches, a radio and the shoulder straps.
    Fitted to a chest about 1 wide; front +y."""
    M = Model()
    rbox(M, (0, .3, 0), (.9, .16, .9), "#222428", b=.06)
    rbox(M, (0, -.32, 0), (.88, .14, .9), "#222428", b=.06)
    for sx in (-1, 1): rbox(M, (sx * .3, 0, .44), (.16, .7, .1), "#222428", b=.03)
    for k in range(3): rbox(M, (-.28 + k * .28, .42, -.22), (.22, .1, .3), "#2c2e33", b=.03)
    rbox(M, (.3, .42, .22), (.16, .08, .22), "#1a1b1e", b=.02); cyl(M, (.35, .42, .3), (.35, .42, .6), .015, "#1a1b1e", 6)
    rbox(M, (0, .39, .1), (.4, .02, .1), "#f2c21a", b=.005)
    return M

CW_BUILD = {"rf_cliff": rf_cliff, "rf_cliff_w": rf_cliff_w, "rf_cliff_e": rf_cliff_e, "rf_bay": rf_bay, "rf_door": rf_door, "rf_barricade": rf_barricade, "rf_debris": rf_debris, "rf_helipad": rf_helipad,
            "doe_heli": doe_heli, "doe_heli_rotor": doe_heli_rotor, "coke_brick": coke_brick, "coke_crate": coke_crate,
            "weapons_crate": weapons_crate, "weapons_crate_lid": weapons_crate_lid, "rpg": rpg, "rpg_rocket": rpg_rocket, "jerrycan": jerrycan,
            "doe_helmet": doe_helmet, "doe_mask": doe_mask, "doe_vest": doe_vest}

ROAD_BUILD = {"burnt_car0": lambda: burnt_car(1, "#9a3a2e"), "burnt_car1": lambda: burnt_car(2, "#3a5a8a"), "burnt_van": burnt_van, "burnt_stack": burnt_stack,
              "road_hut": road_hut, "road_generator": road_generator, "supply_crate": supply_crate, "bomber": bomber, "bomber_prop": bomber_prop,
              "strike_jet": strike_jet, "bomb": bomb, "mega_roller": mega_roller, "apc": apc, "tank": tank}



# ================================================================ the Mossbacks: the wet west-coast forest past the mountains
# Douglas fir, western red cedar, western hemlock with its drooping leader, a moss-hung bigleaf maple, sword ferns and
# mossy nurse logs. Blue-green, deep and damp next to the home woods' bright pines.
def wlathe(M, c, prof, col, segs=20, wob=None, colorfn=None, cap=True):
    """A lathe whose radius wobbles with the angle: wob(a, t) -> scale (t: 0 at the first ring, 1 at the last)."""
    bm = bmesh.new(); rings = []
    for j, (r, z) in enumerate(prof):
        t = j / max(1, len(prof) - 1); ring = []
        for k in range(segs):
            a = math.tau * k / segs; rr = r * (wob(a, t) if wob else 1)
            ring.append(bm.verts.new((c[0] + math.cos(a) * rr, c[1] + math.sin(a) * rr, c[2] + z)))
        rings.append(ring)
    for j in range(len(rings) - 1):
        for k in range(segs):
            bm.faces.new((rings[j][k], rings[j][(k + 1) % segs], rings[j + 1][(k + 1) % segs], rings[j + 1][k]))
    if cap:
        for ring, top in ((rings[0], False), (rings[-1], True)):
            if prof[-1 if top else 0][0] > 1e-4: bm.faces.new(ring if top else list(reversed(ring)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    M.add_bm(bm, col, colorfn=colorfn)

def _casc_paint(base, under, hi, seed=0):
    """Foliage paint: light on top, dark underneath, a little patchy (a few shades only, so the palette stays small)."""
    def f(co, n):
        v = vnoise(co.x * 2.3 + seed, co.y * 2.3 - co.z * 1.1)
        if n.z < -.15: return under
        if n.z > .55 and v > .55: return hi
        return _shade(base, .92 if v < .4 else 1.06 if v > .7 else 1)
    return f

def _bark(base, dark, n=12):
    def f(co, nv):
        a = math.atan2(co.y, co.x); return dark if math.cos(a * n + co.z * 1.3) > .55 else base
    return f

def _skirt(M, z, r, h, droop, lobes, phase, paint, segs=36, under=.18, off=(0, 0), rag=.2):
    """One tier of boughs: a lobed, ragged cone whose rim hangs down past its base, closed underneath."""
    rnd = random.Random(int(phase * 1000)); bumps = [rnd.uniform(-1, 1) for _ in range(segs)]
    def wob(a, t):
        k = int(round(a / math.tau * segs)) % segs
        return 1 + t * (rag * math.cos(lobes * a + phase) + .07 * math.cos(lobes * 2.3 * a + phase * 2) + rag * .6 * bumps[k] * t)
    prof = [(.06, -under * .3), (r * .55, -droop * .55), (r * .96, -droop), (r, -droop * .7), (r * .78, h * .22), (r * .42, h * .58), (.0001, h)]
    wlathe(M, (off[0], off[1], z), prof, "#2d5a4a", segs, wob, paint)

def casc_fir():
    """Douglas fir: a tall straight trunk, thick furrowed red-brown bark bare low down, then tiers of drooping
    dark blue-green boughs to a narrow spire."""
    M = Model()
    wlathe(M, (0, 0, 0), [(.34, 0), (.26, .12), (.2, .5), (.17, 1.6), (.12, 3.2), (.05, 4.6), (.0001, 5.0)], "#6a4030", 14,
           lambda a, t: 1 + .1 * math.cos(9 * a + t * 4) * (1 - t), _bark("#7a4a34", "#4e2e22", 9))
    paint = _casc_paint("#2f5e50", "#1c3a34", "#4a7c62", 1)
    tiers = [(1.45, .9, .7, .34), (1.85, 1.0, .75, .3), (2.3, .82, .7, .3), (2.7, .88, .7, .26), (3.1, .66, .66, .24), (3.45, .58, .6, .2), (3.8, .42, .58, .16), (4.1, .3, .55, .12)]
    for i, (z, r, h, dr) in enumerate(tiers):
        _skirt(M, z, r, h, dr, 5 + i % 3, i * 1.7 + .4, paint if i % 2 else _casc_paint("#2a5648", "#1c3a34", "#467862", 2), 26 - i, off=(.06 * math.cos(i * 2.1), .06 * math.sin(i * 2.1)), rag=.3)
    lathe(M, (0, 0, 4.55), [(.0001, 0), (.08, .05), (.0001, .55)], "#3e6e58", 8)
    # a few dead stubs on the bare trunk
    for k, (z, a) in enumerate(((.7, .4), (1.0, 2.6), (.85, 4.4))):
        cyl(M, (math.cos(a) * .15, math.sin(a) * .15, z), (math.cos(a) * .42, math.sin(a) * .42, z - .1), .025, "#5a3a2a", 6, bev=0)
    return M

def casc_cedar():
    """Western red cedar: a huge flared, buttressed base with stringy cinnamon bark, drooping J-shaped sprays of
    yellow-green foliage and a limp leader."""
    M = Model()
    wlathe(M, (0, 0, 0), [(.62, 0), (.44, .1), (.32, .3), (.25, .7), (.21, 1.4), (.15, 2.8), (.06, 4.0), (.0001, 4.3)], "#9a5a3a", 18,
           lambda a, t: 1 + (.28 * max(0, math.cos(5 * a)) ** 2) * max(0, 1 - t * 3) + .05 * math.cos(16 * a), _bark("#a8643e", "#6e3a24", 16))
    paint = _casc_paint("#5e8a3c", "#34522a", "#86b05a", 3)
    tiers = [(1.0, 1.2, 1.1, .5), (1.65, 1.08, 1.0, .46), (2.25, .92, .95, .4), (2.8, .76, .85, .34), (3.3, .58, .78, .28), (3.72, .4, .66, .2)]
    for i, (z, r, h, dr) in enumerate(tiers):
        _skirt(M, z, r, h, dr, 11 + i % 2, i * 2.3, paint, 32 - i * 2, .25, rag=.16)
    tube(M, [(0, 0, 4.0), (.03, 0, 4.4), (.12, 0, 4.62), (.22, 0, 4.66)], .05, "#6a9446", r_end=.015, res=4, segs=6, bev_res=1)
    # the buttress roots spreading over the ground
    for k in range(5):
        a = k * math.tau / 5 + .3
        tube(M, [(math.cos(a) * .3, math.sin(a) * .3, .25), (math.cos(a) * .62, math.sin(a) * .62, .06), (math.cos(a) * .9, math.sin(a) * .9, -.02)], .1, "#8a4e32", r_end=.03, res=3, segs=8, bev_res=1)
    return M

def casc_hemlock():
    """Western hemlock: slender, soft feathery tiers and the drooping leader that gives it away; moss on the trunk."""
    M = Model()
    wlathe(M, (0, 0, 0), [(.22, 0), (.16, .15), (.13, 1.0), (.09, 2.6), (.04, 3.6), (.0001, 3.8)], "#5a4a3e", 12,
           lambda a, t: 1 + .05 * math.cos(7 * a), lambda co, n: "#6e9a3e" if (n.x * .6 + n.y * .8) > .5 and co.z < 1.6 else "#5a4a3e")
    paint = _casc_paint("#3c7048", "#22422e", "#5e9466", 7)
    tiers = [(.9, .7, .7, .34), (1.35, .66, .7, .32), (1.8, .58, .66, .3), (2.2, .5, .62, .26), (2.6, .4, .58, .22), (2.95, .3, .52, .16), (3.25, .2, .45, .1)]
    for i, (z, r, h, dr) in enumerate(tiers):
        _skirt(M, z, r, h, dr, 9, i * 1.1 + .5, paint, 28 - i * 2, .2)
    # the leader nodding over at the top
    tube(M, [(0, 0, 3.55), (.02, 0, 3.86), (.1, 0, 3.98), (.18, 0, 3.92)], .05, "#3c7048", r_end=.014, res=4, segs=6, bev_res=1)
    return M

def casc_maple():
    """Bigleaf maple: a leaning trunk and spreading limbs furred with moss, curtains of hanging moss, a broad
    round crown of big bright leaves."""
    M = Model()
    moss = lambda co, n: "#7a9a3a" if n.z > -.2 and vnoise(co.x * 5, co.z * 4 + co.y * 5) > .3 else "#5e5240"
    tube(M, [(0, 0, -.05), (.05, 0, .8), (.2, .05, 1.6)], .22, "#5e5240", r_end=.15, res=6, segs=14, bev_res=2)
    blobs(M, [('ELLIPSOID', (.04 + .035 * k, -.06 + .04 * (k % 2), .1 + k * .2), .24, (1.15, 1.1, 1.3)) for k in range(8)], "#6a8a34", res=.04, thresh=.9,
          colorfn=lambda co, n: "#86a844" if vnoise(co.z * 5, co.x * 5) > .4 else "#6a8a34")
    limbs = [[(.2, .05, 1.5), (.7, .2, 2.0), (1.1, .3, 2.4)], [(.2, .05, 1.55), (-.4, .2, 2.1), (-.85, .3, 2.35)], [(.2, .05, 1.6), (.3, -.5, 2.2), (.4, -.9, 2.5)],
             [(.2, .05, 1.6), (.25, .4, 2.4), (.2, .7, 2.8)]]
    for pts in limbs:
        tube(M, pts, .1, "#5e5240", r_end=.05, res=4, segs=10, bev_res=1)
    # moss over the trunk and the tops of the limbs: lumpy green on the upper side
    blobs(M, [('ELLIPSOID', (.02 + .02 * k, .04, .3 + k * .28), .2, (1, 1, 1.2)) for k in range(5)], "#7a9a3a", res=.05, thresh=.6,
          colorfn=lambda co, n: "#86a844" if n.z > .2 else "#6a8a34" if vnoise(co.z * 6, co.x * 6) > .45 else "#5e5240")
    for pts in limbs:
        a, b, c = pts; blobs(M, [('BALL', (a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t, a[2] + (c[2] - a[2]) * t + .06), .13, (1, 1, 1)) for t in (.35, .6, .85)], "#7a9a3a", res=.05)
    # the crown
    crown = [(.9, .3, 2.55, .7), (-.7, .3, 2.5, .68), (.35, -.75, 2.65, .66), (.2, .6, 2.9, .68), (.1, 0, 3.05, .8), (-.3, -.4, 2.7, .62), (.7, -.3, 2.9, .6), (-.5, .5, 2.9, .55)]
    blobs(M, [('BALL', (x, y, z), r) for x, y, z, r in crown], "#6aa448", res=.07, thresh=.7, colorfn=_casc_paint("#6aa448", "#3e6a2e", "#9ccc6a", 5))
    # hanging moss: thin pale-green drapes under the limbs
    for pts in limbs:
        for t in (.45, .8):
            a, b, c = pts; x, y, z = a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t, a[2] + (c[2] - a[2]) * t
            for j in range(3):
                dx, dy = (j - 1) * .07, (j % 2) * .05 - .02; L = .45 + .2 * ((j + int(t * 10)) % 3) / 2
                tube(M, [(x + dx, y + dy, z - .02), (x + dx * 1.2, y + dy, z - L * .5), (x + dx * 1.3, y + dy, z - L)], .025, "#a4c070", r_end=.006, res=2, segs=4, bev_res=0)
    return M

def casc_fern():
    """A sword fern: a clump of long arching fronds with leaflets down both sides (each frond two-sided)."""
    M = Model(); bm = bmesh.new(); rnd = random.Random(7)
    def quad(a, b, c, d):
        vs = [bm.verts.new(p) for p in (a, b, c, d)]; bm.faces.new(vs); bm.faces.new([bm.verts.new(p) for p in (d, c, b, a)])
    for k in range(14):
        ang = k * math.tau / 14 + rnd.uniform(-.2, .2); L = rnd.uniform(.55, .8); rise = rnd.uniform(.35, .55); ca, sa = math.cos(ang), math.sin(ang)
        pts = []
        for i in range(7):
            t = i / 6; d = L * t; z = rise * math.sin(t * 2.3) * (1 - t * .25) + .02
            pts.append((ca * d, sa * d, z))
        for i in range(6):
            (x0, y0, z0), (x1, y1, z1) = pts[i], pts[i + 1]; w0 = .09 * (1 - i / 6) + .01; w1 = .09 * (1 - (i + 1) / 6) + .01
            px, py = -sa, ca
            quad((x0 - px * w0, y0 - py * w0, z0 - .02), (x1 - px * w1, y1 - py * w1, z1 - .02), (x1 + px * w1, y1 + py * w1, z1 - .02), (x0 + px * w0, y0 + py * w0, z0 - .02))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    M.add_bm(bm, "#3e7a3a", smooth=False, colorfn=lambda co, n: "#56984a" if co.z > .25 else "#3e7a3a" if co.z > .1 else "#2e5e2e")
    return M

def casc_log():
    """A fallen nurse log along x: furrowed bark, moss thick on top, cut ends with rings, a shelf fungus and a fern."""
    M = Model()
    m = lambda co, n: ("#7aa040" if vnoise(co.x * 3, co.y * 3) > .35 else "#6a9038") if n.z > .25 else "#5a3e2c" if math.cos(co.x * 14) > .4 else "#6e4c36"
    bm = bmesh.new(); segs = 18; rings = []
    for j in range(9):
        x = -1.2 + j * .3; r = .3 - .02 * abs(j - 4) / 4; ring = []
        for k in range(segs):
            a = math.tau * k / segs; rr = r * (1 + .05 * math.cos(9 * a + j))
            ring.append(bm.verts.new((x, math.cos(a) * rr, .24 + math.sin(a) * rr)))
        rings.append(ring)
    for j in range(8):
        for k in range(segs): bm.faces.new((rings[j][k], rings[j][(k + 1) % segs], rings[j + 1][(k + 1) % segs], rings[j + 1][k]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    M.add_bm(bm, "#5a3e2c", colorfn=m)
    for x in (-1.205, 1.205):
        for k, r in enumerate((.26, .18, .1)):
            cyl(M, (x, 0, .24), (x + (.004 if x > 0 else -.004) * (k + 1), 0, .24), r, ["#c89a6a", "#a87a50", "#c89a6a"][k], 16, bev=0)
    blobs(M, [('ELLIPSOID', (-.4 + k * .35, .02 * k, .5), .2, (1.5, .9, .5)) for k in range(4)], "#7aa040", res=.05, colorfn=lambda co, n: "#86ac48" if n.z > .4 else "#6a9038")
    ell(M, (.5, -.31, .32), (.12, .06, .025), "#d8b070", 10, 4); ell(M, (.6, -.3, .22), (.09, .05, .02), "#c89a5a", 10, 4)
    return M

CASC_BUILD = {"casc_tree0": casc_fir, "casc_tree1": casc_cedar, "casc_tree2": casc_hemlock, "casc_tree3": casc_maple, "casc_fern": casc_fern, "casc_log": casc_log}

# ---------------------------------------------------------------- The Mossbacks: Port Alder and its State Courthouse
STONE, STONE_L, STONE_D, BRONZE, COPPER = "#f2eee4", "#fbf9f4", "#d4ccbc", "#8a6a3a", "#5fae9c"

def _win(M, x, y, z, w, h, out):
    """A tall window on a wall facing +y (out=1) or -y (out=-1): a stone surround, dark blue glass, a white sash cross."""
    rbox(M, (x, y + out * .05, z), (w + .3, .12, h + .3), STONE_L, b=.03)
    rbox(M, (x, y + out * .1, z), (w, .06, h), "#2a4058", b=.01)
    rbox(M, (x, y + out * .14, z), (.06, .03, h), "#f4f4f0", b=.005); rbox(M, (x, y + out * .14, z + h * .15), (w, .03, .06), "#f4f4f0", b=.005)
    rbox(M, (x, y + out * .16, z + h / 2 + .2), (w + .5, .16, .14), STONE, b=.03)   # the hood over it

def _swin(M, x, y, z, w, h, out):
    """The same on a wall facing +x (out=1) or -x (out=-1)."""
    rbox(M, (x + out * .05, y, z), (.12, w + .3, h + .3), STONE_L, b=.03)
    rbox(M, (x + out * .1, y, z), (.06, w, h), "#2a4058", b=.01)
    rbox(M, (x + out * .14, y, z), (.03, .06, h), "#f4f4f0", b=.005)
    rbox(M, (x + out * .16, y, z + h / 2 + .2), (.16, w + .5, .14), STONE, b=.03)

def court_house():
    """The State Courthouse's middle: a three-storey white stone block (20 x 13 tiles) behind a portico of eight
    columns with a pediment, low steps down to the plaza, bronze doors, rows of tall windows, a cornice, and on top a
    drum ringed with columns under a copper dome and its lantern. Origin on the ground in the middle of the
    courthouse's footprint (16 deep: the portico reaches its front edge); front +y. The wings are court_wing."""
    M = Model()
    rbox(M, (0, -1.5, .25), (20.2, 13.2, .5), STONE_D, b=.05)
    rbox(M, (0, -1.5, 4.25), (19.6, 12.6, 7.5), STONE, b=.08, cuts=2)
    for z in (1.0, 1.5, 2.0):   # rusticated ground floor: grooves along the front and back
        for out in (1, -1): rbox(M, (0, -1.5 + out * 6.31, z), (19.6, .04, .05), STONE_D, b=.01)
    rbox(M, (0, -1.5, 2.65), (19.9, 12.9, .2), STONE_L, b=.04)                     # the string course over the ground floor
    rbox(M, (0, -1.5, 8.1), (20.4, 13.4, .45), STONE_L, b=.06)                     # the cornice
    rbox(M, (0, -1.5, 8.55), (19.8, 12.8, .5), STONE, b=.04)                       # the attic
    for x in [-8.4 + i * 2.1 for i in range(9)]:
        for z, h in ((1.4, 1.5), (4.2, 2.0), (6.6, 1.6)):
            if abs(x) > 1.9 or z > 2: _win(M, x, 4.8, z, .95, h, 1)
            _win(M, x, -7.8, z, .95, h, -1)
    # the bronze doors and their surround
    rbox(M, (0, 4.9, 2.35), (3.8, .3, 4.3), STONE_L, b=.06)
    rbox(M, (0, 5.05, 2.0), (3.1, .1, 3.5), BRONZE, b=.03)
    for x in (-.78, .78):
        for z in (1.1, 2.5): rbox(M, (x, 5.12, z), (1.2, .04, 1.1), "#a8844a", b=.02)
    rbox(M, (0, 5.1, 2.0), (.04, .06, 3.5), "#5a4422", b=.01)
    # the portico: a raised floor, eight columns, the entablature and the pediment
    rbox(M, (0, 6.5, .3), (15.4, 3.2, .6), STONE_D, b=.04)
    for i in range(8):
        x = -6.65 + i * 1.9
        cyl(M, (x, 7.4, .6), (x, 7.4, .85), .58, STONE_L, 20, bev=.04)
        lathe(M, (x, 7.4, .85), [(.46, 0), (.42, 6.4)], STONE_L, segs=20)
        for k in range(10):   # fluting
            a = math.tau * k / 10; cyl(M, (x + math.cos(a) * .43, 7.4 + math.sin(a) * .43, 1.0), (x + math.cos(a) * .4, 7.4 + math.sin(a) * .4, 7.1), .035, STONE_D, 5, bev=0)
        rbox(M, (x, 7.4, 7.4), (1.1, 1.1, .3), STONE_L, b=.05)
    rbox(M, (0, 6.4, 7.95), (15.4, 3.4, .8), STONE_L, b=.06)                     # entablature
    rbox(M, (0, 7.98, 7.95), (15.2, .1, .26), STONE_D, b=.02)
    prism(M, [(-7.9, 8.35), (7.9, 8.35), (0, 10.5)], 4.9, 8.2, STONE_L)            # the pediment
    prism(M, [(-6.8, 8.6), (6.8, 8.6), (0, 10.0)], 8.2, 8.26, STONE_D)
    for sx in (-1, 1):   # its raking cornices
        L = math.hypot(7.9, 2.15); a = math.degrees(math.atan2(2.15, 7.9))
        rbox(M, (sx * 3.95, 6.55, 9.45), (L + .3, 3.5, .22), STONE, b=.04, rot=(0, sx * a, 0))
    rbox(M, (0, 8.3, 9.15), (1.3, .08, .9), "#d8b04a", b=.04)   # the state seal
    # the steps down to the plaza (low: you walk up them)
    for i in range(3):
        rbox(M, (0, 8.25 + i * .55, .36 - i * .12), (16.4 + i * .6, .55, .12), STONE_D if i % 2 else STONE, b=.02)
    for sx in (-1, 1):   # lamps on the cheek walls
        rbox(M, (sx * 8.6, 8.6, .4), (.8, 1.4, .8), STONE, b=.05)
        cyl(M, (sx * 8.6, 8.6, .8), (sx * 8.6, 8.6, 2.3), .07, "#2a2a2c", 8)
        ell(M, (sx * 8.6, 8.6, 2.45), (.2, .2, .26), "#fff1c0", glow=True)
    # the drum and the dome
    lathe(M, (0, -1.5, 9.0), [(5.0, 0), (5.0, .5), (4.4, .5), (4.4, 2.6), (4.7, 2.6), (4.7, 2.95), (4.0, 2.95)], STONE, segs=36)
    for k in range(16):
        a = math.tau * k / 16; x, y = math.cos(a) * 4.62, -1.5 + math.sin(a) * 4.62
        cyl(M, (x, y, 9.5), (x, y, 11.6), .16, STONE_L, 10, bev=.02)
        a2 = a + math.tau / 32; rbox(M, (math.cos(a2) * 4.43, -1.5 + math.sin(a2) * 4.43, 10.5), (.5, .5, 1.3), "#2a4058", b=.02, rot=(0, 0, math.degrees(a2)))
    prof = [(4.1, 0)] + [(4.1 * math.cos(math.radians(t)), 3.7 * math.sin(math.radians(t))) for t in range(10, 91, 10)]
    lathe(M, (0, -1.5, 11.95), prof[:-1] + [(.55, 3.62)], COPPER, segs=40)
    for k in range(12):   # ribs
        a = math.tau * k / 12
        tube(M, [(math.cos(a) * 4.13 * math.cos(math.radians(t)), -1.5 + math.sin(a) * 4.13 * math.cos(math.radians(t)), 11.95 + 3.72 * math.sin(math.radians(t))) for t in range(0, 85, 12)], .06, "#7cc8b4", res=2, segs=6, bev_res=1)
    lathe(M, (0, -1.5, 15.5), [(.62, 0), (.62, .7), (.75, .75), (.2, 1.0)], STONE_L, segs=16)
    cyl(M, (0, -1.5, 16.4), (0, -1.5, 16.36), .05, "#d8b04a", 6)
    ell(M, (0, -1.5, 16.25), (.14, .14, .14), "#e8c060")
    return M

def court_wing():
    """One wing of the State Courthouse: two tall storeys of white stone (7 x 16 tiles) with windows all round, a
    cornice and a balustrade along the roof. The same both ends (placed either side of court_house). Front +y."""
    M = Model()
    rbox(M, (0, 0, .25), (7.2, 16.2, .5), STONE_D, b=.05)
    rbox(M, (0, 0, 3.6), (7, 15.8, 6.4), STONE, b=.08, cuts=2)
    rbox(M, (0, 0, 2.6), (7.2, 16, .18), STONE_L, b=.04)
    rbox(M, (0, 0, 6.95), (7.5, 16.3, .4), STONE_L, b=.05)
    for x in (-2.2, 0, 2.2):
        for z, h in ((1.4, 1.6), (4.5, 2.3)):
            for out in (1, -1): _win(M, x, out * 7.9, z, .95, h, out)
    for y in [-6.3 + i * 2.1 for i in range(7)]:
        for z, h in ((1.4, 1.6), (4.5, 2.3)):
            for out in (1, -1): _swin(M, out * 3.5, y, z, .95, h, out)
    for out in (1, -1):   # the balustrade
        rbox(M, (0, out * 7.95, 7.75), (7.4, .25, .15), STONE_L, b=.03); rbox(M, (out * 3.6, 0, 7.75), (.25, 16.1, .15), STONE_L, b=.03)
        for k in range(15):
            x = -3.4 + k * .485; lathe(M, (x, out * 7.95, 7.15), [(.06, 0), (.11, .15), (.06, .4), (.09, .5)], STONE, segs=8)
        for k in range(32):
            y = -7.8 + k * .5; lathe(M, (out * 3.6, y, 7.15), [(.06, 0), (.11, .15), (.06, .4), (.09, .5)], STONE, segs=8)
    rbox(M, (0, 0, 7.18), (7.0, 15.8, .06), "#8a8a8a", b=.01)                      # the flat roof
    return M

def court_column():
    """A marble column in the rotunda (1 tile, 4.5 high): a square base, a fluted shaft, a capital."""
    M = Model()
    rbox(M, (0, 0, .15), (.9, .9, .3), "#e4dccc", b=.04)
    lathe(M, (0, 0, .3), [(.34, 0), (.3, 3.0)], "#f4f0e6", segs=18)
    rbox(M, (0, 0, 3.4), (.85, .85, .25), "#e4dccc", b=.04)
    return M

def court_judge():
    """The judge's bench: a raised panelled walnut desk (4 x 2 tiles) with the witness box at one end, the seal on
    its front, a gavel and a lamp."""
    M = Model(); WAL, WAL_L = "#6a3e22", "#8a5634"
    rbox(M, (0, .2, .6), (4, 1.4, 1.2), WAL, b=.04)
    rbox(M, (0, .2, 1.25), (4.1, 1.5, .1), WAL_L, b=.03)
    for x in (-1.5, -.5, .5, 1.5): rbox(M, (x, .92, .6), (.8, .04, .8), WAL_L, b=.02)
    rbox(M, (0, .95, .7), (.5, .04, .5), "#d8b04a", b=.02)
    rbox(M, (0, -.6, .3), (4, .6, .6), WAL, b=.03)                                  # the platform behind
    rbox(M, (0, -.65, 1.1), (.7, .5, 1.0), "#3a2014", b=.05)                        # the judge's chair
    cyl(M, (1.2, .1, 1.3), (1.2, .1, 1.62), .03, "#2a2a2a", 6); ell(M, (1.2, .1, 1.7), (.16, .1, .08), "#2a6a3a")
    rbox(M, (-.6, .2, 1.34), (.3, .08, .06), "#4a2a14", b=.02)                      # the gavel
    return M

def court_desk():
    """An office desk with a computer: a beige monitor, the tower beside it, a keyboard; papers (2 x 1 tiles)."""
    M = Model()
    rbox(M, (0, 0, .7), (1.9, .85, .06), "#8a5a34", b=.02)
    for x in (-.85, .85): rbox(M, (x, 0, .35), (.12, .8, .7), "#6a4426", b=.02)
    rbox(M, (.3, .05, 1.05), (.62, .5, .55), "#d8d0bc", b=.05)                      # the monitor
    rbox(M, (.3, .31, 1.07), (.48, .02, .38), "#2a6a9a", b=.01, glow=True)
    rbox(M, (.3, -.05, .76), (.3, .3, .06), "#d8d0bc", b=.02)
    rbox(M, (-.45, 0, 1.0), (.22, .55, .55), "#d8d0bc", b=.03)                      # the tower
    rbox(M, (.3, .3, .74), (.55, .18, .03), "#c8c0ac", b=.01)                       # keyboard
    rbox(M, (-.75, .2, .74), (.3, .22, .03), "#ffffff", b=.005)
    return M

def court_cabinet():
    """A grey steel filing cabinet, four drawers (1 tile)."""
    M = Model()
    rbox(M, (0, 0, .75), (.7, .7, 1.5), "#8a929a", b=.03)
    for k in range(4):
        rbox(M, (0, .36, .25 + k * .35), (.6, .03, .3), "#9aa2aa", b=.01); rbox(M, (0, .39, .3 + k * .35), (.2, .03, .04), "#4a4e52", b=.01)
    return M

def stem_papers():
    """The classified research: a stack of buff folders, the top one stamped CLASSIFIED in red, a red tab, a clip."""
    M = Model()
    for k in range(4): rbox(M, (k * .02 - .03, k * .015, .03 + k * .04), (.55, .7, .035), ["#e8d8a8", "#dcc890", "#e4d4a0", "#d8c488"][k], b=.006)
    rbox(M, (.0, .05, .2), (.36, .1, .006), "#d8303a", b=.002)                       # the stamp
    rbox(M, (.0, -.15, .2), (.4, .04, .006), "#d8303a", b=.002)
    rbox(M, (.29, .25, .17), (.06, .12, .04), "#d8303a", b=.01)
    rbox(M, (-.1, .37, .19), (.12, .04, .05), "#9aa2aa", b=.01)
    return M

def napalm_pc():
    """The chief clerk's computer, taken out of the courthouse: a beige tower with the monitor strapped on top."""
    M = Model()
    rbox(M, (0, 0, .3), (.3, .6, .6), "#d8d0bc", b=.04); rbox(M, (0, .31, .45), (.2, .02, .06), "#3a3a3a", b=.005)
    ell(M, (.08, .31, .2), (.02, .01, .02), "#34c759", glow=True)
    rbox(M, (0, 0, .9), (.6, .52, .55), "#d8d0bc", b=.05); rbox(M, (0, .27, .92), (.46, .02, .38), "#2a6a9a", b=.01, glow=True)
    return M

def sheriff_hat():
    """A sheriff's campaign hat fitted to a head of radius ~1 (front +y): a wide stiff brim, a creased crown with the
    four dents, a dark band and a gold star on the front."""
    M = Model(); FELT, BAND = "#8a6a44", "#3a2a1a"
    lathe(M, (0, 0, .5), [(0, 0), (1.85, 0), (1.85, .06), (0, .06)], FELT, segs=36)
    wlathe(M, (0, 0, .5), [(.98, 0), (.95, .3), (.82, .7), (.5, 1.0), (.05, 1.05)], FELT, segs=28, wob=lambda a, t: 1 - .1 * t * max(0, math.cos(2 * a)) ** 4)
    lathe(M, (0, 0, .55), [(1.0, 0), (.99, .14), (.0, .14)], BAND, segs=28)
    prism2(M, [(math.sin(math.tau * k / 10) * (.18 if k % 2 == 0 else .08), .62 + math.cos(math.tau * k / 10) * (.18 if k % 2 == 0 else .08)) for k in range(10)], 1.0, 1.05, "#e8c050")
    return M

def sheriff_badge():
    """A six-pointed gold star badge, fitted to a chest about 1 wide (front +y), on the left breast."""
    M = Model()
    pts = [(-.24 + math.sin(math.tau * k / 12) * (.12 if k % 2 == 0 else .065), .2 + math.cos(math.tau * k / 12) * (.12 if k % 2 == 0 else .065)) for k in range(12)]
    prism2(M, pts, .38, .42, "#e8c050")
    ell(M, (-.24, .43, .2), (.03, .01, .03), "#fff0b0")
    return M

def court_flight():
    """A marble stair (3 x 7 tiles, rising 1.8 towards -y): white treads with dark nosings on panelled stringers, brass
    handrails on turned balusters."""
    M = Model(); n, H, L = 12, 1.8, 7.0
    for i in range(n):
        y0 = L / 2 - i * L / n; z = (i + 1) * H / n
        rbox(M, (0, y0 - L / n / 2, z - .04), (2.9, L / n + .02, .08), "#f2eee4", b=.015, segs=1)
        rbox(M, (0, y0 - .02, z - .05), (2.86, .05, .06), "#8a7a6a", b=.01, segs=1)
    for x in (-1.48, 1.48):
        bm = bmesh.new(); pts = [(L / 2 + .02, 0), (L / 2 + .02, .2), (-L / 2, H + .2), (-L / 2, 0)]
        a = [bm.verts.new((x - .07, y, z)) for y, z in pts]; b = [bm.verts.new((x + .07, y, z)) for y, z in pts]
        bm.faces.new(a); bm.faces.new(list(reversed(b)))
        for k in range(4):
            j = (k + 1) % 4; bm.faces.new((a[k], b[k], b[j], a[j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); M.add_bm(bm, "#6a3e22", smooth=False)
        for t in [k / 7 for k in range(8)]:
            y = L / 2 - .25 - t * (L - .5); z = .2 + (L / 2 - y) / L * H
            cyl(M, (x, y, z), (x, y, z + .75), .035, "#6a3e22", segs=8)
        tube(M, [(x, L / 2 - .25, .95), (x, -L / 2 + .25, H + .93)], .045, "#c8a050", res=1, segs=10)
    return M

def court_desk_bare():
    """The chief clerk's desk once the computer's gone (and in the close-up, where the camera stands at the screen): papers only."""
    M = Model()
    rbox(M, (0, 0, .7), (1.9, .85, .06), "#8a5a34", b=.02)
    for x in (-.85, .85): rbox(M, (x, 0, .35), (.12, .8, .7), "#6a4426", b=.02)
    rbox(M, (-.75, .2, .74), (.3, .22, .03), "#ffffff", b=.005)
    return M

def court_pc():
    """The computer on that desk, on its own (taken in the cutscene): the monitor, its stand, the tower, the keyboard."""
    M = Model()
    rbox(M, (.3, .05, 1.05), (.62, .5, .55), "#d8d0bc", b=.05)
    rbox(M, (.3, .31, 1.07), (.48, .02, .38), "#2a6a9a", b=.01, glow=True)
    rbox(M, (.3, -.05, .76), (.3, .3, .06), "#d8d0bc", b=.02)
    rbox(M, (-.45, 0, 1.0), (.22, .55, .55), "#d8d0bc", b=.03)
    rbox(M, (.3, .3, .74), (.55, .18, .03), "#c8c0ac", b=.01)
    return M

def police_car():
    """A sheriff's cruiser, abandoned: white with black doors, the light bar on the roof (2 x 4 tiles)."""
    M = town_car("#f2f2ec", 7); Wd = 1.5
    for sx in (-1, 1):
        rbox(M, (sx * (Wd / 2 - .01), -.1, .52), (.05, 1.5, .34), "#16181c", b=.02)
        rbox(M, (sx * (Wd / 2 + .01), -.1, .58), (.02, .7, .1), "#e6b52c", b=.01)        # the gold stripe
    rbox(M, (0, 1.25, .74), (Wd * .9, .9, .06), "#16181c", b=.03)                           # the black hood
    rbox(M, (0, -.15, 1.2), (1.05, .26, .12), "#2a2a2e", b=.04)
    rbox(M, (-.27, -.15, 1.28), (.46, .22, .1), "#e8303a", b=.04, glow=True)
    rbox(M, (.27, -.15, 1.28), (.46, .22, .1), "#2a7aff", b=.04, glow=True)
    return M

def fishing_boat():
    """A salmon troller at its mooring: a white hull with a blue stripe, the wheelhouse aft, the mast and booms, buoys
    and the net drum. About 2.4 x 7 tiles; the keel at z 0 (it sits half under the water)."""
    M = Model(); L, Wb, hd = 7.0, 1.2, 1.5
    bm = bmesh.new(); secs = []
    n = 14
    for k in range(n + 1):
        t = k / n; y = -L / 2 + t * L
        w = Wb * (1 - max(0, t - .55) / .45 * .96) ** .8 if t > .55 else Wb * (.82 + .18 * min(1, t / .25))
        z0 = .05 + max(0, t - .7) * 1.6; top = hd + max(0, t - .7) * 1.1
        half = [(w, top), (w * .995, top - .22), (w * .985, top - .44), (w * .93, .6), (w * .9, .5), (w * .62, z0 + .15)]   # bands: rail, stripe, topsides, waterline, bottom
        sec = [(-x, z) for x, z in half] + [(0, z0)] + [(x, z) for x, z in reversed(half)]
        secs.append([bm.verts.new((x, y, z)) for x, z in sec])
    for a, b in zip(secs, secs[1:]):
        for j in range(len(a) - 1):
            bm.faces.new((a[j], a[j + 1], b[j + 1], b[j]))
        bm.faces.new((a[-1], a[0], b[0], b[-1]))
    bm.faces.new(list(reversed(secs[0])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    def hull(c, nrm):
        if nrm.z > .9 and c.z > hd - .2: return "#b89a6a"                   # the deck boards
        if c.z < .55: return "#2a3a4a"
        top = hd + max(0, (c.y + L / 2) / L - .7) * 1.1
        if top - .45 < c.z < top - .2 and nrm.z < .5: return "#2a6a9a"
        return "#f2f2ea"
    M.add_bm(bm, "#f2f2ea", smooth=False, colorfn=hull)
    rbox(M, (0, -1.3, hd + .75), (1.6, 1.9, 1.5), "#f2f2ea", b=.08)                  # the wheelhouse
    rbox(M, (0, -1.3, hd + 1.55), (1.8, 2.1, .12), "#2a6a9a", b=.04)
    for sx in (-1, 1): rbox(M, (sx * .81, -1.2, hd + 1.0), (.03, 1.3, .5), "#3a5a72", b=.01)
    rbox(M, (0, -.34, hd + 1.0), (1.2, .03, .5), "#3a5a72", b=.01)
    cyl(M, (0, .9, hd), (0, .9, hd + 4.2), .08, "#d8d8d0", 10)                         # the mast and the trolling poles
    for sx in (-1, 1): cyl(M, (0, .9, hd + 3.6), (sx * 2.4, .6, hd + 1.2), .045, "#c8c8c0", 8)
    cyl(M, (-.6, -2.9, hd + .5), (.6, -2.9, hd + .5), .42, "#3a7a4a", 16)               # the net drum
    for sx, y in ((-1, .2), (1, -.2), (-1, 1.6)): ell(M, (sx * 1.05, y, hd + .2), (.22, .22, .22), "#ff7a1a", 10, 8)
    rbox(M, (0, 2.0, hd + .25), (1.0, 1.0, .5), "#c8a060", b=.05)                      # fish boxes
    return M

def pier():
    """A timber fishing pier: planks on creosoted piles, bollards along the edge (3 x 10 tiles, deck at z .5)."""
    M = Model(); W, L = 3.0, 10.0
    r = _rng(41)
    for k in range(int(L / .34)):
        y = -L / 2 + .17 + k * .34; c = r.choice(["#8a6a4a", "#7e6044", "#94744e", "#86664a"])
        rbox(M, (0, y, .48), (W, .3, .08), c, b=.015)
    for sx in (-1, 1):
        rbox(M, (sx * (W / 2 - .1), 0, .36), (.16, L, .18), "#5a4a3a", b=.02)
        for k in range(6):
            y = -L / 2 + .4 + k * (L - .8) / 5
            cyl(M, (sx * (W / 2 - .12), y, -1.6), (sx * (W / 2 - .12), y, .52), .16, "#4a3a2c", 10)
            if k % 2: cyl(M, (sx * (W / 2 - .3), y, .52), (sx * (W / 2 - .3), y, .8), .1, "#2a2a2c", 10)
    return M

def lighthouse():
    """The harbour light on its rocks: white tower with red bands, the gallery, the lamp room, a red cap (3 x 3 tiles, 12 tall)."""
    M = Model()
    for c, s in (((0, 0, .3), (1.8, 1.6, .9)), ((.9, .6, .2), (1.2, 1.0, .7)), ((-.8, .7, .25), (1.0, .9, .6)), ((.5, -.9, .2), (1.1, .8, .6))):
        ell(M, c, s, "#6a6a66", 10, 6)
    lathe(M, (0, 0, .6), [(1.25, 0), (1.1, 3), (.95, 6), (.85, 8.6)], "#f4f2ea", 24)
    for z0 in (2.0, 5.2):
        lathe(M, (0, 0, .6 + z0), [(1.13 - z0 * .045, 0), (1.1 - z0 * .045 - .05, 1.1)], "#c8282a", 24)
    cyl(M, (0, 0, 9.1), (0, 0, 9.3), 1.25, "#2a2a2e", 24)
    for k in range(12):
        a = k / 12 * math.tau; cyl(M, (math.cos(a) * 1.15, math.sin(a) * 1.15, 9.3), (math.cos(a) * 1.15, math.sin(a) * 1.15, 9.8), .03, "#2a2a2e", 6)
    cyl(M, (0, 0, 9.3), (0, 0, 10.5), .72, "#ffe9a0", 16, glow=True)
    lathe(M, (0, 0, 10.5), [(.85, 0), (.7, .45), (.3, .85), (.05, 1.05)], "#c8282a", 20)
    return M

def cannery():
    """The salmon cannery on the waterfront: a long weathered shed, a gabled tin roof, roller doors (8 x 16 tiles)."""
    M = Model(); W, L, H = 8.0, 16.0, 3.6
    def wall(c, n):
        return "#8a3e30" if vnoise(c.x * 2 + c.y, c.z * 3) > .35 else "#9a4a3a"
    rbox(M, (0, 0, H / 2), (W, L, H), "#9a4a3a", b=.05, cuts=6, colorfn=wall)
    for sx in (-1, 1):
        rbox(M, (sx * W / 4, 0, H + .9), (W / 2 + .5, L + .4, .14), "#8a9096", b=.03, rot=(0, sx * -24, 0))
        for k in range(4):
            rbox(M, (sx * (W / 2 + .02), -L / 2 + 2 + k * 4, 1.4), (.06, 2.4, 2.6), "#c8c0a8", b=.02)
            rbox(M, (sx * (W / 2 + .03), -L / 2 + 2 + k * 4, 3.0), (.05, 2.6, .35), "#3a4a5a", b=.01)
    for sy in (-1, 1): rbox(M, (0, sy * (L / 2 + .02), 2.6), (W * .6, .05, .9), "#3a4a5a", b=.01)
    cyl(M, (2.4, -5, H), (2.4, -5, H + 3.5), .35, "#5a5a5e", 12)
    return M

MOSS_BUILD = {"court_house": court_house, "court_wing": court_wing, "court_column": court_column, "court_judge": court_judge, "court_desk": court_desk,
              "court_cabinet": court_cabinet, "stem_papers": stem_papers, "napalm_pc": napalm_pc, "sheriff_hat": sheriff_hat, "sheriff_badge": sheriff_badge,
              "court_flight": court_flight, "court_desk_bare": court_desk_bare, "court_pc": court_pc, "police_car": police_car,
              "fishing_boat": fishing_boat, "pier": pier, "lighthouse": lighthouse, "cannery": cannery}

BUILD = {"fence": fence, "gate_frame": gate_frame, "gate_leaf": gate_leaf, "bed": bed, "table": table, "chair": chair, "deer_trophy": deer_trophy, "radio": radio, "lantern": lantern,
         "campfire": campfire, "log_seat": log_seat, "fireplace": fireplace, "door": door,
         "cabin_outside": cabin_outside, "rug": rug,
         **{"cabin_inside" + ("" if p == "rest" else "_" + p): (lambda p=p: room_part(cabin_inside, p)) for p in ("rest", "walls", "floor")},
         "flowers0": lambda: flowers(0), "flowers1": lambda: flowers(1), "flowers2": lambda: flowers(2), "flowers3": lambda: flowers(3), "tree0": tree_pine, "tree1": tree_round, "tree2": tree_birch,
         "church": church, "mosque": mosque, "gurdwara": gurdwara, "community_centre": community_centre, "hospital_tent": hospital_tent, "cooking_station": cooking_station,
         "rock0": lambda: rock(0), "rock1": lambda: rock(1), "rock2": lambda: rock(2), "fence_post": fence_post,
         "cabin_ruin": cabin_ruin, "fence_broken0": lambda: fence_broken(0), "fence_broken1": lambda: fence_broken(1), "chest": chest, "gold_pile": gold_pile,
         "deer_body": deer_body, "deer_head": deer_head, "deer_leg": deer_leg, "cow_body": cow_body, "cow_head": cow_head, "cow_leg": cow_leg,
         "merchant_pickup": merchant_pickup, "merchant_hauler": lambda: merchant_pickup(True),
         **{k: lambda k=k: salvage_arm(k) for k in ("comet", "cinder", "arc")},
         "sniper_rifle": sniper_rifle, "service_pistol": service_pistol, "compact_smg": compact_smg,
         **{"lab_flesh" + str(i): lambda i=i: lab_flesh(i) for i in range(3)},
         "lab_wall": lab_wall, "lab_wall_clot": lab_wall_clot, "lab_console": lab_console,
         "lab_bench": lab_bench, "lab_tank": lab_tank, "lab_crate": lab_crate, "lab_flight": lab_flight, "cave_flight": cave_flight, "six_shooter": six_shooter, "lab_chair": lab_chair, "lab_desk": lab_desk, "lab_table": lab_table, "lab_shelf": lab_shelf,
         "lab_barricade": lab_barricade, "lab_breach": lab_breach, "lab_beast": lab_beast, "lab_beast_leg": lab_beast_leg,
         "loot_chest": loot_chest, "loot_chest_lid": loot_chest_lid,
         "cave_spire": cave_spire, "cave_pod": cave_pod, "cave_pillar": cave_pillar, "cave_heart": cave_heart, "cave_glyph": cave_glyph,
         "cave_node0": lambda: cave_node("#5ab8ff"), "cave_node1": lambda: cave_node("#34c759"), "cave_node2": lambda: cave_node("#ffb020"),
         "cave_valve": cave_valve, "cave_valve_wheel": cave_valve_wheel, "cave_vent": cave_vent, "cave_gate": cave_gate, "cave_shaft": cave_shaft,
         "revolver": lambda: revolver(False), "revolver_gold": lambda: revolver(True),
         "lab_door": lab_door, "lab_heart": lab_heart, "lab_rifle": lab_rifle,
         "lab_light": lambda: lab_beacon(False), "lab_alarm": lambda: lab_beacon(True), "lab_window": lab_window,
         "town_car0": lambda: town_car("#3a8a9a", 1), "town_car1": lambda: town_car("#c8503a", 2), "town_sandbags": town_sandbags, "town_barrier": town_barrier, "town_tyres": town_tyres,
         **{"town_barricade" + str(v): lambda v=v: town_barricade(v) for v in range(3)}, "town_lamp": town_lamp, "town_bench": town_bench, "town_hydrant": town_hydrant,
         "town_mailbox": town_mailbox, "town_trash": town_trash, "town_welcome": town_welcome, "town_pump": town_pump, "town_canopy": town_canopy, "town_pew": town_pew,
         "town_altar": town_altar, "town_shelf": town_shelf, "town_counter": lambda: town_counter(2), "town_counter3": lambda: town_counter(3), "town_booth": town_booth,
         "town_sofa": town_sofa, "town_bed": town_bed, "town_table": town_table, "town_timber_stack": town_timber_stack,
         **{"town_crate_" + k: lambda k=k: town_crate(k) for k in ("potato", "carrot", "corn", "meat", "cloth")}, "town_bread_rack": town_bread_rack,
         "town_stew_pot": town_stew_pot, "bowling_pin": bowling_pin, "statue_plinth": statue_plinth, "town_steeple": town_steeple,
         "camp_truck": camp_truck, "camp_tent": camp_tent, "camp_booth": camp_booth, "camp_tower": camp_tower, "camp_flood": camp_flood, "camp_drums": camp_drums,
         "camp_crate": camp_crate, "camp_bunk": camp_bunk, "camp_rifle_rack": camp_rifle_rack, "molotov": molotov, "camp_molotov_crate": camp_molotov_crate,
         "camp_crate_steel": camp_crate_steel, "camp_crate_stone": camp_crate_stone, "camp_fence_post": camp_fence_post, "camp_door_locked": camp_door_locked,
         "brick_house_outside": brick_house_outside, **{"brick_house_inside" + ("" if p == "rest" else "_" + p): (lambda p=p: room_part(brick_house_inside, p)) for p in ("rest", "walls", "floor")}, "brick_door": door_brick, "brick_door_in": lambda: door_brick(z0=0),
         "tv": tv, "lamppost": lamppost, "park_bench": park_bench, "planter": planter, "scarecrow": scarecrow, "signpost": signpost,
         "crafting_table": crafting_table, "mining_pit": mining_pit, "farm_plot": farm_plot, **DECOR_BUILD, **FURNITURE_BUILD, **MALL_BUILD, **DEF_BUILD, **BUNKER_BUILD, **ROAD_BUILD, **CW_BUILD, **CASC_BUILD, **MOSS_BUILD}

if __name__ == "__main__":
    import sys
    only = sys.argv[1:] or list(BUILD)
    path = ROOT / "data" / "game" / "meshes.json"
    out = json.loads(path.read_text()) if path.exists() else {}
    if sys.argv[1:] == ["headwear"]: only = list(HEADWEAR)
    elif not sys.argv[1:]: only += list(HEADWEAR)
    for name in only:
        SUBTLE[0] = .045 if name in TEXTURED else .03 if name in HEADWEAR else 0.0
        if name in HEADWEAR:   # several meshes: main / trim / fixed / lens
            for suf, M in HEADWEAR[name]().items():
                out[name + "_" + suf] = M.export(); print("%-14s %6d tris" % (name + "_" + suf, M.tris()))
            continue
        M = BUILD[name]()
        out[name] = M.export()
        print("%-14s %6d tris" % (name, M.tris()))
    path.write_text(json.dumps(out, separators=(",", ":")))
    print("wrote", path, path.stat().st_size // 1024, "KB")
