class_name GameState
extends RefCounted
## Homestead save data, save slots and autosave settings.
##   user://game/auto.json      autosave
##   user://game/slot1..3.json  manual saves
##   user://game/settings.json  {enabled, minutes, on_door, on_build}
## A state: {v, player, where, pos:[x,z] (tiles), dir, placed:{outside:[..], inside:[..]},
##           storage:{house:{id:n}, settlement:{id:n}}, playTime, savedAt}

const DIR := "user://game/"
const SLOTS := 3

static func _ensure() -> void:
	if not DirAccess.dir_exists_absolute(DIR):
		DirAccess.make_dir_recursive_absolute(DIR)

static func path_of(slot: String) -> String:
	return DIR + slot + ".json"   # "auto", "slot1"...

static func new_state(uid: String) -> Dictionary:
	var D := WorldBuilder.data()
	var CAB: Dictionary = D["outside"]["cabin"]
	var S: Dictionary = D["start"]
	return {"v": 1, "player": uid, "where": "outside",
		"pos": [float(CAB["x"]) + float(CAB["door_x"]), float(CAB["z"]) + float(CAB["d"]) + 0.9], "dir": 0.0,
		"placed": {"outside": S["outside"].duplicate(true), "inside": S["inside"].duplicate(true)},
		"storage": S["storage"].duplicate(true), "playTime": 0.0, "savedAt": 0}

static func save_slot(slot: String, state: Dictionary) -> bool:
	_ensure()
	state["savedAt"] = int(Time.get_unix_time_from_system())
	return CharacterSaveManager.write_json(path_of(slot), state)

static func load_slot(slot: String) -> Dictionary:
	var p := path_of(slot)
	if not FileAccess.file_exists(p):
		return {}
	var j: Variant = JSON.parse_string(FileAccess.get_file_as_string(p))
	if not (j is Dictionary):
		return {}
	var s: Dictionary = j
	# JSON numbers come back as floats: tidy the grid fields
	for where in ["outside", "inside"]:
		for o in s["placed"][where]:
			o["x"] = int(o["x"])
			o["z"] = int(o["z"])
			o["rot"] = int(o["rot"])
	for st in ["house", "settlement"]:
		for k in s["storage"][st].keys():
			s["storage"][st][k] = int(s["storage"][st][k])
	return s

static func delete_slot(slot: String) -> void:
	if FileAccess.file_exists(path_of(slot)):
		DirAccess.remove_absolute(path_of(slot))

static func settings() -> Dictionary:
	var d: Dictionary = WorldBuilder.data().get("autosave_defaults", {}).duplicate()
	if FileAccess.file_exists(path_of("settings")):
		var j: Variant = JSON.parse_string(FileAccess.get_file_as_string(path_of("settings")))
		if j is Dictionary:
			d.merge(j, true)
	d["minutes"] = int(d.get("minutes", 5))
	return d

static func save_settings(s: Dictionary) -> void:
	_ensure()
	CharacterSaveManager.write_json(path_of("settings"), s)
