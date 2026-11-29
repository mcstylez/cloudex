class_name ColorPalette
extends GridContainer
## Compact rectangular colour swatches; the selected one gets a gold frame.

signal color_picked(color: Color)

class Swatch extends BaseButton:
	var color := Color.WHITE
	var selected := false
	func _init() -> void:
		focus_mode = Control.FOCUS_NONE
		mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	func _draw() -> void:
		var r := Rect2(Vector2.ZERO, size)
		if selected:
			draw_rect(r, Color("7a3a0c"))
			draw_rect(r.grow(-1), RetroTheme.SELECT)
			draw_rect(r.grow(-2), Color("7a3a0c"))
			draw_rect(r.grow(-3), color)
		else:
			draw_rect(r, RetroTheme.BORDER)
			draw_rect(r.grow(-1), color)
			draw_line(Vector2(1, 1.5), Vector2(size.x - 1, 1.5), color.lightened(0.35))
			draw_line(Vector2(1, size.y - 1.5), Vector2(size.x - 1, size.y - 1.5), color.darkened(0.3))
		if is_hovered() and not selected:
			draw_rect(r.grow(-1), Color(1, 1, 1, 0.25), false, 1.0)

var _swatches: Array = []
var swatch_size := Vector2(20, 13)

func _init() -> void:
	add_theme_constant_override("h_separation", 2)
	add_theme_constant_override("v_separation", 2)

func set_colors(colors: PackedColorArray, cols := 12) -> void:
	if colors.size() > 0 and _swatches.size() == colors.size():
		var same := true
		for i in colors.size():
			same = same and _swatches[i].color.is_equal_approx(colors[i])
		if same:
			return
	columns = cols
	for s in _swatches:
		remove_child(s)
		s.queue_free()
	_swatches.clear()
	for c in colors:
		var s := Swatch.new()
		s.color = c
		s.custom_minimum_size = swatch_size
		s.pressed.connect(func(): color_picked.emit(c))
		s.mouse_entered.connect(s.queue_redraw)
		s.mouse_exited.connect(s.queue_redraw)
		add_child(s)
		_swatches.append(s)

func set_selected(c: Color) -> void:
	for s in _swatches:
		s.selected = s.color.is_equal_approx(c)
		s.queue_redraw()
