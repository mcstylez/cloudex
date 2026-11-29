class_name TraitSystem
extends RefCounted
## Personality traits: 4 slots, 40 traits in 6 categories (traits.json).
## Rules: one trait per exclusive category (sexuality, old job, ideology),
## no duplicates and no conflicting pairs. Every trait is balanced (its buffs
## and debuffs cancel out); hunger is a cost, fertility is a separate stat.
## Future gameplay reads totals() and has_flag() (e.g. "charm_immune").

const SLOTS := 4
const STATS := ["social", "drive", "combat", "looks", "hunger", "health", "fertility"]

static func def(id: String) -> Dictionary:
	return FeatureDB.get_def("traits", id) if FeatureDB.has_id("traits", id) else {}

static func category(cat_id: String) -> Dictionary:
	for c in FeatureDB.traits().get("categories", []):
		if c["id"] == cat_id:
			return c
	return {}

static func in_category(cat_id: String) -> Array:
	var out := []
	for t in FeatureDB.items("traits"):
		if t["category"] == cat_id:
			out.append(t)
	return out

static func conflicts(a: String, b: String) -> bool:
	for pair in FeatureDB.traits().get("conflicts", []):
		if (pair[0] == a and pair[1] == b) or (pair[0] == b and pair[1] == a):
			return true
	return false

## Returns "" if `id` may go into `slot`, otherwise a short reason.
static func check(traits: PackedStringArray, id: String, slot: int) -> String:
	var d := def(id)
	if d.is_empty():
		return "Unknown trait"
	var cat := category(d["category"])
	for i in traits.size():
		if i == slot or traits[i] == "":
			continue
		if traits[i] == id:
			return "Already picked"
		var other := def(traits[i])
		if bool(cat.get("exclusive", false)) and other.get("category", "") == d["category"]:
			return "Only one %s trait" % String(cat.get("name", "")).to_lower()
		if conflicts(traits[i], id):
			return "Clashes with " + String(other.get("name", ""))
	return ""

static func sanitize(raw) -> PackedStringArray:
	var out := PackedStringArray(["", "", "", ""])
	if typeof(raw) != TYPE_ARRAY:
		return out
	for i in mini(raw.size(), SLOTS):
		var id := str(raw[i])
		if FeatureDB.has_id("traits", id) and check(out, id, i) == "":
			out[i] = id
	return out

static func totals(traits: PackedStringArray) -> Dictionary:
	var t := {}
	for s in STATS:
		t[s] = 0
	for id in traits:
		if id == "":
			continue
		var st: Dictionary = def(id).get("stats", {})
		for k in st:
			t[k] += int(st[k])
	t["fertility"] = maxi(t["fertility"], -999)
	return t

static func has_flag(traits: PackedStringArray, flag: String) -> bool:
	for id in traits:
		if id != "" and flag in def(id).get("flags", []):
			return true
	return false

## Plain-English limits/quirks for a set of traits, e.g. ["Cannot be charmed.",
## "Cannot create offspring."] (shown at the bottom of character cards).
static func notes(traits: PackedStringArray) -> PackedStringArray:
	var out := PackedStringArray()
	var ft: Dictionary = FeatureDB.traits().get("flag_text", {})
	for id in traits:
		if id == "":
			continue
		for fl in def(id).get("flags", []):
			var line: String = ft.get(fl, "")
			if line != "" and not out.has(line):
				out.append(line)
	if totals(traits)["fertility"] <= -999:
		out.append(String(FeatureDB.traits().get("no_fertility_text", "Cannot create offspring.")))
	return out

## "+2 SOCIAL  -1 COMBAT" style summary (fertility -999 shows as STERILE).
static func stat_text(stats: Dictionary) -> String:
	var parts := []
	for s in STATS:
		if not stats.has(s) or int(stats[s]) == 0:
			continue
		var v := int(stats[s])
		if s == "fertility" and v <= -999:
			parts.append("NO FERTILITY")
		else:
			parts.append("%s%d %s" % ["+" if v > 0 else "", v, String(s).to_upper()])
	return "  ".join(parts) if not parts.is_empty() else "NO STAT CHANGES"
