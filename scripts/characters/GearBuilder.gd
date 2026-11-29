class_name GearBuilder
extends RefCounted
## Backpacks, weapons and pets, modelled from rounded primitives with per-part
## vertex colours (one mesh per item, one matte material).
## Coordinates: backpacks in Chest space (back = -Z), weapons in HandR space
## (pointing +Z), pets standing on the ground facing +Z.

static var _cache := {}

# ------------------------------------------------------------------ parts
static func _cols(n: int, c: Color) -> PackedColorArray:
	var out := PackedColorArray()
	out.resize(n)
	out.fill(c)
	return out

static func ell(c: Vector3, r: Vector3, col: Color, seg := 10, rings := 7) -> Dictionary:
	var p := HairBuilder._ellipsoid_part(c, r, 1.0, seg, rings)
	p["colors"] = _cols(p["verts"].size(), col)
	return p

## Rounded box (superellipsoid): sharp 0.3 = boxy, 1.0 = round.
static func rbox(c: Vector3, size: Vector3, col: Color, sharp := 0.35, seg := 12, rings := 8) -> Dictionary:
	var verts := PackedVector3Array()
	var h := size * 0.5
	var se := func(v: float, e: float) -> float: return signf(v) * pow(absf(v), e)
	for i in range(rings + 1):
		var phi := PI * float(i) / rings
		for s in seg:
			var a := TAU * float(s) / seg
			verts.append(c + Vector3(se.call(sin(phi), sharp) * se.call(sin(a), sharp) * h.x, se.call(cos(phi), sharp) * h.y, se.call(sin(phi), sharp) * se.call(cos(a), sharp) * h.z))
	return {"verts": verts, "idx": MeshKit.grid_indices(rings + 1, seg), "colors": _cols(verts.size(), col), "center": c}

static func tube(path: PackedVector3Array, radii: PackedFloat32Array, col: Color, sides := 8, twist := 0.0) -> Dictionary:
	var t := MeshKit.tube(path, radii, sides, PackedColorArray(), twist)
	t["colors"] = _cols(t["verts"].size(), col)
	return t

static func cone(base: Vector3, tip: Vector3, r: float, col: Color, sides := 8) -> Dictionary:
	return tube(PackedVector3Array([base, base.lerp(tip, 0.5), tip]), PackedFloat32Array([r, r * 0.55, 0.004]), col, sides)

## Flat star prism (for the wand).
static func star(c: Vector3, ro: float, ri: float, depth: float, col: Color) -> Dictionary:
	var verts := PackedVector3Array()
	var idx := PackedInt32Array()
	for layer in 2:
		var z := c.z + (depth * 0.5 if layer == 0 else -depth * 0.5)
		verts.append(Vector3(c.x, c.y, z))
		for i in 10:
			var a := -PI / 2 + PI * i / 5.0
			var r := ro if i % 2 == 0 else ri
			verts.append(Vector3(c.x + cos(a) * r, c.y - sin(a) * r, z))
	for layer in 2:
		var b := layer * 11
		for i in 10:
			idx.append_array([b, b + 1 + i, b + 1 + (i + 1) % 10])
	for i in 10:
		var a0 := 1 + i
		var a1 := 1 + (i + 1) % 10
		idx.append_array([a0, a1, a0 + 11, a1, a1 + 11, a0 + 11])
	return {"verts": verts, "idx": idx, "colors": _cols(verts.size(), col), "center": c}

static func _eye(c: Vector3, r: float) -> Array:
	return [ell(c, Vector3(r, r * 1.15, r * 0.6), Color("1a1410"), 8, 6), ell(c + Vector3(-r * 0.3, r * 0.4, r * 0.45), Vector3(r * 0.35, r * 0.35, r * 0.2), Color.WHITE, 6, 4)]

static func _mesh(parts: Array) -> ArrayMesh:
	return MeshKit.parts_to_mesh(parts)

# ------------------------------------------------------------------ backpacks
## Returns {"main": mesh, optional "flame": mesh, "wing_l"/"wing_r": mesh}
static func backpack(def: Dictionary, col: Color, col2: Color) -> Dictionary:
	var key := "pack|%s|%s|%s" % [def.get("id", ""), col.to_html(), col2.to_html()]
	if _cache.has(key):
		return _cache[key]
	var p := []
	var out := {}
	var strap := col.darkened(0.35)
	var straps := func(top_y: float, zb: float) -> void:
		for sx in [-0.15, 0.15]:
			p.append(tube(PackedVector3Array([Vector3(sx, top_y, zb + 0.06), Vector3(sx, 0.36, -0.12), Vector3(sx * 1.05, 0.33, 0.12), Vector3(sx * 1.05, 0.1, 0.2), Vector3(sx, -0.14, 0.19)]), PackedFloat32Array([0.03, 0.03, 0.03, 0.03, 0.03]), strap, 6))
	match def.get("kind", "none"):
		"school":
			p.append(rbox(Vector3(0, 0.02, -0.34), Vector3(0.46, 0.52, 0.2), col))
			p.append(rbox(Vector3(0, 0.17, -0.355), Vector3(0.48, 0.24, 0.22), col2, 0.45))
			p.append(rbox(Vector3(0, -0.1, -0.45), Vector3(0.3, 0.18, 0.06), col2, 0.5))
			p.append(ell(Vector3(0, 0.12, -0.47), Vector3(0.035, 0.035, 0.02), Color("e6b52c")))
			straps.call(0.24, -0.3)
		"hiking":
			p.append(rbox(Vector3(0, 0.08, -0.36), Vector3(0.44, 0.7, 0.26), col))
			p.append(tube(PackedVector3Array([Vector3(-0.26, 0.5, -0.36), Vector3(0, 0.5, -0.36), Vector3(0.26, 0.5, -0.36)]), PackedFloat32Array([0.09, 0.09, 0.09]), col2, 10))
			p.append(rbox(Vector3(0, -0.06, -0.5), Vector3(0.32, 0.24, 0.08), col.darkened(0.15), 0.5))
			p.append(tube(PackedVector3Array([Vector3(-0.24, -0.22, -0.3), Vector3(0, -0.24, -0.25), Vector3(0.24, -0.22, -0.3)]), PackedFloat32Array([0.025, 0.025, 0.025]), strap, 6))
			straps.call(0.38, -0.3)
		"jet":
			for sx in [-0.13, 0.13]:
				p.append(tube(PackedVector3Array([Vector3(sx, 0.3, -0.36), Vector3(sx, 0.0, -0.36), Vector3(sx, -0.26, -0.36)]), PackedFloat32Array([0.11, 0.11, 0.11]), Color("b8c0c8"), 10))
				p.append(cone(Vector3(sx, 0.33, -0.36), Vector3(sx, 0.48, -0.36), 0.11, col2, 10))
				p.append(cone(Vector3(sx, -0.24, -0.36), Vector3(sx, -0.36, -0.36), 0.08, Color("5a5a62"), 10))
			p.append(rbox(Vector3(0, 0.05, -0.3), Vector3(0.18, 0.4, 0.1), col, 0.4))
			straps.call(0.2, -0.3)
			var fl := []
			for sx in [-0.13, 0.13]:
				fl.append(cone(Vector3(sx, -0.34, -0.36), Vector3(sx, -0.62, -0.36), 0.07, Color("f28a1c"), 8))
				fl.append(cone(Vector3(sx, -0.34, -0.36), Vector3(sx, -0.5, -0.36), 0.04, Color("f2d02c"), 8))
			out["flame"] = _mesh(fl)
		"teddy":
			var fur := col
			var light := col.lightened(0.45)
			p.append(ell(Vector3(0, -0.02, -0.36), Vector3(0.2, 0.24, 0.15), fur))
			p.append(ell(Vector3(0, -0.04, -0.49), Vector3(0.12, 0.14, 0.04), light))
			p.append(ell(Vector3(0, 0.3, -0.38), Vector3(0.17, 0.16, 0.15), fur))
			for sx in [-0.13, 0.13]:
				p.append(ell(Vector3(sx, 0.44, -0.38), Vector3(0.06, 0.06, 0.04), fur))
				p.append(ell(Vector3(sx * 1.6, 0.0, -0.4), Vector3(0.06, 0.1, 0.06), fur))
			p.append(ell(Vector3(0, 0.26, -0.52), Vector3(0.07, 0.055, 0.05), light))
			p.append(ell(Vector3(0, 0.28, -0.565), Vector3(0.025, 0.02, 0.015), Color("2a1a10")))
			p.append_array(_eye(Vector3(-0.06, 0.34, -0.52), 0.022))
			p.append_array(_eye(Vector3(0.06, 0.34, -0.52), 0.022))
			straps.call(0.1, -0.28)
		"wings":
			for sgn in [-1.0, 1.0]:
				var w := [ell(Vector3(sgn * 0.26, 0.12, -0.02), Vector3(0.26, 0.2, 0.015), Color(col, 1.0).lightened(0.4)),
					ell(Vector3(sgn * 0.2, -0.12, -0.02), Vector3(0.17, 0.13, 0.015), Color(col, 1.0).lightened(0.25))]
				out["wing_r" if sgn < 0.0 else "wing_l"] = _mesh(w)
			p.append(ell(Vector3(0, 0.05, -0.27), Vector3(0.05, 0.06, 0.04), col.darkened(0.2)))
	out["main"] = _mesh(p)
	_cache[key] = out
	return out

# ------------------------------------------------------------------ weapons
## Returns {"main": mesh, "muzzle": Vector3 (HandR space)}
static func weapon(def: Dictionary, col: Color, col2: Color) -> Dictionary:
	var key := "weap|%s|%s|%s" % [def.get("id", ""), col.to_html(), col2.to_html()]
	if _cache.has(key):
		return _cache[key]
	var p := []
	var muzzle := Vector3(0, 0, 0.5)
	var metal := Color("c8d0d8")
	match def.get("kind", "none"):
		"sword":
			p.append(tube(PackedVector3Array([Vector3(0, 0, -0.1), Vector3(0, 0, 0.06)]), PackedFloat32Array([0.035, 0.035]), Color("6a3a1a"), 8))
			p.append(ell(Vector3(0, 0, -0.12), Vector3(0.045, 0.045, 0.045), Color("e6b52c")))
			p.append(rbox(Vector3(0, 0, 0.08), Vector3(0.26, 0.05, 0.05), Color("e6b52c"), 0.5))
			p.append(tube(PackedVector3Array([Vector3(0, 0, 0.1), Vector3(0, 0, 0.5), Vector3(0, 0, 0.78)]), PackedFloat32Array([0.055, 0.045, 0.006]), metal, 4, 0.0))
			muzzle = Vector3(0, 0, 0.7)
		"blaster":
			p.append(rbox(Vector3(0, 0.07, 0.12), Vector3(0.12, 0.17, 0.34), col, 0.4))
			p.append(rbox(Vector3(0, -0.05, -0.0), Vector3(0.09, 0.2, 0.09), col.darkened(0.2), 0.5))
			p.append(tube(PackedVector3Array([Vector3(0, 0.08, 0.28), Vector3(0, 0.08, 0.44)]), PackedFloat32Array([0.045, 0.045]), col2, 10))
			p.append(ell(Vector3(0, 0.08, 0.45), Vector3(0.05, 0.05, 0.02), Color("9af0ff")))
			p.append(rbox(Vector3(0, 0.18, 0.08), Vector3(0.03, 0.08, 0.14), col2, 0.5))
			for sx in [-0.07, 0.07]:
				p.append(ell(Vector3(sx, 0.07, 0.16), Vector3(0.02, 0.06, 0.06), col2))
			muzzle = Vector3(0, 0.08, 0.48)
		"water":
			p.append(rbox(Vector3(0, 0.06, 0.12), Vector3(0.11, 0.14, 0.3), col2, 0.4))
			p.append(rbox(Vector3(0, -0.06, -0.0), Vector3(0.08, 0.2, 0.08), col2.darkened(0.2), 0.5))
			p.append(ell(Vector3(0, 0.19, 0.1), Vector3(0.08, 0.08, 0.1), Color("7ac8f0")))
			p.append(tube(PackedVector3Array([Vector3(0, 0.07, 0.26), Vector3(0, 0.07, 0.36)]), PackedFloat32Array([0.025, 0.02]), col, 8))
			muzzle = Vector3(0, 0.07, 0.38)
		"wand":
			p.append(tube(PackedVector3Array([Vector3(0, 0, -0.06), Vector3(0, 0, 0.42)]), PackedFloat32Array([0.025, 0.018]), Color("3a2a4a"), 8))
			p.append(tube(PackedVector3Array([Vector3(0, 0, -0.06), Vector3(0, 0, 0.06)]), PackedFloat32Array([0.03, 0.03]), Color("e6b52c"), 8))
			var st := star(Vector3(0, 0, 0.5), 0.1, 0.045, 0.03, Color("f2d02c"))
			# star faces forward: rotate prism so its flat side faces +Z (already in XY plane)
			p.append(st)
			muzzle = Vector3(0, 0, 0.52)
		"pan":
			p.append(tube(PackedVector3Array([Vector3(0, 0, -0.08), Vector3(0, 0, 0.24)]), PackedFloat32Array([0.03, 0.03]), Color("2a2a2a"), 8))
			var verts := PackedVector3Array()
			var prof := [Vector2(0.001, -0.02), Vector2(0.18, -0.02), Vector2(0.22, 0.04), Vector2(0.2, 0.045), Vector2(0.17, 0.0), Vector2(0.001, 0.0)]
			for pp in prof:
				for s in 14:
					var a := TAU * s / 14.0
					verts.append(Vector3(sin(a) * pp.x, pp.y, 0.45 + cos(a) * pp.x))
			p.append({"verts": verts, "idx": MeshKit.grid_indices(prof.size(), 14), "colors": _cols(verts.size(), Color("4a4a50")), "center": Vector3(0, 0.0, 0.45)})
			muzzle = Vector3(0, 0, 0.45)
	var out := {"main": _mesh(p), "muzzle": muzzle}
	_cache[key] = out
	return out

# ------------------------------------------------------------------ pets
## Returns {"body": mesh, "tail": mesh, "tail_pos": Vector3}
static func pet(def: Dictionary, col: Color) -> Dictionary:
	var key := "pet|%s|%s" % [def.get("id", ""), col.to_html()]
	if _cache.has(key):
		return _cache[key]
	var p := []
	var t := []
	var light := col.lightened(0.5)
	var pink := Color("f0a0b0")
	var tail_pos := Vector3(0, 0.25, -0.26)
	var legs := func(y: float, sx: float, zf: float, zb: float, r: float, c: Color) -> void:
		for x in [-sx, sx]:
			for z in [zf, zb]:
				p.append(ell(Vector3(x, y, z), Vector3(r, r * 1.1, r), c, 8, 5))
	match def.get("kind", "none"):
		"cat":
			p.append(ell(Vector3(0, 0.22, -0.02), Vector3(0.17, 0.15, 0.26), col))
			p.append(ell(Vector3(0, 0.2, 0.06), Vector3(0.12, 0.1, 0.18), light))
			p.append(ell(Vector3(0, 0.44, 0.2), Vector3(0.19, 0.17, 0.17), col))
			p.append(ell(Vector3(0, 0.39, 0.33), Vector3(0.08, 0.06, 0.05), light))
			for sx in [-0.11, 0.11]:
				p.append(cone(Vector3(sx, 0.55, 0.19), Vector3(sx * 1.3, 0.7, 0.18), 0.065, col, 6))
				p.append(cone(Vector3(sx, 0.56, 0.21), Vector3(sx * 1.25, 0.66, 0.205), 0.035, pink, 6))
			p.append(ell(Vector3(0, 0.41, 0.375), Vector3(0.022, 0.016, 0.012), pink))
			p.append_array(_eye(Vector3(-0.07, 0.47, 0.34), 0.03))
			p.append_array(_eye(Vector3(0.07, 0.47, 0.34), 0.03))
			legs.call(0.07, 0.09, 0.14, -0.16, 0.055, col)
			t.append(tube(PackedVector3Array([Vector3(0, 0, 0), Vector3(0, 0.08, -0.1), Vector3(0, 0.22, -0.14), Vector3(0, 0.34, -0.1)]), PackedFloat32Array([0.04, 0.038, 0.034, 0.03]), col, 6))
			tail_pos = Vector3(0, 0.22, -0.26)
		"dog":
			p.append(ell(Vector3(0, 0.24, -0.02), Vector3(0.18, 0.16, 0.27), col))
			p.append(ell(Vector3(0, 0.21, 0.08), Vector3(0.12, 0.1, 0.16), light))
			p.append(ell(Vector3(0, 0.47, 0.2), Vector3(0.18, 0.17, 0.17), col))
			p.append(ell(Vector3(0, 0.41, 0.35), Vector3(0.1, 0.075, 0.09), light))
			p.append(ell(Vector3(0, 0.45, 0.43), Vector3(0.04, 0.03, 0.025), Color("2a1a10")))
			p.append(ell(Vector3(0, 0.35, 0.4), Vector3(0.035, 0.02, 0.04), pink))
			for sx in [-0.16, 0.16]:
				p.append(ell(Vector3(sx, 0.43, 0.18), Vector3(0.05, 0.12, 0.08), col.darkened(0.25)))
			p.append_array(_eye(Vector3(-0.07, 0.51, 0.34), 0.03))
			p.append_array(_eye(Vector3(0.07, 0.51, 0.34), 0.03))
			legs.call(0.07, 0.1, 0.15, -0.16, 0.06, col)
			t.append(tube(PackedVector3Array([Vector3(0, 0, 0), Vector3(0, 0.08, -0.06), Vector3(0, 0.16, -0.06)]), PackedFloat32Array([0.04, 0.035, 0.02]), col, 6))
			tail_pos = Vector3(0, 0.3, -0.27)
		"bunny":
			p.append(ell(Vector3(0, 0.2, -0.02), Vector3(0.17, 0.17, 0.21), col))
			p.append(ell(Vector3(0, 0.42, 0.12), Vector3(0.16, 0.15, 0.15), col))
			p.append(ell(Vector3(0, 0.37, 0.24), Vector3(0.07, 0.055, 0.04), light))
			p.append(ell(Vector3(0, 0.4, 0.27), Vector3(0.02, 0.015, 0.012), pink))
			for sx in [-0.06, 0.06]:
				p.append(ell(Vector3(sx, 0.66, 0.08), Vector3(0.045, 0.16, 0.03), col))
				p.append(ell(Vector3(sx, 0.66, 0.1), Vector3(0.025, 0.12, 0.01), pink))
			p.append_array(_eye(Vector3(-0.07, 0.45, 0.24), 0.03))
			p.append_array(_eye(Vector3(0.07, 0.45, 0.24), 0.03))
			for sx in [-0.09, 0.09]:
				p.append(ell(Vector3(sx, 0.05, 0.13), Vector3(0.05, 0.04, 0.07), col))
				p.append(ell(Vector3(sx * 1.3, 0.09, -0.1), Vector3(0.06, 0.08, 0.1), col))
			t.append(ell(Vector3(0, 0, 0), Vector3(0.07, 0.07, 0.06), Color.WHITE))
			tail_pos = Vector3(0, 0.2, -0.23)
		"duck":
			var yel := col
			p.append(ell(Vector3(0, 0.18, 0.0), Vector3(0.16, 0.14, 0.19), yel))
			p.append(ell(Vector3(0, 0.38, 0.1), Vector3(0.13, 0.13, 0.12), yel))
			p.append(rbox(Vector3(0, 0.35, 0.24), Vector3(0.09, 0.035, 0.09), Color("f28a1c"), 0.6))
			for sx in [-0.15, 0.15]:
				p.append(ell(Vector3(sx, 0.19, -0.01), Vector3(0.03, 0.08, 0.12), yel.darkened(0.12)))
				p.append(rbox(Vector3(sx * 0.5, 0.015, 0.05), Vector3(0.07, 0.02, 0.09), Color("f28a1c"), 0.6))
			p.append_array(_eye(Vector3(-0.06, 0.41, 0.2), 0.024))
			p.append_array(_eye(Vector3(0.06, 0.41, 0.2), 0.024))
			t.append(cone(Vector3(0, 0, 0), Vector3(0, 0.05, -0.07), 0.05, yel, 6))
			tail_pos = Vector3(0, 0.2, -0.17)
	var out := {"body": _mesh(p), "tail": _mesh(t), "tail_pos": tail_pos}
	_cache[key] = out
	return out
