class_name Projectile
extends MeshInstance3D
## A little shot (blaster bolt, water drop, magic star) that flies forward,
## shrinks and disappears.

var velocity := Vector3.ZERO
var life := 0.9
var _age := 0.0
var _shape := Vector3.ONE

static func spawn(parent: Node, at: Vector3, dir: Vector3, kind: String) -> void:
	var count := 3 if kind == "water" else 1
	for i in count:
		var p := Projectile.new()
		var m := SphereMesh.new()
		m.radius = 0.07 if kind != "water" else 0.045
		m.height = m.radius * 2.0
		m.radial_segments = 8
		m.rings = 4
		p.mesh = m
		var mat := StandardMaterial3D.new()
		mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		mat.albedo_color = {"bolt": Color("9af0ff"), "water": Color("6ab8f0"), "star": Color("f2d02c")}.get(kind, Color.WHITE)
		p.material_override = mat
		parent.add_child(p)
		p.global_position = at
		var spread := Vector3(randf_range(-0.08, 0.08), randf_range(-0.04, 0.08), 0) if kind == "water" else Vector3.ZERO
		p.velocity = (dir + spread).normalized() * (5.0 if kind != "water" else 3.5)
		p._age = -0.05 * i
		if kind == "star":
			p._shape = Vector3(1.4, 1.4, 0.4)

func _process(delta: float) -> void:
	_age += delta
	if _age < 0.0:
		visible = false
		return
	visible = true
	global_position += velocity * delta
	velocity.y -= 1.5 * delta
	var k := clampf(1.0 - _age / life, 0.0, 1.0)
	scale = _shape * (0.4 + 0.6 * k)
	rotation.z += delta * 8.0
	if _age > life:
		queue_free()
