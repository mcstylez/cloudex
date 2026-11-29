class_name EyeArt
extends RefCounted
## Procedural eyes, drawn at 4x resolution for smooth edges: thick black
## outline, heavy upper lid, white sclera with a soft lid shadow, a shaded
## iris with a dark rim, black pupil and two highlights.

const INK := Color(0.07, 0.05, 0.05)
const WHITE := Color(1, 1, 1)
const SS := 4

static func _g(d: Dictionary, k: String, v: float) -> float:
	return float(d.get(k, v))

static func _curve(cx: float, cy: float, w: float, height: float, tilt: float, n: int, pu: float) -> PackedVector2Array:
	var pts := PackedVector2Array()
	for i in n:
		var u := -1.0 + 2.0 * i / float(n - 1)
		var p := Vector2(cx + u * w, cy - height * pow(maxf(0.0, 1.0 - u * u), pu))
		pts.append((p - Vector2(cx, cy)).rotated(tilt) + Vector2(cx, cy))
	return pts

static func _lashes(cv: PixelCanvas, d: Dictionary, cx: float, cy: float, w: float, tilt: float, top := 0.0) -> void:
	var lash := int(_g(d, "lash", 0))
	if lash <= 0:
		return
	var c := (Vector2(cx - w, cy) - Vector2(cx, cy)).rotated(tilt) + Vector2(cx, cy)
	var dir := Vector2(-1, -0.9).rotated(tilt).normalized()
	cv.stroke(PackedVector2Array([c, c + dir * 4.0]), PackedFloat32Array([1.6, 0.6]), INK)
	if lash >= 2:
		var p2 := (Vector2(cx - w * 0.6, cy - top * 0.85) - Vector2(cx, cy)).rotated(tilt) + Vector2(cx, cy)
		cv.stroke(PackedVector2Array([p2, p2 + Vector2(-1.5, -3).rotated(tilt)]), PackedFloat32Array([1.4, 0.5]), INK)

## state: "open" or "blink"
static func draw(d: Dictionary, iris_col: Color, state := "open") -> Image:
	var cv := PixelCanvas.new(32, 32, Color(0, 0, 0, 0), SS)
	var kind: String = d.get("kind", "open")
	var cx := 16.0
	var cy := 16.0
	var w := _g(d, "w", 12)
	var top := _g(d, "top", 8)
	var bot := _g(d, "bot", 6)
	var tilt := deg_to_rad(_g(d, "tilt", 0))
	var pu := _g(d, "pu", 0.6)
	var mii: bool = d.get("style", "") == "mii"  # classic Mii-style: thin, even outline
	var uth := _g(d, "uth", 1.9 if mii else 3.2)
	var lth := _g(d, "lth", 1.4 if mii else 1.9)

	if state == "blink" and kind in ["open", "dot"]:
		var pts := _curve(cx, cy + bot * 0.35, w * 0.95, -2.0, tilt, 13, 0.8)
		cv.stroke(pts, uth, INK)
		_lashes(cv, d, cx, cy + bot * 0.35, w * 0.95, tilt)
		return cv.img
	match kind:
		"dot":
			cv.ellipse(cx, cy, w, top, INK)
			cv.ellipse(cx - w * 0.35, cy - top * 0.45, w * 0.28, w * 0.28, WHITE)
			return cv.img
		"arc_up":
			cv.stroke(_curve(cx, cy + 3, w, top * 0.8, tilt, 15, 0.7), uth, INK)
			return cv.img
		"arc_down":
			cv.stroke(_curve(cx, cy - 2, w, -bot, tilt, 15, 0.7), uth, INK)
			return cv.img
		"line":
			cv.stroke(_curve(cx, cy, w, 0.6, tilt, 7, 0.7), uth, INK)
			return cv.img
		"closed":
			cv.stroke(_curve(cx, cy + 1, w, -2.5, tilt, 13, 0.8), uth, INK)
			_lashes(cv, d, cx, cy + 1, w, tilt)
			return cv.img

	var lid := _g(d, "lid", 0.0)
	var lid_flat := _g(d, "lid_flat", 0.5)
	var lid_slant := _g(d, "lid_slant", 0.0)
	var ir := _g(d, "iris", 7.0)
	var pr := _g(d, "pupil", 2.5)
	var icx := cx + _g(d, "iris_x", 0.0)
	var icy := cy + _g(d, "iris_y", 1.0)
	var rot := func(p: Vector2) -> Vector2:
		return (p - Vector2(cx, cy)).rotated(tilt) + Vector2(cx, cy)
	var inv := func(p: Vector2) -> Vector2:
		return (p - Vector2(cx, cy)).rotated(-tilt) + Vector2(cx, cy)
	var upper := func(u: float) -> float:
		return cy - top * pow(maxf(0.0, 1.0 - u * u), pu)
	var lower := func(u: float) -> float:
		return cy + bot * pow(maxf(0.0, 1.0 - u * u), pu + 0.1)
	var lidline := func(u: float) -> float:
		var yu: float = upper.call(u)
		var yl: float = lower.call(u)
		var follow := yu + (yl - yu) * lid
		var flat := (cy - top) + (top + bot) * lid
		return lerpf(follow, flat, lid_flat if lid > 0.0 else 0.0) + lid_slant * u * 0.5 * (1.0 if lid > 0.0 else 0.0)
	var inside := func(p0: Vector2) -> bool:
		var p: Vector2 = inv.call(p0)
		var u := (p.x - cx) / w
		if absf(u) >= 1.0:
			return false
		return p.y > upper.call(u) and p.y < lower.call(u)
	var below_lid := func(p0: Vector2) -> bool:
		var p: Vector2 = inv.call(p0)
		return p.y > lidline.call((p.x - cx) / w)
	var vis := func(p: Vector2) -> bool:
		return inside.call(p) and below_lid.call(p)
	var box := Rect2(cx - w - 3, cy - top - 4, w * 2 + 6, top + bot + 8)

	# sclera + soft shadow under the lid (not on the cleaner Mii-style eyes)
	cv.fill_where(WHITE, inside, box)
	cv.fill_where(Color(0.78, 0.8, 0.88, 0.0 if mii else 0.7), func(p: Vector2) -> bool:
		if not vis.call(p):
			return false
		var q: Vector2 = inv.call(p)
		var ref: float = lidline.call((q.x - cx) / w) if lid > 0.0 else upper.call((q.x - cx) / w)
		return q.y < ref + 1.6, box)
	# iris: dark rim, vertical gradient, pupil, highlights
	var ic: Vector2 = rot.call(Vector2(icx, icy))
	cv.ellipse(ic.x, ic.y, ir, ir, iris_col.darkened(0.55), vis)
	var bands := 1 if mii else 6
	if mii:
		cv.ellipse(ic.x, ic.y, ir - 0.6, ir - 0.6, iris_col, vis)
	for i in (0 if mii else bands):
		var t := float(i) / (bands - 1)
		var col := iris_col.darkened(0.3).lerp(iris_col.lightened(0.25), t)
		cv.ellipse(ic.x, ic.y, ir - 0.8, ir - 0.8, col, func(p: Vector2) -> bool:
			return vis.call(p) and p.y >= ic.y - ir + (2.0 * ir) * t * 0.85)
	cv.ellipse(ic.x, ic.y, pr, pr, INK, vis)
	var lid_y: float = lidline.call((ic.x - cx) / w) if lid > 0.0 else upper.call((ic.x - cx) / w)
	var hy := maxf(lid_y + 1.8, ic.y - ir * 0.5)
	var hl := int(_g(d, "hl", 1))
	cv.ellipse(ic.x - ir * 0.38, hy, 1.9 if mii else 1.4, 1.7 if mii else 1.2, WHITE, vis)
	if hl >= 1:
		cv.ellipse(ic.x + ir * 0.42, ic.y + ir * 0.38, 0.75, 0.75, Color(1, 1, 1, 0.9), vis)
	if hl >= 3:
		cv.ellipse(ic.x - ir * 0.05, hy + 1.2, 0.6, 0.6, WHITE, vis)
	# heavy upper lid
	if lid > 0.0:
		cv.fill_where(INK, func(p: Vector2) -> bool: return inside.call(p) and not below_lid.call(p), box)
	# outlines (tapered towards the corners)
	var up_pts := PackedVector2Array()
	var lo_pts := PackedVector2Array()
	var uths := PackedFloat32Array()
	var lths := PackedFloat32Array()
	for i in 17:
		var u := -1.0 + 2.0 * i / 16.0
		up_pts.append(rot.call(Vector2(cx + u * w, upper.call(u))))
		lo_pts.append(rot.call(Vector2(cx + u * w, lower.call(u))))
		uths.append(lerpf(uth * (0.85 if mii else 0.6), uth, pow(1.0 - absf(u), 0.5)))
		lths.append(lerpf(lth * (0.8 if mii else 0.5), lth, pow(1.0 - absf(u), 0.6)))
	cv.stroke(up_pts, uths, INK)
	if int(_g(d, "lower", 1)) == 1:
		cv.stroke(lo_pts, lths, INK)
	cv.stroke(PackedVector2Array([up_pts[0], rot.call(Vector2(cx - w - 1.8, cy - 0.6))]), PackedFloat32Array([uth * 0.7, 0.6]), INK)
	_lashes(cv, d, cx, cy, w, tilt, top)
	if int(_g(d, "bags", 0)) == 1:
		var bag := PackedVector2Array()
		for i in 9:
			var u := -0.7 + 1.4 * i / 8.0
			bag.append(rot.call(Vector2(cx + u * w, lower.call(u) + 2.5)))
		cv.stroke(bag, 0.9, Color(0.35, 0.22, 0.2, 0.7))
	return cv.img
