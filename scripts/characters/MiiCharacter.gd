class_name MiiCharacter
extends Node3D
## A complete, self-contained character. Put any number of these in a scene and
## call apply_data() with a CharacterData -- no creator UI required.
##
## Rig (transform hierarchy, ready for AnimationPlayer tracks):
##   Rig/Hips/Spine/Chest/Neck/Head
##   Chest/ShoulderL/UpperArmL/ElbowL/HandL   (and ...R)
##   Hips/LegL/KneeL/FootL                    (and ...R)
## Attachment points for future props: HandL/HandR, Head/HatAnchor, Chest.

signal rebuilt

@export var auto_idle := true

var data: CharacterData
var face: FaceRenderer
var head_shape: HeadShape
var rig := {}

const JOINTS := ["Hips", "Spine", "Chest", "Neck", "Head",
	"ShoulderL", "UpperArmL", "ElbowL", "HandL", "ShoulderR", "UpperArmR", "ElbowR", "HandR",
	"LegL", "KneeL", "FootL", "LegR", "KneeR", "FootR"]

@onready var animator: CharacterAnimator = $Animator
@onready var shadow: MeshInstance3D = $Shadow

func _ready() -> void:
	_collect_rig()
	face = FaceRenderer.new()
	if shadow:
		var q := QuadMesh.new()
		q.size = Vector2(1.25, 0.9)
		q.orientation = PlaneMesh.FACE_Y
		shadow.mesh = q
		shadow.material_override = MaterialLib.blob_shadow()
		shadow.position = Vector3(0, 0.005, 0.02)
		shadow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if data == null:
		data = CharacterData.new()
	apply_data(data)
	if animator:
		animator.setup(self)
		animator.idle_enabled = auto_idle

func _collect_rig() -> void:
	rig.clear()
	for j in JOINTS:
		var n := find_child(j, true, false)
		if n:
			rig[j] = n
		else:
			push_error("MiiCharacter: missing rig joint " + j)

## Rebuilds meshes/materials from data. Geometry and textures are cached, so
## this is cheap enough to call on every edit in the creator.
func apply_data(d: CharacterData) -> void:
	data = d
	if not is_node_ready():
		return
	CharacterBuilder.populate(self, d)
	rebuilt.emit()

func head_node() -> Node3D:
	return rig.get("Head")

## World-space centre of the head (used for camera framing).
func head_center() -> Vector3:
	return rig["Head"].global_position

func total_height() -> float:
	var h: Node3D = rig["Head"]
	return to_local(h.global_position).y + head_shape.H
