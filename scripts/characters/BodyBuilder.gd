class_name BodyBuilder
extends RefCounted
## Positions the rig joints from body settings and attaches low-poly body parts.
## Proportions: a huge head on a tiny tapered torso, short arms with round
## mitten hands and very short legs. Height/width scale the body only, so the
## exaggerated head-to-body ratio is always preserved.

const GEN := "_generated"

static var _mesh_cache := {}

static func dims(data: CharacterData) -> Dictionary:
	var hs := 1.0 + 0.055 * data.height
	var ws := 1.0 + 0.07 * data.body_width
	var d := {}
	d.ds = 1.0 + 0.08 * data.body_depth
	d.hs = hs
	d.ws = ws
	d.foot_h = 0.0
	d.leg = 0.24 * hs  # short trouser nub: no legs or feet
	d.torso = 0.80 * hs
	d.upper_arm = 0.30 * hs
	d.fore_arm = 0.26 * hs
	d.hips_y = d.foot_h + d.leg
	d.shoulder_x = 0.33 * ws * (0.94 if data.gender == "female" else 1.0)
	d.hip_x = 0.135 * ws
	return d

static func clear_generated(node: Node) -> void:
	for c in node.get_children():
		if c.has_meta(GEN):
			node.remove_child(c)
			c.queue_free()

static func attach(parent: Node3D, mesh: Mesh, mat: Material, name: String, pos := Vector3.ZERO) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = name
	mi.mesh = mesh
	mi.material_override = mat
	mi.position = pos
	mi.set_meta(GEN, true)
	parent.add_child(mi)
	return mi

static func _cached(key: String, maker: Callable) -> Mesh:
	if not _mesh_cache.has(key):
		_mesh_cache[key] = maker.call()
	return _mesh_cache[key]

static func apply(ch: Node3D, data: CharacterData, head: HeadShape) -> void:
	var d := dims(data)
	var r: Dictionary = ch.rig
	for k in r.keys():
		clear_generated(r[k])
	var ws: float = d.ws
	var ds: float = d.ds
	var top_def := FeatureDB.get_def("tops", data.f("top").id)
	var bottom_def := FeatureDB.get_def("bottoms", data.f("bottom").id)
	var bcol := data.f("bottom").color
	var bcol2 := data.f("bottom").color2
	match top_def.get("outfit", ""):
		"dress":  # the dress continues as a skirt in the top's colours
			bottom_def = {"id": top_def["id"] + "_skirt", "shape": "skirt", "bottom_ops": top_def.get("bottom_ops", [["fill", "main"]])}
			bcol = data.f("top").color
			bcol2 = data.f("top").color2
		"match":  # matching trousers (suit, tracksuit, pyjamas...)
			bottom_def = {"id": top_def["id"] + "_bottom", "bottom_ops": top_def.get("bottom_ops", [["fill", "main"]])}
			bcol = data.f("top").color
			bcol2 = data.f("top").color2
	var shirt := MaterialLib.textured(ClothingArt.top(top_def, data.f("top").color, data.f("top").color2, data.skin_color))
	var trousers := MaterialLib.textured(ClothingArt.bottom(bottom_def, bcol, bcol2))
	var skirt: bool = bottom_def.get("shape", "") == "skirt"
	var shoes := MaterialLib.matte(data.shoes_color)
	var skin := MaterialLib.matte(data.skin_color)

	# --- joints (rest pose) ---
	# Reset every joint first: the idle animation may have rotated them, and the
	# rest pose stored below must never include animation offsets (that caused
	# the head to drift / tilt a little more on every rebuild).
	for k in r.keys():
		r[k].rotation = Vector3.ZERO
	r.Hips.position = Vector3(0, d.hips_y, 0)
	r.Spine.position = Vector3.ZERO
	r.Chest.position = Vector3(0, d.torso * 0.55, 0)
	r.Neck.position = Vector3(0, d.torso * 0.45, 0)
	r.Head.position = Vector3(0, head.H + 0.16, 0)  # floating head: gap above the shoulders, no neck
	for s in [["L", 1.0], ["R", -1.0]]:
		var side: String = s[0]
		var sg: float = s[1]
		r["Shoulder" + side].position = Vector3(sg * d.shoulder_x, d.torso * 0.45 - 0.11, 0)
		r["Shoulder" + side].rotation = Vector3(0, 0, sg * 0.30)
		r["UpperArm" + side].position = Vector3.ZERO
		r["Elbow" + side].position = Vector3(0, -d.upper_arm, 0)
		r["Elbow" + side].rotation = Vector3(-0.12, 0, 0)
		r["Hand" + side].position = Vector3(0, -d.fore_arm, 0)
		r["Leg" + side].position = Vector3(sg * d.hip_x, 0, 0)
		r["Knee" + side].position = Vector3(0, -d.leg * 0.5, 0)
		r["Foot" + side].position = Vector3(0, -d.leg * 0.5, 0)
	for k in r.keys():
		r[k].set_meta("rest_rotation", r[k].rotation)
		r[k].set_meta("rest_position", r[k].position)

	# --- meshes ---
	var tkey := "torso|%.3f|%.3f|%.3f" % [d.torso, ws, ds]
	var torso_mesh := _cached(tkey, func():
		var t: float = d.torso
		# broad flat shoulders directly under the head: no neck
		var prof := [Vector2(0.001, -0.06), Vector2(0.27, -0.05), Vector2(0.285, 0.02),
			Vector2(0.27, t * 0.45), Vector2(0.255, t * 0.78), Vector2(0.24, t * 0.90), Vector2(0.19, t * 0.98), Vector2(0.10, t * 1.02), Vector2(0.001, t * 1.03)]
		return MeshKit.lathe_uv(prof, 10, ws, 0.74 * ds))
	attach(r.Spine, torso_mesh, shirt, "Torso")
	# trousers: a short rounded nub under the shirt (no legs)
	var leg_len: float = d.leg
	var trouser_mesh := _cached("trousers|%.3f|%.3f|%.3f|%s" % [leg_len, ws, ds, skirt], func():
		if skirt:
			return MeshKit.lathe_uv([Vector2(0.001, -leg_len), Vector2(0.30, -leg_len), Vector2(0.315, -leg_len + 0.035),
				Vector2(0.275, -leg_len * 0.45), Vector2(0.245, -0.02), Vector2(0.24, 0.10), Vector2(0.001, 0.12)], 12, ws, 0.72 * ds)
		var prof := [Vector2(0.001, -leg_len), Vector2(0.17, -leg_len), Vector2(0.20, -leg_len + 0.04),
			Vector2(0.22, -leg_len * 0.45), Vector2(0.24, -0.02), Vector2(0.24, 0.10), Vector2(0.001, 0.12)]
		return MeshKit.lathe_uv(prof, 10, ws, 0.72 * ds))
	attach(r.Hips, trouser_mesh, trousers, "Trousers")
	# darker hem band at the bottom of the trousers (reads as the shoe line)
	var hem_mesh := _cached("hem|%.3f|%.3f|%.3f" % [leg_len, ws, ds], func():
		var prof := [Vector2(0.001, -leg_len - 0.002), Vector2(0.175, -leg_len - 0.002), Vector2(0.205, -leg_len + 0.05), Vector2(0.001, -leg_len + 0.05)]
		return MeshKit.lathe(prof, 10, ws, 0.74 * ds))
	if not skirt:
		attach(r.Hips, hem_mesh, shoes, "Hem")
	# No visible neck: the head rests directly on the shoulders (Neck joint kept for animation).

	var hand := _cached("hand", func(): return MeshKit.ellipsoid(Vector3(0.15, 0.15, 0.15), 6, 4))
	# Floating hands only: no arms, legs or feet. Hands hang beside the body at the
	# end of the (invisible) arm chain so future animation still moves them.
	for side in ["L", "R"]:
		attach(r["Hand" + side], hand, skin, "Mitten", Vector3(0, -0.02, 0))
