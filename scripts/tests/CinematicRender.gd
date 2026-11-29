extends Node3D
## Dev utility: renders one intro-cinematic frame to an image, then quits.
## godot --path . res://scenes/tests/CinematicRender.tscn --resolution 1280x720 -- frame=1 out=res://assets/cinematic/frame1.png

var _frames := 0
var _out := ""
var _n := 1

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("frame="):
			_n = int(a.substr(6))
		elif a.begins_with("out="):
			_out = a.substr(4)
	IntroScenes.build(_n, self)

func _process(_d: float) -> void:
	_frames += 1
	if _frames == 8:
		var img := get_viewport().get_texture().get_image()
		img.save_png(_out if _out != "" else "user://intro_frame%d.png" % _n)
		get_tree().quit()
