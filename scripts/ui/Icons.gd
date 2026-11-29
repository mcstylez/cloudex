class_name Icons
extends RefCounted
## Small hand-drawn pixel icons (string art) for tabs and adjustment buttons,
## plus thumbnail generators for the option grids.

const INK := Color("1c120a")

const TAB := {
	"face": [
		"................", ".....######.....", "...##......##...", "..#..........#..",
		".#............#.", ".#............#.", "#..............#", "#..............#",
		"#..............#", ".#............#.", ".#............#.", "..#..........#..",
		"...#........#...", "....##....##....", "......####......", "................"],
	"hair": [
		"................", ".....######.....", "...##########...", "..############..",
		".##############.", ".####.#.#.#####.", "###..........###", "##............##",
		"##............##", "#..............#", ".#............#.", ".#............#.",
		"..#..........#..", "...##......##...", ".....######.....", "................"],
	"brow": [
		"................", "................", "................", "................",
		"................", "..####....####..", ".######..######.", "##....#..#....##",
		"................", "................", "...##......##...", "..#..#....#..#..",
		"...##......##...", "................", "................", "................"],
	"eye": [
		"................", "................", "................", "....########....",
		"..###......###..", ".##..######..##.", "#...##oo####...#", "#...##oo####...#",
		"#....######....#", ".##...####...##.", "..###......###..", "....########....",
		"................", "................", "................", "................"],
	"nose": [
		"................", "................", ".......##.......", ".......#........",
		"......##........", "......#.........", "......#.........", ".....##.........",
		".....#..........", "....#...........", "....#......#....", "....##....##....",
		".....######.....", "................", "................", "................"],
	"mouth": [
		"................", "................", "................", "................",
		"................", "##............##", ".##..........##.", "..###......###..",
		"....########....", "................", "................", "................",
		"................", "................", "................", "................"],
	"glasses": [
		"................", "................", "................", "................",
		"................", "######....######", "#....##..##....#", "#....#.##.#....#",
		"#....#....#....#", "#....#....#....#", "######....######", "................",
		"................", "................", "................", "................"],
	"body": [
		"......####......", ".....######.....", ".....######.....", "......####......",
		"................", "....########....", "...##########...", "...##########...",
		".#.##########.#.", "##.##########.##", ".#..########..#.", "....########....",
		"....###..###....", "....###..###....", "....###..###....", "................"],
	"shirt": [
		"................", "................", "....###..###....", "..####o##o####..",
		".#####.oo.#####.", "######.oo.######", "###.##....##.###", "....##....##....",
		"....##....##....", "....##....##....", "....##....##....", "....##....##....",
		"....########....", "................", "................", "................"],
	"disk": [
		"################", "#..##########..#", "#..##....o###..#", "#..##....o###..#",
		"#..##########..#", "#..............#", "#..............#", "#.############.#",
		"#.#oooooooooo#.#", "#.#o########o#.#", "#.#oooooooooo#.#", "#.#o########o#.#",
		"#.#oooooooooo#.#", "#.#oooooooooo#.#", "################", "................"],
}

const ADJ := {
	"up": ["...........", ".....#.....", "....###....", "...#####...", "..#######..", ".#########.", "....###....", "....###....", "....###....", "....###....", "..........."],
	"down": ["...........", "....###....", "....###....", "....###....", "....###....", ".#########.", "..#######..", "...#####...", "....###....", ".....#.....", "..........."],
	"left": ["...........", ".....#.....", "....##.....", "...###.....", "..#########", ".##########", "..#########", "...###.....", "....##.....", ".....#.....", "..........."],
	"right": ["...........", ".....#.....", ".....##....", ".....###...", "#########..", "##########.", "#########..", ".....###...", ".....##....", ".....#.....", "..........."],
	"bigger": ["...........", "..#######..", ".#.......#.", "#....#....#", "#....#....#", "#..#####..#", "#....#....#", "#....#....#", ".#.......#.", "..#######..", "..........."],
	"smaller": ["...........", "..#######..", ".#.......#.", "#.........#", "#.........#", "#..#####..#", "#.........#", "#.........#", ".#.......#.", "..#######..", "..........."],
	"wider": ["...........", "...........", "...........", "..#.....#..", ".##.....##.", "###########", ".##.....##.", "..#.....#..", "...........", "...........", "..........."],
	"narrower": ["...........", "...........", "...........", ".#.......#.", ".##.....##.", "####...####", ".##.....##.", ".#.......#.", "...........", "...........", "..........."],
	"rot_cw": ["...........", "...####....", "..#....#...", ".#......#..", ".#.....###.", ".#......#..", ".#.........", "..#....#...", "...####....", "...........", "..........."],
	"rot_ccw": ["...........", "....####...", "...#....#..", "..#......#.", ".###.....#.", "..#......#.", ".........#.", "...#....#..", "....####...", "...........", "..........."],
	"asym_up": ["...........", "........##.", "......##.#.", "....##.....", "..##.......", "##.........", "...........", "##.....##..", "..##.##....", "....#......", "..........."],
	"asym_down": ["...........", "##.........", "#.##.......", "....##.....", "......##...", "........##.", "...........", "..##.....##", "....##.##..", "......#....", "..........."],
	"flip": ["...........", ".....#.....", "..#..#..#..", ".##..#..##.", "###..#..###", ".##..#..##.", "..#..#..#..", ".....#.....", ".....#.....", ".....#.....", "..........."],
	"reset": ["...........", "..######...", ".#......#..", "#........#.", "#...#......", "#..###.....", "#.#####....", "#..........", ".#......#..", "..######...", "..........."],
	"undo": ["...........", "...#.......", "..##.......", ".#######...", "..##....#..", "...#.....#.", ".........#.", ".........#.", "........#..", "..#####....", "..........."],
	"redo": ["...........", ".......#...", ".......##..", "...#######.", "..#....##..", ".#.....#...", ".#.........", ".#.........", "..#........", "....#####..", "..........."],
}

static var _cache := {}

## Smooth tab icons drawn at 4x and downscaled (anti-aliased).
static func tab(name: String) -> ImageTexture:
	var key := "tabs_" + name
	if _cache.has(key):
		return _cache[key]
	var cv := PixelCanvas.new(16, 16, Color(0, 0, 0, 0), 4)
	var ink := INK
	var blue := Color(0.18, 0.4, 0.85)
	var skin := Color("f6d3b3")
	var ring := func(cx: float, cy: float, rx: float, ry: float, th: float, c: Color) -> void:
		cv.ellipse_ring(cx, cy, rx, ry, th, c)
	match name:
		"face":
			cv.ellipse(8, 8.5, 5.6, 6.6, skin)
			ring.call(8, 8.5, 5.6, 6.6, 1.2, ink)
			cv.ellipse(6, 8, 0.8, 0.9, ink)
			cv.ellipse(10, 8, 0.8, 0.9, ink)
			cv.stroke(PackedVector2Array([Vector2(6.2, 11.2), Vector2(8, 12), Vector2(9.8, 11.2)]), 0.8, ink)
		"hair":
			cv.ellipse(8, 9.5, 5, 5.6, skin)
			var hair := PackedVector2Array([Vector2(2.2, 10), Vector2(2.5, 5), Vector2(5, 2.2), Vector2(8, 1.6), Vector2(11, 2.2), Vector2(13.5, 5), Vector2(13.8, 10), Vector2(12, 7), Vector2(10.5, 8.5), Vector2(9, 6.5), Vector2(7, 8.5), Vector2(5.5, 6.5), Vector2(4, 8)])
			cv.polygon(hair, Color("8a4f1c"))
			var o := hair.duplicate()
			o.append(hair[0])
			cv.stroke(o, 0.9, ink)
		"brow":
			cv.stroke(PackedVector2Array([Vector2(1.5, 8), Vector2(4, 5.6), Vector2(7, 6.2)]), PackedFloat32Array([1.0, 2.0, 1.6]), ink)
			cv.stroke(PackedVector2Array([Vector2(14.5, 8), Vector2(12, 5.6), Vector2(9, 6.2)]), PackedFloat32Array([1.0, 2.0, 1.6]), ink)
			cv.ellipse(4.5, 11, 1, 1, ink)
			cv.ellipse(11.5, 11, 1, 1, ink)
		"eye":
			var up := PackedVector2Array()
			var lo := PackedVector2Array()
			for i in 13:
				var u := -1.0 + 2.0 * i / 12.0
				up.append(Vector2(8 + u * 6.5, 8 - 4.0 * (1.0 - u * u)))
				lo.append(Vector2(8 + u * 6.5, 8 + 3.4 * (1.0 - u * u)))
			var poly := up.duplicate()
			for i in range(12, -1, -1):
				poly.append(lo[i])
			cv.polygon(poly, Color.WHITE)
			cv.ellipse(8, 8, 3, 3, blue, func(p: Vector2) -> bool: return PixelCanvas._point_in_poly(p, poly))
			cv.ellipse(8, 8, 1.3, 1.3, ink)
			cv.ellipse(7, 6.9, 0.6, 0.6, Color.WHITE)
			cv.stroke(up, 1.4, ink)
			cv.stroke(lo, 0.9, ink)
		"nose":
			cv.stroke(PackedVector2Array([Vector2(8, 1.5), Vector2(7.2, 6), Vector2(8.6, 9.5), Vector2(10.4, 11.6), Vector2(9.6, 13.6), Vector2(7.4, 14), Vector2(5.8, 13.2)]), 1.6, ink)
		"mouth":
			cv.stroke(PackedVector2Array([Vector2(1.8, 6.5), Vector2(5, 9.8), Vector2(8, 10.8), Vector2(11, 9.8), Vector2(14.2, 6.5)]), 1.6, ink)
			cv.stroke(PackedVector2Array([Vector2(1.2, 5.6), Vector2(2.4, 7.4)]), 1.0, ink)
			cv.stroke(PackedVector2Array([Vector2(14.8, 5.6), Vector2(13.6, 7.4)]), 1.0, ink)
		"glasses":
			cv.ellipse(4.4, 8.5, 3.3, 3, Color(0.6, 0.82, 0.95, 0.6))
			cv.ellipse(11.6, 8.5, 3.3, 3, Color(0.6, 0.82, 0.95, 0.6))
			ring.call(4.4, 8.5, 3.3, 3, 1.1, ink)
			ring.call(11.6, 8.5, 3.3, 3, 1.1, ink)
			cv.stroke(PackedVector2Array([Vector2(7.6, 8), Vector2(8, 7.2), Vector2(8.4, 8)]), 0.9, ink)
		"body":
			cv.ellipse(8, 4, 3.4, 3.4, skin)
			ring.call(8, 4, 3.4, 3.4, 0.9, ink)
			var torso := PackedVector2Array([Vector2(5, 8.4), Vector2(11, 8.4), Vector2(11.6, 13.2), Vector2(4.4, 13.2)])
			cv.polygon(torso, Color.WHITE)
			var t2 := torso.duplicate()
			t2.append(torso[0])
			cv.stroke(t2, 0.9, ink)
			cv.ellipse(2.6, 11.6, 1.4, 1.4, skin)
			cv.ellipse(13.4, 11.6, 1.4, 1.4, skin)
			ring.call(2.6, 11.6, 1.4, 1.4, 0.7, ink)
			ring.call(13.4, 11.6, 1.4, 1.4, 0.7, ink)
			cv.rect(5, 13, 6, 2, ink)
		"shirt":
			var sh := PackedVector2Array([Vector2(5.5, 2), Vector2(7, 2.6), Vector2(9, 2.6), Vector2(10.5, 2), Vector2(15, 5.2), Vector2(13.2, 8), Vector2(11.6, 7), Vector2(11.6, 14.4), Vector2(4.4, 14.4), Vector2(4.4, 7), Vector2(2.8, 8), Vector2(1, 5.2)])
			cv.polygon(sh, Color.WHITE)
			cv.fill_where(blue, func(p: Vector2) -> bool: return PixelCanvas._point_in_poly(p, sh) and fmod(p.y, 3.0) < 1.2 and p.y > 6.0)
			var o2 := sh.duplicate()
			o2.append(sh[0])
			cv.stroke(o2, 1.0, ink)
		"beard":
			cv.ellipse(8, 6.5, 5, 5.6, Color("f6d3b3"))
			var bd := PackedVector2Array([Vector2(2.8, 6), Vector2(4, 11), Vector2(8, 15), Vector2(12, 11), Vector2(13.2, 6), Vector2(11, 9), Vector2(5, 9)])
			cv.polygon(bd, Color("8a4f1c"))
			cv.stroke(PackedVector2Array([Vector2(5.4, 9.2), Vector2(8, 8.4), Vector2(10.6, 9.2)]), 1.0, Color("6a3a10"))
			cv.ellipse(6, 5.5, 0.7, 0.8, ink)
			cv.ellipse(10, 5.5, 0.7, 0.8, ink)
			var bo := bd.duplicate()
			bo.append(bd[0])
			cv.stroke(bo, 0.8, ink)
			cv.ellipse_ring(8, 6.5, 5, 5.6, 0.8, ink)
		"gear":
			cv.polygon(PackedVector2Array([Vector2(3.5, 5), Vector2(12.5, 5), Vector2(13, 14.5), Vector2(3, 14.5)]), Color("e0302a"))
			cv.polygon(PackedVector2Array([Vector2(3.5, 5), Vector2(12.5, 5), Vector2(12.5, 8.5), Vector2(3.5, 8.5)]), Color("f2d02c"))
			cv.stroke(PackedVector2Array([Vector2(5.5, 5), Vector2(6, 2), Vector2(10, 2), Vector2(10.5, 5)]), 1.0, ink)
			cv.stroke(PackedVector2Array([Vector2(3.5, 5), Vector2(12.5, 5), Vector2(13, 14.5), Vector2(3, 14.5), Vector2(3.5, 5)]), 1.0, ink)
		"name":
			cv.polygon(PackedVector2Array([Vector2(1.5, 4), Vector2(14.5, 4), Vector2(14.5, 12), Vector2(1.5, 12)]), Color.WHITE)
			var o3 := PackedVector2Array([Vector2(1.5, 4), Vector2(14.5, 4), Vector2(14.5, 12), Vector2(1.5, 12), Vector2(1.5, 4)])
			cv.stroke(o3, 1.0, ink)
			cv.stroke(PackedVector2Array([Vector2(4, 9.6), Vector2(5.4, 6.4), Vector2(6.8, 9.6)]), 0.9, ink)
			cv.stroke(PackedVector2Array([Vector2(4.6, 8.4), Vector2(6.2, 8.4)]), 0.7, ink)
			cv.stroke(PackedVector2Array([Vector2(8.4, 6.4), Vector2(8.4, 9.6), Vector2(10.4, 9.6)]), 0.9, ink)
			cv.stroke(PackedVector2Array([Vector2(12, 6), Vector2(12, 10)]), 0.8, blue)
		"traits":
			var st := PackedVector2Array()
			for i in 10:
				var a := -PI / 2 + PI * i / 5.0
				var r := 6.6 if i % 2 == 0 else 2.8
				st.append(Vector2(8 + cos(a) * r, 8.6 + sin(a) * r))
			cv.polygon(st, Color("e6b52c"))
			var so := st.duplicate()
			so.append(st[0])
			cv.stroke(so, 0.9, ink)
		"disk":
			var d := PackedVector2Array([Vector2(1.8, 1.8), Vector2(12, 1.8), Vector2(14.2, 4), Vector2(14.2, 14.2), Vector2(1.8, 14.2)])
			cv.polygon(d, Color("3a5fb8"))
			cv.polygon(PackedVector2Array([Vector2(4.5, 1.8), Vector2(11, 1.8), Vector2(11, 6), Vector2(4.5, 6)]), Color("d8d8d8"))
			cv.rect(9, 2, 1, 3, Color("3a5fb8"))
			cv.polygon(PackedVector2Array([Vector2(3.8, 8.6), Vector2(12.2, 8.6), Vector2(12.2, 14.2), Vector2(3.8, 14.2)]), Color.WHITE)
			var d2 := d.duplicate()
			d2.append(d[0])
			cv.stroke(d2, 1.0, ink)
	var t := ImageTexture.create_from_image(cv.fitted(Vector2i(18, 18), false))
	_cache[key] = t
	return t

static func adjust(name: String) -> ImageTexture:
	return _bitmap("adj_" + name, ADJ.get(name, ADJ["reset"]), INK, Color.WHITE)

static func _bitmap(key: String, rows: Array, c: Color, c2: Color) -> ImageTexture:
	if _cache.has(key):
		return _cache[key]
	var cv := PixelCanvas.new(rows[0].length(), rows.size())
	cv.bitmap(PackedStringArray(rows), 0, 0, c, c2)
	var t := cv.texture()
	_cache[key] = t
	return t

## White face silhouette with a dark outline, drawn from the head profile.
static func face_shape(id: String, w := 28, h := 30) -> ImageTexture:
	var key := "face_" + id
	if _cache.has(key):
		return _cache[key]
	var shape := HeadShape.get_shape(id)
	var cv := PixelCanvas.new(w, h, Color(0, 0, 0, 0), 3)
	var poly := PackedVector2Array()
	var n := 40
	var sc := (h - 3) * 0.5 / 1.15
	for i in range(n + 1):
		var t := float(i) / n
		var ny := cos(t * PI)
		var hw := shape.profile(ny) * shape.W
		poly.append(Vector2(w * 0.5 + hw * sc, h * 0.5 - ny * shape.H * sc))
	for i in range(n, -1, -1):
		var t := float(i) / n
		var ny := cos(t * PI)
		var hw := shape.profile(ny) * shape.W
		poly.append(Vector2(w * 0.5 - hw * sc, h * 0.5 - ny * shape.H * sc))
	cv.polygon(poly, Color.WHITE)
	cv.outline(INK)
	var t2 := ImageTexture.create_from_image(cv.fitted(Vector2i(w, h), false))
	_cache[key] = t2
	return t2

## Thumbnail for a 2D face feature: the real (high-res) art, inked and
## smoothly downscaled to fit its button.
static func feature(cat: String, id: String, color := Color.BLACK, ink := true, max_size := Vector2i(36, 22)) -> ImageTexture:
	var key := "%s|%s|%s|%s" % [cat, id, color.to_html(), max_size]
	if _cache.has(key):
		return _cache[key]
	var img: Image = FeatureTextures.get_image(cat, id, color).duplicate()
	if ink:
		for y in img.get_height():
			for x in img.get_width():
				var p := img.get_pixel(x, y)
				if p.a > 0.0:
					img.set_pixel(x, y, Color(INK.r, INK.g, INK.b, p.a))
	var r := img.get_used_rect()
	if r.size.x <= 0:
		img = Image.create(1, 1, false, Image.FORMAT_RGBA8)
	else:
		img = img.get_region(r)
		var k := minf(minf(float(max_size.x) / r.size.x, float(max_size.y) / r.size.y), 1.0)
		img.resize(maxi(1, int(round(r.size.x * k))), maxi(1, int(round(r.size.y * k))), Image.INTERPOLATE_LANCZOS)
	var t := ImageTexture.create_from_image(img)
	_cache[key] = t
	return t

static func cheeks(id: String, skin: Color) -> ImageTexture:
	var key := "cheek|%s|%s" % [id, skin.to_html()]
	if _cache.has(key):
		return _cache[key]
	var cv := PixelCanvas.new(24, 24, Color(0, 0, 0, 0), 3)
	cv.ellipse(12, 12, 11, 11, skin)
	var f := FeatureTextures.get_image("cheeks", id)
	for Y in cv.H:
		for X in cv.W:
			var c := f.get_pixel(clampi(X * f.get_width() / cv.W, 0, f.get_width() - 1), clampi(Y * f.get_height() / cv.H, 0, f.get_height() - 1))
			if c.a > 0.0 and cv.img.get_pixel(X, Y).a > 0.0:
				cv.hpx(X, Y, c)
	cv.outline(INK)
	var t := ImageTexture.create_from_image(cv.fitted(Vector2i(24, 24), false))
	_cache[key] = t
	return t

static func mole(id: String) -> ImageTexture:
	var cv := PixelCanvas.new(20, 20, Color(0, 0, 0, 0), 3)
	cv.ellipse(10, 10, 9, 9, Color("f6d3b3"))
	cv.outline(INK)
	if id != "mole_none":
		cv.ellipse(13, 12, 1.2, 1.2, Color("2a1a10"))
	else:
		cv.stroke(PackedVector2Array([Vector2(4, 4), Vector2(16, 16)]), 1.2, Color("9a2828"))
	return ImageTexture.create_from_image(cv.fitted(Vector2i(20, 20), false))

## Front-view hat icon (smooth).
static func hat(def: Dictionary, col: Color, col2: Color) -> ImageTexture:
	var key := "hat|%s|%s|%s" % [def.get("id", ""), col.to_html(), col2.to_html()]
	if _cache.has(key):
		return _cache[key]
	var cv := PixelCanvas.new(32, 26, Color(0, 0, 0, 0), 4)
	var trim := col2 if def.get("secondary", false) else col.darkened(0.2)
	var kind: String = def.get("kind", "none")
	var shape := func(poly: PackedVector2Array, c: Color) -> void:
		cv.polygon(poly, c)
		var o := poly.duplicate()
		o.append(poly[0])
		cv.stroke(o, 0.9, INK)
	match kind:
		"none":
			return null
		"cap":
			var dome := PackedVector2Array()
			for i in 13:
				var a := PI + PI * i / 12.0
				dome.append(Vector2(15 + cos(a) * 10, 15 + sin(a) * 10))
			shape.call(dome, col)
			shape.call(PackedVector2Array([Vector2(13, 14), Vector2(30, 14), Vector2(28, 18), Vector2(13, 17)]), col)
			shape.call(PackedVector2Array([Vector2(5, 13), Vector2(25, 13), Vector2(25, 15.5), Vector2(5, 15.5)]), trim)
		"beanie":
			var dome2 := PackedVector2Array()
			for i in 13:
				var a := PI + PI * i / 12.0
				dome2.append(Vector2(16 + cos(a) * 10, 17 + sin(a) * 12))
			shape.call(dome2, col)
			shape.call(PackedVector2Array([Vector2(5.5, 15), Vector2(26.5, 15), Vector2(26.5, 20), Vector2(5.5, 20)]), trim)
			cv.ellipse(16, 4, 2.6, 2.6, trim)
			cv.ellipse_ring(16, 4, 2.6, 2.6, 0.8, INK)
		"bowler":
			var dome3 := PackedVector2Array()
			for i in 13:
				var a := PI + PI * i / 12.0
				dome3.append(Vector2(16 + cos(a) * 8, 17 + sin(a) * 11))
			shape.call(dome3, col)
			shape.call(PackedVector2Array([Vector2(2, 17), Vector2(30, 17), Vector2(28, 20), Vector2(4, 20)]), col)
			shape.call(PackedVector2Array([Vector2(8, 14), Vector2(24, 14), Vector2(24, 16.5), Vector2(8, 16.5)]), trim)
		"tophat":
			shape.call(PackedVector2Array([Vector2(9, 2), Vector2(23, 2), Vector2(22, 19), Vector2(10, 19)]), col)
			shape.call(PackedVector2Array([Vector2(10, 15), Vector2(22, 15), Vector2(22, 18), Vector2(10, 18)]), trim)
			shape.call(PackedVector2Array([Vector2(2, 19), Vector2(30, 19), Vector2(28, 22), Vector2(4, 22)]), col)
		"sunhat":
			shape.call(PackedVector2Array([Vector2(1, 17), Vector2(31, 17), Vector2(27, 21), Vector2(5, 21)]), col)
			var dome4 := PackedVector2Array()
			for i in 13:
				var a := PI + PI * i / 12.0
				dome4.append(Vector2(16 + cos(a) * 8, 17 + sin(a) * 9))
			shape.call(dome4, col)
			shape.call(PackedVector2Array([Vector2(8, 14), Vector2(24, 14), Vector2(24, 16.5), Vector2(8, 16.5)]), trim)
		"crown":
			shape.call(PackedVector2Array([Vector2(4, 20), Vector2(4, 8), Vector2(10, 14), Vector2(16, 5), Vector2(22, 14), Vector2(28, 8), Vector2(28, 20)]), Color("e6b52c"))
			for x in [10.0, 16.0, 22.0]:
				cv.ellipse(x, 17, 1.4, 1.4, Color("d8323a"))
		"headband":
			var band := PackedVector2Array()
			for i in 13:
				var a := PI + PI * i / 12.0
				band.append(Vector2(16 + cos(a) * 11, 19 + sin(a) * 12))
			for i in range(12, -1, -1):
				var a := PI + PI * i / 12.0
				band.append(Vector2(16 + cos(a) * 8.5, 19 + sin(a) * 9.5))
			shape.call(band, col)
		"party":
			shape.call(PackedVector2Array([Vector2(16, 3), Vector2(24, 22), Vector2(8, 22)]), col)
			cv.stroke(PackedVector2Array([Vector2(12.5, 14), Vector2(19.5, 14)]), 1.2, trim)
			cv.ellipse(16, 3, 2.4, 2.4, trim)
			cv.ellipse_ring(16, 3, 2.4, 2.4, 0.8, INK)
	var t := ImageTexture.create_from_image(cv.fitted(Vector2i(34, 28), false))
	_cache[key] = t
	return t

## Mask warped onto a small face.
static func mask(id: String, color: Color, skin: Color) -> ImageTexture:
	var key := "mask|%s|%s|%s" % [id, color.to_html(), skin.to_html()]
	if _cache.has(key):
		return _cache[key]
	var d := FeatureDB.get_def("masks", id)
	if d.get("ops", []).is_empty():
		return null
	var img := MaskBuilder.icon_image(d, color, skin)
	img.resize(64, 64, Image.INTERPOLATE_LANCZOS)
	var t := ImageTexture.create_from_image(img)
	_cache[key] = t
	return t

## Small face with the tattoo / marking painted on it.
static func facemark(cat: String, id: String, color: Color, skin: Color) -> ImageTexture:
	var key := "fm|%s|%s|%s|%s" % [cat, id, color.to_html(), skin.to_html()]
	if _cache.has(key):
		return _cache[key]
	var d := FeatureDB.get_def(cat, id)
	if d.get("ops", []).is_empty():
		return null
	var cv := PixelCanvas.new(64, 64, Color(0, 0, 0, 0), 2)
	var face := PackedVector2Array()
	var shape := HeadShape.get_shape("head_classic")
	for i in 41:
		var ny := cos(PI * i / 40.0)
		face.append(Vector2(32 + shape.profile(ny) * shape.W * 40.0, (0.65 - ny * shape.H) / 1.6 * 64.0))
	for i in range(40, -1, -1):
		var ny := cos(PI * i / 40.0)
		face.append(Vector2(32 - shape.profile(ny) * shape.W * 40.0, (0.65 - ny * shape.H) / 1.6 * 64.0))
	cv.polygon(face, skin)
	for e in [17.6, 46.4]:
		cv.ellipse(e, 27, 4.5, 2.2, Color.WHITE)
		cv.ellipse_ring(e, 27, 4.5, 2.2, 0.9, INK)
		cv.ellipse(e, 27.4, 1.6, 1.6, INK)
	cv.stroke(PackedVector2Array([Vector2(27, 51), Vector2(37, 51)]), 1.0, INK)
	OpsPainter.paint(cv, d.get("ops", []), OpsPainter.palette(color, color, skin))
	var o := face.duplicate()
	o.append(face[0])
	cv.stroke(o, 1.2, INK)
	var t := ImageTexture.create_from_image(cv.fitted(Vector2i(34, 34), true))
	_cache[key] = t
	return t

static func gender(g: String) -> ImageTexture:
	var key := "gender_" + g
	if _cache.has(key):
		return _cache[key]
	var cv := PixelCanvas.new(16, 16, Color(0, 0, 0, 0), 4)
	var c := Color("3a72d8") if g == "male" else Color("e0508a")
	if g == "male":
		cv.ellipse_ring(6.5, 9.5, 4, 4, 1.6, c)
		cv.stroke(PackedVector2Array([Vector2(9.5, 6.5), Vector2(14, 2)]), 1.6, c)
		cv.stroke(PackedVector2Array([Vector2(10, 2), Vector2(14, 2), Vector2(14, 6)]), 1.6, c)
	else:
		cv.ellipse_ring(8, 6, 4, 4, 1.6, c)
		cv.stroke(PackedVector2Array([Vector2(8, 10), Vector2(8, 15)]), 1.6, c)
		cv.stroke(PackedVector2Array([Vector2(5.5, 12.6), Vector2(10.5, 12.6)]), 1.6, c)
	var t := ImageTexture.create_from_image(cv.fitted(Vector2i(16, 16), false))
	_cache[key] = t
	return t

## Gear thumbnails: a tiny flat drawing per item.
static func gear(lib: String, id: String, d: CharacterData) -> ImageTexture:
	var def := FeatureDB.get_def(lib, id)
	var kind: String = def.get("kind", "none")
	if kind == "none":
		return null
	var slot: String = {"backpacks": "backpack", "weapons": "weapon", "pets": "pet"}[lib]
	var col := d.f(slot).color
	var col2 := d.f(slot).color2
	var key := "gear|%s|%s|%s" % [id, col.to_html(), col2.to_html()]
	if _cache.has(key):
		return _cache[key]
	var cv := PixelCanvas.new(32, 28, Color(0, 0, 0, 0), 4)
	var shape := func(poly: PackedVector2Array, c: Color) -> void:
		cv.polygon(poly, c)
		var o := poly.duplicate()
		o.append(poly[0])
		cv.stroke(o, 0.9, INK)
	var oval := func(cx: float, cy: float, rx: float, ry: float, c: Color) -> void:
		cv.ellipse(cx, cy, rx, ry, c)
		cv.ellipse_ring(cx, cy, rx, ry, 0.9, INK)
	var eyes := func(cx: float, cy: float, sp: float) -> void:
		cv.ellipse(cx - sp, cy, 0.9, 1.1, INK)
		cv.ellipse(cx + sp, cy, 0.9, 1.1, INK)
	match kind:
		"school":
			shape.call(PackedVector2Array([Vector2(8, 6), Vector2(24, 6), Vector2(25, 25), Vector2(7, 25)]), col)
			shape.call(PackedVector2Array([Vector2(8, 6), Vector2(24, 6), Vector2(24, 13), Vector2(8, 13)]), col2)
			shape.call(PackedVector2Array([Vector2(11, 17), Vector2(21, 17), Vector2(21, 23), Vector2(11, 23)]), col2)
			cv.stroke(PackedVector2Array([Vector2(12, 6), Vector2(13, 2), Vector2(19, 2), Vector2(20, 6)]), 1.1, INK)
		"hiking":
			shape.call(PackedVector2Array([Vector2(9, 6), Vector2(23, 6), Vector2(24, 26), Vector2(8, 26)]), col)
			oval.call(16, 5, 9, 3, col2)
			shape.call(PackedVector2Array([Vector2(11, 15), Vector2(21, 15), Vector2(21, 22), Vector2(11, 22)]), col.darkened(0.15))
		"jet":
			for x in [11.0, 21.0]:
				shape.call(PackedVector2Array([Vector2(x - 3.5, 7), Vector2(x + 3.5, 7), Vector2(x + 3.5, 20), Vector2(x - 3.5, 20)]), Color("b8c0c8"))
				shape.call(PackedVector2Array([Vector2(x - 3.5, 7), Vector2(x, 2), Vector2(x + 3.5, 7)]), col2)
				shape.call(PackedVector2Array([Vector2(x - 2.5, 20), Vector2(x + 2.5, 20), Vector2(x, 27)]), Color("f28a1c"))
		"teddy":
			oval.call(16, 19, 7, 7, col)
			oval.call(10, 6, 2.6, 2.6, col)
			oval.call(22, 6, 2.6, 2.6, col)
			oval.call(16, 10, 6.5, 6, col)
			oval.call(16, 12, 2.6, 2, col.lightened(0.45))
			eyes.call(16, 9, 2.4)
		"wings":
			for sg in [-1.0, 1.0]:
				oval.call(16 + sg * 7, 10, 6.5, 6, col.lightened(0.4))
				oval.call(16 + sg * 6, 20, 4.5, 4, col.lightened(0.25))
		"sword":
			shape.call(PackedVector2Array([Vector2(15, 2), Vector2(17, 2), Vector2(17.5, 18), Vector2(14.5, 18)]), Color("c8d0d8"))
			shape.call(PackedVector2Array([Vector2(10, 18), Vector2(22, 18), Vector2(22, 20), Vector2(10, 20)]), Color("e6b52c"))
			shape.call(PackedVector2Array([Vector2(15, 20), Vector2(17, 20), Vector2(17, 26), Vector2(15, 26)]), Color("6a3a1a"))
		"blaster":
			shape.call(PackedVector2Array([Vector2(4, 9), Vector2(22, 9), Vector2(22, 16), Vector2(4, 16)]), col)
			shape.call(PackedVector2Array([Vector2(22, 10.5), Vector2(29, 10.5), Vector2(29, 14), Vector2(22, 14)]), col2)
			shape.call(PackedVector2Array([Vector2(6, 16), Vector2(11, 16), Vector2(10, 25), Vector2(5, 25)]), col.darkened(0.2))
		"water":
			shape.call(PackedVector2Array([Vector2(5, 11), Vector2(22, 11), Vector2(22, 17), Vector2(5, 17)]), col2)
			oval.call(13, 8, 5, 3.5, Color("7ac8f0"))
			shape.call(PackedVector2Array([Vector2(22, 12.5), Vector2(28, 13), Vector2(28, 15), Vector2(22, 15.5)]), col)
			shape.call(PackedVector2Array([Vector2(6, 17), Vector2(10, 17), Vector2(9, 25), Vector2(5, 25)]), col2.darkened(0.2))
		"wand":
			cv.stroke(PackedVector2Array([Vector2(8, 26), Vector2(18, 12)]), 2.0, Color("3a2a4a"))
			var st := PackedVector2Array()
			for i in 10:
				var a := -PI / 2 + PI * i / 5.0
				var r := 7.0 if i % 2 == 0 else 3.0
				st.append(Vector2(21 + cos(a) * r, 8 + sin(a) * r))
			shape.call(st, Color("f2d02c"))
		"pan":
			oval.call(16, 10, 9, 8, Color("4a4a50"))
			oval.call(16, 10, 6.5, 5.5, Color("6a6a72"))
			shape.call(PackedVector2Array([Vector2(14.5, 18), Vector2(17.5, 18), Vector2(17.5, 27), Vector2(14.5, 27)]), Color("2a2a2a"))
		"cat":
			oval.call(16, 16, 9, 8, col)
			shape.call(PackedVector2Array([Vector2(8, 12), Vector2(9, 3), Vector2(14, 9)]), col)
			shape.call(PackedVector2Array([Vector2(24, 12), Vector2(23, 3), Vector2(18, 9)]), col)
			eyes.call(16, 15, 3.5)
			cv.ellipse(16, 18.5, 1, 0.7, Color("f0a0b0"))
		"dog":
			oval.call(16, 15, 8.5, 8, col)
			oval.call(8, 16, 2.6, 6, col.darkened(0.25))
			oval.call(24, 16, 2.6, 6, col.darkened(0.25))
			oval.call(16, 19, 4, 3, col.lightened(0.5))
			eyes.call(16, 13, 3.4)
			cv.ellipse(16, 17.5, 1.5, 1.1, INK)
		"bunny":
			oval.call(12.5, 7, 2.4, 6.5, col)
			oval.call(19.5, 7, 2.4, 6.5, col)
			oval.call(16, 18, 8, 7.5, col)
			eyes.call(16, 17, 3.2)
			cv.ellipse(16, 20, 1, 0.7, Color("f0a0b0"))
		"duck":
			oval.call(16, 15, 8.5, 8, col)
			shape.call(PackedVector2Array([Vector2(12, 19), Vector2(20, 19), Vector2(16, 23)]), Color("f28a1c"))
			eyes.call(16, 14, 3.4)
	var t := ImageTexture.create_from_image(cv.fitted(Vector2i(32, 28), false))
	_cache[key] = t
	return t
