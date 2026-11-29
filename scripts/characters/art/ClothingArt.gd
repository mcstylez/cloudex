class_name ClothingArt
extends RefCounted
## Clothing textures for tops and bottoms, drawn at high resolution (smooth).
## u = around the body (front centre at x = 16 of 32), v = top -> bottom.
## Each pattern uses a main colour and, where the style has one, a trim colour.

const SS := 4
static var _cache := {}

static func top(def: Dictionary, col: Color, col2: Color, skin: Color) -> ImageTexture:
	var k := "top|%s|%s|%s|%s" % [def.get("id", ""), col.to_html(), col2.to_html(), skin.to_html()]
	if not _cache.has(k):
		_cache[k] = _tex(top_canvas(def, col, col2, skin))
	return _cache[k]

static func bottom(def: Dictionary, col: Color, col2: Color) -> ImageTexture:
	var k := "bot|%s|%s|%s|%s" % [def.get("id", ""), col.to_html(), col2.to_html(), def.has("bottom_ops")]
	if not _cache.has(k):
		_cache[k] = _tex(bottom_canvas(def, col, col2))
	return _cache[k]

static func _tex(cv: PixelCanvas) -> ImageTexture:
	var img := cv.img.duplicate()
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)

static func top_canvas(def: Dictionary, col: Color, col2: Color, skin: Color) -> PixelCanvas:
	var cv := PixelCanvas.new(32, 16, col, SS)
	OpsPainter.paint(cv, def.get("ops", []), OpsPainter.palette(col, col2, skin))
	return cv

static func bottom_canvas(def: Dictionary, col: Color, col2: Color) -> PixelCanvas:
	var cv := PixelCanvas.new(32, 8, col, SS)
	if def.has("bottom_ops"):  # matching outfit / dress skirt drawn from the top
		OpsPainter.paint(cv, def["bottom_ops"], OpsPainter.palette(col, col2, Color.WHITE))
		return cv
	var deep := col.darkened(0.25)
	match def.get("pattern", "plain"):
		"jeans":
			for x in [8.0, 24.0]:
				cv.stroke(PackedVector2Array([Vector2(x, 0.0), Vector2(x, 8.0)]), 0.35, col2)
			cv.stroke(PackedVector2Array([Vector2(10.5, 1.2), Vector2(12.5, 3.5), Vector2(14.5, 1.2)]), 0.3, col2)
			cv.stroke(PackedVector2Array([Vector2(17.5, 1.2), Vector2(19.5, 3.5), Vector2(21.5, 1.2)]), 0.3, col2)
		"belted":
			cv.fill_where(col2, func(p: Vector2) -> bool: return p.y < 1.6)
			var buckle := PackedVector2Array([Vector2(14.8, 0.1), Vector2(17.2, 0.1), Vector2(17.2, 1.5), Vector2(14.8, 1.5)])
			buckle.append(buckle[0])
			cv.stroke(buckle, 0.45, Color("e6b52c"))
		"check":
			cv.fill_where(Color(col2, 0.55), func(p: Vector2) -> bool: return fmod(p.x, 4.0) < 1.0 or fmod(p.y, 4.0) < 1.0)
		"pleated":
			cv.fill_where(deep, func(p: Vector2) -> bool: return fmod(p.x, 2.0) < 0.35)
			cv.fill_where(col2, func(p: Vector2) -> bool: return p.y > 6.6)
	# waistband + front crease
	cv.fill_where(col.darkened(0.12), func(p: Vector2) -> bool: return p.y < 0.6)
	if def.get("shape", "") != "skirt":
		cv.stroke(PackedVector2Array([Vector2(16.0, 1.5), Vector2(16.0, 8.0)]), 0.35, deep)
	return cv

## Flat front-view icon of a top or bottom (for the option grid).
static func icon(def: Dictionary, is_top: bool, col: Color, col2: Color, skin: Color, size := Vector2i(48, 42)) -> ImageTexture:
	var k := "icon|%s|%s|%s|%s|%s" % [def.get("id", ""), col.to_html(), col2.to_html(), is_top, skin.to_html()]
	if _cache.has(k):
		return _cache[k]
	var tex_cv := top_canvas(def, col, col2, skin) if is_top else bottom_canvas(def, col, col2)
	var src := tex_cv.img
	var cv := PixelCanvas.new(30, 26, Color(0, 0, 0, 0), 4)
	var shape: PackedVector2Array
	if is_top and def.get("outfit", "") == "dress":
		shape = PackedVector2Array([Vector2(10, 2), Vector2(13, 1.5), Vector2(17, 1.5), Vector2(20, 2), Vector2(21, 11), Vector2(26, 24), Vector2(4, 24), Vector2(9, 11)])
	elif is_top:
		shape = PackedVector2Array([Vector2(9, 2), Vector2(12.5, 1.5), Vector2(17.5, 1.5), Vector2(21, 2), Vector2(28, 7), Vector2(25, 11),
			Vector2(22, 9), Vector2(22, 24), Vector2(8, 24), Vector2(8, 9), Vector2(5, 11), Vector2(2, 7)])
	elif def.get("shape", "") == "skirt":
		shape = PackedVector2Array([Vector2(9, 4), Vector2(21, 4), Vector2(26, 22), Vector2(4, 22)])
	else:
		shape = PackedVector2Array([Vector2(8, 4), Vector2(22, 4), Vector2(23, 23), Vector2(16.5, 23), Vector2(15, 11), Vector2(13.5, 23), Vector2(7, 23)])
	var r := Rect2(shape[0], Vector2.ZERO)
	for p in shape:
		r = r.expand(p)
	cv.fill_where(Color.WHITE, func(p: Vector2) -> bool: return PixelCanvas._point_in_poly(p, shape))
	# map the front half of the texture onto the silhouette
	for Y in cv.H:
		for X in cv.W:
			if cv.img.get_pixel(X, Y).a < 0.5:
				continue
			var p := Vector2((X + 0.5) / cv.s, (Y + 0.5) / cv.s)
			var u := lerpf(8.0, 24.0, (p.x - r.position.x) / r.size.x)
			var v := (p.y - r.position.y) / r.size.y * tex_cv.h
			cv.img.set_pixel(X, Y, src.get_pixel(clampi(int(u * tex_cv.s), 0, src.get_width() - 1), clampi(int(v * tex_cv.s), 0, src.get_height() - 1)))
	var outline := shape.duplicate()
	outline.append(shape[0])
	cv.stroke(outline, 0.9, Color("1c120a"))
	var t := ImageTexture.create_from_image(cv.fitted(size, false))
	_cache[k] = t
	return t
