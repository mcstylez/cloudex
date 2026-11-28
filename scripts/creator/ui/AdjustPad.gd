class_name AdjustPad
extends HBoxContainer
## Row of small retro icon buttons for moving / scaling / rotating a feature.
## Holding a button repeats the action.

signal adjust(action: String)

const TIPS := {
	"up": "Move up", "down": "Move down", "left": "Move left / closer", "right": "Move right / apart",
	"bigger": "Bigger", "smaller": "Smaller", "wider": "Wider", "narrower": "Narrower",
	"rot_cw": "Rotate clockwise", "rot_ccw": "Rotate anticlockwise",
	"asym_up": "Lopsided: raise one side", "asym_down": "Lopsided: lower one side",
	"flip": "Flip parting", "reset": "Reset this feature",
}

var _hold_timer := Timer.new()
var _held := ""

func _init() -> void:
	add_theme_constant_override("separation", 1)
	add_child(_hold_timer)
	_hold_timer.timeout.connect(_on_repeat)

func set_actions(actions: Array) -> void:
	for c in get_children():
		if c is Button:
			remove_child(c)
			c.queue_free()
	for a in actions:
		var b := Button.new()
		b.icon = Icons.adjust(a)
		b.custom_minimum_size = Vector2(22, 20)
		b.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
		b.tooltip_text = TIPS.get(a, a)
		b.focus_mode = Control.FOCUS_NONE
		b.add_theme_stylebox_override("pressed", RetroTheme.button_pressed())
		b.add_theme_stylebox_override("hover_pressed", RetroTheme.button_pressed())
		var act: String = a
		b.button_down.connect(func(): _start(act))
		b.button_up.connect(_stop)
		add_child(b)

func _start(a: String) -> void:
	_held = a
	adjust.emit(a)
	if a != "reset" and a != "flip":
		_hold_timer.start(0.38)

func _on_repeat() -> void:
	if _held == "":
		_hold_timer.stop()
		return
	adjust.emit(_held)
	_hold_timer.start(0.09)

func _stop() -> void:
	_held = ""
	_hold_timer.stop()
