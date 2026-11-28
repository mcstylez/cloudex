class_name EyeArt
extends RefCounted
## Procedural pixel-art eyes. Heavy black upper lid, white sclera, big iris,
## black pupil and a tiny square highlight -- drawn without anti-aliasing.

const INK := Color(0.07, 0.05, 0.05)
const WHITE := Color(1, 1, 1)

static func _g(d: Dictionary, k: String, v: float) -> float:
	return float(d.get(k, v))

## state: "open" or "blink"
static func draw(d: Dictionary, iris_col: Color, state := "open") -> Image:
	var cv := PixelCanvas.new(32, 32)
	var kind: String = d.get("kind", "open")
	var cx := 16.0
	var cy := 16.0
	var w := _g(d, "w", 12)
	var top := _g(d, "top", 8)
	var bot := _g(d, "bot", 6)
	var tilt := deg_to_rad(_g(d, "tilt", 0))
	var pu := _g(d, "pu", 0.6)
	var uth := _g(d, "uth", 3.2)
	var lth := _g(d, "lth", 1.9)

	if state == "blink" and kind in ["open", "dot"]:
		# closed lid: a thick line following a gentle downward arc
		var pts := _curve(cx, cy + bot * 0.35, w * 0.95, -2.0, tilt, 9, 0.8)
		cv.stroke(pts, uth, INK)
		_lashes(cv, d, cx, cy + bot * 0.35, w * 0.95, tilt)
		return cv.img

	match kind:
		"dot":
			cv.ellipse(cx, cy, w, top, INK)
			cv.rect(int(cx - w * 0.45), int(cy - top * 0.55), 1, 1, WHITE)
			return cv.img
		"arc_up":
			cv.stroke(_curve(cx, cy + 3, w, top * 0.8, tilt, 11, 0.7), uth, INK)
			return cv.img
		"arc_down":
			cv.stroke(_curve(cx, cy - 2, w, -bot, tilt, 11, 0.7), uth, INK)
			return cv.img
		"line":
			cv.stroke(_curve(cx, cy, w, 0.6, tilt, 5, 0.7), uth, INK)
			return cv.img
		"closed":
			cv.stroke(_curve(cx, cy + 1, w, -2.5, tilt, 9, 0.8), uth, INK)
			_lashes(cv, d, cx, cy + 1, w, tilt)
			return cv.img

	# --- open eye ---
	var lid := _g(d, "lid", 0.0)
	var lid_flat := _g(d, "lid_flat", 0.5)
	var lid_slant := _g(d, "lid_slant", 0.0)
	var ir := _g(d, "iris", 7.0)
	var pr := _g(d, "pupil", 2.5)
	var icx := cx + _g(d, "iris_x", 0.0)
	var icy := cy + _g(d, "iris_y", 1.0)
	var rot := func(p: Vector2) -> Vector2:
		# positive tilt raises the outer (left) corner
		return (p - Vector2(cx, cy)).rotated(tilt) + Vector2(cx, cy)
	var inv := func(x: int, y: int) -> Vector2:
		return (Vector2(x + 0.5, y + 0.5) - Vector2(cx, cy)).rotated(-tilt) + Vector2(cx, cy)
	var upper := func(u: float) -> float:
		return cy - top * pow(maxf(0.0, 1.0 - u * u), pu)
	var lower := func(u: float) -> float:
		return cy + bot * pow(maxf(0.0, 1.0 - u * u), pu + 0.1)
	var lidline := func(u: float) -> float:
		var yu: float = upper.call(u)
		var yl: float = lower.call(u)
		var follow := yu + (yl - yu) * lid
		var flat := (cy - top) + (top + bot) * lid
		# slant: positive lowers the inner (right) side -> angry
		return lerpf(follow, flat, lid_flat if lid > 0.0 else 0.0) + lid_slant * u * 0.5 * (1.0 if lid > 0.0 else 0.0)
	var inside := func(x: int, y: int) -> bool:
		var p: Vector2 = inv.call(x, y)
		var u := (p.x - cx) / w
		if absf(u) >= 1.0:
			return false
		return p.y > upper.call(u) and p.y < lower.call(u)
	var below_lid := func(x: int, y: int) -> bool:
		var p: Vector2 = inv.call(x, y)
		var u := (p.x - cx) / w
		return p.y > lidline.call(u)

	# sclera
	for y in 32:
		for x in 32:
			if inside.call(x, y):
				cv.px(x, y, WHITE)
	# iris (with slightly darker top band for depth), pupil, highlight
	var iris_dark := iris_col.darkened(0.35)
	var vis := func(x: int, y: int) -> bool:
		return inside.call(x, y) and below_lid.call(x, y)
	var ic: Vector2 = rot.call(Vector2(icx, icy))
	cv.ellipse(ic.x, ic.y, ir, ir, iris_col, vis)
	for y in 32:
		for x in 32:
			if vis.call(x, y) and Vector2(x + 0.5, y + 0.5).distance_to(ic) <= ir and (y + 0.5) < ic.y - ir * 0.35:
				cv.px(x, y, iris_dark)
	cv.ellipse(ic.x, ic.y, pr, pr, INK, vis)
	# highlight(s): placed just under the lid line, top-left of the pupil
	var hl := int(_g(d, "hl", 1))
	var lid_y: float = lidline.call((ic.x - cx) / w) if lid > 0.0 else upper.call((ic.x - cx) / w)
	var hy := maxf(lid_y + 1.6, ic.y - ir * 0.55)
	var hpos := [Vector2(ic.x - ir * 0.42, hy), Vector2(ic.x + ir * 0.38, ic.y + ir * 0.35), Vector2(ic.x - ir * 0.1, hy + 1.0)]
	for i in min(hl, 3):
		var hp: Vector2 = hpos[i]
		var sz := 2 if i == 0 else 1
		for yy in sz:
			for xx in sz:
				if vis.call(int(hp.x) + xx, int(hp.y) + yy):
					cv.px(int(hp.x) + xx, int(hp.y) + yy, WHITE)
	# heavy upper eyelid (filled band from outline down to lid line)
	if lid > 0.0:
		for y in 32:
			for x in 32:
				if inside.call(x, y) and not below_lid.call(x, y):
					cv.px(x, y, INK)
	# outlines
	var up_pts := PackedVector2Array()
	var lo_pts := PackedVector2Array()
	for i in 13:
		var u := -1.0 + 2.0 * i / 12.0
		up_pts.append(rot.call(Vector2(cx + u * w, upper.call(u))))
		lo_pts.append(rot.call(Vector2(cx + u * w, lower.call(u))))
	var uths := PackedFloat32Array()
	for i in 13:
		var u := -1.0 + 2.0 * i / 12.0
		uths.append(lerpf(uth * 0.75, uth, 1.0 - absf(u)))
	cv.stroke(up_pts, uths, INK)
	if int(_g(d, "lower", 1)) == 1:
		cv.stroke(lo_pts, lth, INK)
	# corner tick on the outer side (lid crease feel)
	cv.stroke(PackedVector2Array([up_pts[0], rot.call(Vector2(cx - w - 1.5, cy - 0.5))]), uth * 0.8, INK)
	_lashes(cv, d, cx, cy, w, tilt, top, pu)
	if int(_g(d, "bags", 0)) == 1:
		var bag := PackedVector2Array()
		for i in 7:
			var u := -0.7 + 1.4 * i / 6.0
			bag.append(rot.call(Vector2(cx + u * w, lower.call(u) + 2.5)))
		cv.stroke(bag, 1.0, Color(0.35, 0.22, 0.2, 0.8))
	return cv.img

static func _curve(cx: float, cy: float, w: float, height: float, tilt: float, n: int, pu: float) -> PackedVector2Array:
	var pts := PackedVector2Array()
	for i in n:
		var u := -1.0 + 2.0 * i / float(n - 1)
		var p := Vector2(cx + u * w, cy - height * pow(maxf(0.0, 1.0 - u * u), pu))
		pts.append((p - Vector2(cx, cy)).rotated(tilt) + Vector2(cx, cy))
	return pts

static func _lashes(cv: PixelCanvas, d: Dictionary, cx: float, cy: float, w: float, tilt: float, top := 0.0, pu := 0.6) -> void:
	var lash := int(_g(d, "lash", 0))
	if lash <= 0:
		return
	var corner := Vector2(cx - w, cy - top * pow(0.0, pu))
	var c := (corner - Vector2(cx, cy)).rotated(tilt) + Vector2(cx, cy)
	var dir := Vector2(-1, -0.9).rotated(tilt).normalized()
	cv.stroke(PackedVector2Array([c, c + dir * 4.0]), 1.4, INK)
	if lash >= 2:
		var p2 := (Vector2(cx - w * 0.6, cy - top * 0.85) - Vector2(cx, cy)).rotated(tilt) + Vector2(cx, cy)
		cv.stroke(PackedVector2Array([p2, p2 + Vector2(-1.5, -3).rotated(tilt)]), 1.3, INK)
