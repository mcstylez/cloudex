class_name CreatorController
extends Control
## Owns the character being edited: undo/redo, autosave, save/load and routing
## edits from the UI to the data and the live preview.

const UNDO_LIMIT := 80
const FACE_SLOTS := ["eyebrows", "eyes", "nose", "mouth", "glasses", "mustache", "beard", "mole", "cheeks", "head", "tattoo", "markings", "wrinkles", "mask"]
const PAIRED_SLOTS := ["eyes", "eyebrows", "cheeks"]

@onready var preview: CharacterPreview = $Split/Preview
@onready var ui: CreatorUI = $Split/UI
@onready var split: Control = $Split

var data: CharacterData
var panel: CategoryPanel
var thumbs: ThumbnailRenderer
var _undo: Array = []
var _redo: Array = []
var _last_key := ""
var _last_time := 0.0
var _autosave_timer := Timer.new()
var _popup: PopupPanel

func _ready() -> void:
	theme = RetroTheme.get_theme()
	get_tree().auto_accept_quit = false
	data = CharacterSaveManager.load_autosave()
	if data == null:
		data = CharacterData.new()
	thumbs = ThumbnailRenderer.new()
	add_child(thumbs)
	_autosave_timer.one_shot = true
	_autosave_timer.wait_time = 0.6
	_autosave_timer.timeout.connect(func(): CharacterSaveManager.autosave(data))
	add_child(_autosave_timer)
	panel = CategoryPanel.new(ui, self, thumbs)
	preview.set_data(data)
	preview.back_pressed.connect(_on_back)
	ui.next_pressed.connect(func(): panel.next_page())
	ui.undo_pressed.connect(undo)
	ui.redo_pressed.connect(redo)
	ui.tab_selected.connect(func(i): panel.show_page(i, 0))
	ui.step_prev.connect(func(): panel.show_step(panel.step_index - 1))
	# NEXT on the last (Name) step finishes: save, cutscene, choose your character
	ui.step_next.connect(func():
		if panel.step_index >= CategoryPanel.STEPS.size() - 1:
			finish()
		else:
			panel.show_step(panel.step_index + 1))
	panel.show_page(0)
	_update_undo_buttons()
	resized.connect(_layout)
	_layout()

## Keeps the original side-by-side 48% / 52% split at any window size.
func _layout() -> void:
	var w := size.x
	preview.position = Vector2.ZERO
	preview.size = Vector2(roundf(w * 0.48), size.y)
	ui.position = Vector2(roundf(w * 0.48), 0)
	ui.size = Vector2(w - roundf(w * 0.48), size.y)

# ---------------------------------------------------------------- edits
func _begin(key := "") -> void:
	var now := Time.get_ticks_msec() / 1000.0
	if key != "" and key == _last_key and now - _last_time < 0.9:
		_last_time = now
		return
	_last_key = key
	_last_time = now
	_undo.append(data.to_dict())
	if _undo.size() > UNDO_LIMIT:
		_undo.pop_front()
	_redo.clear()

func _changed(what: String, turn_to_front := false) -> void:
	preview.set_data(data)
	if turn_to_front and what in FACE_SLOTS:
		preview.face_front()
	panel.on_data_changed(what)
	_autosave_timer.start()
	_update_undo_buttons()

func set_feature_id(slot: String, id: String) -> void:
	if data.f(slot).id == id:
		return
	_begin()
	data.f(slot).id = id
	_changed(slot, true)

func get_color(target: String) -> Color:
	match target:
		"shirt": return data.shirt_color
		"trousers": return data.trousers_color
		"shoes": return data.shoes_color
		"facial_hair": return data.f("mustache").color
		"top2": return data.f("top").color2
		"hat2": return data.f("hat").color2
		"backpack2": return data.f("backpack").color2
		"weapon2": return data.f("weapon").color2
		"bottom2": return data.f("bottom").color2
	return data.f(target).color

func set_color(target: String, c: Color) -> void:
	if get_color(target).is_equal_approx(c):
		return
	_begin()
	match target:
		"shirt": data.shirt_color = c
		"trousers": data.trousers_color = c
		"shoes": data.shoes_color = c
		"facial_hair":
			data.f("mustache").color = c
			data.f("beard").color = c
		"top2": data.f("top").color2 = c
		"hat2": data.f("hat").color2 = c
		"backpack2": data.f("backpack").color2 = c
		"weapon2": data.f("weapon").color2 = c
		"bottom2": data.f("bottom").color2 = c
		_: data.f(target).color = c
	var what := target.trim_suffix("2")
	if target == "shirt": what = "top"
	if target == "trousers": what = "bottom"
	_changed(what if what in FACE_SLOTS or what in ["hair", "top", "bottom", "hat", "backpack", "weapon", "pet"] else "body")

func adjust_feature(slot: String, action: String) -> void:
	var f := data.f(slot)
	var before := f.to_dict()
	_begin(slot + action)
	var paired := slot in PAIRED_SLOTS
	match action:
		"up": f.y += 1
		"down": f.y -= 1
		"left":
			if paired: f.spacing -= 1
			else: f.x -= 1
		"right":
			if paired: f.spacing += 1
			else: f.x += 1
		"bigger": f.scale += 1
		"smaller": f.scale -= 1
		"wider": f.stretch += 1
		"narrower": f.stretch -= 1
		"rot_cw": f.rot -= 1
		"rot_ccw": f.rot += 1
		"asym_up": f.asym += 1
		"asym_down": f.asym -= 1
		"flip": f.flip = not f.flip
		"reset": f.reset_adjustments()
	# clamp to the validated ranges
	f.load_dict(f.to_dict(), CharacterData.SLOTS[slot], f.color)
	if JSON.stringify(before) == JSON.stringify(f.to_dict()):
		if not _undo.is_empty() and _last_key == slot + action and JSON.stringify(_undo[-1]) == JSON.stringify(data.to_dict()):
			_undo.pop_back()
			_last_key = ""
		return
	_changed(slot)

func set_gender(g: String) -> void:
	if g == data.gender or not g in CharacterData.GENDERS:
		return
	_begin()
	data.gender = g
	_changed("body")

## Slider edits for a feature field (clamped to FeatureSettings.LIMITS).
func set_feature_value(slot: String, field: String, v: float) -> void:
	var f := data.f(slot)
	var lim: Array = FeatureSettings.LIMITS[field]
	v = snappedf(clampf(v, lim[0], lim[1]), 0.01)
	if is_equal_approx(v, f.get(field)):
		return
	_begin(slot + field)
	f.set(field, v)
	_changed(slot)

## Put a trait into a slot ("" clears it). Enforces the TraitSystem rules.
func set_trait(slot: int, id: String) -> void:
	if id != "" and data.traits[slot] == id:
		return
	if id != "":
		var why := TraitSystem.check(data.traits, id, slot)
		if why != "":
			panel.on_traits_changed(false, "Can't add: " + why)
			return
	_begin()
	var t := data.traits.duplicate()
	t[slot] = id
	data.traits = t
	preview.set_data(data)
	_autosave_timer.start()
	_update_undo_buttons()
	panel.on_traits_changed(id != "")

func _body_get(key: String) -> float:
	match key:
		"height": return data.height
		"width": return data.body_width
	return data.body_depth

func set_body(key: String, delta: float) -> void:
	set_body_value(key, _body_get(key) + delta)

func set_body_value(key: String, v: float) -> void:
	v = snappedf(clampf(v, -5.0, 5.0), 0.01)
	if is_equal_approx(v, _body_get(key)):
		return
	_begin("body" + key)
	match key:
		"height": data.height = v
		"width": data.body_width = v
		_: data.body_depth = v
	_changed("body")

func set_character_name(t: String) -> void:
	if t == data.character_name:
		return
	_begin("name")
	data.character_name = t.left(16)
	preview.set_data(data)
	_autosave_timer.start()
	_update_undo_buttons()

# ---------------------------------------------------------------- undo / redo
func undo() -> void:
	if _undo.is_empty():
		return
	_redo.append(data.to_dict())
	_restore(_undo.pop_back())

func redo() -> void:
	if _redo.is_empty():
		return
	_undo.append(data.to_dict())
	_restore(_redo.pop_back())

func _restore(d: Dictionary) -> void:
	data = CharacterData.from_dict(d)
	_last_key = ""
	preview.set_data(data)
	panel.on_data_changed("all")
	if panel.page().has("grid") and panel.page()["grid"]["lib"] in ["eyes", "cheeks", "hairstyles"]:
		panel.show_page(panel.cat_index, panel.page_index)
	_autosave_timer.start()
	_update_undo_buttons()

func _update_undo_buttons() -> void:
	ui.undo_btn.disabled = _undo.is_empty()
	ui.redo_btn.disabled = _redo.is_empty()

# ---------------------------------------------------------------- save / load
func profile_action(act: String) -> void:
	match act:
		"save", "build":
			var ok := CharacterSaveManager.save_character(data, preview.capture())
			CharacterSaveManager.autosave(data)
			panel.refresh_saved()
			panel.set_status(("BUILT AND SAVED!" if act == "build" else "SAVED!") if ok else "SAVE FAILED")
			if ok and act == "build":
				preview.celebrate()
		"new":
			_confirm("Start a new character?", func():
				_begin()
				data = CharacterData.new()
				_after_load())
		"random":
			_begin()
			var rng := RandomNumberGenerator.new()
			rng.randomize()
			var r := CharacterData.random(rng)
			r.uid = data.uid
			r.character_name = data.character_name
			data = r
			_after_load()
		"reset":
			_confirm("Reset everything to default?", func():
				_begin()
				var uid := data.uid
				var nm := data.character_name
				data = CharacterData.new()
				data.uid = uid
				data.character_name = nm
				_after_load())

func load_character(path: String) -> void:
	var d := CharacterSaveManager.load_file(path)
	if d == null:
		panel.set_status("LOAD FAILED")
		return
	_begin()
	data = d
	_after_load()
	panel.set_status("LOADED " + (d.character_name if d.character_name != "" else "NO NAME"))

func delete_character(uid: String) -> void:
	_confirm("Delete this character?", func():
		CharacterSaveManager.delete_character(uid)
		panel.refresh_saved())

func _after_load() -> void:
	preview.set_data(data)
	preview.face_front()
	panel.show_page(panel.cat_index, panel.page_index)
	_autosave_timer.start()
	_update_undo_buttons()

## Name step "NEXT": the character is stored with the others and we go to the field.
const FIELD_SCENE := "res://scenes/field/CharacterField.tscn"
const INTRO_SCENE := "res://scenes/cinematic/IntroCinematic.tscn"
func finish() -> void:
	CharacterSaveManager.save_character(data, preview.capture())
	CharacterSaveManager.autosave(data)
	CharacterPool.set_on_field(data.uid, true)  # new characters start on the field
	get_tree().change_scene_to_file(INTRO_SCENE)  # the intro cinematic, then the field

# ---------------------------------------------------------------- navigation
func _on_back() -> void:
	if not panel.prev_page():
		_confirm("Go to the field? (this character is not added yet)", func():
			CharacterSaveManager.autosave(data)
			get_tree().change_scene_to_file(FIELD_SCENE))

func _confirm(text: String, on_yes: Callable) -> void:
	if _popup:
		_popup.queue_free()
	_popup = PopupPanel.new()
	var vb := VBoxContainer.new()
	var l := Label.new()
	l.text = text
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vb.add_child(l)
	var hb := HBoxContainer.new()
	hb.alignment = BoxContainer.ALIGNMENT_CENTER
	for spec in [["YES", true], ["NO", false]]:
		var b := Button.new()
		b.text = spec[0]
		b.custom_minimum_size = Vector2(48, 18)
		b.focus_mode = Control.FOCUS_NONE
		var yes: bool = spec[1]
		b.pressed.connect(func():
			_popup.hide()
			if yes:
				on_yes.call())
		hb.add_child(b)
	vb.add_child(hb)
	_popup.add_child(vb)
	add_child(_popup)
	_popup.popup_centered(Vector2i(200, 50))

func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo:
		if e.ctrl_pressed and e.keycode == KEY_Z:
			if e.shift_pressed: redo()
			else: undo()
		elif e.ctrl_pressed and e.keycode == KEY_Y:
			redo()
		elif e.keycode == KEY_ESCAPE:
			_on_back()

func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST:
		CharacterSaveManager.autosave(data)
		get_tree().quit()
