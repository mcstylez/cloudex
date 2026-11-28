class_name CharacterAnimator
extends Node
## Procedural idle motion + blinking. Works purely by offsetting the rig's rest
## pose, so future AnimationPlayer clips (walk, wave, sit...) can be layered or
## swapped in without touching the character builder.

var idle_enabled := true
var blink_enabled := true
var character: MiiCharacter
var _t := 0.0
var _next_blink := 2.0
var _blink_left := 0.0
var _rng := RandomNumberGenerator.new()

func setup(ch: MiiCharacter) -> void:
	character = ch
	_rng.randomize()
	_t = _rng.randf() * 10.0
	_next_blink = _rng.randf_range(1.5, 4.0)

func _rest(n: Node3D, key := "rest_rotation") -> Vector3:
	return n.get_meta(key, Vector3.ZERO)

func _process(delta: float) -> void:
	if character == null or character.rig.is_empty():
		return
	_t += delta
	var r := character.rig
	if idle_enabled:
		var breathe := sin(_t * 2.2)
		r.Hips.position = _rest(r.Hips, "rest_position") + Vector3(0, breathe * 0.006, 0)
		r.Chest.rotation = _rest(r.Chest) + Vector3(breathe * 0.012, 0, sin(_t * 0.8) * 0.012)
		r.Head.rotation = _rest(r.Head) + Vector3(sin(_t * 0.9) * 0.025, sin(_t * 0.45) * 0.035, sin(_t * 0.7 + 1.0) * 0.022)
		r.ShoulderL.rotation = _rest(r.ShoulderL) + Vector3(sin(_t * 1.1) * 0.03, 0, breathe * 0.02)
		r.ShoulderR.rotation = _rest(r.ShoulderR) + Vector3(sin(_t * 1.1 + 2.0) * 0.03, 0, -breathe * 0.02)
	if blink_enabled and character.face:
		if _blink_left > 0.0:
			_blink_left -= delta
			if _blink_left <= 0.0:
				character.face.set_eye_state("open")
		else:
			_next_blink -= delta
			if _next_blink <= 0.0:
				character.face.set_eye_state("blink")
				_blink_left = 0.11
				_next_blink = _rng.randf_range(2.0, 5.0)

## Hook for future systems: play a named clip if an AnimationPlayer has it.
func play(anim_name: String) -> bool:
	var ap := character.get_node_or_null("AnimationPlayer") as AnimationPlayer
	if ap and ap.has_animation(anim_name):
		ap.play(anim_name)
		return true
	return false
