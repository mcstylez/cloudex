extends Node
## Dev utility: plays the intro cinematic and screenshots slides 1 and 5.
## godot --path . res://scenes/tests/IntroCapture.tscn -- out=/tmp/intro
var _t := 0.0
var _out := "user://intro"
var cin: IntroCinematic
var _step := 0

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("out="):
			_out = a.substr(4)
	cin = IntroCinematic.new()
	add_child(cin)

func _process(d: float) -> void:
	_t += d
	if _step == 0 and _t > 3.0:
		get_viewport().get_texture().get_image().save_png(_out + "_1.png")
		_step = 1
		cin.index = 3
		cin._busy = false
		cin._next()
	elif _step == 1 and _t > 6.5:
		get_viewport().get_texture().get_image().save_png(_out + "_5.png")
		get_tree().quit()
