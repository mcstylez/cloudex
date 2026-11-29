extends Node3D
## Dev utility: renders characters to PNG for visual comparison, then quits.
## godot --path . res://scenes/tests/RenderCheck.tscn -- out=/tmp/x.png mode=face

var _frames := 0
var _out := "user://render_check.png"
var _mode := "body"
var _yaw := 0.0
var _pitch := 0.0
var _hair := ""
var _head := ""

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("out="):
			_out = a.substr(4)
		elif a.begins_with("mode="):
			_mode = a.substr(5)
		elif a.begins_with("yaw="):
			_yaw = float(a.substr(4))
		elif a.begins_with("pitch="):
			_pitch = float(a.substr(6))
		elif a.begins_with("hair="):
			_hair = a.substr(5)
		elif a.begins_with("head="):
			_head = a.substr(5)
	var cam := Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	add_child(cam)
	var light := DirectionalLight3D.new()
	light.rotation_degrees = Vector3(-35, -30, 0)
	light.light_energy = (0.0 if OS.get_cmdline_user_args().has("nolight") else 0.62)
	light.shadow_enabled = false
	add_child(light)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.62, 0.8, 0.93)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(1, 1, 1)
	env.environment.ambient_light_energy = 0.5
	add_child(env)
	if _mode == "geargrid":
		var packs := FeatureDB.ids("backpacks")
		var weaps := FeatureDB.ids("weapons")
		var pets := FeatureDB.ids("pets")
		var petcols := FeatureDB.palette("pets")
		for i in 5:
			var dd := CharacterData.new()
			dd.f("backpack").id = packs[i + 1]
			var cc := CharacterBuilder.build(dd, false)
			cc.position = Vector3(i * 2.6 - 6.0, 0, 0)
			cc.rotation_degrees.y = 150
			add_child(cc)
			var de := CharacterData.new()
			de.f("weapon").id = weaps[i + 1]
			if i < 4:
				de.f("pet").id = pets[i + 1]
				de.f("pet").color = petcols[[0, 3, 2, 6][i]]
			var ce := CharacterBuilder.build(de, false)
			ce.position = Vector3(i * 2.6 - 6.0, -3.8, 0)
			ce.rotation_degrees.y = 20
			add_child(ce)
			ce.rig["ShoulderR"].rotation.x = -1.3
		cam.size = 8.5
		cam.position = Vector3(0, -0.4, 10)
	elif _mode == "newgrid":
		var sets := [["mask", "mask_grin"], ["mask", "mask_goalie"], ["mask", "mask_fox"], ["mask", "mask_grin"]]
		for i in sets.size():
			var dd := CharacterData.new()
			dd.f(sets[i][0]).id = sets[i][1]
			dd.f("beard").color = Color("3a2414")
			var cc := CharacterBuilder.build(dd, false)
			cc.position = Vector3(i * 2.4 - 3.6, 0, 0)
			cc.rotation_degrees.y = [0.0, 55.0, -35.0, 150.0][i]
			add_child(cc)
		cam.size = 5.5
		cam.position = Vector3(0, 1.4, 10)
	elif _mode == "topgrid":
		var tops := FeatureDB.ids("tops")
		var pal := FeatureDB.palette("clothing")
		var tats := FeatureDB.ids("tattoos")
		var marks := FeatureDB.ids("markings")
		for i in tops.size():
			var dd := CharacterData.new()
			dd.f("top").id = tops[i]
			dd.f("top").color = Color("f4f4ee") if OS.get_cmdline_user_args().has("white") else pal[(i * 5 + 1) % pal.size()]
			dd.f("top").color2 = Color("2a50c0") if OS.get_cmdline_user_args().has("white") else pal[(i * 3 + 7) % pal.size()]
			if not OS.get_cmdline_user_args().has("white"):
				dd.f("tattoo").id = tats[i % tats.size()]
				dd.f("markings").id = marks[(i + 3) % marks.size()]
			var cc := CharacterBuilder.build(dd, false)
			cc.position = Vector3((i % 10) * 1.9 - 8.55, -(i / 10) * 3.6, 0)
			add_child(cc)
		cam.size = 11.5
		cam.position = Vector3(0, -2.0, 10)
	elif _mode == "hatgrid":
		var hats := FeatureDB.ids("hats")
		var hairs := ["hair_classic", "hair_afro", "hair_spiky", "hair_long", "hair_ponytail"]
		for i in hats.size() - 1:
			for k in hairs.size():
				var dd := CharacterData.new()
				dd.f("hat").id = hats[i + 1]
				dd.f("hair").id = hairs[k]
				var cc := CharacterBuilder.build(dd, false)
				cc.position = Vector3(i * 2.4 - 8.4, -k * 2.9, 0)
				cc.rotation_degrees.y = _yaw
				add_child(cc)
		cam.size = 15.0
		cam.position = Vector3(0, -3.6, 10)
	elif _mode == "hairgrid":
		var hs := FeatureDB.ids("hairstyles")
		for i in hs.size():
			var d0 := CharacterData.new()
			d0.f("hair").id = hs[i]
			var c0 := CharacterBuilder.build(d0, false)
			c0.position = Vector3((i % 7) * 2.3 - 6.9, -(i / 7) * 2.6, 0)
			c0.rotation_degrees.y = _yaw
			add_child(c0)
		cam.size = 11.0
		cam.position = Vector3(0, -1.6, 10)
	elif _mode == "headgrid":
		var hds := FeatureDB.ids("head_shapes")
		for i in hds.size():
			var d1 := CharacterData.new()
			d1.f("head").id = hds[i]
			var c1 := CharacterBuilder.build(d1, false)
			c1.position = Vector3((i % 7) * 2.3 - 6.9, -(i / 7) * 3.4, 0)
			add_child(c1)
		cam.size = 8.0
		cam.position = Vector3(0, 0.0, 10)
	elif _mode == "grid":
		var rng := RandomNumberGenerator.new()
		rng.seed = 7
		for i in 8:
			var d := CharacterData.new() if i == 0 else CharacterData.random(rng)
			var c := CharacterBuilder.build(d)
			c.position = Vector3((i % 4) * 2.4 - 3.6, -(i / 4) * 3.7, 0)
			add_child(c)
		cam.size = 8.0
		cam.position = Vector3(0, 0.0, 10)
	else:
		var cd := CharacterData.new()
		if _hair != "":
			cd.f("hair").id = _hair
		if _head != "":
			cd.f("head").id = _head
		for a in OS.get_cmdline_user_args():
			if a.begins_with("glasses="):
				cd.f("glasses").id = a.substr(8)
			if a.begins_with("hat="):
				cd.f("hat").id = a.substr(4)
			if a.begins_with("gscale="):
				cd.f("glasses").scale = float(a.substr(7))
				cd.f("glasses").stretch = float(a.substr(7))
		var ch := CharacterBuilder.build(cd, false)
		ch.rotation_degrees = Vector3(_pitch, _yaw, 0)
		add_child(ch)
		if OS.get_cmdline_user_args().has("nohair"):
			ch.find_child("Hair", true, false).visible = false
		if OS.get_cmdline_user_args().has("nohead"):
			var hm := ch.find_child("HeadMesh", true, false)
			if hm: hm.visible = false
		if _mode == "face":
			cam.size = 2.6
			cam.position = Vector3(0, 2.35, 10)
		elif _mode == "side":
			ch.rotation_degrees.y = 60
			cam.size = 4.0
			cam.position = Vector3(0, 1.75, 10)
		else:
			cam.size = 4.0
			cam.position = Vector3(0, 1.75, 10)

func _process(_d: float) -> void:
	_frames += 1
	if _frames == 6:
		var img := get_viewport().get_texture().get_image()
		img.save_png(_out)
		get_tree().quit()
