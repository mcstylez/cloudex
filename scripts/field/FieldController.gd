class_name FieldController
extends Node3D
## The field: every character on the field wanders about (they make up the
## game's character pool, see CharacterPool). Tap/click one and it falls over,
## and an overview card opens (EDIT, TO SAVES). CHARACTERS opens the manager:
## every saved character (unlimited), searchable, each can be put on the field,
## returned to the saves, edited or deleted.

const CREATOR_SCENE := "res://scenes/creator/CharacterCreator.tscn"
const AREA := Rect2(-6.5, -4.5, 13, 9)

var camera := Camera3D.new()
var walkers: Array = []
var ui := CanvasLayer.new()
var card: PanelContainer
var _selected: FieldWalker
var pool_label: Label
var manager: PanelContainer
var _mgr_list := VBoxContainer.new()
var _mgr_search := AeroUI.search_box()
var _confirm_delete := ""

func _ready() -> void:
	_build_world()
	_build_ui()
	respawn()

## (Re)spawns everyone who is on the field.
func respawn() -> void:
	for w in walkers:
		if is_instance_valid(w.pet):
			w.pet.queue_free()
		w.character.queue_free()
	walkers.clear()
	card.visible = false
	var i := 0
	for e in CharacterPool.field_entries():
		var d := CharacterSaveManager.load_file(e["path"])
		if d == null:
			continue
		_spawn(d, i)
		i += 1
	if pool_label:
		pool_label.text = "POOL: %d" % walkers.size()
	if walkers.is_empty():
		_show_message("Nobody on the field. Press CHARACTERS to put someone here, or NEW CHARACTER to make someone.")

func _build_world() -> void:
	camera.projection = Camera3D.PROJECTION_PERSPECTIVE
	# a lowish angle so faces (not the tops of heads) face the camera
	camera.fov = 40
	camera.position = Vector3(0, 6.5, 15.5)
	add_child(camera)
	camera.look_at(Vector3(0, 1.2, -0.3))
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, -30, 0)
	sun.light_energy = 0.75
	sun.shadow_enabled = false
	add_child(sun)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color("bfe9ff")
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color.WHITE
	env.environment.ambient_light_energy = 0.55
	add_child(env)
	# grassy ground with a soft speckled texture
	var cv := PixelCanvas.new(64, 64, Color("8fdc7a"), 2)
	for k in 600:
		var x := PixelCanvas.hash_f(k, 1) * 64.0
		var y := PixelCanvas.hash_f(k, 2) * 64.0
		var c := Color("7fd06a") if k % 3 else Color("a8ea92")
		cv.ellipse(x, y, 0.6 + PixelCanvas.hash_f(k, 3), 0.4 + PixelCanvas.hash_f(k, 4) * 0.5, c)
	var mat := StandardMaterial3D.new()
	mat.albedo_texture = cv.texture()
	mat.uv1_scale = Vector3(6, 6, 1)
	mat.roughness = 1.0
	mat.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
	mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	var ground := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(60, 60)
	ground.mesh = pm
	ground.material_override = mat
	add_child(ground)

func _spawn(d: CharacterData, i: int) -> void:
	var ch := CharacterBuilder.build(d, false)
	add_child(ch)
	ch.position = Vector3(randf_range(AREA.position.x, AREA.end.x), 0, randf_range(AREA.position.y, AREA.end.y))
	ch.scale = Vector3.ONE * 0.8
	# click target
	var body := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.85
	cap.height = 3.6
	shape.shape = cap
	shape.position = Vector3(0, 1.8, 0)
	body.add_child(shape)
	ch.add_child(body)
	var w := FieldWalker.new()
	w.name = "Walker"
	ch.add_child(w)
	w.setup(ch, d, AREA, i * 7919 + 13, camera.global_position)
	# pets walk on their own: move them out of the character into the world
	var pet := ch.get_node_or_null("Pet")
	if pet:
		var gt: Transform3D = pet.global_transform
		ch.remove_child(pet)
		add_child(pet)
		pet.global_transform = gt
		pet.set_meta("follow", true)
		w.pet = pet
	body.set_meta("walker", w)
	walkers.append(w)

func _unhandled_input(e: InputEvent) -> void:
	var pos := Vector2(-1, -1)
	if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
		pos = e.position
	elif e is InputEventScreenTouch and e.pressed:
		pos = e.position
	if pos.x < 0.0:
		return
	var from := camera.project_ray_origin(pos)
	var to := from + camera.project_ray_normal(pos) * 100.0
	var hit := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, to))
	if hit.is_empty() or not hit["collider"].has_meta("walker"):
		return
	var w: FieldWalker = hit["collider"].get_meta("walker")
	w.knock_over()
	_open_card(w)

# ---------------------------------------------------------------- UI
func _build_ui() -> void:
	add_child(ui)
	var root := Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.theme = RetroTheme.get_theme()
	ui.add_child(root)
	var bar := HBoxContainer.new()
	bar.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	bar.offset_left = 8
	bar.offset_right = -8
	bar.offset_top = 8
	bar.add_theme_constant_override("separation", 6)
	root.add_child(bar)
	var title := Label.new()
	title.text = "THE FIELD"
	title.add_theme_stylebox_override("normal", RetroTheme.plaque())
	title.add_theme_color_override("font_color", RetroTheme.BEIGE_LIGHT)
	bar.add_child(title)
	var hint := Label.new()
	hint.text = "tap someone!"
	hint.add_theme_color_override("font_color", Color("0b5a8e"))
	hint.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bar.add_child(hint)
	var start := Button.new()
	start.text = "START GAME"
	start.tooltip_text = "Coming soon!"
	start.focus_mode = Control.FOCUS_NONE
	start.add_theme_stylebox_override("normal", RetroTheme.gold_box())
	start.add_theme_stylebox_override("hover", RetroTheme.gold_box())
	for _k in ["font_color", "font_hover_color", "font_pressed_color", "font_hover_pressed_color"]:
		start.add_theme_color_override(_k, RetroTheme.ON_COLOR)
	start.add_theme_stylebox_override("pressed", RetroTheme.gold_box_pressed())
	# The game itself isn't built yet, so this button intentionally does nothing.
	bar.add_child(start)
	pool_label = Label.new()
	pool_label.tooltip_text = "Everyone on the field is in the game's character pool"
	pool_label.add_theme_color_override("font_color", Color("0b5a8e"))
	bar.add_child(pool_label)
	bar.add_child(AeroUI.button("CHARACTERS", "blue", func(): _open_manager()))
	var new_btn := Button.new()
	new_btn.text = "NEW CHARACTER"
	new_btn.focus_mode = Control.FOCUS_NONE
	new_btn.add_theme_stylebox_override("normal", RetroTheme.button_normal())
	new_btn.add_theme_stylebox_override("hover", RetroTheme.button_hover())
	new_btn.add_theme_stylebox_override("pressed", RetroTheme.button_pressed())
	new_btn.pressed.connect(func(): _edit(CharacterData.new()))
	bar.add_child(new_btn)
	card = PanelContainer.new()
	card.add_theme_stylebox_override("panel", RetroTheme.bevel_box(RetroTheme.BEIGE, RetroTheme.BEIGE_LIGHT, RetroTheme.BEIGE_SHADE, RetroTheme.BORDER, false, 8))
	card.set_anchors_and_offsets_preset(Control.PRESET_CENTER_RIGHT)
	card.offset_left = -236
	card.offset_right = -10
	card.offset_top = -140
	card.offset_bottom = 140
	card.visible = false
	root.add_child(card)
	_build_manager(root)

# ---------------------------------------------------------------- manager
func _build_manager(root: Control) -> void:
	manager = AeroUI.glass_panel(10)
	manager.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	manager.offset_left = 40
	manager.offset_right = -40
	manager.offset_top = 40
	manager.offset_bottom = -16
	manager.visible = false
	root.add_child(manager)
	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 6)
	manager.add_child(vb)
	var head := HBoxContainer.new()
	var t := AeroUI.plaque("YOUR CHARACTERS")
	t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(t)
	head.add_child(AeroUI.button("DONE", "green", func(): manager.visible = false; respawn()))
	vb.add_child(head)
	_mgr_search.text_changed.connect(func(_t): _fill_manager())
	vb.add_child(_mgr_search)
	var sc := ScrollContainer.new()
	sc.size_flags_vertical = Control.SIZE_EXPAND_FILL
	sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_mgr_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_mgr_list.add_theme_constant_override("separation", 4)
	sc.add_child(_mgr_list)
	vb.add_child(sc)

func _open_manager() -> void:
	card.visible = false
	_confirm_delete = ""
	manager.visible = true
	_fill_manager()

func _fill_manager() -> void:
	for c in _mgr_list.get_children():
		_mgr_list.remove_child(c)
		c.queue_free()
	var all := CharacterSaveManager.list_saved()
	var shown := CharacterPool.search(all, _mgr_search.text)
	var n_field := 0
	for e in all:
		if CharacterPool.on_field(e["uid"]):
			n_field += 1
	var sum := Label.new()
	sum.text = "%d saved  -  %d on the field (the game's character pool)  -  %d in saves" % [all.size(), n_field, all.size() - n_field]
	sum.add_theme_font_size_override("font_size", 10)
	_mgr_list.add_child(sum)
	if shown.is_empty():
		var l := Label.new()
		l.text = "No characters match." if not all.is_empty() else "No saved characters yet."
		_mgr_list.add_child(l)
	for e in shown:
		var uid: String = e["uid"]
		var on := CharacterPool.on_field(uid)
		var row := PanelContainer.new()
		row.add_theme_stylebox_override("panel", RetroTheme.button_normal())
		var hb := HBoxContainer.new()
		hb.add_theme_constant_override("separation", 6)
		row.add_child(hb)
		hb.add_child(AeroUI.thumb(e["thumb"], 30))
		var name_l := Label.new()
		var nm := String(e["name"]) if String(e["name"]) != "" else "NO NAME"
		name_l.text = nm + ("   (YOU)" if CharacterPool.player_uid() == uid else "")
		name_l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		name_l.clip_text = true
		hb.add_child(name_l)
		var st := Label.new()
		st.text = "ON FIELD" if on else "IN SAVES"
		st.add_theme_color_override("font_color", Color("1e9440") if on else Color("5a7a90"))
		st.custom_minimum_size = Vector2(64, 0)
		hb.add_child(st)
		hb.add_child(AeroUI.button("TO SAVES" if on else "PUT ON FIELD", "white" if on else "blue", func():
			CharacterPool.set_on_field(uid, not on)
			_fill_manager()))
		hb.add_child(AeroUI.button("EDIT", "white", func(): _edit(CharacterSaveManager.load_file(e["path"]))))
		var del := AeroUI.button("SURE?" if _confirm_delete == uid else "DELETE", "red", func():
			if _confirm_delete == uid:
				CharacterSaveManager.delete_character(uid)
				CharacterPool.forget(uid)
				_confirm_delete = ""
			else:
				_confirm_delete = uid
			_fill_manager())
		hb.add_child(del)
		_mgr_list.add_child(row)

func _show_message(text: String) -> void:
	for c in card.get_children():
		c.queue_free()
	var l := Label.new()
	l.text = text
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	card.add_child(l)
	card.visible = true

func _open_card(w: FieldWalker) -> void:
	_selected = w
	for c in card.get_children():
		card.remove_child(c)
		c.queue_free()
	var d := w.data
	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 4)
	card.add_child(vb)
	var name_l := Label.new()
	name_l.text = (d.character_name if d.character_name != "" else "NO NAME") + ("  (YOU)" if CharacterPool.player_uid() == d.uid else "")
	name_l.add_theme_stylebox_override("normal", RetroTheme.plaque())
	name_l.add_theme_color_override("font_color", RetroTheme.BEIGE_LIGHT)
	name_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vb.add_child(name_l)
	var top := FeatureDB.get_def("tops", d.f("top").id)
	var info := Label.new()
	var lines := ["%s, wearing: %s" % [d.gender.capitalize(), top.get("name", "?")]]
	var hat := FeatureDB.get_def("hats", d.f("hat").id)
	lines.append(("Hat: " + String(hat.get("name", ""))) if hat.get("kind", "none") != "none" else "Hair: " + String(FeatureDB.get_def("hairstyles", d.f("hair").id).get("name", "?")))
	for spec in ([["pet", "pets", "Pet"], ["weapon", "weapons", "Carries"]] if CharacterBuilder.GEAR_ENABLED else []):
		var gd := FeatureDB.get_def(spec[1], d.f(spec[0]).id)
		if gd.get("kind", "none") != "none":
			lines.append("%s: %s" % [spec[2], gd.get("name", "")])
	info.text = "\n".join(lines)
	info.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	vb.add_child(info)
	var any := false
	for id in d.traits:
		if id == "":
			continue
		any = true
		var t := TraitSystem.def(id)
		var row := HBoxContainer.new()
		var ic := TextureRect.new()
		ic.texture = TraitIcons.icon(id, 20)
		row.add_child(ic)
		var tl := Label.new()
		tl.text = String(t["name"])
		tl.tooltip_text = t["desc"]
		tl.mouse_filter = Control.MOUSE_FILTER_PASS
		row.add_child(tl)
		vb.add_child(row)
	if not any:
		var nt := Label.new()
		nt.text = "No traits yet."
		vb.add_child(nt)
	var tot := TraitSystem.totals(d.traits)
	var grid := GridContainer.new()
	grid.columns = 2
	for st in ["social", "drive", "combat", "looks", "hunger", "health"]:
		var l := Label.new()
		l.text = "%s %s%d" % [st.to_upper(), "+" if tot[st] > 0 else "", tot[st]]
		l.custom_minimum_size = Vector2(96, 0)
		grid.add_child(l)
	vb.add_child(grid)
	if TraitSystem.has_flag(d.traits, "charm_immune"):
		var ci := Label.new()
		ci.text = "Cannot be charmed."
		ci.add_theme_color_override("font_color", Color("0b6aa8"))
		vb.add_child(ci)
	var spacer := Control.new()
	spacer.size_flags_vertical = Control.SIZE_EXPAND_FILL
	vb.add_child(spacer)
	var row2 := HBoxContainer.new()
	var edit := Button.new()
	edit.text = "EDIT"
	edit.focus_mode = Control.FOCUS_NONE
	edit.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	edit.add_theme_stylebox_override("normal", RetroTheme.gold_box())
	edit.add_theme_stylebox_override("hover", RetroTheme.gold_box())
	for _k in ["font_color", "font_hover_color", "font_pressed_color", "font_hover_pressed_color"]:
		edit.add_theme_color_override(_k, RetroTheme.ON_COLOR)
	edit.pressed.connect(func(): _edit(d))
	row2.add_child(edit)
	row2.add_child(AeroUI.button("TO SAVES", "white", func():
		CharacterPool.set_on_field(d.uid, false)
		respawn()))
	var close := Button.new()
	close.text = "CLOSE"
	close.focus_mode = Control.FOCUS_NONE
	close.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	close.pressed.connect(func(): card.visible = false)
	row2.add_child(close)
	vb.add_child(row2)
	card.visible = true

## Hand a character to the creator (it opens the autosave) and switch scenes.
func _edit(d: CharacterData) -> void:
	CharacterSaveManager.autosave(d)
	get_tree().change_scene_to_file(CREATOR_SCENE)
