class_name IntroCinematic
extends Control
## Slideshow cinematic: full-screen 3D renders with a slow push-in, a caption
## that types itself out (with a blinking cursor), fades between slides,
## Enter to continue (or the on-screen ENTER key) and a SKIP button.
## When it ends it opens NEXT_SCENE.

const DATA := "res://data/cinematics/intro.json"
const NEXT_SCENE := "res://scenes/game/CharacterSelect.tscn"  # choose your character next
const CHARS_PER_SEC := 38.0
const SLIDE_ZOOM := 1.08

var slides: Array = []
var index := -1
var _shown := 0.0
var _busy := false
var img_a := TextureRect.new()
var caption := Label.new()
var enter_btn := Button.new()
var _full := ""
var box := PanelContainer.new()
var _zoom_tween: Tween

func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	if not (get_parent() is Control):  # e.g. added under a plain Node: fill the window ourselves
		_fit()
		get_viewport().size_changed.connect(_fit)
	theme = RetroTheme.get_theme()
	var j: Variant = JSON.parse_string(FileAccess.get_file_as_string(DATA))
	slides = j.get("slides", []) if j is Dictionary else []
	var bg := ColorRect.new()
	bg.color = Color.BLACK
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(bg)
	img_a.set_anchors_preset(Control.PRESET_FULL_RECT)
	img_a.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	img_a.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	img_a.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	img_a.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(img_a)
	# caption: frosted glass box along the bottom
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.55, 0.8, 0.95, 0.42)
	sb.border_color = Color(1, 1, 1, 0.8)
	sb.set_border_width_all(1)
	sb.set_corner_radius_all(12)
	sb.shadow_color = Color(0, 0.15, 0.3, 0.35)
	sb.shadow_size = 8
	sb.content_margin_left = 14
	sb.content_margin_right = 14
	sb.content_margin_top = 8
	sb.content_margin_bottom = 8
	box.add_theme_stylebox_override("panel", sb)
	box.anchor_left = 0.06
	box.anchor_right = 0.94
	box.anchor_top = 1.0
	box.anchor_bottom = 1.0
	box.offset_top = -78
	box.offset_bottom = -12
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(box)
	var hb := HBoxContainer.new()
	hb.add_theme_constant_override("separation", 10)
	box.add_child(hb)
	caption.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	caption.add_theme_color_override("font_color", Color.WHITE)
	caption.add_theme_color_override("font_shadow_color", Color(0, 0.12, 0.25, 0.8))
	caption.add_theme_constant_override("shadow_offset_y", 1)
	caption.add_theme_font_size_override("font_size", 14)
	caption.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	caption.size_flags_vertical = Control.SIZE_EXPAND_FILL
	hb.add_child(caption)
	# on-screen Enter key (touch screens have no keyboard)
	enter_btn.text = "ENTER  \u23CE"
	enter_btn.size_flags_vertical = Control.SIZE_SHRINK_END
	enter_btn.custom_minimum_size = Vector2(70, 24)
	enter_btn.pressed.connect(_advance)
	enter_btn.modulate.a = 0.0
	hb.add_child(enter_btn)
	var skip := Button.new()
	skip.text = "SKIP  >>"
	skip.anchor_left = 1.0
	skip.anchor_right = 1.0
	skip.offset_left = -76
	skip.offset_right = -10
	skip.offset_top = 10
	skip.offset_bottom = 32
	skip.pressed.connect(_finish)
	add_child(skip)
	_next()

func _fit() -> void:
	position = Vector2.ZERO
	size = get_viewport_rect().size

## Images are read straight from the jpg files (no import step needed).
static func load_image(path: String) -> Texture2D:
	var bytes := FileAccess.get_file_as_bytes(path)
	var img := Image.new()
	if bytes.is_empty() or img.load_jpg_from_buffer(bytes) != OK:
		return null
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)

func _next() -> void:
	if _busy:
		return
	index += 1
	if index >= slides.size():
		_finish()
		return
	_busy = true
	var t := create_tween()
	if index > 0:
		t.tween_property(self, "modulate", Color.BLACK, 0.35)
	t.tween_callback(_show_slide)
	t.tween_property(self, "modulate", Color.WHITE, 0.45)
	t.tween_callback(func(): _busy = false)

func _show_slide() -> void:
	var s: Dictionary = slides[index]
	img_a.texture = load_image(s.get("image", ""))
	img_a.pivot_offset = size * 0.5
	img_a.scale = Vector2.ONE
	if _zoom_tween:
		_zoom_tween.kill()
	_zoom_tween = create_tween()
	_zoom_tween.tween_property(img_a, "scale", Vector2.ONE * SLIDE_ZOOM, 9.0).set_trans(Tween.TRANS_SINE)
	_full = s.get("text", "")
	caption.text = ""
	_shown = 0.0
	enter_btn.modulate.a = 0.0
	enter_btn.disabled = true

func _process(delta: float) -> void:
	if index < 0 or index >= slides.size() or _full.is_empty():
		return
	if _typing():
		_shown += delta * CHARS_PER_SEC
		var n := mini(int(_shown), _full.length())
		var caret := "\u258C" if (Time.get_ticks_msec() / 280) % 2 == 0 else " "
		caption.text = _full.substr(0, n) + caret
		if n >= _full.length():
			_done_typing()
	else:
		enter_btn.position.y = sin(Time.get_ticks_msec() / 180.0) * 1.5

func _typing() -> bool:
	return _shown < _full.length() + 0.5 and enter_btn.disabled

func _done_typing() -> void:
	_shown = _full.length() + 1.0
	caption.text = _full
	enter_btn.disabled = false
	enter_btn.modulate.a = 1.0

## Enter (or keypad Enter) continues; the first press finishes the typing.
func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo and (e.keycode == KEY_ENTER or e.keycode == KEY_KP_ENTER):
		get_viewport().set_input_as_handled()
		_advance()

func _advance() -> void:
	if _typing():
		_done_typing()
	else:
		_next()

func _finish() -> void:
	set_process(false)
	get_tree().change_scene_to_file(NEXT_SCENE)
