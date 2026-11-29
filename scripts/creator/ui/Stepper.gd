class_name Stepper
extends HBoxContainer
## Smooth retro slider: "LABEL [=====o-----]". Click or drag anywhere on the
## track; values are continuous floats between min_value and max_value.

signal value_set(value: float)

var label := Label.new()
var _bar := Control.new()
var value := 0.0
var min_value := -5.0
var max_value := 5.0

func _init(title := "") -> void:
	add_theme_constant_override("separation", 4)
	label.text = title
	label.custom_minimum_size = Vector2(66, 0)
	add_child(label)
	_bar.custom_minimum_size = Vector2(90, 14)
	_bar.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_bar.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	_bar.draw.connect(_draw_bar)
	_bar.gui_input.connect(_on_bar_input)
	add_child(_bar)

func set_value(v: float) -> void:
	value = v
	_bar.queue_redraw()

func compact() -> void:
	label.custom_minimum_size = Vector2(54, 0)
	_bar.custom_minimum_size = Vector2(60, 12)

func _t(v: float) -> float:
	return clampf((v - min_value) / maxf(0.001, max_value - min_value), 0.0, 1.0)

func _draw_bar() -> void:
	var sz := _bar.size
	var track := Rect2(Vector2(5, sz.y * 0.5 - 2.5), Vector2(sz.x - 10, 5))
	_bar.draw_rect(track.grow(1), RetroTheme.BORDER)
	_bar.draw_rect(track, RetroTheme.BEIGE_LIGHT)
	_bar.draw_rect(Rect2(track.position, Vector2(track.size.x, 1)), RetroTheme.BEIGE_SHADE)
	var zero := track.position.x + track.size.x * _t(0.0)
	var hx := track.position.x + track.size.x * _t(value)
	_bar.draw_rect(Rect2(Vector2(minf(zero, hx), track.position.y), Vector2(absf(hx - zero), track.size.y)), RetroTheme.SELECT)
	_bar.draw_line(Vector2(zero, track.position.y - 2), Vector2(zero, track.end.y + 2), RetroTheme.BORDER.lightened(0.3), 1.0)
	# knob
	var c := Vector2(hx, sz.y * 0.5)
	# glossy aqua bubble knob
	_bar.draw_circle(c, 5.5, Color("0a72b8"))
	_bar.draw_circle(c, 4.6, RetroTheme.SELECT)
	_bar.draw_circle(c + Vector2(0, 1.4), 3.0, RetroTheme.SELECT_LIGHT.lerp(RetroTheme.SELECT, 0.4))
	_bar.draw_circle(c + Vector2(0, -1.8), 2.2, Color(1, 1, 1, 0.75))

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
	var t := clampf((x - 5.0) / maxf(1.0, _bar.size.x - 10.0), 0.0, 1.0)
	var v := snappedf(lerpf(min_value, max_value, t), 0.01)
	if absf(v) < (max_value - min_value) * 0.02:
		v = 0.0  # gentle snap to the default
	if not is_equal_approx(v, value):
		value_set.emit(v)
