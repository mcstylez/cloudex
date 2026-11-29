class_name PixelCanvas
extends RefCounted
## Small rasteriser used to draw every facial feature, icon and UI texture.
## Shapes are given in *logical* canvas units (e.g. a 32x32 eye). With
## `scale` > 1 the canvas is rendered at a higher resolution so the art stays
## smooth when filtered (mipmapped textures give anti-aliased edges).
## Masks / predicates receive the logical position (Vector2) of a pixel centre.

var w: int        ## logical width
var h: int        ## logical height
var s: int        ## supersampling factor
var W: int        ## real image width
var H: int        ## real image height
var img: Image

func _init(width: int, height: int, fill := Color(0, 0, 0, 0), scale := 1) -> void:
	w = width
	h = height
	s = maxi(1, scale)
	W = w * s
	H = h * s
	img = Image.create(W, H, false, Image.FORMAT_RGBA8)
	img.fill(fill)

## Blend one real pixel.
func hpx(X: int, Y: int, c: Color) -> void:
	if X < 0 or Y < 0 or X >= W or Y >= H:
		return
	if c.a >= 0.999:
		img.set_pixel(X, Y, c)
	elif c.a > 0.0:
		var d := img.get_pixel(X, Y)
		var a := c.a + d.a * (1.0 - c.a)
		if a <= 0.0:
			return
		var rgb := (Color(c.r, c.g, c.b) * c.a + Color(d.r, d.g, d.b) * d.a * (1.0 - c.a)) / a
		img.set_pixel(X, Y, Color(rgb.r, rgb.g, rgb.b, a))

## Logical pixel (fills an s x s block).
func px(x: int, y: int, c: Color) -> void:
	for yy in s:
		for xx in s:
			hpx(x * s + xx, y * s + yy, c)

func get_px(x: int, y: int) -> Color:
	if x >= 0 and y >= 0 and x < w and y < h:
		return img.get_pixel(x * s + s / 2, y * s + s / 2)
	return Color(0, 0, 0, 0)

func _p(X: int, Y: int) -> Vector2:
	return Vector2((X + 0.5) / s, (Y + 0.5) / s)

func _range(lo: float, hi: float, maxv: int) -> Array:
	return [maxi(0, int(floor(lo * s))), mini(maxv, int(ceil(hi * s)))]

func rect(x: int, y: int, rw: int, rh: int, c: Color) -> void:
	for yy in range(maxi(0, y), mini(h, y + rh)):
		for xx in range(maxi(0, x), mini(w, x + rw)):
			px(xx, yy, c)

func rect_outline(x: int, y: int, rw: int, rh: int, c: Color) -> void:
	for xx in range(x, x + rw):
		px(xx, y, c)
		px(xx, y + rh - 1, c)
	for yy in range(y, y + rh):
		px(x, yy, c)
		px(x + rw - 1, yy, c)

## Fill every real pixel whose logical centre satisfies fn(p: Vector2) -> bool.
func fill_where(c: Color, fn: Callable, bounds := Rect2()) -> void:
	var b := bounds if bounds.size != Vector2.ZERO else Rect2(0, 0, w, h)
	var ry := _range(b.position.y, b.end.y, H)
	var rx := _range(b.position.x, b.end.x, W)
	for Y in range(ry[0], ry[1]):
		for X in range(rx[0], rx[1]):
			if fn.call(_p(X, Y)):
				hpx(X, Y, c)

func ellipse(cx: float, cy: float, rx: float, ry: float, c: Color, mask := Callable()) -> void:
	if rx <= 0.0 or ry <= 0.0:
		return
	var yr := _range(cy - ry - 1, cy + ry + 1, H)
	var xr := _range(cx - rx - 1, cx + rx + 1, W)
	for Y in range(yr[0], yr[1]):
		for X in range(xr[0], xr[1]):
			var p := _p(X, Y)
			var dx := (p.x - cx) / rx
			var dy := (p.y - cy) / ry
			if dx * dx + dy * dy <= 1.0:
				if mask.is_valid() and not mask.call(p):
					continue
				hpx(X, Y, c)

func ellipse_ring(cx: float, cy: float, rx: float, ry: float, th: float, c: Color) -> void:
	var yr := _range(cy - ry - th - 1, cy + ry + th + 1, H)
	var xr := _range(cx - rx - th - 1, cx + rx + th + 1, W)
	for Y in range(yr[0], yr[1]):
		for X in range(xr[0], xr[1]):
			var p := _p(X, Y)
			var dx := p.x - cx
			var dy := p.y - cy
			var o := (dx * dx) / ((rx + th * 0.5) * (rx + th * 0.5)) + (dy * dy) / ((ry + th * 0.5) * (ry + th * 0.5))
			var i := (dx * dx) / maxf(0.01, (rx - th * 0.5) * (rx - th * 0.5)) + (dy * dy) / maxf(0.01, (ry - th * 0.5) * (ry - th * 0.5))
			if o <= 1.0 and (i >= 1.0 or rx - th * 0.5 <= 0.0):
				hpx(X, Y, c)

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
	var yr := _range(r.position.y, r.end.y + 1, H)
	var xr := _range(r.position.x, r.end.x + 1, W)
	for Y in range(yr[0], yr[1]):
		for X in range(xr[0], xr[1]):
			var p := _p(X, Y)
			if _point_in_poly(p, poly):
				if mask.is_valid() and not mask.call(p):
					continue
				hpx(X, Y, c)

static func _seg_dist(p: Vector2, a: Vector2, b: Vector2) -> Vector2:
	var ab := b - a
	var l2 := ab.length_squared()
	var t := 0.0
	if l2 > 0.0:
		t = clampf((p - a).dot(ab) / l2, 0.0, 1.0)
	return Vector2(p.distance_to(a + ab * t), t)

## Polyline with per-point thickness (interpolated). jag = bushy edge.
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
		maxth = maxf(maxth, t)
	var r := Rect2(pts[0], Vector2.ZERO)
	for p in pts:
		r = r.expand(p)
	r = r.grow(maxth + jag + 1.0)
	var yr := _range(r.position.y, r.end.y, H)
	var xr := _range(r.position.x, r.end.x, W)
	for Y in range(yr[0], yr[1]):
		for X in range(xr[0], xr[1]):
			var p := _p(X, Y)
			var hit := false
			if pts.size() == 1:
				hit = p.distance_to(pts[0]) <= ths[0] * 0.5
			for i in range(pts.size() - 1):
				var dt := _seg_dist(p, pts[i], pts[i + 1])
				var thk := lerpf(ths[i], ths[i + 1], dt.y) * 0.5
				if jag > 0.0:
					thk += (hash_f(int(p.x), int(p.y)) - 0.35) * jag
				if dt.x <= thk:
					hit = true
					break
			if hit:
				if mask.is_valid() and not mask.call(p):
					continue
				hpx(X, Y, c)

static func hash_f(x: int, y: int) -> float:
	var n := (x * 374761393 + y * 668265263) & 0x7fffffff
	n = ((n ^ (n >> 13)) * 1274126177) & 0x7fffffff
	return float(n & 0xffff) / 65535.0

## String-art bitmap ("#" = c, "o" = c2, "+" = c3) in logical pixels.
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

## Outline of logical thickness 1 around opaque pixels.
func outline(c: Color) -> void:
	var src := img.duplicate()
	for Y in H:
		for X in W:
			if src.get_pixel(X, Y).a > 0.5:
				continue
			var found := false
			for dy in range(-s, s + 1):
				for dx in range(-s, s + 1):
					if dx * dx + dy * dy > s * s:
						continue
					var qx := X + dx
					var qy := Y + dy
					if qx >= 0 and qy >= 0 and qx < W and qy < H and src.get_pixel(qx, qy).a > 0.5:
						found = true
						break
				if found:
					break
			if found:
				img.set_pixel(X, Y, c)

func recolor(c: Color) -> void:
	for Y in H:
		for X in W:
			var p := img.get_pixel(X, Y)
			if p.a > 0.0:
				img.set_pixel(X, Y, Color(c.r, c.g, c.b, p.a))

## Texture; supersampled canvases get mipmaps for smooth, anti-aliased edges.
func texture() -> ImageTexture:
	if s > 1:
		var m := img.duplicate()
		m.generate_mipmaps()
		return ImageTexture.create_from_image(m)
	return ImageTexture.create_from_image(img)

## Downscaled, smooth copy fitting inside max_size (for icons).
func fitted(max_size: Vector2i, trim := true) -> Image:
	var src := img.duplicate()
	if trim:
		var r: Rect2i = src.get_used_rect()
		if r.size.x <= 0:
			return Image.create(1, 1, false, Image.FORMAT_RGBA8)
		r = r.grow(s).intersection(Rect2i(Vector2i.ZERO, src.get_size()))
		src = src.get_region(r)
	var k := minf(float(max_size.x) / src.get_width(), float(max_size.y) / src.get_height())
	k = minf(k, 1.0)
	src.resize(maxi(1, int(round(src.get_width() * k))), maxi(1, int(round(src.get_height() * k))), Image.INTERPOLATE_LANCZOS)
	return src
