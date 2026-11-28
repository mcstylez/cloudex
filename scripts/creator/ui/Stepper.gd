class_name Stepper
extends HBoxContainer
## Retro "- [|||||   ] +" value control (used for height / build).

signal step(delta: int)
signal value_set(value: int)

var label := Label.new()
var _bar := Control.new()
var value := 0
var min_value := -5
var max_value := 5

func _init(title := "") -> void:
	label.text = title
	label.custom_minimum_size = Vector2(66, 0)
	add_child(label)
	var minus := Button.new()
	minus.icon = Icons.adjust("smaller")
	minus.custom_minimum_size = Vector2(22, 20)
	minus.focus_mode = Control.FOCUS_NONE
	minus.pressed.connect(func(): step.emit(-1))
	add_child(minus)
	_bar.custom_minimum_size = Vector2(110, 16)
	_bar.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_bar.draw.connect(_draw_bar)
	_bar.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	_bar.gui_input.connect(_on_bar_input)
	add_child(_bar)
	var plus := Button.new()
	plus.icon = Icons.adjust("bigger")
	plus.custom_minimum_size = Vector2(22, 20)
	plus.focus_mode = Control.FOCUS_NONE
	plus.pressed.connect(func(): step.emit(1))
	add_child(plus)

func set_value(v: int) -> void:
	value = v
	_bar.queue_redraw()

func _draw_bar() -> void:
	var r := Rect2(Vector2(0, 3), Vector2(_bar.size.x, _bar.size.y - 6))
	_bar.draw_rect(r, RetroTheme.BORDER)
	_bar.draw_rect(r.grow(-1), RetroTheme.BEIGE_LIGHT)
	var n := max_value - min_value + 1
	var cw := (r.size.x - 2.0) / n
	for i in n:
		var x := r.position.x + 1 + i * cw
		var on := (min_value + i) <= value
		var col := RetroTheme.SELECT if on else RetroTheme.BEIGE_SHADE
		if min_value + i == 0:
			col = col.darkened(0.15)
		_bar.draw_rect(Rect2(x + 1, r.position.y + 2, cw - 2, r.size.y - 4), col)

## Click or drag on the bar to set the value directly (slider behaviour).
func _on_bar_input(e: InputEvent) -> void:
	var x := -1.0
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT and e.pressed:
		x = e.position.x
	elif e is InputEventMouseMotion and (e.button_mask & MOUSE_BUTTON_MASK_LEFT):
		x = e.position.x
	elif e is InputEventScreenTouch and e.pressed:
		x = e.position.x
	elif e is InputEventScreenDrag:
		x = e.position.x
	if x < 0.0:
		return
	var n := max_value - min_value + 1
	var v := min_value + clampi(int(x / maxf(1.0, _bar.size.x) * n), 0, n - 1)
	if v != value:
		value_set.emit(v)

## Smaller variant used under the feature grids.
func compact() -> void:
	label.custom_minimum_size = Vector2(66, 0)
	_bar.custom_minimum_size = Vector2(110, 12)
	for c in get_children():
		if c is Button:
			c.custom_minimum_size = Vector2(18, 14)
