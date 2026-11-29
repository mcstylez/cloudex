class_name HairBuilder
extends RefCounted
## Builds chunky low-poly hair as real 3D geometry wrapped around a HeadShape.
## The main piece is a thick shell offset from the scalp whose lower edge is a
## zig-zag of angular clumps (the classic handheld-era look). Extras such as
## ponytails, buns, spikes and curls are low-poly primitives placed on the shell.

const COLS := 32
## clump profile: alternate short/long columns -> big triangular points (low poly)
const CLUMP := [0.0, 0.55, 1.0, 0.55]
const ROWS := 5

static var _cache := {}

## Outer extent of a hairstyle above the scalp at (theta, t): used to fit hats.
static func outer_offset(d: Dictionary, theta: float, t: float, flip := false) -> float:
	var vol := float(d.get("vol", 0.1))
	var crown := float(d.get("crown", 0.05))
	var bulge := float(d.get("side_bulge", 0.0))
	var off := vol + crown * (1.0 - smoothstep(0.0, 0.42, t))
	off += bulge * smoothstep(0.25, 0.7, t) * pow(absf(sin(theta)), 0.5)
	off *= 1.0 + float(d.get("ridge", 0.2)) * 0.28
	off += float(d.get("mess", 0.0)) * 0.5 + absf(float(d.get("curl", 0.0)))
	for ex in d.get("extras", []):
		if ex.get("type", "") == "curls" and t <= float(ex.get("t_max", 0.55)) + 0.05:
			off = maxf(off, vol + float(ex.get("lift", 0.05)) + float(ex.get("r", 0.17)) * 1.1)
	if int(d.get("bald", 0)) == 1 and t < 0.4:
		off = 0.0
	return off

## tuck_t >= 0: extras anchored above this line (spikes, buns, top curls) are
## left out because a hat covers them.
static func build(style_id: String, head: HeadShape, flip: bool, tuck_t := -1.0) -> ArrayMesh:
	var key := "%s|%s|%s|%.2f" % [style_id, head.def.get("id", ""), flip, tuck_t]
	if _cache.has(key):
		return _cache[key]
	var d := FeatureDB.get_def("hairstyles", style_id)
	var parts := []
	parts.append(_shell(d, head, flip))
	for ex in d.get("extras", []):
		if tuck_t >= 0.0:
			var typ: String = ex.get("type", "")
			if typ in ["spikes", "mohawk"]:
				continue
			if typ == "bun" and float(ex.get("t", 0.2)) < tuck_t:
				continue
			if typ == "curls":
				continue  # covered by the hat (the hat is sized to them)
		parts.append_array(_extra(ex, d, head, flip))
	var mesh := MeshKit.parts_to_mesh(parts)
	_cache[key] = mesh
	return mesh

static func _interp_line(line: Array, a: float) -> float:
	# a in [0, PI]; samples at 0, 45, 90, 135, 180 degrees
	var f := clampf(a / (PI / 4.0), 0.0, 3.9999)
	var i := int(f)
	var t := f - i
	t = t * t * (3.0 - 2.0 * t)
	return lerpf(float(line[i]), float(line[i + 1]), t)

static func _hash(i: int, j: int) -> float:
	return PixelCanvas.hash_f(i * 7 + 3, j * 13 + 5) - 0.5

static func hair_point(head: HeadShape, theta: float, t: float, off: float, hang_t: float) -> Vector3:
	if t <= hang_t:
		return head.point(theta, t) + head.normal(theta, t) * off
	var base := head.point(theta, hang_t)
	var n := head.normal(theta, hang_t)
	var nh := Vector3(n.x, 0.0, n.z).normalized()
	var drop := (t - hang_t) * PI * head.H * 0.95
	# slight outward flare as long hair falls
	return base + nh * (off + drop * 0.06) + Vector3(0, -drop, 0)

static func _shell(d: Dictionary, head: HeadShape, flip: bool) -> Dictionary:
	var line: Array = d.get("line", [0.3, 0.42, 0.52, 0.62, 0.66])
	var vol := float(d.get("vol", 0.1))
	var crown := float(d.get("crown", 0.05))
	var zig := float(d.get("zig", 0.04))
	var ridge := float(d.get("ridge", 0.2))
	var part := float(d.get("part", 0.0))
	var sweep := float(d.get("sweep", 0.0))
	var mess := float(d.get("mess", 0.0))
	var curl := float(d.get("curl", 0.0))
	var bulge := float(d.get("side_bulge", 0.0))
	var bald := int(d.get("bald", 0)) == 1
	var hang := head.hang_t()
	var fs := -1.0 if flip else 1.0
	var verts := PackedVector3Array()
	var cols := PackedColorArray()
	var nrows := ROWS + 5
	for j in COLS:
		var theta := -PI + TAU * float(j) / COLS
		var a := absf(theta)
		var side := signf(theta) * fs
		var tl := _interp_line(line, a)
		# side part: one side of the fringe sits higher than the other
		var front_w := 1.0 - smoothstep(0.0, PI * 0.55, a)
		tl += part * side * front_w
		# clump tips: alternate long/short columns -> angular zig-zag edge
		var zf := 1.0 if a < PI / 3.0 else 0.7
		var cp: float = CLUMP[j % CLUMP.size()]
		tl += zig * zf * (cp - 0.3)
		tl += mess * _hash(j, 99) * 1.5
		var t0 := 0.0
		if bald:
			t0 = 0.40
			tl = lerpf(t0, tl, smoothstep(1.0, 1.5, a))
		tl = maxf(tl, t0 + 0.001)
		var col_ridge := (cp - 0.45) * 0.5 * ridge
		var t_end := tl
		var last_off := 0.0
		var last_theta := theta
		for k in range(ROWS + 1):
			var kf := float(k) / ROWS
			var t := lerpf(t0, tl, kf)
			var th := theta + sweep * fs * pow(kf, 1.5) * front_w
			var off := vol
			off += crown * (1.0 - smoothstep(0.0, 0.42, t))
			off += bulge * smoothstep(0.25, 0.7, t) * pow(absf(sin(th)), 0.5)
			off *= 1.0 + col_ridge * kf
			off += mess * _hash(j, k) * 0.8
			off += curl * sin(th * 12.0) * sin(t * 28.0)
			if k == ROWS:
				off *= 0.72
			off = maxf(off, 0.012)
			verts.append(hair_point(head, th, t, off, hang))
			var shade := lerpf(1.0, 0.95, kf)
			cols.append(Color(shade, shade, shade))
			last_off = off
			last_theta = th
		# wall: from the tip back to the scalp so the edge has visible thickness.
		# The tip is duplicated so the wall gets a hard edge (separate normals).
		verts.append(verts[verts.size() - 1])
		cols.append(Color(0.7, 0.7, 0.7))
		var inner_end: Vector3
		var inner_up: Vector3
		if t_end <= hang:
			inner_end = head.point(last_theta, minf(t_end + 0.015, 0.99)) + head.normal(last_theta, t_end) * 0.006
			inner_up = head.point(last_theta, maxf(t_end - 0.06, t0)) + head.normal(last_theta, t_end) * 0.004
		else:
			inner_end = hair_point(head, last_theta, t_end, 0.012, hang)
			inner_up = hair_point(head, last_theta, hang, 0.006, hang)
		verts.append(inner_end)
		cols.append(Color(0.55, 0.55, 0.55))
		verts.append(inner_up)
		cols.append(Color(0.5, 0.5, 0.5))
		verts.append(head.point(last_theta, maxf(t0, minf(t_end, hang) - 0.12)) * 0.999)
		cols.append(Color(0.5, 0.5, 0.5))
	# indices: columns are stored contiguously (nrows each), wrap around
	var idx := PackedInt32Array()
	for j in COLS:
		var j2 := (j + 1) % COLS
		for r in range(nrows - 1):
			var a0 := j * nrows + r
			var b0 := j2 * nrows + r
			var a1 := a0 + 1
			var b1 := b0 + 1
			idx.append_array([a0, b0, a1, b0, b1, a1])
	# per-vertex orientation centres: outer rows point away from head centre,
	# wall rows away from the scalp underneath
	var vc := PackedVector3Array()
	for j in COLS:
		for r in nrows:
			vc.append(Vector3(0, 0.1, 0) if r <= ROWS else Vector3(0, 0.35, 0))
	return {"verts": verts, "idx": idx, "colors": cols, "vcenters": vc}

static func _anchor(head: HeadShape, d: Dictionary, theta: float, t: float, lift := 0.0) -> Array:
	var vol := float(d.get("vol", 0.1))
	var n := head.normal(theta, t)
	return [head.point(theta, t) + n * (vol + lift), n]

static func _shade_cols(n: int, top := 1.0, bot := 0.85) -> PackedColorArray:
	var c := PackedColorArray()
	for i in n:
		var s := lerpf(top, bot, float(i) / maxf(1.0, n - 1.0))
		c.append(Color(s, s, s))
	return c

static func _extra(ex: Dictionary, d: Dictionary, head: HeadShape, flip: bool) -> Array:
	var out := []
	var fs := -1.0 if flip else 1.0
	var typ: String = ex.get("type", "")
	match typ:
		"ponytail":
			var an := _anchor(head, d, PI, float(ex.get("t", 0.42)))
			var base: Vector3 = an[0]
			var length := float(ex.get("len", 1.3))
			var r := float(ex.get("r", 0.2))
			var path := PackedVector3Array()
			var radii := PackedFloat32Array()
			var prof := [0.8, 1.15, 1.1, 0.95, 0.75, 0.5, 0.22]
			for i in prof.size():
				var s := float(i) / (prof.size() - 1)
				path.append(base + Vector3(0.03 * sin(s * 3.0), -length * pow(s, 1.25), -0.32 * sin(s * PI * 0.6) - 0.05))
				radii.append(r * prof[i])
			out.append(_tube_part(path, radii, 7))
			# hair tie bulge at the root
			out.append(_ellipsoid_part(base + Vector3(0, 0, -0.04), Vector3(r * 0.9, r * 0.75, r * 0.7), 0.8))
		"pigtails":
			for sgn in [-1.0, 1.0]:
				var th: float = sgn * 1.85
				var an2 := _anchor(head, d, th, float(ex.get("t", 0.36)))
				var base2: Vector3 = an2[0]
				var n2: Vector3 = an2[1]
				var length2 := float(ex.get("len", 1.0))
				var r2 := float(ex.get("r", 0.16))
				var path2 := PackedVector3Array()
				var radii2 := PackedFloat32Array()
				var prof2 := [0.9, 1.15, 1.05, 0.85, 0.6, 0.25]
				var outward := Vector3(n2.x, 0, n2.z).normalized()
				for i in prof2.size():
					var s := float(i) / (prof2.size() - 1)
					path2.append(base2 + outward * (0.28 * sin(s * PI * 0.5)) + Vector3(0, -length2 * pow(s, 1.3), 0))
					radii2.append(r2 * prof2[i])
				out.append(_tube_part(path2, radii2, 6))
				out.append(_ellipsoid_part(base2, Vector3(r2, r2 * 0.85, r2), 0.8))
		"bun":
			var th3 := float(ex.get("theta", PI)) * fs
			var r3 := float(ex.get("r", 0.28))
			var an3 := _anchor(head, d, th3, float(ex.get("t", 0.18)), r3 * 0.45)
			out.append(_ellipsoid_part(an3[0], Vector3(r3, r3 * 0.92, r3), 1.0, 9, 6))
		"spikes", "mohawk":
			var count := int(ex.get("count", 9))
			var length3 := float(ex.get("len", 0.4))
			var r4 := float(ex.get("r", 0.16))
			for i in count:
				var th4: float
				var t4: float
				if typ == "mohawk":
					var s := float(i) / maxf(1.0, count - 1.0)
					var arc := lerpf(-0.30, 0.45, s)  # front (neg) to back
					th4 = 0.0 if arc < 0.0 else PI
					t4 = absf(arc)
				else:
					# rings of spikes around the crown
					var ring := 0 if i < 4 else (1 if i < 11 else 2)
					var in_ring := i if ring == 0 else (i - 4 if ring == 1 else i - 11)
					var n_ring := 4 if ring == 0 else (7 if ring == 1 else 9)
					th4 = TAU * (float(in_ring) + 0.5 * ring) / n_ring + 0.3 * fs
					t4 = [0.08, 0.24, 0.38][ring]
					if absf(wrapf(th4, -PI, PI)) < 0.6 and ring == 2:
						t4 = 0.30
				var an4 := _anchor(head, d, th4, t4, -0.02)
				var p: Vector3 = an4[0]
				var nn: Vector3 = an4[1]
				var dir := (nn + Vector3(0, 0.55, 0) + Vector3(0, 0, -0.25)).normalized()
				if typ == "mohawk":
					dir = (nn + Vector3(0, 0.3, -0.2)).normalized()
				var path4 := PackedVector3Array([p - dir * 0.05, p + dir * length3 * 0.45, p + dir * length3])
				var radii4 := PackedFloat32Array([r4, r4 * 0.6, 0.012])
				out.append(_tube_part(path4, radii4, 4 if typ == "spikes" else 3, 0.4))
		"curls":
			var count2 := int(ex.get("count", 30))
			var r5 := float(ex.get("r", 0.17))
			var tmax := float(ex.get("t_max", 0.55))
			var lift := float(ex.get("lift", 0.05))
			var golden := PI * (3.0 - sqrt(5.0))
			var placed := 0
			var i2 := 0
			while placed < count2 and i2 < count2 * 4:
				var s2 := (i2 + 0.5) / float(count2 * 1.6)
				var t5 := tmax * sqrt(s2)
				var th5 := wrapf(i2 * golden, -PI, PI)
				i2 += 1
				if t5 > tmax:
					break
				if absf(th5) < 1.0 and t5 > 0.27:
					continue
				var an5 := _anchor(head, d, th5, t5, lift)
				var rr := r5 * (0.85 + 0.3 * (PixelCanvas.hash_f(i2, 3)))
				out.append(_ellipsoid_part(an5[0], Vector3(rr, rr * 0.9, rr), 1.0 - 0.15 * PixelCanvas.hash_f(i2, 9), 6, 4))
				placed += 1
	return out

static func _tube_part(path: PackedVector3Array, radii: PackedFloat32Array, sides: int, twist := 0.0) -> Dictionary:
	var t := MeshKit.tube(path, radii, sides, _shade_cols(path.size(), 0.98, 0.82), twist)
	return t

static func _ellipsoid_part(c: Vector3, r: Vector3, shade := 1.0, seg := 7, rings := 5) -> Dictionary:
	var verts := PackedVector3Array()
	var cols := PackedColorArray()
	for i in range(rings + 1):
		var phi := PI * float(i) / rings
		for s in seg:
			var a := TAU * float(s) / seg + (0.3 if i % 2 == 1 else 0.0)
			verts.append(c + Vector3(sin(phi) * sin(a) * r.x, cos(phi) * r.y, sin(phi) * cos(a) * r.z))
			var sh := shade * lerpf(1.0, 0.82, float(i) / rings)
			cols.append(Color(sh, sh, sh))
	return {"verts": verts, "idx": MeshKit.grid_indices(rings + 1, seg), "colors": cols, "center": c}
