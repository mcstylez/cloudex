extends Node
## Dev utility: plays the homestead and screenshots the main moments.
## godot --path . res://scenes/tests/HomesteadCapture.tscn -- out=/tmp/hs
var _out := "user://hs"
var hs: Homestead
var _f := 0
var _uid := ""
var _uid2 := ""

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("out="):
			_out = a.substr(4)
	var d := CharacterData.new()
	d.character_name = "Clean"
	d.f("hair").id = "hair_long"
	CharacterSaveManager.save_character(d)
	_uid = d.uid
	CharacterPool.set_player(d.uid)
	GameState.delete_slot("auto")
	hs = load("res://scenes/game/Homestead.tscn").instantiate()
	add_child(hs)

func _shot(n: String) -> void:
	get_viewport().get_texture().get_image().save_png("%s_%s.png" % [_out, n])

func _process(_d: float) -> void:
	_f += 1
	match _f:
		100: _shot("1_opening")
		130: hs._opening["skip"] = true
		140:
			hs.ppos = Vector2(22.4, 37.0) * hs.T
			hs._toggle_sit()
		150: _shot("2_outside")
		159:
			print("SEATED ", hs.sit.get("phase", "none"))
			hs._leave_seat()
		160:
			hs.ppos = Vector2(float(hs.CAB["x"]) + float(hs.CAB["door_x"]), float(hs.CAB["z"]) + float(hs.CAB["d"]) + 0.6) * hs.T
			hs._use_door("inside")
		240: _shot("3_inside")
		250:
			hs._open_build()
			for o in hs.state["placed"]["inside"]:
				if o["id"] == "radio":
					hs._select(o)
		260: _shot("4_build")
		270:
			hs._store(hs.sel, "house")
			for o in hs.state["placed"]["inside"]:
				if o["id"] == "fireplace":
					hs._select(o)
			hs._start_ghost({"id": "radio", "x": 0, "z": 5, "rot": 0, "from": "house"}, {})
		280: _shot("5_ghost")
		290:
			hs._place_ghost()
			hs._close_build()
			var d2 := CharacterData.new()
			d2.character_name = "Danny"
			d2.traits = PackedStringArray(["trait_ace", "trait_soldier", "", ""])
			CharacterSaveManager.save_character(d2)
			_uid2 = d2.uid
			hs.join_resident(d2.uid)
			hs._open_phone()
		300: _shot("6_phone")
		305:
			hs.phone_app = "oral"
			hs._draw_phone()
		310: _shot("7_oral")
		312:
			OralApp.active = _uid2
			OralApp.tabs = [_uid2]
			hs._draw_phone()
		320: _shot("8_profile")
		330:
			print("PLACED ", hs.state["placed"]["inside"].size(), " STORAGE ", hs.state["storage"], " AUTO ", not GameState.load_slot("auto").is_empty())
			CharacterSaveManager.delete_character(_uid)
			CharacterSaveManager.delete_character(_uid2)
			CharacterPool.forget(_uid)
			GameState.delete_slot("auto")
			get_tree().quit()
