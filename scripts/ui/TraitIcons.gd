class_name TraitIcons
extends RefCounted
## Draws trait icons from the small vector specs in traits.json onto a
## coloured badge (category colour), smoothly anti-aliased.

const INK := Color("1c120a")
static var _cache := {}

static func _col(v, cat_col: Color) -> Color:
	if v == "ink":
		return INK
	if v == "cat":
		return cat_col
	return Color.html(v)

static func _pts(a: Array) -> PackedVector2Array:
	var out := PackedVector2Array()
	for p in a:
		out.append(Vector2(p[0], p[1]))
	return out

static func icon(id: String, size := 28) -> ImageTexture:
	var key := "%s|%d" % [id, size]
	if _cache.has(key):
		return _cache[key]
	var d := TraitSystem.def(id)
	if d.is_empty():
		return null
	var cat_col := Color.html(TraitSystem.category(d["category"]).get("color", "#cccccc"))
	var cv := PixelCanvas.new(16, 16, Color(0, 0, 0, 0), 6)
	cv.ellipse(8, 8, 7.6, 7.6, INK)
	cv.ellipse(8, 8, 7.0, 7.0, cat_col)
	cv.ellipse(7.4, 7.2, 5.8, 5.6, cat_col.lightened(0.15))
	for cmd in d.get("icon", []):
		match cmd[0]:
			"circle":
				cv.ellipse(cmd[1], cmd[2], cmd[3], cmd[3], _col(cmd[4], cat_col))
			"ring":
				cv.ellipse_ring(cmd[1], cmd[2], cmd[3], cmd[3], cmd[4], _col(cmd[5], cat_col))
			"rect":
				cv.polygon(PackedVector2Array([Vector2(cmd[1], cmd[2]), Vector2(cmd[1] + cmd[3], cmd[2]), Vector2(cmd[1] + cmd[3], cmd[2] + cmd[4]), Vector2(cmd[1], cmd[2] + cmd[4])]), _col(cmd[5], cat_col))
			"poly":
				cv.polygon(_pts(cmd[1]), _col(cmd[2], cat_col))
			"line":
				cv.stroke(_pts(cmd[1]), float(cmd[2]), _col(cmd[3], cat_col))
			"star":
				var pts := PackedVector2Array()
				var n := int(cmd[5])
				for i in n * 2:
					var a := -PI / 2 + PI * i / n
					var r: float = cmd[3] if i % 2 == 0 else cmd[4]
					pts.append(Vector2(cmd[1] + cos(a) * r, cmd[2] + sin(a) * r))
				cv.polygon(pts, _col(cmd[6], cat_col))
			"heart":
				var s: float = cmd[3]
				var fl := -1.0 if s < 0.0 else 1.0
				s = absf(s)
				var c := _col(cmd[4], cat_col)
				var cx: float = cmd[1]
				var cy: float = cmd[2]
				cv.ellipse(cx - s * 0.27, cy - s * 0.12 * fl, s * 0.3, s * 0.3, c)
				cv.ellipse(cx + s * 0.27, cy - s * 0.12 * fl, s * 0.3, s * 0.3, c)
				cv.polygon(PackedVector2Array([Vector2(cx - s * 0.56, cy - s * 0.02 * fl), Vector2(cx + s * 0.56, cy - s * 0.02 * fl), Vector2(cx, cy + s * 0.62 * fl)]), c)
			"ellipse":
				var rot := deg_to_rad(float(cmd[5]))
				var th := float(cmd[6])
				var col := _col(cmd[7], cat_col)
				var ecx: float = cmd[1]
				var ecy: float = cmd[2]
				var rx: float = cmd[3]
				var ry: float = cmd[4]
				cv.fill_where(col, func(p: Vector2) -> bool:
					var q := (p - Vector2(ecx, ecy)).rotated(-rot)
					var e := Vector2(q.x / rx, q.y / ry).length()
					if th <= 0.0:
						return e <= 1.0
					var band := th / minf(rx, ry) * 0.5
					return absf(e - 1.0) <= band)
	var t := ImageTexture.create_from_image(cv.fitted(Vector2i(size, size), false))
	_cache[key] = t
	return t
