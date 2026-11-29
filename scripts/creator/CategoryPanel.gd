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
	{"id": "details", "name": "FACE DETAILS", "tab": "beard", "pages": [
		{"name": "Beard", "color": C3, "grid": {"lib": "beards", "slot": "beard", "size": Vector2(40, 32)}, "palette": {"name": "hair", "target": "beard"}, "adjust": {"slot": "beard", "actions": ["reset"]}, "sliders": BASIC_SLIDERS},
		{"name": "Tache", "color": C2, "grid": {"lib": "mustaches", "slot": "mustache", "size": Vector2(46, 24)}, "palette": {"name": "hair", "target": "mustache"}, "adjust": {"slot": "mustache", "actions": ["reset"]}, "sliders": BASIC_SLIDERS},
		{"name": "Wrinkle", "color": Color("b89a80"), "grid": {"lib": "wrinkles", "slot": "wrinkles", "size": Vector2(36, 36)}, "adjust": {"slot": "wrinkles", "actions": ["reset"]}, "sliders": MOLE_SLIDERS},
		{"name": "Tattoo", "color": Color("6a8ad8"), "grid": {"lib": "tattoos", "slot": "tattoo", "size": Vector2(36, 36)}, "palette": {"name": "ink", "target": "tattoo"}, "adjust": {"slot": "tattoo", "actions": ["reset"]}, "sliders": MOLE_SLIDERS},
		{"name": "Marks", "color": Color("d86a6a"), "grid": {"lib": "markings", "slot": "markings", "size": Vector2(36, 36)}, "palette": {"name": "ink", "target": "markings"}, "adjust": {"slot": "markings", "actions": ["reset"]}, "sliders": MOLE_SLIDERS},
		{"name": "Mole", "color": C4, "grid": {"lib": "moles", "slot": "mole", "size": Vector2(34, 30)}, "adjust": {"slot": "mole", "actions": ["reset"]}, "sliders": MOLE_SLIDERS},
		{"name": "Cheek", "color": C5, "grid": {"lib": "cheeks", "slot": "cheeks", "size": Vector2(34, 30)}, "adjust": {"slot": "cheeks", "actions": ["reset"]}, "sliders": CHEEK_SLIDERS}]},
	{"id": "clothes", "name": "CLOTHES", "tab": "shirt", "pages": [
		{"name": "Top", "color": C1, "grid": {"lib": "tops", "slot": "top", "size": Vector2(40, 34)}, "palette": {"name": "clothing", "target": "top"}, "palette2": {"name": "clothing", "target": "top2"}},
		{"name": "Bottom", "color": C2, "grid": {"lib": "bottoms", "slot": "bottom", "size": Vector2(40, 34)}, "palette": {"name": "trousers", "target": "bottom"}, "palette2": {"name": "clothing", "target": "bottom2"}},
		{"name": "Hem", "color": C3, "custom": "swatch_page", "palette": {"name": "shoes", "target": "shoes"}}]},
	{"id": "extras", "name": "ACCESSORIES", "tab": "glasses", "pages": [
		{"name": "Hat", "color": C5, "grid": {"lib": "hats", "slot": "hat", "size": Vector2(44, 34)}, "palette": {"name": "hats", "target": "hat"}, "palette2": {"name": "hats", "target": "hat2"}, "adjust": {"slot": "hat", "actions": ["reset"]}, "sliders": [["SIZE", "scale"], ["UP/DOWN", "y"]]},
		{"name": "Mask", "color": Color("9aa0a8"), "grid": {"lib": "masks", "slot": "mask", "size": Vector2(40, 36)}, "palette": {"name": "clothing", "target": "mask"}, "adjust": {"slot": "mask", "actions": ["reset"]}, "sliders": [["SIZE", "scale"], ["UP/DOWN", "y"]]},
		{"name": "Glasses", "color": C1, "grid": {"lib": "glasses", "slot": "glasses", "size": Vector2(70, 28)}, "palette": {"name": "glasses", "target": "glasses"}, "adjust": {"slot": "glasses", "actions": ["reset"]}, "sliders": BASIC_SLIDERS}]},
	{"id": "gear", "name": "GEAR", "tab": "gear", "pages": [
		{"name": "Weapon", "color": C2, "grid": {"lib": "weapons", "slot": "weapon", "size": Vector2(40, 36)}, "palette": {"name": "gear", "target": "weapon"}, "palette2": {"name": "gear", "target": "weapon2"}, "try": true},
		{"name": "Pet", "color": C3, "grid": {"lib": "pets", "slot": "pet", "size": Vector2(40, 36)}, "palette": {"name": "pets", "target": "pet"}}]},
	{"id": "traits", "name": "TRAITS", "tab": "traits", "pages": [
		{"name": "Traits", "color": C1, "custom": "traits"}]},
	{"id": "name", "name": "NAME", "tab": "name", "pages": [
		{"name": "Name", "color": C1, "custom": "name"}]},
]

const STEPS := [
	{"name": "STEP 1: BODY", "cats": [0, 1, 2, 3, 4, 5, 6, 7]},
	{"name": "STEP 2: CLOTHES & EXTRAS", "cats": [8, 9]},  # 10 = gear (weapons/pets), hidden for now
	{"name": "STEP 3: TRAITS", "cats": [11]},
	{"name": "STEP 4: NAME", "cats": [12]},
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
var trait_slot := 0
var _trait_info: Label
var _trait_stats: Label
var _trait_total: Label
var _trait_slot_btns: Array = []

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
		ui.set_step(STEPS[si]["name"], si > 0, true)  # on the last step NEXT finishes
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
	_trait_info = null
	_trait_stats = null
	_trait_total = null
	_trait_slot_btns.clear()
	_name_edit = null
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
			"traits":
				_build_traits_page(pg)
			"name":
				_build_name_page()
	ui.set_lower(pg.has("palette") and pg.get("custom", "") != "swatch_page", pg.has("adjust"))
	if pg.has("palette"):
		ui.palette.set_colors(FeatureDB.palette(pg["palette"]["name"]), 12)
	_update_palette2()
	if pg.has("adjust"):
		ui.adjust.set_actions(pg["adjust"]["actions"])
	_build_feature_sliders(pg)
	_build_extras(pg)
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
	else:
		ctl.finish()  # last page: off to the field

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
			"backpacks", "weapons", "pets":
				icon = Icons.gear(lib, id, d)
			"tattoos", "markings":
				icon = Icons.facemark(lib, id, d.f("tattoo" if lib == "tattoos" else "markings").color, d.skin_color)
			"wrinkles":
				icon = Icons.facemark(lib, id, d.skin_color.darkened(0.45), d.skin_color)
			"masks":
				icon = Icons.mask(id, d.f("mask").color, d.skin_color)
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
	if _name_edit != null and is_instance_valid(_name_edit) and _name_edit.text != d.character_name:
		_name_edit.text = d.character_name

## Some icons depend on colours (eye colour, skin, hair) -> rebuild after colour edits.
func on_data_changed(what: String) -> void:
	var lib: String = page().get("grid", {}).get("lib", "")
	if lib in ["tops", "bottoms", "hats", "backpacks", "weapons"]:
		_update_palette2()
	if (what == "eyes" and lib == "eyes") or (what == "head" and lib == "cheeks") or (what in ["top", "head"] and lib == "tops") or (what == "bottom" and lib == "bottoms") or (what == "hat" and lib == "hats") or (what in ["backpack", "weapon", "pet"] and lib in ["backpacks", "weapons", "pets"]) or (what == "tattoo" and lib == "tattoos") or (what == "markings" and lib == "markings") or (what == "head" and lib in ["tattoos", "markings", "wrinkles"]) or (what == "mask" and lib == "masks"):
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

## "TRY IT!" for weapons and the advanced colour mixer (hue/saturation/brightness).
var mixer_open := false
var _mix: Array = []
func _build_extras(pg: Dictionary) -> void:
	for c in ui.extras.get_children():
		ui.extras.remove_child(c)
		c.queue_free()
	_mix.clear()
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 4)
	ui.extras.add_child(row)
	if pg.get("try", false):
		var tb := Button.new()
		tb.text = "TRY IT!"
		tb.focus_mode = Control.FOCUS_NONE
		tb.add_theme_stylebox_override("normal", RetroTheme.gold_box())
		tb.add_theme_stylebox_override("hover", RetroTheme.gold_box())
		for _k in ["font_color", "font_hover_color", "font_pressed_color", "font_hover_pressed_color"]:
			tb.add_theme_color_override(_k, RetroTheme.ON_COLOR)
		tb.add_theme_stylebox_override("pressed", RetroTheme.gold_box_pressed())
		tb.pressed.connect(func():
			ctl.preview.face_front()
			ctl.preview.character.animator.attack())
		row.add_child(tb)
	if pg.has("palette"):
		var mb := Button.new()
		mb.text = "CUSTOM COLOUR" if not mixer_open else "HIDE MIXER"
		mb.toggle_mode = true
		mb.set_pressed_no_signal(mixer_open)
		mb.focus_mode = Control.FOCUS_NONE
		mb.pressed.connect(func():
			mixer_open = not mixer_open
			_build_extras(pg))
		row.add_child(mb)
		if mixer_open:
			var target: String = pg["palette"]["target"]
			var c: Color = ctl.get_color(target)
			var grid := GridContainer.new()
			grid.columns = 3
			grid.add_theme_constant_override("h_separation", 6)
			for spec in [["HUE", c.h], ["SAT", c.s], ["BRIGHT", c.v]]:
				var st := Stepper.new(spec[0])
				st.min_value = 0.0
				st.max_value = 1.0
				st.compact()
				st.label.custom_minimum_size = Vector2(40, 0)
				st.size_flags_horizontal = Control.SIZE_EXPAND_FILL
				st.set_value(spec[1])
				st.value_set.connect(func(_v):
					pass)
				grid.add_child(st)
				_mix.append(st)
			for i in 3:
				var st2: Stepper = _mix[i]
				st2.value_set.connect(func(v):
					st2.set_value(v)
					ctl.set_color(target, Color.from_hsv(_mix[0].value, _mix[1].value, _mix[2].value)))
			ui.extras.add_child(grid)
	ui.extras.visible = row.get_child_count() > 0
	if ui.extras.visible:
		ui.lower.visible = true

# ---------------------------------------------------------------- custom pages
func _section(text: String) -> Label:
	var l := Label.new()
	l.text = text
	ui.custom_area.add_child(l)
	return l

func _build_body_page() -> void:
	_section("GENDER")
	var g := HBoxContainer.new()
	var grp := ButtonGroup.new()
	for spec in [["male", "MALE"], ["female", "FEMALE"]]:
		var b := Button.new()
		b.text = spec[1]
		b.icon = Icons.gender(spec[0])
		b.toggle_mode = true
		b.button_group = grp
		b.focus_mode = Control.FOCUS_NONE
		b.custom_minimum_size = Vector2(0, 26)
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.set_pressed_no_signal(ctl.data.gender == spec[0])
		var gv: String = spec[0]
		b.pressed.connect(func(): ctl.set_gender(gv))
		g.add_child(b)
	ui.custom_area.add_child(g)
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
	for _k in ["font_color", "font_hover_color", "font_pressed_color", "font_hover_pressed_color"]:
		build_btn.add_theme_color_override(_k, RetroTheme.ON_COLOR)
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

# ---------------------------------------------------------------- name
func _build_name_page() -> void:
	_section("WHAT IS THEIR NAME?")
	_name_edit = LineEdit.new()
	_name_edit.max_length = 16
	_name_edit.placeholder_text = "type a name"
	_name_edit.custom_minimum_size = Vector2(0, 24)
	_name_edit.text = ctl.data.character_name
	_name_edit.text_changed.connect(func(t): ctl.set_character_name(t))
	_name_edit.text_submitted.connect(func(_t): ctl.finish())
	ui.custom_area.add_child(_name_edit)
	var hint := Label.new()
	hint.text = "Then head to the field to meet everyone you've made."
	hint.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	hint.add_theme_color_override("font_color", RetroTheme.TEXT.lightened(0.3))
	ui.custom_area.add_child(hint)
	var spacer := Control.new()
	spacer.size_flags_vertical = Control.SIZE_EXPAND_FILL
	ui.custom_area.add_child(spacer)
	var go := Button.new()
	go.text = "NEXT  >"
	go.custom_minimum_size = Vector2(0, 30)
	go.focus_mode = Control.FOCUS_NONE
	go.add_theme_stylebox_override("normal", RetroTheme.gold_box())
	go.add_theme_stylebox_override("hover", RetroTheme.gold_box())
	for _k in ["font_color", "font_hover_color", "font_pressed_color", "font_hover_pressed_color"]:
		go.add_theme_color_override(_k, RetroTheme.ON_COLOR)
	go.add_theme_stylebox_override("pressed", RetroTheme.gold_box_pressed())
	go.pressed.connect(func(): ctl.finish())
	ui.custom_area.add_child(go)
	_name_edit.grab_focus.call_deferred()

# ---------------------------------------------------------------- traits
## Two views: four big trait boxes, or (after pressing + / a box) one long
## column listing every trait with its description and stat changes.
var trait_picker := -1  ## slot being chosen for, -1 = showing the four boxes

func _card(style: StyleBox, on_click: Callable) -> PanelContainer:
	var pc := PanelContainer.new()
	pc.add_theme_stylebox_override("panel", style)
	pc.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	pc.gui_input.connect(func(e: InputEvent):
		if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT and e.pressed:
			on_click.call())
	return pc

func _lbl(text: String, color := RetroTheme.TEXT, wrap := false) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_color_override("font_color", color)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if wrap:
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		l.custom_minimum_size = Vector2(60, 0)
	return l

func _totals_text() -> String:
	var tot := TraitSystem.totals(ctl.data.traits)
	var parts := []
	for st in ["social", "drive", "combat", "looks", "hunger", "health"]:
		parts.append("%s%s%d" % [st.substr(0, 3).to_upper(), "+" if tot[st] > 0 else "", tot[st]])
	parts.append("FER" + ("-MAX" if tot["fertility"] <= -999 else "%s%d" % ["+" if tot["fertility"] > 0 else "", tot["fertility"]]))
	return " ".join(parts)

func _build_traits_page(_pg: Dictionary) -> void:
	var d: CharacterData = ctl.data
	if trait_picker >= 0:
		_build_trait_picker(trait_picker)
		return
	_section("PICK UP TO 4 TRAITS  (click a box)")
	var grid := GridContainer.new()
	grid.columns = 2
	grid.size_flags_vertical = Control.SIZE_EXPAND_FILL
	grid.add_theme_constant_override("h_separation", 4)
	grid.add_theme_constant_override("v_separation", 4)
	for i in TraitSystem.SLOTS:
		var id: String = d.traits[i]
		var idx := i
		var card := _card(RetroTheme.bevel_box(RetroTheme.BEIGE_LIGHT, Color.WHITE, RetroTheme.BEIGE_SHADE, RetroTheme.BORDER, false, 5),
			func():
				trait_picker = idx
				show_page(cat_index, page_index))
		card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		card.size_flags_vertical = Control.SIZE_EXPAND_FILL
		var vb := VBoxContainer.new()
		vb.mouse_filter = Control.MOUSE_FILTER_IGNORE
		vb.add_theme_constant_override("separation", 2)
		if id == "":
			vb.alignment = BoxContainer.ALIGNMENT_CENTER
			var plus := _lbl("+", RetroTheme.SELECT_SHADE)
			plus.add_theme_font_size_override("font_size", PixelFont.SIZE * 3)
			plus.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			vb.add_child(plus)
			var add := _lbl("ADD TRAIT", RetroTheme.TEXT.lightened(0.3))
			add.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			vb.add_child(add)
		else:
			var t := TraitSystem.def(id)
			var row := HBoxContainer.new()
			row.mouse_filter = Control.MOUSE_FILTER_IGNORE
			var ic := TextureRect.new()
			ic.texture = TraitIcons.icon(id, 22)
			ic.mouse_filter = Control.MOUSE_FILTER_IGNORE
			row.add_child(ic)
			var nm := _lbl(String(t["name"]).to_upper())
			nm.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			nm.clip_text = true
			row.add_child(nm)
			var x := Button.new()
			x.text = "x"
			x.tooltip_text = "Remove trait"
			x.focus_mode = Control.FOCUS_NONE
			x.custom_minimum_size = Vector2(14, 14)
			x.pressed.connect(func(): ctl.set_trait(idx, ""))
			row.add_child(x)
			vb.add_child(row)
			vb.add_child(_lbl(t["desc"], RetroTheme.TEXT, true))
			vb.add_child(_lbl(TraitSystem.stat_text(t.get("stats", {})), Color("0b6aa8"), true))
		card.add_child(vb)
		grid.add_child(card)
	ui.custom_area.add_child(grid)
	_trait_total = _lbl(_totals_text())
	ui.custom_area.add_child(_trait_total)

func _build_trait_picker(slot: int) -> void:
	var d: CharacterData = ctl.data
	var head := HBoxContainer.new()
	var title := _lbl("CHOOSE TRAIT %d" % (slot + 1))
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(title)
	var back := Button.new()
	back.text = "DONE"
	back.focus_mode = Control.FOCUS_NONE
	back.pressed.connect(func():
		trait_picker = -1
		show_page(cat_index, page_index))
	head.add_child(back)
	ui.custom_area.add_child(head)
	_trait_stats = _lbl("", Color("9a2828"))
	ui.custom_area.add_child(_trait_stats)
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	var col := VBoxContainer.new()
	col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	col.add_theme_constant_override("separation", 3)
	for t in FeatureDB.items("traits"):
		var tid: String = t["id"]
		var why := TraitSystem.check(d.traits, tid, slot)
		var chosen: bool = d.traits[slot] == tid
		var style: StyleBox = RetroTheme.button_selected() if chosen else (RetroTheme.button_normal() if why == "" else RetroTheme.bevel_box(RetroTheme.BEIGE_SHADE, RetroTheme.BEIGE, RetroTheme.BEIGE_SHADE, RetroTheme.BORDER.lightened(0.3)))
		var card := _card(style, func(): ctl.set_trait(slot, tid))
		card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var row := HBoxContainer.new()
		row.mouse_filter = Control.MOUSE_FILTER_IGNORE
		row.add_theme_constant_override("separation", 6)
		var ic := TextureRect.new()
		ic.texture = TraitIcons.icon(tid, 26)
		ic.mouse_filter = Control.MOUSE_FILTER_IGNORE
		ic.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
		row.add_child(ic)
		var vb := VBoxContainer.new()
		vb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		vb.mouse_filter = Control.MOUSE_FILTER_IGNORE
		vb.add_theme_constant_override("separation", 1)
		vb.add_child(_lbl(String(t["name"]).to_upper() + ("" if why == "" or chosen else "   - " + why)))
		vb.add_child(_lbl(t["desc"], RetroTheme.TEXT.lightened(0.15), true))
		vb.add_child(_lbl(TraitSystem.stat_text(t.get("stats", {})), Color("0b6aa8"), true))
		row.add_child(vb)
		card.add_child(row)
		col.add_child(card)
	scroll.add_child(col)
	ui.custom_area.add_child(scroll)

func on_traits_changed(ok: bool, msg := "") -> void:
	if ok:
		trait_picker = -1  # back to the four boxes after picking
		var d: CharacterData = ctl.data
		for k in TraitSystem.SLOTS:
			var i := (trait_slot + k) % TraitSystem.SLOTS
			if d.traits[i] == "":
				trait_slot = i
				break
	show_page(cat_index, page_index)
	if msg != "" and _trait_stats != null and is_instance_valid(_trait_stats):
		_trait_stats.text = msg
