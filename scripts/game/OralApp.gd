class_name OralApp
extends RefCounted
## "Oral" on the TouchAble: who lives in your settlement, and a profile page
## for each resident in a glossy mid-2000s social-site style. Reads everything
## from Settlement (the register) and the residents' CharacterData.

const BLUE := Color("12305a")
const LABEL := Color("1a2a9a")

static var tabs: Array = []
static var active := "home"

static func _txt(t: String, col := BLUE, size := 10, bold := false) -> Label:
	var l := Label.new()
	l.text = t
	l.add_theme_color_override("font_color", col)
	l.add_theme_font_size_override("font_size", size)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	return l

static func _box(bg: Color, border: Color, radius := 5, margin := 4) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = bg
	s.border_color = border
	s.set_border_width_all(1)
	s.set_corner_radius_all(radius)
	s.content_margin_left = margin
	s.content_margin_right = margin
	s.content_margin_top = margin * 0.6
	s.content_margin_bottom = margin * 0.6
	return s

## Glossy blue section header bar.
static func _section(t: String) -> Control:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", RetroTheme.bevel_box(Color("2a9ae8"), Color("a6e0ff"), Color("1c84d8"), Color("1a6ab8"), false, 3))
	var l := _txt(t, Color.WHITE, 11)
	l.add_theme_color_override("font_shadow_color", Color("0a3a7a"))
	l.add_theme_constant_override("shadow_offset_y", 1)
	p.add_child(l)
	return p

static func _row(k: String, v: String) -> Control:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 2)
	var kp := PanelContainer.new()
	kp.add_theme_stylebox_override("panel", _box(Color("e4f4fd"), Color("9ccdec"), 3))
	kp.custom_minimum_size = Vector2(78, 0)
	kp.add_child(_txt(k, LABEL, 10))
	var vp := PanelContainer.new()
	vp.add_theme_stylebox_override("panel", _box(Color.WHITE, Color("c4e2f4"), 3))
	vp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	vp.add_child(_txt(v, Color("2a2a5a"), 10))
	h.add_child(kp)
	h.add_child(vp)
	return h

static func _portrait(uid: String) -> Texture2D:
	var png := CharacterSaveManager.DIR + uid + ".png"
	if FileAccess.file_exists(png):
		var img := Image.load_from_file(png)
		if img:
			return ImageTexture.create_from_image(img)
	return null

static func status(hs: Homestead, r: Dictionary) -> Array:
	if r["uid"] == hs.state["player"]:
		var place := "In the cabin" if hs.where == "inside" else "Out in the settlement"
		var act := "Standing around"
		if not hs.sit.is_empty():
			act = ("Sitting on a log seat" if hs.sit["seat"]["kind"] == "jump" else "Sitting on a chair") if hs.sit["phase"] == "seated" else "Sitting down"
		elif hs.prun > 0.5:
			act = "Running"
		elif hs.pwalk > 0.5:
			act = "Walking"
		if hs.build_on:
			act = "Building"
		return [place, act]
	return ["In the cabin" if r.get("where", "outside") == "inside" else "Out in the settlement", String(r.get("activity", "")) if String(r.get("activity", "")) != "" else "Getting on with things"]

## Builds the app into `into` (a container filling the phone screen).
static func build(hs: Homestead, into: Control) -> void:
	var state: Dictionary = hs.state
	var S := Settlement.ensure(state)
	var people := Settlement.residents(state)
	var ids := people.map(func(p): return p["uid"])
	tabs = tabs.filter(func(u): return ids.has(u))
	if active != "home" and not ids.has(active):
		active = "home"
	var bg := PanelContainer.new()
	bg.add_theme_stylebox_override("panel", _box(Color("bfe6fb"), Color("bfe6fb"), 0, 5))
	bg.size_flags_vertical = Control.SIZE_EXPAND_FILL
	into.add_child(bg)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 5)
	bg.add_child(row)
	var left := PanelContainer.new()
	left.add_theme_stylebox_override("panel", _box(Color("eef8fe"), Color("8cc8ec"), 6, 5))
	left.custom_minimum_size = Vector2(112, 0)
	row.add_child(left)
	var lv := VBoxContainer.new()
	lv.add_theme_constant_override("separation", 4)
	left.add_child(lv)
	var logo := _txt("Oral", Color("1a5ad8"), 22)
	logo.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	logo.add_theme_color_override("font_outline_color", Color.WHITE)
	logo.add_theme_constant_override("outline_size", 6)
	lv.add_child(logo)
	var right := VBoxContainer.new()
	right.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right.add_theme_constant_override("separation", 3)
	row.add_child(right)
	var tabrow := HBoxContainer.new()
	right.add_child(tabrow)
	var mk := func(id: String, label: String, closable: bool):
		var b := Button.new()
		b.text = label
		b.focus_mode = Control.FOCUS_NONE
		b.add_theme_font_size_override("font_size", 10)
		b.add_theme_stylebox_override("normal", _box(Color.WHITE if active == id else Color("dff1fc"), Color("7cbde6"), 4, 4))
		b.add_theme_color_override("font_color", BLUE)
		b.pressed.connect(func():
			active = id
			hs._draw_phone())
		tabrow.add_child(b)
		if closable:
			var x := AeroUI.button("x", "red", func():
				tabs.erase(id)
				if active == id:
					active = "home"
				hs._draw_phone())
			x.add_theme_font_size_override("font_size", 9)
			tabrow.add_child(x)
	mk.call("home", "Home", false)
	for u in tabs:
		for p in people:
			if p["uid"] == u:
				mk.call(u, (p["data"] as CharacterData).character_name, true)
	var sp := Control.new()
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	tabrow.add_child(sp)
	tabrow.add_child(AeroUI.button("Exit", "red", func():
		hs.phone_app = ""
		hs._draw_phone()))
	var pagebox := PanelContainer.new()
	pagebox.add_theme_stylebox_override("panel", _box(Color.WHITE, Color("8cc8ec"), 6, 5))
	pagebox.size_flags_vertical = Control.SIZE_EXPAND_FILL
	right.add_child(pagebox)
	var sc := ScrollContainer.new()
	sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	pagebox.add_child(sc)
	var page := VBoxContainer.new()
	page.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	page.add_theme_constant_override("separation", 3)
	sc.add_child(page)
	var open_profile := func(uid: String):
		if not tabs.has(uid):
			tabs.append(uid)
		active = uid
		S["unseen"].erase(uid)
		hs._draw_phone()
	if active == "home":
		lv.add_child(AeroUI.plaque("Your settlement"))
		var dark := PanelContainer.new()
		dark.add_theme_stylebox_override("panel", _box(Color("0a2a6a"), Color("0a2a6a"), 0, 4))
		var dl := _txt("%d resident%s" % [people.size(), "" if people.size() == 1 else "s"], Color.WHITE, 10)
		dl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		dark.add_child(dl)
		lv.add_child(dark)
		for kv in [["Day", str(Settlement.day(state))], ["Founded", "Day 1"], ["Buildings", str(state["placed"]["outside"].size())], ["In the cabin", "%d items" % state["placed"]["inside"].size()]]:
			lv.add_child(_txt("%s:  %s" % kv, BLUE, 10))
		page.add_child(_section("Who lives here"))
		for p in people:
			var st := status(hs, p)
			var d: CharacterData = p["data"]
			var card := Button.new()
			card.focus_mode = Control.FOCUS_NONE
			card.alignment = HORIZONTAL_ALIGNMENT_LEFT
			card.icon = _portrait(p["uid"])
			card.expand_icon = true
			card.custom_minimum_size = Vector2(0, 48)
			card.text = "%s%s%s\n%s · %s\n%s" % [d.character_name, "  (You)" if p["uid"] == state["player"] else "", "   NEW" if S["unseen"].has(p["uid"]) else "", p["role"], st[0], st[1]]
			card.add_theme_font_size_override("font_size", 10)
			card.add_theme_color_override("font_color", BLUE)
			card.add_theme_stylebox_override("normal", _box(Color("f4fbff"), Color("9ccdec"), 5, 4))
			var uid: String = p["uid"]
			card.pressed.connect(func(): open_profile.call(uid))
			page.add_child(card)
		page.add_child(_section("Settlement news"))
		var log: Array = S["log"].duplicate()
		log.reverse()
		for e in log.slice(0, 12):
			page.add_child(_txt("Day %d   %s" % [int(e["day"]), e["text"]], BLUE, 10))
		return
	# profile
	var p: Dictionary = {}
	for q in people:
		if q["uid"] == active:
			p = q
	var d: CharacterData = p["data"]
	var me: bool = p["uid"] == state["player"]
	var st := status(hs, p)
	lv.add_child(AeroUI.plaque(d.character_name))
	var pic := TextureRect.new()
	pic.texture = _portrait(p["uid"])
	pic.custom_minimum_size = Vector2(96, 96)
	pic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	pic.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	lv.add_child(pic)
	var dark := PanelContainer.new()
	dark.add_theme_stylebox_override("panel", _box(Color("0a2a6a"), Color("0a2a6a"), 0, 4))
	var dl := _txt(("That's you, " if me else "Contacting ") + d.character_name, Color.WHITE, 10)
	dl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	dark.add_child(dl)
	lv.add_child(dark)
	lv.add_child(_txt("You can", BLUE, 10))
	lv.add_child(AeroUI.button("Find", "white", func(): hs.find_resident(p)))
	lv.add_child(_txt("Where: " + st[0], BLUE, 10))
	lv.add_child(_txt("Doing: " + st[1], BLUE, 10))
	var F := d.features
	var top := FeatureDB.get_def("tops", F["top"].id)
	var hat := FeatureDB.get_def("hats", F["hat"].id)
	page.add_child(_section("About"))
	page.add_child(_row("Gender", d.gender.capitalize()))
	page.add_child(_row("Role", String(p["role"]) + (" (you)" if me else "")))
	page.add_child(_row("Joined", "Day %d" % int(p["joined"])))
	page.add_child(_row("Wearing", String(top.get("name", "?")) + ("" if top.has("outfit") else ", " + String(FeatureDB.get_def("bottoms", F["bottom"].id).get("name", "?")))))
	if hat.get("kind", "none") != "none":
		page.add_child(_row("Hat", hat["name"]))
	else:
		page.add_child(_row("Hair", FeatureDB.get_def("hairstyles", F["hair"].id).get("name", "?")))
	page.add_child(_row("Build", ("Tall" if d.height > 1.5 else "Short" if d.height < -1.5 else "Average height") + (", broad" if d.body_width > 1.5 else ", slim" if d.body_width < -1.5 else "")))
	page.add_child(_section("Traits"))
	var any := false
	for id in d.traits:
		if id == "":
			continue
		any = true
		var t := TraitSystem.def(id)
		var tr := HBoxContainer.new()
		var ic := TextureRect.new()
		ic.texture = TraitIcons.icon(id, 22)
		tr.add_child(ic)
		var tv := VBoxContainer.new()
		tv.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		tv.add_child(_txt(t["name"], LABEL, 10))
		tv.add_child(_txt(t["desc"], Color("3a4a6a"), 9))
		tv.add_child(_txt(TraitSystem.stat_text(t.get("stats", {})), Color("c03a2a"), 9))
		tr.add_child(tv)
		page.add_child(tr)
	if not any:
		page.add_child(_txt("no traits", Color("5a6a8a"), 10))
	page.add_child(_section("Stats"))
	var tot := TraitSystem.totals(d.traits)
	for s2 in ["social", "drive", "combat", "looks", "hunger", "health"]:
		var v: int = tot[s2]
		page.add_child(_row(s2.capitalize(), ("+" if v > 0 else "") + str(v) + "  " + ("■".repeat(absi(v)) if v != 0 else "")))
	var notes := TraitSystem.notes(d.traits)
	if not notes.is_empty():
		page.add_child(_section("Good to know"))
		for n in notes:
			page.add_child(_txt("• " + n, LABEL, 10))
	page.add_child(_section("Friend Space"))
	var friends := []
	for u in p["relations"]:
		if int(p["relations"][u]) > 0:
			friends.append(u)
	page.add_child(_txt("%s has %d friend%s" % [d.character_name, friends.size(), "" if friends.size() == 1 else "s"], LABEL, 10))
	page.add_child(_section("Missions"))
	for spec in [["active", "Active", "no active missions", Color("1aa02a")], ["completed", "Completed", "none yet", Color("5a6a8a")], ["failed", "Failed", "none yet", Color("d0202a")]]:
		page.add_child(_txt(spec[1], spec[3], 11))
		var list: Array = p["missions"][spec[0]]
		if list.is_empty():
			page.add_child(_txt("      " + spec[2], Color("5a6a8a"), 9))
		for m in list:
			page.add_child(_txt("      " + String(m.get("title", "?")), BLUE, 10))
	S["unseen"].erase(p["uid"])
