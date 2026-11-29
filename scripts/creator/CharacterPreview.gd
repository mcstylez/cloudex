class_name CharacterPreview
extends Control
## Left half of the creator: soft blue gradient, live 3D character on a
## turntable (drag to rotate), auto face-front when editing, gold BACK button.

signal back_pressed

@onready var sky: TextureRect = $Sky
@onready var container: TextureRect = $View
@onready var viewport: SubViewport = $SubViewport
@onready var camera: Camera3D = $SubViewport/Camera3D
@onready var turntable: Node3D = $SubViewport/Turntable
@onready var back_button: Button = $BackButton
@onready var name_plaque: Label = $NamePlaque

var character: MiiCharacter
var _yaw := 0.0
var _yaw_target := 0.0
var _dragging := false
var _drag_moved := 0.0
var _focus := "face"
var _cam_y := 1.6
var _cam_size := 3.4

const FOCUS := {
	"face": {"size": 3.7, "offset": 0.0},      # full body, nudged up a little
	"body": {"size": 4.1, "offset": -0.0},     # whole character
}

func _ready() -> void:
	sky.texture = RetroTheme.sky_texture()
	back_button.add_theme_stylebox_override("normal", RetroTheme.gold_box())
	back_button.add_theme_stylebox_override("hover", RetroTheme.gold_box())
	back_button.add_theme_stylebox_override("pressed", RetroTheme.gold_box_pressed())
	back_button.add_theme_stylebox_override("hover_pressed", RetroTheme.gold_box_pressed())
	for k in ["font_color", "font_hover_color", "font_pressed_color", "font_hover_pressed_color"]:
		back_button.add_theme_color_override(k, RetroTheme.ON_COLOR)
	back_button.pressed.connect(func(): back_pressed.emit())
	name_plaque.add_theme_stylebox_override("normal", RetroTheme.plaque())
	name_plaque.add_theme_color_override("font_color", RetroTheme.BEIGE_LIGHT)
	container.gui_input.connect(_on_input)
	container.texture = viewport.get_texture()
	container.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	character = CharacterBuilder.build(CharacterData.new())
	turntable.add_child(character)
	_snap_camera()

func set_data(d: CharacterData) -> void:
	character.apply_data(d)
	name_plaque.text = d.character_name if d.character_name != "" else "NO NAME"

func set_focus(mode: String) -> void:
	_focus = mode

## Gently turn the character back to face the camera (used on face edits).
func face_front() -> void:
	_yaw_target = 0.0

## The camera never zooms or moves: a fixed frame keeps the on-screen pixel
## grid constant (flat pixels that never change size with distance).
const CAM_Y := 1.78
const CAM_SIZE := 4.1

func celebrate() -> void:
	_yaw_target = _yaw + TAU

func _target_cam() -> Vector2:
	return Vector2(CAM_Y, CAM_SIZE)
	if character == null or character.rig.is_empty():
		return Vector2(1.6, 3.4)
	var f: Dictionary = FOCUS[_focus]
	var top := character.total_height()
	if _focus == "face":
		return Vector2(top * 0.5 + 0.12, maxf(f.size, top * 1.08))
	return Vector2(top * 0.5 - 0.05, maxf(f.size, top * 1.2))

func _snap_camera() -> void:
	await get_tree().process_frame
	var t := _target_cam()
	_cam_y = t.x
	_cam_size = t.y

## Render the 3D view at the real on-screen resolution (no pixel upscaling).
func _sync_resolution() -> void:
	var scale := get_viewport().get_final_transform().get_scale().x
	var want := Vector2i(maxi(16, int(container.size.x * scale)), maxi(16, int(container.size.y * scale)))
	if viewport.size != want:
		viewport.size = want

func _process(delta: float) -> void:
	_sync_resolution()
	var t := _target_cam()
	var k := 1.0 - exp(-delta * 7.0)
	_cam_y = lerpf(_cam_y, t.x, k)
	_cam_size = lerpf(_cam_size, t.y, k)
	# keep the framing sensible when the preview is very wide or tall
	var aspect := float(viewport.size.x) / maxf(1.0, float(viewport.size.y))
	camera.size = _cam_size * maxf(1.0, 0.95 / maxf(0.2, aspect))
	camera.position = Vector3(0, _cam_y, 10)
	if not _dragging:
		_yaw = lerp_angle(_yaw, _yaw_target, 1.0 - exp(-delta * 6.0))
	turntable.rotation.y = _yaw

func _on_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		_dragging = e.pressed
		_drag_moved = 0.0
		if not e.pressed:
			_yaw_target = _yaw
	elif e is InputEventScreenTouch:
		_dragging = e.pressed
		if not e.pressed:
			_yaw_target = _yaw
	elif e is InputEventMouseMotion and _dragging:
		_yaw += e.relative.x * 0.022
		_drag_moved += absf(e.relative.x)
	elif e is InputEventScreenDrag:
		_yaw += e.relative.x * 0.022

## Captures the 3D preview (for save thumbnails).
func capture(size_px := Vector2i(48, 48)) -> Image:
	var img := viewport.get_texture().get_image()
	var s := mini(img.get_width(), img.get_height())
	var region := Rect2i((img.get_width() - s) / 2, 0, s, s)
	img = img.get_region(region)
	img.resize(size_px.x, size_px.y, Image.INTERPOLATE_NEAREST)
	return img
