class_name CharacterSaveManager
extends RefCounted
## JSON persistence for characters.
##   user://characters/<uid>.json   saved library
##   user://characters/<uid>.png    preview thumbnail
##   user://autosave.json           work-in-progress (written on every edit)

const DIR := "user://characters/"
const AUTOSAVE := "user://autosave.json"

static func _ensure_dir() -> void:
	if not DirAccess.dir_exists_absolute(DIR):
		DirAccess.make_dir_recursive_absolute(DIR)

static func write_json(path: String, d: Dictionary) -> bool:
	var tmp := path + ".tmp"
	var f := FileAccess.open(tmp, FileAccess.WRITE)
	if f == null:
		push_error("SaveManager: cannot write " + path)
		return false
	f.store_string(JSON.stringify(d, "\t"))
	f.close()
	# atomic-ish replace so a crash never leaves a half-written file
	if FileAccess.file_exists(path):
		DirAccess.remove_absolute(path)
	return DirAccess.rename_absolute(tmp, path) == OK

static func load_file(path: String) -> CharacterData:
	if not FileAccess.file_exists(path):
		return null
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		return null
	var parsed = JSON.parse_string(f.get_as_text())
	if typeof(parsed) != TYPE_DICTIONARY:
		push_warning("SaveManager: corrupt file " + path)
		return null
	return CharacterData.from_dict(parsed)

static func save_character(data: CharacterData, thumbnail: Image = null) -> bool:
	_ensure_dir()
	data.modified = int(Time.get_unix_time_from_system())
	var ok := write_json(DIR + data.uid + ".json", data.to_dict())
	if ok and thumbnail:
		thumbnail.save_png(DIR + data.uid + ".png")
	return ok

static func delete_character(uid: String) -> void:
	for ext in [".json", ".png"]:
		if FileAccess.file_exists(DIR + uid + ext):
			DirAccess.remove_absolute(DIR + uid + ext)

## Returns Array of {uid, name, modified, path, thumb (Texture2D or null)}, newest first.
static func list_saved() -> Array:
	_ensure_dir()
	var out := []
	var da := DirAccess.open(DIR)
	if da == null:
		return out
	for fn in da.get_files():
		if not fn.ends_with(".json"):
			continue
		var d := load_file(DIR + fn)
		if d == null:
			continue
		var thumb: Texture2D = null
		var png := DIR + d.uid + ".png"
		if FileAccess.file_exists(png):
			var img := Image.load_from_file(png)
			if img:
				thumb = ImageTexture.create_from_image(img)
		out.append({"uid": d.uid, "name": d.character_name, "modified": d.modified, "path": DIR + fn, "thumb": thumb})
	out.sort_custom(func(a, b): return a.modified > b.modified)
	return out

static func autosave(data: CharacterData) -> void:
	write_json(AUTOSAVE, data.to_dict())

static func load_autosave() -> CharacterData:
	return load_file(AUTOSAVE)
