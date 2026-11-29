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
var _attack := 0.0       ## time left in the current attack
var _attack_len := 0.6
var _fired := false
const ATTACK_LEN := {"swing": 0.55, "shoot": 0.7}

func is_attacking() -> bool:
	return _attack > 0.0

## Play the held weapon's attack (swing or shoot). Returns false without a weapon.
func attack() -> bool:
	var w: Node = character.rig["HandR"].get_node_or_null("Weapon") if character else null
	if w == null or _attack > 0.0:
		return false
	var kind: String = w.get_meta("def", {}).get("attack", "swing")
	_attack_len = ATTACK_LEN.get(kind, 0.6)
	_attack = _attack_len
	_fired = false
	return true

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
	_animate_gear(delta)
	if _attack > 0.0:
		_animate_attack(delta)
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

func _animate_attack(delta: float) -> void:
	_attack -= delta
	var r := character.rig
	var w: Node3D = r["HandR"].get_node_or_null("Weapon")
	if w == null:
		_attack = 0.0
		return
	var def: Dictionary = w.get_meta("def", {})
	var u := 1.0 - _attack / _attack_len   # 0 -> 1
	var rest: Vector3 = r.ShoulderR.get_meta("rest_rotation", Vector3.ZERO)
	if def.get("attack", "swing") == "swing":
		# wind up over the head, then chop down and through
		var a := -2.6 * sin(clampf(u / 0.35, 0.0, 1.0) * PI * 0.5) if u < 0.35 else lerpf(-2.6, 0.7, ease(clampf((u - 0.35) / 0.3, 0.0, 1.0), 0.4))
		if u > 0.65:
			a = lerpf(0.7, 0.0, (u - 0.65) / 0.35)
		r.ShoulderR.rotation = rest + Vector3(a, 0, -0.25 * sin(u * PI))
		r.Chest.rotation.y = -0.25 * sin(u * PI)
	else:
		# raise to aim, recoil when firing, lower again
		var raise := clampf(u / 0.2, 0.0, 1.0) * (1.0 - clampf((u - 0.8) / 0.2, 0.0, 1.0))
		var recoil := 0.25 * maxf(0.0, 1.0 - absf(u - 0.4) * 8.0)
		r.ShoulderR.rotation = rest + Vector3(-1.5 * raise - recoil, 0, 0.2 * raise)
		if not _fired and u >= 0.4:
			_fired = true
			var muzzle: Vector3 = w.get_meta("muzzle", Vector3.ZERO)
			var at := w.global_transform * muzzle
			var dir := (w.global_transform.basis * Vector3(0, 0, 1)).normalized()
			Projectile.spawn(character.get_parent(), at, dir, def.get("projectile", "bolt"))
	if _attack <= 0.0:
		r.ShoulderR.rotation = rest

func _animate_gear(_delta: float) -> void:
	var chest: Node3D = character.rig["Chest"]
	var fl := chest.get_node_or_null("JetFlame")
	if fl:
		fl.scale = Vector3(1, 0.8 + 0.3 * sin(_t * 31.0) + 0.1 * sin(_t * 17.0), 1)
	for wn in ["WingL", "WingR"]:
		var wnode := chest.get_node_or_null(wn)
		if wnode:
			wnode.rotation.y = (0.35 + 0.35 * sin(_t * 9.0)) * (1.0 if wn == "WingL" else -1.0)
	var pet := character.get_node_or_null("Pet")
	if pet and pet.get_meta("follow", false) == false:
		var body: Node3D = pet.get_node("Body")
		body.position.y = absf(sin(_t * 2.5)) * 0.02
		var tail: Node3D = body.get_node("Tail")
		tail.rotation.y = sin(_t * 10.0) * 0.6
