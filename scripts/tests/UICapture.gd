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
		for a in OS.get_cmdline_user_args():
			if a.begins_with("traits="):
				var ids := a.substr(7).split(",")
				for i in ids.size():
					creator.set_trait(i, ids[i])
		for a in OS.get_cmdline_user_args():
			if a.begins_with("picker="):
				creator.panel.trait_picker = int(a.substr(7))
			if a.begins_with("top="):
				creator.set_feature_id("top", a.substr(4))
			if a.begins_with("tattoo="):
				creator.set_feature_id("tattoo", a.substr(7))
			if a.begins_with("marks="):
				creator.set_feature_id("markings", a.substr(6))
		creator.panel.show_page(_tab, _page)
	if _f == _frames:
		get_viewport().get_texture().get_image().save_png(_out)
		get_tree().quit()
