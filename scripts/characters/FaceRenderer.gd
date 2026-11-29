class_name FaceRenderer
extends RefCounted
## Owns the head's face material and pushes feature textures/transforms into it.
## Also exposes hooks for future facial animation (blinking, talking, emotions).

const SHADER := preload("res://shaders/face.gdshader")

var material: ShaderMaterial
var data: CharacterData
var _eye_state := "open"
## Optional expression overrides (feature IDs) for future talking/emotion systems.
var eye_override := ""
var mouth_override := ""

func _init() -> void:
	material = ShaderMaterial.new()
	material.shader = SHADER

func apply(d: CharacterData) -> void:
	data = d
	_refresh()

func set_eye_state(state: String) -> void:
	if state == _eye_state:
		return
	_eye_state = state
	if data:
		_apply_eyes()

## e.g. set_expression("eye_happy", "mouth_laugh"); pass "" to clear.
func set_expression(eye_id := "", mouth_id := "") -> void:
	eye_override = eye_id
	mouth_override = mouth_id
	if data:
		_refresh()

func _apply_eyes() -> void:
	var e := data.f("eyes")
	var id := eye_override if eye_override != "" else e.id
	material.set_shader_parameter("eye_tex", FeatureTextures.get_texture("eyes", id, e.color, _eye_state))

func _refresh() -> void:
	var m := material
	var skin := data.skin_color
	m.set_shader_parameter("skin_color", skin)
	m.set_shader_parameter("nose_color", skin.darkened(0.72).lerp(Color(0.12, 0.07, 0.05), 0.4))

	_apply_eyes()
	var e := data.f("eyes")
	m.set_shader_parameter("eye_xf", FaceLayout.paired(FaceLayout.EYE, e))
	m.set_shader_parameter("eye_rot", FaceLayout.rot_of(e))
	m.set_shader_parameter("eye_asym", FaceLayout.asym_of(e))

	var b := data.f("eyebrows")
	m.set_shader_parameter("brow_tex", FeatureTextures.get_texture("eyebrows", b.id))
	m.set_shader_parameter("brow_xf", FaceLayout.paired(FaceLayout.BROW, b))
	m.set_shader_parameter("brow_rot", FaceLayout.rot_of(b))
	m.set_shader_parameter("brow_asym", FaceLayout.asym_of(b))
	m.set_shader_parameter("brow_color", b.color)

	var n := data.f("nose")
	m.set_shader_parameter("nose_tex", FeatureTextures.get_texture("noses", n.id))
	m.set_shader_parameter("nose_xf", FaceLayout.single(FaceLayout.NOSE, n))
	m.set_shader_parameter("nose_rot", FaceLayout.rot_of(n))

	var mo := data.f("mouth")
	var mid := mouth_override if mouth_override != "" else mo.id
	m.set_shader_parameter("mouth_tex", FeatureTextures.get_texture("mouths", mid, mo.color))
	m.set_shader_parameter("mouth_xf", FaceLayout.single(FaceLayout.MOUTH, mo))
	m.set_shader_parameter("mouth_rot", FaceLayout.rot_of(mo))

	var g := data.f("glasses")
	# glasses are 3D (GlassesBuilder); the face layer stays empty
	m.set_shader_parameter("glasses_tex", FeatureTextures.get_texture("glasses", "glasses_none", g.color))
	var gxf := FaceLayout.single(FaceLayout.GLASSES, g)
	gxf.y += FaceLayout.STEP_Y * e.y  # glasses follow the eyes vertically
	m.set_shader_parameter("glasses_xf", gxf)

	var mu := data.f("mustache")
	m.set_shader_parameter("mustache_tex", FeatureTextures.get_texture("mustaches", mu.id))
	m.set_shader_parameter("mustache_xf", FaceLayout.single(FaceLayout.MUSTACHE, mu))
	var be := data.f("beard")
	m.set_shader_parameter("beard_tex", FeatureTextures.get_texture("beards", be.id))
	m.set_shader_parameter("beard_xf", FaceLayout.single(FaceLayout.BEARD, be))
	m.set_shader_parameter("facial_hair_color", mu.color)  # moustache
	m.set_shader_parameter("beard_color", be.color)

	var wr := data.f("wrinkles")
	m.set_shader_parameter("wrinkle_tex", FeatureTextures.get_texture("wrinkles", wr.id, skin.darkened(0.38)))
	m.set_shader_parameter("wrinkle_xf", FaceLayout.single(FaceLayout.FACEMARK, wr))
	for spec in [["tattoo", "tattoos", "tattoo"], ["markings", "markings", "marks"]]:
		var fs := data.f(spec[0])
		m.set_shader_parameter(spec[2] + "_tex", FeatureTextures.get_texture(spec[1], fs.id, fs.color))
		m.set_shader_parameter(spec[2] + "_xf", FaceLayout.single(FaceLayout.FACEMARK, fs))

	# under a 3D mask the painted nose, mouth and facial hair are hidden so
	# nothing peeks out past the shell's edges
	if not FeatureDB.get_def("masks", data.f("mask").id).get("ops", []).is_empty():
		for k in ["nose_xf", "mouth_xf", "mustache_xf", "beard_xf"]:
			m.set_shader_parameter(k, Vector4(0, 9, 0.01, 0.01))

	var ch := data.f("cheeks")
	m.set_shader_parameter("cheek_tex", FeatureTextures.get_texture("cheeks", ch.id))
	m.set_shader_parameter("cheek_xf", FaceLayout.paired(FaceLayout.CHEEKS, ch))

	var mole := data.f("mole")
	m.set_shader_parameter("mole_xf", Vector4(FaceLayout.MOLE["x"] + FaceLayout.STEP_X * mole.x,
		FaceLayout.MOLE["y"] + FaceLayout.STEP_Y * mole.y,
		FaceLayout.MOLE["r"] * FaceLayout.scale_of(mole), 1.0 if mole.id != "mole_none" else 0.0))
