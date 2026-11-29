class_name WorldBuilder
extends RefCounted
## Builds the homestead from data/game/homestead.json (shared with the web
## build): furniture, the cabin inside and out, trees and the stone wall.
## Parts are in grid tiles; see tools/make_game.py for the format.

const DATA := "res://data/game/homestead.json"
const MESHES := "res://data/game/meshes.json"   # Blender models (tools/blender/build_models.py)
static var _mesh_data := {}
static var _built := {}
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

# ---------------------------------------------------------------- Blender models
static func has_model(name: String) -> bool:
	if _mesh_data.is_empty() and FileAccess.file_exists(MESHES):
		var j: Variant = JSON.parse_string(FileAccess.get_file_as_string(MESHES))
		_mesh_data = j if j is Dictionary else {"_": []}
	return _mesh_data.has(name) and not (_mesh_data[name] as Array).is_empty()

## Decodes a model into [{mesh: ArrayMesh, glow: bool}] (cached). Positions are
## Int16 in 1/2000 tile, normals Int8, colours a palette index per vertex.
static func model(name: String) -> Array:
	if _built.has(name):
		return _built[name]
	var out := []
	var T := tile()
	for part in _mesh_data.get(name, []):
		var P := Marshalls.base64_to_raw(part["p"])
		var N := Marshalls.base64_to_raw(part["n"])
		var C := Marshalls.base64_to_raw(part["c"])
		var I := Marshalls.base64_to_raw(part["i"])
		var pal: Array = part["pal"]
		var cols := []
		for h in pal:
			cols.append(Color(h))
		var nv := C.size()
		var verts := PackedVector3Array()
		var norms := PackedVector3Array()
		var vcol := PackedColorArray()
		verts.resize(nv)
		norms.resize(nv)
		vcol.resize(nv)
		for k in nv:
			verts[k] = Vector3(P.decode_s16(k * 6), P.decode_s16(k * 6 + 2), P.decode_s16(k * 6 + 4)) / 2000.0 * T
			norms[k] = Vector3(N.decode_s8(k * 3), N.decode_s8(k * 3 + 1), N.decode_s8(k * 3 + 2)) / 127.0
			vcol[k] = cols[C[k]]
		var idx := PackedInt32Array()
		var big := int(part.get("i32", 0)) == 1
		var ni := I.size() / (4 if big else 2)
		idx.resize(ni)
		for k in ni:
			# the data is wound for a right-handed, Y-up, counter-clockwise renderer; Godot
			# treats clockwise as front-facing, so swap two corners of each triangle
			var src: int = k - (k % 3) + [0, 2, 1][k % 3]
			idx[k] = I.decode_u32(src * 4) if big else I.decode_u16(src * 2)
		var arr := []
		arr.resize(Mesh.ARRAY_MAX)
		arr[Mesh.ARRAY_VERTEX] = verts
		arr[Mesh.ARRAY_NORMAL] = norms
		arr[Mesh.ARRAY_COLOR] = vcol
		arr[Mesh.ARRAY_INDEX] = idx
		var am := ArrayMesh.new()
		am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
		out.append({"mesh": am, "glow": int(part["glow"]) == 1})
	_built[name] = out
	return out

## "satin" (furniture), "matte" (buildings, trees) or "glow" (fire, windows), all vertex-coloured.
static func vc_mat(kind: String) -> StandardMaterial3D:
	var k := "vc_" + kind
	if _mats.has(k):
		return _mats[k]
	var m := StandardMaterial3D.new()
	m.vertex_color_use_as_albedo = true
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	match kind:
		"glow":
			m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		"satin":
			m.roughness = 0.42
			m.metallic_specular = 0.35
			m.diffuse_mode = BaseMaterial3D.DIFFUSE_LAMBERT_WRAP
			m.rim_enabled = true
			m.rim = 0.2
			m.rim_tint = 0.6
		_:
			m.roughness = 1.0
			m.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
			m.diffuse_mode = BaseMaterial3D.DIFFUSE_LAMBERT_WRAP
	_mats[k] = m
	return m

static func model_node(name: String, kind: String, override: Material = null) -> Node3D:
	var g := Node3D.new()
	for part in model(name):
		var mi := MeshInstance3D.new()
		mi.mesh = part["mesh"]
		mi.material_override = override if override else vc_mat("glow" if part["glow"] else kind)
		g.add_child(mi)
	return g

## Particle fire: soft additive sprites that rise, sway, shrink and cool from
## yellow-white to orange to red, then fade (def["fire"], in tiles).
static func fire_node(F: Dictionary) -> CPUParticles3D:
	var T := tile()
	var p := CPUParticles3D.new()
	p.amount = int(F["n"])
	p.lifetime = 0.75
	p.position = Vector3(F["x"], F["y"], F["z"]) * T
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	p.emission_sphere_radius = float(F["r"]) * T * 0.8
	p.direction = Vector3.UP
	p.spread = 12.0
	p.gravity = Vector3(0, float(F["h"]) * T * 1.6, 0)
	p.initial_velocity_min = float(F["h"]) * T * 0.5
	p.initial_velocity_max = float(F["h"]) * T * 0.9
	p.scale_amount_min = 0.8
	p.scale_amount_max = 1.3
	var curve := Curve.new()
	curve.add_point(Vector2(0, 0.6))
	curve.add_point(Vector2(0.2, 1.0))
	curve.add_point(Vector2(1, 0.15))
	p.scale_amount_curve = curve
	var grad := Gradient.new()
	grad.set_color(0, Color(1, 0.95, 0.7, 0.0))
	grad.set_color(1, Color(0.85, 0.18, 0.05, 0.0))
	grad.add_point(0.08, Color(1, 0.9, 0.6, 0.9))
	grad.add_point(0.4, Color(1, 0.55, 0.12, 0.8))
	grad.add_point(0.75, Color(0.9, 0.25, 0.06, 0.4))
	p.color_ramp = grad
	var q := QuadMesh.new()
	q.size = Vector2.ONE * float(F["r"]) * T * 1.1
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.vertex_color_use_as_albedo = true
	m.albedo_texture = _fire_sprite()
	m.no_depth_test = false
	q.material = m
	p.mesh = q
	return p

static func _fire_sprite() -> ImageTexture:
	if _mats.has("fire_tex"):
		return _mats["fire_tex"]
	var img := Image.create(64, 64, false, Image.FORMAT_RGBA8)
	for y in 64:
		for x in 64:
			var d := Vector2((x + 0.5 - 32.0) / 32.0, (y + 0.5 - 32.0) / 32.0).length()
			img.set_pixel(x, y, Color(1, 1, 1, clampf(1.0 - smoothstep(0.35, 1.0, d) - (0.3 if d > 0.35 else 0.0) * 0.0, 0.0, 1.0)))
	var t := ImageTexture.create_from_image(img)
	_mats["fire_tex"] = t
	return t

## Soft satin finish for furniture (matches the web build's satin shader).
static func satin(col: String) -> StandardMaterial3D:
	var k := "satin" + col
	if _mats.has(k):
		return _mats[k]
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(col)
	m.roughness = 0.42
	m.metallic_specular = 0.35
	m.diffuse_mode = BaseMaterial3D.DIFFUSE_LAMBERT_WRAP
	m.rim_enabled = true
	m.rim = 0.25
	m.rim_tint = 0.6
	_mats[k] = m
	return m

## Warm, soft floor shadow under furniture.
static func contact_shadow() -> StandardMaterial3D:
	if _mats.has("contact"):
		return _mats["contact"]
	var cv := PixelCanvas.new(64, 64)
	for y in 64:
		for x in 64:
			var a := clampf(1.0 - Vector2((x + 0.5 - 32.0) / 32.0, (y + 0.5 - 32.0) / 32.0).length(), 0.0, 1.0)
			cv.px(x, y, Color(0.08, 0.05, 0.04, smoothstep(0.0, 0.75, a) * 0.5))
	var m := StandardMaterial3D.new()
	m.albedo_texture = cv.texture()
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR
	_mats["contact"] = m
	return m

## Rounded (bevelled) box of size s with edge radius r (world units): a
## subdivided cube pulled onto a box shrunk by r and pushed out by r.
static func rounded_box(s: Vector3, r: float) -> ArrayMesh:
	var key := "rbox|%.3f|%.3f|%.3f|%.3f" % [s.x, s.y, s.z, r]
	if _meshes.has(key):
		return _meshes[key]
	r = minf(r, minf(s.x, minf(s.y, s.z)) * 0.5 - 0.0001)
	var h := s * 0.5 - Vector3.ONE * r
	var N := 6
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var faces := [[Vector3.RIGHT, Vector3.UP, Vector3.BACK], [Vector3.LEFT, Vector3.UP, Vector3.FORWARD], [Vector3.UP, Vector3.BACK, Vector3.RIGHT],
		[Vector3.DOWN, Vector3.FORWARD, Vector3.RIGHT], [Vector3.BACK, Vector3.UP, Vector3.LEFT], [Vector3.FORWARD, Vector3.UP, Vector3.RIGHT]]
	var sq := func(a: float, hh: float) -> float:
		var t := a / (hh + r)
		return signf(t) * pow(absf(t), 0.55) * (hh + r)
	for f in faces:
		var n: Vector3 = f[0]
		var u: Vector3 = f[1]
		var v: Vector3 = f[2]
		var verts := []
		for j in N + 1:
			for i in N + 1:
				var p: Vector3 = (n + u * (2.0 * j / N - 1.0) + v * (2.0 * i / N - 1.0)) * (s * 0.5)
				p = Vector3(sq.call(p.x, h.x), sq.call(p.y, h.y), sq.call(p.z, h.z))
				var c := Vector3(clampf(p.x, -h.x, h.x), clampf(p.y, -h.y, h.y), clampf(p.z, -h.z, h.z))
				var d := p - c
				d = n if d.length_squared() < 1e-12 else d.normalized()
				verts.append([c + d * r, d])
		for j in N:
			for i in N:
				var ids := [j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i, (j + 1) * (N + 1) + i + 1]
				var a: Array = verts[ids[0]]
				var b: Array = verts[ids[1]]
				var cc: Array = verts[ids[2]]
				# wind each triangle so it faces outward
				var tri := [[ids[0], ids[2], ids[1]], [ids[1], ids[2], ids[3]]]
				var nrm: Vector3 = (b[0] - a[0]).cross(cc[0] - a[0])
				for t in tri:
					var o := [t[0], t[1], t[2]] if nrm.dot(n) < 0.0 else [t[0], t[2], t[1]]
					for id in o:
						st.set_normal(verts[id][1])
						st.add_vertex(verts[id][0])
	var m := st.commit()
	_meshes[key] = m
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
			s.radial_segments = 22
			s.rings = 14
			m = s
		"rod":
			var c := CylinderMesh.new()
			c.top_radius = 0.5
			c.bottom_radius = 0.5
			c.height = 1.0
			c.radial_segments = 18
			c.rings = 1
			m = c
		"cone":
			var c := CylinderMesh.new()
			c.top_radius = 0.0
			c.bottom_radius = 0.5
			c.height = 1.0
			c.radial_segments = 18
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

static func build_parts(parts: Array, override: Material = null, fine := false) -> Node3D:
	var g := Node3D.new()
	for p in parts:
		var mi := MeshInstance3D.new()
		var glow := int(p.get("e", 0)) == 1
		mi.material_override = override if override else (mat(p["col"], true) if glow else (satin(p["col"]) if fine else mat(p["col"])))
		if p["t"] == "box" and p.has("b"):
			var T := tile()
			var r: Array = p.get("rot", [0, 0, 0])
			mi.mesh = rounded_box(Vector3(p["s"][0], p["s"][1], p["s"][2]) * T, float(p["b"]) * T)
			mi.transform = Transform3D(Basis.from_euler(Vector3(deg_to_rad(r[0]), deg_to_rad(r[1]), deg_to_rad(r[2]))), Vector3(p["c"][0], p["c"][1], p["c"][2]) * T)
		else:
			mi.mesh = prim(p["t"])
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
	var inner := model_node(o["id"], "satin", override) if has_model(o["id"]) else build_parts(def["parts"], override, int(def.get("satin", 0)) == 1)
	if def.has("fire") and override == null:
		inner.add_child(fire_node(def["fire"]))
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
	var cab := model_node("cabin_outside", "matte") if has_model("cabin_outside") else build_parts(D["cabin_outside"])
	cab.position = Vector3(CAB["x"], 0, CAB["z"]) * T
	root.add_child(cab)
	var door := Node3D.new()
	door.add_child(model_node("door", "satin") if has_model("door") else build_parts(D["door"]))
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
	if has_model("tree0"):
		for k in kinds.size():
			for part in model("tree%d" % k):
				var mm2 := MultiMesh.new()
				mm2.transform_format = MultiMesh.TRANSFORM_3D
				mm2.mesh = part["mesh"]
				mm2.instance_count = per[k].size()
				for j in per[k].size():
					var tr: Transform3D = per[k][j]
					mm2.set_instance_transform(j, Transform3D(tr.basis.rotated(Vector3.UP, fmod(tr.origin.x * 7.3 + tr.origin.z * 3.1, TAU)), tr.origin))
				var mmi2 := MultiMeshInstance3D.new()
				mmi2.multimesh = mm2
				mmi2.material_override = vc_mat("matte")
				root.add_child(mmi2)
		kinds = []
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
	# flower patches (one tile each), one MultiMesh per variant and model part
	if has_model("flowers0"):
		for v in 4:
			var list := (D["flowers"] as Array).filter(func(f): return int(f[2]) == v)
			if list.is_empty():
				continue
			for part in model("flowers%d" % v):
				var fm := MultiMesh.new()
				fm.transform_format = MultiMesh.TRANSFORM_3D
				fm.mesh = part["mesh"]
				fm.instance_count = list.size()
				for i in list.size():
					var f: Array = list[i]
					var r := int(f[3])
					var off := Vector3(1.0 if r == 1 or r == 2 else 0.0, 0, 1.0 if r >= 2 else 0.0)
					fm.set_instance_transform(i, Transform3D(Basis(Vector3.UP, -r * PI / 2.0), (Vector3(float(f[0]), 0, float(f[1])) + off) * T))
				var fmi := MultiMeshInstance3D.new()
				fmi.multimesh = fm
				fmi.material_override = vc_mat("matte")
				root.add_child(fmi)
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
	root.add_child(model_node("cabin_inside", "matte") if has_model("cabin_inside") else build_parts(D["cabin_inside"]))
	var door := Node3D.new()
	door.add_child(model_node("door", "satin") if has_model("door") else build_parts(D["door"]))
	door.position = Vector3(float(INS["door_x"]) - 0.45, 0, float(INS["d"]) + 0.05) * T
	root.add_child(door)
	return {"door": door}
