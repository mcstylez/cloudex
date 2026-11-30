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
class Model:
    def __init__(self):
        self.parts = {}   # glow -> {verts: {key: idx}, p, n, c, i, pal}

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

    def add_bm(self, bm, color, glow=False, smooth=True, colorfn=None):
        for f in bm.faces:
            f.smooth = smooth
        me = bpy.data.meshes.new("t")
        bm.to_mesh(me)
        bm.free()
        self.add_mesh(me, color, glow, colorfn=colorfn)
        bpy.data.meshes.remove(me)

    def add_object(self, ob, color, glow=False, gradient=None, keep=.45):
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
        self.add_mesh(me, color, glow, gradient=gradient)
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

def rbox(M, c, s, col, b=None, rot=(0, 0, 0), segs=2, glow=False):
    """Rounded box: centre c, size s (Blender axes: x, y=depth, z=up)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(s), verts=bm.verts)
    b = min(s) * .3 if b is None else b
    bevel_edges(bm, min(b, min(s) * .49), segs)
    m = Matrix.Translation(Vector(c)) @ Matrix.Rotation(math.radians(rot[2]), 4, 'Z') @ Matrix.Rotation(math.radians(rot[1]), 4, 'Y') @ Matrix.Rotation(math.radians(rot[0]), 4, 'X')
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    M.add_bm(bm, col, glow)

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

def tube(M, pts, r, col, r_end=None, res=3, segs=10):
    """Smooth round tube along points (Blender curve with bevel), optional taper."""
    cu = bpy.data.curves.new("c", 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = r
    cu.bevel_resolution = 2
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

def blobs(M, elems, col, res=.02, thresh=.6, glow=False, gradient=None):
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
    M.add_object(ob, col, glow, gradient)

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

def deer_head():
    M = Model()
    br, lt = "#8a5a32", "#b88454"
    lathe(M, (.5, 0, 0), [(.0001, 0), (1, 0), (1, .05), (.92, .085), (.0001, .085)], WOOD_D, 32) if False else None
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
    M = Model()
    lathe(M, (1, 1, 0), [(.0001, .03), (.35, .028), (.62, .014), (.66, 0), (.0001, 0)], "#4a3a2e", 32)   # ash bed
    lathe(M, (1, 1, .028), [(.0001, .012), (.3, .006), (.34, 0), (.0001, 0)], "#ff6a1a", 28, glow=True)  # glowing embers
    # a ring of pebbles: two rows of small rounded stones
    for row, (rr, sc, nn) in enumerate(((.7, .09, 22), (.6, .06, 18))):
        for i in range(nn):
            a = math.tau * (i + row * .5) / nn
            bm = bmesh.new()
            bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
            for v in bm.verts:
                v.co *= 1 + (R.random() - .5) * .25
            s0 = sc * (.8 + R.random() * .4)
            bmesh.ops.transform(bm, matrix=Matrix.Translation((1 + math.cos(a) * rr, 1 + math.sin(a) * rr, s0 * .5)) @ Matrix.Rotation(R.random() * 6, 4, 'Z') @ Matrix.Diagonal((s0 * 1.2, s0, s0 * .75, 1)), verts=bm.verts)
            M.add_bm(bm, STONE[(i + row) % 4])
    # logs lying low, crossed in a star on the ash
    for k, ang in enumerate((0, 60, 120)):
        r = math.radians(ang)
        dx, dy = math.cos(r) * .42, math.sin(r) * .42
        z = .07 + k * .085
        cyl(M, (1 - dx, 1 - dy, z), (1 + dx, 1 + dy, z), .065, WOOD_D, 14)
        for sg in (-1, 1):
            e = Vector((1 + sg * dx, 1 + sg * dy, z))
            dvec = Vector((dx, dy, 0)).normalized() * sg
            cyl(M, e - dvec * .004, e + dvec * .01, .058, "#d8b07a", 14, bev=.004)
        cyl(M, (1 - dx * .3, 1 - dy * .3, z + .06), (1 + dx * .3, 1 + dy * .3, z + .06), .03, "#2a1a12", 10)   # charred top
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
            rbox(M, (.09 + i * .18, y, h / 2), (.165, .014, h - .04), "#8a5630" if i % 2 else "#7e4c28", .006, segs=2)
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
def log(M, a, b, r, col):
    cyl(M, a, b, r, col, 12, bev=r * .25)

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
    rbox(M, (w / 2, d / 2, .05), (w + .36, d + .36, .12), "#8a8a86", .04)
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
        M.add_bm(bm, "#3a2414", smooth=False)
        bm = bmesh.new()
        vs = [bm.verts.new((0, y + (.03 if y == 0 else -.03), h)), bm.verts.new((w / 2, y + (.03 if y == 0 else -.03), ridge - .15)), bm.verts.new((w, y + (.03 if y == 0 else -.03), h))]
        bm.faces.new(vs)
        M.add_bm(bm, "#3a2414", smooth=False)
    # roof: two thick bevelled planes of overlapping shingle boards, a ridge cap
    run = w / 2 + .38
    slope = run / math.cos(math.radians(ang))
    for sg in (-1, 1):
        cx = w / 2 + sg * (run / 2 - .17)
        cz = ridge - math.tan(math.radians(ang)) * (run / 2 - .17) - .1
        rbox(M, (cx, d / 2, cz), (slope, d + .5, .1), "#4a3122", .03, rot=(0, sg * ang, 0))
        for k in range(6):
            u = (k + .5) / 6 - .5
            dx, dz = math.cos(math.radians(ang)) * slope * u, -math.sin(math.radians(ang)) * slope * u
            rbox(M, (cx + sg * dx, d / 2, cz + dz + .06), (slope / 6 * 1.12, d + .52, .035), "#6a4632" if k % 2 else "#5e3e2c", .012, rot=(0, sg * ang + sg * 3, 0), segs=2)
    rbox(M, (w / 2, d / 2, ridge - .06), (.24, d + .56, .14), "#4a3122", .05)
    # stone chimney rising from inside the walls through the roof
    cx, cy = w - .6, 1.1
    z = h - .1
    i = 0
    # a solid core so no roof boards show between the stones, and stones that overlap a little
    rbox(M, (cx, cy, (h - .1 + ridge + .62) / 2), (.42, .42, ridge + .72 - h), "#6e6a64", .01, segs=1)
    while z < ridge + .62:
        rbox(M, (cx + (.015 if i % 2 else -.015), cy, z + .085), (.46, .46, .19), STONE[i % 3], .035)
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
def cabin_inside():
    M = Model()
    w, d, h, r = IN_W, IN_D, 2.2, .12
    for i in range(int(w / .5)):
        rbox(M, (.25 + i * .5, d / 2, -.03), (.49, d, .06), "#b07a48" if i % 2 else "#a06a3c", .012, segs=2)
    log_courses(M, (-.1, -.05), (w + .1, -.05), h, r)
    log_courses(M, (-.05, -.1), (-.05, d + .1), h, r)
    log_courses(M, (w + .05, -.1), (w + .05, d + .1), h, r)
    log_courses(M, (-.1, d + .05), (2.05, d + .05), .5, r)
    log_courses(M, (2.95, d + .05), (w + .1, d + .05), .5, r)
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
        rbox(M, (w / 2, y, .002), (w, .02, .004), "#7a5030", 0, segs=1)
    return M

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
    for z in (.45, 1.6):
        rbox(M, (.75, .14, z), (1.5, .06, .14), "#5e3a1c", .02)
    rbox(M, (.75, .15, 1.02), (.1, .05, 1.3), "#5e3a1c", .015, rot=(0, 48, 0))
    return M

BUILD = {"fence": fence, "gate_frame": gate_frame, "gate_leaf": gate_leaf, "bed": bed, "table": table, "chair": chair, "deer_head": deer_head, "radio": radio, "lantern": lantern,
         "campfire": campfire, "log_seat": log_seat, "fireplace": fireplace, "door": door,
         "cabin_outside": cabin_outside, "cabin_inside": cabin_inside, "rug": rug,
         "flowers0": lambda: flowers(0), "flowers1": lambda: flowers(1), "flowers2": lambda: flowers(2), "flowers3": lambda: flowers(3), "tree0": tree_pine, "tree1": tree_round, "tree2": tree_birch}

if __name__ == "__main__":
    import sys
    only = sys.argv[1:] or list(BUILD)
    path = ROOT / "data" / "game" / "meshes.json"
    out = json.loads(path.read_text()) if path.exists() else {}
    for name in only:
        M = BUILD[name]()
        out[name] = M.export()
        print("%-14s %6d tris" % (name, M.tris()))
    path.write_text(json.dumps(out, separators=(",", ":")))
    print("wrote", path, path.stat().st_size // 1024, "KB")
