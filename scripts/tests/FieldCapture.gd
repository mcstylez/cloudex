extends Node
## Dev utility: saves a few random characters, opens the field, taps one and
## screenshots. args: out=path
var _f := 0
var _out := "user://field.png"
var field

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("out="):
			_out = a.substr(4)
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	for i in 7:
		var d := CharacterData.random(rng)
		d.character_name = ["Bea", "Otto", "Juno", "Raj", "Mia", "Leo", "Ivy"][i]
		d.traits = TraitSystem.sanitize(["trait_bi", "trait_chef", "trait_genius", "trait_sikh"] if i == 0 else ["trait_ace", "trait_soldier"])
		d.f("pet").id = ["pet_cat", "pet_dog", "pet_bunny", "pet_duck", "pet_none", "pet_cat", "pet_none"][i]
		d.f("weapon").id = ["weapon_none", "weapon_blaster", "weapon_none", "weapon_wand", "weapon_sword", "weapon_none", "weapon_water"][i]
		d.f("backpack").id = ["pack_none", "pack_jet", "pack_teddy", "pack_none", "pack_wings", "pack_school", "pack_none"][i]
		CharacterSaveManager.save_character(d)
	field = load("res://scenes/field/CharacterField.tscn").instantiate()
	add_child(field)

func _process(_d: float) -> void:
	_f += 1
	if _f == 130:
		for a in OS.get_cmdline_user_args():
			if a.begins_with("close="):  # look at one walker from close up
				var ww: FieldWalker = field.walkers[int(a.substr(6))]
				var hp: Vector3 = ww.character.rig["Head"].global_position
				field.camera.look_at_from_position(hp + Vector3(0.6, 1.2, 3.2), hp)
				field.camera.fov = 35
				for w2 in field.walkers:
					w2._speed = 0.0
	if _f == 139:
		get_viewport().get_texture().get_image().save_png(_out.replace(".png", "_a.png"))
		for ww in field.walkers:
			print("W ", ww.data.character_name, " ", ww.character.position, " ", ww._state, " eyes=", ww.data.f("eyes").id, " glasses=", ww.data.f("glasses").id, " mask=", ww.data.f("mask").id, " head=", ww.data.f("head").id)
	if _f == 140:
		var w: FieldWalker = field.walkers[0]
		w.knock_over()
		field._open_card(w)
	if _f == 152 and OS.get_cmdline_user_args().has("fallcam"):
		var wf: FieldWalker = field.walkers[0]
		var hp2: Vector3 = wf.character.rig["Head"].global_position
		field.camera.look_at_from_position(hp2 + Vector3(2.6, 2.2, 2.6), hp2)
		field.card.visible = false
	if _f == 150 and OS.get_cmdline_user_args().has("mgr"):
		CharacterPool.set_on_field(field.walkers[1].data.uid, false)
		field._open_manager()
		field._mgr_search.text = ""
	if _f == 155 and OS.get_cmdline_user_args().has("select"):
		var sel := CharacterSelect.new()
		add_child(sel)
	if _f == 160:
		get_viewport().get_texture().get_image().save_png(_out)
		for e in CharacterSaveManager.list_saved():
			CharacterSaveManager.delete_character(e["uid"])
		get_tree().quit()
