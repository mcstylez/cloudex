extends Node
## Headless functional test of the creator:
##   godot --headless --path . res://scenes/tests/CreatorSelfTest.tscn
## Selects every option of every category, presses every adjust button, checks
## that the data changes, round-trips save/load and builds characters without UI.

var creator
var fails := 0
var checks := 0

func ok(cond: bool, msg: String) -> void:
	checks += 1
	if not cond:
		fails += 1
		print("FAIL: ", msg)

func _ready() -> void:
	creator = load("res://scenes/creator/CharacterCreator.tscn").instantiate()
	add_child(creator)
	await get_tree().process_frame
	await get_tree().process_frame
	var ctl = creator
	var panel: CategoryPanel = ctl.panel
	# every grid option in every page
	for ci in CategoryPanel.CATEGORIES.size():
		var cat: Dictionary = CategoryPanel.CATEGORIES[ci]
		for pi in cat["pages"].size():
			panel.show_page(ci, pi)
			var pg: Dictionary = cat["pages"][pi]
			if pg.has("grid"):
				var slot: String = pg["grid"]["slot"]
				var ids := FeatureDB.ids(pg["grid"]["lib"])
				ok(ctl.ui.grid._buttons.size() == ids.size(), "%s grid has all %d buttons" % [slot, ids.size()])
				for id in ids:
					ctl.ui.grid._buttons[id].emit_signal("pressed")
					ok(ctl.data.f(slot).id == id, "select %s -> %s" % [slot, id])
					ok(ctl.ui.grid._buttons[id].button_pressed, "button highlighted %s" % id)
			if pg.has("palette"):
				var pal := FeatureDB.palette(pg["palette"]["name"])
				var c: Color = pal[pal.size() - 1]
				ctl.set_color(pg["palette"]["target"], c)
				ok(ctl.get_color(pg["palette"]["target"]).is_equal_approx(c), "colour %s" % pg["palette"]["target"])
			if pg.has("adjust"):
				var slot2: String = pg["adjust"]["slot"]
				for a in pg["adjust"]["actions"]:
					if a == "reset":
						continue
					var before := JSON.stringify(ctl.data.f(slot2).to_dict())
					ctl.ui.adjust.emit_signal("adjust", a)
					ok(before != JSON.stringify(ctl.data.f(slot2).to_dict()), "adjust %s %s changes data" % [slot2, a])
				ctl.adjust_feature(slot2, "reset")
				var f: FeatureSettings = ctl.data.f(slot2)
				ok(f.x == 0 and f.y == 0 and f.scale == 0 and f.rot == 0 and f.asym == 0, "reset %s" % slot2)
	# rebuilding (every slider move) must never bake idle-animation rotation into the rest pose
	for i in 20:
		await get_tree().process_frame
		ctl.set_feature_value("eyes", "scale", float(i % 6))
	var head_rest: Vector3 = ctl.preview.character.rig["Head"].get_meta("rest_rotation")
	ok(head_rest.is_zero_approx(), "head rest pose stays level after rebuilds (%s)" % head_rest)
	# hats on every hairstyle build without errors
	for hid in FeatureDB.ids("hairstyles"):
		ctl.set_feature_id("hair", hid)
		for hat in FeatureDB.ids("hats"):
			ctl.set_feature_id("hat", hat)
			ok(ctl.data.f("hat").id == hat, "hat %s on %s" % [hat, hid])
	# traits: 40 balanced traits, rules enforced
	ok(FeatureDB.items("traits").size() == 60, "60 traits")
	for t in FeatureDB.items("traits"):
		var st: Dictionary = t.get("stats", {})
		var bal: int = int(st.get("social", 0)) + int(st.get("drive", 0)) + int(st.get("combat", 0)) + int(st.get("looks", 0)) + int(st.get("health", 0)) - int(st.get("hunger", 0))
		ok(bal == 0, "trait %s balanced" % t["id"])
		ok(TraitIcons.icon(t["id"]) != null, "trait icon %s" % t["id"])
	ctl.panel.show_page(11, 0)
	for i in 4:
		ctl.set_trait(i, "")
	ctl.set_trait(0, "trait_gay")
	ok(ctl.data.traits[0] == "trait_gay", "trait set")
	ok(ctl.panel.trait_slot == 1, "advances to next empty slot")
	ctl.panel.trait_picker = 1
	ctl.panel.show_page(11, 0)
	ok(ctl.ui.custom_area.get_child_count() >= 3, "trait picker column shows")
	ctl.set_trait(1, "trait_bi")
	ok(ctl.data.traits[1] == "", "only one sexuality")
	ctl.set_trait(1, "trait_strong")
	ctl.set_trait(2, "trait_frail")
	ok(ctl.data.traits[2] == "", "strong/frail clash blocked")
	ctl.set_trait(2, "trait_christian")
	ctl.set_trait(3, "trait_monk")
	var tot := TraitSystem.totals(ctl.data.traits)
	ok(tot["fertility"] == -999 and tot["drive"] == 4, "totals %s" % tot)
	ok(not TraitSystem.has_flag(ctl.data.traits, "charm_immune"), "flags")
	var rt := CharacterData.from_dict(ctl.data.to_dict())
	ok(rt.traits == ctl.data.traits, "traits save/load")
	ok(CharacterData.from_dict({"traits": ["trait_gay", "trait_bi", "nope", "trait_gay"]}).traits == PackedStringArray(["trait_gay", "", "", ""]), "trait validation")
	# body
	ctl.set_body("height", 2)
	ctl.set_body("width", -1)
	ok(ctl.data.height == 2 and ctl.data.body_width == -1, "body steppers")
	# undo / redo
	var snap := JSON.stringify(ctl.data.to_dict())
	ctl.set_feature_id("eyes", "eye_round")
	ctl.undo()
	ok(JSON.stringify(ctl.data.to_dict()) == snap, "undo restores exactly")
	ctl.redo()
	ok(ctl.data.f("eyes").id == "eye_round", "redo")
	# save / load exact round trip
	ctl.set_character_name("Tester")
	ctl.adjust_feature("eyes", "up")
	ctl.adjust_feature("eyes", "rot_cw")
	ctl.adjust_feature("mouth", "wider")
	var expect := JSON.stringify(ctl.data.to_dict())
	ok(CharacterSaveManager.save_character(ctl.data), "save")
	var path: String = CharacterSaveManager.DIR + ctl.data.uid + ".json"
	var loaded := CharacterSaveManager.load_file(path)
	var d1: Dictionary = ctl.data.to_dict()
	var d2: Dictionary = loaded.to_dict()
	d1.erase("modified")
	d2.erase("modified")
	ok(JSON.stringify(d1) == JSON.stringify(d2), "save/load round trip is exact")
	ctl.profile_action("random")
	ctl.load_character(path)
	var d3: Dictionary = ctl.data.to_dict()
	d3.erase("modified")
	ok(JSON.stringify(d3) == JSON.stringify(d1), "load into creator is exact")
	ok(CharacterSaveManager.list_saved().size() >= 1, "listed in library")
	# validation of bad data
	var bad := CharacterData.from_dict({"features": {"eyes": {"id": "nope", "y": 999}}, "body": {"height": 50}})
	ok(bad.f("eyes").id == FeatureDB.default_id("eyes") and bad.f("eyes").y == 12 and bad.height == 5, "validation clamps/falls back")
	# standalone characters without the creator
	for i in 30:
		var rng := RandomNumberGenerator.new()
		rng.seed = i
		var ch := CharacterBuilder.build(CharacterData.random(rng))
		add_child(ch)
		ok(ch.rig.size() == MiiCharacter.JOINTS.size(), "standalone rig %d" % i)
	CharacterSaveManager.delete_character(ctl.data.uid)
	print("SELFTEST checks=%d fails=%d" % [checks, fails])
	get_tree().quit(1 if fails > 0 else 0)
