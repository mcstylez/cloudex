class_name RetroTheme
extends RefCounted
## The aged beige/brown handheld menu look, generated procedurally:
## bevelled beige buttons with dark-brown borders, brown patterned panels,
## gold accents and a pixel font.

const BROWN_DARK := Color("3f2412")
const BROWN := Color("7a4f2e")
const BROWN_PAT := Color("6a4227")
const BROWN_LIGHT := Color("94653d")
const BEIGE := Color("efe0b9")
const BEIGE_LIGHT := Color("fff7df")
const BEIGE_SHADE := Color("cdb685")
const BEIGE_INSET := Color("e2cf9f")
const BORDER := Color("4e2d14")
const TEXT := Color("3a2210")
const SELECT := Color("f8bf3c")
const SELECT_LIGHT := Color("ffe39a")
const SELECT_SHADE := Color("cf8a1c")
const GOLD := Color("e6b52c")
const GOLD_LIGHT := Color("fde68a")
const GOLD_DARK := Color("8c5a0c")
const SKY_TOP := Color("88c4ec")
const SKY_BOTTOM := Color("e6e6f7")

static var _theme: Theme
static var _cache := {}

## 12x12 nine-patch with a 1px border and a bevel; inverted = pressed look.
static func bevel_box(fill: Color, light: Color, shade: Color, border := BORDER, inverted := false, margin := 3) -> StyleBoxTexture:
	var k := "%s%s%s%s%s%d" % [fill.to_html(), light.to_html(), shade.to_html(), border.to_html(), inverted, margin]
	if _cache.has(k):
		return _cache[k]
	var cv := PixelCanvas.new(12, 12, fill)
	var tl := shade if inverted else light
	var br := light if inverted else shade
	for i in range(1, 11):
		cv.px(i, 1, tl)
		cv.px(1, i, tl)
		cv.px(i, 10, br)
		cv.px(10, i, br)
	if not inverted:
		for i in range(2, 10):
			cv.px(i, 9, br.lerp(fill, 0.5))
			cv.px(9, i, br.lerp(fill, 0.5))
	cv.rect_outline(0, 0, 12, 12, border)
	# rounded-ish corners: knock out the outer corner pixels
	for p in [Vector2i(0, 0), Vector2i(11, 0), Vector2i(0, 11), Vector2i(11, 11)]:
		cv.img.set_pixel(p.x, p.y, Color(0, 0, 0, 0))
	var sb := StyleBoxTexture.new()
	sb.texture = cv.texture()
	sb.texture_margin_left = 3
	sb.texture_margin_right = 3
	sb.texture_margin_top = 3
	sb.texture_margin_bottom = 3
	sb.content_margin_left = margin
	sb.content_margin_right = margin
	sb.content_margin_top = margin
	sb.content_margin_bottom = margin
	_cache[k] = sb
	return sb

static func button_normal() -> StyleBox:
	return bevel_box(BEIGE, BEIGE_LIGHT, BEIGE_SHADE)
static func button_hover() -> StyleBox:
	return bevel_box(BEIGE_LIGHT, Color.WHITE, BEIGE_SHADE)
static func button_pressed() -> StyleBox:
	return bevel_box(BEIGE_INSET, BEIGE_LIGHT, BEIGE_SHADE, BORDER, true)
static func button_selected() -> StyleBox:
	return bevel_box(SELECT, SELECT_LIGHT, SELECT_SHADE, Color("7a3a0c"), true)
static func gold_box() -> StyleBox:
	return bevel_box(GOLD, GOLD_LIGHT, GOLD_DARK, Color("5a3608"))
static func gold_box_pressed() -> StyleBox:
	return bevel_box(GOLD.darkened(0.1), GOLD_LIGHT, GOLD_DARK, Color("5a3608"), true)
static func inset_panel() -> StyleBox:
	return bevel_box(BEIGE_INSET, BEIGE_SHADE, BEIGE_LIGHT, BORDER, false, 4)
static func plaque() -> StyleBox:
	return bevel_box(BROWN_DARK, BROWN, Color("2a170a"), Color("23130a"), false, 2)

## Brown background with a small woven/diamond pattern (tiles seamlessly).
static func pattern_texture() -> ImageTexture:
	if _cache.has("pattern"):
		return _cache["pattern"]
	var cv := PixelCanvas.new(16, 16, BROWN)
	for y in 16:
		for x in 16:
			var d := absi(x - 8) + absi(y - 8)
			if d == 6 or d == 7:
				cv.px(x, y, BROWN_PAT)
			if (x + y) % 8 == 0 and (x - y) % 8 == 0:
				cv.px(x, y, BROWN_LIGHT)
			if PixelCanvas.hash_f(x, y) > 0.93:
				cv.px(x, y, BROWN_PAT.darkened(0.15))
	var t := cv.texture()
	_cache["pattern"] = t
	return t

static func sky_texture() -> GradientTexture2D:
	var g := Gradient.new()
	g.set_color(0, SKY_TOP)
	g.set_color(1, SKY_BOTTOM)
	g.add_point(0.55, SKY_TOP.lerp(SKY_BOTTOM, 0.55))
	var t := GradientTexture2D.new()
	t.gradient = g
	t.fill_from = Vector2(0, 0)
	t.fill_to = Vector2(0, 1)
	t.width = 8
	t.height = 64
	return t

static func get_theme() -> Theme:
	if _theme:
		return _theme
	var t := Theme.new()
	t.default_font = PixelFont.get_font()
	t.default_font_size = PixelFont.SIZE
	for cls in ["Button", "OptionButton"]:
		t.set_stylebox("normal", cls, button_normal())
		t.set_stylebox("hover", cls, button_hover())
		t.set_stylebox("pressed", cls, button_selected())
		t.set_stylebox("hover_pressed", cls, button_selected())
		t.set_stylebox("disabled", cls, bevel_box(BEIGE_SHADE, BEIGE, BEIGE_SHADE, BORDER.lightened(0.3)))
		t.set_stylebox("focus", cls, StyleBoxEmpty.new())
		t.set_color("font_color", cls, TEXT)
		t.set_color("font_hover_color", cls, TEXT)
		t.set_color("font_pressed_color", cls, TEXT)
		t.set_color("font_hover_pressed_color", cls, TEXT)
		t.set_color("font_focus_color", cls, TEXT)
		t.set_color("font_disabled_color", cls, TEXT.lightened(0.4))
		t.set_constant("h_separation", cls, 3)
	t.set_color("font_color", "Label", TEXT)
	t.set_stylebox("normal", "LineEdit", bevel_box(BEIGE_LIGHT, BEIGE_SHADE, Color.WHITE, BORDER, false, 4))
	t.set_stylebox("focus", "LineEdit", bevel_box(Color.WHITE, SELECT, SELECT, Color("7a3a0c"), false, 4))
	t.set_color("font_color", "LineEdit", TEXT)
	t.set_color("caret_color", "LineEdit", TEXT)
	t.set_color("font_placeholder_color", "LineEdit", TEXT.lightened(0.5))
	t.set_color("selection_color", "LineEdit", SELECT_LIGHT)
	t.set_stylebox("panel", "PanelContainer", inset_panel())
	t.set_stylebox("panel", "Panel", inset_panel())
	# scrollbar: brown track with a beige thumb
	var track := StyleBoxFlat.new()
	track.bg_color = BROWN_DARK.lerp(BEIGE_SHADE, 0.35)
	track.content_margin_left = 2
	track.content_margin_right = 2
	t.set_stylebox("scroll", "VScrollBar", track)
	t.set_stylebox("grabber", "VScrollBar", button_normal())
	t.set_stylebox("grabber_highlight", "VScrollBar", button_hover())
	t.set_stylebox("grabber_pressed", "VScrollBar", button_selected())
	t.set_constant("separation", "HBoxContainer", 2)
	t.set_constant("separation", "VBoxContainer", 3)
	t.set_constant("h_separation", "GridContainer", 2)
	t.set_constant("v_separation", "GridContainer", 2)
	t.set_stylebox("panel", "PopupPanel", bevel_box(BEIGE, BEIGE_LIGHT, BEIGE_SHADE, BORDER, false, 6))
	t.set_stylebox("tooltip", "TooltipPanel", bevel_box(BEIGE_LIGHT, Color.WHITE, BEIGE_SHADE, BORDER, false, 3))
	t.set_color("font_color", "TooltipLabel", TEXT)
	_theme = t
	return t
