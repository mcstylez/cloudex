class_name SubPageStrip
extends HBoxContainer
## Colour-coded editing strip: one coloured chip per sub-page of a category.

signal page_selected(index: int)

class Chip extends BaseButton:
	var label := ""
	var color := Color.WHITE
	var current := false
	func _init() -> void:
		focus_mode = Control.FOCUS_NONE
	func _draw() -> void:
		var r := Rect2(Vector2.ZERO, size)
		var c := color if current else color.lerp(RetroTheme.BEIGE_SHADE, 0.55)
		draw_rect(r, RetroTheme.BORDER)
		draw_rect(r.grow(-1), c)
		draw_line(Vector2(1, 1.5), Vector2(size.x - 1, 1.5), c.lightened(0.4))
		draw_line(Vector2(1, size.y - 1.5), Vector2(size.x - 1, size.y - 1.5), c.darkened(0.35))
		var f := get_theme_default_font()
		var fs := PixelFont.SIZE
		var tw := f.get_string_size(label, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
		var col := RetroTheme.TEXT if current else RetroTheme.TEXT.lerp(c, 0.4)
		draw_string(f, Vector2((size.x - tw) * 0.5, size.y * 0.5 + 3), label, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, col)
		if current:
			draw_rect(Rect2(2, size.y - 3, size.x - 4, 1), RetroTheme.TEXT)

var _chips: Array = []

func set_pages(names: Array, colors: Array) -> void:
	for c in _chips:
		remove_child(c)
		c.queue_free()
	_chips.clear()
	for i in names.size():
		var ch := Chip.new()
		ch.label = names[i]
		ch.color = colors[i]
		var f := PixelFont.get_font()
		ch.custom_minimum_size = Vector2(maxf(26, f.get_string_size(names[i], HORIZONTAL_ALIGNMENT_LEFT, -1, PixelFont.SIZE).x + 8), 16)
		var idx := i
		ch.pressed.connect(func(): page_selected.emit(idx))
		add_child(ch)
		_chips.append(ch)
	visible = names.size() > 1

func set_current(i: int) -> void:
	for k in _chips.size():
		_chips[k].current = k == i
		_chips[k].queue_redraw()
