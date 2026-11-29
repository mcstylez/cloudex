class_name CharacterBuilder
extends RefCounted
## Reusable entry point for turning saved data into a 3D character anywhere in
## the game (creator preview, villages, cut-scenes...).
##
##   var npc := CharacterBuilder.build(CharacterData.from_dict(json))
##   add_child(npc)

const SCENE_PATH := "res://scenes/characters/MiiCharacter.tscn"
const BACKPACKS_ENABLED := false
## Weapons and pets are switched off for now (models, data and animations are kept).
const GEAR_ENABLED := false

static func build(data: CharacterData, idle := true) -> MiiCharacter:
	var ch: MiiCharacter = (load(SCENE_PATH) as PackedScene).instantiate()
	ch.data = data
	ch.auto_idle = idle
	return ch

static func build_from_file(path: String) -> MiiCharacter:
	var d := CharacterSaveManager.load_file(path)
	return build(d if d else CharacterData.new())

## Called by MiiCharacter.apply_data(); creates every generated mesh.
static func populate(ch: MiiCharacter, data: CharacterData) -> void:
	var head := HeadShape.get_shape(data.f("head").id)
	ch.head_shape = head
	BodyBuilder.apply(ch, data, head)
	var head_node: Node3D = ch.rig["Head"]
	# head + face
	var hm := BodyBuilder._cached("head|" + data.f("head").id, func(): return head.build_mesh())
	ch.face.apply(data)
	BodyBuilder.attach(head_node, hm, ch.face.material, "HeadMesh")
	# No ears (style choice): the hair and head silhouette carry the shape.
	# hair
	var hair := data.f("hair")
	var hat := data.f("hat")
	var hat_def := FeatureDB.get_def("hats", hat.id)
	var wearing_hat: bool = hat_def.get("kind", "none") != "none"
	# a hat replaces the hair completely
	var hmesh: ArrayMesh = ArrayMesh.new() if wearing_hat else HairBuilder.build(hair.id, head, hair.flip)
	if hmesh.get_surface_count() > 0:
		var hmi := BodyBuilder.attach(head_node, hmesh, MaterialLib.hair(hair.color), "Hair")
		hmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	# glasses: real 3D frames in front of the face
	var g := data.f("glasses")
	var gd := FeatureDB.get_def("glasses", g.id)
	var e := data.f("eyes")
	var gy: float = FaceLayout.GLASSES["y"] + FaceLayout.STEP_Y * (g.y + e.y)
	var gs := FaceLayout.scale_of(g)
	var mk := data.f("mask")
	var mdef := FeatureDB.get_def("masks", mk.id)
	var wearing_mask: bool = not mdef.get("ops", []).is_empty()
	var gm := {} if wearing_mask else GlassesBuilder.build(gd, head, 0.0, gy, gs, 1.0 + FaceLayout.STEP_STRETCH * g.stretch)
	if not gm.is_empty():
		BodyBuilder.attach(head_node, gm["frame"], MaterialLib.matte(g.color), "GlassesFrame")
		var lens := BodyBuilder.attach(head_node, gm["lens"], GlassesBuilder.lens_material(float(gd.get("tint", 0.22))), "GlassesLens")
		lens.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# mask: a real shell in front of the face, eye holes over the character's eyes
	if wearing_mask:
		var ny: float = FaceLayout.NOSE["y"] + FaceLayout.STEP_Y * data.f("nose").y
		var ey: float = FaceLayout.EYE["y"] + FaceLayout.STEP_Y * e.y
		var mkey := "mask|%s|%.3f|%.3f" % [data.f("head").id, ny, ey]
		if not BodyBuilder._mesh_cache.has(mkey):
			BodyBuilder._mesh_cache[mkey] = MaskBuilder.build(head, ny, ey)
		var mm: Dictionary = BodyBuilder._mesh_cache[mkey]
		var tex := MaskBuilder.texture(mdef, mk.color, MaskBuilder.holes_for(head, data))
		var shell := BodyBuilder.attach(head_node, mm["shell"], MaterialLib.mask(tex), "Mask")
		var strap := BodyBuilder.attach(head_node, mm["strap"], MaterialLib.matte(MaskBuilder.STRAP), "MaskStrap")
		for n in [shell, strap]:
			n.scale = Vector3.ONE * FaceLayout.scale_of(mk)
			n.position.y = FaceLayout.STEP_Y * mk.y
	# extra-long beards hang below the chin as real geometry
	var bdef2 := FeatureDB.get_def("beards", data.f("beard").id)
	if bdef2.has("long3d"):
		var L := float(bdef2["long3d"])
		var bm := BodyBuilder._cached("xlbeard|%s|%.2f" % [data.f("head").id, L], func():
			var cz := head.point(0.0, 0.9).z
			var path := PackedVector3Array([Vector3(0, -0.72, cz + 0.05), Vector3(0, -1.0, cz + 0.06), Vector3(0, -1.0 - L * 0.45, cz + 0.08), Vector3(0, -1.0 - L * 0.8, cz + 0.06), Vector3(0, -1.0 - L, cz + 0.02)])
			var radii := PackedFloat32Array([0.34, 0.33, 0.25, 0.15, 0.03])
			var t := MeshKit.tube(path, radii, 9, HairBuilder._shade_cols(path.size(), 1.0, 0.82), 0.0)
			# flatten front-to-back so it lies against the chest
			var v: PackedVector3Array = t["verts"]
			for i in v.size():
				v[i].z = cz + (v[i].z - cz) * 0.4
			t["verts"] = v
			return MeshKit.parts_to_mesh([t]))
		BodyBuilder.attach(head_node, bm, MaterialLib.hair(data.f("beard").color), "LongBeard")
	# hat: replaces the hair, fitted to the head shape, attached to the head joint
	var hkey := "hat|%s|%s" % [hat.id, data.f("head").id]
	if wearing_hat:
		if not BodyBuilder._mesh_cache.has(hkey):
			BodyBuilder._mesh_cache[hkey] = HatBuilder.build(hat_def, head, HatBuilder.BARE, false)
		var hatm: Dictionary = BodyBuilder._mesh_cache[hkey]
		var hat_node := BodyBuilder.attach(head_node, hatm["main"], MaterialLib.hat(hat.color), "Hat")
		hat_node.scale = Vector3.ONE * FaceLayout.scale_of(hat)
		hat_node.position.y = FaceLayout.STEP_Y * hat.y
		if hatm.has("trim"):
			var trim_node := BodyBuilder.attach(head_node, hatm["trim"], MaterialLib.hat(hat.color2 if hat_def.get("secondary", false) else hat.color.darkened(0.2)), "HatTrim")
			trim_node.scale = hat_node.scale
			trim_node.position = hat_node.position
	_attach_gear(ch, data)

## Backpack on the chest, weapon in the right hand, pet standing beside.
static func _attach_gear(ch: MiiCharacter, data: CharacterData) -> void:
	var old_pet := ch.get_node_or_null("Pet")
	if old_pet:
		ch.remove_child(old_pet)
		old_pet.queue_free()
	# Backpacks are switched off for now (models and data are kept in
	# GearBuilder.backpack / accessories.json). Set BACKPACKS_ENABLED to bring them back.
	var bp := data.f("backpack")
	var bdef := FeatureDB.get_def("backpacks", bp.id)
	if BACKPACKS_ENABLED and bdef.get("kind", "none") != "none":
		var g := GearBuilder.backpack(bdef, bp.color, bp.color2)
		BodyBuilder.attach(ch.rig["Chest"], g["main"], MaterialLib.vcol(), "Backpack")
		if g.has("flame"):
			var f := BodyBuilder.attach(ch.rig["Chest"], g["flame"], MaterialLib.vcol(), "JetFlame")
			f.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		for wn in ["wing_l", "wing_r"]:
			if g.has(wn):
				var w := BodyBuilder.attach(ch.rig["Chest"], g[wn], MaterialLib.wings(), "WingL" if wn == "wing_l" else "WingR", Vector3(0, 0.05, -0.27))
				w.mesh = g[wn]
	var wp := data.f("weapon")
	var wdef := FeatureDB.get_def("weapons", wp.id)
	if GEAR_ENABLED and wdef.get("kind", "none") != "none":
		var gw := GearBuilder.weapon(wdef, wp.color, wp.color2)
		var wm := BodyBuilder.attach(ch.rig["HandR"], gw["main"], MaterialLib.vcol(), "Weapon", Vector3(0, -0.04, 0.02))
		wm.set_meta("muzzle", gw["muzzle"])
		wm.set_meta("def", wdef)
	var pt := data.f("pet")
	var pdef := FeatureDB.get_def("pets", pt.id)
	if GEAR_ENABLED and pdef.get("kind", "none") != "none":
		var gp := GearBuilder.pet(pdef, pt.color)
		var pet := Node3D.new()
		pet.name = "Pet"
		pet.position = Vector3(1.15, 0, 0.35)
		pet.rotation.y = -0.35
		pet.scale = Vector3.ONE * 1.5
		ch.add_child(pet)
		var body := MeshInstance3D.new()
		body.name = "Body"
		body.mesh = gp["body"]
		body.material_override = MaterialLib.vcol()
		pet.add_child(body)
		var tail := MeshInstance3D.new()
		tail.name = "Tail"
		tail.mesh = gp["tail"]
		tail.material_override = MaterialLib.vcol()
		tail.position = gp["tail_pos"]
		body.add_child(tail)
		pet.set_meta("kind", pdef.get("kind", ""))
