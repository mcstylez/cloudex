class_name NoseArt
extends RefCounted
## Simple line-drawn noses (mask; tinted by shader with a darkened skin tone).

static func draw(d: Dictionary, size := Vector2i(24, 24)) -> Image:
	var cv := PixelCanvas.new(size.x, size.y, Color(0, 0, 0, 0), 4)
	for s in d.get("strokes", []):
		var pts := PackedVector2Array()
		for p in s["pts"]:
			pts.append(Vector2(p[0] * size.x, p[1] * size.y))
		cv.stroke(pts, float(s.get("th", 1.6)), Color.WHITE)
	for e in d.get("ellipses", []):
		cv.ellipse(e[0] * size.x, e[1] * size.y, maxf(0.6, e[2] * size.x), maxf(0.6, e[3] * size.y), Color.WHITE)
	return cv.img
