class_name ClothingArt
extends RefCounted
## Tiny pixel-art clothing textures (nearest filtered) so the shirt and
## trousers read as chunky pixels like the face. u = around the body
## (front centre at x = W/2), v = top to bottom.

static var _cache := {}

static func shirt(col: Color, skin: Color) -> ImageTexture:
	var k := "s" + col.to_html() + skin.to_html()
	if _cache.has(k):
		return _cache[k]
	var W := 32
	var H := 16
	var cv := PixelCanvas.new(W, H, col)
	var shade := col.darkened(0.12)
	var deep := col.darkened(0.22)
	var light := col.lightened(0.18)
	for y in H:
		for x in W:
			var side := absf(float(x) - 8.0) < 1.5 or absf(float(x) - 24.0) < 1.5  # body sides
			if side and (x + y) % 2 == 0 and y > 3:
				cv.px(x, y, shade)
			if PixelCanvas.hash_f(x * 3, y * 5) > 0.95 and y > 4:
				cv.px(x, y, shade)       # a few cloth folds
			if PixelCanvas.hash_f(x * 7, y * 11) > 0.97:
				cv.px(x, y, light)
	# hem
	for x in W:
		cv.px(x, H - 1, deep)
		cv.px(x, H - 2, shade if x % 2 == 0 else deep)
	# V-neck collar on the front (skin showing through)
	for y in 5:
		var half := 3 - int(y * 0.75)
		for x in range(16 - half, 16 + half + 1):
			cv.px(x, y, skin)
		cv.px(16 - half - 1, y, deep)
		cv.px(16 + half + 1, y, deep)
	# shoulder seam pixels
	for x in range(0, W, 3):
		cv.px(x, 1, shade)
	var t := cv.texture()
	_cache[k] = t
	return t

static func trousers(col: Color) -> ImageTexture:
	var k := "t" + col.to_html()
	if _cache.has(k):
		return _cache[k]
	var W := 32
	var H := 8
	var cv := PixelCanvas.new(W, H, col)
	var shade := col.darkened(0.2)
	var light := col.lightened(0.15)
	for y in H:
		for x in W:
			if (absf(float(x) - 8.0) < 2.0 or absf(float(x) - 24.0) < 2.0) and (x + y) % 2 == 0:
				cv.px(x, y, shade)
			if PixelCanvas.hash_f(x * 5 + 1, y * 9) > 0.92:
				cv.px(x, y, light)
	# front crease and waistband
	for y in range(2, H):
		cv.px(16, y, shade)
	for x in W:
		cv.px(x, 0, shade)
	var t := cv.texture()
	_cache[k] = t
	return t
