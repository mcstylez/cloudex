# Hearthwood Housing

A cosy, top-down 2D housing simulator built as the foundation for a fantasy MMORPG's player-housing system. It runs entirely in the browser with HTML, CSS, vanilla JavaScript and Canvas 2D. There is no build step and nothing to install.

![Hearthwood Cottage](docs/screenshot.png)

![Room lights off](docs/screenshot-night.png)

## Running it

**Easiest:** double-click `index.html`. The game uses classic scripts rather than ES modules, so it works straight from `file://`.

**Local web server** (recommended for development):

```bash
cd cloudex
python3 -m http.server 8080      # or: npx serve .
# open http://localhost:8080
```

**Cloudflare Pages:** connect the repository and set the build command to *none* and the output directory to `/`. The site is fully static.

> Fonts (Cinzel / Alegreya Sans) load from Google Fonts. When you're offline the UI falls back to serif and sans-serif system fonts. All game art is generated in code at runtime, so there are no image files.

## Controls

| Action | Input |
| --- | --- |
| Move (grid-based) | `W` `A` `S` `D` / arrow keys (tap to turn on the spot) |
| Interact (toggle the lamp you're facing) | `E`, `Space` or `Enter`, or click a lamp |
| Build mode | Hammer button or `B` |
| Room settings | Gear button or `Y` (`Y` / `Esc` closes it) |
| Master room lights | `L` (or the switch in Room Settings) |
| Rotate held or hovered furniture | `R` |
| Cancel the held item | `Esc` (returns a moved item to where it was) |
| Remove | `Del`, right-click a placed item, or the Remove button |
| Place several copies | Hold `Shift` while clicking |

In build mode, pick an item from the catalogue and click a tile to place it. Click any placed item to pick it up and move it. Items standing on a surface (lamps, vases, books) move with it, and rotate with it too.

## Features

- **Room:** exactly 13×11 walkable tiles. The walls are fully connected, with corner posts, crown moulding and skirting boards on all sides. There are **7 wallpapers** and **6 floors**, all procedurally drawn pixel art.
- **Player:** an original 16×32 sprite with idle and walk animations in four directions. Movement interpolates smoothly between tiles. Collision is checked at the feet, and sprites are depth-sorted by Y position.
- **Furniture:** **49 items** in 9 categories. Many items have 2 or 4 orientations. Items can cover several tiles, rugs can be walked on, and wall decor hangs on the back wall. Small items can stand on tables, desks, cabinets, chests, barrels and the fireplace mantel. Fireplaces can only go against the back wall.
- **Build mode:** a grid over all 143 tiles, a cursor-snapped translucent preview (green for valid, red for invalid with the reason shown), placement checks for overlap, room bounds and the player's position, plus pick up, move, rotate and remove.
- **Lighting:** a warm ambient light map is multiplied over the scene. Each lamp, candle, sconce, scrying orb and fireplace has its own light with smooth falloff, and flames flicker. The window casts moonlight. Furniture and the player cast soft shadows. A master switch toggles the room lights, and you can adjust brightness and colour temperature (1800–6500 K).
- **Saving:** furniture, wallpaper, flooring, lighting and player position are saved to `localStorage` automatically, debounced and also on tab close. Corrupted or overlapping saves are cleaned up when loaded.

## Project structure

```
index.html            HUD/panel markup + script load order
css/style.css         UI theme (dark timber frames, gold filigree)
js/core/              namespace, event bus, layout constants
js/art/               procedural pixel art: room shell, furniture, player, UI icons
js/data/              furniture catalogue (metadata + art binding), default layout
js/systems/
  room-state.js       authoritative room model + occupancy grids (serialisable)
  placement.js        pure placement validation + place/pick-up/remove operations
  collision.js        walkability queries
  player.js           grid movement controller
  input.js            keyboard → directions/actions
  build-mode.js       build-mode interaction state machine
  lighting.js         light map + compositing
  save.js             persistence behind a swappable adapter
js/render/            sprite cache, world geometry, renderer (depth sorting, overlays)
js/ui/                tooltip, HUD, furniture catalogue, room settings panel
js/main.js            bootstrap + game loop
```

## Ready for multiplayer and an online database

- Every state change goes through `RoomState` and emits a semantic event on `HS.events`, such as `furniture:placed`, `furniture:moved`, `furniture:removed`, `furniture:updated`, `room:wallpaper`, `room:lighting` or `player:moved`. A network layer can forward these to a server. Incoming remote changes can be applied through the same `RoomState` methods with `{ remote: true }`.
- `Placement.validate()` is pure and deterministic, so a server can run the same rules to reject illegal placements.
- Furniture instances carry stable `uid`s, and catalogue items use stable string ids.
- `HS.Save.adapter` (`load` / `save` / `clear`) can be swapped from `localStorage` to a REST or real-time backend without touching game code.
- `Config.ROOM_ID` and `Player.id` are placeholders for server-side identifiers.
