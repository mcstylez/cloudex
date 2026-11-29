class_name FeatureDB
extends RefCounted
## Static feature database: loads every feature definition and palette from res://data.
## Features are addressed by stable string IDs (never by grid position), so saved
## characters survive reordering or additions to the libraries.

const DEF_DIR := "res://data/feature_definitions/"
const PALETTE_FILE := "res://data/palettes/palettes.json"

## category -> { "default": id, "canvas": [w,h], "items": Array, "index": {id: item} }
static var _libs: Dictionary = {}
static var palettes: Dictionary = {}
static var traits_meta: Dictionary = {}
static var _loaded := false

static func _ensure() -> void:
	if not _loaded:
		_loaded = true
		_load_all()

static func _load_all() -> void:
	for f in ["head_shapes", "eyes", "eyebrows", "noses", "mouths", "hairstyles"]:
		var d: Dictionary = _read_json(DEF_DIR + f + ".json")
		_register(f, d)
	for multi in ["accessories.json", "clothing.json"]:
		var acc: Dictionary = _read_json(DEF_DIR + multi)
		for k in acc.keys():
			_register(k, acc[k])
	palettes = _read_json(PALETTE_FILE)
	traits_meta = _read_json(DEF_DIR + "traits.json")
	_register("traits", traits_meta)

static func _register(cat: String, d: Dictionary) -> void:
	var idx := {}
	for it in d.get("items", []):
		idx[it["id"]] = it
	_libs[cat] = {
		"default": d.get("default", ""),
		"canvas": d.get("canvas", [32, 32]),
		"items": d.get("items", []),
		"index": idx,
	}

static func _read_json(path: String) -> Dictionary:
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		push_error("FeatureLibrary: cannot open %s" % path)
		return {}
	var parsed = JSON.parse_string(f.get_as_text())
	if typeof(parsed) != TYPE_DICTIONARY:
		push_error("FeatureLibrary: invalid JSON in %s" % path)
		return {}
	return parsed

static func items(cat: String) -> Array:
	_ensure()
	return _libs.get(cat, {}).get("items", [])

static func ids(cat: String) -> PackedStringArray:
	_ensure()
	var out := PackedStringArray()
	for it in items(cat):
		out.append(it["id"])
	return out

static func get_def(cat: String, id: String) -> Dictionary:
	_ensure()
	var lib: Dictionary = _libs.get(cat, {})
	var idx: Dictionary = lib.get("index", {})
	if idx.has(id):
		return idx[id]
	return idx.get(lib.get("default", ""), {})

static func has_id(cat: String, id: String) -> bool:
	_ensure()
	return _libs.get(cat, {}).get("index", {}).has(id)

static func default_id(cat: String) -> String:
	_ensure()
	return _libs.get(cat, {}).get("default", "")

static func canvas_size(cat: String) -> Vector2i:
	_ensure()
	var c: Array = _libs.get(cat, {}).get("canvas", [32, 32])
	return Vector2i(int(c[0]), int(c[1]))

static func palette(name: String) -> PackedColorArray:
	_ensure()
	var out := PackedColorArray()
	for h in palettes.get(name, []):
		out.append(Color.html(h))
	return out

static func palette_hex(name: String) -> PackedStringArray:
	_ensure()
	return PackedStringArray(palettes.get(name, []))

static func traits() -> Dictionary:
	_ensure()
	return traits_meta
