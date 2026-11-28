class_name FaceLayout
extends RefCounted
## Converts the integer adjustment steps stored in FeatureSettings into
## face-space transforms (head-local units; head is ~2 units tall).

const EYE := {"spacing": 0.30, "y": -0.08, "size": Vector2(0.44, 0.44)}
const BROW := {"spacing": 0.31, "y": 0.17, "size": Vector2(0.38, 0.19)}
const NOSE := {"y": -0.27, "size": Vector2(0.24, 0.24)}
const MOUTH := {"y": -0.53, "size": Vector2(0.44, 0.264)}
const GLASSES := {"y": -0.08, "size": Vector2(1.30, 0.49)}
const MUSTACHE := {"y": -0.42, "size": Vector2(0.52, 0.21)}
const BEARD := {"y": -0.62, "size": Vector2(1.8, 1.35)}
const CHEEKS := {"spacing": 0.47, "y": -0.30, "size": Vector2(0.34, 0.34)}
const MOLE := {"x": 0.34, "y": -0.46, "r": 0.028}

const STEP_Y := 0.028
const STEP_X := 0.022
const STEP_SPACING := 0.018
const STEP_SCALE := 0.07
const STEP_STRETCH := 0.07
const STEP_ROT := deg_to_rad(5.0)

static func scale_of(f: FeatureSettings) -> float:
	return 1.0 + STEP_SCALE * f.scale

static func size_of(base: Vector2, f: FeatureSettings) -> Vector2:
	var s := scale_of(f)
	return Vector2(base.x * s * (1.0 + STEP_STRETCH * f.stretch), base.y * s)

## (spacing or x, y, size.x, size.y)
static func paired(base: Dictionary, f: FeatureSettings) -> Vector4:
	var sz := size_of(base["size"], f)
	return Vector4(base["spacing"] + STEP_SPACING * f.spacing, base["y"] + STEP_Y * f.y, sz.x, sz.y)

static func single(base: Dictionary, f: FeatureSettings) -> Vector4:
	var sz := size_of(base["size"], f)
	return Vector4(STEP_X * f.x, base["y"] + STEP_Y * f.y, sz.x, sz.y)

static func rot_of(f: FeatureSettings) -> float:
	return STEP_ROT * f.rot

const STEP_ASYM_Y := 0.012
const STEP_ASYM_ROT := deg_to_rad(2.5)

## (dy, drot) applied to the mirrored (character's left) feature only.
static func asym_of(f: FeatureSettings) -> Vector2:
	return Vector2(STEP_ASYM_Y * f.asym, STEP_ASYM_ROT * f.asym)
