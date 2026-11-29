class_name Settlement
extends RefCounted
## Who lives in your settlement. A framework for later content: join() adds a
## resident (they pop up in the Oral app with a badge and an alert), leave()
## removes them; each resident keeps relations and missions. Everything lives
## in the game state (state["settlement"]) so it is saved with the game.
##   Settlement.join(state, uid, "Settler")          -> true if they moved in
##   Settlement.relate(state, a, b, 10)              -> friendship goes up
##   Settlement.add_mission(state, uid, {"id": "x", "title": "Gather wood"})
##   Settlement.finish_mission(state, uid, "x", true)

static var listeners: Array[Callable] = []   # func(event: String, uid: String)

static func day(state: Dictionary) -> int:
	return 1 + int(float(state.get("playTime", 0.0)) / 1200.0)   # a day is 20 minutes of play

static func record(uid: String, role: String, joined: int) -> Dictionary:
	return {"uid": uid, "role": role, "joined": joined, "relations": {}, "missions": {"active": [], "completed": [], "failed": []}, "where": "outside", "activity": ""}

static func _char(uid: String) -> CharacterData:
	return CharacterSaveManager.load_file(CharacterSaveManager.DIR + uid + ".json")

static func ensure(state: Dictionary) -> Dictionary:
	if not state.has("settlement"):
		var d := _char(String(state["player"]))
		var nm := d.character_name if d and d.character_name != "" else "Someone"
		state["settlement"] = {"residents": [record(String(state["player"]), "Founder", 1)], "log": [{"day": 1, "text": nm + " founded the settlement."}], "unseen": []}
	return state["settlement"]

static func find(state: Dictionary, uid: String) -> Dictionary:
	for r in ensure(state)["residents"]:
		if r["uid"] == uid:
			return r
	return {}

## Residents whose character still exists, with their CharacterData under "data".
static func residents(state: Dictionary) -> Array:
	var out := []
	for r in ensure(state)["residents"]:
		var d := _char(String(r["uid"]))
		if d:
			var x: Dictionary = r.duplicate()
			x["data"] = d
			out.append(x)
	return out

static func join(state: Dictionary, uid: String, role := "Settler", note := "") -> bool:
	var S := ensure(state)
	if not find(state, uid).is_empty():
		return false
	var d := _char(uid)
	if d == null:
		return false
	var dd := day(state)
	S["residents"].append(record(uid, role, dd))
	S["log"].append({"day": dd, "text": note if note != "" else (d.character_name if d.character_name != "" else "Someone") + " moved into the settlement."})
	S["unseen"].append(uid)
	for f in listeners:
		f.call("join", uid)
	return true

static func leave(state: Dictionary, uid: String, note := "") -> bool:
	var S := ensure(state)
	var r := find(state, uid)
	if r.is_empty() or r["role"] == "Founder":
		return false
	S["residents"].erase(r)
	S["unseen"].erase(uid)
	var d := _char(uid)
	S["log"].append({"day": day(state), "text": note if note != "" else (d.character_name if d else "Someone") + " left the settlement."})
	for f in listeners:
		f.call("leave", uid)
	return true

static func relate(state: Dictionary, a: String, b: String, delta: int) -> void:
	for pair in [[a, b], [b, a]]:
		var r := find(state, pair[0])
		if not r.is_empty():
			r["relations"][pair[1]] = clampi(int(r["relations"].get(pair[1], 0)) + delta, -100, 100)

static func add_mission(state: Dictionary, uid: String, mission: Dictionary) -> void:
	var r := find(state, uid)
	if not r.is_empty():
		var m := mission.duplicate()
		m["day"] = day(state)
		r["missions"]["active"].append(m)

static func finish_mission(state: Dictionary, uid: String, id: String, ok: bool) -> void:
	var r := find(state, uid)
	if r.is_empty():
		return
	for m in r["missions"]["active"]:
		if m.get("id", "") == id:
			r["missions"]["active"].erase(m)
			m["ended"] = day(state)
			r["missions"]["completed" if ok else "failed"].append(m)
			return
