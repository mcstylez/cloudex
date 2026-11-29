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
		CharacterSaveManager.save_character(d)
	field = load("res://scenes/field/CharacterField.tscn").instantiate()
	add_child(field)

func _process(_d: float) -> void:
	_f += 1
	if _f == 60:
		var w: FieldWalker = field.walkers[0]
		w.knock_over()
		field._open_card(w)
	if _f == 80:
		get_viewport().get_texture().get_image().save_png(_out)
		for e in CharacterSaveManager.list_saved():
			CharacterSaveManager.delete_character(e["uid"])
		get_tree().quit()
