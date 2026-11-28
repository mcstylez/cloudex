class_name MouthArt
extends RefCounted
## Mouths: thin ink lines for the classic look, plus open mouths with a dark
## interior, teeth and tongue. Line colour = selected lip colour.

const INSIDE := Color(0.42, 0.08, 0.08)
const TONGUE := Color(0.92, 0.42, 0.42)
const TEETH := Color(1, 1, 1)

static func draw(d: Dictionary, lip: Color, size := Vector2i(40, 24)) -> Image:
	var cv := PixelCanvas.new(size.x, size.y)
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
				cv.rect(int(cx - 2), int(cy + curve * 0.5 + 1), 4, 3, TEETH)
				cv.rect_outline(int(cx - 3), int(cy + curve * 0.5 + 0), 6, 5, line_col)
			if int(d.get("tongue_out", 0)) == 1:
				cv.ellipse(cx + hw * 0.35, cy + curve * 0.5 + 3.2, 3.2, 3.4, TONGUE)
				cv.stroke(PackedVector2Array([Vector2(cx + hw * 0.35, cy + curve * 0.5 + 1.5), Vector2(cx + hw * 0.35, cy + curve * 0.5 + 4.5)]), 1.0, INSIDE)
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
			var inside := func(x: int, y: int) -> bool:
				return PixelCanvas._point_in_poly(Vector2(x + 0.5, y + 0.5), poly)
			var teeth: String = d.get("teeth", "none")
			if teeth == "top" or teeth == "both":
				var ty := cy - up
				for y in range(int(ty) - 1, int(ty + 3.5)):
					for x in range(int(cx - hw), int(cx + hw) + 1):
						if inside.call(x, y):
							cv.px(x, y, TEETH)
			if teeth == "both":
				for y in range(int(cy + lo * 0.15) - 2, int(cy + lo + 2)):
					for x in range(int(cx - hw), int(cx + hw) + 1):
						if inside.call(x, y) and y > cy + lo * 0.2 - 1:
							cv.px(x, y, TEETH)
			if int(d.get("tongue", 0)) == 1:
				cv.ellipse(cx, cy + lo * 0.85, hw * 0.55, maxf(2.0, lo * 0.5), TONGUE, inside)
			# outline
			var outline := poly.duplicate()
			outline.append(poly[0])
			cv.stroke(outline, 1.3, line_col)
	return cv.img
