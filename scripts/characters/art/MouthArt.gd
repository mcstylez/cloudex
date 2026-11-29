class_name MouthArt
extends RefCounted
## Mouths: thin ink lines for the classic look, plus open mouths with a dark
## interior, teeth and tongue. Line colour = selected lip colour.

const INSIDE := Color(0.42, 0.08, 0.08)
const TONGUE := Color(0.95, 0.45, 0.5)
const TONGUE_DARK := Color(0.78, 0.26, 0.34)

## Rounded tongue with a darker rim, a centre crease and a soft highlight.
static func _tongue(cv: PixelCanvas, cx: float, cy: float, rx: float, ry: float, mask := Callable()) -> void:
	cv.ellipse(cx, cy, rx, ry, TONGUE_DARK, mask)
	cv.ellipse(cx, cy - ry * 0.12, rx * 0.86, ry * 0.82, TONGUE, mask)
	cv.stroke(PackedVector2Array([Vector2(cx, cy - ry * 0.75), Vector2(cx, cy + ry * 0.35)]), maxf(0.5, rx * 0.12), TONGUE_DARK, 0.0, mask)
	cv.ellipse(cx - rx * 0.4, cy - ry * 0.25, rx * 0.2, ry * 0.16, Color(1, 0.8, 0.82, 0.8), mask)
const TEETH := Color(1, 1, 1)

static func draw(d: Dictionary, lip: Color, size := Vector2i(40, 24)) -> Image:
	var cv := PixelCanvas.new(size.x, size.y, Color(0, 0, 0, 0), 4)
	var W := float(size.x)
	var H := float(size.y)
	var cx := W * 0.5
	var cy := H * 0.42
	var hw := float(d.get("w", 0.4)) * W * 0.5
	var th := float(d.get("th", 1.6))
	var skew := float(d.get("skew", 0.0)) * H
	var t: String = d.get("type", "line")
	var line_col := lip
	match t:
		"line", "wave":
			var curve := float(d.get("curve", 0.1)) * H
			var pts := PackedVector2Array()
			for i in 11:
				var u := -1.0 + 2.0 * i / 10.0
				var y := cy + curve * (1.0 - u * u) - curve * 0.5 - skew * u
				if t == "wave":
					y += sin(u * PI * 2.0) * 1.2
				pts.append(Vector2(cx + u * hw, y))
			cv.stroke(pts, th, line_col)
			var ends := float(d.get("ends", 0.0)) * H
			if ends > 0.0:
				for sgn in [-1.0, 1.0]:
					var e := pts[0] if sgn < 0.0 else pts[pts.size() - 1]
					cv.stroke(PackedVector2Array([e + Vector2(sgn * 0.5, -ends * 0.5), e + Vector2(sgn * 1.5, ends * 0.6)]), th * 0.9, line_col)
			if int(d.get("tooth", 0)) == 1:
				var tp := PackedVector2Array([Vector2(cx - 2.5, cy + curve * 0.5), Vector2(cx + 2.5, cy + curve * 0.5), Vector2(cx + 2.5, cy + curve * 0.5 + 4.0), Vector2(cx - 2.5, cy + curve * 0.5 + 4.0)])
				cv.polygon(tp, TEETH)
				tp.append(tp[0])
				cv.stroke(tp, 1.0, line_col)
			if int(d.get("tongue_out", 0)) == 1:
				# tongue poking out under the lip: a U shape with an outline and crease
				var tx := cx + hw * 0.32
				var ty := cy + curve * 0.5 - 0.2
				var u_shape := PackedVector2Array()
				for i in 13:
					var a := PI * i / 12.0
					u_shape.append(Vector2(tx + cos(a) * 3.4, ty + sin(a) * 4.6))
				cv.polygon(u_shape, TONGUE)
				cv.ellipse(tx - 1.2, ty + 1.6, 0.8, 0.7, Color(1, 0.8, 0.82, 0.8))
				cv.stroke(PackedVector2Array([Vector2(tx, ty + 0.6), Vector2(tx, ty + 3.2)]), 0.6, TONGUE_DARK)
				var o := u_shape.duplicate()
				cv.stroke(o, 0.9, line_col.lerp(TONGUE_DARK, 0.5))
				cv.stroke(pts, th, line_col)
		"cat":
			var c := float(d.get("curve", 0.14)) * H
			var pts2 := PackedVector2Array()
			for i in 13:
				var u := -1.0 + 2.0 * i / 12.0
				var y := cy + c * absf(sin(u * PI)) * 0.9 - c * 0.3
				pts2.append(Vector2(cx + u * hw, y))
			cv.stroke(pts2, th, line_col)
		"oval":
			var rx := float(d.get("w", 0.2)) * W * 0.5
			var ry := float(d.get("h", 0.3)) * H * 0.5
			cv.ellipse(cx, cy + 1, rx + 1.2, ry + 1.2, line_col)
			cv.ellipse(cx, cy + 1, rx, ry, INSIDE)
		"lips":
			var rx2 := float(d.get("w", 0.3)) * W * 0.5
			var ry2 := float(d.get("h", 0.2)) * H * 0.5
			var smile := float(d.get("smile", 0.0)) * H
			var lipfill := lip if lip.get_luminance() > 0.2 else Color(0.78, 0.3, 0.3)
			cv.ellipse(cx, cy + 1, rx2, ry2, lipfill)
			var mid := PackedVector2Array()
			for i in 9:
				var u := -1.0 + 2.0 * i / 8.0
				mid.append(Vector2(cx + u * rx2 * 0.95, cy + 1 + smile * (1.0 - u * u) - smile * 0.5))
			cv.stroke(mid, 1.2, INSIDE)
			cv.ellipse_ring(cx, cy + 1, rx2, ry2, 1.0, lipfill.darkened(0.45))
		"zigzag":
			var z := PackedVector2Array()
			for i in 9:
				var u := -1.0 + 2.0 * i / 8.0
				z.append(Vector2(cx + u * hw, cy + (1.5 if i % 2 == 0 else -1.5)))
			cv.stroke(z, th, line_col)
		"ops":
			OpsPainter.paint(cv, d.get("ops", []), OpsPainter.palette(lip, lip, Color.WHITE))
		"troll":
			# huge toothy grin: corners pulled up, two rows of teeth, cheek creases
			var hw2 := float(d.get("w", 0.84)) * W * 0.5
			var upper := func(u: float) -> float: return cy + 1.0 - 6.0 * u * u
			var lower := func(u: float) -> float: return cy + 1.0 + 9.0 * (1.0 - u * u) - 6.0 * u * u
			var poly2 := PackedVector2Array()
			for i in 17:
				var u := -1.0 + 2.0 * i / 16.0
				poly2.append(Vector2(cx + u * hw2, upper.call(u)))
			for i in range(16, -1, -1):
				var u := -1.0 + 2.0 * i / 16.0
				poly2.append(Vector2(cx + u * hw2, lower.call(u)))
			cv.polygon(poly2, TEETH)
			var inside2 := func(p: Vector2) -> bool: return PixelCanvas._point_in_poly(p, poly2)
			var mid := PackedVector2Array()
			for i in 17:
				var u := -1.0 + 2.0 * i / 16.0
				mid.append(Vector2(cx + u * hw2, lerpf(upper.call(u), lower.call(u), 0.45)))
			cv.stroke(mid, 0.8, Color(0.25, 0.22, 0.22), 0.0, inside2)
			for k in range(-4, 5):
				var u := k / 5.0
				cv.stroke(PackedVector2Array([Vector2(cx + u * hw2, upper.call(u) - 1.0), Vector2(cx + u * hw2 * 1.04, lower.call(u) + 1.0)]), 0.6, Color(0.3, 0.27, 0.27), 0.0, inside2)
			var outline2 := poly2.duplicate()
			outline2.append(poly2[0])
			cv.stroke(outline2, 1.4, line_col)
			for sgn in [-1.0, 1.0]:
				var cxx: float = cx + sgn * hw2
				cv.stroke(PackedVector2Array([Vector2(cxx, cy - 5.0), Vector2(cxx + sgn * 1.4, cy - 7.5), Vector2(cxx + sgn * 1.2, cy - 10.0)]), 1.0, line_col)
				cv.stroke(PackedVector2Array([Vector2(cxx - sgn * 3.0, cy + 7.0), Vector2(cxx - sgn * 1.0, cy + 9.5)]), 0.8, line_col)
		"open":
			var up := float(d.get("upper", 0.0)) * H
			var lo := float(d.get("lower", 0.3)) * H
			var poly := PackedVector2Array()
			var n := 12
			for i in range(n + 1):
				var u := -1.0 + 2.0 * i / float(n)
				poly.append(Vector2(cx + u * hw, cy - up * (1.0 - u * u) - skew * u))
			for i in range(n, -1, -1):
				var u := -1.0 + 2.0 * i / float(n)
				poly.append(Vector2(cx + u * hw, cy + lo * (1.0 - u * u) - skew * u))
			cv.polygon(poly, INSIDE)
			var inside := func(p: Vector2) -> bool:
				return PixelCanvas._point_in_poly(p, poly)
			var teeth: String = d.get("teeth", "none")
			if teeth == "top" or teeth == "both":
				var ty := cy - up
				cv.fill_where(TEETH, func(p: Vector2) -> bool: return inside.call(p) and p.y < ty + 3.0)
			if teeth == "both":
				cv.fill_where(TEETH, func(p: Vector2) -> bool: return inside.call(p) and p.y > cy + lo * 0.25)
			if int(d.get("tongue", 0)) == 1:
				_tongue(cv, cx, cy + lo * 0.8, hw * 0.5, maxf(2.2, lo * 0.55), inside)
			# outline
			var outline := poly.duplicate()
			outline.append(poly[0])
			cv.stroke(outline, 1.3, line_col)
	return cv.img
