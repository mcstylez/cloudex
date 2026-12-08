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
- **Masks** (Clothes & Extras > Accessories > Mask): real 3D masks (MaskBuilder) - a rigid shell held slightly off the face with a sculpted nose, eye holes over the character's own eyes and two straps round the head; attached to the head so they turn with the character. Grin, Goalie and Fox masks, any colour.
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
| Head shapes | 20 |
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
The whole UI (creator, traits, field, cards, cinematic) uses a Frutiger Aero style: glossy rounded buttons with a highlight on top, aqua-blue selection, green action buttons, frosted-glass panels, a sky-and-bubbles background and the Inter font (OFL, `assets/fonts/Inter-SemiBold.woff2`). In Godot it is generated in `scripts/ui/RetroTheme.gd`; on the web it is the "Frutiger Aero theme" CSS block.


## Characters, the field and the game's character pool
- **NEXT** on the Name step (the step-bar arrow, the bottom arrow or the Name page button) saves the character, plays the intro cinematic, then opens **Choose your character** (`scenes/game/CharacterSelect.tscn`): search your saved characters and press PLAY AS ... to pick who you play as.
- Saved characters are unlimited. Each one is either **on the field** or **in the saves**. On the field, **CHARACTERS** opens the manager: search by name or trait, PUT ON FIELD / TO SAVES, EDIT, DELETE (press twice to confirm). The character card also has TO SAVES.
- Everyone on the field is in the game's **character pool**: `CharacterPool.pool()` returns their `CharacterData` (web: `Pool.pool()`). The chosen character is `CharacterPool.player_uid()` and always stays in the pool. State lives in `user://pool.json` (web: `localStorage` key `cc_pool`).
- On the web, characters are stored in the browser (`localStorage`) with small jpeg thumbnails; if the browser's storage ever fills up you are told so and can delete some.


## The game: your cabin in the woods
PLAY AS ... (after choosing your character) or START GAME on the field opens the homestead (`scenes/game/Homestead.tscn`; web: the `Game` module).
- **Opening** (new game): the camera drifts over the forest to a small log cabin and your character steps out of the door. Press Enter to skip.
- **Walking and running**: WASD / arrow keys or the on-screen stick, anywhere inside the 50 x 70 tile area bounded by a low cobblestone wall (with flower patches dotted about). Hold Shift, or push the stick to its edge, to run. The cabin takes up 3 x 5 tiles.
- **Sitting**: walk up to a log seat or a chair and press SIT (or E). You hop up onto logs and sit down normally on chairs; while seated you idle (look around, swing your hands, stretch, sway, tap your knees). Move or press STAND to get up.
- **Door**: walk into the cabin door and it swings open, the screen fades and you are inside the 5 x 7 cabin. Walk out of the doorway to go back outside.
- **Hammer (build mode)**: shows the grid. Tap something you've placed to MOVE, ROTATE or STORE it (inside it goes to the house storage, outside to the settlement storage). Place things from either storage; the ghost turns green where it fits. Arrow keys move it, R rotates and Enter places it. Wall items (the deer head) hang on walls. Works both inside and outside.
- **Starting items**: inside you have 2 beds, a 2 x 1 stone fireplace (movable), a 3 x 2 rug (a floor item: furniture can stand on it), a deer head, a table, 2 chairs and a radio; outside you have a campfire, a lantern and 2 log seats.
- **TouchAble phone** (styled like an early iPhone: glossy black bezel, chrome rim, round home button, glossy icons on a glass dock; the clock always reads 12:00). **Oral** turns the phone sideways and shows who lives in your settlement: a Home page (residents, what each is doing and where, settlement news) and a profile tab per resident (about, traits with what they do, stats, trait notes, Friend Space, missions, and Find, which points them out). The rest: the Inventory app shows what's in storage (house or settlement) under three tabs: Buildings, Food and Items. The Settings app picks one of three wallpapers (CC0 photos from the WordPress.org Photo Directory; see `assets/wallpapers/CREDITS.md`).
- **Menu (three lines)**: SETTINGS (autosave on/off, on a fixed schedule of every 1/2/5/10/15 minutes), SAVES (autosave plus 3 manual slots: save, load, delete) and RETURN TO MENU (autosaves first).
- Models and layout are data: `tools/make_game.py` writes `data/game/homestead.json`, which both builds read. `scripts/game/WorldBuilder.gd` turns the parts into meshes; saves live in `user://game/` (web: localStorage).


## 3D models (Blender)
Every homestead model (furniture, the cabin inside and out, the door and the three tree kinds) is modelled in Blender by `tools/blender/build_models.py`, using bevels, smooth shading with sharp edges, metaballs for organic shapes (deer head, pillow, curtains, tree canopies), curves for antlers and handles, lathed profiles for turned legs and jars, and a voxel-remeshed, boolean-cut fireplace with painted stonework. It runs headless with the `bpy` module from PyPI:

    python -m venv bvenv && bvenv/bin/pip install bpy==5.1.2
    bvenv/bin/python tools/blender/build_models.py            # all models
    bvenv/bin/python tools/blender/build_models.py fireplace  # just one

It writes `data/game/meshes.json` (compact base64 meshes with vertex colours), which both the Godot game (`WorldBuilder.model()`) and the web build read. Fires (campfire, fireplace) are particle systems (`def.fire` in homestead.json), not models.


## The settlement register (residents)
Who lives in your settlement is stored with the game (`state.settlement`): residents with role, day joined, relations and missions, a dated news log, and unseen arrivals (shown as a badge on Oral). To add people later:
- Godot: `homestead.join_resident(uid, "Settler")` (or `Settlement.join(state, uid, role)`), `Settlement.leave`, `Settlement.relate(state, a, b, 10)`, `Settlement.add_mission(state, uid, {"id": "wood", "title": "Gather wood"})`, `Settlement.finish_mission(...)`; listen with `Settlement.listeners`.
- Web: `Settlement.join(uid, role)`, `Settlement.leave`, `Settlement.relate`, `Settlement.addMission`, `Settlement.finishMission`, `Settlement.listeners`.
A newcomer pops up in Oral straight away with a NEW tag, a badge on the app icon and an alert.

## Visitors at the gate
Every 2-4 in-game days someone from `data/game/visitors.json` (10 presets, made by `tools/make_visitors.py`) waits at the gate in the north wall of the tall wooden fence. A "!" floats over the gate, and an on-screen arrow points to it when it's off screen. Walk up and press GATE: **See them** (the view from outside), **Are you infected?**, **Let them in** or **Turn away**. Their lines come from their traits. Accepted visitors join the settlement, wander about and take a free bed; Oral shows their bio, what they carry and their home, and you can move them to another home (`Homes.add({id, name, area})` registers new homes later). Web only for now; `Visitors.arrive("nell")` forces an arrival.

## Fighting, missions, gold and the trader (web)
- **Fighting** (NPC v character and NPC v NPC): outside, press **FIGHT** (or F) to punch whoever is in front of you. Residents you hit get angry and fight back; residents with combat 0 or more stand up to hostiles who get inside the fence (and hold the gate while it's being attacked), timid ones run away. Health comes from the health stat and punch strength from the combat stat. Health bars show over anyone hurt or hostile; yours and your gold are top left.
- **Knocked out**: residents get up again after a while. If you are knocked out, a whole day goes by with nothing done (no visitors turn up) and you wake up in your bed.
- **Missionary** (TouchAble app): missions on offer, with a description, goal and reward, are accepted here. **Don't tread on me** turns up on day 3 (or MENU > DEBUG > TRIGGER): Buck, a drifter with a pump-action shotgun, walks down the north road, shoots the gate down if it's shut and comes in shooting whoever is nearest. Kill him (you or your residents) for 5 gold. A broken gate can be repaired at the gate (REPAIR) once he's gone.
- **The trader**: Rosa has a market stall east of the cabin. Press TRADE to buy things with gold; they go into the house storage. Stock is any object in `homestead.json` with a `price`.
- **Flatscreen TV** (2 x 1, 5 gold): plays an emergency broadcast on a loop (a made-up civil-defence seal, changing captions, a drifting background and the odd glitch). Its screen is `def.screen` in `homestead.json`.
- **Debug** (MENU > DEBUG, or the ` key): trigger the mission, skip a day, heal, repair the gate, gold, a visitor, a resident brawl, remove the raider, knock yourself out.
