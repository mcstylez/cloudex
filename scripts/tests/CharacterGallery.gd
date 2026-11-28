extends Node3D
## Shows that characters are fully independent of the creator: loads every
## saved character (plus the autosave) and builds each one with
## CharacterBuilder only. Random characters fill the line-up to 10.
## Run: godot --path . res://scenes/tests/CharacterGallery.tscn

func _ready() -> void:
	var datas: Array = []
	var auto := CharacterSaveManager.load_autosave()
	if auto:
		datas.append(auto)
	for e in CharacterSaveManager.list_saved():
		datas.append(CharacterSaveManager.load_file(e["path"]))
	var rng := RandomNumberGenerator.new()
	rng.seed = 42
	while datas.size() < 10:
		datas.append(CharacterData.random(rng))
	for i in datas.size():
		var ch := CharacterBuilder.build(datas[i])
		ch.position = Vector3((i % 5) * 1.9 - 3.8, 0, -(i / 5) * 2.2)
		add_child(ch)
	var cam := Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.size = 7.5
	cam.position = Vector3(0, 6, 9)
	add_child(cam)
	cam.look_at(Vector3(0, 1.2, -1.1))
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-40, -30, 0)
	sun.light_energy = 0.62
	add_child(sun)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color("b9dc8a")
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color.WHITE
	env.environment.ambient_light_energy = 0.5
	add_child(env)

var _f := 0
func _process(_d: float) -> void:
	_f += 1
	for a in OS.get_cmdline_user_args():
		if a.begins_with("out=") and _f == 10:
			get_viewport().get_texture().get_image().save_png(a.substr(4))
			get_tree().quit()
