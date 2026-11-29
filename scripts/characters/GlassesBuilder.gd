class_name GlassesBuilder
extends RefCounted
## Real 3D glasses: tube frames, a bridge, temple arms and tinted lens panels,
## sitting just in front of the face (not painted on the skin).

const PX := 1.5 / 64.0   # glasses definitions use 64x24 "canvas pixels"

## Front surface z of the head at local (x, y): searches the head surface.
static func face_z(head: HeadShape, x: float, y: float) -> float:
	var t := acos(clampf(y / head.H, -1.0, 1.0)) / PI
	var best := 0.0
	var best_d := INF
	for i in 41:
		var th := (PI * 0.5) * i / 40.0
		var p := head.point(th, t)
		var dd := absf(p.x - absf(x))
		if dd < best_d:
			best_d = dd
			best = p.z
	return best

static func _lens_path(kind: String, cx: float, cy: float, rx: float, ry: float, n := 18) -> PackedVector2Array:
	var pts := PackedVector2Array()
	for i in n:
		var a := TAU * i / n
		var c := cos(a)
		var s := sin(a)
		if kind == "rect":
			# rounded rectangle via a superellipse
			c = signf(c) * pow(absf(c), 0.35)
			s = signf(s) * pow(absf(s), 0.35)
		pts.append(Vector2(cx + c * rx, cy + s * ry))
	return pts

## Returns {"frame": ArrayMesh, "lens": ArrayMesh} or {} for no glasses.
static func build(def: Dictionary, head: HeadShape, gx: float, gy: float, scale: float, stretch: float) -> Dictionary:
	var kind: String = def.get("kind", "none")
	if kind == "none":
		return {}
	var u := PX * scale
	var rx := float(def.get("rx", 10)) * u * stretch
	var ry := float(def.get("ry", 6.5)) * u
	var r := float(def.get("th", 1.4)) * u * 0.6
	var off := 0.05 + r
	var frame_parts := []
	var lens_verts := PackedVector3Array()
	var lens_idx := PackedInt32Array()
	var lens_centres := []
	# Lenses sit on a flat plane just in front of the most forward point of the
	# face they cover, so frames and lenses never cut into the curved head.
	var plane_z := face_z(head, 0.0, gy) + off * 0.6
	for sgn in [-1.0, 1.0]:
		var cx0: float = gx + sgn * 16.0 * u * stretch
		for p in _lens_path(kind, cx0, gy, rx * 1.15, ry * 1.15):
			plane_z = maxf(plane_z, face_z(head, p.x, p.y) + off)
	var lens_z := func(x: float) -> float:
		# very slight wrap so the glasses don't look like a flat card
		return plane_z - 0.04 * pow(absf(x - gx) / maxf(0.01, 16.0 * u * stretch + rx), 2.0)
	for sgn in [-1.0, 1.0]:
		var cx: float = gx + sgn * 16.0 * u * stretch
		var path2 := _lens_path(kind, cx, gy, rx, ry)
		var path := PackedVector3Array()
		var radii := PackedFloat32Array()
		for p in path2:
			path.append(Vector3(p.x, p.y, maxf(lens_z.call(p.x), face_z(head, p.x, p.y) + off)))
			radii.append(r)
		path.append(path[0])
		path.append(path[1])
		radii.append(r)
		radii.append(r)
		frame_parts.append(MeshKit.tube(path, radii, 5))
		# lens: triangle fan slightly behind the frame
		var base := lens_verts.size()
		var cz: float = maxf(lens_z.call(cx), face_z(head, cx, gy) + off) - r * 0.5
		lens_verts.append(Vector3(cx, gy, cz))
		for p in path2:
			lens_verts.append(Vector3(p.x, p.y, maxf(lens_z.call(p.x), face_z(head, p.x, p.y) + off) - r * 0.5))
		for i in path2.size():
			lens_idx.append_array([base, base + 1 + i, base + 1 + (i + 1) % path2.size()])
		lens_centres.append(Vector3(cx, gy, cz))
		# temple arm: from the outer edge back along the side of the head
		var ox: float = cx + sgn * rx
		var hw := head.half_width_at(gy) + 0.03
		var oz: float = maxf(lens_z.call(ox), face_z(head, ox, gy) + off)
		var side_x: float = maxf(absf(ox), hw)
		var arm := PackedVector3Array([
			Vector3(ox, gy + ry * 0.3, oz),
			Vector3(sgn * (side_x + 0.01), gy + ry * 0.3, maxf(oz - 0.15, face_z(head, hw * 0.98, gy) + off)),
			Vector3(sgn * (hw + 0.005), gy + ry * 0.2, -0.2)])
		frame_parts.append(MeshKit.tube(arm, PackedFloat32Array([r * 0.8, r * 0.8, r * 0.7]), 4))
	# bridge
	var bl := Vector3(gx - 16.0 * u * stretch + rx, gy + ry * 0.35, 0)
	var br := Vector3(gx + 16.0 * u * stretch - rx, gy + ry * 0.35, 0)
	var mid := Vector3(gx, gy + ry * 0.55, 0)
	var bridge := PackedVector3Array([
		Vector3(bl.x, bl.y, maxf(lens_z.call(bl.x), face_z(head, bl.x, bl.y) + off)),
		Vector3(mid.x, mid.y, maxf(plane_z, face_z(head, 0.0, mid.y) + off) + 0.01),
		Vector3(br.x, br.y, maxf(lens_z.call(br.x), face_z(head, br.x, br.y) + off))])
	frame_parts.append(MeshKit.tube(bridge, PackedFloat32Array([r * 0.8, r * 0.8, r * 0.8]), 4))
	var lens_mesh := MeshKit.indexed_to_mesh(lens_verts, lens_idx, PackedColorArray(), Vector3(gx, gy, -1.0))
	return {"frame": MeshKit.parts_to_mesh(frame_parts), "lens": lens_mesh}

static func lens_material(tint: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.albedo_color = Color(0.6, 0.82, 0.95, minf(tint, 0.12)) if tint < 0.6 else Color(0.06, 0.06, 0.1, tint)
	return m
