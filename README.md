# Mii-style Character Creator (Godot 4.3)

A retro, handheld-era 3D character creator. It is the foundation for a larger
game: characters are pure data (`CharacterData`) and can be built anywhere with
`CharacterBuilder`, without the creator UI.

Everything is generated procedurally (meshes, face art, icons, UI textures).
The only third-party asset is the UI font, Fredoka (SIL Open Font License, `assets/fonts/OFL.txt`),
loaded at runtime; the old bitmap font remains as a fallback.

## Run

Open the folder in **Godot 4.3+** and press Play. The project opens straight into
`scenes/creator/CharacterCreator.tscn`. It uses the GL Compatibility renderer.

| Scene | Purpose |
|---|---|
| `scenes/creator/CharacterCreator.tscn` | The creator (main scene) |
| `scenes/field/CharacterField.tscn` | The field: saved characters wander, tap to knock over, card with EDIT |
| `scenes/tests/CharacterGallery.tscn` | Builds saved + random characters with no UI (village-style line-up) |
| `scenes/tests/CreatorSelfTest.tscn` | Headless functional test (`godot --headless --path . res://scenes/tests/CreatorSelfTest.tscn`) |
| `scenes/tests/RenderCheck.tscn` | Dev renders (`-- out=x.png mode=body|face|grid|hairgrid|headgrid yaw=40`) |

## Controls

- **Drag** the left preview to spin the character. It turns back to face you when you edit the face.
- **Steps** (gold arrows on the top bar): Step 1 Body (gender + sliders, face shape, hair, eyebrows, eyes, nose, mouth, face details: beard, moustache, wrinkles, tattoos, marks, mole, cheeks), Step 2 Clothes & Accessories, Step 3 Traits, Step 4 Name. NEXT on the Name step adds the character and opens **the field**.
- **Gender**: male or female (always one of the two), chosen on the Body page.
- **Gear** (hidden for now; flip `GEAR_ENABLED` in CharacterBuilder.gd / template.html to bring it back): 5 weapons with attack animations (sword and frying pan swing; toy blaster, water pistol and magic wand shoot projectiles; press TRY IT!), and 4 pets (cat, dog, bunny, duckling) that stand beside the character and follow them in the field.
- **Custom colour**: every colour row has a CUSTOM COLOUR mixer (hue / saturation / brightness).
- **The field** (`scenes/field/CharacterField.tscn`): every saved character walks, runs, sits down and stops to look at the camera; pets follow their owners and armed characters try out their weapons. Tap/click one and it falls over and an overview card opens (outfit, traits, stat totals) with **EDIT** to reopen them in the creator. **NEW CHARACTER** starts a fresh one. **START GAME** is a placeholder that does nothing yet.
- **Tabs**: the categories of the current step.
- **Sliders** (smooth, click or drag): every face feature has size / width / up-down / left-right or spacing / rotate (and lopsided for eyes and brows). There are no movement buttons; each page has a reset button.
- **Clothes**: 30 tops/outfits (T-shirts, polo, shirts, hoodies, jackets, jumper, uniforms, suit, tuxedo, dresses, maid outfit, overalls, pyjamas...) and 6 bottoms. Dresses continue as a skirt; suits, tracksuits, overalls, pyjamas and uniforms come with matching bottoms. Main colour + trim colour.
- **Face extras**: 12 moustaches, 16 beards (incl. full stubble, gradient and an extra-long 3D beard), 11 face tattoos and 12 face markings (scars, war paint, clown, skull, cat face...), each with colour, size and position.
- **Hats and glasses** (Clothes & Extras > Accessories): modelled in Blender (`tools/blender/build_models.py`, HEADWEAR) on the Classic head and fitted to each head shape in the game; tinted with the chosen colours. Hats: Flat Cap, Baseball Cap, Military Beret, Beanie, Bowler, Top Hat, Sun Hat, Crown, Headband, Party Hat, Hard Helmet. (Masks were removed.)
- **Step 4 Traits**: four trait boxes; press + (or a box) to open one long list of all 40 traits with descriptions and stat changes. Every trait is balanced (buffs cancel debuffs); rules stop impossible combos (one sexuality / old job / ideology, no clashing pairs).
- The preview renders at full screen resolution with smooth, high-resolution facial features (drawn at 4x and mipmapped).
- **Option grid**: click a design. **Swatches**: colour.
- **Coloured strip** (bottom left): sub-pages, e.g. Glasses / Tache / Beard / Mole / Cheek.
- **Gold arrow**: next page. **BACK**: previous page; on the first page it offers save & quit.
- **Undo / redo**: buttons, Ctrl+Z, Ctrl+Y.
- **Save & Load tab**: optional name, save to library (with thumbnail), new, random, reset, load, delete.
- Autosave: every edit is written to `user://autosave.json` and restored on launch.

## Content

| Library | Count |
|---|---|
| Tops / bottoms | 30 / 6 |
| Gear: backpacks / weapons / pets | 5 / 5 / 4 |
| Traits | 60 (incl. 20 quirks with interaction flags) |
| Wrinkles / tattoos / markings | 9 / 11 / 12 (+ None) |
| Head shapes | 20 (small variations on the Classic head) |
| Hairstyles (real 3D geometry) | 39 |
| Eyes | 38 (10 classic Mii-style + 28) |
| Eyebrows | 22 |
| Noses | 19 |
| Mouths | 27 (incl. Troll Grin) |
| Hats (3D, replace the hair) / glasses (3D frames) / moustaches / beards / cheeks / mole | 9 / 5 / 7 / 7 / 6 / 2 |

All definitions live in `data/feature_definitions/*.json`. Palettes are in `data/palettes/palettes.json`.
Features are referenced by **stable string IDs**, so adding or reordering items never breaks saves.

## Architecture

```
data/feature_definitions/   JSON libraries (shared with the web build)
data/palettes/              colour palettes
shaders/face.gdshader       layered, front-projected face features on the head mesh
scripts/core/               FeatureDB (static JSON loader), PixelCanvas (aliased rasteriser)
scripts/characters/
  CharacterData.gd          serialisable model + validation (unknown IDs -> defaults, values clamped)
  FeatureSettings.gd        one feature slot: id, colour, integer adjustment steps
  CharacterBuilder.gd       data -> MiiCharacter, usable anywhere
  MiiCharacter.gd           character node; rig + apply_data()
  HeadShape.gd              parametric head surface (shared by head mesh, hair and icons)
  HairBuilder.gd            chunky clump-edged hair shells + ponytails, buns, spikes, curls
  BodyBuilder.gd            pixel-textured torso + trouser nub, floating head gap, low-poly mitten hands
  GlassesBuilder.gd         3D glasses on a plane in front of the face (no clipping), attached to the head joint
  HatBuilder.gd             3D hats fitted to the head shape; a hat replaces the hair
  GearBuilder.gd            weapons and pets (rounded primitives, vertex colours); backpack models kept but switched off (CharacterBuilder.BACKPACKS_ENABLED)
  Projectile.gd             shots fired by blasters, water pistols and wands
  TraitSystem.gd            trait rules, totals and flags (e.g. charm_immune) for future gameplay
  art/OpsPainter.gd         runs the vector drawing programs stored in the JSON (clothes, tattoos, markings)
  FaceRenderer.gd           feeds feature textures/transforms to the face shader; expression hooks
  FaceLayout.gd             step -> face-space conversion
  CharacterAnimator.gd      idle sway + blinking, layered on the rest pose
  art/                      Eye/Brow/Nose/Mouth/Accessory pixel-art generators + texture cache
scripts/creator/
  CreatorController.gd      edits, undo/redo, autosave, save/load, navigation
  CategoryPanel.gd          category/page definitions and how each page fills the UI
  CreatorUI.gd              the beige/brown panel layout (pure view)
  CharacterPreview.gd       turntable preview, drag rotation, framing, thumbnail capture
  CharacterSaveManager.gd   JSON files in user://characters/
  ui/                       OptionGrid, ColorPalette, AdjustPad, SubPageStrip, Stepper, GoldCircleButton, ThumbnailRenderer
scripts/ui/                 RetroTheme (generated nine-patches), PixelFont (bitmap font), Icons
web/                        browser port (three.js) built from the same JSON: python3 tools/build_web.py
tools/make_content.py       generates clothing + face-mark drawing programs; tools/make_traits.py generates and balance-checks the traits
```

### Rig (for future animation)

`MiiCharacter.tscn` contains a named transform hierarchy, so AnimationPlayer
tracks can target it directly:

```
Rig/Hips/Spine/Chest/Neck/Head(/HatAnchor)
Chest/ShoulderL/UpperArmL/ElbowL/HandL     (and R)
Hips/LegL/KneeL/FootL                      (and R; no visible legs, kept for walk cycles)
```

The visible arms, legs, neck and ears are deliberately absent: the head floats
above the shoulders, the hands float, and the trousers are a short nub. The joints are still there, so walking, waving, sitting
and gestures can move the floating hands and the body without rebuilding anything.
Rest transforms are stored as `rest_rotation` / `rest_position` metadata.
`FaceRenderer.set_expression(eye_id, mouth_id)` swaps facial features for talking
and emotions, and `set_eye_state("blink")` closes the eyes.

### Using characters elsewhere

```gdscript
var data := CharacterSaveManager.load_file("user://characters/<uid>.json")
var npc := CharacterBuilder.build(data)
add_child(npc)
```

Head meshes, hair meshes, materials and feature textures are cached by ID and
colour, so many villagers can share resources.

### Save format

```json
{ "format": "mii_style_character", "version": 1, "uid": "...", "name": "...",
  "features": { "eyes": { "id": "eye_sleepy", "color": "#2f74d8", "x": 0, "y": 1,
                "spacing": 0, "scale": 0, "stretch": 0, "rot": -1, "asym": 1, "flip": false }, ... },
  "body": { "height": 0, "width": 0, "shirt": "#f4f4ee", "trousers": "#2a2a30", "shoes": "#26201c" } }
```

The browser version reads and writes the same JSON.

## Rendering notes

- The UI is laid out at 640x360 and scaled (`stretch/mode = canvas_items`); the 3D preview renders at the real window resolution with MSAA.
- The camera is orthographic, lighting is matte wrap lighting without specular, and the ground shadow is a soft blob.
- Face features are high-resolution textures (mipmapped) composited in the face shader.
  They are painted on the head surface, so they cannot float off it.
- Real faces are not mirror images, so eyes and brows have a per-side lopsided control (`asym`),
  and the default character is slightly asymmetric.


## Intro cinematic
After the Name step, NEXT plays a six-slide intro (stem-cell breakthrough, the lab accident, the growth spreading, the collapse) before the field. Each slide is a real 3D render of the game's own characters and procedural props:
- `scripts/cinematic/IntroScenes.gd` builds the six scenes; `scenes/tests/CinematicRender.tscn` renders one (`-- frame=N out=...`) and the results live in `assets/cinematic/intro1..6.jpg`.
- `data/cinematics/intro.json` holds the slide images and captions (shared with the web build, which embeds the images).
- `scenes/cinematic/IntroCinematic.tscn` plays it: slow push-in, typed caption with a blinking cursor, **Enter** to continue (an on-screen ENTER key does the same on touch screens) and SKIP.
- When exporting, add `*.jpg, *.json` to the export filter's non-resource files (the player reads the jpgs directly).

## Look: Frutiger Aero
All new systems follow the Frutiger Aero template in `docs/design/frutiger-aero.png` (see `CLAUDE.md`).
The whole UI (creator, traits, field, cards, cinematic) uses a Frutiger Aero style: glossy rounded buttons with a highlight on top, aqua-blue selection, green action buttons, frosted-glass panels, a sky-and-bubbles background and the Inter font (OFL, `assets/fonts/Inter-SemiBold.woff2`). In Godot it is generated in `scripts/ui/RetroTheme.gd`; on the web it is the "Frutiger Aero theme" CSS block.


## Characters, the field and the game's character pool
- **NEXT** on the Name step (the step-bar arrow, the bottom arrow or the Name page button) saves the character, plays the intro cinematic, then opens **Choose your character** (`scenes/game/CharacterSelect.tscn`): search your saved characters and press PLAY AS ... to pick who you play as.
- Saved characters are unlimited. Each one is either **on the field** or **in the saves**. On the field, **CHARACTERS** opens the manager: search by name or trait, PUT ON FIELD / TO SAVES, EDIT, DELETE (press twice to confirm). The character card also has TO SAVES.
- Everyone on the field is in the game's **character pool**: `CharacterPool.pool()` returns their `CharacterData` (web: `Pool.pool()`). The chosen character is `CharacterPool.player_uid()` and always stays in the pool. State lives in `user://pool.json` (web: `localStorage` key `cc_pool`).
- On the web, characters are stored in the browser (`localStorage`) with small jpeg thumbnails; if the browser's storage ever fills up you are told so and can delete some.


## The game: your cabin in the woods
PLAY AS ... (after choosing your character) or START GAME on the field opens the homestead (`scenes/game/Homestead.tscn`; web: the `Game` module).
- **Opening** (new game): the camera drifts over the forest to a small log cabin and your character steps out of the door. Press Enter to skip.
- **Walking and running**: WASD / arrow keys, or the on-screen stick on phones and tablets (it's hidden on laptops and desktops), anywhere inside the 50 x 70 tile area bounded by a low cobblestone wall (with flower patches dotted about). Hold Shift, or push the stick to its edge, to run. The cabin takes up 3 x 5 tiles.
- **Sitting**: walk up to a log seat or a chair and press SIT (or E). You hop up onto logs and sit down normally on chairs; while seated you idle (look around, swing your hands, stretch, sway, tap your knees). Move or press STAND to get up.
- **Door**: walk into the cabin door and it swings open, the screen fades and you are inside the 5 x 7 cabin. Walk out of the doorway to go back outside.
- **Hammer (build mode)**: shows the grid. Tap something you've placed to MOVE, ROTATE or STORE it (inside it goes to the house storage, outside to the settlement storage). Place things from either storage; the ghost turns green where it fits. Arrow keys move it, R rotates and Enter places it. Wall items (the deer head) hang on walls. Works both inside and outside.
- **Starting items**: inside you have 2 beds, a 2 x 1 stone fireplace (movable), a 3 x 2 rug (a floor item: furniture can stand on it), a deer head, a table, 2 chairs and a radio; outside you have a campfire, a lantern and 2 log seats.
- **TouchAble phone** (styled like an early iPhone: glossy black bezel, chrome rim, round home button, glossy icons on a glass dock; the clock shows the time of day). **Oral** turns the phone sideways and shows the settlers in your settlement: a Home page (residents, what each is doing and where, settlement news) and a profile tab per resident (about, traits with what they do, stats, trait notes, Friend Space, missions, and Find, which points them out). Oral's icon is a glossy pair of lips. The rest: the Missionary app tracks quests, the Work app runs jobs, the Inventory app shows what's in storage (house or settlement) under three tabs: Buildings, Food and Items. The Settings app picks one of three wallpapers (CC0 photos from the WordPress.org Photo Directory; see `assets/wallpapers/CREDITS.md`).
- **Menu (three lines)**: SETTINGS (autosave on/off, on a fixed schedule of every 1/2/5/10/15 minutes), SAVES (autosave plus 3 manual slots: save, load, delete) and RETURN TO MENU (autosaves first).
- Models and layout are data: `tools/make_game.py` writes `data/game/homestead.json`, which both builds read. `scripts/game/WorldBuilder.gd` turns the parts into meshes; saves live in `user://game/` (web: localStorage).


## 3D models (Blender)
Every homestead model (furniture, the cabin inside and out, the door and the three tree kinds) is modelled in Blender by `tools/blender/build_models.py`, using bevels, smooth shading with sharp edges, metaballs for organic shapes (deer head, pillow, curtains, tree canopies), curves for antlers and handles, lathed profiles for turned legs and jars, and a voxel-remeshed, boolean-cut fireplace with painted stonework. It runs headless with the `bpy` module from PyPI:

    python -m venv bvenv && bvenv/bin/pip install bpy==5.1.2
    bvenv/bin/python tools/blender/build_models.py            # all models
    bvenv/bin/python tools/blender/build_models.py fireplace  # just one

Logs are painted like the log seat: irregular bark with grooves, knots and moss, and cut ends with a bark rim and growth rings (the cabin inside and out); the cabin also has a fieldstone footing, rows of hand-split shingles, mottled chimney stones and wood grain on the door. It also models the settlement buildings: the **church** (limestone walls, stepped buttresses, quoins, lancet windows with leaded glass, a rose window, a bellcote and spire), the **mosque**, **gurdwara** and **community centre** (voxel-remeshed walls with boolean-cut arched door and window recesses, lathed onion domes and minarets, turned columns, tube-traced arches, shingled roofs, a cloth flag), the **hospital tent** (sagging canvas, guy ropes, cots) and the **cooking station** (stone stove with a firebox and fire). `python tools/blender/build_models.py church mosque gurdwara community_centre hospital_tent cooking_station` rebuilds just those. It writes `data/game/meshes.json` (compact base64 meshes with vertex colours), which both the Godot game (`WorldBuilder.model()`) and the web build read. Fires (campfire, fireplace) are particle systems (`def.fire` in homestead.json), not models.


## The settlement register (residents)
Who lives in your settlement is stored with the game (`state.settlement`): residents with role, day joined, relations and missions, a dated news log, and unseen arrivals (shown as a badge on Oral). To add people later:
- Godot: `homestead.join_resident(uid, "Settler")` (or `Settlement.join(state, uid, role)`), `Settlement.leave`, `Settlement.relate(state, a, b, 10)`, `Settlement.add_mission(state, uid, {"id": "wood", "title": "Gather wood"})`, `Settlement.finish_mission(...)`; listen with `Settlement.listeners`.
- Web: `Settlement.join(uid, role)`, `Settlement.leave`, `Settlement.relate`, `Settlement.addMission`, `Settlement.finishMission`, `Settlement.listeners`.
A newcomer pops up in Oral straight away with a NEW tag, a badge on the app icon and an alert.

## Visitors at the gate
Every 2-4 in-game days someone waits at the gate: usually one of your own characters from the field, otherwise one of the 10 presets in `data/game/visitors.json` (made by `tools/make_visitors.py`). Everyone visits only once per save. They wait in the north wall of the tall wooden fence. A "!" floats over the gate, and an on-screen arrow points to it when it's off screen. Walk up and press GATE: **See them** (the view from outside), **Are you infected?**, **Let them in** or **Turn away**. Their lines come from their traits. Accepted visitors join the settlement, wander about and take a free bed; Oral shows their bio, what they carry and their home, and you can move them to another home (`Homes.add({id, name, area})` registers new homes later). Web only for now; `Visitors.arrive("nell")` (a preset id or a field uid) forces an arrival.

**Random settlers.** About a third of visitors (and all of them once the presets and your field characters have visited) are strangers made by `SettlerGen` from the weights in `data/game/settlers.json` (made by `tools/make_settlers.py`; edit the weights there and rebuild). Everything is a weight by gender:
- names: 160+ first names, common ones weighted higher, never a name already in your library;
- looks: head shape, hairstyle, brows, eyes, nose, mouth, top and bottom, each with its own weights for men and women; optional extras (glasses, beards and moustaches for men only, hats, freckles, scars, packs) with a chance and weights; mostly natural hair colours (blonde and red rare on the darkest skin), gentle sliders, eyes that read as closed kept rare, hats only on hair they fit;
- about 15% are older (grey hair, lines, more glasses, a little shorter);
- body height and width as a mean and spread per gender;
- 1-4 traits (15/35/32/18%), a category by weight then a trait, never two that clash; odd traits like Cannibal are rare.
The creator's RANDOM button, spouses, faith newcomers and the debug "New settler" use the same generator; the debug menu also has "Random visitor".
A reference sheet of every preset visitor (full-body and head renders, colours, outfits and a ready-made sprite prompt) is in `docs/visitors/README.md` (`sheet.png` shows them all).

## Time of day
The clock ticks while you're awake (a game minute every real second; shown in the top-left pill and on the phone) and jumps to the next part of the day when you sleep. You can only sleep after being up for 2 minutes ("You need to tire yourself out first"). Walk up to a bed in the cabin and press **SLEEP** (or Z). You lie down, the screen fades, and it goes morning -> midday -> night -> the next morning. The top-left pill shows the day and the time; the light, sky and the phone's clock follow it (`Clock`, data in `homestead.json` -> `time`).

## Work
Settlers (everyone but you) get jobs in the **Work** app on the TouchAble:
- **Lumber**: fells one tree inside the fence a day (it leaves a stump) for 25-75 timber. Animated chopping, wood chips, the tree shakes.
- **Farming**: works farm fields one step a day: sow, water, water, harvest (wheat, potatoes or carrots, picked per field). Sowing, watering-can and harvesting animations.
- **Building**: puts up projects. Open the hammer (build menu), pick a building, place it, and builders do the rest: a **log cabin** (100 timber, 2 builder-days, a home with 2 beds) or a **farm field** (10 timber, 1 builder-day). There is no field until you build one.
- **Research**: studies at home (at a chair in the cabin, reading). The research system itself isn't in yet.
- **Cooking**: at a **cooking station** (crafted from the Work app for 20 timber, placed with the hammer, ready after one sleep, no builders needed; a counter and a stone stove with a pot). From the assigned bill: bake bread (3 wheat each, kneading at the counter), cook meat (1 raw meat each, on a skewer over the stove) or make stew (stirring the pot). Meals feed more than their ingredients (nutrition is shown in Inventory).
Work happens in the morning and at midday and is counted when you sleep through midday into the night; an end-of-day report lists what everyone did. Data: `homestead.json` -> `work` and `resources` (`tools/make_game.py`).

## Infected raids and the shotgun
On day 1, day 3 and then every 2-4 days, infected tumour people (grey skin, pink growths) gather in the clearing beyond the north gate. The gate opens when you walk up to it; go out and deal with them. You carry a **double-barrelled shotgun** that aims itself: when an infected is within 7 tiles you reach over your shoulder and draw it, turn to face them, swing it up to aim, and only fire once you're facing them square on (muzzle flash, smoke, a fan of pellets, recoil). After both barrels you break it open and reload two shells. Close shots hit hardest. Enemies have a red circle round their feet (pulsing on the one you're aiming at). They shamble at you with their arms out and lunge; a heart bar and two shells show in the top-left. If they knock you out you wake in the cabin and they take some food; if you leave them at the gate overnight they get in and eat a quarter of the food. Tuning: `homestead.json` -> `combat`.

**Settlers defend the base**: any settler with a weapon in their slot (shotgun, rifle or revolver) drops what they're doing when a raid comes, lines up behind the gate and shoots over it, or goes after any that get inside. They back off if one gets too close. The infected go for them as well as you; a settler who takes too much is injured and goes to the hospital tent. The log says who shot how many.

## Starting out
1. The game opens on **the field**, empty at first.
2. **NEW CHARACTER**: make a character; NEXT on the Name step puts them on the field. Make as many as you like.
3. **CHARACTERS** adds characters to the field or takes them off. Tap someone on the field and press **PLAY AS** to choose who you play as (the first character you make is chosen automatically).
4. **START GAME**: the intro cutscene plays, then the game starts.
A character with the **Married** trait starts the game with their spouse: someone from your field who suits them if possible, otherwise a new character. The spouse lives with you, eats, and is your partner from day one.

## Item pictures
Food, timber and furniture are shown as 2D pictures: real public-domain photos and illustrations (CC0 / Public Domain Mark, found through Openverse) with the background removed and pixelated to 32 x 32, like handheld-game item sprites. They're in `assets/items/`, credited in `docs/item-images/CREDITS.md`, and made with `tools/item_images/` + `tools/make_item_images.py` (picks in `tools/item_images/picks.json`).

## Build mode
The hammer opens the build menu: icon tiles (with their timber cost) in categories: **Homes** (log cabin), **Farming** (farm plots), **Crafting** (cooking station, crafting table), **Misc**, **Terraform** and **Storage** (furniture you've stored). Locked tiles need research first.
- **Free camera**: drag (mouse or finger) to move the camera, pinch or scroll to zoom, WASD / arrow keys or the stick to pan. Tap or click a spot to put the ghost there, and tap it again (or press PLACE / Enter) to place it. R rotates. Tap something already placed to move, rotate or store it.
- **Farm plots** work like paths: pick Farm plot under Farming, tap tiles and you walk over and dig each one (5 timber a plot); tap a plot again to clear it. Plots that touch form a patch that always grows the same crop, all at the same stage; harvests are per plot.
- **Misc**: lampposts (lit at night), park benches (you can sit on them), flower planters, scarecrows and signposts. You make them yourself with a quick hammering minigame where you placed them; no builders.
- **Terraform**: dig a dirt path (or, after Masonry, a stone path) with a shovel: tap tiles and you walk over and dig each one. Tap a path again and you grass it back over. Paths are 25% quicker to walk on.

## Research (FingerRaised app)
Research runs on **research points (RP)**: every project costs some, and the app shows how many are left. Research happens at your settlement's **faith building** (Community in the build menu, 1000 timber, one room): a **church** (4 x 6) if your character is Christian, a **mosque** (4 x 4) if Muslim, a **gurdwara** (4 x 4) if Sikh, otherwise a **community centre** (5 x 3). A character can only have one religion (ideology traits are exclusive). Pick a project in **FingerRaised**; settlers with the Research job take points off it there each day (you can help: RESEARCH, a timing minigame, once each part of the day). The day the building is finished, a newcomer of that faith (an atheist for the community centre) comes to the gate and asks to join in three sentences; let them in or turn them away. Old saves' crafting tables still work for research. The tree:
The app is a tech tree read left to right, laid out in five coloured **branches**, one lane each: **Craft** (blue), **Food** (green), **Industry** (brown), **Defence** (indigo) and **Expeditions** (orange). Columns I-V count how many steps a project is from the root, and glossy lines run from what a project needs into it (green once done). Each card has a branch-coloured strip, a one-line tag, its RP cost and roughly how many days it takes with the researchers you have. Tap a project to see it in the hero card up top: its icon in a progress ring, its branch, what it unlocks, what it needs and an hourglass estimate in days. Research takes longer than it used to (costs roughly doubled), so a settlement works through the tree over weeks rather than days. Costs in RP:
- **Craft**: Rudimentary crafting 4, Woodworking 8 (scarecrows, building +20%), Lighting 6 (lampposts).
- **Food**: Farming 6 (harvests +25%), Kitchen craft 10 (cooking +25%), Basic healthcare 12 (hospital tents, the Doctor job), Herbal medicine 16.
- **Industry**: **Extraction** 8 (the **Mining** job; rocks dot the map, a chip gives 3 stone, every fourth rock is a **silver ore vein**), **Stonecutting** 12 (stone paths, +50% stone), **Steelmaking** 16 (ore veins give steel), **Deep mining** 22 (the **Mining pit**: 80 timber + 40 stone + 6 steel, 3 x 3, never runs out, 6-12 stone a day and a 35% chance of 1-3 steel).
- **Defence**: Gunsmithing 16 (after Steelmaking), **Sandbags** 12 (after Steelmaking: sandbag a turret), **Rangefinders** 20 (after Sandbags and Gunsmithing: turrets reach 3 tiles further and turn faster).
- **Expeditions**: **Pathfinding** 8 (after Lighting: trips take a quarter less time each way), **Scavenging** 14 (after Pathfinding: a quarter more loot from expeditions).

**Steel** also comes from the trader (5 for 4 gold, sells at 4 a gold), now and then from the old quarry, the mountain hut and the ranger tower, and from Camp Kessler. Steel reinforces the gate.

## Creation points
Building and crafting run on **creation points (CP)**: a project starts with some and is done when they reach 0. Builders take 10 CP a day each (more or less with how hard they work); your BUILD minigame takes off one per good beat. Misc things you make yourself work the same way: placing one pays for it and leaves a half-made version you hammer away at (CRAFT) until it's finished, over more than one go for bigger things.

## Injuries and the hospital tent
Settlers get hurt (a dropped axe, a rock falling while mining, the infected getting in at night) and you get hurt when the infected knock you down. The injured can't work (and you can't heal past half health). In a hospital tent they lie on a cot and a **doctor** brings them back; you can tend them too (TEND, a timing minigame). Knocked down with a tent built, you wake up there. Without a tent they heal very slowly at home. **Cotton** grows into cloth in 3 days on farm plots.

## Doing the work yourself
Your own work is deliberately slow: chopping takes 7 good hits and gives 15-40 timber, once each part of the day; building adds up to +0.25 each part of the day. Walk up to a tree, a farm field, a building site or a cooking station and press the orange action button (or F): **CHOP** (timing: hit Space when the marker is in the green, three good hits fell the tree for 25-75 timber depending on accuracy), **FARM** (mash Space to fill the bar: does the field's step for the day), **BUILD** (rhythm: hit when the ring meets the circle, up to +0.5 progress each part of the day) and **COOK** (pick a recipe, then timing: up to 3 batches each part of the day). Your character chops, sows, waters, harvests, hammers, kneads, stirs and roasts while you play.

## Traits
80 traits. Every one does something in the game, shown in green under it in the creator and in Oral: job bonuses (Farmer +50% farming, Strong +30% lumber and building...), food (Iron Stomach gets more from raw food, Picky Eater won't eat raw, Survivalist lasts 2 more days without food, a Nurse keeps housemates alive a day longer), talking (Storyteller +3 per chat, Peacemaker stops arguments, Grudge Holder doubles losses), romance (Hopeless Romantic falls 50% faster, Polygamist can have 3 partners, Matchmaker pushes crushes along), sleep (Night Owl, Insomniac), luck and fumbles, daily finds (Forager, Pack Rat, Pirate at Heart) and more (a Wannabe Detective spots infected visitors at the gate). 20 of them are Misc traits that change no stats at all and work only through their effects. Combat now boosts lumber and building, Health adds days before starving and Fertility speeds up love. Data: `tools/make_traits.py` (`FX`).

## Settlers' social life
- **Sleep**: settlers are up in the morning and at midday and sleep at night (in their bed in the cabin, or in their own log cabin). Night owls are the other way round: asleep in the morning, up at midday and at night.
- **Conversations**: awake settlers in the same place drift together and talk (speech bubbles: ... small talk, ? lore, a heart, a storm cloud). Walk up and press **LISTEN** to read along. Names are highlighted **blue** if the speaker likes that person and **red** if they don't. They talk about each other, the growth and the hive, their jobs and what they ate, and have random back-and-forth chats about everyday things (birds, birthdays, bad jokes, dreams, the old world). Romance talks get deeper the further along a couple is: shy crush moments, mutual flirting, then partners talking about the future, their fears and little rings made of wire.
- **Relationships** (-100..100) move with every conversation, from trait compatibility, agreeing or disagreeing, gossip and sharing a home (settlers who live together bond every day; assign homes in the Work app or in Oral).
- **Romance**: settlers who are attracted to each other (from gender and sexuality traits) fall for each other, flirt, and can become **partners**. A settler with a crush sometimes gets a pink heart: press **TALK** to take their love message (a mission), then find the other settler and TALK to hand it over. Sometimes they leave a note themselves.
- **Oral** profiles show their partner, who they're in love with, their best friend, who they can't stand, and a bar for every relationship.
- **Arguments and fights**: settlers who can't stand each other argue instead of chatting (storm-cloud bubbles). When both are bitter enough it can come to blows: the weaker fighter is injured, and their partners and best friends hold it against the other.
- **Jealousy**: flirting with someone who's taken can get back to their partner, who sours on both of them.
- **Break-ups**: partners who fall out of love or come to dislike each other split up and become exes.
- **Marriage**: couples who've been together a few days and are deeply in love may propose. The whole settlement comes to the wedding and warms to them both. Spouses show as **Married to** on profiles. A married couple who fall apart divorce.
- **Rivals**: two settlers in love with the same person grow to resent each other.
- **Gifts**: settlers leave little gifts (wildflowers, a carved bird) for the one they love or their best friend.
- **Drifting apart**: people who haven't talked for a few days drift back towards neutral (partners and housemates keep in touch).
- **Hardship together**: going on an expedition together brings people closer (more so if they got hurt), so does fighting off a raid side by side. Partners run to meet each other at the gate when a party comes home.
- **At work**: working the same job beside a friend or partner is quicker, beside someone they can't stand is slower, and a settler whose partner is away or injured is too worried to work as well. Profiles show it.
Lines and rules: `data/game/social.json` (`tools/make_social.py`).

## Food, hunger and stats
- **Eating**: every morning everyone (you included) eats from settlement storage, mixing what they eat. A person needs 10 nutrition a day, scaled by their **hunger** stat. A new game starts with 300 nutrition of mixed food: 30 days for one person. Half rations count half a day toward starving; settlers who go **4 days without food die** (you can't die yet, but you'll be warned). A morning report shows who ate and how many days of food are left.
- **Crops**: lettuce (3 days), wheat (3), carrots (4), potatoes (5), corn (6), pumpkins (8). The more nutritious a crop, the longer it takes (2 + its nutrition in days), and each has its own yield. Pick the crop per field in the Work app. Cooks can also make **vegetable stew** (2 carrots + 2 potatoes, nutrition 18).
- **Food requests**: settlers eat from storage as usual, but now and then they ask for a particular food: a bubble with that food floats over their head. Each request is for a different food than the last (they go through every food before repeating). TALK to them and give it, or take it on: they work 60% harder for 3 days (a green arrow by their name in the Work app).
- **Missionary** (phone app): tracks quests. Requests settlers have made (food, love messages), what you've taken on, and what's done, with a tick or a cross for whether storage has enough and a Find button that points the settler out.
- **Stats** (totals of a settler's traits) all count:
  - **Drive**: how much and how fast they work (+/-18% a point; very low drive means days where nothing gets done; their work animations speed up or slow down too). Going hungry also slows them.
  - **Social**: every conversation moves relationships by +/-1.6 a point, sociable settlers chat more often and go along with others, prickly ones argue.
  - **Looks**: how fast others fall for them (+/-18% a point), how well flirting lands, and the first impression when they arrive (+/-3 a point).
  - **Hunger**: how much they eat (+/-18% a point).
  - **Sexuality**: who they're attracted to and can date (no trait: the opposite gender).
  Oral shows each settler's hunger, what they last ate, their work rate and what their stats do.

## Body proportions
Characters default to a smaller head on a taller body with longer legs (`BODY_PROP` in the web build). When seated they fold at the hips with their legs out in front.



### The gate
Infected left at the gate pound on it during a raid; it shakes and its health bar (top left, next to yours) drops. At 0 they tear it down and walk into the settlement. Untended, it also rots a little each day and falls down on its own. Settlers with the Build job tend it each day (5 timber), or stand at the gate and REPAIR it yourself (a rhythm minigame, 8 timber). A fallen gate is back up once it's repaired to 40%. Numbers: `combat.gate` in `tools/make_game.py`.
With 20 steel in storage, REINFORCE at the gate bolts steel plates onto both leaves: the gate then holds twice as much. The gate is solid boards, so you can't see who's outside. A stranger waiting there stays hidden until you choose "See them" (the trader's truck is always in view).

### Moving about
Settlers walk short distances and run long ones. On an expedition your squad runs whenever you run, and runs to catch up or to get to its place in a fight. Unarmed settlers run from infected that get inside the fence. Nobody can stand inside anybody else, infected included. Paths keep off walls and corners. Anyone caught on a corner or in a crowd re-plans and side-steps. In a fight, your squad fans out to both sides of you and keeps moving into place while shooting.

### Expeditions (Navigation app)
The Navigation app is a big map of the wild you can drag and zoom like a phone maps app: a 32.8 km square of forest with a few mountains (Greyhorn, Kestrel Peak, Ravensfell, Mount Ashby, Old Man of Larch), drawn on the fly, and **the Mossbacks** to the west of it once the Civil War is over (see below). Drag to move; pinch, scroll or use + / - to zoom (from the whole map down to single trees); double-tap to zoom in; the target button flies home; the layers button switches between **Map** (bright, with hill shading, contour lines, peak heights and forest names) and **Satellite** (the real canopy, tree by tree close up). Zoomed right in you can see your palisade and cabin.

**Changing course**: in the "On the road" list, the curved arrow next to a party lets you redirect them, whether they're on the way out, waiting at a place, or already coming home. Tap another place and the arrow button there, or **Home**. They turn round where they are; anything they've already picked up comes along.

There are no trails: there are **key points** (glossy pins, also listed as chips along the top): the **Infected cabin** (5 infected, 20 gold), Berry glade, Old campsite, Logging camp, Hunting lodge, Ranger tower, Mountain hut and Old quarry (`expeditions` in `tools/make_game.py`). Tap one and a frosted sheet slides up with its distance, travel time, height, infected and loot. Tick which settlers go (at least one must carry a shotgun; each survivor who joins has a 50% chance of bringing one), add food with +/-, and press Send: the party walks straight across country, shown as an orange marker moving over the map (green on the way home). Travel time comes from the distance, about 2.3 km per part of the day, from one part of the day up to three days each way.

How it works: `Terrain` (web build) makes heights from gradient noise plus a warped, ridged bump for each peak in `expeditions.map.peaks`, then colours each pixel (broadleaf, birch and conifer stands, alpine grass above the treeline, rock on steep ground, snow on the tops), shades the hills and draws contours. `NavMap` draws it in 256 px tiles per zoom level (cached, the next-coarser tile is stretched in while a tile is made, about 10 ms of tile work a frame) with pins, labels and parties laid over the top. Detail comes from more noise octaves as you zoom in, so the map stays quick zoomed out.

Most places sort themselves out (shotguns count most against the infected) and you read what happened in the report. At the **Infected cabin** the party waits for you: press **Lead** in Navigation and you see them on the spot. They act by themselves: armed settlers shoot infected they have a clear shot at, unarmed ones keep away, and everyone goes for the gold in the chest, then back to where they came in. Tap a portrait in the squad bar (or tap the person) to play as them and swap whenever you like. Movement uses pathfinding over the place's walkable tiles (`PathNav`, A* with straightened paths), so the squad and the infected find their way round walls, fences and trees in any layout. The house button takes you back to the settlement; if nobody leads them before the next part of the day, they sort it out themselves.

### Tapping settlers
Walk up to a settler and tap them: **Talk** for a chat (or their request or message, if they have one), or tap a job icon to give them that job.

### Debug app
On the phone: add materials, food and gold; new settlers; shotguns for everyone; heal; god mode; skip time; start a raid; damage, break or fix the gate; finish travel; put a party at the infected cabin and lead it; reset places; unlock all research.

### The forest and hunting
Outside the palisade the forest goes on all round the settlement to an invisible border (`wild` in `tools/make_game.py`: border, meadows, trees). Deer and cattle graze in herds in the meadows. Walk up quietly (running or getting too close scares them; deer are jumpier), then press **SHOOT** or tap an animal to pick it, and the shotgun aims and fires. Wounded animals run slower. Walk up to the carcass and **BUTCHER** it for raw meat (deer 4-6, cattle 8-12). A herd that's been hunted is back the next morning. The far trees are drawn in chunks the camera can skip, so the big forest stays quick.

### Weapon slots
You and every settler have a weapon slot (Oral: under their picture; Work app: on each settler's row). It shows the shotgun, tactical rifle, revolver, six shooter or golden revolver they carry (as pixelated pictures of real public-domain gun photos, like the food), or a dashed outline when it's empty. The little box button takes the weapon out and puts it in settlement storage; tap the slot to pick a weapon from storage (with how many are there) and equip it. Your own slot decides what you fight with at home: empty it and you can't shoot (no SHOOT, no shells shown); put the rifle in it and you fire the rifle. You can swap even for people who are out on an expedition. While you lead one, tap the gun badge on someone's squad card to give them a weapon from storage, swap weapons with someone else in the squad, or send theirs back to storage. Newcomers sometimes bring a weapon: a six shooter (10%), a revolver (5%) or a shotgun (25%) (`join_weapons` in `tools/make_game.py`). The Debug app has every weapon: +1 to storage, arm everyone with it, or take all weapons away. Code: `Arms` and `weaponSlot` in the web build (`Game.state.armed` for you, `r.arm` for settlers).

### Revolvers
The trader sells a revolver, and newcomers sometimes bring a six shooter (a nickel frontier six-gun with a long barrel and an ivory grip, a little quicker and harder-hitting) (six shots, quick single shots, reloaded a cylinder at a time). It rides on the right hip. Drawing it is a cowboy quick-draw: the hand snaps to the hip and the gun comes up spinning round the finger. To reload, the barrel goes up by the shoulder, six rounds go in, and the cylinder is flicked shut with a spin. When you stand still for a while with nothing to shoot at, you show off: sometimes you toss it up spinning and catch it, sometimes you give it a long twirl round your finger, then holster it. The golden revolver is unique, a secret reward from Fleshheart Cave: it hits harder and fires faster.

### Talking: visual-novel style
Everything a character says is shown in a visual-novel box: a big glossy portrait, a name pill, and the line typed out. Tap the box, or press Enter or Space, to finish the line or go on to the next. Choices, when there are any, come up under the last line. This covers settlers, Dr. Vale, the trader Marlow, visitors at the gate, requests and love messages, and settler conversations you listen in on. Menus such as jobs and trading stay menus. Code: `VN.say(lines, { choices, gate, info, onDone })`.

### Valley Biolab: DORFic style
The biolab is a three-floor DORFic building (layout: `tools/valley_biolab.py`, 52 x 64 tiles a floor, halls up to 10 tiles wide).
- **Look:** glossy orange walls with a white skirting, a white light cove and solid white wall tops; clusters of glowing ring lights; big round light windows; flat white resin floors with an orange inlay along the walls. No floor signs.
- **Walls and floors** are built in the game from the grid, not per tile: each wall line is one continuous piece whose layers wrap round corners, and each floor is one flat painted surface. The walls along the south of a room stay low so you can see in.
- **Furniture** is all modelled in Blender (`lab_*` in `tools/blender/build_models.py`): lounge chairs, reception desks, tables, shelves, consoles, benches, crates, specimen columns, stair flights, the armory door, the tumor heart, the flesh membrane, the barricade and the beast.
- **Stairs:** you walk up and down them. Two flights (receiving hall to floor 2, east lab to floor 3) rise 1.8 tiles; the squad and the camera climb with you, and walking off the top (or the foot of the stairwell) takes the squad to the next floor.
- **Floor 2:** the tumor heart, guarded, seals the armory and its rifle.
- **Floor 3, the secret wing:** at the back of the flesh ward is a membrane of flesh. TEAR THE FLESH to find the lair of a fleshy crawling beast (`beast` in `infected_variants`: slow, very tough, hits hard, stays near the office it guards). Behind a barricade, Dr. Iris Vale has shut herself in with a table. With the beast dead, RESCUE her. Finding her is what puts **Fleshheart Cave** on the Navigation map (it's hidden until then, unless you've already been). She asks to come with you: **Come with us** and she joins the settlement as a Scientist and walks home with the squad; **Make your own way** and she gives you 5 gold, draws a revolver and shoots her own way out to the stairs. She always looks the same (fixed character in `BIOLAB["secret"]`). Talk to her at the settlement and she tells her story a line at a time: the nine researchers working on a cure, how they died one by one, and the cave under Mount Ashby where the lab dumped its worst samples (Fleshheart Cave).

### Fleshheart Cave
A one-time quest on the map (`tools/fleshheart_cave.py`, 60 x 60 tiles a floor). It is four floors of flesh and rock packed with 500 infected (80, 100, 120, then 200 at the bottom). You start at the mouth and go down: walking down a rock flight takes the squad a floor deeper.
- **Floor 2, the Gullet:** a sinew gate blocks the way. Find the glyph that shows three coloured orbs in order, then wake the three nodes in that order. If you get the order wrong, the cave screams and more infected come.
- **Floor 3, the Boiling Vein:** scalding plasma creeps out of a bubbling vent (rising bubbles, embers and steam) and burns and slows anyone in it (the infected too). It only reaches so far, and its edge surges and ebbs every 14 seconds: at low tide there's always a dry way round the vein to both valves and the stairs down (`tools/fleshheart_cave.py` checks this); at a surge the crossings flood for a few seconds, so wait for the ebb. Each valve you shut pulls the tide back; shut both and it drains.
- **Floor 4, the Heart:** 200 infected and a huge flesh heart. A few seconds after you arrive the heart shrieks and the whole chamber comes at you at once: up to 70 on their feet at a time (more pour in as they fall), running faster than usual and fanning out to surround the squad (they follow a shared route map, `Biolab.flow`, so the horde stays quick). Shoot the heart (your squad always shoots the infected first). When it falls, it spews gold, the gold chest rises (100 gold), and a shaft of daylight opens to CLIMB OUT.
- **Cave models:** the spire, pillars, heart, valves, vent and gate are Blender models (`tools/blender/build_models.py`): veined, sculpted flesh with gold seams, studs and bone spurs.
- **Chests:** every quest item (the gold here, the revolver on floor 2, the biolab's tactical rifle, the cabin's gold) sits in the same Blender chest (`loot_chest` with a hinged lid) with a pixel-art panel of the item on its front, and the item's icon floating over it until it's taken.
- **The secret:** clear the cave with nobody ever going down, take everything, and the squad also finds a unique golden revolver.

### Ashby
A small highway town on Highway 9, a point on the map (`tools/ashby_town.py`). Highway 9 runs through it as Main Street, past a little square, St Mary's church, a grocery, diner, hardware store, pharmacy, bakery, Hank's Bar, the post office and the Gas & Go, with houses off a side street. The town is barricaded: wrecked cars, sandbags, concrete barriers, tyres and plank barricades block the alleys and side streets, and the south line has been breached where the highway comes in. 116 infected wander the streets and shops (sprinters, crawlers, spitters and tanks among them). It's a one-time trip that you lead yourself. Walk into a building and its roof and upper walls fold away so you can see inside.
- **Loot:** a house with 500 timber stacked inside; the church with a tactical rifle and a statue of Jesus (Jesus made in the game's own character style, arms open, on a stone plinth); food in the shops (potatoes, carrots and corn at the grocery, bread at the bakery, stew at the diner, meat at Hank's Bar); cloth at the hardware store; lanterns at the gas station; gold at the post office; and an extremely large bowling pin behind one of the houses.
- **Take it home:** the bowling pin and the statue go to storage and can be put up anywhere outside from Build mode.
- **On the map:** Navigation draws Highway 9 and the town itself, with its streets and buildings when you zoom in.

### Camp Kessler
An army quarantine camp beside Highway 9 that was overrun, a point on the map (`tools/quarantine_camp.py`). High chain-link fences topped with barbed wire box in eight holding pens, and the pens open onto narrow lanes. 280 infected are packed into the pens and lanes, and they wake in big numbers as you get close. Taking the rifles, or breaking the lock on the barracks, sets off the camp siren: every infected within earshot comes for the squad at once as a horde. It's a one-time trip that you lead yourself.
- **Loot:** 3 tactical rifles in the armoury shed; a crate of Molotov cocktails; gold in the command post; and in the supply depot, 200 timber plus crates of 50 steel and 50 stone.
- **Sgt. Cole Reyes:** an army survivor chained inside Barracks B. Break the lock and he joins your settlers with his own rifle, fights his way home with the squad, and tells you how the camp fell.
- **Molotov cocktail:** a weapon for the weapon slot that never runs out. It's lobbed overarm and leaves a patch of fire for 6 seconds. Infected in the patch catch fire and keep burning after they leave it, and most burn to death (tanks can survive). Party members and settlers defending the settlement throw them too.
- **Steel:** a new building material, alongside stone.

### Cattle
The cattle are Blender models (`cow` in `tools/blender/build_models.py`): a broad, deep barrel with hips and shoulders, a short, broad head with a pink muzzle, horns, ears and eyes set into the skull, and a pink udder with teats.

See `docs/HANDOFF.md` for a guide to the whole project.

## Defences, human raids and Group Activity (web)
- **The monolith** stands far out in a glade in the forest north-west of the gate (tile 4, -27), turned to face the settlement. It's an ancient standing stone in the same soft low-poly look as the rocks and trees: a tall weathered slab with moss on its crown and foot, and a ring of glowing aqua runes round a glossy crystal on its dressed front face. Five smaller standing stones ring it, with a gap at the front where a path of stepping stones leads in. Round its grassy mound are small aqua crystals, ferns, mushrooms and flowers. You walk round the ring stones (`Mono.blocks`). Walk up to it and press **STONE WALLS** (the button shows the cost, 250 stone and 50 steel, ticked off against storage) to rebuild the whole palisade and the gate in stone. A stone gate holds three times as much as a wooden one and never rots. Upgrading plays a **cutscene**: your character steps back and looks up, a beam of light rises from the monolith while the letterboxed camera circles low around it, then the camera flies to the north wall, where the wooden palisade and gate sink into the ground and the stone walls rise in a cloud of dust. Enter or Space skips it. The stone walls are dressed stone courses with merlons and moss. The stone gate is a gatehouse: two octagonal towers with glossy blue roofs and green banners, a voussoir arch with a keystone crest, battlements and an iron grille, and oak leaves in a steel frame. Code: `Walls`, `WallCut`, `buildFence`, `buildMonolith`; data `HS.combat.monolith`.
- **Turrets** (build menu > **Defence**, 1 tactical rifle and 25 steel, put up by builders): a tactical rifle with a scope and a blue shield on a standalone steel tripod. Once **Sandbags** is researched, walk up to a turret and press **SANDBAGS** (15 cloth, 2 stone) to ring it with sandbags: it steadies the gun, so more of its rounds hit. Each turns to the nearest enemy in range (infected, Buck or raiders) and fires. They're poor shots (about half their rounds hit, where you and your settlers almost always do), and a missed round flies on and hits the first body in its path, **including you and your settlers**. To keep them cheap, targets are picked four times a second, each shot is a single ray test, and tracers come from a small reused pool. Code: `Turret`; data `HS.combat.turret`.
- **Combat stat:** every hit you or a settler lands does more damage the higher the shooter's combat stat (x(1 + 0.08 x combat), never below x0.6). `Gun.might(uid)`.
- **Human raids:** from day 4, about a third of raids are a gang of armed raiders (shotguns, revolvers, tactical rifles) instead of the infected. The richer the settlement, the bigger the gang (2 plus 1 for every 40 wealth, up to 9). They walk down the north road, shoot the gate down and come in shooting. Each one carries 1-4 gold that's yours if you kill them. Left overnight, they take 30% of your gold and some food. Code: `Gang` (reuses Buck's `Raider` behaviour); data `HS.combat.human_raid`.
- **Group Activity missions:** every 3 days (from day 3) a group of survivors makes camp somewhere on the map and a mission about them turns up in **Missionary**. Each description is put together from the group's name, leader, what they did (some serious, some silly: a raccoon king, a talent show for hostages, forty jars of pickles) and how they came to your attention. Accept it to put their camp on the Navigation map. **Smaller groups camp closer to home.** Send a party: armed survivors count for more than the infected. If the party wins, it brings home the key loot (gold, or a weapon plus a little gold). One group in a thousand has the **golden revolver**. Camps move on after 6 days. Code: `Groups`; data `HS.groups` (`tools/make_game.py`).
- Debug app: Missions > Trigger: Group Activity, Human raid now; Defences > Stone walls kit, Turret kit.

## Starlit Dreams: the 1980s mall (web)
- **Starlit Dreams** (story mission): shows up in **Missionary** on day 10 (or Debug app > Missions > Trigger: Starlit Dreams). A voice on the radio talks about survivors who barricaded the electronics shop in the Starlit Dreams mall. Accepting puts the mall on the Navigation map, at the end of **Starlit Drive**, a new road east of Ashby.
- **The mall** (layout: `tools/starlit_mall.py`, 96 x 72 tiles a floor, two floors joined by two escalators) is a neon 1980s mall with about **2250 infected**: 1000 downstairs and 1250 upstairs. It has diamond and checker tile floors, neon tube lighting along long halls, palm trees, benches, a fountain under a glass atrium, and glowing shop signs.
  - **Lower level:** a food court with pillars ringed in yellow neon, an arcade with a galaxy carpet and cabinets, a furniture store whose sofa, armchair and lamp you can take home, video, candy, shoe, record and fashion shops.
  - **Upper level:** a department store that has turned into a **fleshy floor** packed with infected, a cinema with rows of seats and a playing screen, beauty, book, toy, sport and pet shops, and **Neon Circuit**, the barricaded electronics shop.
  - Some areas are infested (the food court, the halls, the flesh floor, the dark cinema); others are eerily quiet with only a straggler or two (the arcade, the furniture store, the toy store, and Neon Circuit behind its barricade). Enemies are mixed: standard, crawlers, sprinters, spitters and tanks, with more crawlers and tanks on the flesh floor.
- **The barricade:** TEAR DOWN THE BARRICADE across the Neon Circuit door. The crash wakes everything nearby (up to 56 at once). Inside, the wall of TVs and the TV behind the desk play the game's broadcast. You can pick up the TV behind the desk, and the **Radion** stands on a pedestal: a yellow box with a radioactive symbol and glowing green valves. Take it, then extract at the entrance to finish the mission (15 gold). The Radion is a placeable item with a green glow.
- **Loot:** 21 pickups across both floors (gold, food, cloth, steel, lanterns, a shotgun, popcorn from the cinema). The banner counts them.
- Code: `Mall` (floor textures, neon, railings, signs, barricades), the Biolab dungeon framework (`buildBiolabFloor`, `Biolab`), `STORY.starlit`. Models: the `mall_*` and `radion` models in `tools/blender/build_models.py`.

## "Don't tread on me", the flatscreen TV and being knocked out (web)
- **Don't tread on me** (story mission): shows up in **Missionary** on day 3 (or Debug app > Missions > Trigger) with a description, goal and reward; press **Accept**. Buck, a man with a shotgun, walks down the north road, blasts the gate down (20 damage a shot, so a steel gate takes twice as long) and comes in shooting whoever is nearest: you, settlers defending, or anyone out and about. He's a raid of one (`Raid.st().raider`), so armed settlers fight him and your gun targets him. Kill him for 5 gold. If he's still around overnight, or knocks you out, he takes up to 5 gold and leaves, and the mission fails. Code: `STORY`, `Story`, `Raider`.
- **Knocked out** (by Buck or the infected): a whole day goes by with no work done (nothing is worked, built or grown; people still eat and Marlow still comes and goes) and you wake up in your own bed with a report of what happened (`loseDay`, `wakeInBed`).
- **Flatscreen TV** (2 x 1, sold by Marlow for 5 gold, then placed with the hammer): plays an emergency broadcast on a loop - the Civil Defense emblem on a blue screen under live static, changing captions and the odd glitch. It's "tall", so it can't go under things hung on the wall either. Model: `tv()` in `tools/blender/build_models.py`; screen: `def.screen`, drawn by `drawTV`.

## Traders at the gate (web)

A trader arrives every one or two days and stays for the day. The morning report names the visitor. At the gate, choose **See them** for a closer look or **Trade** to buy and sell. If a prospective settler is waiting too, you can switch between them in the dialogue.

- **Marlow Malignant** drives a black pickup. He buys all trade goods and sells a mix of food, materials, weapons and home furnishings, including the upright piano (7 gold) and velvet ottoman (3 gold).
- **Rook Mercer** is a mercenary who travels in a Humvee called Dolly. He trades weapons, including the Cinder scattergun (12 gold), Comet carbine (16 gold) and Arc repeater (19 gold). He also stocks the Service pistol (15 gold), Sniper rifle (18 gold) and Compact SMG (21 gold). Equip them from storage in the usual player or settler weapon slot.
- **Nell Pike** arrives in a yellow lumber truck. She buys timber, stone, steel and cloth and sells discounted bulk loads.

After Nell, the rotation starts again with Marlow. Ask him **What's new?** to hear about this visit's wall and floor designs and two featured weapons. The Buy tab marks them with **This visit**. Reloading keeps the same selection. Timber, other supplies and furniture are always in his truck. Quest-exclusive wraps stay out of the market.

## The brick house and houses you can walk into (web)
- **Brick house** (level 2 housing): in Build > Homes once **Steelmaking** is researched. It costs 25 steel and 200 stone, and builders put it up over about 3 days. It's a two-storey Blender model (`brick_house_outside` in `tools/blender/build_models.py`). The house itself is 3 x 3 tiles and sits on a 4 x 4 plot. The walls are laid brick by brick in running bond, with a stone plinth, quoins and a string course. It has white sash windows with stone lintels and keystones, window boxes, a slate roof where every slate is its own shade, two chimneys with clay pots, gutters and downpipes, a pedimented porch on columns and a glossy green front door with a fanlight. Out front there's a walled garden with gate piers, an open iron gate, a flagstone path, hedges, a log store, a bench, bay trees, a lamp and a water butt.
- **Inside** it's 7 x 7 tiles (`brick_house_inside`). It has oak floorboards, exposed brick above a painted panelled dado, timber wall plates, four tall sash windows with curtains, brass wall lamps and a shelf of jars and plants. It holds up to **4 beds** and starts furnished with 2.
- **Every home can be entered and furnished**: the first cabin, built log cabins and brick houses. Walk up to the front door to go in. Each house keeps its own furniture (`state.interiors[id]`), which you arrange with the hammer. Wooden houses take up to **2 beds**. Residents sleep in their own house's beds and read there when researching. **Work refusal:** a settler without a bed of their own counts the nights. After 2 or 3 (fixed for each settler), they refuse to work until they get one. A red badge shows by their name in the Work app, and the morning report warns you a day before. Give them a bed and they're back at work straight away. Code: `Strike`. If you're knocked out you wake up in your own house. Data: `HS.houses` (`HOUSES` in `tools/make_game.py`). Code: `useHouse`, `placedIn`, `housePlaced`, `houseDoorAt`.
- **Furniture for homes**: inside a home, the hammer has a **Furniture** tab. The merchant sells a sofa (6 gold) and armchair (4), both seats you can sit on, plus a house plant (2), floor lamp (3), grandfather clock (6), landscape painting for the wall (3) and fish tank (8). You make a coffee table (8 timber), bedside lamp table (10) and chest of drawers (12) after Rudimentary crafting, and a bookcase (15), writing desk (18) and wardrobe (20) after Woodworking, with the hammering minigame, right where you place them. A half-made piece stays as a pale outline with CRAFT next to it. Models: `FURNITURE_BUILD` in `tools/blender/build_models.py` (kept light: the sofa is about 2,700 triangles, cushions use `pillow()`, books are batched boxes). Data: `FURNITURE` in `tools/make_game.py`.
- **Moving furniture**: everything inside a home, the fireplace included, can be moved, rotated or stored with the hammer. Tapping a tile picks whatever stands on it, so things against a wall are easy to grab.
- **Wallpapers and floors**: the merchant sells 4 wallpapers (Aqua stripe, Sage trellis, Sky bubbles, Pine boards) and 4 floor sets (Chequer tiles, Oak parquet, Terracotta hex, Aqua carpet) for 3 gold each. Inside a home, open the hammer and pick the **Decor** tab: tap a design to put it up (it uses one roll or set) or "Original" to go back to the room as built. The design you take down goes back to house storage. Each house remembers its own (`state.decor[houseId]`). A wallpaper becomes the room's walls (solid walls papered inside, capped on top, windows cut through): the room's own walls are hidden while it's up, and a floor set hides the room's own floor. Each room is three meshes, `<room>`, `<room>_walls` and `<room>_floor`. Sky bubbles has glossy see-through soap bubbles with a rim, inner glow, rainbow sheen and glint. The designs are Blender meshes: `paper_<design>_<cabin|brick>` and `floor_<design>_<cabin|brick>` (`wallpaper()` and `floor_skin()` in `tools/blender/build_models.py`), and the shop items use `swatch_wall_<design>` / `swatch_floor_<design>`. Code: `Decor` in `web/template.html`.
- **Blender models everywhere**: the TV, lamppost, park bench, planter, scarecrow, signpost, crafting table, mining pit and farm plot are now Blender models too. Their old parts lists are only a fallback.

## Emotes (web)
Press **G** on a keyboard, or **tap the movement stick twice** on a phone, to open the emote wheel: a frosted-glass disc of eight glossy bubbles. Hover a bubble to see its name in the middle. Pick one by clicking it or pressing 1-8. Esc, or tapping outside the disc, closes it. Moving, trouble nearby (anything your gun would go for) or being busy ends an emote.
- **Wave** and **Cheer**: short and one-off.
- **Desert dance** (the green bubble): a 16-beat line dance that loops until you move. Each arm in turn goes out front, turns palm up, goes to the other shoulder, behind the head, to the other hip and to the back pocket. Then comes a hip wiggle, then a hop and a quarter turn. At home, settlers outside within 12 tiles may come over, line up beside you and dance in step for 5-12 seconds (usually at least one does). Out on a mission, two of the squad join in once no infected are in range.
- **Weapon flip**: hold your weapon out, toss it up spinning, catch it and twirl it round the trigger finger. It works with whatever is in your weapon slot (shotgun, rifle, any six-gun, even a molotov), or a shotgun if you carry nothing.
- **Four poses with your weapon**, held like idle animations until you move: **Shoulder arms** (resting on the shoulder, looking about), **On guard** (held across the chest), **Low ready** (muzzle down, scanning left and right) and **Inspect** (turning it over and looking it up and down). Gun bubbles carry a small green dot.
Your real gun stays holstered: the emote puts a copy of your weapon in your hand. Code: `Emote`, `EMOTES`, `EMOTE_SVG`; `Emote.npcDrive` drives the settlers and squad members who join in.

## The National Guard and the secret bunker (web)
- **Factions:** Oral has a **Factions** tab (the green flag next to Home). Each faction shows its emblem, its leader, a line about them and a bar from **-100 to +100** with the band it falls in: **Hostile** below -10, **Neutral**, **Ally** from +75 (as in a colony sim). For now: the **National Guard** (Sgt. James Haroldson, +25), **Road gangs** (-60) and **Drifters** (Buck, -20). The values live in the save (`Game.state.factions`) and `Factions.change(id, by)` is there for later; nothing moves them yet. Data: `FACTIONS` in `tools/make_game.py`.
- **Fort Road** (story mission): on day 7 (or Debug app > Missions > Trigger: Fort Road) the Guard turn up themselves (`GuardCut`): once you're outside and free, a letterboxed scene shows their **humvee** coming down the north road and pulling up by the gate, and Sgt. James Haroldson and two soldiers walk up. He asks you in the visual-novel dialogue: **WE'RE IN** (green) accepts, **NOT YET** leaves it in **Missionary**; either way they drive off. The mission's own text stays vague ("The National Guard needs a hand with something down Fort Road"). Accepting puts the **Secret bunker**, at the end of a new road off Highway 9 just north of Ashby, on the map. Story missions can do this with an `arrive` hook.
- **The bunker** (layout: `tools/guard_bunker.py`, 64 x 64 tiles a floor, four floors going down, **1200 infected**): heavy diamond-plate floors with hazard stripes along every wall, olive steel walls with a yellow and black band, caged strip lights, vents, lockers, cots, racks, consoles and containment tanks.
  - **1 Motor pool** (250): the ramp in, the Guard's **humvee** in the bay, and **Old Glory** hanging on the briefing room wall: a unique US flag you can take home and hang.
  - **2 Armory** (350): an **assault rifle** in the armory cage.
  - **3 Containment** (300) and the boss: the **flesh ball**, a ball of flesh and fused infected about 2.5 tiles across. It builds speed towards whoever is nearest but steers badly: momentum carries it past, a sway pulls it off line, it lurches at random and bounces off the walls. Anything it rolls over is hurt and **squished flat** for a moment (can't move or shoot), the infected too, and every infected it crushes heals it. 9000 hp.
  - **4 Command** (300): the **advanced military radar** the Guard came for. Take it and a **freight lift** takes everyone back up (or walk out the way you came).
- **The Guard squad:** Sgt. Haroldson and three soldiers (Ortega, Kowalski, Reyes) go in with your squad. They lead the way to the radar, floor by floor, never more than 6 tiles ahead of you, and wait at the stairs; they shoot in bursts, step back from anything too close, dodge the flesh ball, heal when it's quiet and get back up 12 seconds after going down. They do half damage, so the fight is still yours. The infected go for them as much as for you.
- **Reward:** the Guard keeps the radar; you get **30 gold, 15 cooked chicken and a National Guard flag** (hang it on a wall).
- **Assault rifle:** a better tactical rifle: 30 rounds, rapid fire, range 11, a little less per hit.
- **Wall banners:** both flags hang on inside walls like the deer head (build mode puts them on a wall). Bunker loot chests are olive **footlockers** (`bunker_chest`). The assault rifle's icon is a 32 x 32 pixel sprite like the other weapons, drawn by `tools/item_images/draw_assault_rifle.py` (`make_item_images.py` keeps it).
- **Fixes:** Marlow Malignant's trade list scrolls; z-fighting fixed on bunker walls (wall tops sit below the skin caps, lights and vents stand proud), chest labels, cabin shingles and gables, and every double-sided cloth (the game material draws both sides, so the models no longer carry a reversed copy). The community centre and cabin roofs have a solid deck under the shingles, so they're no longer see-through. The camera's near plane is .8 (phones have a coarser depth buffer).
- Code: `Factions` (Oral tab), `Allies` (any faction's people on a joint mission: `LAB.allies`, looks and stats in `HS.factions.allies`), `Ball` and `Squish` (the boss), the bunker theme in `buildBiolabFloor` / `labFloorPlane` / `BUNKER_SKIN`, `STORY.guard_bunker`. Models: `humvee`, `us_flag` / `guard_flag` (the rods they hang from; each flag is a picture painted on a canvas and laid on a rippled cloth: `BANNERS` / `bannerMesh` in `web/template.html`), `assault_rifle`, `flesh_ball`, `radar` and the `bunker_*` kit in `tools/blender/build_models.py`.
- **Streamlined:**
  - every weapon's stats, model, muzzle and how fast settlers fire it are one entry in `COMBAT` (listed in `COMBAT["weapons"]`); the game reads them through `WEAPON` instead of separate tables, so a new gun is one data entry plus a model;
  - a settler's weapon is just `arm` (`Arms.give` / `Arms.ofRec`; old saves' `rifle` flag still reads);
  - missions declare what they need: `map` (the place it puts on the map), `objective` (the loot key that completes it on the way home) and `items` (rewards besides gold), so the Starlit Dreams and Fort Road missions share one path, and Debug lists a trigger for every mission;
  - dungeon exits can wait on any loot key (`needs`) and use any model; `Expedition.bodies()` is everyone the infected target.

## Main Quests and the Road Blockade (web)

- **Main Quests:** story missions in a series (`series: "main"`) sit together at the top of **Missionary** under **Main Quests**, finished ones listed with a glossy green tick; side missions follow under **Missions**. Fort Road is the first.
- **Road Blockade** (main quest): it arrives 5 days after Fort Road is done (`after: { id, days }`), when Sgt. Haroldson's humvee pulls up again with a new pitch. The mission text stays vague: Highway 9, north of Ashby, blocked by wrecks, "a few hundred" infected.
- **The map** (`tools/road_blockade.py`, 44 x 172 tiles, outdoors): the highway on separate tiles (lanes, dashes, gravel shoulders, grass and dirt verges with flowers), a line of burnt-out and intact cars with three gaps, an improvised hut, a TV on the road, supply crates dotted along it, and an invisible wall past the cars so you can see a little way on down the road. The map view says about 250 infected; there are about 4,400 out there.
- **The event** (`Blockade`, timings in `EX.road_blockade.event`):
  - The road starts quiet. Cross the line near the cars and a cutscene shows the dead pouring through the gaps: **RETREAT!**
  - Back at the Guard's sandbags, a bomber and two strike jets come in low. They radio the Guard for somewhere to land, and Haroldson says that if they can clear the road it may be safe.
  - **The air strike** is a playable cutscene to the first track (`audio/mud-in-my-boots.mp3`). For two minutes thousands of infected flood down the road while the strike jets and the bomber bomb them. Every bomb shows a red circle with a glossy warning badge first. A blast throws the infected into the air, where they come down dead (charred near the middle), and leaves burning ground. Friendly fire is real.
  - Then **the landing**: the bomber comes in over your heads and rolls down the road. Red chevrons mark the strip, and anyone on it gets flattened.
  - Defend it (a green hull bar). The crew (Capt. Rosa Vance and Lt. Marcus Bell) then climb down and pick off what's left. They give you an exclusive **Barracks wall wrap** and **Barracks floor**.
  - Wiped out, or the bomber overrun: back to the start of the flyover with the music from the top.
  - **The boss:** the **Mega Flesh Roller** smashes through the cars to the second track (`audio/mud-in-my-boots-2.mp3`), with a health bar. It is a charging bull. It winds up behind a red arrow, charges dead straight a long way and barely steers, skids, then rolls back at you. It bounces off the wrecks, flattens whatever it rolls over and absorbs the infected it crushes. The Guard and the crew kite it from the side.
  - When it dies it bursts, throwing about 50 infected out across the road, and drops an exclusive **Tumor wall wrap** and **Tumor floor**.
  - The Guard do their own thing throughout: they hold their posts, dodge the bombs, the strip and the roller, and drop back when hurt.
- **The crowd** (`Horde`): the infected are the game's own infected (`makeInfected`), baked once into a sprite atlas: 6 looks x 8 facings x 4 walk frames, from the gameplay camera's angle, plus a dead pose. They are drawn as one instanced billboard mesh and walk a shared flow map. The front ones turn into real infected as they come into range (48 at a time). Every death leaves a body on the road.
- Exclusive decor (`"exclusive": true`) only shows in the build bar once you own it.
- **Reward:** 20 cooked chicken up front (plus the wraps from the crew and the Roller).
- **The Air Force** (`HS.factions`, `"hidden": true`) only appears in Oral's Factions tab once you meet them, when the bomber radios in. They start at **+25** (`Factions.meet`).
- **Music** (`Music`): each track is one `<audio>` element, reused. Phones (Safari above all) only let a page start audio inside a tap. So on the road, your first tap starts each track muted and pauses it again, which unlocks it, and the game loop can then start it later. If a track is still refused, it starts on your next tap.
- **The Guard's armour:** an 8-wheeled **APC** and a main battle **tank** are parked on the verges behind the Guard's checkpoint, facing the blockade. The **humvee** was remodelled, and the forest keeps a clear lane (x 17.6 to 25.2, north of the fence) for its drive to the gate (`in_lane`, `tools/make_game.py`). All three are painted in the same woodland camouflage (`_camo`): olive, field green, earth brown and black, with dust low down. The tank's tracks are built from separate shoes laid round the wheels.
- Models (`tools/blender/build_models.py`): `bomber` (with `bomber_prop`), `strike_jet`, `bomb`, `mega_roller`, `humvee`, `apc`, `tank`, the burnt and intact cars, the hut and the decor wraps. The aircraft have the same light painted-metal mottling as the log cabins.

## Civil War: the Ravensfell Bunker (web)

- **Civil War** (main quest): it arrives 4 days after the Road Blockade. Sgt. Haroldson only says he has something to tell you, and that it has to be in person. When his humvee pulls up, he explains: the Guard has got communications back, they have found the **Ravensfell Bunker**, and they need to go now to reach whatever's left of the government.
- **The map** (`tools/ravensfell_bunker.py`, 40 x 62 tiles, outdoors): an access road climbs onto a concrete apron under a granite cliff. In the cliff is the Department of Energy's hangar, with a heavy garage door, a portal with hazard stripes and a DOE sign. Behind it are a lit hangar bay, a back doorway, and a second bay where the tank is kept. The apron also has a helipad with a DOE helicopter, a sandbag line, concrete barriers and a burnt-out car to use as cover. Molotovs and cooked chicken are lying about.
- **The ambush** (`CivilWar`, numbers in `EX.ravensfell_bunker.war`):
  - Walk up to the door with the Guard. Haroldson knocks and asks who's in charge. A voice on the intercom says the bunker answers to the legitimate government, that the Guard isn't part of it any more, and that they must leave the mountain. Before he can answer, the door flies up and the Department of Energy opens fire, with no chance to leave.
  - Three waves come out of the garage, with a health bar for each: 8 soldiers and a humvee, then 10 soldiers with a humvee and an APC, then 12 soldiers with an APC and a tank.
  - **DOE soldiers:** black uniforms and plate carriers, black helmets with a night-vision mount, and full-face respirators (rimmed tinted lenses, a voicemitter, an olive filter on the cheek, head straps). They fire assault rifles in bursts. They run out to cover, and they stagger when hit.
  - **The humvee:** half of them come with a gunner, visible in the turret hatch. Only a humvee with a live gunner uses its machine gun.
  - **The APC:** it drops 4 troops and pops red smoke. It fires bursts from its cannon (3 rounds that splash) and from its machine gun.
  - **The tank:** a heavy shell that shows a red warning circle before it lands, and a light coaxial machine gun.
  - Vehicles are armoured, so bullets do less damage to them. RPG and other blasts ignore the armour. Wrecks burn.
  - The Guard and your squad dodge the red circles. Wiped out: the wave starts again.
- **The finale** (cutscenes):
  - The door slams shut. An energy worker is loading bricks of cocaine into the helicopter; Haroldson grabs him and bangs his head on the trunk.
  - The door rolls open with Haroldson standing in front of it. He tells you that you can't come in, and the Guard go in without you.
  - Inside, they open a weapons crate and find an RPG. Ortega nods to Haroldson, who slings his rifle, shoulders the launcher, aims and blows open the barricaded back door. Behind it is a tank, and the Guard cheer.
  - The Guard carry jerrycans through to the tank and fill it up. Haroldson then walks out and hands you the RPG.
- Everything said in the cutscenes is visual-novel dialogue; the rest is shown as action, with no big captions.
- **Reward:** the **RPG**, 15 gold and 10 bread.
- **The RPG** (`HS.combat.rpg`, a weapon you can equip): before each shot it shows a red warning circle where the rocket will land. It has heavy recoil (a back blast that pushes you back, and screen shake). The rocket trails smoke and does splash damage across 2.2 tiles. Friendly fire is cut to 30%. It holds one rocket and takes 2.4 s to reload. Its pixel icon is drawn by `tools/item_images/draw_rpg.py`.
- Models (`tools/blender/build_models.py`): `rf_cliff` (with `rf_cliff_w`, `rf_cliff_e` and `rf_bay`; a model must stay within ±16 units, so the cliff comes in pieces), `rf_door`, `rf_barricade`, `rf_debris`, `rf_helipad`, `doe_heli` (with `doe_heli_rotor`: a black utility helicopter with a blue DOE band, framed cockpit glazing, an open cargo door with troop seats, engine intakes and exhausts, and a tail rotor), `coke_brick`, `coke_crate`, `weapons_crate` (with its lid), `rpg`, `rpg_rocket`, `jerrycan`, `doe_helmet`, `doe_mask`, `doe_vest`. The DOE's humvee, APC and tank are the Guard's models, repainted black and gunmetal at runtime (`CivilWar.init`).

## The Mossbacks: the far west (web)

- **Where:** the far side of the map from Ashby. It adds 14.3 km of country west of the home woods: the **Cedar Rainforest**, the **Salal Coast** down to the Pacific, and **Mount Kalama**, a snow-capped volcano (`expeditions.map.cascadia` and the peaks and labels in `tools/make_game.py`).
- **Locked until the DOE bunker:** until the Civil War mission is over (won or lost), the Mossbacks are under soft white cloud on the map, with no names, pins or roads showing. When it ends, a toast says "The clouds have lifted over the Mossbacks" and Navigation opens on Cedar Hollow (`Expedition.westOpen`). Its places use `unveil: {story: "civil_war", done: true}`.
- **Its own colours:** emerald moss and meadow, deep blue-green fir and cedar instead of the home woods' bright greens. The line between the two wanders. There is a sandy beach and a pale-aqua sea that deepens offshore (`PALC` in `Terrain`). On Satellite it is darker and wetter.
- **Places:**
  - **Cedar Hollow:** a ranger station in the old growth. You can lead a party there (`tools/cascadia_grove.py`, 44 x 60 tiles, 34 infected, rangers' gold, cloth, smoked salmon and 150 cedar).
  - **Port Alder:** a coastal town, only reached by the Guard's helicopter in the mission below. Navigation draws its real streets, blocks, courthouse and landing zone from the level (`town_plan`, `NavMap.drawPlan`).
  - **Kalama lookout:** a fire lookout on the side of the volcano.
  - **Driftwood cove:** a beach piled with driftwood.
- **The scene:** a muddy trail winds north through the trees, past fallen nurse logs, sword ferns and boulders, to the ranger station's clearing. The ground is the Mossbacks' own: emerald moss and clover with tiny white flowers (`grassTexture("cascadia")`, and the grass and mud tiles when `LAB.biome` is `"cascadia"`). The mist comes in closer than at home. The tall old trees stand round the edges and younger ones grow where you walk, so the camera can see over them.
- **Mossbacks trees** (`tools/blender/build_models.py`):
  - `casc_tree0`: a Douglas fir. A bare, furrowed red-brown trunk, then ragged tiers of drooping blue-green boughs up to a spire.
  - `casc_tree1`: a western red cedar. A flared, buttressed base with roots and stringy cinnamon bark, yellow-green sprays and a limp leader.
  - `casc_tree2`: a western hemlock. Slender, with a nodding top and moss on the trunk.
  - `casc_tree3`: a bigleaf maple. A leaning trunk and limbs furred with moss, strands of hanging moss and a broad bright crown.
  - Also `casc_fern` (a sword fern) and `casc_log` (a mossy nurse log with a shelf fungus).
- **Roads, reworked:** the road from home to the DOE bunker is gone: home has no road, and the way to Ravensfell is cross-country.
  - **Route 20** is a new highway. It leaves Highway 9 south of Ashby and runs west across the whole map, through the Larchwood, into the Mossbacks and on to Port Alder. Highways now show their own numbers on their shields.
  - Gravel lanes run to the Logging camp and the Hunting lodge.
  - In the Mossbacks there is a coast road to Driftwood cove, a lookout road up Mount Kalama and the trail to Cedar Hollow.
  - Roads, towns and names in the Mossbacks stay hidden under the cloud until it lifts.
- **How the map grew:** the tiles now cover a 47.1 km square that starts west of the old map. Anything outside the land is drawn as cloud. Zoom levels still count in the home lands' size, so the old zooms are unchanged. Group camps still only appear in the home lands.

## The Mossbacks: the State Courthouse in Port Alder (web)

- **The mission** (`STORY.mossbacks`): offered 4 days after the Civil War. Sgt. Haroldson drives up and asks in person: classified stem cell research is locked in Port Alder's State Courthouse. Reward 40 gold plus 10 gold and 10 cooked chicken.
- **Only by helicopter** (`HeliPost`): while the mission is open the captured DOE helicopter waits on the grass outside the gate with the sergeant and two of his men. Walk up and press **TALK**, then **PICK THE TEAM**. Navigation opens on Port Alder with the party list only (no food) and a green **Fly** button. Sending a party any other way is refused (`Expedition.why`).
- **Port Alder** (`tools/port_alder.py`, 76 x 150 tiles, ~700 infected): a car park landing zone, Main Street lined with twelve three-storey shops (`storeys` in `Town.building`), 2nd Street, State Street, houses off the side, barricades and burnt-out cars. Loot: TVs, gold, meat, bread, salmon, potatoes, cloth.
- **What happens** (`Moss`, the director):
  1. The helicopter flies in over the town, lands in a storm of dust and everyone climbs out. The Parliament theme (`web/audio/parliament-theme.mp3`) plays until the flight home.
  2. Near the courthouse steps the sheriffs come out of the doors and open fire. Deputies wear tan shirts, campaign hats and gold stars and carry six shooters, revolvers and tactical rifles (30, then 18 more).
  3. It is a three-way fight: the sheriffs shoot the infected, and the infected go for anyone (`Moss.prey`). The shooting draws the town's dead in waves (the crowd renderer, `Horde`).
  4. When half the sheriffs are down, two black sheriff APCs roll out either side of the courthouse and spray the crowd. After the first wave, reinforcements come out. In the second wave the crowd climbs over the APCs and eats them.
  5. The barricade in Court Alley gives way, the dead flood the plaza, and the sergeant orders everyone inside.
  6. Inside, deputies hold the ground floor and the records floor. The papers are in the records room on the second floor. The chief clerk's computer is still on. The camera stays on the sergeant's face as he reads it (the screen is never shown), and the dialogue reveals that the DOE, the CDC, most sheriffs, what is left of the federal government and the whole Army except the National Guard and the Air Force have joined the **Napalm Front**. The squad takes the computer home (`napalm_pc`).
  7. Out the back door: from above, the front of the courthouse is overrun and the last sheriffs are killed. The helicopter lifts off the rear lawn and flies home.
- **Around the town** (`Coast` in `web/template.html`): the Pacific to the west with a sand beach, surf, rocks, three piers with moored fishing boats, more boats at anchor that bob, the wharf and the salmon cannery, and a lighthouse on the point. Route 20 comes in from the south past wrecks and a sheriff's car to a "Welcome to Port Alder" sign. Wooded hills rise on every other side, so no camera angle shows the edge of the world.
- **The town is lived in** (`town_fill` in `tools/port_alder.py`): furnished houses with yards, an evacuation camp on the playing field (tents, a hospital tent, cots, trucks, sandbags, floodlights), a gas station, St Peter's church with pews, gardens with a scarecrow, picnic tables, bins, benches, street lamps and police cars. Each shop is stocked for its trade, and the loot sits where it belongs (gold in the bank and jewellers, TVs in the TV and pawn shops, salmon at the cannery). The streets are strewn with the dead from earlier fighting.
- **The crowd closes in** instead of piling up: no more than three infected share a tile, the waves trickle in slower (`horde.trickle`, `horde.speed`), and in the last cutscene the crowd fills the plaza a body's width apart and closes on the doors.
- **Fixes:** the sheriffs' APCs no longer fall asleep in the alleys (the dungeon's sleep pass now skips the sheriffs, the DOE and flying units); the helicopter lifts off nose first; the computer close-up shows only the sergeant's face; and the computer disappears from the desk when it is taken.
- If everyone goes down during the street fight, they regroup behind the wrecks on State Street and the fight starts over.
- **Models** (`tools/blender/build_models.py`, `MOSS_BUILD`): `court_house` (columned portico, pediment and a copper dome), `court_wing`, `court_flight`, courtroom furniture (`court_column`, `court_judge`, `court_desk`, `court_cabinet`), `stem_papers`, `napalm_pc`, `sheriff_hat` and `sheriff_badge`. The courthouse floors use their own marble, carpet and oak theme (`theme: "court"`, `COURT_SKIN`).

## Game-wide fixes (web)

- **Music:** one shared audio element plays every track (`Music`). Before, unlocking audio on the first tap started every track at once.
- **Fog and ground:** the outdoor scenes, the towns and the Mossbacks woods use one far haze (`hazeFog()`), and their ground planes reach well past it. The ground no longer fades to see-through near the edge of the view.
- **Trail chests:** a chest at a place with no gold now gives that place's own goods, and the toast names what was found. Before, it said "grabbed 0 gold".
- **Cave exits:** the way-out ring in the Fleshheart Cave sits above the flesh carpet instead of under it.
- **Hide all UI** (phone Settings, Display): hides every button, panel, caption and dialogue for clean screen recording. The stick still works unseen. A tiny frosted full-screen icon in the top right corner brings the UI back (`setNoUI`).
