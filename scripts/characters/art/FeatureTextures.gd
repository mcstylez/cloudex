class_name FeatureTextures
extends RefCounted
## Shared cache for generated feature textures and their menu thumbnails.
## Keyed by (category, id, colour) so a village of 30 characters re-uses textures.

static var _cache := {}

static func _key(cat: String, id: String, extra := "") -> String:
	return "%s|%s|%s" % [cat, id, extra]

static func get_image(cat: String, id: String, color := Color.WHITE, state := "open") -> Image:
	var k := _key(cat, id, color.to_html() + state)
	if _cache.has(k + "#img"):
		return _cache[k + "#img"]
	var d := FeatureDB.get_def(cat, id)
	var img: Image
	match cat:
		"eyes":
			img = EyeArt.draw(d, color, state)
		"eyebrows":
			img = BrowArt.draw(d)
		"noses":
			img = NoseArt.draw(d)
		"mouths":
			img = MouthArt.draw(d, color)
		"glasses":
			img = AccessoryArt.glasses(d, color)
		"mustaches":
			img = AccessoryArt.mustache(d)
		"beards":
			img = AccessoryArt.beard(d)
		"cheeks":
			img = AccessoryArt.cheeks(d)
		"tattoos", "markings", "wrinkles", "masks":
			var cv := PixelCanvas.new(64, 64, Color(0, 0, 0, 0), 3)
			OpsPainter.paint(cv, d.get("ops", []), OpsPainter.palette(color, color, Color.WHITE))
			img = cv.img
		_:
			img = Image.create(4, 4, false, Image.FORMAT_RGBA8)
	_cache[k + "#img"] = img
	return img

static func get_texture(cat: String, id: String, color := Color.WHITE, state := "open") -> ImageTexture:
	var k := _key(cat, id, color.to_html() + state)
	if _cache.has(k):
		return _cache[k]
	var img := get_image(cat, id, color, state).duplicate()
	img.generate_mipmaps()  # smooth, anti-aliased feature edges when sampled
	var t := ImageTexture.create_from_image(img)
	_cache[k] = t
	return t
