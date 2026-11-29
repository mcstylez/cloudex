class_name CharacterSelect
extends Control
## "Choose your character": shown after the intro cinematic. Pick anyone from
## your saved characters (searchable). The chosen character is put on the field
## (so they are in the game's character pool) and becomes the player.

const FIELD_SCENE := "res://scenes/field/CharacterField.tscn"
const GAME_SCENE := "res://scenes/game/Homestead.tscn"
const CREATOR_SCENE := "res://scenes/creator/CharacterCreator.tscn"

var entries: Array = []
var grid := GridContainer.new()
var search := AeroUI.search_box()
var play_btn: Button
var info := Label.new()
var _chosen := ""
var _tiles := {}

func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	if not (get_parent() is Control):
		size = get_viewport_rect().size
	theme = RetroTheme.get_theme()
	var bg := TextureRect.new()
	bg.texture = RetroTheme.pattern_texture()
	bg.stretch_mode = TextureRect.STRETCH_TILE
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(bg)
	var panel := AeroUI.glass_panel(10)
	panel.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	for side in [SIDE_LEFT, SIDE_TOP, SIDE_RIGHT, SIDE_BOTTOM]:
		panel.set("offset_" + ["left", "top", "right", "bottom"][side], [16, 12, -16, -12][side])
	add_child(panel)
	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 6)
	panel.add_child(vb)
	vb.add_child(AeroUI.plaque("CHOOSE YOUR CHARACTER"))
	var top := HBoxContainer.new()
	search.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	search.text_changed.connect(func(_t): _fill())
	top.add_child(search)
	vb.add_child(top)
	var sc := ScrollContainer.new()
	sc.size_flags_vertical = Control.SIZE_EXPAND_FILL
	sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	grid.columns = 6
	grid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	grid.add_theme_constant_override("h_separation", 6)
	grid.add_theme_constant_override("v_separation", 6)
	sc.add_child(grid)
	vb.add_child(sc)
	var bottom := HBoxContainer.new()
	info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	info.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	info.add_theme_font_size_override("font_size", 10)
	bottom.add_child(info)
	play_btn = AeroUI.button("PLAY", "green", _confirm)
	play_btn.custom_minimum_size = Vector2(120, 26)
	bottom.add_child(play_btn)
	vb.add_child(bottom)
	entries = CharacterSaveManager.list_saved()
	_chosen = CharacterPool.player_uid()
	if _chosen == "" and not entries.is_empty():
		_chosen = entries[0]["uid"]  # the newest character (usually the one just made)
	_fill()

func _fill() -> void:
	for c in grid.get_children():
		grid.remove_child(c)
		c.queue_free()
	_tiles.clear()
	var shown := CharacterPool.search(entries, search.text)
	if entries.is_empty():
		var l := Label.new()
		l.text = "No characters yet."
		grid.add_child(l)
		grid.add_child(AeroUI.button("MAKE ONE", "green", func(): get_tree().change_scene_to_file(CREATOR_SCENE)))
	for e in shown:
		var b := Button.new()
		b.toggle_mode = true
		b.focus_mode = Control.FOCUS_NONE
		b.custom_minimum_size = Vector2(0, 74)
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var v := VBoxContainer.new()
		v.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		v.mouse_filter = Control.MOUSE_FILTER_IGNORE
		v.alignment = BoxContainer.ALIGNMENT_CENTER
		var t := AeroUI.thumb(e["thumb"], 46)
		t.mouse_filter = Control.MOUSE_FILTER_IGNORE
		t.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		v.add_child(t)
		var n := Label.new()
		n.text = String(e["name"]) if String(e["name"]) != "" else "NO NAME"
		n.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		n.clip_text = true
		n.add_theme_font_size_override("font_size", 10)
		n.mouse_filter = Control.MOUSE_FILTER_IGNORE
		v.add_child(n)
		b.add_child(v)
		var uid: String = e["uid"]
		b.pressed.connect(func(): _choose(uid))
		grid.add_child(b)
		_tiles[uid] = [b, n]
	_choose(_chosen)

func _choose(uid: String) -> void:
	_chosen = uid
	var name_s := ""
	for k in _tiles:
		var on: bool = k == uid
		_tiles[k][0].set_pressed_no_signal(on)
		_tiles[k][1].add_theme_color_override("font_color", RetroTheme.ON_COLOR if on else RetroTheme.TEXT)
	for e in entries:
		if e["uid"] == uid:
			name_s = String(e["name"]) if String(e["name"]) != "" else "NO NAME"
	play_btn.disabled = name_s == ""
	play_btn.text = ("PLAY AS " + name_s.to_upper()) if name_s != "" else "PLAY"
	var n_pool := CharacterPool.field_entries().size()
	info.text = "%d saved characters. Everyone on the field (%d) is in the game's character pool." % [entries.size(), n_pool]

func _confirm() -> void:
	if _chosen == "":
		return
	CharacterPool.set_player(_chosen)  # also puts them on the field / in the pool
	get_tree().change_scene_to_file(GAME_SCENE)  # the game begins
