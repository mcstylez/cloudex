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
