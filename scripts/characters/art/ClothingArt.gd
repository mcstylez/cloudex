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
	var k := "bot|%s|%s|%s" % [def.get("id", ""), col.to_html(), col2.to_html()]
	if not _cache.has(k):
		_cache[k] = _tex(bottom_canvas(def, col, col2))
	return _cache[k]

static func _tex(cv: PixelCanvas) -> ImageTexture:
	var img := cv.img.duplicate()
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)

static func top_canvas(def: Dictionary, col: Color, col2: Color, skin: Color) -> PixelCanvas:
	var cv := PixelCanvas.new(32, 16, col, SS)
	var deep := col.darkened(0.25)
	var pat: String = def.get("pattern", "crew")
	var front := func(p: Vector2) -> float: return absf(p.x - 16.0)
	match pat:
		"stripes":
			cv.fill_where(col2, func(p: Vector2) -> bool: return p.y > 3.0 and fmod(p.y, 3.0) < 1.2)
		"raglan":
			cv.fill_where(col2, func(p: Vector2) -> bool:
				var d: float = minf(absf(p.x - 16.0), minf(p.x, 32.0 - p.x))  # distance to front/back centre
				return p.y < 6.0 and d > 4.0 + p.y * 0.8 and d < 12.0)
		"vest":
			cv.fill_where(col2, func(p: Vector2) -> bool: return absf(p.x - 16.0) < 4.5 - p.y * 0.18)
			for y in [5.0, 8.0, 11.0]:
				cv.ellipse(16.0, y, 0.55, 0.55, col.darkened(0.4))
		"jumper":
			cv.fill_where(col2, func(p: Vector2) -> bool: return (p.y > 5.0 and p.y < 7.5) or p.y > 14.2)
			cv.fill_where(col.lightened(0.25), func(p: Vector2) -> bool: return p.y > 5.6 and p.y < 6.9 and fmod(p.x, 2.0) < 1.0)
		"star":
			var pts := PackedVector2Array()
			for i in 10:
				var a := -PI / 2 + TAU * i / 10.0
				var r := 3.0 if i % 2 == 0 else 1.3
				pts.append(Vector2(16.0 + cos(a) * r, 8.5 + sin(a) * r))
			cv.polygon(pts, col2)
		"split":
			cv.fill_where(col2, func(p: Vector2) -> bool: return p.y > 8.0)
			cv.fill_where(col2.darkened(0.2), func(p: Vector2) -> bool: return p.y > 8.0 and p.y < 8.5)
		"hoodie":
			var pocket := PackedVector2Array([Vector2(12.0, 10.0), Vector2(20.0, 10.0), Vector2(21.0, 14.0), Vector2(11.0, 14.0)])
			cv.polygon(pocket, col.darkened(0.12))
			pocket.append(pocket[0])
			cv.stroke(pocket, 0.4, deep)
			for sx in [14.5, 17.5]:
				cv.stroke(PackedVector2Array([Vector2(sx, 1.5), Vector2(sx, 6.0)]), 0.5, col2)
				cv.ellipse(sx, 6.2, 0.45, 0.45, col2)
	# neckline
	match pat:
		"vneck", "vest":
			var v := PackedVector2Array([Vector2(12.5, -0.5), Vector2(19.5, -0.5), Vector2(16.0, 4.6)])
			cv.polygon(v, skin)
			cv.stroke(PackedVector2Array([v[0], v[2], v[1]]), 0.6, deep)
		"collar":
			cv.polygon(PackedVector2Array([Vector2(13.0, -0.5), Vector2(19.0, -0.5), Vector2(16.0, 3.2)]), skin)
			cv.polygon(PackedVector2Array([Vector2(12.0, -0.3), Vector2(16.0, 3.4), Vector2(13.2, 4.2), Vector2(10.6, 0.8)]), col2)
			cv.polygon(PackedVector2Array([Vector2(20.0, -0.3), Vector2(16.0, 3.4), Vector2(18.8, 4.2), Vector2(21.4, 0.8)]), col2)
			for y in [6.0, 9.0, 12.0]:
				cv.ellipse(16.0, y, 0.5, 0.5, col2.darkened(0.3))
			cv.stroke(PackedVector2Array([Vector2(16.0, 3.5), Vector2(16.0, 15.0)]), 0.3, deep)
		"hoodie":
			cv.fill_where(col.darkened(0.15), func(p: Vector2) -> bool: return p.y < 1.4)
			cv.ellipse(16.0, -0.3, 2.8, 1.6, skin)
		_:
			cv.fill_where(skin, func(p: Vector2) -> bool: return p.y < 0.7)
			cv.ellipse(16.0, 0.0, 2.6, 1.4, skin)
			cv.fill_where(deep, func(p: Vector2) -> bool:
				var e := Vector2((p.x - 16.0) / 2.6, p.y / 1.4).length()
				return e > 1.0 and e < 1.25 and p.y < 2.0)
	# hem
	cv.fill_where(col.darkened(0.15), func(p: Vector2) -> bool: return p.y > 15.2 and pat != "jumper")
	return cv

static func bottom_canvas(def: Dictionary, col: Color, col2: Color) -> PixelCanvas:
	var cv := PixelCanvas.new(32, 8, col, SS)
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
	var k := "icon|%s|%s|%s|%s" % [def.get("id", ""), col.to_html(), col2.to_html(), is_top]
	if _cache.has(k):
		return _cache[k]
	var tex_cv := top_canvas(def, col, col2, skin) if is_top else bottom_canvas(def, col, col2)
	var src := tex_cv.img
	var cv := PixelCanvas.new(30, 26, Color(0, 0, 0, 0), 4)
	var shape: PackedVector2Array
	if is_top:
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
