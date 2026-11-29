class_name OpsPainter
extends RefCounted
## Interprets the small drawing programs stored in the JSON data (clothing
## tops/bottoms, face tattoos and markings). Same op set as the web build.
## Colours: "main", "trim", "skin", "white", "black", "dark", "light",
## "trimdark" or "#rrggbb".

static func _c(v, cols: Dictionary) -> Color:
	var s := str(v)
	if cols.has(s):
		return cols[s]
	return Color.html(s) if Color.html_is_valid(s) else Color.MAGENTA

static func palette(main: Color, trim: Color, skin: Color) -> Dictionary:
	return {"main": main, "trim": trim, "skin": skin, "white": Color("f6f6f2"), "black": Color("161616"),
		"dark": main.darkened(0.25), "light": main.lightened(0.22), "trimdark": trim.darkened(0.3)}

static func _pts(a: Array, mirror_w := -1.0) -> PackedVector2Array:
	var out := PackedVector2Array()
	for p in a:
		out.append(Vector2(mirror_w - p[0] if mirror_w > 0.0 else p[0], p[1]))
	return out

static func paint(cv: PixelCanvas, ops: Array, cols: Dictionary, mirror_w := -1.0) -> void:
	var mx := func(x: float) -> float: return mirror_w - x if mirror_w > 0.0 else x
	for op in ops:
		match str(op[0]):
			"fill":
				cv.fill_where(_c(op[1], cols), func(_p: Vector2) -> bool: return true)
			"rect":
				var x0: float = mx.call(op[1])
				var x1: float = mx.call(op[1] + op[3])
				cv.polygon(PackedVector2Array([Vector2(minf(x0, x1), op[2]), Vector2(maxf(x0, x1), op[2]), Vector2(maxf(x0, x1), op[2] + op[4]), Vector2(minf(x0, x1), op[2] + op[4])]), _c(op[5], cols))
			"poly":
				cv.polygon(_pts(op[1], mirror_w), _c(op[2], cols))
			"line":
				cv.stroke(_pts(op[1], mirror_w), float(op[2]), _c(op[3], cols))
			"circle":
				cv.ellipse(mx.call(op[1]), op[2], op[3], op[3], _c(op[4], cols))
			"ring":
				cv.ellipse_ring(mx.call(op[1]), op[2], op[3], op[3], op[4], _c(op[5], cols))
			"ellipse":
				var cx: float = mx.call(op[1])
				var cy: float = op[2]
				var rx: float = op[3]
				var ry: float = op[4]
				var rot := deg_to_rad(float(op[5])) * (-1.0 if mirror_w > 0.0 else 1.0)
				var th: float = op[6]
				cv.fill_where(_c(op[7], cols), func(p: Vector2) -> bool:
					if rx <= 0.0 or ry <= 0.0:
						return false
					var q := (p - Vector2(cx, cy)).rotated(-rot)
					var e := Vector2(q.x / rx, q.y / ry).length()
					return e <= 1.0 if th <= 0.0 else absf(e - 1.0) <= th / minf(rx, ry) * 0.5)
			"star":
				var pts := PackedVector2Array()
				var n := int(op[5])
				for i in n * 2:
					var a := -PI / 2 + PI * i / n
					var r: float = op[3] if i % 2 == 0 else op[4]
					pts.append(Vector2(mx.call(op[1]) + cos(a) * r, op[2] + sin(a) * r))
				cv.polygon(pts, _c(op[6], cols))
			"heart":
				var s: float = op[3]
				var c := _c(op[4], cols)
				var hx: float = mx.call(op[1])
				var hy: float = op[2]
				cv.ellipse(hx - s * 0.27, hy - s * 0.12, s * 0.3, s * 0.3, c)
				cv.ellipse(hx + s * 0.27, hy - s * 0.12, s * 0.3, s * 0.3, c)
				cv.polygon(PackedVector2Array([Vector2(hx - s * 0.56, hy - s * 0.02), Vector2(hx + s * 0.56, hy - s * 0.02), Vector2(hx, hy + s * 0.62)]), c)
			"mirror":
				paint(cv, op[1], cols)
				paint(cv, op[1], cols, float(cv.w))
			"hstripes":
				var y0: float = op[1]
				var y1: float = op[2]
				var per: float = op[3]
				var wd: float = op[4]
				cv.fill_where(_c(op[5], cols), func(p: Vector2) -> bool: return p.y >= y0 and p.y <= y1 and fmod(p.y - y0, per) < wd)
			"vstripes":
				var x0b: float = op[1]
				var x1b: float = op[2]
				var per2: float = op[3]
				var wd2: float = op[4]
				var ya: float = op[6] if op.size() > 6 else -1.0
				var yb: float = op[7] if op.size() > 7 else 999.0
				cv.fill_where(_c(op[5], cols), func(p: Vector2) -> bool: return p.x >= x0b and p.x <= x1b and p.y >= ya and p.y <= yb and fmod(p.x - x0b, per2) < wd2)
			"dots":
				var per3: float = op[1]
				var r3: float = op[2]
				var c3 := _c(op[3], cols)
				var y := per3 * 0.5
				var row := 0
				while y < cv.h:
					var x := per3 * (0.25 if row % 2 == 0 else 0.75)
					while x < cv.w:
						cv.ellipse(x, y, r3, r3, c3)
						x += per3
					y += per3
					row += 1
			"flowers":
				var cf := _c(op[1], cols)
				var cc := _c(op[2], cols)
				for i in 14:
					var fx := fmod(i * 7.3 + 2.0, float(cv.w))
					var fy := fmod(i * 4.7 + 1.5, float(cv.h))
					for k in 5:
						var a := TAU * k / 5.0
						cv.ellipse(fx + cos(a) * 0.8, fy + sin(a) * 0.8, 0.6, 0.6, cf)
					cv.ellipse(fx, fy, 0.4, 0.4, cc)
			"camo":
				var c1 := _c(op[1], cols)
				var c2 := _c(op[2], cols)
				for i in 22:
					var bx := fmod(i * 5.9 + 1.0, float(cv.w))
					var by := fmod(i * 3.7 + 0.5, float(cv.h))
					cv.ellipse(bx, by, 1.6 + fmod(i * 0.7, 1.2), 0.9 + fmod(i * 0.3, 0.6), c1 if i % 2 == 0 else c2)
			"knit":
				var ck := _c(op[1], cols)
				cv.fill_where(ck, func(p: Vector2) -> bool:
					var lx := fmod(p.x, 2.0)
					var ly := fmod(p.y, 1.4)
					return absf(lx - 1.0 - (ly - 0.7) * 0.6) < 0.18 or absf(lx - 1.0 + (ly - 0.7) * 0.6) < 0.18)
			"dashes":
				var x0d: float = op[1]
				var x1d: float = op[2]
				var yd: float = op[3]
				cv.fill_where(_c(op[4], cols), func(p: Vector2) -> bool: return absf(p.y - yd) < 0.15 and p.x >= x0d and p.x <= x1d and fmod(p.x, 1.0) < 0.55)
