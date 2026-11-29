class_name MaskBuilder
extends RefCounted
## Real 3D face masks: a rigid shell that sits in front of the face (it does
## not wrap round the head), with a sculpted nose, eye holes where the
## character's own eyes are, and a thin strap. The painted design is a list of
## drawing ops in accessories.json "masks", drawn in the shell's UV space
## (64x64: x across the face, y from forehead to chin).

const TOP := 0.44          # forehead edge (head-local y)
const BOTTOM_K := 0.93     # chin edge = -H * BOTTOM_K
const WIDTH_K := 0.9       # shell half width = head half width * WIDTH_K
const COLS := 22
const ROWS := 26
const STRAP := Color("2a2220")
const OFF := 0.1           # gap between the face and the shell

static var _tex_cache := {}

static func bottom(head: HeadShape) -> float:
	return -head.H * BOTTOM_K

static func half_w(head: HeadShape, y: float) -> float:
	return head.half_width_at(y) * WIDTH_K

## Face-space point -> mask UV (0..1).
static func uv_of(head: HeadShape, x: float, y: float) -> Vector2:
	return Vector2((x / half_w(head, y) + 1.0) * 0.5, (TOP - y) / (TOP - bottom(head)))

## {"shell": ArrayMesh, "strap": ArrayMesh}
static func build(head: HeadShape, nose_y: float, eye_y: float) -> Dictionary:
	var grid := []
	var bot := bottom(head)
	for j in ROWS + 1:
		var row := []
		var y := lerpf(TOP, bot, float(j) / ROWS)
		var hw := half_w(head, y)
		for i in COLS + 1:
			var u := float(i) / COLS
			var x := (u * 2.0 - 1.0) * hw
			var z := GlassesBuilder.face_z(head, x, y) + OFF
			# a rigid mask is flatter than the face: pull the sides forward a bit
			z += 0.05 * pow(absf(u * 2.0 - 1.0), 2.0)
			# sculpted nose
			z += 0.09 * exp(-pow(x / 0.1, 2.0) - pow((y - nose_y) / 0.13, 2.0))
			row.append(Vector3(x, y, z))
		grid.append(row)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for j in ROWS + 1:
		for i in COLS + 1:
			var p: Vector3 = grid[j][i]
			var dx: Vector3 = grid[j][mini(i + 1, COLS)] - grid[j][maxi(i - 1, 0)]
			var dy: Vector3 = grid[maxi(j - 1, 0)][i] - grid[mini(j + 1, ROWS)][i]
			var n := dx.cross(dy).normalized()
			if n.z < 0.0:
				n = -n
			st.set_normal(n)
			st.set_uv(Vector2(float(i) / COLS, float(j) / ROWS))
			st.add_vertex(p)
	for j in ROWS:
		for i in COLS:
			var a := j * (COLS + 1) + i
			var b := a + 1
			var c := a + COLS + 1
			var d := c + 1
			st.add_index(a); st.add_index(b); st.add_index(c)
			st.add_index(b); st.add_index(d); st.add_index(c)
	var shell := st.commit()
	# two straps from the shell's edges round the back of the head, sitting
	# over the hair so they stay visible
	var straps := []
	for si in 2:
		var sy: float = eye_y + 0.02 if si == 0 else lerpf(eye_y, nose_y, 0.5) - 0.28
		var out_k := 1.2 if si == 0 else 1.1  # the top strap rides over the hair
		var t := acos(clampf(sy / head.H, -1.0, 1.0)) / PI
		var hw := half_w(head, sy)
		var edge_z := GlassesBuilder.face_z(head, hw, sy) + OFF + 0.05
		var th0 := asin(clampf(hw / maxf(0.01, head.half_width_at(sy)), 0.0, 1.0)) + 0.12
		var path := PackedVector3Array([Vector3(hw - 0.01, sy, edge_z - 0.01)])
		for k in 13:
			var th := lerpf(th0, TAU - th0, k / 12.0)
			var hp := head.point(th, t)
			path.append(Vector3(hp.x * out_k, sy, hp.z * out_k))
		path.append(Vector3(-hw + 0.01, sy, edge_z - 0.01))
		var radii := PackedFloat32Array()
		for k in path.size():
			radii.append(0.034)
		straps.append(MeshKit.tube(path, radii, 6, PackedColorArray(), 0.0))
	return {"shell": shell, "strap": MeshKit.parts_to_mesh(straps)}

## Mask texture: the painted design plus see-through eye holes with a dark rim.
## holes: [Vector4(u, v, ru, rv)] in UV units.
static func texture(def: Dictionary, color: Color, holes: Array) -> ImageTexture:
	var key := "%s|%s|%s" % [def.get("id", ""), color.to_html(), str(holes)]
	if _tex_cache.has(key):
		return _tex_cache[key]
	var cv := image(def, color, holes)
	var img := cv.img
	img.generate_mipmaps()
	var tex := ImageTexture.create_from_image(img)
	_tex_cache[key] = tex
	return tex

static func image(def: Dictionary, color: Color, holes: Array) -> PixelCanvas:
	var cv := PixelCanvas.new(64, 64, Color(0, 0, 0, 0), 4)
	OpsPainter.paint(cv, def.get("ops", []), OpsPainter.palette(color, color, color))
	var rim := Color(0.1, 0.08, 0.08)
	for h in holes:
		var c := Vector2(h.x * 64.0, h.y * 64.0)
		var r := Vector2(h.z * 64.0, h.w * 64.0)
		for Y in cv.H:
			for X in cv.W:
				var p := Vector2((X + 0.5) / cv.s, (Y + 0.5) / cv.s)
				var e := ((p - c) / r).length()
				if e <= 1.0:
					cv.img.set_pixel(X, Y, Color(0, 0, 0, 0))
				elif e <= 1.0 + 1.3 / minf(r.x, r.y):
					cv.hpx(X, Y, rim)
	return cv

## Eye holes for a character: one per eye, sized from the eye settings.
static func holes_for(head: HeadShape, data: CharacterData) -> Array:
	var e := data.f("eyes")
	var xf := FaceLayout.paired(FaceLayout.EYE, e)
	var out := []
	var span := TOP - bottom(head)
	for sgn in [-1.0, 1.0]:
		var ey: float = xf.y + (FaceLayout.asym_of(e).x if sgn > 0.0 else 0.0)
		var uv := uv_of(head, sgn * xf.x, ey)
		var hw := half_w(head, ey)
		out.append(Vector4(snappedf(uv.x, 0.001), snappedf(uv.y, 0.001), snappedf(xf.z * 0.3 / (2.0 * hw), 0.001), snappedf(xf.w * 0.22 / span, 0.001)))
	return out

## Icon: the mask warped onto the classic head outline, on a skin face.
static func icon_image(def: Dictionary, color: Color, skin: Color) -> Image:
	var head := HeadShape.get_shape("head_classic")
	var holes := [Vector4(0.31, 0.32, 0.11, 0.06), Vector4(0.69, 0.32, 0.11, 0.06)]
	var src := image(def, color, holes)
	var out := PixelCanvas.new(64, 64, Color(0, 0, 0, 0), 2)
	for Y in out.H:
		for X in out.W:
			var p := Vector2((X + 0.5) / out.s, (Y + 0.5) / out.s)
			var x := (p.x - 32.0) / 30.0
			var y := 1.0 - p.y / 30.0
			if absf(y) > head.H or absf(x) > head.half_width_at(y):
				continue
			var c := skin
			var uv := uv_of(head, x, y)
			if uv.x >= 0.0 and uv.x <= 1.0 and uv.y >= 0.0 and uv.y <= 1.0:
				var m := src.img.get_pixel(clampi(int(uv.x * src.W), 0, src.W - 1), clampi(int(uv.y * src.H), 0, src.H - 1))
				c = c.lerp(Color(m.r, m.g, m.b), m.a)
				if m.a < 0.5 and uv.y < 0.45:
					c = Color(0.1, 0.08, 0.08)
			out.hpx(X, Y, c)
	return out.img
