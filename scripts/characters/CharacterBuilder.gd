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
