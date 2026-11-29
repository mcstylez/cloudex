class_name FieldWalker
extends Node
## Field behaviour for one character: wander (walk or run), sit down for a
## rest, stand and look at the camera (so you see their face), occasionally
## try out their weapon, and fall over when tapped. Pets follow their owner.

var character: MiiCharacter
var data: CharacterData
var bounds := Rect2(-6, -4, 12, 8)
var camera_pos := Vector3(0, 10, 12)
var pet: Node3D
var _state := "idle"
var _state_t := 0.0
var _target := Vector3.ZERO
var _speed := 1.0
var _t := 0.0
var _fallen := 0.0
var _fall := 0.0
var _sit := 0.0          # 0 standing .. 1 seated
var _run := 0.0          # blend for running pose
var _next_attack := 6.0
var _pet_hop := 0.0
var _rng := RandomNumberGenerator.new()

func setup(ch: MiiCharacter, d: CharacterData, area: Rect2, seed_val: int, cam: Vector3) -> void:
	character = ch
	data = d
	bounds = area
	camera_pos = cam
	_rng.seed = seed_val
	_t = _rng.randf() * 10.0
	_next_attack = _rng.randf_range(4.0, 10.0)
	_choose()

func _choose() -> void:
	var r := _rng.randf()
	if r < 0.45:
		_state = "walk"
		_speed = _rng.randf_range(0.8, 1.2)
	elif r < 0.65:
		_state = "run"
		_speed = _rng.randf_range(2.2, 2.8)
	elif r < 0.82:
		_state = "sit"
		_state_t = _rng.randf_range(3.0, 6.0)
	else:
		_state = "idle"
		_state_t = _rng.randf_range(1.5, 3.5)
	if _state in ["walk", "run"]:
		_target = Vector3(_rng.randf_range(bounds.position.x, bounds.end.x), 0, _rng.randf_range(bounds.position.y, bounds.end.y))

func knock_over() -> void:
	if _fallen <= 0.0:
		_fallen = 2.6
		_sit = 0.0

func is_down() -> bool:
	return _fallen > 0.0

func _process(delta: float) -> void:
	if character == null or character.rig.is_empty():
		return
	_t += delta
	var r := character.rig
	if _fallen > 0.0:
		_fallen -= delta
		_fall = minf(1.0, _fall + delta * 5.0)
	else:
		_fall = maxf(0.0, _fall - delta * 2.2)
	var f := _fall
	if _fallen > 0.0 and _fall >= 1.0:
		f = 1.0 + sin(clampf((2.6 - _fallen) * 9.0, 0.0, PI)) * 0.04
	character.rotation.x = -f * PI * 0.5
	# lying down, the big head would sink into the grass: lift so it rests on top
	character.position.y = f * character.head_shape.H * 0.85 * character.scale.y
	if character.shadow:
		character.shadow.visible = f < 0.2  # the blob shadow would stand up with the body
	var moving := false
	if _fall <= 0.0:
		match _state:
			"walk", "run":
				var to := _target - character.position
				to.y = 0.0
				if to.length() < 0.2:
					_choose()
				else:
					moving = true
					var dir := to.normalized()
					character.position += dir * _speed * delta
					character.rotation.y = lerp_angle(character.rotation.y, atan2(dir.x, dir.z), 1.0 - exp(-delta * 8.0))
			"sit", "idle":
				_state_t -= delta
				# turn to face the camera so everyone can see their face
				var tc := camera_pos - character.position
				character.rotation.y = lerp_angle(character.rotation.y, atan2(tc.x, tc.z), 1.0 - exp(-delta * 3.0))
				if _state_t <= 0.0:
					_choose()
		_next_attack -= delta
		if _next_attack <= 0.0 and _state == "idle" and character.animator:
			character.animator.attack()
			_next_attack = _rng.randf_range(6.0, 14.0)
	var sit_goal := 1.0 if (_state == "sit" and _fall <= 0.0) else 0.0
	_sit = move_toward(_sit, sit_goal, delta * 3.0)
	_run = move_toward(_run, 1.0 if (_state == "run" and moving) else 0.0, delta * 4.0)
	# --- body animation on top of the rest pose
	var ph := _t * (9.0 if _run < 0.5 else 14.0) * (1.0 if _state != "run" else 1.0)
	var amt := 1.0 if moving else 0.0
	var swing := lerpf(0.7, 1.3, _run) * amt
	var hip_rest: Vector3 = r.Hips.get_meta("rest_position", Vector3.ZERO)
	var leg := hip_rest.y
	r.Hips.position = hip_rest + Vector3(0, absf(sin(ph)) * lerpf(0.07, 0.14, _run) * amt - _sit * leg * 0.8, 0)
	var lean := 0.06 * amt + 0.3 * _run - 0.12 * _sit
	r.Chest.rotation = r.Chest.get_meta("rest_rotation", Vector3.ZERO) + Vector3(lean, sin(ph) * 0.06 * amt, 0)
	# the head cancels the body lean (so the fringe never drops over the eyes)
	# and tips up a little towards the camera
	r.Head.rotation = r.Head.get_meta("rest_rotation", Vector3.ZERO) + Vector3(-lean - 0.1, sin(_t * 0.7) * 0.15 * (1.0 - amt), sin(ph) * 0.04 * amt)
	var attacking := character.animator != null and character.animator.is_attacking()
	r.ShoulderL.rotation = r.ShoulderL.get_meta("rest_rotation", Vector3.ZERO) + Vector3(sin(ph) * swing - 0.5 * _sit, 0, 0.25 * _sit + f * 0.9)
	if not attacking:
		r.ShoulderR.rotation = r.ShoulderR.get_meta("rest_rotation", Vector3.ZERO) + Vector3(-sin(ph) * swing - 0.5 * _sit, 0, -0.25 * _sit - f * 0.9)
	_update_pet(delta, moving)

func _update_pet(delta: float, owner_moving: bool) -> void:
	if pet == null:
		return
	var side := character.global_transform.basis * Vector3(1.0, 0, -0.4)
	var goal := character.global_position + side.normalized() * 1.0
	goal.y = 0.0
	var to := goal - pet.global_position
	to.y = 0.0
	var body: Node3D = pet.get_node("Body")
	var tail: Node3D = body.get_node("Tail")
	if to.length() > 0.25:
		var sp := clampf(to.length() * 2.0, 0.5, 3.4)
		pet.global_position += to.normalized() * sp * delta
		pet.rotation.y = lerp_angle(pet.rotation.y, atan2(to.x, to.z), 1.0 - exp(-delta * 10.0))
		_pet_hop += delta * 12.0
		body.position.y = absf(sin(_pet_hop)) * 0.08
	else:
		body.position.y = move_toward(body.position.y, 0.0, delta)
		var tc := camera_pos - pet.global_position
		pet.rotation.y = lerp_angle(pet.rotation.y, atan2(tc.x, tc.z), 1.0 - exp(-delta * 2.0))
	tail.rotation.y = sin(_t * (16.0 if owner_moving else 8.0)) * 0.7
