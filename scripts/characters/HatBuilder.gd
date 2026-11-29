class_name HatBuilder
extends RefCounted
## Hats replace the hair. Every hat surface is offset from the head shape
## (via a thin "bare" shell), so each hat fits every head shape.
## Returns {"main": ArrayMesh, "trim": ArrayMesh} (trim = secondary colour).

const COLS := 28
## thin shell used instead of a hairstyle: hats hug the head itself
const BARE := {"vol": 0.02, "crown": 0.0, "ridge": 0.0}

static func hat_line(def: Dictionary, theta: float) -> float:
	var line: Array = def.get("line", [0.3, 0.45])
	var a := absf(wrapf(theta, -PI, PI)) / PI
	a = a * a * (3.0 - 2.0 * a)
	return lerpf(float(line[0]), float(line[1]), a)


static func surf(head: HeadShape, hair: Dictionary, flip: bool, theta: float, t: float, extra: float) -> Vector3:
	var off := HairBuilder.outer_offset(hair, theta, t, flip) + extra
	return head.point(theta, t) + head.normal(theta, t) * off

static func _ring(head: HeadShape, hair: Dictionary, flip: bool, tfun: Callable, extra: float) -> PackedVector3Array:
	var pts := PackedVector3Array()
	for j in COLS:
		var th := -PI + TAU * j / COLS
		pts.append(surf(head, hair, flip, th, tfun.call(th), extra))
	return pts

static func _dome(head: HeadShape, hair: Dictionary, flip: bool, def: Dictionary, extra: float, lift := 0.0, rows := 6) -> Dictionary:
	var verts := PackedVector3Array()
	for k in range(rows + 1):
		var kf := float(k) / rows
		for j in COLS:
			var th := -PI + TAU * j / COLS
			var t := hat_line(def, th) * kf
			var p := surf(head, hair, flip, th, t, extra)
			p.y += lift * (1.0 - kf * kf)
			verts.append(p)
	return {"verts": verts, "idx": MeshKit.grid_indices(rows + 1, COLS), "center": Vector3(0, 0.2, 0)}

static func _band(head: HeadShape, hair: Dictionary, flip: bool, t0: Callable, t1: Callable, extra: float) -> Dictionary:
	var verts := PackedVector3Array()
	verts.append_array(_ring(head, hair, flip, t0, extra))
	verts.append_array(_ring(head, hair, flip, t1, extra))
	return {"verts": verts, "idx": MeshKit.grid_indices(2, COLS), "center": Vector3(0, 0.3, 0)}

## Flat-ish brim: ring at the hat line extended outward (width per angle).
static func _brim(base: PackedVector3Array, width: Callable, droop: float, thick := 0.03) -> Dictionary:
	var verts := PackedVector3Array()
	var n := base.size()
	for layer in 2:
		for j in n:
			var p := base[j]
			var out := Vector3(p.x, 0.0, p.z).normalized()
			var wv: float = width.call(-PI + TAU * j / n)
			var tip := p + out * wv + Vector3(0, -droop * wv, 0)
			verts.append(p + Vector3(0, -thick * layer, 0))
			verts.append(tip + Vector3(0, -thick * layer, 0))
	var idx := PackedInt32Array()
	for layer in 2:
		var b := layer * n * 2
		for j in n:
			var j2 := (j + 1) % n
			idx.append_array([b + j * 2, b + j2 * 2, b + j * 2 + 1, b + j2 * 2, b + j2 * 2 + 1, b + j * 2 + 1])
	# rim between top and bottom layers
	for j in n:
		var j2 := (j + 1) % n
		idx.append_array([j * 2 + 1, j2 * 2 + 1, n * 2 + j * 2 + 1, j2 * 2 + 1, n * 2 + j2 * 2 + 1, n * 2 + j * 2 + 1])
	var vc := PackedVector3Array()
	for v in verts:
		vc.append(Vector3(0, v.y + 1.0, 0))  # orient top faces up / bottom down
	return {"verts": verts, "idx": idx, "center": Vector3(0, 0, 0)}

static func build(def: Dictionary, head: HeadShape, hair: Dictionary, flip: bool) -> Dictionary:
	var kind: String = def.get("kind", "none")
	if kind == "none":
		return {}
	var main := []
	var trim := []
	var line_fn := func(th: float) -> float: return hat_line(def, th)
	match kind:
		"beanie":
			main.append(_dome(head, hair, flip, def, 0.035, 0.05))
			trim.append(_band(head, hair, flip, func(th): return hat_line(def, th) - 0.07, func(th): return hat_line(def, th) + 0.01, 0.07))
			var top := surf(head, hair, flip, 0.0, 0.0, 0.035) + Vector3(0, 0.05, 0)
			trim.append(HairBuilder._ellipsoid_part(top + Vector3(0, 0.1, 0), Vector3(0.13, 0.12, 0.13), 1.0, 8, 6))
		"cap":
			main.append(_dome(head, hair, flip, def, 0.03, 0.02))
			trim.append(_band(head, hair, flip, func(th): return hat_line(def, th) - 0.03, line_fn, 0.045))
			var base := _ring(head, hair, flip, line_fn, 0.035)
			main.append(_brim(base, func(th: float) -> float:
				var a := absf(th)
				return 0.42 * cos(clampf(a / 1.25, 0.0, 1.0) * PI * 0.5) if a < 1.25 else 0.0, 0.18, 0.025))
			var top2 := surf(head, hair, flip, 0.0, 0.0, 0.03) + Vector3(0, 0.02, 0)
			trim.append(HairBuilder._ellipsoid_part(top2, Vector3(0.05, 0.03, 0.05), 1.0, 6, 3))
		"bowler":
			main.append(_dome(head, hair, flip, def, 0.035, 0.16))
			trim.append(_band(head, hair, flip, func(th): return hat_line(def, th) - 0.05, line_fn, 0.045))
			main.append(_brim(_ring(head, hair, flip, line_fn, 0.035), func(th): return 0.12, -0.25, 0.025))
		"sunhat":
			main.append(_dome(head, hair, flip, def, 0.035, 0.05))
			trim.append(_band(head, hair, flip, func(th): return hat_line(def, th) - 0.06, line_fn, 0.05))
			main.append(_brim(_ring(head, hair, flip, line_fn, 0.035), func(th): return 0.42, 0.22, 0.025))
		"tophat":
			# cylinder sized to the widest point of the hair at the hat line
			var base3 := _ring(head, hair, flip, line_fn, 0.035)
			var ymax := -INF
			var rx := 0.0
			var rz := 0.0
			var cz := 0.0
			for p in base3:
				rx = maxf(rx, absf(p.x))
				cz += p.z
			cz /= base3.size()
			for p in base3:
				rz = maxf(rz, absf(p.z - cz))
			for j in COLS:
				ymax = maxf(ymax, surf(head, hair, flip, -PI + TAU * j / COLS, 0.0, 0.035).y)
			# level base at the front brim height (never low enough to cover the eyes)
			var yb: float = surf(head, hair, flip, 0.0, hat_line(def, 0.0), 0.035).y
			var tall := (ymax - yb) + 0.55
			var prof := [Vector2(0.001, 0.0), Vector2(1.0, 0.0), Vector2(1.0, 0.12), Vector2(1.04, tall), Vector2(0.001, tall)]
			var verts := PackedVector3Array()
			for pp in prof:
				for j in COLS:
					var a := TAU * j / COLS
					verts.append(Vector3(sin(a) * rx * pp.x, yb + pp.y, cz + cos(a) * rz * pp.x))
			main.append({"verts": verts, "idx": MeshKit.grid_indices(prof.size(), COLS), "center": Vector3(0, yb + tall * 0.5, cz)})
			var band := PackedVector3Array()
			for pp in [Vector2(1.01, 0.02), Vector2(1.01, 0.16)]:
				for j in COLS:
					var a := TAU * j / COLS
					band.append(Vector3(sin(a) * rx * pp.x, yb + pp.y, cz + cos(a) * rz * pp.x))
			trim.append({"verts": band, "idx": MeshKit.grid_indices(2, COLS), "center": Vector3(0, yb, cz)})
			var ring := PackedVector3Array()
			for j in COLS:
				var a := TAU * j / COLS
				ring.append(Vector3(sin(a) * rx, yb, cz + cos(a) * rz))
			main.append(_brim(ring, func(th): return 0.16, -0.1, 0.025))
		"crown":
			var verts2 := PackedVector3Array()
			var n2 := 20
			for layer in 2:
				for j in n2:
					var th := -PI + TAU * j / n2
					var p := surf(head, hair, flip, th, 0.14, 0.03 + 0.03 * layer)
					verts2.append(p)
					verts2.append(p + Vector3(0, 0.08 + (0.16 if j % 2 == 0 else 0.0), 0) + Vector3(p.x, 0, p.z).normalized() * 0.03)
			var idx2 := PackedInt32Array()
			for layer in 2:
				var b := layer * n2 * 2
				for j in n2:
					var j2 := (j + 1) % n2
					idx2.append_array([b + j * 2, b + j2 * 2, b + j * 2 + 1, b + j2 * 2, b + j2 * 2 + 1, b + j * 2 + 1])
			main.append({"verts": verts2, "idx": idx2, "center": Vector3(0, -1, 0)})
			for j in range(0, n2, 4):
				var th := -PI + TAU * j / n2
				var p := surf(head, hair, flip, th, 0.14, 0.07)
				trim.append(HairBuilder._ellipsoid_part(p + Vector3(0, 0.05, 0), Vector3(0.035, 0.035, 0.035), 1.0, 6, 4))
		"headband":
			main.append(_band(head, hair, flip, func(th): return 0.24 + 0.02 * cos(th), func(th): return 0.30 + 0.02 * cos(th), 0.03))
		"party":
			var apex_base := surf(head, hair, flip, 0.3, 0.05, 0.02)
			var cone := PackedVector3Array()
			var radii := PackedFloat32Array()
			var dir := Vector3(0.12, 1.0, 0.05).normalized()
			for i in 6:
				var f := float(i) / 5.0
				cone.append(apex_base + dir * (0.7 * f - 0.05))
				radii.append(lerpf(0.26, 0.015, f))
			main.append(MeshKit.tube(cone, radii, 12))
			trim.append(HairBuilder._ellipsoid_part(apex_base + dir * 0.7, Vector3(0.08, 0.08, 0.08), 1.0, 8, 6))
	var out := {}
	out["main"] = MeshKit.parts_to_mesh(main)
	if not trim.is_empty():
		out["trim"] = MeshKit.parts_to_mesh(trim)
	return out
