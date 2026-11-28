class_name GoldCircleButton
extends BaseButton
## Gold circular "next" arrow button.

@export var direction := 1  # 1 = right arrow, -1 = left

func _init() -> void:
	focus_mode = Control.FOCUS_NONE
	custom_minimum_size = Vector2(26, 26)
	mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND

func _notification(what: int) -> void:
	if what == NOTIFICATION_MOUSE_ENTER or what == NOTIFICATION_MOUSE_EXIT:
		queue_redraw()

func _toggled(_on: bool) -> void:
	queue_redraw()

func _pressed() -> void:
	queue_redraw()

func _draw() -> void:
	var c := size * 0.5
	var r := minf(size.x, size.y) * 0.5 - 0.5
	var down := button_pressed or get_draw_mode() == DRAW_PRESSED
	draw_circle(c, r, Color("5a3608"))
	draw_circle(c, r - 1, RetroTheme.GOLD_DARK if down else RetroTheme.GOLD_LIGHT)
	draw_circle(c + Vector2(0.5, 0.5) * (-1 if down else 1), r - 2.2, RetroTheme.GOLD if not is_hovered() else RetroTheme.GOLD.lightened(0.15))
	var d := float(direction)
	var s := r * 0.55
	var off := Vector2(1, 1) if down else Vector2.ZERO
	var pts := PackedVector2Array([c + off + Vector2(-s * 0.5 * d, -s), c + off + Vector2(s * 0.8 * d, 0), c + off + Vector2(-s * 0.5 * d, s)])
	draw_colored_polygon(pts, Color("5a3608"))
	draw_colored_polygon(PackedVector2Array([pts[0] + Vector2(d, 2), pts[1] + Vector2(-2 * d, 0), pts[2] + Vector2(d, -2)]), Color.WHITE)
