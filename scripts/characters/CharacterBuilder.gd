class_name CharacterBuilder
extends RefCounted
## Reusable entry point for turning saved data into a 3D character anywhere in
## the game (creator preview, villages, cut-scenes...).
##
##   var npc := CharacterBuilder.build(CharacterData.from_dict(json))
##   add_child(npc)

const SCENE_PATH := "res://scenes/characters/MiiCharacter.tscn"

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
	var hmesh := HairBuilder.build(hair.id, head, hair.flip)
	if hmesh.get_surface_count() > 0:
		var hmi := BodyBuilder.attach(head_node, hmesh, MaterialLib.hair(hair.color), "Hair")
		hmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	# glasses: real 3D frames in front of the face
	var g := data.f("glasses")
	var gd := FeatureDB.get_def("glasses", g.id)
	var e := data.f("eyes")
	var gy: float = FaceLayout.GLASSES["y"] + FaceLayout.STEP_Y * (g.y + e.y)
	var gs := FaceLayout.scale_of(g)
	var gm := GlassesBuilder.build(gd, head, 0.0, gy, gs, 1.0 + FaceLayout.STEP_STRETCH * g.stretch)
	if not gm.is_empty():
		BodyBuilder.attach(head_node, gm["frame"], MaterialLib.matte(g.color), "GlassesFrame")
		var lens := BodyBuilder.attach(head_node, gm["lens"], GlassesBuilder.lens_material(float(gd.get("tint", 0.22))), "GlassesLens")
		lens.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
