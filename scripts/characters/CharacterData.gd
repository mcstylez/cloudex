class_name CharacterData
extends Resource
## Complete, serialisable description of one character. Nothing here depends on
## the creator UI: CharacterBuilder can turn this into a 3D model anywhere.

const VERSION := 1

## slot -> feature library name
const SLOTS := {
	"head": "head_shapes", "hair": "hairstyles", "eyebrows": "eyebrows", "eyes": "eyes",
	"nose": "noses", "mouth": "mouths", "glasses": "glasses", "mustache": "mustaches",
	"beard": "beards", "mole": "moles", "cheeks": "cheeks",
	"top": "tops", "bottom": "bottoms", "hat": "hats", "tattoo": "tattoos", "markings": "markings",
	"backpack": "backpacks", "weapon": "weapons", "pet": "pets",
}

const DEFAULT_COLORS := {
	"head": "#ffe6cf", "hair": "#c47a1e", "eyebrows": "#8a5a2a", "eyes": "#2f74d8",
	"nose": "#000000", "mouth": "#1a1412", "glasses": "#1b1512", "mustache": "#c47a1e",
	"beard": "#c47a1e", "mole": "#000000", "cheeks": "#000000",
	"top": "#f4f4ee", "bottom": "#2a2a30", "hat": "#e0302a", "tattoo": "#1e2a4a", "markings": "#e0302a",
	"backpack": "#e0302a", "weapon": "#2a50c0", "pet": "#f28a1c",
}
const DEFAULT_COLORS2 := {"top": "#2a50c0", "bottom": "#7a4a22", "hat": "#f4f4ee", "backpack": "#f2d02c", "weapon": "#f2d02c"}
const GENDERS := ["male", "female"]

@export var uid: String = ""
@export var character_name: String = ""
## "male" or "female" (always one of the two)
@export var gender: String = "male"
@export var created: int = 0
@export var modified: int = 0
## feature slots (see SLOTS); head.color is the skin tone
@export var features: Dictionary = {}
## body: integer steps
@export var height: float = 0.0     ## -5..5
@export var body_width: float = 0.0 ## -5..5
@export var body_depth: float = 0.0 ## -5..5 ("back width": front-to-back thickness)
## shirt/trousers colours are the main colours of the top/bottom features
var shirt_color: Color:
	get: return f("top").color
	set(v): f("top").color = v
var trousers_color: Color:
	get: return f("bottom").color
	set(v): f("bottom").color = v
## personality traits: 4 slots of trait IDs ("" = empty). See TraitSystem.
@export var traits: PackedStringArray = PackedStringArray(["", "", "", ""])
@export var shoes_color: Color = Color.html("#26201c")

func _init() -> void:
	reset_to_default()

func reset_to_default() -> void:
	features = {}
	for slot in SLOTS.keys():
		features[slot] = FeatureSettings.make(FeatureDB.default_id(SLOTS[slot]), Color.html(DEFAULT_COLORS[slot]))
		if DEFAULT_COLORS2.has(slot):
			features[slot].color2 = Color.html(DEFAULT_COLORS2[slot])
	# real faces are never perfectly mirrored: default to a slight lopsidedness
	features["eyebrows"].asym = 2
	features["eyes"].asym = 1
	height = 0
	body_width = 0
	body_depth = 0
	shoes_color = Color.html("#26201c")
	traits = PackedStringArray(["", "", "", ""])
	if uid == "":
		uid = _new_uid()
	if created == 0:
		created = int(Time.get_unix_time_from_system())

func f(slot: String) -> FeatureSettings:
	return features[slot]

var skin_color: Color:
	get:
		return f("head").color

static func _new_uid() -> String:
	var r := RandomNumberGenerator.new()
	r.randomize()
	return "%08x%08x" % [int(Time.get_unix_time_from_system()) & 0xffffffff, r.randi()]

func to_dict() -> Dictionary:
	var fd := {}
	for slot in SLOTS.keys():
		fd[slot] = f(slot).to_dict()
	return {
		"format": "mii_style_character",
		"version": VERSION,
		"uid": uid,
		"name": character_name,
		"gender": gender,
		"created": created,
		"modified": modified,
		"features": fd,
		"traits": Array(traits),
		"body": {
			"height": height, "width": body_width, "depth": body_depth,
			"shoes": "#" + shoes_color.to_html(false),
		},
	}

## Validates and loads; unknown IDs fall back to library defaults, numbers are clamped.
static func from_dict(d: Dictionary) -> CharacterData:
	var c := CharacterData.new()
	c.uid = str(d.get("uid", c.uid))
	if c.uid == "":
		c.uid = _new_uid()
	c.character_name = str(d.get("name", "")).left(16)
	c.gender = str(d.get("gender", "male")) if str(d.get("gender", "male")) in GENDERS else "male"
	c.created = int(d.get("created", c.created))
	c.modified = int(d.get("modified", 0))
	var fd: Dictionary = d.get("features", {}) if typeof(d.get("features")) == TYPE_DICTIONARY else {}
	for slot in SLOTS.keys():
		var sd = fd.get(slot, {})
		if typeof(sd) != TYPE_DICTIONARY:
			sd = {}
		if typeof(sd) == TYPE_DICTIONARY and sd.is_empty() and slot in ["top", "bottom"]:
			# older saves: colours lived in body.shirt / body.trousers
			var bb = d.get("body", {})
			if typeof(bb) == TYPE_DICTIONARY:
				sd = {"color": bb.get("shirt" if slot == "top" else "trousers", DEFAULT_COLORS[slot])}
		c.f(slot).load_dict(sd, SLOTS[slot], Color.html(DEFAULT_COLORS[slot]))
	c.traits = TraitSystem.sanitize(d.get("traits", []))
	var b: Dictionary = d.get("body", {}) if typeof(d.get("body")) == TYPE_DICTIONARY else {}
	c.height = snappedf(clampf(float(b.get("height", 0)), -5, 5), 0.01)
	c.body_width = snappedf(clampf(float(b.get("width", 0)), -5, 5), 0.01)
	c.body_depth = snappedf(clampf(float(b.get("depth", 0)), -5, 5), 0.01)
	c.shoes_color = FeatureSettings._parse_color(b.get("shoes", ""), c.shoes_color)
	return c

func duplicate_data() -> CharacterData:
	return CharacterData.from_dict(to_dict())

func equals(other: CharacterData) -> bool:
	return JSON.stringify(to_dict()) == JSON.stringify(other.to_dict())

## Random but tasteful character (handy for testing and future NPC generation).
static func random(rng: RandomNumberGenerator) -> CharacterData:
	var c := CharacterData.new()
	for slot in ["head", "hair", "eyebrows", "eyes", "nose", "mouth"]:
		var ids: PackedStringArray = FeatureDB.ids(SLOTS[slot])
		c.f(slot).id = ids[rng.randi() % ids.size()]
	var pick := func(pal: String) -> Color:
		var p: PackedColorArray = FeatureDB.palette(pal)
		return p[rng.randi() % p.size()]
	c.f("head").color = pick.call("skin")
	var hc: Color = pick.call("hair")
	c.f("hair").color = hc
	c.f("eyebrows").color = hc.darkened(0.25)
	c.f("mustache").color = hc
	c.f("beard").color = hc
	c.f("eyes").color = pick.call("eyes")
	c.f("hair").flip = rng.randf() < 0.5
	c.gender = GENDERS[rng.randi() % 2]
	if rng.randf() < 0.3:
		var pets := FeatureDB.ids("pets")
		c.f("pet").id = pets[1 + rng.randi() % (pets.size() - 1)]
		c.f("pet").color = pick.call("pets")
	if rng.randf() < 0.3:
		var ws := FeatureDB.ids("weapons")
		c.f("weapon").id = ws[1 + rng.randi() % (ws.size() - 1)]
	if rng.randf() < 0.3:
		var bp := FeatureDB.ids("backpacks")
		c.f("backpack").id = bp[1 + rng.randi() % (bp.size() - 1)]
	c.f("eyes").asym = rng.randi_range(-2, 2)
	c.f("eyebrows").asym = rng.randi_range(-3, 3)
	c.f("mouth").rot = rng.randi_range(-1, 1)
	if rng.randf() < 0.2:
		var g := FeatureDB.ids("glasses")
		c.f("glasses").id = g[1 + rng.randi() % (g.size() - 1)]
		c.f("glasses").color = pick.call("glasses")
	c.shirt_color = pick.call("clothing")
	var tops := FeatureDB.ids("tops")
	c.f("top").id = tops[rng.randi() % tops.size()]
	c.f("top").color2 = pick.call("clothing")
	var bots := FeatureDB.ids("bottoms")
	c.f("bottom").id = bots[rng.randi() % bots.size()]
	c.f("bottom").color = pick.call("trousers")
	c.height = rng.randi_range(-3, 3)
	c.body_width = rng.randi_range(-3, 3)
	return c
