class_name FieldWalker
extends Node
## Makes a MiiCharacter wander around the field: pick a spot, turn, walk
## there with a bouncy step and swinging hands, pause, repeat. knock_over()
## makes it fall flat on its back for a moment and then get up again.

signal clicked(walker: FieldWalker)

var character: MiiCharacter
var data: CharacterData
var bounds := Rect2(-6, -4, 12, 8)
var speed := 1.1
var _target := Vector3.ZERO
var _wait := 0.0
var _t := 0.0
var _fallen := 0.0       # >0 while lying down (seconds left)
var _fall := 0.0         # 0 = upright, 1 = flat
var _rng := RandomNumberGenerator.new()

func setup(ch: MiiCharacter, d: CharacterData, area: Rect2, seed_val: int) -> void:
	character = ch
	data = d
	bounds = area
	_rng.seed = seed_val
	speed = _rng.randf_range(0.8, 1.4)
	_t = _rng.randf() * 10.0
	_pick_target()
	_wait = _rng.randf_range(0.0, 1.5)

func _pick_target() -> void:
	_target = Vector3(_rng.randf_range(bounds.position.x, bounds.end.x), 0, _rng.randf_range(bounds.position.y, bounds.end.y))

func knock_over() -> void:
	if _fallen <= 0.0:
		_fallen = 2.6

func is_down() -> bool:
	return _fallen > 0.0

func _process(delta: float) -> void:
	if character == null or character.rig.is_empty():
		return
	_t += delta
	var r := character.rig
	# --- falling / getting up
	if _fallen > 0.0:
		_fallen -= delta
		_fall = minf(1.0, _fall + delta * 5.0)
	else:
		_fall = maxf(0.0, _fall - delta * 2.2)
	# bounce slightly when hitting the ground
	var f := _fall
	if _fallen > 0.0 and _fall >= 1.0:
		f = 1.0 + sin(clampf((2.6 - _fallen) * 9.0, 0.0, PI)) * 0.04
	character.rotation.x = -f * PI * 0.5
	var walking := false
	if _fall <= 0.0:
		var pos := character.position
		var to := _target - pos
		to.y = 0.0
		if _wait > 0.0:
			_wait -= delta
		elif to.length() < 0.15:
			_wait = _rng.randf_range(0.5, 2.5)
			_pick_target()
		else:
			walking = true
			var dir := to.normalized()
			character.position += dir * speed * delta
			var want := atan2(dir.x, dir.z)
			character.rotation.y = lerp_angle(character.rotation.y, want, 1.0 - exp(-delta * 8.0))
	# --- walk cycle on the rig (offsets from the rest pose)
	var ph := _t * 9.0 * speed
	var amt := 1.0 if walking else 0.0
	r.Hips.position = r.Hips.get_meta("rest_position", Vector3.ZERO) + Vector3(0, absf(sin(ph)) * 0.07 * amt, 0)
	r.Chest.rotation = r.Chest.get_meta("rest_rotation", Vector3.ZERO) + Vector3(0.06 * amt, sin(ph) * 0.06 * amt, 0)
	r.Head.rotation = r.Head.get_meta("rest_rotation", Vector3.ZERO) + Vector3(0, sin(_t * 0.7) * 0.15 * (1.0 - amt), sin(ph) * 0.04 * amt)
	r.ShoulderL.rotation = r.ShoulderL.get_meta("rest_rotation", Vector3.ZERO) + Vector3(sin(ph) * 0.7 * amt, 0, 0)
	r.ShoulderR.rotation = r.ShoulderR.get_meta("rest_rotation", Vector3.ZERO) + Vector3(-sin(ph) * 0.7 * amt, 0, 0)
	if _fall > 0.0:  # arms flail outwards while falling
		r.ShoulderL.rotation.z += f * 0.9
		r.ShoulderR.rotation.z -= f * 0.9
