class_name MaterialLib
extends RefCounted
## Cached matte materials (no specular, wrap lighting) for the retro look.

static var _cache := {}

static func matte(c: Color) -> StandardMaterial3D:
	var k := "m" + c.to_html()
	if _cache.has(k):
		return _cache[k]
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = 1.0
	m.metallic_specular = 0.0
	m.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
	m.diffuse_mode = BaseMaterial3D.DIFFUSE_LAMBERT_WRAP
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	_cache[k] = m
	return m

static func hair(c: Color) -> StandardMaterial3D:
	var k := "h" + c.to_html()
	if _cache.has(k):
		return _cache[k]
	var m := matte(c).duplicate()
	m.vertex_color_use_as_albedo = true
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	_cache[k] = m
	return m

static var _vcol: StandardMaterial3D
## White matte material that shows per-vertex colours (gear, pets).
static func vcol() -> StandardMaterial3D:
	if _vcol == null:
		_vcol = matte(Color.WHITE).duplicate()
		_vcol.vertex_color_use_as_albedo = true
	return _vcol

static var _wing: StandardMaterial3D
static func wings() -> StandardMaterial3D:
	if _wing == null:
		_wing = vcol().duplicate()
		_wing.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		_wing.albedo_color = Color(1, 1, 1, 0.75)
		_wing.cull_mode = BaseMaterial3D.CULL_DISABLED
	return _wing

static func hat(c: Color) -> StandardMaterial3D:
	var k := "hat" + c.to_html()
	if _cache.has(k):
		return _cache[k]
	var m := matte(c).duplicate()
	m.cull_mode = BaseMaterial3D.CULL_DISABLED  # brims are thin sheets
	_cache[k] = m
	return m

static func textured(tex: Texture2D) -> StandardMaterial3D:
	var k := "t" + str(tex.get_instance_id())
	if _cache.has(k):
		return _cache[k]
	var m := matte(Color.WHITE).duplicate()
	m.albedo_texture = tex
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_cache[k] = m
	return m

## Painted mask shell: see-through eye holes (alpha scissor), both sides drawn.
static func mask(tex: Texture2D) -> StandardMaterial3D:
	var k := "mask" + str(tex.get_instance_id())
	if _cache.has(k):
		return _cache[k]
	var m := textured(tex).duplicate()
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	m.alpha_scissor_threshold = 0.5
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	_cache[k] = m
	return m

static var _shadow: StandardMaterial3D
static func blob_shadow() -> StandardMaterial3D:
	if _shadow:
		return _shadow
	var cv := PixelCanvas.new(32, 32)
	for y in 32:
		for x in 32:
			var d := Vector2((x + 0.5 - 16.0) / 16.0, (y + 0.5 - 16.0) / 16.0).length()
			var a := clampf(1.0 - d, 0.0, 1.0)
			cv.px(x, y, Color(0.25, 0.25, 0.45, smoothstep(0.0, 0.6, a) * 0.45))
	_shadow = StandardMaterial3D.new()
	_shadow.albedo_texture = cv.texture()
	_shadow.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_shadow.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_shadow.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	return _shadow
