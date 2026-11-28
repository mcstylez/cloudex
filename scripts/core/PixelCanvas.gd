class_name PixelCanvas
extends RefCounted
## Tiny aliased rasteriser used to draw every facial feature, icon and UI texture.
## Deliberately has NO anti-aliasing so edges stay jagged and pixel-crisp,
## mimicking low-resolution handheld face textures.

var w: int
var h: int
var img: Image

func _init(width: int, height: int, fill := Color(0, 0, 0, 0)) -> void:
	w = width
	h = height
	img = Image.create(w, h, false, Image.FORMAT_RGBA8)
	img.fill(fill)

func px(x: int, y: int, c: Color) -> void:
	if x >= 0 and y >= 0 and x < w and y < h:
		if c.a >= 0.999:
			img.set_pixel(x, y, c)
		elif c.a > 0.0:
			var d := img.get_pixel(x, y)
			var a := c.a + d.a * (1.0 - c.a)
			if a <= 0.0:
				return
			var rgb := (Color(c.r, c.g, c.b) * c.a + Color(d.r, d.g, d.b) * d.a * (1.0 - c.a)) / a
			img.set_pixel(x, y, Color(rgb.r, rgb.g, rgb.b, a))

func get_px(x: int, y: int) -> Color:
	if x >= 0 and y >= 0 and x < w and y < h:
		return img.get_pixel(x, y)
	return Color(0, 0, 0, 0)

func rect(x: int, y: int, rw: int, rh: int, c: Color) -> void:
	for yy in range(max(0, y), min(h, y + rh)):
		for xx in range(max(0, x), min(w, x + rw)):
			px(xx, yy, c)

func rect_outline(x: int, y: int, rw: int, rh: int, c: Color) -> void:
	for xx in range(x, x + rw):
		px(xx, y, c)
		px(xx, y + rh - 1, c)
	for yy in range(y, y + rh):
		px(x, yy, c)
		px(x + rw - 1, yy, c)

## Filled ellipse, pixel-centre test. Optional mask Callable(x,y)->bool.
func ellipse(cx: float, cy: float, rx: float, ry: float, c: Color, mask := Callable()) -> void:
	if rx <= 0.0 or ry <= 0.0:
		return
	for y in range(max(0, int(floor(cy - ry - 1))), min(h, int(ceil(cy + ry + 1)))):
		for x in range(max(0, int(floor(cx - rx - 1))), min(w, int(ceil(cx + rx + 1)))):
			var dx := (x + 0.5 - cx) / rx
			var dy := (y + 0.5 - cy) / ry
			if dx * dx + dy * dy <= 1.0:
				if mask.is_valid() and not mask.call(x, y):
					continue
				px(x, y, c)

func ellipse_ring(cx: float, cy: float, rx: float, ry: float, th: float, c: Color) -> void:
	for y in range(max(0, int(floor(cy - ry - th - 1))), min(h, int(ceil(cy + ry + th + 1)))):
		for x in range(max(0, int(floor(cx - rx - th - 1))), min(w, int(ceil(cx + rx + th + 1)))):
			var dx := (x + 0.5 - cx)
			var dy := (y + 0.5 - cy)
			var o := (dx * dx) / ((rx + th * 0.5) * (rx + th * 0.5)) + (dy * dy) / ((ry + th * 0.5) * (ry + th * 0.5))
			var i := (dx * dx) / maxf(0.01, (rx - th * 0.5) * (rx - th * 0.5)) + (dy * dy) / maxf(0.01, (ry - th * 0.5) * (ry - th * 0.5))
			if o <= 1.0 and (i >= 1.0 or rx - th * 0.5 <= 0.0):
				px(x, y, c)

static func _point_in_poly(p: Vector2, poly: PackedVector2Array) -> bool:
	var inside := false
	var j := poly.size() - 1
	for i in poly.size():
		var a := poly[i]
		var b := poly[j]
		if (a.y > p.y) != (b.y > p.y):
			var xi := (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x
			if p.x < xi:
				inside = not inside
		j = i
	return inside

func polygon(poly: PackedVector2Array, c: Color, mask := Callable()) -> void:
	if poly.size() < 3:
		return
	var r := Rect2(poly[0], Vector2.ZERO)
	for p in poly:
		r = r.expand(p)
	for y in range(max(0, int(floor(r.position.y))), min(h, int(ceil(r.end.y)) + 1)):
		for x in range(max(0, int(floor(r.position.x))), min(w, int(ceil(r.end.x)) + 1)):
			if _point_in_poly(Vector2(x + 0.5, y + 0.5), poly):
				if mask.is_valid() and not mask.call(x, y):
					continue
				px(x, y, c)

static func _seg_dist(p: Vector2, a: Vector2, b: Vector2) -> Vector2:
	## returns (distance, t along segment)
	var ab := b - a
	var l2 := ab.length_squared()
	var t := 0.0
	if l2 > 0.0:
		t = clampf((p - a).dot(ab) / l2, 0.0, 1.0)
	return Vector2(p.distance_to(a + ab * t), t)

## Polyline with per-point thickness (linearly interpolated). jag adds a bushy,
## hash-based roughness to the outline.
func stroke(pts: PackedVector2Array, th, c: Color, jag := 0.0, mask := Callable()) -> void:
	if pts.size() == 0:
		return
	var ths := PackedFloat32Array()
	for i in pts.size():
		if th is float or th is int:
			ths.append(float(th))
		else:
			ths.append(float(th[min(i, th.size() - 1)]))
	var maxth := 0.0
	for t in ths:
		maxth = max(maxth, t)
	var r := Rect2(pts[0], Vector2.ZERO)
	for p in pts:
		r = r.expand(p)
	r = r.grow(maxth + jag + 1.0)
	for y in range(max(0, int(floor(r.position.y))), min(h, int(ceil(r.end.y)))):
		for x in range(max(0, int(floor(r.position.x))), min(w, int(ceil(r.end.x)))):
			var p := Vector2(x + 0.5, y + 0.5)
			var hit := false
			if pts.size() == 1:
				hit = p.distance_to(pts[0]) <= ths[0] * 0.5
			for i in range(pts.size() - 1):
				var dt := _seg_dist(p, pts[i], pts[i + 1])
				var thk := lerpf(ths[i], ths[i + 1], dt.y) * 0.5
				if jag > 0.0:
					thk += (hash_f(x, y) - 0.35) * jag
				if dt.x <= thk:
					hit = true
					break
			if hit:
				if mask.is_valid() and not mask.call(x, y):
					continue
				px(x, y, c)

static func hash_f(x: int, y: int) -> float:
	var n := (x * 374761393 + y * 668265263) & 0x7fffffff
	n = ((n ^ (n >> 13)) * 1274126177) & 0x7fffffff
	return float(n & 0xffff) / 65535.0

## Draws a string-art bitmap ("#" = c, "o" = c2, "." = clear) at offset.
func bitmap(rows: PackedStringArray, ox: int, oy: int, c: Color, c2 := Color.WHITE, c3 := Color(0.5, 0.5, 0.5)) -> void:
	for y in rows.size():
		var row: String = rows[y]
		for x in row.length():
			var ch := row[x]
			if ch == "#":
				px(ox + x, oy + y, c)
			elif ch == "o":
				px(ox + x, oy + y, c2)
			elif ch == "+":
				px(ox + x, oy + y, c3)

## Adds a 1px outline of colour c around every opaque pixel (used for icons).
func outline(c: Color) -> void:
	var src := img.duplicate()
	for y in h:
		for x in w:
			if src.get_pixel(x, y).a > 0.5:
				continue
			for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
				var q: Vector2i = Vector2i(x, y) + d
				if q.x >= 0 and q.y >= 0 and q.x < w and q.y < h and src.get_pixel(q.x, q.y).a > 0.5:
					img.set_pixel(x, y, c)
					break

func recolor(c: Color) -> void:
	for y in h:
		for x in w:
			var p := img.get_pixel(x, y)
			if p.a > 0.0:
				img.set_pixel(x, y, Color(c.r, c.g, c.b, p.a))

func texture() -> ImageTexture:
	return ImageTexture.create_from_image(img)
