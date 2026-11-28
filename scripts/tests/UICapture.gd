extends Node
## Dev utility: opens the creator, optionally switches tab/page, saves a screenshot.
## args: out=path tab=N page=N frames=N
var _f := 0
var _out := "user://ui.png"
var _tab := 0
var _page := 0
var _frames := 40
var creator

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.split("=")
		if kv.size() == 2:
			match kv[0]:
				"out": _out = kv[1]
				"tab": _tab = int(kv[1])
				"page": _page = int(kv[1])
				"frames": _frames = int(kv[1])
	creator = load("res://scenes/creator/CharacterCreator.tscn").instantiate()
	add_child(creator)

func _process(_d: float) -> void:
	_f += 1
	if _f == 3:
		creator.panel.show_page(_tab, _page)
	if _f == _frames:
		get_viewport().get_texture().get_image().save_png(_out)
		get_tree().quit()
