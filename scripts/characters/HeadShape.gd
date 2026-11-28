class_name HeadShape
extends RefCounted
## Parametric head surface shared by the head mesh, the hair builder (so every
## hairstyle fits every head) and the icon renderer.
##
## Surface parameterisation: theta (around, 0 = facing +Z / front, +PI/2 = +X)
## and t (0 = crown, 1 = chin). Local space: head centre at origin, y in [-H, H].

var def: Dictionary
var fw: float
var cw: float
var jw: float
var chw: float
var chin: float
var W: float
var H: float
var depth: float
const FRONT_EXP := 2.7  # >2 flattens the face plane
const BACK_EXP := 2.15

static var _cache := {}

static func get_shape(id: String) -> HeadShape:
	if _cache.has(id):
		return _cache[id]
	var s := HeadShape.new(FeatureDB.get_def("head_shapes", id))
	_cache[id] = s
	return s

func _init(d: Dictionary) -> void:
	def = d
	fw = float(d.get("fw", 0.95))
	cw = float(d.get("cw", 0.93))
	jw = float(d.get("jw", 0.78))
	chw = float(d.get("chw", 0.5))
	chin = float(d.get("chin", 0.6))
	W = float(d.get("W", 0.95))
	H = float(d.get("H", 1.0))
	depth = float(d.get("depth", 0.92))

static func _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
	var t2 := t * t
	var t3 := t2 * t
	return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)

## Normalised half-width of the front silhouette at normalised height y in [-1, 1].
func profile(y: float) -> float:
	if y >= 0.40:
		var e := (y - 0.40) / 0.60
		return fw * sqrt(maxf(0.0, 1.0 - e * e))
	if y <= -0.62:
		var e2 := (-0.62 - y) / 0.38
		return chw * pow(maxf(0.0, 1.0 - e2 * e2), chin)
	# Catmull-Rom through forehead -> cheek -> jaw -> chin-start
	var ys := [0.40, 0.02, -0.32, -0.62]
	var ws := [fw, cw, jw, chw]
	var ghost0 := fw
	var ghost3 := chw * 0.75
	var seg := 0
	if y < ys[1]:
		seg = 1
	if y < ys[2]:
		seg = 2
	var t: float = (ys[seg] - y) / (ys[seg] - ys[seg + 1])
	var p0: float = ghost0 if seg == 0 else ws[seg - 1]
	var p3: float = ghost3 if seg == 2 else ws[seg + 2]
	return _catmull(p0, ws[seg], ws[seg + 1], p3, t)

static func _sexp(v: float, e: float) -> float:
	return signf(v) * pow(absf(v), 2.0 / e)

func point(theta: float, t: float) -> Vector3:
	var ny := cos(clampf(t, 0.0, 1.0) * PI)
	var w := profile(ny) * W
	var c := cos(theta)
	var s := sin(theta)
	var e := FRONT_EXP if c > 0.0 else BACK_EXP
	# keep the lower face from collapsing in depth (pointed chins stay forward)
	var wd := w
	if ny < 0.0:
		wd = lerpf(w, sqrt(maxf(0.0, w) * cw * W), 0.55 * smoothstep(0.0, -0.6, ny))
	var d := wd * depth * (0.93 if c > 0.0 else 1.04)
	return Vector3(w * _sexp(s, e), ny * H, d * _sexp(c, e))

func normal(theta: float, t: float) -> Vector3:
	var eps := 0.004
	var tt := clampf(t, eps, 1.0 - eps)
	var du := point(theta + eps, tt) - point(theta - eps, tt)
	var dv := point(theta, tt + eps) - point(theta, tt - eps)
	var n := dv.cross(du)
	if n.length_squared() < 1e-10:
		return Vector3.UP if t < 0.5 else Vector3.DOWN
	n = n.normalized()
	# make sure it points outward
	var p := point(theta, tt)
	if n.dot(p) < 0.0:
		n = -n
	return n

## Approx. t at which the head is widest (hair hangs vertically below it).
func hang_t() -> float:
	return 0.47

## Front-view half width at a local y (for placing ears/accessories).
func half_width_at(local_y: float) -> float:
	return profile(clampf(local_y / H, -1.0, 1.0)) * W

func build_mesh(segments := 16, rings := 12) -> ArrayMesh:
	var verts := PackedVector3Array()
	var idx := PackedInt32Array()
	for r in range(rings + 1):
		var t := float(r) / rings
		for s in range(segments):
			var th := TAU * float(s) / segments
			verts.append(point(th, t))
	for r in range(rings):
		for s in range(segments):
			var a := r * segments + s
			var b := r * segments + (s + 1) % segments
			var c2 := (r + 1) * segments + s
			var d := (r + 1) * segments + (s + 1) % segments
			idx.append_array([a, b, c2, b, d, c2])
	return MeshKit.indexed_to_mesh(verts, idx)
