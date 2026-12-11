# Handoff: working on Cloudex

Read this first if you're picking the project up in a new conversation. It explains what the game is,
where everything lives, how to build and test it, the rules the owner cares about, and the traps
that have caught us before.

## What it is

A browser game in one HTML page: a Mii-style character creator ("the field") leading into a
survival-settlement game in a forest. You found a settlement with your character, invite settlers,
give them jobs (lumber, farming, building, research, cooking, mining, doctor), keep everyone fed,
fight off infected raids with a double-barrelled shotgun, hunt deer and cattle in the forest, and
send settler parties on expeditions you can lead yourself. Everything is three.js r128 (from cdnjs),
with models made in Blender and data made by Python scripts.

The owner reviews each change through a private claude.ai artifact (the built page). After every
change: build, test in headless Chromium (Playwright), commit, push, and republish the artifact.
The artifact URL so far: https://claude.ai/artifact/UHjACSh1BAN1uZQjY4hhWg (publish with the
`url` of that artifact to keep the same link).

## Rules from the owner (follow these)

- **Design: Frutiger Aero** for every new screen, button, panel and icon (see `CLAUDE.md` and
  `docs/design/frutiger-aero.png`): glossy gradients with a white top highlight, aqua blue
  `#0288d1`, green `#34c759` for the main action, sky blue `#5ab8ff`, pale aqua `#aee6fb`, white;
  red only for warnings. Frosted-glass panels. **Prefer icons over explanatory text.**
- No emoji in the UI. Item pictures are real public-domain images, pixelated with the background
  removed (`assets/items`, `tools/item_images`), never drawn or AI-made.
- Settlers are called "settlers". You stay at the settlement; only settlers go on expeditions.
- Buildings and big objects are modelled in Blender (`tools/blender/build_models.py`), not in parts.
- Keep pushing on the branch you were given; don't open a pull request unless asked.

## Files

| Path | What |
|---|---|
| `web/template.html` | **All the game code** (about 5,600 lines: CSS, HTML, JS). Edit this. |
| `web/character-creator.html` | The built page. **Never edit by hand**; it's made by `tools/build_web.py`. |
| `tools/build_web.py` | Embeds the JSON data and images into the template to make the page. |
| `tools/make_game.py` | Game data → `data/game/homestead.json`: objects, work/jobs/projects, crops, research, combat (raids, gate, shotgun), expeditions, the forest, wildlife, faith buildings. |
| `tools/make_social.py`, `make_traits.py`, `make_visitors.py`, `make_content.py` | Conversations, the 81 traits with effects, visitor presets, creator content (accessories, masks list). |
| `tools/blender/build_models.py` | Every 3D model → `data/game/meshes.json` (vertex-coloured, palette-indexed). |
| `tools/make_item_images.py`, `tools/item_images/` | The pixelated public-domain item pictures. |
| `data/feature_definitions/*.json` | Character creator parts (heads, eyes, hats, glasses...). |
| `docs/visitors/`, `docs/item-images/CREDITS.md` | Visitor sprite briefs; image credits. |

## Building

```
python3 tools/make_game.py            # after changing game data (also make_social / make_traits ...)
<python-with-bpy> tools/blender/build_models.py <names...>   # rebuild some models (no names = all)
python3 tools/build_web.py            # always, after any change
```

The Blender script needs a Python with the `bpy` module (bpy 5.x). In past sessions it was a venv
in the scratchpad (`bvenv/bin/python`); in a fresh session make one: `python3 -m venv bvenv &&
bvenv/bin/pip install bpy`. `build_models.py headwear` rebuilds only hats and glasses.

## Testing

There is no test suite in the repo. Each change was checked with throwaway Playwright scripts in
the scratchpad: open `web/character-creator.html`, make a character in `cc_library`, call
`startGame(uid)`, set `Game.opening.skip = true`, then drive the game through `page.evaluate`
(everything important is on `window`: `Game`, `Work`, `Raid`, `Gate`, `Expedition`, `Wildlife`,
`PathNav`, `Clock`, `Settlement`, `Mini`...). Take screenshots with `Game.on = false; Game.peek =
true` and set the camera yourself. Headless WebGL is slow (a few frames a second), so for AI and
fights **step the simulation yourself** (`Raid.update(.05); Expedition.update(.05); ...` in a loop)
rather than waiting in real time. Always check `pageerror`s. After a big edit, also check syntax:
pull the biggest `<script>` out of the built page and run `node --check` on it.

The in-game **Debug app** (phone) adds stuff, skips time, starts raids, breaks the gate, puts a
party at the infected cabin, unlocks research, and has a god mode.

## How the game is put together (in `web/template.html`)

- **Character creator** (top half): `Character` builds the rigged Mii from feature data; heads are
  `HeadShape`; hats and glasses are Blender meshes fitted per head by `Wear`.
- **Game loop** `gameFrame`: movement (`walkable`), `animatePlayer` (running lean), `Gun.update`,
  `Mini` (button prompts + minigames), `updateNPCs`, `Work.update`, `Raid.update`,
  `Expedition.update`, `Wildlife.update`, camera.
- **Areas** (`Game.scenes`): `outside` (the 50 x 70 settlement inside a palisade, plus the forest
  out to `HS.wild.border`), `inside` (the cabin), `expedition` (the infected cabin). `walkable(x, z,
  blocked, where)` decides where anyone can stand; the palisade can only be crossed at the gate.
- **Time**: `Clock` (3 parts of the day; sleeping in a bed advances). `Clock.advance()` runs the
  day's work report (`Work.endOfDay`), food (`Food.morning`), expeditions, wildlife respawn.
- **Work**: jobs per settler, building sites with creation points, farm plots and patches, the
  lumber job fells a tree as soon as it's chopped (`Work.fell`, falling animation, then a stump).
- **Social**: settler conversations, relationships, romance; tap a settler to talk or give a job.
- **Food / Health / Research / Faith / Visitors / Settlement**: hunger and starving, injuries and
  the hospital tent, the FingerRaised research tree (`drawResearch`: columns by depth, absolute-positioned nodes, svg lines; `Phone.resSel` / `resScroll`), faith buildings by trait, people at the gate.
- **Rocks / Pit**: `HS.rocks` rows are `[x, z, size, ore]`; `Rocks.usable()` hides ore veins until `smelting`; `Rocks.chip` returns the "+N stone/steel" text; ore boulders get silver vertex colours (`Rocks.silver`). `Pit` handles built `mining_pit` sites (miners' spots, `Pit.dig`).
- **Hidden places**: a location with `unveil: {loc, flag}` stays off the map until `locSt(loc).lab[flag]` (or a visit): `Expedition.seen(id)`, `Expedition.unveil()` toasts it. Dr. Vale: `Biolab.found` asks; `rescue` recruits, `part` pays and `leave` walks her out shooting (`A.leaving`).
- **Raid / Gate / Gun**: infected raids at the north gate; the gate has health (pounded by
  infected, rots if untended, REPAIR it); the shotgun auto-aims at infected, or at an animal you
  pick (SHOOT button or tap it).
- **Expeditions** (Navigation app): `Expedition` sends settler parties (one needs a shotgun) to
  key points on the map (`NavMap`: a zoomable, tiled map of procedural forest and mountains made by
  `Terrain`; map data and key points in `expeditions` in `tools/make_game.py`, in metres); most resolve themselves, the infected cabin can be led live, with the squad
  AI and swapping. `PathNav` is the shared A* pathfinding (any area with `w`, `d`, `blocked`,
  `where`); settlers at home use it too, so nobody walks through buildings.
- **Valley Biolab** (`Biolab`, layout `tools/valley_biolab.py`): three floors led live. `buildBiolabFloor`
  makes each floor from its grid: one flat canvas floor (`labFloorPlane`), merged continuous walls
  (`LabGeo`, `labWallRun`), Blender furniture as instanced meshes. Stair cells `^` / `v` are ramps:
  `Biolab.height(x, z)` lifts anyone standing on them (used by `animatePlayer`, the camera and the
  beast), and `Biolab.update` switches floor when the player walks off a flight's head or a stairwell's
  foot. The secret wing (`LAB.secret`): `S` membrane cells, the `beast` enemy (`makeBeast` /
  `crawlBeast`), `B` barricade cells, and the rescued scientist (`Biolab.rescue`, story lines via
  `Biolab.talk`). `Biolab.state()` resets saves made before the layout changed (`LAB.version`).
- **Dungeons in general:** `Biolab` runs any expedition whose data has `dungeon: true`; `Biolab.active(x)`
  points the global `LAB` at it (Valley Biolab, Fleshheart Cave, `theme` "dorf" or "cave"). Both are made
  with `tools/dungeon.py`. Enemies sleep in `A.dormant` and only wake within 15 tiles (at most 44 awake).
  Optional parts: `puzzle` (nodes in an order open `G` gate cells), `plasma` (flood from vents, BFS
  distance, valves drain it; `Biolab.slow` is used by movement and `PathNav`), `heart` (a shootable
  target: `Biolab.shootable` comes after every enemy in `Gun.pickTarget`), `exits` with `needs: "heart"`,
  and `reward` (unique item if `lab.downs` is 0; `hurtMember` counts downs).
- **Town theme** (`theme: "town"`, `outdoor: true`, Ashby in `tools/ashby_town.py`): `Town.dress` replaces the lab
  floor and walls with an outdoor scene (canvas ground, sky and fog, trees on `T` cells, barricade pieces on `X`
  cells, the highway strip, the welcome sign) and `Town.building` makes each building from `LAB.buildings`
  (thin walls on the middle of the edge cells, windows, signs, awnings, roofs, the church steeple). Each building
  has an `upper` group (top of the walls and the roof) that `Town.update` folds away while the player is inside or
  just south of it, so you can see in.
- **Camp Kessler** (`tools/quarantine_camp.py`, also the town theme with `LAB.town = "camp"`): `Town.hw()` gives the
  highway lanes per place; `d` cells are dirt; `F` cells are chain-link fences (`Town.fences`: a quad for each link
  between cells that are part of a run of 3 or more, so double fences don't turn into ladders, plus instanced
  `camp_fence_post`, a rail and barbed-wire line segments). A building's `plate` is a sign over its door.
  `LAB.wake` and `LAB.max_awake` override `DUNGEON.WAKE` and `DUNGEON.MAX`. `LAB.alarms` plus `Biolab.alarm` wake
  the nearest sleepers within a radius (up to a maximum number awake) and turn everything awake into a horde (which
  uses `Biolab.rush` and `LAB.horde`; `horde.floor` is -1, so the bottom-floor horde never triggers). The alarms
  fire when loot with `alarm` is taken and when the survivor is freed.
  `LAB.survivor` is someone locked in (`camp_door_locked` model, the door cells blocked until `lab.freed`):
  `Biolab.free` makes them join, armed (`Arms.put`), as a party member. `Biolab.who(uid)` finds any place's
  survivor (or `VALE`) for `VN.data` and for `Biolab.talk` (story lines, then `told`, then idle lines).
- **Molotov** (`CB.molotov.fire`): `Gun.lob` animates the throw; `Gun.fire` and `Expedition.shoot` call `Fire.lob`.
  `Fire` handles the flying bottle, then the patch (radius, seconds, dps), then the burning (`e.burn`, a flame sprite
  per enemy, kills credited to defenders through `e.burnBy`). Fire only updates in the scene being shown.
- **Town ground** (`Town.floor`): no single big picture. Roads, pavements and building floors are one quad a cell,
  and each different look (lane markings, kerb sides, plank offset, blood) is drawn once into a small atlas and
  shared. It's drawn with `texturedMat`, so `DAY_TINT` lights it. Grass, dirt, fences and barricades sit on the
  settlement's grass plane. `A.tint` lists the unlit materials (fences, wire, the highway strip, signs) that
  `Town.update` darkens with `DAY_TINT`.
- **Chasing** (`Raid.wild`): an infected that sees you, hears you (within 3.5 tiles) or is shot stays alert for 10
  to 12 seconds, so it keeps chasing round corners. In a dungeon every chaser (except a leashed guard) moves with
  `Biolab.rush` on the shared flow map, not its own A* path. Targets: the nearest squad member, weighted toward
  the one you're playing. Followers: `Biolab.goal` fans the squad out wide to both sides while `Biolab.fighting()`,
  and shooters drift to their place in the spread and step away from anyone right next to them.
- **Movement** (`PathNav`, `Crowd`, `npcGo`): `PathNav.find` is A* with a binary heap. It adds a cost to tiles
  next to walls, and when the goal can't be reached it falls back to the nearest reachable tile.
  `PathNav.go` tracks progress: if someone barely moves for 0.5 s, it re-plans and side-steps (`n.side`).
  `Crowd.update` (once a frame, after everyone moves) pushes overlapping circles apart, never into a wall.
  Weight 0 means held in place: working at a spot, lying, talking, the visitor. You have weight 0.25.
  `npcGo` runs (`NPC_RUN`) beyond 5 tiles and walks (`NPC_WALK`) otherwise. `Defense.flee` sends unarmed
  settlers running from infected inside the fence. During raids, infected inside the fence use `PathNav`
  round the buildings (outside it they walk straight).
- **Shared helpers:** `Gun.damage(S, d)` is the range-band damage for you and the squad alike.
  `Biolab.recruit` is how a rescued person joins (the scientist and the sergeant). `Gate.max()` and
  `Gate.reinforce()` cover the steel gate.
- **Model loot:** a loot entry with `model` (and `size`) has no chest: the model itself stands there and shrinks
  away when taken (`c.gone`), and its tiles unblock. `model: "statue"` is `makeStatue()`: the plinth plus a
  `Character` (`JESUS`) scaled up, arms open, with a halo. Take-home pieces are `HS.objects` with
  `where: "outside"` (`bowling_pin`, `jesus_statue`): they go to storage and are placed from Build mode;
  `def.statue` builds `makeStatue()` and `def.centered` means the model is made round its middle.
- **Map roads and towns:** `NavMap.drawRoads` strokes `EX.map.roads` (Catmull-Rom curves, casing then fill;
  kinds highway / road / lane, only Highway 9 for now) and draws `EX.map.towns` (a built-up patch along the highway, with streets and
  buildings when zoomed in).
- **Redirecting parties:** `Expedition.redirect(x, locId | null)` turns a party round where it is (`Expedition.pos`):
  `x.from` is where the leg began (null: home or the place), travel time from `Expedition.phasesFor(metres)`. Loot
  carried so far moves to `x.bag` (so a dungeon's `x.carry` starts clean); `home` adds both. `canGo` gives the reason
  it can't. UI: `Phone.navRedir` (the curved-arrow button in "On the road").
- **Defense** (`Defense`): `updateNPCs` calls `Defense.drive` before `Work.drive`; during a raid an armed, awake,
  unhurt settler gets a gun model, holds behind the gate (or chases ones inside, never past the palisade) and fires with
  `Expedition.shoot(..., scene)`. `Raid.update` picks the nearest of you and `Defense.list()` on the infected's side
  of the gate; `Defense.hurt` injures a settler at 0 hp. Kills are in `Raid.st().kills` for the log.
- **Relationships:** besides `relations` and `love`, a settler keeps `spouse`, `exes`, `since` (day they got together)
  and `met` (last day they talked). `Social.endOfDay` does break-ups (`breakUp`), proposals, rivals, gifts and drift;
  `Social.finish` does fights and jealousy; `Social.workMod` feeds `Work.mult`. Numbers and lines: `SOC` / `SOC.drama`.
- **Horde** (`LAB.horde`): on its floor `Biolab.wake` wakes everything nearest-first up to `max` and tags it
  `horde`; `Raid.wild` then moves those with `Biolab.rush` down a BFS flow field (`Biolab.flow`, rebuilt every
  .35 s from the squad's tiles) and fans them out round the target (`e.ang`).
- **Weapons**: `Arms.kinds`, `SIXGUNS`; `Arms.set` (storage), `Arms.swap` (two people), `Arms.changed` re-arms the
  live squad (`Expedition.rearm` / `Expedition.arm`). `gunSvg(id, size)` shows the pixel picture from
  `DATA.item_images` when there is one (`tools/item_images/fetch_weapons.py` + `process.py` +
  `make_item_images.py`). `chestFront(id)` is the pixel-art plate on quest chests.
- **Gun**: `Gun.six()` switches to `Gun.sixgun` for the revolvers (hip holster, spinning draw,
  cylinder reload, idle `trick` state that reparents the gun to the root for the toss).
- **VN**: all character speech goes through `VN.say` (drawn into `#gtalk` with class `vn`;
  `Merchant.talking()` still works through `data-gate`). `drawConvo` uses `VN.paint` in `#gconvo`.
- **Wild** / **Wildlife**: the outer forest (tree collision grid, border) and the deer and cattle
  herds in meadows; they graze, flee, and give raw meat when butchered.

## Traps that have bitten us

- `web/template.html` has **no doctype** (quirks mode): ids and classes are case-insensitive, so
  never give two elements ids that differ only in case.
- Many JS lines are long one-liners. **Never put a `//` comment in the middle of one**: it hides the
  rest of the line and breaks the whole page. Use `/* ... */` there.
- Blender → game axes: Blender (x, y, z) becomes game (x, z, y); model the front towards +y.
  Model units are tiles (the game scales by `TILE` = 1.2).
- Overlapping coplanar faces flicker (z-fighting), e.g. roof shingle rows: offset alternate rows.
- Each mesh part's palette must stay under 256 colours (Uint8 indices).
- Coordinates in `HS.trees` are tile corners for the inner trees (`+ .5` for the centre) but exact
  positions for the outer ones.
- Saving while leading an expedition saves you at home (`snapshot`), on purpose.

## Ideas not done yet

- More wildlife (the owner said "only deer and cattle for now").
- More walkable expedition places (only the infected cabin has a scene; the others resolve in the
  report). `buildCabinWoods` is the pattern; give the place a `scene` in `EXPEDITIONS`.
- Visitor 2D profile sprites (briefs in `docs/visitors/`, to be made elsewhere).
