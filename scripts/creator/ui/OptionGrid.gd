class_name OptionGrid
extends ScrollContainer
## Scrollable grid of beige option buttons with small feature illustrations.
## Items: Array of {id: String, icon: Texture2D, tooltip: String}

signal option_selected(id: String)

var grid := GridContainer.new()
var _group := ButtonGroup.new()
var _buttons := {}
var _btn_size := Vector2(38, 32)
const ROWS := 5  ## options are always laid out 5 rows long

func _init() -> void:
	horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	size_flags_vertical = Control.SIZE_EXPAND_FILL
	size_flags_horizontal = Control.SIZE_EXPAND_FILL
	add_child(grid)
	grid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	resized.connect(_relayout)

func set_items(items: Array, btn_size := Vector2(38, 32)) -> void:
	_btn_size = btn_size
	for c in grid.get_children():
		grid.remove_child(c)
		c.queue_free()
	_buttons.clear()
	_group = ButtonGroup.new()
	for it in items:
		var b := Button.new()
		b.toggle_mode = true
		b.button_group = _group
		b.custom_minimum_size = btn_size
		b.icon = it.get("icon")
		b.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
		b.vertical_icon_alignment = VERTICAL_ALIGNMENT_CENTER
		b.expand_icon = true  # icons shrink (keeping aspect) so big grids always fit
		b.tooltip_text = it.get("tooltip", "")
		b.focus_mode = Control.FOCUS_NONE
		# tight padding so 5 rows always fit without scrolling
		b.add_theme_stylebox_override("normal", RetroTheme.bevel_box(RetroTheme.BEIGE, RetroTheme.BEIGE_LIGHT, RetroTheme.BEIGE_SHADE, RetroTheme.BORDER, false, 1))
		b.add_theme_stylebox_override("hover", RetroTheme.bevel_box(RetroTheme.BEIGE_LIGHT, Color.WHITE, RetroTheme.BEIGE_SHADE, RetroTheme.BORDER, false, 1))
		var sel := RetroTheme.bevel_box(RetroTheme.SELECT, RetroTheme.SELECT_LIGHT, RetroTheme.SELECT_SHADE, Color("0a72b8"), false, 1)
		b.add_theme_stylebox_override("pressed", sel)
		b.add_theme_stylebox_override("hover_pressed", sel)
		if b.icon == null:
			b.text = it.get("tooltip", "?").left(6)
		var id: String = it["id"]
		b.pressed.connect(func(): option_selected.emit(id))
		grid.add_child(b)
		_buttons[id] = b
	scroll_vertical = 0
	_relayout.call_deferred()

func set_icon(id: String, tex: Texture2D) -> void:
	if _buttons.has(id):
		_buttons[id].icon = tex
		_buttons[id].text = ""

func set_selected(id: String, scroll_into_view := false) -> void:
	for k in _buttons:
		_buttons[k].set_pressed_no_signal(k == id)
	if scroll_into_view and _buttons.has(id):
		await get_tree().process_frame
		if is_instance_valid(_buttons.get(id)):
			ensure_control_visible(_buttons[id])

func _relayout() -> void:
	var n := _buttons.size()
	if n == 0:
		return
	var cols := int(ceil(n / float(ROWS)))
	grid.columns = cols
	var w := floorf((size.x - 6.0 - (cols - 1) * 2.0) / cols)
	var h := floorf((size.y - 2.0 - (ROWS - 1) * 2.0) / ROWS)
	w = maxf(w, 20.0)
	h = clampf(h, 14.0, _btn_size.y * 1.6)
	for b in grid.get_children():
		b.custom_minimum_size = Vector2(w, h)
