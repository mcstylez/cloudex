class_name FeatureSettings
extends Resource
## Settings for one customisable feature slot (eyes, nose, hair...).
## Adjustments are stored in "steps" (floats, so sliders are smooth; one
## button press = 1 step) rounded to 0.01 so save/load stays exact. FaceLayout converts steps to face-space units.

@export var id: String = ""
@export var color: Color = Color.BLACK
@export var x: float = 0.0        ## horizontal offset (single features)
@export var y: float = 0.0        ## vertical offset (positive = up)
@export var spacing: float = 0.0  ## distance between paired features
@export var scale: float = 0.0    ## uniform size
@export var stretch: float = 0.0  ## width
@export var rot: float = 0.0      ## rotation (positive = clockwise on the character's right side)
@export var asym: float = 0.0    ## left/right difference: raises + rotates the character's left feature
@export var flip: bool = false
@export var color2: Color = Color.WHITE  ## secondary colour (clothing trims)

const LIMITS := {"x": [-10, 10], "y": [-12, 12], "spacing": [-8, 10], "scale": [-6, 6], "stretch": [-6, 6], "rot": [-8, 8], "asym": [-6, 6]}

func reset_adjustments() -> void:
	x = 0
	y = 0
	spacing = 0
	scale = 0
	stretch = 0
	rot = 0
	asym = 0

func to_dict() -> Dictionary:
	return {"id": id, "color": "#" + color.to_html(false), "x": x, "y": y, "spacing": spacing,
		"scale": scale, "stretch": stretch, "rot": rot, "asym": asym, "flip": flip, "color2": "#" + color2.to_html(false)}

func load_dict(d: Dictionary, library: String, default_color: Color) -> void:
	var fid := str(d.get("id", ""))
	id = fid if FeatureDB.has_id(library, fid) else FeatureDB.default_id(library)
	color = _parse_color(d.get("color", ""), default_color)
	for k in LIMITS.keys():
		var lim: Array = LIMITS[k]
		set(k, snappedf(clampf(float(d.get(k, 0.0)), lim[0], lim[1]), 0.01))
	flip = bool(d.get("flip", false))
	color2 = _parse_color(d.get("color2", ""), color2)

static func _parse_color(v, fallback: Color) -> Color:
	if typeof(v) == TYPE_STRING and Color.html_is_valid(v):
		return Color.html(v)
	return fallback

static func make(fid: String, col: Color) -> FeatureSettings:
	var f := FeatureSettings.new()
	f.id = fid
	f.color = col
	return f
