class_name CategoryPanel
extends RefCounted
## Category/page definitions and the logic that fills CreatorUI for each page.
## Adding a new category = adding an entry to CATEGORIES (+ a library JSON).

const PAIRED := ["up", "down", "left", "right", "bigger", "smaller", "wider", "narrower", "rot_ccw", "rot_cw", "asym_up", "asym_down", "reset"]
const SINGLE := ["up", "down", "left", "right", "bigger", "smaller", "wider", "narrower", "rot_ccw", "rot_cw", "reset"]
const C1 := Color("f2a33a")
const C2 := Color("6cc04a")
const C3 := Color("4aa8e0")
const C4 := Color("e06a8a")
const C5 := Color("a07ad8")

## sliders: [label, FeatureSettings field]. No movement buttons; sliders only.
const PAIRED_SLIDERS := [["SIZE", "scale"], ["WIDTH", "stretch"], ["UP/DOWN", "y"], ["SPACING", "spacing"], ["ROTATE", "rot"], ["LOPSIDED", "asym"]]
const SINGLE_SLIDERS := [["SIZE", "scale"], ["WIDTH", "stretch"], ["UP/DOWN", "y"], ["LEFT/RIGHT", "x"], ["ROTATE", "rot"]]
const BASIC_SLIDERS := [["SIZE", "scale"], ["WIDTH", "stretch"], ["UP/DOWN", "y"]]
const MOLE_SLIDERS := [["SIZE", "scale"], ["UP/DOWN", "y"], ["LEFT/RIGHT", "x"]]
const CHEEK_SLIDERS := [["SIZE", "scale"], ["UP/DOWN", "y"], ["SPACING", "spacing"]]

const CATEGORIES := [
	{"id": "body", "name": "BODY", "tab": "body", "pages": [
		{"name": "Build", "color": C1, "custom": "build"}]},
	{"id": "face", "name": "FACE SHAPE", "tab": "face", "pages": [
		{"name": "Shape", "color": C1, "grid": {"lib": "head_shapes", "slot": "head", "size": Vector2(34, 36)}, "palette": {"name": "skin", "target": "head"}}]},
	{"id": "hair", "name": "HAIR", "tab": "hair", "pages": [
		{"name": "Style", "color": C1, "grid": {"lib": "hairstyles", "slot": "hair", "size": Vector2(44, 38)}, "palette": {"name": "hair", "target": "hair"}, "adjust": {"slot": "hair", "actions": ["flip", "reset"]}}]},
	{"id": "eyebrows", "name": "EYEBROWS", "tab": "brow", "pages": [
		{"name": "Type", "color": C1, "grid": {"lib": "eyebrows", "slot": "eyebrows", "size": Vector2(38, 24)}, "palette": {"name": "hair", "target": "eyebrows"}, "adjust": {"slot": "eyebrows", "actions": ["reset"]}, "sliders": PAIRED_SLIDERS}]},
	{"id": "eyes", "name": "EYES", "tab": "eye", "pages": [
		{"name": "Type", "color": C1, "grid": {"lib": "eyes", "slot": "eyes", "size": Vector2(38, 30)}, "palette": {"name": "eyes", "target": "eyes"}, "adjust": {"slot": "eyes", "actions": ["reset"]}, "sliders": PAIRED_SLIDERS}]},
	{"id": "nose", "name": "NOSE", "tab": "nose", "pages": [
		{"name": "Type", "color": C1, "grid": {"lib": "noses", "slot": "nose", "size": Vector2(34, 30)}, "adjust": {"slot": "nose", "actions": ["reset"]}, "sliders": SINGLE_SLIDERS}]},
	{"id": "mouth", "name": "MOUTH", "tab": "mouth", "pages": [
		{"name": "Type", "color": C1, "grid": {"lib": "mouths", "slot": "mouth", "size": Vector2(40, 26)}, "palette": {"name": "lips", "target": "mouth"}, "adjust": {"slot": "mouth", "actions": ["reset"]}, "sliders": SINGLE_SLIDERS}]},
	{"id": "clothes", "name": "CLOTHES", "tab": "shirt", "pages": [
		{"name": "Top", "color": C1, "grid": {"lib": "tops", "slot": "top", "size": Vector2(40, 34)}, "palette": {"name": "clothing", "target": "top"}, "palette2": {"name": "clothing", "target": "top2"}},
		{"name": "Bottom", "color": C2, "grid": {"lib": "bottoms", "slot": "bottom", "size": Vector2(40, 34)}, "palette": {"name": "trousers", "target": "bottom"}, "palette2": {"name": "clothing", "target": "bottom2"}},
		{"name": "Hem", "color": C3, "custom": "swatch_page", "palette": {"name": "shoes", "target": "shoes"}}]},
	{"id": "extras", "name": "ACCESSORIES", "tab": "glasses", "pages": [
		{"name": "Hat", "color": C5, "grid": {"lib": "hats", "slot": "hat", "size": Vector2(44, 34)}, "palette": {"name": "hats", "target": "hat"}, "palette2": {"name": "hats", "target": "hat2"}, "adjust": {"slot": "hat", "actions": ["reset"]}, "sliders": [["SIZE", "scale"], ["UP/DOWN", "y"]]},
		{"name": "Glasses", "color": C1, "grid": {"lib": "glasses", "slot": "glasses", "size": Vector2(70, 28)}, "palette": {"name": "glasses", "target": "glasses"}, "adjust": {"slot": "glasses", "actions": ["reset"]}, "sliders": BASIC_SLIDERS},
		{"name": "Tache", "color": C2, "grid": {"lib": "mustaches", "slot": "mustache", "size": Vector2(46, 24)}, "palette": {"name": "hair", "target": "facial_hair"}, "adjust": {"slot": "mustache", "actions": ["reset"]}, "sliders": BASIC_SLIDERS},
		{"name": "Beard", "color": C3, "grid": {"lib": "beards", "slot": "beard", "size": Vector2(40, 32)}, "palette": {"name": "hair", "target": "facial_hair"}, "adjust": {"slot": "beard", "actions": ["reset"]}, "sliders": BASIC_SLIDERS},
		{"name": "Mole", "color": C4, "grid": {"lib": "moles", "slot": "mole", "size": Vector2(34, 30)}, "adjust": {"slot": "mole", "actions": ["reset"]}, "sliders": MOLE_SLIDERS},
		{"name": "Cheek", "color": C5, "grid": {"lib": "cheeks", "slot": "cheeks", "size": Vector2(34, 30)}, "adjust": {"slot": "cheeks", "actions": ["reset"]}, "sliders": CHEEK_SLIDERS}]},
	{"id": "build", "name": "BUILD", "tab": "disk", "pages": [
		{"name": "Build", "color": C1, "custom": "profile"}]},
]

const STEPS := [
	{"name": "STEP 1: BODY", "cats": [0, 1, 2, 3, 4, 5, 6]},
	{"name": "STEP 2: CLOTHES & EXTRAS", "cats": [7, 8]},
	{"name": "STEP 3: BUILD", "cats": [9]},
]

var ui: CreatorUI
var ctl  # CreatorController (untyped to avoid a cyclic class reference)
var cat_index := 0
var page_index := 0
var step_index := -1
var thumbs: ThumbnailRenderer
var _hair_thumb_key := ""
var _steppers := {}
var _feature_sliders := {}
var _name_edit: LineEdit
var _saved_box: GridContainer
var _status: Label

func _init(p_ui: CreatorUI, p_ctl, p_thumbs: ThumbnailRenderer) -> void:
	ui = p_ui
	ctl = p_ctl
	thumbs = p_thumbs
	thumbs.thumbnail_ready.connect(_on_thumb)
	ui.grid.option_selected.connect(_on_option)
	ui.palette.color_picked.connect(_on_color)
	ui.palette2.color_picked.connect(_on_color2)
	ui.adjust.adjust.connect(_on_adjust)
	ui.strip.page_selected.connect(func(i): show_page(cat_index, i))

func category() -> Dictionary:
	return CATEGORIES[cat_index]

func page() -> Dictionary:
	return category()["pages"][page_index]

func show_page(ci: int, pi := 0) -> void:
	cat_index = clampi(ci, 0, CATEGORIES.size() - 1)
	page_index = clampi(pi, 0, category()["pages"].size() - 1)
	var cat := category()
	var pg := page()
	var si := step_of(cat_index)
	if si != step_index:
		step_index = si
		var defs := []
		for ci2 in STEPS[si]["cats"]:
			defs.append(CATEGORIES[ci2])
		ui.build_tabs(defs, STEPS[si]["cats"])
		ui.set_step(STEPS[si]["name"], si > 0, si < STEPS.size() - 1)
	ui.select_tab(cat_index)
	ui.header.text = cat["name"]
	ui.page_label.text = pg["name"].to_upper() if cat["pages"].size() > 1 else ""
	var names := []
	var colors := []
	for p in cat["pages"]:
		names.append(p["name"])
		colors.append(p["color"])
	ui.strip.set_pages(names, colors)
	ui.strip.set_current(page_index)
	ui.clear_custom()
	_steppers.clear()
	if pg.has("grid"):
		ui.show_grid(true)
		_fill_grid(pg["grid"])
	else:
		ui.show_grid(false)
		match pg.get("custom", ""):
			"build":
				_build_body_page()
			"swatch_page":
				_build_swatch_page(pg)
			"profile":
				_build_profile_page()
	ui.set_lower(pg.has("palette") and pg.get("custom", "") != "swatch_page", pg.has("adjust"))
	if pg.has("palette"):
		ui.palette.set_colors(FeatureDB.palette(pg["palette"]["name"]), 12)
	_update_palette2()
	if pg.has("adjust"):
		ui.adjust.set_actions(pg["adjust"]["actions"])
	_build_feature_sliders(pg)
	refresh_selection(true)

static func step_of(ci: int) -> int:
	for i in STEPS.size():
		if ci in STEPS[i]["cats"]:
			return i
	return 0

func show_step(si: int) -> void:
	si = clampi(si, 0, STEPS.size() - 1)
	show_page(STEPS[si]["cats"][0], 0)

func next_page() -> void:
	if page_index + 1 < category()["pages"].size():
		show_page(cat_index, page_index + 1)
	elif cat_index + 1 < CATEGORIES.size():
		show_page(cat_index + 1, 0)

func prev_page() -> bool:
	if page_index > 0:
		show_page(cat_index, page_index - 1)
		return true
	if cat_index > 0:
		show_page(cat_index - 1, CATEGORIES[cat_index - 1]["pages"].size() - 1)
		return true
	return false

# ---------------------------------------------------------------- grids
func _fill_grid(g: Dictionary) -> void:
	var lib: String = g["lib"]
	var items := []
	var d: CharacterData = ctl.data
	for it in FeatureDB.items(lib):
		var id: String = it["id"]
		var icon: Texture2D = null
		match lib:
			"head_shapes":
				icon = Icons.face_shape(id)
			"eyes":
				icon = Icons.feature("eyes", id, d.f("eyes").color, false, Vector2i(44, 24))
			"eyebrows":
				icon = Icons.feature("eyebrows", id, Color.BLACK, true, Vector2i(40, 20))
			"noses":
				icon = Icons.feature("noses", id, Color.BLACK, true, Vector2i(30, 26))
			"mouths":
				icon = Icons.feature("mouths", id, Color.BLACK, false, Vector2i(42, 24))
			"glasses":
				icon = Icons.feature("glasses", id, Color.BLACK, false, Vector2i(56, 22))
			"mustaches":
				icon = Icons.feature("mustaches", id, Color.BLACK, true, Vector2i(42, 18))
			"beards":
				icon = Icons.feature("beards", id, Color.BLACK, true, Vector2i(30, 24))
			"cheeks":
				icon = Icons.cheeks(id, d.skin_color)
			"moles":
				icon = Icons.mole(id)
			"hats":
				icon = Icons.hat(it, d.f("hat").color, d.f("hat").color2)
			"tops":
				icon = ClothingArt.icon(it, true, d.f("top").color, d.f("top").color2, d.skin_color)
			"bottoms":
				icon = ClothingArt.icon(it, false, d.f("bottom").color, d.f("bottom").color2, d.skin_color)
		if icon != null and icon.get_width() <= 3 and lib != "moles":
			icon = null  # empty art ("None") -> the button shows its name instead
		items.append({"id": id, "icon": icon, "tooltip": it.get("name", id)})
	ui.grid.set_items(items, g.get("size", Vector2(38, 32)))
	if lib == "hairstyles":
		_request_hair_thumbs()

func _request_hair_thumbs(force := true) -> void:
	var d: CharacterData = ctl.data
	var key := "%s|%s|%s|%s" % [d.f("head").id, d.f("hair").color.to_html(), d.skin_color.to_html(), d.f("hair").flip]
	if not force and key == _hair_thumb_key:
		return
	_hair_thumb_key = key
	thumbs.clear_queue()
	for id in FeatureDB.ids("hairstyles"):
		var td := CharacterData.new()
		td.f("head").id = d.f("head").id
		td.f("head").color = d.skin_color
		td.f("hair").id = id
		td.f("hair").color = d.f("hair").color
		td.f("hair").flip = d.f("hair").flip
		td.f("eyebrows").color = d.f("eyebrows").color
		thumbs.request(_hair_thumb_key + "#" + id, td)

func _on_thumb(key: String, tex: Texture2D) -> void:
	var parts := key.split("#")
	if parts.size() == 2 and parts[0] == _hair_thumb_key and page().get("grid", {}).get("lib", "") == "hairstyles":
		ui.grid.set_icon(parts[1], tex)

func _on_option(id: String) -> void:
	var slot: String = page()["grid"]["slot"]
	ctl.set_feature_id(slot, id)

## The trim palette only shows for styles that have a secondary colour.
func _update_palette2() -> void:
	var pg := page()
	var show := false
	if pg.has("palette2"):
		var def := FeatureDB.get_def(pg["grid"]["lib"], ctl.data.f(pg["grid"]["slot"]).id)
		show = bool(def.get("secondary", false))
		if show and ui.palette2.get_child_count() == 0:
			ui.palette2.set_colors(FeatureDB.palette(pg["palette2"]["name"]), 12)
		ui.palette2_label.text = "TRIM COLOUR"
	ui.set_palette2(show)
	if show:
		ui.palette2.set_selected(ctl.get_color(pg["palette2"]["target"]))

func _on_color2(c: Color) -> void:
	ctl.set_color(page()["palette2"]["target"], c)

func _on_color(c: Color) -> void:
	ctl.set_color(page()["palette"]["target"], c)

func _on_adjust(action: String) -> void:
	ctl.adjust_feature(page()["adjust"]["slot"], action)

## Re-sync widget states with the current data (after edits, undo or load).
func refresh_selection(scroll := false) -> void:
	var pg := page()
	var d: CharacterData = ctl.data
	if pg.has("grid"):
		ui.grid.set_selected(d.f(pg["grid"]["slot"]).id, scroll)
	if pg.has("palette"):
		ui.palette.set_selected(ctl.get_color(pg["palette"]["target"]))
	for k in _feature_sliders:
		var fs: FeatureSettings = d.f(pg["adjust"]["slot"])
		_feature_sliders[k].set_value(fs.get(k))
	for k in _steppers:
		_steppers[k].set_value(d.height if k == "height" else (d.body_width if k == "width" else d.body_depth))
	if _name_edit and _name_edit.text != d.character_name:
		_name_edit.text = d.character_name

## Some icons depend on colours (eye colour, skin, hair) -> rebuild after colour edits.
func on_data_changed(what: String) -> void:
	var lib: String = page().get("grid", {}).get("lib", "")
	if lib in ["tops", "bottoms", "hats"]:
		_update_palette2()
	if (what == "eyes" and lib == "eyes") or (what == "head" and lib == "cheeks") or (what in ["top", "head"] and lib == "tops") or (what == "bottom" and lib == "bottoms") or (what == "hat" and lib == "hats"):
		_fill_grid(page()["grid"])
	elif lib == "hairstyles" and what in ["hair", "head", "all"]:
		_request_hair_thumbs(false)
	refresh_selection()

func _build_feature_sliders(pg: Dictionary) -> void:
	for c in ui.sliders.get_children():
		ui.sliders.remove_child(c)
		c.queue_free()
	_feature_sliders.clear()
	ui.sliders.visible = pg.has("sliders")
	if not pg.has("sliders"):
		return
	var slot: String = pg["adjust"]["slot"]
	for spec in pg["sliders"]:
		var field: String = spec[1]
		var st := Stepper.new(spec[0])
		var lim: Array = FeatureSettings.LIMITS[field]
		st.min_value = lim[0]
		st.max_value = lim[1]
		st.compact()
		st.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		st.value_set.connect(func(v): ctl.set_feature_value(slot, field, v))
		ui.sliders.add_child(st)
		_feature_sliders[field] = st

# ---------------------------------------------------------------- custom pages
func _section(text: String) -> Label:
	var l := Label.new()
	l.text = text
	ui.custom_area.add_child(l)
	return l

func _build_body_page() -> void:
	_section("BODY SHAPE")
	for spec in [["height", "HEIGHT"], ["width", "WIDTH"], ["depth", "BACK WIDTH"]]:
		var s := Stepper.new(spec[1])
		var k: String = spec[0]
		s.value_set.connect(func(v): ctl.set_body_value(k, v))
		ui.custom_area.add_child(s)
		_steppers[k] = s
	var hint := Label.new()
	hint.text = "The head always stays big!"
	hint.add_theme_color_override("font_color", RetroTheme.TEXT.lightened(0.35))
	ui.custom_area.add_child(hint)

func _build_swatch_page(pg: Dictionary) -> void:
	_section(pg["name"].to_upper() + " COLOUR")
	var pal := ColorPalette.new()
	pal.swatch_size = Vector2(36, 24)
	pal.set_colors(FeatureDB.palette(pg["palette"]["name"]), 6)
	pal.set_selected(ctl.get_color(pg["palette"]["target"]))
	var target: String = pg["palette"]["target"]
	pal.color_picked.connect(func(c):
		ctl.set_color(target, c)
		pal.set_selected(c))
	ui.custom_area.add_child(pal)

func _build_profile_page() -> void:
	var row := HBoxContainer.new()
	var l := Label.new()
	l.text = "NAME"
	row.add_child(l)
	_name_edit = LineEdit.new()
	_name_edit.max_length = 16
	_name_edit.placeholder_text = "optional"
	_name_edit.custom_minimum_size = Vector2(120, 18)
	_name_edit.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_name_edit.text = ctl.data.character_name
	_name_edit.text_changed.connect(func(t): ctl.set_character_name(t))
	row.add_child(_name_edit)
	ui.custom_area.add_child(row)
	var actions := HBoxContainer.new()
	var build_btn := Button.new()
	build_btn.text = "BUILD CHARACTER"
	build_btn.custom_minimum_size = Vector2(0, 26)
	build_btn.focus_mode = Control.FOCUS_NONE
	build_btn.add_theme_stylebox_override("normal", RetroTheme.gold_box())
	build_btn.add_theme_stylebox_override("hover", RetroTheme.gold_box())
	build_btn.add_theme_stylebox_override("pressed", RetroTheme.gold_box_pressed())
	build_btn.pressed.connect(func(): ctl.profile_action("build"))
	ui.custom_area.add_child(build_btn)
	for spec in [["NEW", "new"], ["RANDOM", "random"], ["RESET", "reset"]]:
		var b := Button.new()
		b.text = spec[0]
		b.focus_mode = Control.FOCUS_NONE
		b.custom_minimum_size = Vector2(0, 18)
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.add_theme_stylebox_override("pressed", RetroTheme.button_pressed())
		var act: String = spec[1]
		b.pressed.connect(func(): ctl.profile_action(act))
		actions.add_child(b)
	ui.custom_area.add_child(actions)
	_status = _section("SAVED CHARACTERS  (click to load and edit)")
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_saved_box = GridContainer.new()
	_saved_box.columns = 2
	_saved_box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(_saved_box)
	ui.custom_area.add_child(scroll)
	refresh_saved()

func set_status(t: String) -> void:
	if _status and is_instance_valid(_status):
		_status.text = t

func refresh_saved() -> void:
	if _saved_box == null or not is_instance_valid(_saved_box):
		return
	for c in _saved_box.get_children():
		_saved_box.remove_child(c)
		c.queue_free()
	var list := CharacterSaveManager.list_saved()
	if list.is_empty():
		var l := Label.new()
		l.text = "(nothing saved yet)"
		_saved_box.add_child(l)
		return
	for e in list:
		var row := HBoxContainer.new()
		row.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var b := Button.new()
		b.text = e["name"] if e["name"] != "" else "NO NAME"
		b.icon = e["thumb"]
		b.expand_icon = false
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.tooltip_text = "Load " + b.text
		b.custom_minimum_size = Vector2(110, 30)
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.focus_mode = Control.FOCUS_NONE
		b.clip_text = true
		if ctl.data.uid == e["uid"]:
			b.add_theme_stylebox_override("normal", RetroTheme.button_selected())
		var path: String = e["path"]
		b.pressed.connect(func(): ctl.load_character(path))
		row.add_child(b)
		var del := Button.new()
		del.text = "X"
		del.tooltip_text = "Delete"
		del.focus_mode = Control.FOCUS_NONE
		del.custom_minimum_size = Vector2(16, 30)
		var uid: String = e["uid"]
		del.pressed.connect(func(): ctl.delete_character(uid))
		row.add_child(del)
		_saved_box.add_child(row)
