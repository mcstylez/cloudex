class_name AccessoryArt
extends RefCounted
## Glasses, facial hair and cheek textures. All painted on the same face plane
## as the eyes so they can never drift away from the head.

static func glasses(d: Dictionary, frame: Color) -> Image:
	var cv := PixelCanvas.new(64, 24)
	var kind: String = d.get("kind", "none")
	if kind == "none":
		return cv.img
	var rx := float(d.get("rx", 10))
	var ry := float(d.get("ry", 6.5))
	var th := float(d.get("th", 1.6))
	var tint := float(d.get("tint", 0.22))
	var lens := Color(0.55, 0.78, 0.95, tint) if tint < 0.6 else Color(0.06, 0.06, 0.1, tint)
	for side in [-1.0, 1.0]:
		var cx: float = 32.0 + side * 16.0
		var cy := 12.0
		var outer := 1.0 if side < 0.0 else -1.0  # +x direction towards the temple
		match kind:
			"rect":
				var poly := PackedVector2Array([Vector2(cx - rx, cy - ry), Vector2(cx + rx, cy - ry), Vector2(cx + rx, cy + ry), Vector2(cx - rx, cy + ry)])
				cv.polygon(poly, lens)
				poly.append(poly[0])
				cv.stroke(poly, th, frame)
			"ellipse":
				cv.ellipse(cx, cy, rx, ry, lens)
				cv.ellipse_ring(cx, cy, rx, ry, th, frame)
			"cat":
				cv.ellipse(cx, cy, rx, ry, lens)
				cv.ellipse_ring(cx, cy, rx, ry, th, frame)
				var wx: float = cx - outer * rx
				cv.polygon(PackedVector2Array([Vector2(wx + outer * 3.0, cy - ry - 0.5), Vector2(wx - outer * 2.5, cy - ry - 3.5), Vector2(wx + outer * 1.0, cy - 1.0)]), frame)
			"aviator":
				var poly2 := PackedVector2Array()
				for i in 16:
					var a := TAU * i / 16.0
					var r := Vector2(cos(a) * rx, sin(a) * ry)
					if r.y > 0.0:
						r.x *= 1.0 - 0.35 * (r.y / ry) * (0.5 + 0.5 * signf(r.x) * -outer)
					poly2.append(Vector2(cx, cy) + r)
				cv.polygon(poly2, lens)
				poly2.append(poly2[0])
				cv.stroke(poly2, th, frame)
				cv.stroke(PackedVector2Array([Vector2(cx - rx, cy - ry + 0.5), Vector2(cx + rx, cy - ry + 0.5)]), th, frame)
			"half":
				cv.ellipse(cx, cy + 1.0, rx, ry, lens)
				cv.stroke(PackedVector2Array([Vector2(cx - rx, cy - ry + 2.0), Vector2(cx - rx * 0.5, cy - ry + 0.5), Vector2(cx + rx * 0.5, cy - ry + 0.5), Vector2(cx + rx, cy - ry + 2.0)]), th, frame)
		# temple arm stubs
		cv.stroke(PackedVector2Array([Vector2(cx - outer * rx, cy - ry * 0.4), Vector2(cx - outer * (rx + 4.0), cy - ry * 0.5)]), th, frame)
	# bridge
	cv.stroke(PackedVector2Array([Vector2(32.0 - 16.0 + rx, 11.0), Vector2(32, 9.5), Vector2(32.0 + 16.0 - rx, 11.0)]), maxf(1.2, th * 0.8), frame)
	return cv.img

static func mustache(d: Dictionary) -> Image:
	var cv := PixelCanvas.new(40, 16)
	var pts := PackedVector2Array()
	for p in d.get("pts", []):
		pts.append(Vector2(p[0] * 40.0, p[1] * 16.0))
	if pts.size() > 0:
		cv.stroke(pts, d.get("th", [3.0]), Color.WHITE, float(d.get("jag", 0.4)))
	return cv.img

static func beard(d: Dictionary) -> Image:
	var cv := PixelCanvas.new(64, 48)
	var kind: String = d.get("kind", "none")
	var W := 64.0
	var H := 48.0
	var mouth_hole := func(x: int, y: int) -> bool:
		var dx := (x + 0.5 - 32.0) / 10.5
		var dy := (y + 0.5 - 17.5) / 4.5
		return dx * dx + dy * dy > 1.0
	match kind:
		"full":
			var top := float(d.get("top", 0.3)) * H
			var bottom := float(d.get("bottom", 0.98)) * H
			var poly := PackedVector2Array()
			for i in 17:
				var u := -1.0 + 2.0 * i / 16.0
				poly.append(Vector2(32.0 + u * 31.0, top - 6.0 * (1.0 - absf(u)) + 10.0 * u * u))
			for i in range(16, -1, -1):
				var u := -1.0 + 2.0 * i / 16.0
				poly.append(Vector2(32.0 + u * 31.0, lerpf(top + 12.0, bottom, 1.0 - u * u)))
			var mask := func(x: int, y: int) -> bool:
				var jag := PixelCanvas.hash_f(x, y) > 0.25 or y < bottom - 3.0
				return mouth_hole.call(x, y) and jag
			cv.polygon(poly, Color.WHITE, mask)
		"goatee":
			cv.ellipse(32, 31, 8, 11, Color.WHITE, mouth_hole)
			cv.stroke(PackedVector2Array([Vector2(22, 17), Vector2(24, 12), Vector2(32, 11), Vector2(40, 12), Vector2(42, 17)]), 3.0, Color.WHITE)
		"strap":
			var pts := PackedVector2Array()
			for i in 17:
				var u := -1.0 + 2.0 * i / 16.0
				pts.append(Vector2(32.0 + u * 30.0, 6.0 + 38.0 * (1.0 - u * u) * 0.9 + 4.0 * u * u))
			cv.stroke(pts, 4.0, Color.WHITE)
		"stubble":
			var area := PackedVector2Array()
			for i in 17:
				var u := -1.0 + 2.0 * i / 16.0
				area.append(Vector2(32.0 + u * 30.0, 12.0 + 6.0 * u * u))
			for i in range(16, -1, -1):
				var u := -1.0 + 2.0 * i / 16.0
				area.append(Vector2(32.0 + u * 30.0, lerpf(22.0, 46.0, 1.0 - u * u)))
			var dither := func(x: int, y: int) -> bool:
				return (x + y) % 2 == 0 and PixelCanvas.hash_f(x, y) > 0.3 and mouth_hole.call(x, y)
			cv.polygon(area, Color(1, 1, 1, 0.75), dither)
		"soul":
			cv.rect(30, 23, 4, 4, Color.WHITE)
			cv.rect(31, 27, 2, 1, Color.WHITE)
	return cv.img

## Cheek texture; cheeks are drawn mirrored on both sides.
static func cheeks(d: Dictionary) -> Image:
	var cv := PixelCanvas.new(24, 24)
	var kind: String = d.get("kind", "none")
	var blush := Color(0.95, 0.45, 0.45)
	if kind == "blush" or kind == "both":
		var amt := float(d.get("amount", 0.45))
		# ordered (Bayer) dither so the blush looks like an old handheld texture
		var bayer := [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5]
		for y in 24:
			for x in 24:
				var dd := Vector2((x + 0.5 - 12.0) / 11.0, (y + 0.5 - 12.0) / 8.0).length()
				var a := clampf(1.0 - dd, 0.0, 1.0)
				a = a * a * amt
				var th: float = (bayer[(y % 4) * 4 + (x % 4)] + 0.5) / 16.0
				if a > th * 0.5:
					cv.px(x, y, Color(blush, minf(0.55, 0.25 + a)))
	if kind == "freckles" or kind == "both":
		for p in [Vector2(7, 10), Vector2(11, 8), Vector2(15, 10), Vector2(9, 13), Vector2(13, 12), Vector2(17, 13), Vector2(12, 15)]:
			cv.rect(int(p.x), int(p.y), 1, 1, Color(0.55, 0.3, 0.18, 0.9))
	if kind == "lines":
		for i in 3:
			var x0 := 7.0 + i * 4.0
			cv.stroke(PackedVector2Array([Vector2(x0 + 2.0, 9.0), Vector2(x0, 14.0)]), 1.2, Color(0.9, 0.35, 0.35, 0.9))
	return cv.img
