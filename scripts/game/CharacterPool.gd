class_name CharacterPool
extends RefCounted
## Which saved characters are on the field, and who the player chose.
## Every character on the field belongs to the game's character pool
## (CharacterPool.pool()). Saved characters are unlimited; each one is either
## on the field or back in the saves.
##   user://pool.json  {"off_field": [uid...], "player": uid}
## New and older characters are on the field unless sent back to the saves.

const FILE := "user://pool.json"
static var _d := {}

static func _state() -> Dictionary:
	if _d.is_empty():
		_d = {"off_field": [], "player": ""}
		if FileAccess.file_exists(FILE):
			var j: Variant = JSON.parse_string(FileAccess.get_file_as_string(FILE))
			if j is Dictionary:
				_d["off_field"] = Array(j.get("off_field", []))
				_d["player"] = String(j.get("player", ""))
	return _d

static func _save() -> void:
	CharacterSaveManager.write_json(FILE, _state())

static func on_field(uid: String) -> bool:
	return not _state()["off_field"].has(uid)

static func set_on_field(uid: String, on: bool) -> void:
	var off: Array = _state()["off_field"]
	if on:
		off.erase(uid)
	elif not off.has(uid):
		off.append(uid)
		if player_uid() == uid:  # the player always stays in the pool
			_state()["player"] = ""
	_save()

static func player_uid() -> String:
	return _state()["player"]

static func set_player(uid: String) -> void:
	_state()["player"] = uid
	set_on_field(uid, true)

## Forget a deleted character.
static func forget(uid: String) -> void:
	_state()["off_field"].erase(uid)
	if player_uid() == uid:
		_state()["player"] = ""
	_save()

## Saved-character entries (see CharacterSaveManager.list_saved) on the field.
static func field_entries() -> Array:
	return CharacterSaveManager.list_saved().filter(func(e): return on_field(e["uid"]))

## The game's character pool: everyone on the field.
static func pool() -> Array:
	var out := []
	for e in field_entries():
		var d := CharacterSaveManager.load_file(e["path"])
		if d:
			out.append(d)
	return out

## Case-insensitive search over names and trait names. Entries need "path".
static func search(entries: Array, query: String) -> Array:
	var q := query.strip_edges().to_lower()
	if q == "":
		return entries
	return entries.filter(func(e):
		if String(e["name"]).to_lower().contains(q):
			return true
		var d := CharacterSaveManager.load_file(e["path"])
		if d:
			for t in d.traits:
				if t != "" and String(TraitSystem.def(t).get("name", "")).to_lower().contains(q):
					return true
		return false)
