class_name Homestead
extends Node3D
## The first playable area: a log cabin in a forest (data/game/homestead.json).
## - Opening sequence on a new game: the camera drifts over the trees to the
##   cabin and the player's character steps out of the door.
## - Walk anywhere inside the 50x70 stone wall (WASD / arrows / on-screen stick).
## - Walk into the door: it opens, the screen fades and you are inside the 5x7
##   cabin (and back out the same way).
## - Hammer: build mode on the grid (move, rotate, place from storage, put
##   things in the house or settlement storage). Works inside and outside.
## - TouchAble phone with the Inventory app (storage only; buildings, food, items).
## - Menu (three lines): settings (autosave), saves (3 slots + autosave), return to menu.

const FIELD_SCENE := "res://scenes/field/CharacterField.tscn"
const SELECT_SCENE := "res://scenes/game/CharacterSelect.tscn"
const CAM_OUT := Vector3(0, 7.2, 7.8)
const CAM_IN := Vector3(0, 7.6, 7.4)
const INSIDE_OFFSET := Vector3(400, 0, 0)  # the cabin interior lives far away in the same scene

var D: Dictionary
var T := 1.2
var CAB: Dictionary
var OUT: Dictionary
var INS: Dictionary
var state: Dictionary
var settings: Dictionary
var where := "outside"
var areas := {}        # where -> {root, objects, door, w, d}
var player: MiiCharacter
var pdata: CharacterData
var ppos := Vector2.ZERO   # world units within the current area
var pdir := 0.0
var pwalk := 0.0
var pphase := 0.0
var busy := false
var camera := Camera3D.new()
var _cam_init := false
var _t := 0.0
var _last_auto := 0.0
var _play_start := 0.0
var _opening := {}
var joy_vec := Vector2.ZERO
var sit := {}          # seat state (see _run_sit)
var sit_btn: Button
var prun := 0.0
var _env: Environment

# build mode
var build_on := false
var sel: Dictionary = {}
var ghost: Dictionary = {}     # {o, original, node, err}
var _grid: MeshInstance3D
var _sel_pad: MeshInstance3D

# ui
var ui := CanvasLayer.new()
var root_ui := Control.new()
var where_label: Label
var build_btn: Button
var build_bar: PanelContainer
var build_flow := HFlowContainer.new()
var toast_label: Label
var fade_rect := ColorRect.new()
var caption: Label
var bars: Array = []
var phone: Control
var phone_screen: VBoxContainer
var phone_app := ""
var phone_store := "house"
var phone_tab := "items"
var phone_wall := TextureRect.new()
var phone_body: PanelContainer
var phone_style: StyleBoxFlat
var phone_home_btn: Button
var _walls := {}
var menu: PanelContainer
var _thumbs := {}
var joystick: Control

func _ready() -> void:
	D = WorldBuilder.data()
	T = WorldBuilder.tile()
	OUT = D["outside"]
	CAB = OUT["cabin"]
	INS = D["inside"]
	settings = GameState.settings()
	_build_world()
	_build_ui()
	var uid := CharacterPool.player_uid()
	var saved_path := CharacterSaveManager.DIR + uid + ".json"
	if uid == "" or not FileAccess.file_exists(saved_path):
		get_tree().change_scene_to_file.call_deferred(SELECT_SCENE)
		return
	var auto := GameState.load_slot("auto")
	if not auto.is_empty() and auto.get("player", "") == uid:
		start(auto, false)
	else:
		start(_tidy(GameState.new_state(uid)), true)

static func _tidy(s: Dictionary) -> Dictionary:
	for w in ["outside", "inside"]:
		for o in s["placed"][w]:
			o["x"] = int(o["x"])
			o["z"] = int(o["z"])
			o["rot"] = int(o["rot"])
	return s

# ---------------------------------------------------------------- world
func _build_world() -> void:
	var env := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color("bfe9ff")
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color.WHITE
	e.ambient_light_energy = 0.55
	e.fog_enabled = true
	e.fog_light_color = Color("bfe9ff")
	e.fog_density = 0.005
	env.environment = e
	_env = e
	add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, -30, 0)
	sun.light_energy = 0.75
	add_child(sun)
	camera.fov = 45
	camera.far = 300
	add_child(camera)
	for w in ["outside", "inside"]:
		var r := Node3D.new()
		r.name = w.capitalize()
		add_child(r)
		var objs := Node3D.new()
		r.add_child(objs)
		var info: Dictionary = WorldBuilder.build_outside(r) if w == "outside" else WorldBuilder.build_inside(r)
		if w == "inside":
			r.position = INSIDE_OFFSET
			var floor_dark := MeshInstance3D.new()   # darkness around the room
			var pm := PlaneMesh.new()
			pm.size = Vector2(60, 60)
			floor_dark.mesh = pm
			floor_dark.material_override = WorldBuilder.mat("#241a14")
			floor_dark.position = Vector3(float(INS["w"]) * T / 2.0, -0.08, float(INS["d"]) * T / 2.0)
			r.add_child(floor_dark)
		areas[w] = {"root": r, "objects": objs, "door": info["door"], "w": int((OUT if w == "outside" else INS)["w"]), "d": int((OUT if w == "outside" else INS)["d"])}

func _rebuild_objects(w: String) -> void:
	var objs: Node3D = areas[w]["objects"]
	for c in objs.get_children():
		objs.remove_child(c)
		c.queue_free()
	for o in state["placed"][w]:
		objs.add_child(WorldBuilder.object_node(o))

func start(s: Dictionary, opening: bool) -> void:
	state = s
	for w in ["outside", "inside"]:
		_rebuild_objects(w)
	if player:
		player.queue_free()
	pdata = CharacterSaveManager.load_file(CharacterSaveManager.DIR + String(state["player"]) + ".json")
	player = CharacterBuilder.build(pdata, false)
	add_child(player)
	player.scale = Vector3.ONE * float(D.get("character_scale", 0.42))
	ppos = Vector2(float(state["pos"][0]), float(state["pos"][1])) * T
	sit = {}
	Settlement.ensure(state)
	OralApp.tabs = []
	OralApp.active = "home"
	pdir = float(state.get("dir", 0.0))
	_set_area(String(state.get("where", "outside")))
	_close_build()
	_play_start = _now()
	_last_auto = _now()
	if opening:
		_start_opening()
	else:
		_toast("Welcome back, %s!" % (pdata.character_name if pdata.character_name != "" else "friend"))

func _set_area(w: String) -> void:
	where = w
	areas["outside"]["root"].visible = w == "outside"
	areas["inside"]["root"].visible = w == "inside"
	where_label.visible = false
	_env.fog_enabled = w == "outside"  # distant trees fade into the haze; no fog indoors
	_env.background_color = Color("bfe9ff") if w == "outside" else Color("241a14")
	_cam_init = false

func _now() -> float:
	return Time.get_ticks_msec() / 1000.0

func _area_origin() -> Vector3:
	return INSIDE_OFFSET if where == "inside" else Vector3.ZERO

# ---------------------------------------------------------------- tiles
func _blocked(w: String, ignore: Dictionary = {}) -> Dictionary:
	var b := {}
	if w == "outside":
		for x in range(int(CAB["x"]), int(CAB["x"]) + int(CAB["w"])):
			for z in range(int(CAB["z"]), int(CAB["z"]) + int(CAB["d"])):
				b[Vector2i(x, z)] = true
		var trees: Array = D["trees"]
		for i in int(D["inner_trees"]):
			b[Vector2i(int(trees[i][0]), int(trees[i][1]))] = true
	for o in state["placed"][w]:
		if o == ignore or WorldBuilder.obj_def(o["id"]).has("mount") or WorldBuilder.obj_def(o["id"]).has("floor"):
			continue
		var s := WorldBuilder.obj_size(o["id"], o["rot"])
		for x in range(o["x"], o["x"] + s.x):
			for z in range(o["z"], o["z"] + s.y):
				b[Vector2i(x, z)] = true
	return b

func _reserved(w: String) -> Vector2i:
	if w == "outside":
		return Vector2i(int(CAB["x"]) + int(floor(float(CAB["door_x"]))), int(CAB["z"]) + int(CAB["d"]))
	return Vector2i(int(floor(float(INS["door_x"]))), int(INS["d"]) - 1)

func _player_tile() -> Vector2i:
	return Vector2i(int(floor(ppos.x / T)), int(floor(ppos.y / T)))

func _walkable(p: Vector2, blocked: Dictionary) -> bool:
	var r := 0.22
	var A: Dictionary = areas[where]
	if p.x < r or p.y < r or p.x > A["w"] * T - r or p.y > A["d"] * T - r:
		return false
	for d in [Vector2(-r, -r), Vector2(r, -r), Vector2(-r, r), Vector2(r, r)]:
		if blocked.has(Vector2i(int(floor((p.x + d.x) / T)), int(floor((p.y + d.y) / T)))):
			return false
	return true

func _place_error(o: Dictionary, ignore: Dictionary = {}) -> String:
	var def := WorldBuilder.obj_def(o["id"])
	var A: Dictionary = areas[where]
	var s := WorldBuilder.obj_size(o["id"], o["rot"])
	if def["where"] != "both" and def["where"] != where:
		return "%s can only go %s." % [def["name"], def["where"]]
	if o["x"] < 0 or o["z"] < 0 or o["x"] + s.x > A["w"] or o["z"] + s.y > A["d"]:
		return "Out of bounds."
	if def.get("mount", "") == "wall":
		if not (o["z"] == 0 or o["x"] == 0 or o["x"] + s.x == A["w"]):
			return "Hang it on a wall."
		for p in state["placed"][where]:
			if p != ignore and WorldBuilder.obj_def(p["id"]).has("mount") and p["x"] == o["x"] and p["z"] == o["z"]:
				return "Something is already hanging there."
		return ""
	if def.has("floor"):   # rugs go anywhere, just not on another rug
		for p in state["placed"][where]:
			if p != ignore and WorldBuilder.obj_def(p["id"]).has("floor"):
				var ps := WorldBuilder.obj_size(p["id"], p["rot"])
				if o["x"] < p["x"] + ps.x and p["x"] < o["x"] + s.x and o["z"] < p["z"] + ps.y and p["z"] < o["z"] + s.y:
					return "There's already a rug there."
		return ""
	var blocked := _blocked(where, ignore)
	var res := _reserved(where)
	var pt := _player_tile()
	for x in range(o["x"], o["x"] + s.x):
		for z in range(o["z"], o["z"] + s.y):
			var c := Vector2i(x, z)
			if blocked.has(c):
				return "Something is in the way."
			if c == res:
				return "Keep the doorway clear."
			if c == pt:
				return "You're standing there."
	return ""

func _wall_rot(o: Dictionary) -> int:
	var A: Dictionary = areas[where]
	var s := WorldBuilder.obj_size(o["id"], 0)
	if o["z"] == 0:
		return 0
	if o["x"] == 0:
		return 3
	if o["x"] + s.x == A["w"]:
		return 1
	return 0

# ---------------------------------------------------------------- loop
func _process(delta: float) -> void:
	if state.is_empty() or player == null:
		return
	delta = minf(delta, 0.1)
	_t += delta
	var mv := Vector2.ZERO
	if not busy and ghost.is_empty() and not phone.visible and not menu.visible:
		mv.x = (1.0 if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT) else 0.0) - (1.0 if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT) else 0.0)
		mv.y = (1.0 if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN) else 0.0) - (1.0 if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP) else 0.0)
		mv += joy_vec
		if mv.length() > 1.0:
			mv = mv.normalized()
	var moving := mv.length() > 0.08
	if not sit.is_empty() and sit["phase"] == "seated" and moving:
		sit["phase"] = "stand"   # moving stands you up
		sit["t"] = 0.0
	var sitting := _run_sit(delta)
	if sitting:
		moving = false
	# run with Shift, or by pushing the stick to its edge
	var running := moving and (Input.is_key_pressed(KEY_SHIFT) or joy_vec.length() > 0.92)
	if moving:
		var np := ppos + mv * (5.6 if running else 3.0) * delta
		if where == "outside":
			var dx := (float(CAB["x"]) + float(CAB["door_x"])) * T
			var front := (float(CAB["z"]) + float(CAB["d"])) * T
			if mv.y < -0.3 and absf(ppos.x - dx) < 0.45 * T and np.y < front + 0.3:
				_use_door("inside")
		else:
			if mv.y > 0.3 and absf(ppos.x - float(INS["door_x"]) * T) < 0.45 * T and np.y > (float(INS["d"]) - 0.25) * T:
				_use_door("outside")
		if not busy:
			var blocked := _blocked(where)
			if _walkable(np, blocked):
				ppos = np
			elif _walkable(Vector2(np.x, ppos.y), blocked):
				ppos.x = np.x
			elif _walkable(Vector2(ppos.x, np.y), blocked):
				ppos.y = np.y
			pdir = lerp_angle(pdir, atan2(mv.x, mv.y), 1.0 - exp(-delta * 12.0))
	if not sitting:
		_animate_player(delta, moving or bool(_opening.get("walking", false)), running)
	_update_sit_button()
	if not _opening.is_empty():
		_run_opening(delta)
	else:
		_follow_camera(delta)
	if settings.get("enabled", true) and _now() - _last_auto > int(settings["minutes"]) * 60.0 and not busy:
		_autosave()

func _animate_player(delta: float, moving: bool, running := false) -> void:
	var r := player.rig
	player.position = _area_origin() + Vector3(ppos.x, 0, ppos.y)
	player.rotation.y = pdir
	pwalk = clampf(pwalk + (1.0 if moving else -1.0) * delta * 5.0, 0.0, 1.0)
	prun = clampf(prun + (1.0 if running and moving else -1.0) * delta * 4.0, 0.0, 1.0)
	pphase += delta * (lerpf(9.0, 14.0, prun) if moving else 1.4)
	var amt := pwalk
	var swing := lerpf(0.8, 1.3, prun) * amt
	var hip: Vector3 = r.Hips.get_meta("rest_position", Vector3.ZERO)
	r.Hips.position = hip + Vector3(0, absf(sin(pphase)) * lerpf(0.07, 0.14, prun) * amt, 0)
	var lean := 0.06 * amt + 0.3 * prun   # the field's running lean
	r.Chest.rotation = r.Chest.get_meta("rest_rotation", Vector3.ZERO) + Vector3(lean, sin(pphase) * 0.06 * amt, 0)
	r.Head.rotation = r.Head.get_meta("rest_rotation", Vector3.ZERO) + Vector3(-lean - 0.06, sin(_t * 0.7) * 0.1 * (1.0 - amt), sin(pphase) * 0.04 * prun)
	r.ShoulderL.rotation = r.ShoulderL.get_meta("rest_rotation", Vector3.ZERO) + Vector3(sin(pphase) * swing, 0, 0.25 * prun)
	r.ShoulderR.rotation = r.ShoulderR.get_meta("rest_rotation", Vector3.ZERO) + Vector3(-sin(pphase) * swing, 0, -0.25 * prun)

func _flicker() -> void:
	for n in areas[where]["objects"].find_children("*", "MeshInstance3D", true, false):
		if n.has_meta("glow"):
			if not n.has_meta("sy"):
				n.set_meta("sy", n.scale.y)
			var k := 1.0 + 0.08 * sin(_t * 23.0 + n.get_instance_id() % 7) + 0.05 * sin(_t * 13.0 + n.get_instance_id() % 5)
			n.scale.y = float(n.get_meta("sy")) * k

func _cam_target() -> Vector3:
	if where == "outside":
		return Vector3(ppos.x, 0.6, ppos.y)
	return INSIDE_OFFSET + Vector3(lerpf(float(INS["w"]) * T / 2.0, ppos.x, 0.35), 0.5, lerpf(float(INS["d"]) * T / 2.0, ppos.y, 0.35))

func _follow_camera(delta: float) -> void:
	# portrait screens keep the width in view instead of the height
	var vs := get_viewport().get_visible_rect().size
	camera.keep_aspect = Camera3D.KEEP_WIDTH if vs.y > vs.x else Camera3D.KEEP_HEIGHT
	camera.fov = 70.0 if vs.y > vs.x else 45.0
	var off := CAM_OUT if where == "outside" else CAM_IN
	var want := _cam_target() + off
	if not _cam_init:
		camera.position = want
		_cam_init = true
	else:
		camera.position = camera.position.lerp(want, 1.0 - exp(-delta * 6.0))
	camera.look_at(camera.position - off)

# ---------------------------------------------------------------- doors
func _swing(door: Node3D, open: bool, secs: float) -> void:
	var tw := create_tween()
	tw.tween_property(door, "rotation:y", PI * 0.55 if open else 0.0, secs).set_trans(Tween.TRANS_SINE)
	await tw.finished

func _fade(on: bool, secs := 0.35) -> void:
	var tw := create_tween()
	tw.tween_property(fade_rect, "color:a", 1.0 if on else 0.0, secs)
	await tw.finished

func _use_door(to: String) -> void:
	if busy:
		return
	busy = true
	_close_build()
	var from_door: Node3D = areas[where]["door"]
	await _swing(from_door, true, 0.38)
	await _fade(true)
	from_door.rotation.y = 0.0
	_set_area(to)
	if to == "inside":
		ppos = Vector2(float(INS["door_x"]), float(INS["d"]) - 0.75) * T
		pdir = PI
	else:
		ppos = Vector2(float(CAB["x"]) + float(CAB["door_x"]), float(CAB["z"]) + float(CAB["d"]) + 0.85) * T
		pdir = 0.0
	_follow_camera(0.0)
	_animate_player(0.0, false)
	var to_door: Node3D = areas[to]["door"]
	to_door.rotation.y = PI * 0.55
	await _fade(false)
	await _swing(to_door, false, 0.38)
	busy = false

# ---------------------------------------------------------------- opening
func _start_opening() -> void:
	busy = true
	ppos = Vector2(float(CAB["x"]) + float(CAB["door_x"]), float(CAB["z"]) + float(CAB["d"]) - 0.3) * T
	pdir = 0.0
	player.visible = false
	_opening = {"t": 0.0, "stage": 0, "walking": false}
	caption.text = ("%s's cabin in the woods" % pdata.character_name) if pdata.character_name != "" else "Your cabin in the woods"
	create_tween().tween_property(caption, "modulate:a", 1.0, 1.0)
	for b in bars:
		b.visible = true
	_set_hud_visible(false)

func _run_opening(delta: float) -> void:
	var O := _opening
	O["t"] = float(O.get("t", 99.0)) + delta
	O["stage"] = int(O.get("stage", 3))
	var t: float = O["t"]
	var cab := Vector3((float(CAB["x"]) + 1.5) * T, 1.0, (float(CAB["z"]) + 2.5) * T)
	var stop := Vector3(ppos.x, 0.6, (float(CAB["z"]) + float(CAB["d"]) + 0.9) * T)
	var u := smoothstep(0.0, 6.5, t)
	camera.position = (cab + Vector3(-9, 11, 18)).lerp(stop + CAM_OUT, u)
	camera.look_at(cab.lerp(stop, u))
	var door: Node3D = areas["outside"]["door"]
	if int(O["stage"]) == 0 and t > 2.2:
		O["stage"] = 1
		_swing(door, true, 0.5)
	if int(O["stage"]) == 1 and t > 2.8:
		O["stage"] = 2
		player.visible = true
	if int(O["stage"]) == 2:
		var tz: float = (float(CAB["z"]) + float(CAB["d"]) + 0.9) * T
		O["walking"] = ppos.y < tz
		if O["walking"]:
			ppos.y = minf(tz, ppos.y + 1.6 * delta)
		else:
			O["stage"] = 3
			_swing(door, false, 0.5)
	if bool(O.get("skip", false)) or t > 7.0:
		player.visible = true
		ppos.y = (float(CAB["z"]) + float(CAB["d"]) + 0.9) * T
		door.rotation.y = 0.0
		_opening = {}
		busy = false
		_cam_init = false
		create_tween().tween_property(caption, "modulate:a", 0.0, 0.6)
		for b in bars:
			b.visible = false
		_set_hud_visible(true)

func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo:
		if e.keycode == KEY_E and ghost.is_empty() and _opening.is_empty():
			_toggle_sit()
		if not _opening.is_empty() and (e.keycode == KEY_ENTER or e.keycode == KEY_SPACE):
			_opening["skip"] = true
		if not ghost.is_empty():
			var mv := {KEY_LEFT: Vector2i(-1, 0), KEY_RIGHT: Vector2i(1, 0), KEY_UP: Vector2i(0, -1), KEY_DOWN: Vector2i(0, 1)}
			if mv.has(e.keycode):
				ghost["o"]["x"] += mv[e.keycode].x
				ghost["o"]["z"] += mv[e.keycode].y
				_update_ghost()
			elif e.keycode == KEY_ENTER:
				_place_ghost()
			elif e.keycode == KEY_R:
				_rotate_ghost()
	var pos := Vector2(-1, -1)
	if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
		pos = e.position
	elif e is InputEventScreenTouch and e.pressed:
		pos = e.position
	if pos.x >= 0.0 and build_on and not busy:
		_build_tap(pos)

# ---------------------------------------------------------------- build mode
func _open_build() -> void:
	if busy:
		return
	_leave_seat()
	build_on = true
	build_btn.add_theme_stylebox_override("normal", RetroTheme.gold_box())
	build_bar.visible = true
	var A: Dictionary = areas[where]
	var im := ImmediateMesh.new()
	im.surface_begin(Mesh.PRIMITIVE_LINES)
	for x in int(A["w"]) + 1:
		im.surface_add_vertex(Vector3(x * T, 0.02, 0))
		im.surface_add_vertex(Vector3(x * T, 0.02, int(A["d"]) * T))
	for z in int(A["d"]) + 1:
		im.surface_add_vertex(Vector3(0, 0.02, z * T))
		im.surface_add_vertex(Vector3(int(A["w"]) * T, 0.02, z * T))
	im.surface_end()
	_grid = MeshInstance3D.new()
	_grid.mesh = im
	var gm := StandardMaterial3D.new()
	gm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	gm.albedo_color = Color(1, 1, 1, 0.45)
	gm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_grid.material_override = gm
	A["root"].add_child(_grid)
	_fill_build_bar()

func _close_build() -> void:
	if not ghost.is_empty():
		_cancel_ghost()
	build_on = false
	sel = {}
	if build_btn:
		build_btn.add_theme_stylebox_override("normal", RetroTheme.button_selected())
	if build_bar:
		build_bar.visible = false
	if _grid:
		_grid.queue_free()
		_grid = null
	if _sel_pad:
		_sel_pad.queue_free()
		_sel_pad = null

func _pad(o: Dictionary, col: Color) -> MeshInstance3D:
	var s := WorldBuilder.obj_size(o["id"], o["rot"])
	var m := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(s.x, s.y) * T
	m.mesh = pm
	var mt := StandardMaterial3D.new()
	mt.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mt.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mt.albedo_color = col
	m.material_override = mt
	m.position = Vector3(o["x"] + s.x / 2.0, 0.03, o["z"] + s.y / 2.0) * T
	return m

func _storage_list() -> Array:
	var out := []
	for w in ["house", "settlement"]:
		for id in state["storage"][w]:
			if int(state["storage"][w][id]) > 0:
				out.append({"id": id, "n": int(state["storage"][w][id]), "where": w})
	return out

func _fill_build_bar() -> void:
	for c in build_flow.get_children():
		build_flow.remove_child(c)
		c.queue_free()
	if not ghost.is_empty():
		var def := WorldBuilder.obj_def(ghost["o"]["id"])
		build_flow.add_child(_label(def["name"], true))
		build_flow.add_child(_label(ghost["err"] if ghost["err"] != "" else "Tap a square (or use the arrow keys)."))
		if not def.has("mount"):
			build_flow.add_child(AeroUI.button("ROTATE", "white", _rotate_ghost))
		var pl := AeroUI.button("PLACE", "green", _place_ghost)
		pl.disabled = ghost["err"] != ""
		build_flow.add_child(pl)
		build_flow.add_child(AeroUI.button("CANCEL", "white", _cancel_ghost))
		return
	if not sel.is_empty():
		var o: Dictionary = sel
		var def := WorldBuilder.obj_def(o["id"])
		build_flow.add_child(_label(def["name"], true))
		build_flow.add_child(AeroUI.button("MOVE", "blue", func(): _start_ghost(o.duplicate(), o)))
		if not def.has("mount"):
			build_flow.add_child(AeroUI.button("ROTATE", "white", func():
				var nr := o.duplicate()
				nr["rot"] = (int(o["rot"]) + 1) % 4
				var err := _place_error(nr, o)
				if err != "":
					_toast(err)
					return
				o["rot"] = nr["rot"]
				_after_build_change()
				_select(o)))
		# STORE: into the house storage inside, the settlement storage outside
		build_flow.add_child(AeroUI.button("STORE", "white", func(): _store(o, "house" if where == "inside" else "settlement")))
		build_flow.add_child(AeroUI.button("DONE", "white", func(): _select({})))
		return
	var items := _storage_list()
	build_flow.add_child(_label("Tap something you've placed to move or store it, or place from storage:" if not items.is_empty() else "Tap something you've placed to move it or put it in storage."))
	for it in items:
		var it2: Dictionary = it
		build_flow.add_child(AeroUI.button("%s x%d (%s)" % [WorldBuilder.obj_def(it2["id"])["name"], it2["n"], "House" if it2["where"] == "house" else "Settlement"], "white", func():
			var pt := _player_tile()
			_start_ghost({"id": it2["id"], "x": pt.x, "z": pt.y - 2, "rot": 0, "from": it2["where"]}, {})))
	build_flow.add_child(AeroUI.button("DONE", "green", _close_build))

func _select(o: Dictionary) -> void:
	sel = o
	if _sel_pad:
		_sel_pad.queue_free()
		_sel_pad = null
	if not o.is_empty():
		_sel_pad = _pad(o, Color(0.16, 0.65, 0.95, 0.4))
		areas[where]["root"].add_child(_sel_pad)
	_fill_build_bar()

func _start_ghost(o: Dictionary, original: Dictionary) -> void:
	_select({})
	if not original.is_empty():
		state["placed"][where].erase(original)
		_rebuild_objects(where)
	ghost = {"o": o, "original": original, "node": null, "err": ""}
	_update_ghost()

func _update_ghost() -> void:
	if ghost.is_empty():
		return
	var o: Dictionary = ghost["o"]
	if WorldBuilder.obj_def(o["id"]).has("mount"):
		o["rot"] = _wall_rot(o)
	ghost["err"] = _place_error(o)
	if ghost["node"]:
		ghost["node"].queue_free()
	var ok: bool = ghost["err"] == ""
	var col := Color(0.37, 0.88, 0.48, 0.6) if ok else Color(1.0, 0.35, 0.29, 0.6)
	var gm := StandardMaterial3D.new()
	gm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	gm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	gm.albedo_color = col
	var g := Node3D.new()
	g.add_child(WorldBuilder.object_node(o, gm))
	g.add_child(_pad(o, Color(col.r, col.g, col.b, 0.35)))
	areas[where]["root"].add_child(g)
	ghost["node"] = g
	_fill_build_bar()

func _rotate_ghost() -> void:
	if ghost.is_empty() or WorldBuilder.obj_def(ghost["o"]["id"]).has("mount"):
		return
	ghost["o"]["rot"] = (int(ghost["o"]["rot"]) + 1) % 4
	_update_ghost()

func _place_ghost() -> void:
	if ghost.is_empty() or ghost["err"] != "":
		return
	var g: Dictionary = ghost["o"]
	var o := {"id": g["id"], "x": int(g["x"]), "z": int(g["z"]), "rot": int(g["rot"])}
	if (ghost["original"] as Dictionary).is_empty():
		var st: Dictionary = state["storage"][g["from"]]
		st[o["id"]] = int(st.get(o["id"], 1)) - 1
		if int(st[o["id"]]) <= 0:
			st.erase(o["id"])
	state["placed"][where].append(o)
	ghost["node"].queue_free()
	ghost = {}
	_after_build_change()

func _cancel_ghost() -> void:
	if ghost.is_empty():
		return
	ghost["node"].queue_free()
	if not (ghost["original"] as Dictionary).is_empty():
		state["placed"][where].append(ghost["original"])
	ghost = {}
	_rebuild_objects(where)
	_fill_build_bar()

func _store(o: Dictionary, to: String) -> void:
	state["placed"][where].erase(o)
	var st: Dictionary = state["storage"][to]
	st[o["id"]] = int(st.get(o["id"], 0)) + 1
	_toast("%s stored" % WorldBuilder.obj_def(o["id"])["name"])
	_select({})
	_after_build_change()

func _after_build_change() -> void:
	_rebuild_objects(where)
	_fill_build_bar()

## Taps in build mode: move the ghost to the tapped square, or select what's there.
func _build_tap(pos: Vector2) -> void:
	if phone.visible or menu.visible:
		return
	var from := camera.project_ray_origin(pos)
	var dir := camera.project_ray_normal(pos)
	if absf(dir.y) < 0.0001:
		return
	var hit := from + dir * (-from.y / dir.y) - _area_origin()
	var tx := int(floor(hit.x / T))
	var tz := int(floor(hit.z / T))
	if not ghost.is_empty():
		var s := WorldBuilder.obj_size(ghost["o"]["id"], ghost["o"]["rot"])
		ghost["o"]["x"] = int(round(hit.x / T - s.x / 2.0))
		ghost["o"]["z"] = int(round(hit.z / T - s.y / 2.0))
		_update_ghost()
		return
	var rug := {}
	for o in state["placed"][where]:
		var s := WorldBuilder.obj_size(o["id"], o["rot"])
		if tx >= o["x"] and tx < o["x"] + s.x and tz >= o["z"] and tz < o["z"] + s.y:
			if WorldBuilder.obj_def(o["id"]).has("floor"):
				rug = o
				continue
			_select(o)
			return
	_select(rug)

# ---------------------------------------------------------------- saves
func snapshot() -> Dictionary:
	var sp: Vector2 = sit["seat"]["front"] if not sit.is_empty() else ppos
	state["pos"] = [sp.x / T, sp.y / T]
	state["dir"] = pdir
	state["where"] = where
	state["playTime"] = float(state.get("playTime", 0.0)) + _now() - _play_start
	_play_start = _now()
	return state.duplicate(true)

func save_to(slot: String, quiet := false) -> bool:
	var ok := GameState.save_slot(slot, snapshot())
	if not quiet or not ok:
		_toast(("Autosaved" if slot == "auto" else "Saved") if ok else "Couldn't save")
	return ok

## Autosave runs on a fixed schedule only (settings: on/off and every N minutes).
func _autosave() -> void:
	if not settings.get("enabled", true):
		return
	save_to("auto", true)
	_toast("Autosaved")
	_last_auto = _now()

func _toast(text: String) -> void:
	toast_label.text = "  " + text + "  "
	toast_label.modulate.a = 1.0
	var tw := create_tween()
	tw.tween_interval(1.4)
	tw.tween_property(toast_label, "modulate:a", 0.0, 0.3)

# ---------------------------------------------------------------- ui
func _label(text: String, bold := false) -> Label:
	var l := Label.new()
	l.text = text
	if not bold:
		l.add_theme_color_override("font_color", Color("0b5a8e"))
	l.add_theme_font_size_override("font_size", 11 if not bold else 12)
	return l

func _round_button(icon: String, tip: String, cb: Callable) -> Button:
	var b := AeroUI.button(icon, "blue", cb)
	b.tooltip_text = tip
	b.custom_minimum_size = Vector2(34, 34)
	b.add_theme_font_size_override("font_size", 16)
	return b

func _set_hud_visible(v: bool) -> void:
	for n in [build_btn, joystick]:
		n.visible = v
	for n in root_ui.get_node("Hud").get_children():
		n.visible = v

func _build_ui() -> void:
	add_child(ui)
	root_ui.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root_ui.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root_ui.theme = RetroTheme.get_theme()
	ui.add_child(root_ui)
	var hud := HBoxContainer.new()
	hud.name = "Hud"
	hud.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	hud.offset_left = 8
	hud.offset_right = -8
	hud.offset_top = 8
	hud.add_theme_constant_override("separation", 6)
	root_ui.add_child(hud)
	where_label = AeroUI.plaque("")   # (area name no longer shown)
	where_label.visible = false   # kept for compatibility, not added to the HUD
	var sp := Control.new()
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sp.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud.add_child(sp)
	build_btn = _round_button("⚒", "Build (hammer)", func(): _close_build() if build_on else _open_build())
	hud.add_child(build_btn)
	hud.add_child(_round_button("☎", "TouchAble phone", _open_phone))
	hud.add_child(_round_button("≡", "Menu", func(): _open_menu("settings")))
	# build bar
	build_bar = AeroUI.glass_panel(6)
	build_bar.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	build_bar.offset_left = 130
	build_bar.offset_right = -8
	build_bar.offset_top = -64
	build_bar.offset_bottom = -8
	build_bar.grow_vertical = Control.GROW_DIRECTION_BEGIN
	build_flow.add_theme_constant_override("h_separation", 4)
	build_flow.add_theme_constant_override("v_separation", 4)
	build_bar.add_child(build_flow)
	build_bar.visible = false
	root_ui.add_child(build_bar)
	# joystick
	joystick = Joystick.new()
	joystick.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT)
	joystick.offset_left = 12
	joystick.offset_top = -112
	joystick.offset_right = 112
	joystick.offset_bottom = -12
	joystick.moved.connect(func(v: Vector2): joy_vec = v)
	root_ui.add_child(joystick)
	sit_btn = AeroUI.button("SIT", "green", _toggle_sit)
	sit_btn.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT)
	sit_btn.offset_left = -96
	sit_btn.offset_top = -56
	sit_btn.offset_right = -12
	sit_btn.offset_bottom = -14
	sit_btn.add_theme_font_size_override("font_size", 15)
	sit_btn.visible = false
	root_ui.add_child(sit_btn)
	# caption + letterbox bars for the opening
	for top in [true, false]:
		var b := ColorRect.new()
		b.color = Color.BLACK
		b.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE if top else Control.PRESET_BOTTOM_WIDE)
		if top:
			b.offset_bottom = 32
		else:
			b.offset_top = -32
		b.visible = false
		b.mouse_filter = Control.MOUSE_FILTER_IGNORE
		root_ui.add_child(b)
		bars.append(b)
	caption = Label.new()
	caption.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	caption.offset_top = -80
	caption.offset_bottom = -44
	caption.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	caption.add_theme_font_size_override("font_size", 18)
	caption.add_theme_color_override("font_color", Color.WHITE)
	caption.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.7))
	caption.add_theme_constant_override("shadow_offset_y", 2)
	caption.modulate.a = 0.0
	caption.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root_ui.add_child(caption)
	toast_label = AeroUI.plaque("")
	toast_label.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	toast_label.offset_top = 48
	toast_label.offset_left = -90
	toast_label.offset_right = 90
	toast_label.modulate.a = 0.0
	toast_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root_ui.add_child(toast_label)
	_build_phone()
	menu = AeroUI.glass_panel(10)
	menu.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	menu.offset_left = -230
	menu.offset_right = 230
	menu.offset_top = -150
	menu.offset_bottom = 150
	menu.visible = false
	root_ui.add_child(menu)
	fade_rect.color = Color(0, 0, 0, 0)
	fade_rect.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	fade_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root_ui.add_child(fade_rect)

# ---------------------------------------------------------------- TouchAble phone
func _build_phone() -> void:
	phone = ColorRect.new()
	(phone as ColorRect).color = Color(0, 0.12, 0.25, 0.35)
	phone.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	phone.visible = false
	root_ui.add_child(phone)
	var body := PanelContainer.new()
	# early-iPhone body: glossy black glass with a chrome rim
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color("0a0a0c")
	sb.border_color = Color("b8bcc4")
	sb.set_border_width_all(3)
	sb.set_corner_radius_all(34)
	sb.shadow_color = Color(0, 0, 0, 0.55)
	sb.shadow_size = 16
	body.add_theme_stylebox_override("panel", sb)
	phone_body = body
	phone_style = sb
	body.clip_children = CanvasItem.CLIP_CHILDREN_AND_DRAW
	body.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	body.offset_left = -120
	body.offset_right = 120
	body.offset_top = -170
	body.offset_bottom = 170
	phone.add_child(body)
	var stack := Control.new()
	body.add_child(stack)
	phone_wall.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	phone_wall.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	phone_wall.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	stack.add_child(phone_wall)
	phone_screen = VBoxContainer.new()
	phone_screen.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	phone_screen.add_theme_constant_override("separation", 0)
	stack.add_child(phone_screen)
	# the round home button with its rounded-square mark
	phone_home_btn = Button.new()
	phone_home_btn.text = "▢"
	phone_home_btn.focus_mode = Control.FOCUS_NONE
	var hb := StyleBoxFlat.new()
	hb.bg_color = Color("16161a")
	hb.border_color = Color("2e2e34")
	hb.set_border_width_all(2)
	hb.set_corner_radius_all(20)
	phone_home_btn.add_theme_stylebox_override("normal", hb)
	phone_home_btn.add_theme_stylebox_override("hover", hb)
	phone_home_btn.add_theme_stylebox_override("pressed", hb)
	phone_home_btn.add_theme_color_override("font_color", Color("8a8a90"))
	phone_home_btn.pressed.connect(func():
		if phone_app != "":
			phone_app = ""
			_draw_phone()
		else:
			phone.visible = false)
	phone.add_child(phone_home_btn)

func _open_phone() -> void:
	if busy:
		return
	_close_build()
	phone_app = ""
	phone.visible = true
	_draw_phone()

func _draw_phone() -> void:
	for c in phone_screen.get_children():
		phone_screen.remove_child(c)
		c.queue_free()
	phone_wall.texture = _wallpaper(String(settings.get("wallpaper", "meadow")))
	_layout_phone(phone_app == "oral")   # Oral turns the phone sideways
	phone_wall.visible = phone_app == ""
	# black glossy status bar: carrier, 12:00, battery
	var sbar := PanelContainer.new()
	var sbs := StyleBoxFlat.new()
	sbs.bg_color = Color("101010")
	sbs.content_margin_left = 5
	sbs.content_margin_right = 5
	sbar.add_theme_stylebox_override("panel", sbs)
	var top := HBoxContainer.new()
	sbar.add_child(top)
	for spec in [["▮▮▮▮ TouchAble", HORIZONTAL_ALIGNMENT_LEFT], ["12:00", HORIZONTAL_ALIGNMENT_CENTER], ["▬", HORIZONTAL_ALIGNMENT_RIGHT]]:
		var l := _label(spec[0], true)
		l.add_theme_color_override("font_color", Color.WHITE if spec[0] != "▬" else Color("6ad04a"))
		l.add_theme_font_size_override("font_size", 10)
		l.horizontal_alignment = spec[1]
		l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		top.add_child(l)
	phone_screen.add_child(sbar)
	if phone_app == "oral":
		OralApp.build(self, phone_screen)
		return
	if phone_app == "":
		var unseen: int = Settlement.ensure(state)["unseen"].size()
		var apps := [["oral", "Oral", Color("ff8a1e")], ["inventory", "Inventory", Color("4aa83a")], ["settings", "Settings", Color("7a848e")]]
		for dock in [false, true]:
			if dock:
				var fill := Control.new()
				fill.size_flags_vertical = Control.SIZE_EXPAND_FILL
				phone_screen.add_child(fill)
			var shelf := PanelContainer.new()
			var ss := StyleBoxFlat.new()
			ss.bg_color = Color(1, 1, 1, 0.28) if dock else Color(0, 0, 0, 0)
			ss.border_color = Color(1, 1, 1, 0.6)
			ss.border_width_top = 1 if dock else 0
			ss.content_margin_top = 8
			ss.content_margin_bottom = 6
			ss.content_margin_left = 6
			ss.content_margin_right = 6
			shelf.add_theme_stylebox_override("panel", ss)
			var grid := HBoxContainer.new()
			grid.alignment = BoxContainer.ALIGNMENT_CENTER if dock else BoxContainer.ALIGNMENT_BEGIN
			grid.add_theme_constant_override("separation", 14)
			shelf.add_child(grid)
			for a in apps:
				var key: String = a[0]
				var v := VBoxContainer.new()
				var ic := Button.new()
				ic.custom_minimum_size = Vector2(46, 46)
				ic.focus_mode = Control.FOCUS_NONE
				ic.text = {"oral": "☺", "inventory": "▦", "settings": "⚙"}[key]
				ic.add_theme_font_size_override("font_size", 22)
				ic.add_theme_stylebox_override("normal", RetroTheme.bevel_box(a[2], a[2].lightened(0.55), a[2].darkened(0.25), a[2].darkened(0.45), false, 2))
				ic.add_theme_stylebox_override("hover", RetroTheme.bevel_box(a[2].lightened(0.1), a[2].lightened(0.6), a[2].darkened(0.2), a[2].darkened(0.45), false, 2))
				ic.add_theme_color_override("font_color", Color.WHITE)
				ic.pressed.connect(func():
					phone_app = key
					_draw_phone())
				v.add_child(ic)
				if key == "oral" and unseen > 0:
					var badge := AeroUI.button(str(unseen), "red")
					badge.custom_minimum_size = Vector2(18, 18)
					badge.add_theme_font_size_override("font_size", 9)
					badge.position = Vector2(34, -6)
					ic.add_child(badge)
				var lab := _label(a[1], true)
				lab.add_theme_color_override("font_color", Color.WHITE)
				lab.add_theme_color_override("font_shadow_color", Color.BLACK)
				lab.add_theme_constant_override("shadow_offset_y", 1)
				lab.add_theme_font_size_override("font_size", 9)
				lab.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
				v.add_child(lab)
				grid.add_child(v)
			phone_screen.add_child(shelf)
	elif phone_app == "settings":
		var head := HBoxContainer.new()
		head.add_child(AeroUI.button("<", "white", func():
			phone_app = ""
			_draw_phone()))
		head.add_child(_label("Settings", true))
		phone_screen.add_child(head)
		phone_screen.add_child(_label("WALLPAPER", true))
		var row := HBoxContainer.new()
		for w in D["wallpapers"]:
			var wid: String = w[0]
			var on: bool = String(settings.get("wallpaper", "meadow")) == wid
			var b := Button.new()
			b.custom_minimum_size = Vector2(62, 110)
			b.focus_mode = Control.FOCUS_NONE
			b.icon = _wallpaper(wid)
			b.expand_icon = true
			b.text = w[1]
			b.vertical_icon_alignment = VERTICAL_ALIGNMENT_TOP
			b.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
			b.add_theme_font_size_override("font_size", 9)
			b.add_theme_stylebox_override("normal", RetroTheme.button_selected() if on else RetroTheme.button_normal())
			b.pressed.connect(func():
				settings["wallpaper"] = wid
				GameState.save_settings(settings)
				_draw_phone())
			row.add_child(b)
		phone_screen.add_child(row)
		var fill2 := Control.new()
		fill2.size_flags_vertical = Control.SIZE_EXPAND_FILL
		phone_screen.add_child(fill2)
	else:
		var head := HBoxContainer.new()
		head.add_child(AeroUI.button("<", "white", func():
			phone_app = ""
			_draw_phone()))
		head.add_child(_label("Inventory", true))
		phone_screen.add_child(head)
		var seg := HBoxContainer.new()
		for k in [["house", "HOUSE"], ["settlement", "SETTLEMENT"]]:
			var key: String = k[0]
			var b := AeroUI.button(k[1], "blue" if phone_store == key else "white", func():
				phone_store = key
				_draw_phone())
			b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			seg.add_child(b)
		phone_screen.add_child(seg)
		var tabs := HBoxContainer.new()
		for k in D["tabs"]:
			var key: String = k[0]
			var b := AeroUI.button(k[1], "blue" if phone_tab == key else "white", func():
				phone_tab = key
				_draw_phone())
			b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			b.add_theme_font_size_override("font_size", 10)
			tabs.add_child(b)
		phone_screen.add_child(tabs)
		var sc := ScrollContainer.new()
		sc.size_flags_vertical = Control.SIZE_EXPAND_FILL
		sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
		var list := VBoxContainer.new()
		list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		sc.add_child(list)
		phone_screen.add_child(sc)
		var st: Dictionary = state["storage"][phone_store]
		var any := false
		for id in st:
			if int(st[id]) <= 0 or WorldBuilder.obj_def(id).get("tab", "") != phone_tab:
				continue
			any = true
			var row := HBoxContainer.new()
			row.add_child(AeroUI.thumb(_thumb(id), 32))
			var n := _label(WorldBuilder.obj_def(id)["name"], true)
			n.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			row.add_child(n)
			row.add_child(_label("x%d" % int(st[id]), true))
			list.add_child(row)
		if not any:
			var l := _label("Nothing in the %s storage here yet." % ("house" if phone_store == "house" else "settlement"))
			l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			list.add_child(l)


## Portrait (apps) or landscape (Oral) phone body, with the home button beside the screen.
func _layout_phone(land: bool) -> void:
	var vs := get_viewport().get_visible_rect().size
	var h := minf(150.0, vs.y / 2.0 - 10.0) if land else minf(260.0, vs.y / 2.0 - 8.0)
	var w := minf(300.0, vs.x / 2.0 - 10.0) if land else h * 0.54
	phone_body.offset_left = -w
	phone_body.offset_right = w
	phone_body.offset_top = -h
	phone_body.offset_bottom = h
	phone_style.content_margin_left = 40.0 if land else 10.0
	phone_style.content_margin_right = 56.0 if land else 10.0
	phone_style.content_margin_top = 10.0 if land else 30.0
	phone_style.content_margin_bottom = 10.0 if land else 46.0
	phone_body.grow_horizontal = Control.GROW_DIRECTION_BOTH
	phone_body.grow_vertical = Control.GROW_DIRECTION_BOTH
	phone_body.clip_contents = true
	phone_home_btn.size = Vector2(38, 38)
	_place_home_btn.call_deferred(land)

func _place_home_btn(land: bool) -> void:
	var r := phone_body.get_global_rect()
	phone_home_btn.global_position = (Vector2(r.end.x - 47, r.get_center().y - 19) if land else Vector2(r.get_center().x - 19, r.end.y - 47))

## Find: close the phone and point the resident out with a bouncing marker.
func find_resident(p: Dictionary) -> void:
	phone.visible = false
	if p["uid"] != state["player"]:
		_toast("%s is %s" % [(p["data"] as CharacterData).character_name, OralApp.status(self, p)[0].to_lower()])
		return
	var m := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = 0.16
	cm.bottom_radius = 0.0
	cm.height = 0.32
	m.mesh = cm
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color("ff3a3a")
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.material_override = mat
	add_child(m)
	var tw := create_tween()
	tw.tween_method(func(u: float):
		m.position = player.position + Vector3(0, 2.0 + absf(sin(u * 5.0)) * 0.25, 0)
		m.rotation.y = u * 3.0, 0.0, 3.2, 3.2)
	tw.tween_callback(m.queue_free)
	_toast("There you are!")

## Someone new moves in (for later content): register them and tell the player.
func join_resident(uid: String, role := "Settler") -> bool:
	if Settlement.join(state, uid, role):
		var d := CharacterSaveManager.load_file(CharacterSaveManager.DIR + uid + ".json")
		_toast("%s moved into your settlement!" % (d.character_name if d else "Someone"))
		if phone.visible:
			_draw_phone()
		return true
	return false

## CC0 phone wallpapers (assets/wallpapers, see CREDITS.md), loaded once.
func _wallpaper(id: String) -> Texture2D:
	if not _walls.has(id):
		_walls[id] = IntroCinematic.load_image("res://assets/wallpapers/%s.jpg" % id)
	return _walls[id]

## Little 3D render of an object (made once in a SubViewport, then cached).
func _thumb(id: String) -> Texture2D:
	if _thumbs.has(id):
		return _thumbs[id]
	var vp := SubViewport.new()
	vp.size = Vector2i(96, 96)
	vp.own_world_3d = true
	vp.transparent_bg = true
	vp.render_target_update_mode = SubViewport.UPDATE_ONCE
	add_child(vp)
	var n := WorldBuilder.object_node({"id": id, "x": 0, "z": 0, "rot": 0})
	vp.add_child(n)
	var l := DirectionalLight3D.new()
	l.rotation_degrees = Vector3(-45, -30, 0)
	vp.add_child(l)
	var we := WorldEnvironment.new()
	we.environment = Environment.new()
	we.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	we.environment.ambient_light_color = Color.WHITE
	we.environment.ambient_light_energy = 0.6
	vp.add_child(we)
	var s := WorldBuilder.obj_size(id, 0)
	var c := Vector3(s.x / 2.0, 0.5, s.y / 2.0) * T
	var cam := Camera3D.new()
	cam.fov = 35
	vp.add_child(cam)
	var dist := maxf(s.x, s.y) * T * 2.2 + 1.0
	cam.look_at_from_position(c + Vector3(0.7, 0.65, 1.0).normalized() * dist, c)
	var tex := vp.get_texture()
	_thumbs[id] = tex
	return tex

# ---------------------------------------------------------------- menu
func _open_menu(tab: String) -> void:
	if busy:
		return
	_close_build()
	for c in menu.get_children():
		menu.remove_child(c)
		c.queue_free()
	menu.visible = true
	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 6)
	menu.add_child(vb)
	var head := HBoxContainer.new()
	var t := AeroUI.plaque("MENU")
	t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(t)
	head.add_child(AeroUI.button("X", "white", func(): menu.visible = false))
	vb.add_child(head)
	var tabs := HBoxContainer.new()
	for k in [["settings", "SETTINGS"], ["saves", "SAVES"]]:
		var key: String = k[0]
		var b := AeroUI.button(k[1], "blue" if tab == key else "white", func(): _open_menu(key))
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		tabs.add_child(b)
	vb.add_child(tabs)
	var body := VBoxContainer.new()
	body.size_flags_vertical = Control.SIZE_EXPAND_FILL
	vb.add_child(body)
	if tab == "settings":
		var tog := func(label: String, key: String):
			var r := HBoxContainer.new()
			var l := _label(label, true)
			l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			r.add_child(l)
			var on: bool = settings.get(key, true)
			r.add_child(AeroUI.button("ON" if on else "OFF", "blue" if on else "white", func():
				settings[key] = not on
				GameState.save_settings(settings)
				_open_menu("settings")))
			body.add_child(r)
		tog.call("Autosave", "enabled")
		var r2 := HBoxContainer.new()
		var l2 := _label("Autosave every", true)
		l2.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		r2.add_child(l2)
		for n in [1, 2, 5, 10, 15]:
			var mins: int = n
			r2.add_child(AeroUI.button("%d min" % n, "blue" if int(settings["minutes"]) == n else "white", func():
				settings["minutes"] = mins
				GameState.save_settings(settings)
				_open_menu("settings")))
		body.add_child(r2)
		body.add_child(_label("The game autosaves on this fixed schedule into the AUTOSAVE slot. Manual saves are under SAVES."))
	else:
		for slot in ["auto", "slot1", "slot2", "slot3"]:
			var sl: String = slot
			var s := GameState.load_slot(sl)
			var r := HBoxContainer.new()
			var name_s := "AUTOSAVE" if sl == "auto" else "SLOT " + sl.substr(4)
			var info := name_s + "  -  empty"
			if not s.is_empty():
				var who := CharacterSaveManager.load_file(CharacterSaveManager.DIR + String(s["player"]) + ".json")
				info = "%s  -  %s  -  %s" % [name_s, Time.get_datetime_string_from_unix_time(int(s.get("savedAt", 0)), true), who.character_name if who else "?"]
			var l := _label(info, true)
			l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			l.clip_text = true
			r.add_child(l)
			if sl != "auto":
				r.add_child(AeroUI.button("SAVE", "blue", func():
					save_to(sl)
					_open_menu("saves")))
			var lb := AeroUI.button("LOAD", "green", func():
				var st := GameState.load_slot(sl)
				if st.is_empty():
					return
				if not FileAccess.file_exists(CharacterSaveManager.DIR + String(st["player"]) + ".json"):
					_toast("That character was deleted")
					return
				menu.visible = false
				start(_tidy(st), false))
			lb.disabled = s.is_empty()
			r.add_child(lb)
			if sl != "auto":
				var db := AeroUI.button("DELETE", "red", func():
					GameState.delete_slot(sl)
					_open_menu("saves"))
				db.disabled = s.is_empty()
				r.add_child(db)
			body.add_child(r)
	vb.add_child(AeroUI.button("RETURN TO MENU", "red", func():
		save_to("auto", true)
		get_tree().change_scene_to_file(FIELD_SCENE)))

# ---------------------------------------------------------------- seats
## World seat spots for an area: position, seat height, facing, and the spot
## you step on/off from (in front if free, else beside it, else behind).
func _seat_spots(w: String) -> Array:
	var out := []
	var blocked := _blocked(w)
	for o in state["placed"][w]:
		var def := WorldBuilder.obj_def(o["id"])
		if not def.has("seats"):
			continue
		var s: Array = def["size"]
		var es := WorldBuilder.obj_size(o["id"], o["rot"])
		var th := -int(o["rot"]) * PI / 2.0
		for st in def["seats"]:
			var lx := float(st["x"]) - float(s[0]) / 2.0
			var lz := float(st["z"]) - float(s[1]) / 2.0
			var x := lx * cos(th) + lz * sin(th)
			var z := -lx * sin(th) + lz * cos(th)
			var dir := float(st["dir"]) + th
			var wp := Vector2(float(o["x"]) + es.x / 2.0 + x, float(o["z"]) + es.y / 2.0 + z) * T
			for off in [0.0, PI / 2.0, -PI / 2.0, PI]:
				var a: Vector2 = wp + Vector2(sin(dir + off), cos(dir + off)) * 0.78 * T
				if _walkable(a, blocked):
					out.append({"pos": wp, "y": float(st["y"]) * T, "dir": dir, "kind": st["kind"], "front": a})
					break
	return out

func _nearest_seat() -> Dictionary:
	var best := {}
	var bd := 1.8 * T
	for s in _seat_spots(where):
		var d := ppos.distance_to(s["front"])
		if d < bd:
			bd = d
			best = s
	return best

func _update_sit_button() -> void:
	var can := sit.is_empty() and not busy and not build_on and not phone.visible and not menu.visible and not _nearest_seat().is_empty()
	sit_btn.visible = can or (not sit.is_empty() and sit["phase"] == "seated")
	sit_btn.text = "STAND" if not sit.is_empty() else "SIT"

func _toggle_sit() -> void:
	if not sit.is_empty():
		if sit["phase"] == "seated":
			sit["phase"] = "stand"
			sit["t"] = 0.0
		return
	var s := _nearest_seat()
	if not s.is_empty():
		sit = {"seat": s, "phase": "approach", "t": 0.0, "idle": 0.0, "next": 2.5, "anim": "", "at": 0.0}

func _sit_pose(lap: float, lean: float) -> void:
	var r := player.rig
	r.ShoulderL.rotation = r.ShoulderL.get_meta("rest_rotation", Vector3.ZERO) + Vector3(-0.55 * lap, 0, -0.18 * lap)
	r.ShoulderR.rotation = r.ShoulderR.get_meta("rest_rotation", Vector3.ZERO) + Vector3(-0.55 * lap, 0, 0.18 * lap)
	r.Chest.rotation = r.Chest.get_meta("rest_rotation", Vector3.ZERO) + Vector3(lean, 0, 0)
	r.Head.rotation = r.Head.get_meta("rest_rotation", Vector3.ZERO) + Vector3(-lean, 0, 0)
	r.Hips.position = r.Hips.get_meta("rest_position", Vector3.ZERO)

## Runs the sit state machine; returns true while it owns the player.
func _run_sit(delta: float) -> bool:
	if sit.is_empty():
		return false
	var S := sit
	var s: Dictionary = S["seat"]
	var r := player.rig
	S["t"] = float(S["t"]) + delta
	var t: float = S["t"]
	var seated_y: float = float(s["y"]) - 0.04 * T
	var org := _area_origin()
	match String(S["phase"]):
		"approach":
			var to: Vector2 = s["front"] - ppos
			if to.length() > 0.05:
				ppos += to.normalized() * minf(to.length(), 3.2 * delta)
				pdir = lerp_angle(pdir, atan2(to.x, to.y), 1.0 - exp(-delta * 14.0))
				_animate_player(delta, true)
			else:
				S["phase"] = "jump" if s["kind"] == "jump" else "lower"
				S["t"] = 0.0
				S["p0"] = ppos
				S["d0"] = pdir
		"jump", "lower":
			var jumping: bool = S["phase"] == "jump"
			var u := minf(1.0, t / (0.55 if jumping else 0.5))
			var e := u * u * (3.0 - 2.0 * u)
			ppos = (S["p0"] as Vector2).lerp(s["pos"], e)
			pdir = lerp_angle(float(S["d0"]), float(s["dir"]), minf(1.0, u * 1.6))
			var y := seated_y * e
			if jumping:   # spring up with the arms swinging, land on the log
				y += sin(u * PI) * 0.32 * T
				r.ShoulderL.rotation = r.ShoulderL.get_meta("rest_rotation", Vector3.ZERO) + Vector3(-2.2 * sin(u * PI), 0, 0)
				r.ShoulderR.rotation = r.ShoulderR.get_meta("rest_rotation", Vector3.ZERO) + Vector3(-2.2 * sin(u * PI), 0, 0)
			else:
				_sit_pose(e, -0.08 * e)
			player.position = org + Vector3(ppos.x, y, ppos.y)
			player.rotation.y = pdir
			if u >= 1.0:
				S["phase"] = "seated"
				S["t"] = 0.0
		"seated":
			player.position = org + Vector3(ppos.x, seated_y, ppos.y)
			player.rotation.y = pdir
			_sit_pose(1.0, -0.06)
			# idle animations: look around, swing hands, stretch, sway, tap the knees
			S["idle"] = float(S["idle"]) + delta
			if S["anim"] == "" and float(S["idle"]) > float(S["next"]):
				S["anim"] = ["look", "swing", "stretch", "sway", "tap", "look"][randi() % 6]
				S["at"] = 0.0
			if S["anim"] != "":
				S["at"] = float(S["at"]) + delta
				var at: float = S["at"]
				var lens := {"look": 3.0, "swing": 2.6, "stretch": 2.2, "sway": 3.0, "tap": 2.0}
				var u2 := at / float(lens[S["anim"]])
				var env := sin(minf(1.0, u2) * PI)
				match String(S["anim"]):
					"look":
						r.Head.rotation.y += sin(u2 * TAU) * 0.7 * env
					"swing":
						r.ShoulderL.rotation.x += sin(at * 7.0) * 0.35 * env
						r.ShoulderR.rotation.x -= sin(at * 7.0) * 0.35 * env
					"stretch":
						r.ShoulderL.rotation.x -= 2.0 * env
						r.ShoulderR.rotation.x -= 2.0 * env
						r.ShoulderL.rotation.z += 0.3 * env
						r.ShoulderR.rotation.z -= 0.3 * env
						r.Chest.rotation.x -= 0.15 * env
						r.Head.rotation.x += 0.2 * env
					"sway":
						r.Chest.rotation.z += sin(at * 3.0) * 0.08 * env
						r.Head.rotation.z += sin(at * 3.0 + 0.6) * 0.1 * env
					"tap":
						var b := absf(sin(at * 9.0)) * 0.2 * env
						r.ShoulderL.rotation.x += b
						r.ShoulderR.rotation.x += b
				if u2 >= 1.0:
					S["anim"] = ""
					S["idle"] = 0.0
					S["next"] = randf_range(2.0, 5.5)
			else:
				r.Chest.rotation.x += sin(_t * 2.2) * 0.015   # breathing
		"stand":
			var jump: bool = s["kind"] == "jump"
			var u := minf(1.0, t / (0.45 if jump else 0.4))
			var e := u * u * (3.0 - 2.0 * u)
			ppos = (s["pos"] as Vector2).lerp(s["front"], e)
			var y := seated_y * (1.0 - e) + (sin(u * PI) * 0.18 * T if jump else 0.0)
			_sit_pose(1.0 - e, -0.06 * (1.0 - e))
			player.position = org + Vector3(ppos.x, y, ppos.y)
			player.rotation.y = pdir
			if u >= 1.0:
				sit = {}
	return true

func _leave_seat() -> void:
	if sit.is_empty():
		return
	ppos = sit["seat"]["front"]
	sit = {}
