class_name Joystick
extends Control
## On-screen movement stick (touch or mouse). Emits moved(Vector2) in -1..1,
## y down = towards the camera.

signal moved(v: Vector2)

var _active := -2
var _vec := Vector2.ZERO

func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP

func _gui_input(e: InputEvent) -> void:
	if e is InputEventScreenTouch:
		if e.pressed and _active == -2:
			_active = e.index
			_update(e.position)
		elif not e.pressed and e.index == _active:
			_release()
	elif e is InputEventScreenDrag and e.index == _active:
		_update(e.position)
	elif e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		if e.pressed:
			_active = -1
			_update(e.position)
		elif _active == -1:
			_release()
	elif e is InputEventMouseMotion and _active == -1:
		_update(e.position)

func _update(p: Vector2) -> void:
	var c := size * 0.5
	var r := minf(size.x, size.y) * 0.5
	_vec = ((p - c) / r).limit_length(1.0)
	moved.emit(_vec)
	queue_redraw()

func _release() -> void:
	_active = -2
	_vec = Vector2.ZERO
	moved.emit(_vec)
	queue_redraw()

func _draw() -> void:
	var c := size * 0.5
	var r := minf(size.x, size.y) * 0.5
	draw_circle(c, r, Color(1, 1, 1, 0.25))
	draw_arc(c, r - 0.5, 0, TAU, 48, Color(1, 1, 1, 0.8), 1.0, true)
	var k := c + _vec * r * 0.55
	draw_circle(k, r * 0.42, Color("0a72b8"))
	draw_circle(k, r * 0.38, RetroTheme.SELECT)
	draw_circle(k + Vector2(0, r * 0.12), r * 0.24, RetroTheme.SELECT_LIGHT.lerp(RetroTheme.SELECT, 0.4))
	draw_circle(k + Vector2(0, -r * 0.16), r * 0.18, Color(1, 1, 1, 0.6))
