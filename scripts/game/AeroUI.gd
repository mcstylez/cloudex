class_name AeroUI
extends RefCounted
## Small helpers for building Frutiger Aero UI in code (buttons, plaques,
## character tiles). Styles come from RetroTheme.

## kind: "white" (default), "green" (main action), "blue" (selected/info), "red" (delete)
static func button(text: String, kind := "white", on_press := Callable()) -> Button:
	var b := Button.new()
	b.text = text
	b.focus_mode = Control.FOCUS_NONE
	var n: StyleBox
	var p: StyleBox
	match kind:
		"green":
			n = RetroTheme.gold_box()
			p = RetroTheme.gold_box_pressed()
		"blue":
			n = RetroTheme.button_selected()
			p = RetroTheme.button_selected()
		"red":
			n = RetroTheme.bevel_box(Color("e2453c"), Color("ffb0a8"), Color("b02a24"), Color("8a1e1a"))
			p = RetroTheme.bevel_box(Color("c83a32"), Color("ffb0a8"), Color("b02a24"), Color("8a1e1a"), true)
		_:
			n = RetroTheme.button_normal()
			p = RetroTheme.button_pressed()
	b.add_theme_stylebox_override("normal", n)
	b.add_theme_stylebox_override("hover", n)
	b.add_theme_stylebox_override("pressed", p)
	b.add_theme_stylebox_override("hover_pressed", p)
	if kind != "white":
		for k in ["font_color", "font_hover_color", "font_pressed_color", "font_hover_pressed_color"]:
			b.add_theme_color_override(k, RetroTheme.ON_COLOR)
	if on_press.is_valid():
		b.pressed.connect(on_press)
	return b

static func plaque(text: String) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_stylebox_override("normal", RetroTheme.plaque())
	l.add_theme_color_override("font_color", RetroTheme.ON_COLOR)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	return l

static func glass_panel(margin := 8) -> PanelContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", RetroTheme.bevel_box(Color(0.94, 0.98, 1.0, 0.96), Color.WHITE, Color(0.86, 0.95, 1.0), Color.WHITE, false, margin, true))
	return p

static func thumb(tex: Texture2D, size := 32.0) -> TextureRect:
	var t := TextureRect.new()
	t.texture = tex
	t.custom_minimum_size = Vector2(size, size)
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	return t

static func search_box(placeholder := "Search by name or trait...") -> LineEdit:
	var s := LineEdit.new()
	s.placeholder_text = placeholder
	s.clear_button_enabled = true
	return s
