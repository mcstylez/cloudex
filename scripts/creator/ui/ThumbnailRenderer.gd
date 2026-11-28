class_name ThumbnailRenderer
extends SubViewport
## Renders small 3D head thumbnails (for hairstyle buttons) one per frame in an
## isolated world, so the menu shows real hair geometry, not guesses.

signal thumbnail_ready(key: String, tex: Texture2D)

var _queue: Array = []   # [{key, data}]
var _char: MiiCharacter
var _cam := Camera3D.new()
var _busy := 0
var _current := {}

func _init() -> void:
	size = Vector2i(36, 30)
	transparent_bg = true
	own_world_3d = true
	render_target_update_mode = SubViewport.UPDATE_ALWAYS
	msaa_3d = Viewport.MSAA_DISABLED

func _ready() -> void:
	_cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	_cam.size = 2.75
	_cam.position = Vector3(0, 0.08, 6)
	add_child(_cam)
	var l := DirectionalLight3D.new()
	l.rotation_degrees = Vector3(-30, -25, 0)
	l.light_energy = 0.75
	add_child(l)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_CLEAR_COLOR
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color.WHITE
	env.environment.ambient_light_energy = 0.55
	add_child(env)
	_char = CharacterBuilder.build(CharacterData.new(), false)
	add_child(_char)
	_char.animator.blink_enabled = false

func request(key: String, data: CharacterData, yaw_deg := 22.0) -> void:
	_queue.append({"key": key, "data": data, "yaw": yaw_deg})

func clear_queue() -> void:
	_queue.clear()

func _process(_d: float) -> void:
	if _busy > 0:
		_busy -= 1
		if _busy == 0:
			var img := get_texture().get_image()
			thumbnail_ready.emit(_current["key"], ImageTexture.create_from_image(img))
		return
	if _queue.is_empty() or _char == null or not _char.is_node_ready():
		return
	_current = _queue.pop_front()
	_char.apply_data(_current["data"])
	_char.rotation_degrees.y = _current["yaw"]
	# frame the head
	var head := _char.rig["Head"] as Node3D
	var hp := _char.to_local(head.global_position)
	_cam.position = Vector3(0, hp.y + 0.12, 6)
	_busy = 2
