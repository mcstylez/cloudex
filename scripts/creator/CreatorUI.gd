class_name CreatorUI
extends Control
## Right half of the creator: brown patterned panel with icon tabs, an option
## grid, palette + adjustment controls and the bottom editing strip.
## Pure view: CategoryPanel fills it, CreatorController reacts to its signals.

signal tab_selected(index: int)
signal next_pressed
signal undo_pressed
signal redo_pressed
signal step_prev
signal step_next

var step_label := Label.new()
var step_prev_btn := GoldCircleButton.new()
var step_next_btn := GoldCircleButton.new()
var tabs := HBoxContainer.new()
var header := Label.new()
var page_label := Label.new()
var content := PanelContainer.new()
var grid := OptionGrid.new()
var custom_area := VBoxContainer.new()
var lower := PanelContainer.new()
var palette_label := Label.new()
var palette := ColorPalette.new()
var adjust_label := Label.new()
var adjust := AdjustPad.new()
var sliders := GridContainer.new()
var extras := VBoxContainer.new()
var palette2 := ColorPalette.new()
var palette2_label := Label.new()
var _pal2_row := HBoxContainer.new()
var strip := SubPageStrip.new()
var undo_btn := Button.new()
var redo_btn := Button.new()
var next_btn := GoldCircleButton.new()
var _tab_group := ButtonGroup.new()
var _tab_buttons: Array = []
var _tab_ids: Array = []

func _ready() -> void:
	var bg := TextureRect.new()
	bg.texture = RetroTheme.pattern_texture()
	bg.stretch_mode = TextureRect.STRETCH_TILE
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(bg)
	# dark left edge, like a bezel between the two halves
	var edge := ColorRect.new()
	edge.color = RetroTheme.BROWN_DARK
	edge.set_anchors_and_offsets_preset(Control.PRESET_LEFT_WIDE)
	edge.offset_right = 2
	add_child(edge)

	var margin := MarginContainer.new()
	margin.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	for side in ["left", "right", "top", "bottom"]:
		margin.add_theme_constant_override("margin_" + side, 5)
	margin.add_theme_constant_override("margin_left", 7)
	add_child(margin)
	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 3)
	margin.add_child(vb)

	# --- step bar: < STEP 1: BODY > ---
	var sb := HBoxContainer.new()
	step_prev_btn.direction = -1
	step_prev_btn.custom_minimum_size = Vector2(20, 20)
	step_next_btn.custom_minimum_size = Vector2(20, 20)
	step_prev_btn.tooltip_text = "Previous step"
	step_next_btn.tooltip_text = "Next step"
	var sp := PanelContainer.new()
	sp.add_theme_stylebox_override("panel", RetroTheme.gold_box())
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	step_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	step_label.add_theme_color_override("font_color", Color("4a2a08"))
	sp.add_child(step_label)
	sb.add_child(step_prev_btn)
	sb.add_child(sp)
	sb.add_child(step_next_btn)
	vb.add_child(sb)
	step_prev_btn.pressed.connect(func(): step_prev.emit())
	step_next_btn.pressed.connect(func(): step_next.emit())

	# --- category tabs ---
	tabs.add_theme_constant_override("separation", 2)
	tabs.alignment = BoxContainer.ALIGNMENT_CENTER
	vb.add_child(tabs)

	# --- header plaque ---
	var head := PanelContainer.new()
	head.add_theme_stylebox_override("panel", RetroTheme.plaque())
	var hb := HBoxContainer.new()
	head.add_child(hb)
	header.add_theme_color_override("font_color", RetroTheme.BEIGE_LIGHT)
	header.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hb.add_child(header)
	page_label.add_theme_color_override("font_color", RetroTheme.SELECT_LIGHT)
	hb.add_child(page_label)
	vb.add_child(head)

	# --- option grid / custom page area ---
	content.size_flags_vertical = Control.SIZE_EXPAND_FILL
	vb.add_child(content)
	var stack := Control.new()
	stack.clip_contents = true
	content.add_child(stack)
	grid.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	stack.add_child(grid)
	custom_area.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	custom_area.add_theme_constant_override("separation", 4)
	stack.add_child(custom_area)

	# --- lower box: colours + adjustments ---
	var lvb := VBoxContainer.new()
	lvb.add_theme_constant_override("separation", 2)
	lower.add_child(lvb)
	lvb.add_child(palette)
	palette2_label.custom_minimum_size = Vector2(70, 0)
	_pal2_row.add_child(palette2_label)
	_pal2_row.add_child(palette2)
	lvb.add_child(_pal2_row)
	sliders.columns = 2
	sliders.add_theme_constant_override("h_separation", 8)
	sliders.add_theme_constant_override("v_separation", 2)
	lvb.add_child(sliders)
	extras.add_theme_constant_override("separation", 2)
	lvb.add_child(extras)
	lvb.add_child(adjust)
	vb.add_child(lower)

	# --- bottom strip ---
	var bottom := HBoxContainer.new()
	bottom.add_theme_constant_override("separation", 3)
	strip.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	strip.add_theme_constant_override("separation", 1)
	bottom.add_child(strip)
	var spacer := Control.new()
	spacer.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bottom.add_child(spacer)
	for pair in [[undo_btn, "undo", "Undo (Ctrl+Z)"], [redo_btn, "redo", "Redo (Ctrl+Y)"]]:
		var b: Button = pair[0]
		b.icon = Icons.adjust(pair[1])
		b.tooltip_text = pair[2]
		b.custom_minimum_size = Vector2(24, 22)
		b.focus_mode = Control.FOCUS_NONE
		b.add_theme_stylebox_override("pressed", RetroTheme.button_pressed())
		bottom.add_child(b)
	next_btn.tooltip_text = "Next"
	bottom.add_child(next_btn)
	vb.add_child(bottom)

	undo_btn.pressed.connect(func(): undo_pressed.emit())
	redo_btn.pressed.connect(func(): redo_pressed.emit())
	next_btn.pressed.connect(func(): next_pressed.emit())

func set_step(text: String, can_prev: bool, can_next: bool) -> void:
	step_label.text = text
	step_prev_btn.disabled = not can_prev
	step_next_btn.disabled = not can_next
	step_prev_btn.modulate.a = 1.0 if can_prev else 0.35
	step_next_btn.modulate.a = 1.0 if can_next else 0.35

## Shows only the tabs of the current step; ids are global category indices.
func build_tabs(defs: Array, ids: Array = []) -> void:
	for c in _tab_buttons:
		tabs.remove_child(c)
		c.queue_free()
	_tab_buttons.clear()
	_tab_ids = ids
	_tab_group = ButtonGroup.new()
	for d in defs:
		var b := Button.new()
		b.toggle_mode = true
		b.button_group = _tab_group
		b.icon = Icons.tab(d["tab"])
		b.custom_minimum_size = Vector2(36, 24)
		b.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
		b.tooltip_text = d["name"]
		b.focus_mode = Control.FOCUS_NONE
		var i: int = ids[_tab_buttons.size()] if ids.size() > _tab_buttons.size() else _tab_buttons.size()
		b.pressed.connect(func(): tab_selected.emit(i))
		tabs.add_child(b)
		_tab_buttons.append(b)

func select_tab(i: int) -> void:
	for k in _tab_buttons.size():
		var gid: int = _tab_ids[k] if k < _tab_ids.size() else k
		_tab_buttons[k].set_pressed_no_signal(gid == i)

func show_grid(on: bool) -> void:
	grid.visible = on
	custom_area.visible = not on

func clear_custom() -> void:
	for c in custom_area.get_children():
		custom_area.remove_child(c)
		c.queue_free()

func set_lower(palette_on: bool, adjust_on: bool) -> void:
	palette.visible = palette_on
	adjust.visible = adjust_on
	lower.visible = palette_on or adjust_on

func set_palette2(on: bool) -> void:
	_pal2_row.visible = on
	if on:
		lower.visible = true
