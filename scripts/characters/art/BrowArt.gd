class_name BrowArt
extends RefCounted
## Flat eyebrow shapes: a centre line with per-point thickness, drawn as a mask
## (white) so the shader can tint it with the chosen eyebrow colour.

static func draw(d: Dictionary, size := Vector2i(32, 16)) -> Image:
	var cv := PixelCanvas.new(size.x, size.y, Color(0, 0, 0, 0), 4)
	var pts := PackedVector2Array()
	for p in d.get("pts", []):
		pts.append(Vector2(p[0] * size.x, p[1] * size.y))
	cv.stroke(pts, d.get("th", [3.0]), Color.WHITE, float(d.get("jag", 0.0)))
	return cv.img
