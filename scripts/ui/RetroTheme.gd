class_name RetroTheme
extends RefCounted
## Frutiger Aero look, generated procedurally: glossy rounded buttons
## (highlight on top, shadow below), aqua blue selection, green actions,
## frosted-glass panels, sky + bubbles. (The class keeps its old name so every
## screen picks the style up without changes.)

const BROWN_DARK := Color("0b78c2")   # strong aqua blue (headers, plaques)
const BROWN := Color("2b9be0")
const BROWN_PAT := Color("bfe6fb")
const BROWN_LIGHT := Color("e6f6ff")
const BEIGE := Color("e6f5ff")        # white glass
const BEIGE_LIGHT := Color("ffffff")
const BEIGE_SHADE := Color("bfe3f7")
const BEIGE_INSET := Color("eef8ff")
const BORDER := Color("86c6ea")
const TEXT := Color("0f2a44")         # deep navy text
const SELECT := Color("1e9fee")       # aqua blue
const SELECT_LIGHT := Color("a4deff")
const SELECT_SHADE := Color("0a7fc6")
const GOLD := Color("36c45a")         # aqua green (main actions)
const GOLD_LIGHT := Color("b4f3c2")
const GOLD_DARK := Color("1e9440")
const SKY_TOP := Color("8fd5ff")
const SKY_BOTTOM := Color("f0fbff")
const ON_COLOR := Color.WHITE         # text on blue/green buttons

static var _theme: Theme
static var _cache := {}

## Glossy rounded nine-patch. light = top colour, fill = body, shade = bottom.
## inverted = pressed (no gloss, darker top). flat = frosted glass panel.
static func bevel_box(fill: Color, light: Color, shade: Color, border := BORDER, inverted := false, margin := 3, flat := false) -> StyleBoxTexture:
	var k := "%s%s%s%s%s%d%s" % [fill.to_html(), light.to_html(), shade.to_html(), border.to_html(), inverted, margin, flat]
	if _cache.has(k):
		return _cache[k]
	const N := 20
	const R := 5.0
	var cv := PixelCanvas.new(N, N, Color(0, 0, 0, 0), 4)
	var half := Vector2(N, N) * 0.5
	for Y in cv.H:
		for X in cv.W:
			var p := Vector2((X + 0.5) / cv.s, (Y + 0.5) / cv.s)
			var q := (p - half).abs() - (half - Vector2(R + 0.5, R + 0.5))
			var d := Vector2(maxf(q.x, 0.0), maxf(q.y, 0.0)).length() + minf(maxf(q.x, q.y), 0.0) - R
			if d > 0.5:
				continue
			var t := p.y / N
			var c: Color
			if flat:
				c = light.lerp(fill, smoothstep(0.0, 0.5, t))
			elif inverted:
				c = shade.lerp(fill, smoothstep(0.0, 0.7, t))
			else:
				c = light.lerp(fill, t * 1.6) if t < 0.5 else fill.lerp(shade, (t - 0.5) * 1.4)
				if t < 0.48:  # glossy highlight on the top half
					c = c.lerp(Color(1, 1, 1, c.a), 0.6 - t * 0.7)
				if t > 0.82:  # soft reflected light at the bottom
					c = c.lerp(light, (t - 0.82) * 1.8)
			if d > -0.9:
				c = border
			elif d > -1.7 and t < 0.5 and not inverted:
				c = c.lerp(Color(1, 1, 1, maxf(c.a, 0.9)), 0.7)
			cv.hpx(X, Y, Color(c.r, c.g, c.b, c.a * clampf(0.5 - d, 0.0, 1.0)))
	var img := cv.img
	img.resize(N, N, Image.INTERPOLATE_LANCZOS)
	var sb := StyleBoxTexture.new()
	sb.texture = ImageTexture.create_from_image(img)
	for side in [SIDE_LEFT, SIDE_RIGHT, SIDE_TOP, SIDE_BOTTOM]:
		sb.set_texture_margin(side, 6)
		sb.set_content_margin(side, margin + 1)
	sb.set_expand_margin_all(0)
	_cache[k] = sb
	return sb

static func button_normal() -> StyleBox:
	return bevel_box(BEIGE, BEIGE_LIGHT, BEIGE_SHADE)
static func button_hover() -> StyleBox:
	return bevel_box(BEIGE_LIGHT, Color.WHITE, BEIGE_SHADE)
static func button_pressed() -> StyleBox:
	return bevel_box(BEIGE_INSET, BEIGE_LIGHT, BEIGE_SHADE, BORDER, true)
static func button_selected() -> StyleBox:
	return bevel_box(SELECT, SELECT_LIGHT, SELECT_SHADE, Color("0a72b8"))
static func gold_box() -> StyleBox:
	return bevel_box(GOLD, GOLD_LIGHT, GOLD_DARK, Color("1c8a3c"))
static func gold_box_pressed() -> StyleBox:
	return bevel_box(GOLD.darkened(0.1), GOLD_LIGHT, GOLD_DARK, Color("1c8a3c"), true)
static func inset_panel() -> StyleBox:
	return bevel_box(Color(0.92, 0.97, 1.0, 0.72), Color(1, 1, 1, 0.88), Color(0.85, 0.94, 1.0, 0.7), Color(1, 1, 1, 0.95), false, 4, true)
static func plaque() -> StyleBox:
	return bevel_box(SELECT, SELECT_LIGHT, SELECT_SHADE, Color("0a72b8"), false, 2)

## Pale aqua panel background with faint bubbles (tiles seamlessly).
static func pattern_texture() -> ImageTexture:
	if _cache.has("pattern"):
		return _cache["pattern"]
	var cv := PixelCanvas.new(64, 64, Color("d8f1ff"), 2)
	for b in [[14.0, 18.0, 7.0], [46.0, 44.0, 10.0], [50.0, 10.0, 4.0], [20.0, 52.0, 5.0]]:
		cv.ellipse_ring(b[0], b[1], b[2], b[2], 0.9, Color(1, 1, 1, 0.75))
		cv.ellipse(b[0] - b[2] * 0.35, b[1] - b[2] * 0.4, b[2] * 0.22, b[2] * 0.16, Color(1, 1, 1, 0.8))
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
		t.set_color("font_pressed_color", cls, ON_COLOR)
		t.set_color("font_hover_pressed_color", cls, ON_COLOR)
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
	track.bg_color = Color(1, 1, 1, 0.45)
	track.set_corner_radius_all(4)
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
	t.set_stylebox("panel", "PopupPanel", bevel_box(Color(0.94, 0.98, 1.0, 0.96), Color.WHITE, Color(0.86, 0.95, 1.0), Color.WHITE, false, 8, true))
	t.set_stylebox("tooltip", "TooltipPanel", bevel_box(BEIGE_LIGHT, Color.WHITE, BEIGE_SHADE, BORDER, false, 3))
	t.set_color("font_color", "TooltipLabel", TEXT)
	_theme = t
	return t
