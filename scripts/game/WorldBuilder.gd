class_name WorldBuilder
extends RefCounted
## Builds the homestead from data/game/homestead.json (shared with the web
## build): furniture, the cabin inside and out, trees and the stone wall.
## Parts are in grid tiles; see tools/make_game.py for the format.

const DATA := "res://data/game/homestead.json"
static var _data := {}
static var _mats := {}
static var _meshes := {}

static func data() -> Dictionary:
	if _data.is_empty():
		var j: Variant = JSON.parse_string(FileAccess.get_file_as_string(DATA))
		_data = j if j is Dictionary else {}
	return _data

static func tile() -> float:
	return float(data().get("tile", 1.2))

static func obj_def(id: String) -> Dictionary:
	return data()["objects"].get(id, {})

## Footprint (w, h) in tiles after rotation (quarter turns).
static func obj_size(id: String, rot: int) -> Vector2i:
	var s: Array = obj_def(id).get("size", [1, 1])
	return Vector2i(int(s[1]), int(s[0])) if rot % 2 == 1 else Vector2i(int(s[0]), int(s[1]))

static func mat(col: String, glow := false) -> StandardMaterial3D:
	var k := col + str(glow)
	if _mats.has(k):
		return _mats[k]
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(col)
	m.roughness = 1.0
	m.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
	m.diffuse_mode = BaseMaterial3D.DIFFUSE_LAMBERT_WRAP
	if glow:
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_mats[k] = m
	return m

static func prim(kind: String) -> Mesh:
	if _meshes.has(kind):
		return _meshes[kind]
	var m: Mesh
	match kind:
		"box":
			m = BoxMesh.new()
		"ell":
			var s := SphereMesh.new()
			s.radius = 0.5
			s.height = 1.0
			s.radial_segments = 14
			s.rings = 8
			m = s
		"rod":
			var c := CylinderMesh.new()
			c.top_radius = 0.5
			c.bottom_radius = 0.5
			c.height = 1.0
			c.radial_segments = 10
			c.rings = 1
			m = c
		"cone":
			var c := CylinderMesh.new()
			c.top_radius = 0.0
			c.bottom_radius = 0.5
			c.height = 1.0
			c.radial_segments = 12
			c.rings = 1
			m = c
	_meshes[kind] = m
	return m

## Local transform of one part (world units).
static func part_xform(p: Dictionary) -> Transform3D:
	var T := tile()
	var t: String = p["t"]
	var basis := Basis.IDENTITY
	var origin := Vector3.ZERO
	match t:
		"box":
			var r: Array = p.get("rot", [0, 0, 0])
			basis = Basis.from_euler(Vector3(deg_to_rad(r[0]), deg_to_rad(r[1]), deg_to_rad(r[2])), EULER_ORDER_XYZ) * Basis.from_scale(Vector3(p["s"][0], p["s"][1], p["s"][2]) * T)
			origin = Vector3(p["c"][0], p["c"][1], p["c"][2]) * T
		"ell":
			basis = Basis.IDENTITY.scaled(Vector3(p["r"][0], p["r"][1], p["r"][2]) * 2.0 * T)
			origin = Vector3(p["c"][0], p["c"][1], p["c"][2]) * T
		"cone":
			basis = Basis.IDENTITY.scaled(Vector3(float(p["r"]) * 2.0, float(p["h"]), float(p["r"]) * 2.0) * T)
			origin = Vector3(p["c"][0], float(p["c"][1]) + float(p["h"]) * 0.5, p["c"][2]) * T
		"rod":
			var a := Vector3(p["a"][0], p["a"][1], p["a"][2]) * T
			var b := Vector3(p["b"][0], p["b"][1], p["b"][2]) * T
			var d := b - a
			var L := maxf(d.length(), 0.001)
			var up := d / L if d.length() > 0.000001 else Vector3.UP
			var q := Quaternion(Vector3.UP, up) if absf(up.dot(Vector3.UP)) < 0.9999 else (Quaternion.IDENTITY if up.y > 0 else Quaternion(Vector3.RIGHT, PI))
			basis = Basis(q) * Basis.from_scale(Vector3(float(p["r"]) * 2.0 * T, L, float(p["r"]) * 2.0 * T))
			origin = (a + b) * 0.5
	return Transform3D(basis, origin)

static func build_parts(parts: Array, override: Material = null) -> Node3D:
	var g := Node3D.new()
	for p in parts:
		var mi := MeshInstance3D.new()
		mi.mesh = prim(p["t"])
		mi.material_override = override if override else mat(p["col"], int(p.get("e", 0)) == 1)
		mi.transform = part_xform(p)
		if int(p.get("e", 0)) == 1:
			mi.set_meta("glow", true)
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		g.add_child(mi)
	return g

## A placed grid object {id, x, z, rot}: rotated about its footprint centre.
static func object_node(o: Dictionary, override: Material = null) -> Node3D:
	var T := tile()
	var def := obj_def(o["id"])
	var s: Array = def["size"]
	var es := obj_size(o["id"], int(o["rot"]))
	var outer := Node3D.new()
	var inner := build_parts(def["parts"], override)
	inner.position = Vector3(-float(s[0]) / 2.0, 0, -float(s[1]) / 2.0) * T
	outer.add_child(inner)
	outer.position = Vector3(float(o["x"]) + es.x / 2.0, 0, float(o["z"]) + es.y / 2.0) * T
	outer.rotation.y = -int(o["rot"]) * PI / 2.0
	if def.has("light") and override == null:
		var L: Dictionary = def["light"]
		var ol := OmniLight3D.new()
		ol.light_color = Color(L["color"])
		ol.light_energy = float(L["energy"]) * 0.6
		ol.omni_range = float(L["range"]) * T
		ol.position = Vector3(0, float(L["y"]) * T, 0)
		outer.add_child(ol)
	outer.set_meta("obj", o)
	return outer

static func grass_material(repeat: float) -> StandardMaterial3D:
	var cv := PixelCanvas.new(64, 64, Color("79c45e"), 2)
	for k in 700:
		cv.ellipse(PixelCanvas.hash_f(k, 1) * 64.0, PixelCanvas.hash_f(k, 2) * 64.0, 0.5 + PixelCanvas.hash_f(k, 3) * 0.9, 0.4 + PixelCanvas.hash_f(k, 4) * 0.5, Color("6ab450") if k % 3 else Color("8fd270"))
	var m := StandardMaterial3D.new()
	m.albedo_texture = cv.texture()
	m.uv1_scale = Vector3(repeat, repeat, 1)
	m.roughness = 1.0
	m.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	return m

## Outside: ground, path, cabin (+ door node), trees and the stone wall.
static func build_outside(root: Node3D) -> Dictionary:
	var D := data()
	var T := tile()
	var OUT: Dictionary = D["outside"]
	var CAB: Dictionary = OUT["cabin"]
	var ground := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(160, 160)
	ground.mesh = pm
	ground.material_override = grass_material(40)
	ground.position = Vector3(float(OUT["w"]) * T / 2.0, 0, float(OUT["d"]) * T / 2.0)
	root.add_child(ground)
	for i in 9:  # dirt path from the porch to the campfire
		var m := MeshInstance3D.new()
		var cm := CylinderMesh.new()
		cm.top_radius = 0.55 + PixelCanvas.hash_f(i, 9) * 0.25
		cm.bottom_radius = cm.top_radius
		cm.height = 0.02
		m.mesh = cm
		m.material_override = mat("#a88458")
		m.position = Vector3((float(CAB["x"]) + 1.5 + (PixelCanvas.hash_f(i, 3) - 0.5) * 0.5) * T, 0.01, (float(CAB["z"]) + float(CAB["d"]) + 0.4 + i * 0.45) * T)
		root.add_child(m)
	var cab := build_parts(D["cabin_outside"])
	cab.position = Vector3(CAB["x"], 0, CAB["z"]) * T
	root.add_child(cab)
	var door := Node3D.new()
	door.add_child(build_parts(D["door"]))
	door.position = Vector3(float(CAB["x"]) + float(CAB["door_x"]) - 0.45, 0, float(CAB["z"]) + float(CAB["d"]) + 0.02) * T
	root.add_child(door)
	# trees: one MultiMesh per tree part
	var kinds: Array = D["tree_kinds"]
	var per := []
	for k in kinds.size():
		per.append([])
	var trees: Array = D["trees"]
	var inner := int(D["inner_trees"])
	for i in trees.size():
		var t: Array = trees[i]
		var off := 0.5 if i < inner else 0.0
		per[int(t[2])].append(Transform3D(Basis.IDENTITY.scaled(Vector3.ONE * float(t[3])), Vector3(float(t[0]) + off, 0, float(t[1]) + off) * T))
	for k in kinds.size():
		for p in kinds[k]:
			var mm := MultiMesh.new()
			mm.transform_format = MultiMesh.TRANSFORM_3D
			mm.mesh = prim(p["t"])
			mm.instance_count = per[k].size()
			var px := part_xform(p)
			for j in per[k].size():
				mm.set_instance_transform(j, per[k][j] * px)
			var mmi := MultiMeshInstance3D.new()
			mmi.multimesh = mm
			mmi.material_override = mat(p["col"])
			root.add_child(mmi)
	# low cobblestone wall round the area
	var stones := []
	var W := float(OUT["w"])
	var Dd := float(OUT["d"])
	for e in [[-0.25, -0.25, W + 0.25, -0.25], [W + 0.25, -0.25, W + 0.25, Dd + 0.25], [W + 0.25, Dd + 0.25, -0.25, Dd + 0.25], [-0.25, Dd + 0.25, -0.25, -0.25]]:
		var L := Vector2(e[2] - e[0], e[3] - e[1]).length()
		var n := int(ceil(L / 0.42))
		for i in n:
			for row in 2:
				var u := (i + (0.5 if row == 1 else 0.0)) / n
				if u > 1.0:
					continue
				var kk := stones.size()
				stones.append([e[0] + (e[2] - e[0]) * u + (PixelCanvas.hash_f(kk, 1) - 0.5) * 0.08, e[1] + (e[3] - e[1]) * u + (PixelCanvas.hash_f(kk, 2) - 0.5) * 0.08, 0.12 + row * 0.2, 0.2 + PixelCanvas.hash_f(kk, 3) * 0.06, PixelCanvas.hash_f(kk, 4)])
	var smm := MultiMesh.new()
	smm.transform_format = MultiMesh.TRANSFORM_3D
	smm.use_colors = true
	smm.mesh = prim("ell")
	smm.instance_count = stones.size()
	var cols := [Color("9a9892"), Color("85837d"), Color("aeaba3"), Color("77756f")]
	for i in stones.size():
		var s: Array = stones[i]
		var b := Basis(Vector3.UP, s[4] * 3.0) * Basis.from_scale(Vector3(s[3] * 1.15, s[3] * 0.8, s[3]) * 2.0 * T)
		smm.set_instance_transform(i, Transform3D(b, Vector3(s[0], s[2], s[1]) * T))
		smm.set_instance_color(i, cols[int(s[4] * 4.0) % 4])
	var smi := MultiMeshInstance3D.new()
	smi.multimesh = smm
	var sm := mat("#ffffff").duplicate()
	sm.vertex_color_use_as_albedo = true
	smi.material_override = sm
	root.add_child(smi)
	return {"door": door}

static func build_inside(root: Node3D) -> Dictionary:
	var D := data()
	var T := tile()
	var INS: Dictionary = D["inside"]
	root.add_child(build_parts(D["cabin_inside"]))
	var door := Node3D.new()
	door.add_child(build_parts(D["door"]))
	door.position = Vector3(float(INS["door_x"]) - 0.45, 0, float(INS["d"]) + 0.05) * T
	root.add_child(door)
	return {"door": door}
