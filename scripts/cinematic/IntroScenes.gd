class_name IntroScenes
extends RefCounted
## Builds the six 3D scenes of the intro cinematic (rendered once to images
## with scenes/tests/CinematicRender.tscn; the game shows the images).
## Everything is procedural: characters come from CharacterBuilder, props from
## GearBuilder primitives.

const FLESH := [Color("e9879a"), Color("dc6f86"), Color("f29fb0"), Color("c95571"), Color("e57d8e")]
const FLESH_DARK := Color("9c2f4a")
const PUS := Color("f2d68a")

static var rng := RandomNumberGenerator.new()

# ---------------------------------------------------------------- materials
static func vmat(rough := 1.0, emit := false) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.vertex_color_use_as_albedo = true
	m.roughness = rough
	if rough < 1.0:
		m.metallic_specular = 0.7
	else:
		m.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
		m.diffuse_mode = BaseMaterial3D.DIFFUSE_LAMBERT_WRAP
	if emit:
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m

static func add(root: Node3D, parts: Array, mat: Material = null, pos := Vector3.ZERO) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = GearBuilder._mesh(parts)
	mi.material_override = mat if mat else vmat()
	mi.position = pos
	root.add_child(mi)
	return mi

static func box(c: Vector3, size: Vector3, col: Color) -> Dictionary:
	return GearBuilder.rbox(c, size, col, 0.08, 8, 6)

static func plane(root: Node3D, c: Vector3, size: Vector2, col: Color, vertical := false, rot_y := 0.0) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var q := PlaneMesh.new()
	q.size = size
	if vertical:
		q.orientation = PlaneMesh.FACE_Z
	mi.mesh = q
	var m := StandardMaterial3D.new()
	m.albedo_color = col
	m.roughness = 1.0
	m.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
	mi.material_override = m
	mi.position = c
	mi.rotation.y = rot_y
	root.add_child(mi)
	return mi

## Lumpy pink growth: one continuous mass. Every lump grows out of a lump
## that is already there (overlapping it), so nothing floats on its own; then
## bulbs, pustules and veins are added on the surface.
static func flesh(center: Vector3, radius: float, n: int, spread: Vector3, flat := 1.0) -> Array:
	var parts := []
	var lumps := [[center, radius]]
	var tries := 0
	while lumps.size() < n and tries < n * 30:
		tries += 1
		var parent: Array = lumps[rng.randi() % lumps.size()]
		var pr: float = parent[1]
		var r := radius * rng.randf_range(0.5, 1.0)
		var d := Vector3(rng.randf_range(-1, 1), rng.randf_range(-1, 1) * flat, rng.randf_range(-1, 1)).normalized()
		var c: Vector3 = parent[0] + d * (pr + r) * rng.randf_range(0.45, 0.65)
		var o := c - center
		if absf(o.x) > spread.x + radius or absf(o.y) > spread.y + radius * flat or absf(o.z) > spread.z + radius:
			continue
		lumps.append([c, r])
	for L in lumps:
		var c: Vector3 = L[0]
		var r: float = L[1]
		parts.append(GearBuilder.ell(c, Vector3(r, r * rng.randf_range(0.8, 1.0) * flat, r * rng.randf_range(0.85, 1.05)), FLESH[rng.randi() % FLESH.size()], 12, 8))
		if rng.randf() < 0.55:  # bulb sunk into the surface
			var d := Vector3(rng.randf_range(-1, 1), rng.randf_range(-0.2, 1) * flat, rng.randf_range(0.2, 1)).normalized()
			var br := r * rng.randf_range(0.28, 0.45)
			parts.append(GearBuilder.ell(c + d * (r * 0.8), Vector3.ONE * br, FLESH[rng.randi() % FLESH.size()].lightened(0.08), 8, 6))
			if rng.randf() < 0.4:
				parts.append(GearBuilder.ell(c + d * (r * 0.8 + br * 0.7), Vector3.ONE * br * 0.38, PUS, 6, 4))
		if rng.randf() < 0.5:  # vein lying on the surface
			var a := c + Vector3(rng.randf_range(-1, 1), rng.randf_range(0, 1), 1).normalized() * r * 0.97
			var b := c + (a - c + Vector3(rng.randf_range(-1, 1), rng.randf_range(-1, 1), 0) * r * 0.6).normalized() * r * 0.97
			parts.append(GearBuilder.tube(PackedVector3Array([a, (a + b) * 0.5 + ((a + b) * 0.5 - c).normalized() * r * 0.06, b]), PackedFloat32Array([r * 0.06, r * 0.05, r * 0.03]), FLESH_DARK, 5))
	return parts

## A creeping tendril: a chain of shrinking blobs from a to b.
static func tendril(a: Vector3, b: Vector3, r: float, flat := 0.5) -> Array:
	var parts := []
	var n := maxi(9, int(a.distance_to(b) / (r * 0.7)))
	for i in n:
		var t := float(i) / (n - 1)
		var p := a.lerp(b, t) + Vector3(sin(t * 7.0 + a.x) * 0.15, 0, 0)
		var rr := r * lerpf(1.0, 0.35, t) * rng.randf_range(0.85, 1.15)
		parts.append(GearBuilder.ell(p, Vector3(rr, rr * flat, rr), FLESH[rng.randi() % FLESH.size()], 8, 6))
	return parts

static func flesh_mat() -> StandardMaterial3D:
	var m := vmat(0.35)
	m.rim_enabled = true
	m.rim = 0.4
	return m

static func emissive(col: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = col
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	return m

static func rifle() -> ArrayMesh:
	var g := Color("2c3026")
	var k := Color("1a1a1a")
	var parts := [
		box(Vector3(0, 0, 0.25), Vector3(0.12, 0.16, 0.7), g),
		GearBuilder.tube(PackedVector3Array([Vector3(0, 0.03, 0.55), Vector3(0, 0.03, 1.05)]), PackedFloat32Array([0.03, 0.03]), k, 6),
		box(Vector3(0, -0.15, 0.32), Vector3(0.08, 0.22, 0.12), k),
		box(Vector3(0, -0.02, -0.18), Vector3(0.1, 0.18, 0.32), g),
		box(Vector3(0, 0.12, 0.22), Vector3(0.05, 0.06, 0.25), k),
	]
	return GearBuilder._mesh(parts)

static func muzzle_flash(root: Node3D, at: Vector3) -> void:
	var parts := [GearBuilder.star(Vector3.ZERO, 0.32, 0.12, 0.05, Color("ffe066")), GearBuilder.ell(Vector3.ZERO, Vector3.ONE * 0.12, Color("fff6c0"))]
	var mi := add(root, parts, vmat(1.0, true), at)
	mi.look_at_from_position(at, at + Vector3(0, 0, 1))

# --------------------------------------------------------------- characters
static func cast(who: String) -> CharacterData:
	var d := CharacterData.new()
	match who:
		"clean":  # long orange hair, white dress
			d.gender = "female"
			d.f("hair").id = "hair_long"; d.f("hair").color = Color("c8761c")
			d.f("eyebrows").id = "brow_angled"; d.f("eyebrows").color = Color("b06a2a")
			d.f("eyes").id = "eye_almond"; d.f("nose").id = "nose_u"; d.f("mouth").id = "mouth_cat"
			d.f("cheeks").id = "cheeks_lines"
			d.f("top").id = "top_casualdress"; d.f("top").color = Color("f4f4ee")
		"scientist":  # dark skin, curly top, round glasses, white coat with a blue stripe
			d.gender = "male"
			d.f("head").color = Color("7a4a2c")
			d.f("hair").id = "hair_curlytop"; d.f("hair").color = Color("2e1c12")
			d.f("eyebrows").id = "brow_soft"; d.f("eyebrows").color = Color("4a2c1a")
			d.f("nose").id = "nose_l"; d.f("mouth").id = "mouth_wave"
			d.f("glasses").id = "glasses_round"
			d.f("beard").id = "beard_soul"; d.f("beard").color = Color("2e1c12")
			d.f("cheeks").id = "cheeks_rosy"
			d.f("top").id = "top_leather"; d.f("top").color = Color("f4f4ee"); d.f("top").color2 = Color("38a8e0")
		"vest":  # long brown hair, white top with a blue buttoned vest
			d.gender = "female"
			d.f("hair").id = "hair_long"; d.f("hair").color = Color("6a3e1e")
			d.f("eyebrows").id = "brow_angled"; d.f("eyebrows").color = Color("7a4a22")
			d.f("eyes").id = "eye_lashes"; d.f("nose").id = "nose_check"; d.f("mouth").id = "mouth_tongue"
			d.f("cheeks").id = "cheeks_lines"
			d.f("top").id = "top_cardigan"; d.f("top").color = Color("f4f4ee"); d.f("top").color2 = Color("2a50c0")
		"soldier":
			d.f("hair").id = "hair_buzz"; d.f("hair").color = Color("2a1e14")
			d.f("eyebrows").id = "brow_thick"; d.f("eyes").id = "eye_narrow"; d.f("mouth").id = "mouth_straight"
			d.f("top").id = "top_military"; d.f("top").color = Color("4f5a34"); d.f("top").color2 = Color("3a4226")
			d.f("bottom").color = Color("3e4628")
		"infected":
			d.f("head").color = Color("d8b8b0")
			d.f("hair").id = ["hair_messy", "hair_shaggy", "hair_scruffy"][rng.randi() % 3]; d.f("hair").color = Color("4a3a30")
			d.f("eyes").id = "eye_tinydot"; d.f("eyes").color = Color("c02040")
			d.f("eyebrows").id = "brow_angry"; d.f("mouth").id = "mouth_sad_open"
			d.f("top").id = ["top_plain", "top_hoodie", "top_buttonup"][rng.randi() % 3]; d.f("top").color = Color("8a8478").darkened(rng.randf() * 0.3)
	return d

static func civilian(i: int) -> CharacterData:
	var d := CharacterData.new()
	var skins := [Color("ffe6cf"), Color("f2c9a0"), Color("c68a5a"), Color("8a5634")]
	var hairs := ["hair_classic", "hair_ponytail", "hair_bob", "hair_spiky", "hair_bun", "hair_afro"]
	var tops := ["top_hoodie", "top_polo", "top_striped", "top_pyjamas", "top_plain", "top_denim"]
	var cols := [Color("e0302a"), Color("2a9a9a"), Color("e6b52c"), Color("7a40c0"), Color("2a50c0"), Color("f28a1c")]
	d.gender = "female" if i % 2 else "male"
	d.f("head").color = skins[i % skins.size()]
	d.f("hair").id = hairs[i % hairs.size()]; d.f("hair").color = [Color("2a1a10"), Color("c47a1e"), Color("6a3e1e"), Color("e6c46a")][i % 4]
	d.f("top").id = tops[i % tops.size()]; d.f("top").color = cols[i % cols.size()]
	return d

static func scared(d: CharacterData, level := 1) -> CharacterData:
	d.f("eyes").id = "eye_surprised" if level > 1 else "eye_wide"
	d.f("eyebrows").id = "brow_worried"
	d.f("mouth").id = "mouth_sad_open" if level > 0 else "mouth_o"
	d.f("glasses").id = d.f("glasses").id
	return d

static func spawn(root: Node3D, d: CharacterData, pos: Vector3, yaw_deg := 0.0) -> MiiCharacter:
	var ch := CharacterBuilder.build(d, false)
	ch.position = pos
	ch.rotation_degrees.y = yaw_deg
	root.add_child(ch)
	ch.animator.blink_enabled = false
	ch.face.set_eye_state("open")
	for mi in ch.find_children("*", "MeshInstance3D", true, false):
		(mi as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return ch

## Yaw (degrees) that turns a character at pos to face a camera at cam.
static func face_yaw(pos: Vector3, cam: Vector3, extra := 0.0) -> float:
	return rad_to_deg(atan2(cam.x - pos.x, cam.z - pos.z)) + extra

static func rot(ch: MiiCharacter, joint: String, delta: Vector3) -> void:
	var n: Node3D = ch.rig[joint]
	n.rotation = n.get_meta("rest_rotation", Vector3.ZERO) + delta

## Running: lean forward, arms pumping, body bobbing.
static func pose_run(ch: MiiCharacter, phase := 0.0) -> void:
	var s := sin(phase)
	rot(ch, "Chest", Vector3(0.22, 0, 0.05 * s))
	rot(ch, "Head", Vector3(-0.12, 0.1 * s, 0))
	rot(ch, "ShoulderL", Vector3(1.1 * s, 0, 0.25))
	rot(ch, "ShoulderR", Vector3(-1.1 * s, 0, -0.25))
	rot(ch, "Hips", Vector3(0.12, 0, 0))
	ch.rig["Hips"].position.y += 0.08
	ch.rotation.z = 0.05 * s

static func pose_aim(ch: MiiCharacter) -> MeshInstance3D:
	rot(ch, "ShoulderR", Vector3(-1.45, 0, 0.1))
	rot(ch, "ShoulderL", Vector3(-1.35, 0, -0.55))
	rot(ch, "Head", Vector3(-0.04, 0, 0))
	var g := MeshInstance3D.new()
	g.mesh = rifle()
	g.material_override = vmat()
	ch.rig["HandR"].add_child(g)
	g.rotation = Vector3(1.45, 0, 0)  # undo the arm angle so the rifle points forward
	g.position = Vector3(0, 0.02, 0)
	return g

## Army helmet: a dome tilted so it covers the back of the head down to the nape.
static func helmet(ch: MiiCharacter) -> void:
	var hs := ch.head_shape
	var dome := MeshInstance3D.new()
	var sm := SphereMesh.new()
	sm.is_hemisphere = true
	sm.radius = 1.0
	sm.height = 1.0
	sm.radial_segments = 20
	sm.rings = 8
	dome.mesh = sm
	var m := StandardMaterial3D.new()
	m.albedo_color = Color("4a5530")
	m.roughness = 1.0
	m.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	dome.material_override = m
	dome.scale = Vector3(hs.W * 1.12, hs.H * 1.02, hs.W * hs.depth * 1.18)
	dome.position = Vector3(0, 0.32, -0.08)
	dome.rotation.x = -0.42
	dome.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	ch.rig["Head"].add_child(dome)
	var rim := MeshInstance3D.new()
	var tm := TorusMesh.new()
	tm.inner_radius = 0.96
	tm.outer_radius = 1.06
	rim.mesh = tm
	rim.material_override = m
	dome.add_child(rim)

static func pose_arms_up(ch: MiiCharacter, spread := 2.4) -> void:
	rot(ch, "ShoulderL", Vector3(-0.3, 0, spread))
	rot(ch, "ShoulderR", Vector3(-0.3, 0, -spread))

# ------------------------------------------------------------- environment
static func setup_env(root: Node3D, bg_top: Color, bg_horizon: Color, ambient: Color, energy := 0.55) -> void:
	var env := WorldEnvironment.new()
	var e := Environment.new()
	var sky := Sky.new()
	var sm := ProceduralSkyMaterial.new()
	sm.sky_top_color = bg_top
	sm.sky_horizon_color = bg_horizon
	sm.ground_horizon_color = bg_horizon
	sm.ground_bottom_color = bg_horizon.darkened(0.4)
	sm.sun_angle_max = 0.0
	sky.sky_material = sm
	e.background_mode = Environment.BG_SKY
	e.sky = sky
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = ambient
	e.ambient_light_energy = energy * 0.62
	e.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	env.environment = e
	root.add_child(env)

static func sun(root: Node3D, rot_deg: Vector3, col := Color.WHITE, energy := 0.9, shadows := true) -> DirectionalLight3D:
	var l := DirectionalLight3D.new()
	l.rotation_degrees = rot_deg
	l.light_color = col
	l.light_energy = energy * 0.62
	l.shadow_enabled = shadows
	l.shadow_blur = 1.5
	root.add_child(l)
	return l

static func omni(root: Node3D, pos: Vector3, col: Color, energy := 1.0, rng_ := 8.0) -> void:
	var l := OmniLight3D.new()
	l.position = pos
	l.light_color = col
	l.light_energy = energy * 0.5
	l.omni_range = rng_
	root.add_child(l)

static func camera(root: Node3D, pos: Vector3, target: Vector3, fov := 45.0) -> Camera3D:
	var cam := Camera3D.new()
	cam.fov = fov
	root.add_child(cam)
	cam.look_at_from_position(pos, target)
	cam.current = true
	return cam

# ------------------------------------------------------------------ frames
static func build(n: int, root: Node3D) -> void:
	rng.seed = 1000 + n
	match n:
		1: _frame_hospital(root)
		2: _frame_spill(root)
		3: _frame_door(root)
		4: _frame_hand(root)
		5: _frame_outbreak(root)
		6: _frame_collapse(root)

static func _room(root: Node3D, wall: Color, floor_col: Color, w := 14.0, d := 10.0) -> void:
	plane(root, Vector3(0, 0, 0), Vector2(w, d), floor_col)
	plane(root, Vector3(0, 3.5, -3.0), Vector2(w, 7.0), wall, true)
	plane(root, Vector3(-5.0, 3.5, 0), Vector2(d, 7.0), wall.darkened(0.08), true, PI / 2)
	plane(root, Vector3(5.0, 3.5, 0), Vector2(d, 7.0), wall.darkened(0.08), true, -PI / 2)

## 1. A calm hospital room: a patient bed, a monitor, an IV stand.
static func _frame_hospital(root: Node3D) -> void:
	setup_env(root, Color("cfe8f2"), Color("e8f4f4"), Color("e8f0f0"), 0.6)
	_room(root, Color("a8c8bc"), Color("8aa8a4"))
	sun(root, Vector3(-40, -35, 0), Color("fff8ea"), 0.8)
	omni(root, Vector3(0, 4.5, 2), Color("ffffff"), 0.6, 12)
	# window with sky
	plane(root, Vector3(-1.2, 3.1, -2.98), Vector2(2.6, 1.8), Color("8fd0f4"), true)
	add(root, [box(Vector3(-1.2, 3.1, -2.95), Vector3(2.8, 0.1, 0.06), Color("f4f4f0")), box(Vector3(-1.2, 2.2, -2.95), Vector3(2.8, 0.1, 0.06), Color("f4f4f0")),
		box(Vector3(-1.2, 4.0, -2.95), Vector3(2.8, 0.1, 0.06), Color("f4f4f0")), box(Vector3(-2.55, 3.1, -2.95), Vector3(0.1, 1.9, 0.06), Color("f4f4f0")),
		box(Vector3(0.15, 3.1, -2.95), Vector3(0.1, 1.9, 0.06), Color("f4f4f0"))])
	# bed
	var metal := Color("c8ccd0")
	var parts := [box(Vector3(-0.6, 0.55, -1.0), Vector3(1.7, 0.16, 3.1), metal),
		box(Vector3(-0.6, 0.72, -1.0), Vector3(1.6, 0.2, 3.0), Color("eef4f8")),
		box(Vector3(-0.6, 0.8, -0.3), Vector3(1.62, 0.12, 1.7), Color("7cb8d8")),
		box(Vector3(-0.6, 0.9, -2.15), Vector3(1.1, 0.18, 0.55), Color("ffffff")),
		box(Vector3(-0.6, 1.0, -2.5), Vector3(1.75, 0.9, 0.08), metal),
		box(Vector3(-0.6, 0.85, 0.55), Vector3(1.75, 0.5, 0.08), metal)]
	for x in [-1.4, 0.2]:
		for z in [-2.4, 0.4]:
			parts.append(GearBuilder.tube(PackedVector3Array([Vector3(x, 0.05, z), Vector3(x, 0.55, z)]), PackedFloat32Array([0.04, 0.04]), metal, 6))
	parts.append(box(Vector3(0.28, 1.0, -1.0), Vector3(0.05, 0.12, 1.6), metal))
	add(root, parts)
	# heart monitor on a stand with a green trace
	add(root, [GearBuilder.tube(PackedVector3Array([Vector3(-2.3, 0, -2.2), Vector3(-2.3, 1.5, -2.2)]), PackedFloat32Array([0.05, 0.05]), metal, 6),
		box(Vector3(-2.3, 1.8, -2.2), Vector3(0.8, 0.6, 0.3), Color("3a4048")), box(Vector3(-2.3, 1.82, -2.04), Vector3(0.66, 0.44, 0.02), Color("0e1a14"))])
	var trace := PackedVector3Array()
	for i in 13:
		var x := -2.6 + i * 0.05
		var y := 1.82 + (0.13 if i == 6 else (-0.08 if i == 7 else 0.0))
		trace.append(Vector3(x, y, -2.02))
	add(root, [GearBuilder.tube(trace, PackedFloat32Array([0.012, 0.012, 0.012, 0.012, 0.012, 0.012, 0.012, 0.012, 0.012, 0.012, 0.012, 0.012, 0.012]), Color("4cff8a"), 4)], vmat(1.0, true))
	# IV stand with a bag
	add(root, [GearBuilder.tube(PackedVector3Array([Vector3(1.0, 0, -2.0), Vector3(1.0, 2.6, -2.0)]), PackedFloat32Array([0.035, 0.035]), metal, 6),
		GearBuilder.tube(PackedVector3Array([Vector3(0.8, 2.6, -2.0), Vector3(1.2, 2.6, -2.0)]), PackedFloat32Array([0.025, 0.025]), metal, 6),
		GearBuilder.ell(Vector3(1.1, 2.3, -2.0), Vector3(0.14, 0.22, 0.06), Color("dff0f8"), 8, 6),
		GearBuilder.tube(PackedVector3Array([Vector3(1.1, 2.08, -2.0), Vector3(0.6, 1.4, -1.9), Vector3(0.1, 1.0, -1.8)]), PackedFloat32Array([0.01, 0.01, 0.01]), Color("e8f4f8"), 4)])
	var ch := spawn(root, cast("clean"), Vector3(1.55, 0, 0.1), -4)
	rot(ch, "Head", Vector3(0.02, -0.05, 0.06))
	rot(ch, "ShoulderR", Vector3(-0.35, 0, -0.1))
	camera(root, Vector3(1.6, 2.05, 7.6), Vector3(0.1, 1.65, -0.6), 42)

## 2. The accident: a beaker of pink cells tips over on the lab bench.
static func _frame_spill(root: Node3D) -> void:
	setup_env(root, Color("dfe6ee"), Color("eef2f6"), Color("e4ecf0"), 0.55)
	_room(root, Color("b4c0cc"), Color("7a8894"))
	sun(root, Vector3(-50, 25, 0), Color("fffaf0"), 0.75)
	omni(root, Vector3(0, 4.5, 1.5), Color("f0f8ff"), 0.7, 12)
	# shelves with bottles on the back wall
	var parts := []
	for sy in [2.4, 3.3]:
		parts.append(box(Vector3(0, sy, -2.85), Vector3(5.0, 0.08, 0.35), Color("c8b8a0")))
		for i in 9:
			var x := -2.2 + i * 0.55 + rng.randf_range(-0.1, 0.1)
			var c: Color = [Color("6ab0e0"), Color("8ad08a"), Color("f2c94c"), Color("e08ab0"), Color("b8b8c8")][rng.randi() % 5]
			var h := rng.randf_range(0.25, 0.45)
			parts.append(GearBuilder.tube(PackedVector3Array([Vector3(x, sy + 0.04, -2.82), Vector3(x, sy + 0.04 + h, -2.82)]), PackedFloat32Array([0.08, 0.08]), c, 7))
	add(root, parts)
	# lab bench
	add(root, [box(Vector3(0, 0.36, 0.2), Vector3(4.2, 0.72, 1.3), Color("8a96a0")), box(Vector3(0, 0.75, 0.2), Vector3(4.4, 0.08, 1.45), Color("f0f0ec"))])
	# glassware
	var glass := StandardMaterial3D.new()
	glass.albedo_color = Color(0.6, 0.85, 1.0, 0.6)
	glass.rim_enabled = true
	glass.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	glass.roughness = 0.1
	glass.cull_mode = BaseMaterial3D.CULL_DISABLED
	var gl := [GearBuilder.tube(PackedVector3Array([Vector3(-1.6, 0.8, 0.1), Vector3(-1.6, 1.15, 0.1)]), PackedFloat32Array([0.12, 0.12]), Color.WHITE, 10),
		GearBuilder.cone(Vector3(1.6, 0.8, 0.05), Vector3(1.6, 1.3, 0.05), 0.2, Color.WHITE, 10)]
	add(root, gl, glass)
	add(root, [GearBuilder.tube(PackedVector3Array([Vector3(-1.6, 0.8, 0.1), Vector3(-1.6, 0.98, 0.1)]), PackedFloat32Array([0.11, 0.11]), Color("6ab0e0"), 10),
		GearBuilder.cone(Vector3(1.6, 0.8, 0.05), Vector3(1.6, 0.95, 0.05), 0.15, Color("8ad08a"), 10)])
	# spilled pink cell culture: a glossy puddle that is already bubbling
	var spill := [GearBuilder.ell(Vector3(0.45, 0.8, 0.45), Vector3(0.75, 0.025, 0.45), Color("f08aa8"), 14, 6),
		GearBuilder.ell(Vector3(1.0, 0.8, 0.7), Vector3(0.35, 0.02, 0.22), Color("f08aa8"), 12, 6),
		GearBuilder.ell(Vector3(1.5, 0.8, 0.82), Vector3(0.12, 0.02, 0.1), Color("f08aa8"), 8, 5)]
	for i in 7:
		spill.append(GearBuilder.ell(Vector3(0.2 + rng.randf() * 0.8, 0.82, 0.3 + rng.randf() * 0.35), Vector3.ONE * rng.randf_range(0.03, 0.07), Color("f6a8bc"), 8, 5))
	# drip running off the bench edge
	spill.append(GearBuilder.tube(PackedVector3Array([Vector3(1.05, 0.79, 0.9), Vector3(1.06, 0.6, 0.93), Vector3(1.06, 0.42, 0.93)]), PackedFloat32Array([0.05, 0.035, 0.02]), Color("f08aa8"), 6))
	add(root, spill, flesh_mat())
	var ch := spawn(root, scared(cast("scientist"), 1), Vector3(-0.15, 0, -1.05), 10)
	ch.data.f("mouth").id = "mouth_o"
	ch.apply_data(ch.data)
	rot(ch, "ShoulderR", Vector3(-1.05, 0, -0.2))
	rot(ch, "ShoulderL", Vector3(-0.2, 0, 1.6))
	rot(ch, "Head", Vector3(-0.02, -0.12, 0))
	rot(ch, "Chest", Vector3(0.08, 0, 0))
	# tipped beaker in his hand, pink stream pouring out
	var hand: Node3D = ch.rig["HandR"]
	var bk := MeshInstance3D.new()
	bk.mesh = GearBuilder._mesh([GearBuilder.tube(PackedVector3Array([Vector3(0, -0.15, 0), Vector3(0, 0.18, 0)]), PackedFloat32Array([0.11, 0.11]), Color.WHITE, 10)])
	bk.material_override = glass
	hand.add_child(bk)
	bk.position = Vector3(0, 0.05, 0.12)
	bk.rotation = Vector3(1.05, 0, -1.9)
	var tip := bk.global_transform * Vector3(0, 0.18, 0)
	var land := Vector3(tip.x, 0.81, tip.z)
	add(root, [GearBuilder.tube(PackedVector3Array([tip, tip.lerp(land, 0.5) + Vector3(0.04, 0, 0.02), land]), PackedFloat32Array([0.045, 0.035, 0.05]), Color("f08aa8"), 6)], flesh_mat())
	camera(root, Vector3(0.6, 2.15, 5.6), Vector3(0.1, 1.45, -0.4), 44)

## 3. Holding the door shut while the growth seeps underneath.
static func _frame_door(root: Node3D) -> void:
	setup_env(root, Color("201418"), Color("3a2226"), Color("c8a0a8"), 0.35)
	_room(root, Color("b8c4c0"), Color("7a8884"))
	sun(root, Vector3(-35, 40, 0), Color("ffe0e0"), 0.45)
	omni(root, Vector3(2.5, 4.2, -1.5), Color("ff3030"), 2.0, 9)   # emergency light
	add(root, [GearBuilder.ell(Vector3(2.5, 4.4, -2.9), Vector3(0.25, 0.14, 0.1), Color("ff4040"))], vmat(1.0, true))
	omni(root, Vector3(-2, 3, 3), Color("d0e0ff"), 0.6, 10)
	# door and frame
	add(root, [box(Vector3(0, 1.75, -2.9), Vector3(1.9, 3.5, 0.12), Color("8a6a4a")), box(Vector3(0, 3.6, -2.88), Vector3(2.3, 0.22, 0.2), Color("e8e8e4")),
		box(Vector3(-1.05, 1.75, -2.88), Vector3(0.22, 3.6, 0.2), Color("e8e8e4")), box(Vector3(1.05, 1.75, -2.88), Vector3(0.22, 3.6, 0.2), Color("e8e8e4")),
		box(Vector3(0, 2.6, -2.83), Vector3(0.7, 0.5, 0.04), Color("202830")), GearBuilder.ell(Vector3(0.7, 1.6, -2.8), Vector3(0.08, 0.08, 0.08), Color("d8c070"))])
	# a chair jammed under the handle
	add(root, [box(Vector3(0.95, 0.75, -2.3), Vector3(0.7, 0.08, 0.7), Color("5a4030")), box(Vector3(0.95, 1.25, -2.62), Vector3(0.7, 0.9, 0.08), Color("5a4030")),
		GearBuilder.tube(PackedVector3Array([Vector3(0.65, 0, -2.0), Vector3(0.65, 0.72, -2.0)]), PackedFloat32Array([0.04, 0.04]), Color("4a3020"), 5),
		GearBuilder.tube(PackedVector3Array([Vector3(1.25, 0, -2.0), Vector3(1.25, 0.72, -2.0)]), PackedFloat32Array([0.04, 0.04]), Color("4a3020"), 5)])
	# the growth seeping through the gap under the door and spreading
	var parts := flesh(Vector3(0, 0.06, -2.55), 0.32, 22, Vector3(1.0, 0.02, 0.35), 0.35)
	parts += flesh(Vector3(-0.6, 0.05, -1.6), 0.28, 12, Vector3(0.7, 0.02, 0.6), 0.3)
	parts += flesh(Vector3(0.5, 0.05, -1.3), 0.22, 9, Vector3(0.6, 0.02, 0.5), 0.3)
	parts += flesh(Vector3(-0.98, 0.6, -2.82), 0.12, 6, Vector3(0.05, 0.5, 0.05), 1.0)  # creeping up the frame
	for i in 5:  # tendrils creeping out across the floor
		var a := Vector3(rng.randf_range(-0.8, 0.8), 0.05, -2.2)
		var b := a + Vector3(rng.randf_range(-1.6, 1.6), 0, rng.randf_range(1.2, 2.4))
		parts += tendril(a, b, 0.16, 0.45)
	add(root, parts, flesh_mat())
	var ch := spawn(root, scared(cast("vest"), 2), Vector3(-0.35, 0, -1.75), 12)
	rot(ch, "ShoulderL", Vector3(0.6, 0, 1.25))
	rot(ch, "ShoulderR", Vector3(0.6, 0, -1.25))
	# long hair hangs from the head: keep head and chest upright so it doesn't swing through the body
	camera(root, Vector3(0.6, 2.05, 5.4), Vector3(-0.2, 1.35, -1.7), 46)

## 4. Close-up: her hand turning into tumorous flesh.
static func _frame_hand(root: Node3D) -> void:
	setup_env(root, Color("1a1014"), Color("2a1a1e"), Color("d0b0b8"), 0.4)
	_room(root, Color("8a9490"), Color("5a6460"))
	sun(root, Vector3(-25, 30, 0), Color("ffeaea"), 0.7)
	omni(root, Vector3(-2.5, 3.5, -1), Color("ff3a3a"), 1.6, 8)
	omni(root, Vector3(1.5, 2.5, 3), Color("e0e8ff"), 0.8, 8)
	# growth smeared over the back wall
	var wall := flesh(Vector3(2.0, 2.4, -2.9), 0.45, 18, Vector3(1.2, 1.4, 0.08), 1.0)
	wall += flesh(Vector3(-2.6, 0.9, -2.8), 0.4, 10, Vector3(0.6, 0.8, 0.15), 0.8)
	add(root, wall, flesh_mat())
	var ch := spawn(root, scared(cast("vest"), 2), Vector3(0, 0, 0), 0)
	rot(ch, "ShoulderR", Vector3(-2.45, 0.0, 0.12))
	rot(ch, "ShoulderL", Vector3(-0.4, 0, 0.9))
	# head and chest stay upright (long hair)
	# swap the right hand for a swollen, bulbous mass
	var hand: Node3D = ch.rig["HandR"]
	for c in hand.get_children():
		if c is MeshInstance3D:
			c.visible = false
	rng.seed = 77
	var mass := flesh(Vector3(0, -0.02, 0), 0.21, 18, Vector3(0.17, 0.17, 0.17), 1.0)
	mass += flesh(Vector3(0, 0.3, -0.05), 0.09, 7, Vector3(0.05, 0.16, 0.05), 1.0)   # spreading up the arm
	var mi := MeshInstance3D.new()
	mi.mesh = GearBuilder._mesh(mass)
	mi.material_override = flesh_mat()
	hand.add_child(mi)
	camera(root, Vector3(0.25, 2.0, 3.9), Vector3(-0.2, 1.88, 0), 42)

## 5. Fleeing the hospital as soldiers fire on the swelling mass.
static func _frame_outbreak(root: Node3D) -> void:
	setup_env(root, Color("8ab8d8"), Color("d8d0c0"), Color("e0e0d8"), 0.55)
	sun(root, Vector3(-38, -30, 0), Color("fff0d8"), 1.0)
	plane(root, Vector3(0, 0, -6), Vector2(240, 240), Color("5e9a3c"))   # lawn
	plane(root, Vector3(0, 0.01, -2), Vector2(5, 30), Color("a8a49a"))     # path to the entrance
	plane(root, Vector3(0, 0.012, -14.5), Vector2(36, 5), Color("a8a49a"))  # forecourt
	# grass tufts scattered over the lawn (not on the path)
	var grass := []
	var greens := [Color("4f8a30"), Color("6aa840"), Color("5a9a34"), Color("7cb84c")]
	for i in 900:
		var gx := rng.randf_range(-22, 22)
		var gz := rng.randf_range(-12, 12)
		if absf(gx) < 3.0 or gz < -11.5:
			continue
		var base := Vector3(gx, 0, gz)
		for k in 3:
			var tip := base + Vector3(rng.randf_range(-0.12, 0.12) + (k - 1) * 0.08, rng.randf_range(0.18, 0.34), rng.randf_range(-0.06, 0.06))
			grass.append(GearBuilder.cone(base + Vector3((k - 1) * 0.05, 0, 0), tip, 0.05, greens[rng.randi() % greens.size()], 4))
	add(root, grass)
	# hospital block: a big three-wing building
	var HZ := -16.0
	var parts := [box(Vector3(0, 7.5, HZ - 3), Vector3(34, 15, 6), Color("e8e4dc")), box(Vector3(0, 15.2, HZ - 3), Vector3(34.6, 0.5, 6.6), Color("c8c4bc")),
		box(Vector3(-20, 5.5, HZ - 1), Vector3(8, 11, 10), Color("dedad2")), box(Vector3(20, 5.5, HZ - 1), Vector3(8, 11, 10), Color("dedad2")),
		box(Vector3(0, 2.0, HZ + 0.05), Vector3(6.0, 4.0, 0.2), Color("4a6070")), box(Vector3(0, 4.3, HZ + 0.6), Vector3(8.0, 0.4, 2.0), Color("c8c4bc"))]
	for r in 5:
		for c in 13:
			var x := -15.0 + c * 2.5
			if r == 0 and absf(x) < 4.5:
				continue
			parts.append(box(Vector3(x, 2.2 + r * 2.7, HZ + 0.02), Vector3(1.5, 1.6, 0.1), Color("5a7a90")))
	for side in [-1.0, 1.0]:
		for r in 4:
			for c in 3:
				parts.append(box(Vector3(side * (17.0 + c * 2.5) * 1.0, 2.2 + r * 2.6, HZ + 4.02), Vector3(1.4, 1.5, 0.1), Color("5a7a90")))
	# red cross sign on the roof edge
	parts += [box(Vector3(8, 13.0, HZ + 0.1), Vector3(3.4, 2.6, 0.2), Color("f4f4f0")), box(Vector3(8, 13.0, HZ + 0.25), Vector3(1.9, 0.56, 0.06), Color("e0302a")), box(Vector3(8, 13.0, HZ + 0.25), Vector3(0.56, 1.9, 0.06), Color("e0302a"))]
	add(root, parts)
	# the mass bursting out of the entrance and over the front of the building
	var m := flesh(Vector3(0, 2.4, -14.6), 2.2, 70, Vector3(4.0, 2.2, 1.6))
	m += flesh(Vector3(-4.0, 6.5, -15.6), 1.4, 50, Vector3(3.6, 4.6, 0.5))
	m += flesh(Vector3(3.6, 5.8, -15.6), 1.2, 36, Vector3(2.0, 4.0, 0.5))
	m += flesh(Vector3(0, 0.3, -11.8), 0.8, 16, Vector3(3.0, 0.15, 1.6), 0.45)
	m += flesh(Vector3(0, 0.9, -8.0), 1.1, 40, Vector3(1.6, 0.7, 3.6), 0.8)   # lobe crawling towards the crowd
	m += tendril(Vector3(-0.8, 0.3, -5.0), Vector3(-3.0, 0.1, -1.5), 0.45, 0.6)
	m += tendril(Vector3(0.9, 0.3, -5.0), Vector3(3.2, 0.1, -2.0), 0.45, 0.6)
	for i in 7:
		var a := Vector3(rng.randf_range(-2.5, 2.5), 0.5, -12.6)
		var b := a + Vector3(rng.randf_range(-3, 3), rng.randf_range(-0.3, 1.5), rng.randf_range(1.5, 3.5))
		m.append(GearBuilder.tube(PackedVector3Array([a, a.lerp(b, 0.5) + Vector3(0, 0.6, 0), b]), PackedFloat32Array([0.32, 0.2, 0.06]), FLESH[i % FLESH.size()], 7))
	add(root, m, flesh_mat())
	# a man half swallowed by it, struggling to pull free
	var trapped := civilian(4)
	scared(trapped, 2)
	var tch := spawn(root, trapped, Vector3(0.2, -0.3, -6.2), face_yaw(Vector3(0.2, 0, -6.2), Vector3(0, 0, 12.5)))
	pose_arms_up(tch, 2.0)
	rot(tch, "ShoulderR", Vector3(-1.2, 0, -1.2))
	rot(tch, "Head", Vector3(-0.1, 0.2, 0.15))
	add(root, flesh(Vector3(0.2, 0.55, -6.0), 0.6, 14, Vector3(0.6, 0.35, 0.5)), flesh_mat())
	# soldiers firing at it
	for s in [[-7.0, -3.4, 58.0], [7.2, -3.8, -60.0], [-4.4, -8.4, 55.0]]:
		var sd := spawn(root, cast("soldier"), Vector3(s[0], 0, s[1]), s[2])
		helmet(sd)
		var gun := pose_aim(sd)
		muzzle_flash(root, gun.global_transform * Vector3(0, 0.03, 1.2))
	# people running towards the camera
	var spots := [Vector3(-2.5, 0, 3.6), Vector3(2.7, 0, 3.0), Vector3(-8.4, 0, 2.0), Vector3(8.8, 0, 1.6), Vector3(-10.5, 0, -3.5)]
	for i in spots.size():
		var cd := civilian(i)
		scared(cd, 1 + i % 2)
		var cc := spawn(root, cd, spots[i], face_yaw(spots[i], Vector3(0, 0, 12.5), rng.randf_range(-8, 8)))
		pose_run(cc, i * 1.7)
	camera(root, Vector3(0.0, 2.1, 12.5), Vector3(0.0, 4.6, -8), 62)

## 6. Running from three of the infected through a burning city.
static func _frame_collapse(root: Node3D) -> void:
	setup_env(root, Color("3a0e0a"), Color("f07a2a"), Color("ffb080"), 0.5)
	sun(root, Vector3(-12, 160, 0), Color("ff8a40"), 1.2)
	sun(root, Vector3(-40, -20, 0), Color("a0b0ff"), 0.25, false)
	plane(root, Vector3(0, 0, -20), Vector2(60, 70), Color("3a3634"))
	plane(root, Vector3(0, 0.01, -20), Vector2(7, 70), Color("2a2828"))
	# buildings both sides, windows glowing, roofs on fire, smoke rising
	var parts := []
	var fire := []
	var smoke := []
	for side in [-1.0, 1.0]:
		for i in 7:
			var z := 2.0 - i * 6.5
			var h := rng.randf_range(5.0, 11.0)
			var x: float = side * rng.randf_range(7.0, 8.5)
			var w := rng.randf_range(4.0, 5.5)
			parts.append(box(Vector3(x, h * 0.5, z), Vector3(w, h, 5.0), Color("4a3e3a").lerp(Color("6a5a50"), rng.randf())))
			for r in int(h / 1.8):
				for c in 2:
					var lit := rng.randf() < 0.45
					var win := box(Vector3(x - side * (w * 0.5 + 0.02), 1.2 + r * 1.7, z - 1.2 + c * 2.4), Vector3(0.05, 0.9, 0.9), Color("ffa040") if lit else Color("1e1a1a"))
					if lit:
						fire.append(win)
					else:
						parts.append(win)
			if rng.randf() < 0.75:
				for f in 4:
					var fp := Vector3(x + rng.randf_range(-1.5, 1.5), h, z + rng.randf_range(-1.5, 1.5))
					var fh := rng.randf_range(1.2, 2.6)
					fire.append(GearBuilder.cone(fp, fp + Vector3(rng.randf_range(-0.3, 0.3), fh, 0), rng.randf_range(0.5, 0.9), Color("ff6a1a"), 7))
					fire.append(GearBuilder.cone(fp + Vector3(0, 0.05, 0.2), fp + Vector3(0, fh * 0.6, 0.2), rng.randf_range(0.3, 0.5), Color("ffd040"), 7))
				for k in 5:
					var sp := Vector3(x + rng.randf_range(-1, 1) + k * side * -0.4, h + 3.0 + k * 1.8, z + rng.randf_range(-1, 1))
					smoke.append(GearBuilder.ell(sp, Vector3.ONE * (1.4 + k * 0.5), Color("2a2224").lerp(Color("5a4a48"), rng.randf()), 9, 6))
	# wrecked car with fire on the road
	parts += [box(Vector3(-2.2, 0.55, -9), Vector3(1.9, 0.8, 3.6), Color("5a2a24")), box(Vector3(-2.2, 1.15, -9.3), Vector3(1.6, 0.6, 1.8), Color("3a2220"))]
	fire.append(GearBuilder.cone(Vector3(-2.2, 1.4, -9.2), Vector3(-2.0, 3.0, -9.2), 0.7, Color("ff6a1a"), 7))
	add(root, parts)
	add(root, fire, vmat(1.0, true))
	add(root, smoke)
	omni(root, Vector3(-2.2, 2.5, -8.5), Color("ff7a2a"), 2.0, 9)
	# the survivor running towards the camera, looking back in terror
	var run := spawn(root, scared(cast("clean"), 2), Vector3(-1.3, 0, 2.2), face_yaw(Vector3(-1.3, 0, 2.2), Vector3(0.6, 0, 9.0)))
	pose_run(run, 1.2)
	rot(run, "Head", Vector3(-0.05, 0.12, 0.06))
	# three infected chasing, growths bursting from their heads and bodies
	var spots := [Vector3(1.2, 0, -0.2), Vector3(3.1, 0, -1.6), Vector3(-0.2, 0, -2.8)]
	omni(root, Vector3(1.5, 3.5, 1.5), Color("ffc090"), 2.2, 9)
	for i in 3:
		var inf := spawn(root, cast("infected"), spots[i], face_yaw(spots[i], Vector3(0.6, 0, 9.0), rng.randf_range(-8, 8)))
		rot(inf, "ShoulderL", Vector3(-1.4 + rng.randf() * 0.3, 0, -0.1))
		rot(inf, "ShoulderR", Vector3(-1.2 - rng.randf() * 0.3, 0, 0.1))
		rot(inf, "Head", Vector3(-0.02, 0, rng.randf_range(-0.3, 0.3)))
		rot(inf, "Chest", Vector3(0.18, 0, 0))
		var hd: Node3D = inf.rig["Head"]
		var g := MeshInstance3D.new()
		var sg := -1.0 if i % 2 else 1.0
		g.mesh = GearBuilder._mesh(flesh(Vector3(sg * 0.55, 0.45, 0.2), 0.42, 12, Vector3(0.35, 0.35, 0.4)) + flesh(Vector3(-sg * 0.5, -0.6, 0.55), 0.2, 6, Vector3(0.2, 0.2, 0.1)))
		g.material_override = flesh_mat()
		hd.add_child(g)
		var b := MeshInstance3D.new()
		b.mesh = GearBuilder._mesh(flesh(Vector3(0, 0.45, 0.15), 0.22, 9, Vector3(0.25, 0.3, 0.2)))
		b.material_override = flesh_mat()
		inf.rig["Chest"].add_child(b)
		for hn in ["HandL", "HandR"]:
			var hm := MeshInstance3D.new()
			hm.mesh = GearBuilder._mesh(flesh(Vector3.ZERO, 0.12, 6, Vector3(0.08, 0.1, 0.08)))
			hm.material_override = flesh_mat()
			inf.rig[hn].add_child(hm)
	camera(root, Vector3(0.6, 2.05, 9.0), Vector3(0.4, 2.15, -5), 50)
