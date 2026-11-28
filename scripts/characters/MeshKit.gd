class_name MeshKit
extends RefCounted
## Low-poly procedural mesh helpers. All meshes get smooth normals over a
## deliberately coarse vertex grid: silhouettes stay faceted while the shading
## stays soft, like early handheld 3D.

## If true, triangles are reoriented so their normal points away from `center`.
static func indexed_to_mesh(verts: PackedVector3Array, idx: PackedInt32Array, colors := PackedColorArray(), center = null, uvs := PackedVector2Array()) -> ArrayMesh:
	var cen: Vector3 = Vector3.ZERO
	var orient := center != null
	if orient:
		cen = center
	var normals := PackedVector3Array()
	normals.resize(verts.size())
	var out_idx := PackedInt32Array()
	out_idx.resize(idx.size())
	for i in range(0, idx.size(), 3):
		var a := idx[i]
		var b := idx[i + 1]
		var c := idx[i + 2]
		var n := (verts[b] - verts[a]).cross(verts[c] - verts[a])
		if orient:
			var fc := (verts[a] + verts[b] + verts[c]) / 3.0
			if n.dot(fc - cen) < 0.0:
				var tmp := b
				b = c
				c = tmp
				n = -n
		# Godot treats clockwise triangles as front-facing
		out_idx[i] = a
		out_idx[i + 1] = c
		out_idx[i + 2] = b
		normals[a] += n
		normals[b] += n
		normals[c] += n
	for i in normals.size():
		if normals[i].length_squared() > 1e-12:
			normals[i] = normals[i].normalized()
		else:
			normals[i] = Vector3.UP
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_INDEX] = out_idx
	if colors.size() == verts.size():
		arrays[Mesh.ARRAY_COLOR] = colors
	if uvs.size() == verts.size():
		arrays[Mesh.ARRAY_TEX_UV] = uvs
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return m

## Grid helper: rows x cols vertices, wraps around horizontally.
static func grid_indices(rows: int, cols: int, wrap := true) -> PackedInt32Array:
	var idx := PackedInt32Array()
	var cmax := cols if wrap else cols - 1
	for r in range(rows - 1):
		for c in range(cmax):
			var a := r * cols + c
			var b := r * cols + (c + 1) % cols
			var d := (r + 1) * cols + c
			var e := (r + 1) * cols + (c + 1) % cols
			idx.append_array([a, b, d, b, e, d])
	return idx

## Lathe around the Y axis. profile = Array of Vector2(radius, y). Elliptical via sx/sz.
static func lathe(profile: Array, sides: int, sx := 1.0, sz := 1.0, z_offset_fn := Callable()) -> ArrayMesh:
	var verts := PackedVector3Array()
	for p in profile:
		for s in sides:
			var a := TAU * float(s) / sides
			var v := Vector3(sin(a) * p.x * sx, p.y, cos(a) * p.x * sz)
			if z_offset_fn.is_valid():
				v = z_offset_fn.call(v, a)
			verts.append(v)
	var idx := grid_indices(profile.size(), sides)
	var cy := 0.0
	for p in profile:
		cy += p.y
	cy /= profile.size()
	return indexed_to_mesh(verts, idx, PackedColorArray(), Vector3(0, cy, 0))

static func ellipsoid(r: Vector3, seg := 10, rings := 7, squash_bottom := 1.0) -> ArrayMesh:
	var verts := PackedVector3Array()
	for i in range(rings + 1):
		var phi := PI * float(i) / rings
		var y := cos(phi)
		if y < 0.0:
			y *= squash_bottom
		for s in seg:
			var a := TAU * float(s) / seg
			verts.append(Vector3(sin(phi) * sin(a) * r.x, y * r.y, sin(phi) * cos(a) * r.z))
	return indexed_to_mesh(verts, grid_indices(rings + 1, seg), PackedColorArray(), Vector3.ZERO)

## Tube along a path of points with per-point radius; closed with pointed/rounded caps.
static func tube(path: PackedVector3Array, radii: PackedFloat32Array, sides := 6, colors := PackedColorArray(), twist := 0.0) -> Dictionary:
	var verts := PackedVector3Array()
	var cols := PackedColorArray()
	var vc := PackedVector3Array()
	var n := path.size()
	var prev_side := Vector3.RIGHT
	for i in n:
		var fwd: Vector3
		if i == 0:
			fwd = (path[1] - path[0]).normalized()
		elif i == n - 1:
			fwd = (path[i] - path[i - 1]).normalized()
		else:
			fwd = (path[i + 1] - path[i - 1]).normalized()
		var side := prev_side - fwd * prev_side.dot(fwd)
		if side.length_squared() < 1e-6:
			side = fwd.cross(Vector3.FORWARD)
		side = side.normalized()
		prev_side = side
		var up := fwd.cross(side).normalized()
		for s in sides:
			var a := TAU * float(s) / sides + twist * i
			verts.append(path[i] + (side * cos(a) + up * sin(a)) * radii[i])
			vc.append(path[i])
			if colors.size() == n:
				cols.append(colors[i])
	# end caps (fan to the path end points)
	var idx := grid_indices(n, sides)
	var c0 := verts.size()
	verts.append(path[0] - (path[1] - path[0]).normalized() * radii[0] * 0.6)
	vc.append(path[0])
	var c1 := verts.size()
	verts.append(path[n - 1] + (path[n - 1] - path[n - 2]).normalized() * radii[n - 1] * 0.6)
	vc.append(path[n - 1])
	if colors.size() == n:
		cols.append(colors[0])
		cols.append(colors[n - 1])
	for s in sides:
		idx.append_array([c0, s, (s + 1) % sides])
		idx.append_array([c1, (n - 1) * sides + s, (n - 1) * sides + (s + 1) % sides])
	return {"verts": verts, "idx": idx, "colors": cols, "vcenters": vc}

static func merge(parts: Array) -> Dictionary:
	## parts = Array of {"verts","idx","colors"}
	var verts := PackedVector3Array()
	var idx := PackedInt32Array()
	var cols := PackedColorArray()
	for p in parts:
		var base := verts.size()
		verts.append_array(p["verts"])
		for i in p["idx"]:
			idx.append(i + base)
		if p.has("colors") and p["colors"].size() == p["verts"].size():
			cols.append_array(p["colors"])
		else:
			for i in p["verts"].size():
				cols.append(Color.WHITE)
	return {"verts": verts, "idx": idx, "colors": cols}

## Like indexed_to_mesh but each part is oriented against its own centre.
static func parts_to_mesh(parts: Array) -> ArrayMesh:
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var cols := PackedColorArray()
	var idx := PackedInt32Array()
	for p in parts:
		var base := verts.size()
		var pv: PackedVector3Array = p["verts"]
		var pi: PackedInt32Array = p["idx"]
		var cen: Vector3 = p.get("center", Vector3.ZERO)
		var vcs: PackedVector3Array = p.get("vcenters", PackedVector3Array())
		var use_vc := vcs.size() == pv.size()
		var pn := PackedVector3Array()
		pn.resize(pv.size())
		var oi := PackedInt32Array()
		for i in range(0, pi.size(), 3):
			var a := pi[i]
			var b := pi[i + 1]
			var c := pi[i + 2]
			var n := (pv[b] - pv[a]).cross(pv[c] - pv[a])
			var fc := (pv[a] + pv[b] + pv[c]) / 3.0
			var cc := cen
			if use_vc:
				cc = (vcs[a] + vcs[b] + vcs[c]) / 3.0
			if n.dot(fc - cc) < 0.0:
				var tmp := b
				b = c
				c = tmp
				n = -n
			oi.append_array([a + base, c + base, b + base])
			pn[a] += n
			pn[b] += n
			pn[c] += n
		for i in pn.size():
			pn[i] = pn[i].normalized() if pn[i].length_squared() > 1e-12 else Vector3.UP
		verts.append_array(pv)
		normals.append_array(pn)
		idx.append_array(oi)
		var pc: PackedColorArray = p.get("colors", PackedColorArray())
		if pc.size() == pv.size():
			cols.append_array(pc)
		else:
			for i in pv.size():
				cols.append(Color.WHITE)
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_COLOR] = cols
	arrays[Mesh.ARRAY_INDEX] = idx
	var m := ArrayMesh.new()
	if verts.size() > 0:
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return m

## Lathe with UVs for pixel-art clothing textures. u wraps around the body with
## the seam at the back (front = u 0.5); v runs top (0) to bottom (1).
## The seam column is duplicated and its normals averaged so shading stays smooth.
static func lathe_uv(profile: Array, sides: int, sx := 1.0, sz := 1.0) -> ArrayMesh:
	var verts := PackedVector3Array()
	var uvs := PackedVector2Array()
	var ymin := INF
	var ymax := -INF
	for p in profile:
		ymin = minf(ymin, p.y)
		ymax = maxf(ymax, p.y)
	var cols := sides + 1
	for p in profile:
		for s in cols:
			var a := TAU * float(s) / sides + PI
			verts.append(Vector3(sin(a) * p.x * sx, p.y, cos(a) * p.x * sz))
			uvs.append(Vector2(float(s) / sides, 1.0 - (p.y - ymin) / maxf(0.001, ymax - ymin)))
	var idx := grid_indices(profile.size(), cols, false)
	var cy := (ymin + ymax) * 0.5
	var m := indexed_to_mesh(verts, idx, PackedColorArray(), Vector3(0, cy, 0), uvs)
	# average normals across the seam
	var arr := m.surface_get_arrays(0)
	var nrm: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
	for r in profile.size():
		var a := r * cols
		var b := r * cols + sides
		var n := (nrm[a] + nrm[b]).normalized()
		nrm[a] = n
		nrm[b] = n
	arr[Mesh.ARRAY_NORMAL] = nrm
	var out := ArrayMesh.new()
	out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return out
