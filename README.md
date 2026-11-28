# Hearthwood Housing

A cosy, top-down 2D housing simulator and the foundation for a fantasy MMORPG's player-housing system.

**Stack:** TypeScript · PixiJS v8 (WebGL) · Vite · HTML · CSS. It has no framework, no backend and needs no API keys.

![The starter home](docs/screenshot.png)

![Furniture shop with gold-bar prices](docs/screenshot-shop.png)

![Character creator](docs/screenshot-character.png)

## Getting started

Requires Node.js 20 or newer.

```bash
npm install
npm run dev        # http://localhost:5173 with hot reload
```

| Script | What it does |
| --- | --- |
| `npm run dev` | Vite dev server |
| `npm run typecheck` | `tsc --noEmit` (strict mode) |
| `npm run build` | type-check, then production build into `dist/` |
| `npm run preview` | serve the production build at http://localhost:4173 |

> The game is an ES-module app, so serve it over HTTP (`dev` or `preview`). Opening `index.html` directly from disk won't work.

## Deploying to Cloudflare Pages

The build is fully static.

- **Dashboard (Git integration):** framework preset *None*, build command `npm run build`, build output directory `dist`, environment variable `NODE_VERSION=22`.
- **CLI:** `npm run build && npx wrangler pages deploy` (`wrangler.toml` already points at `dist`).

`public/_headers` gives hashed assets long-term immutable caching. `vite.config.ts` uses `base: './'`, so the build also works from a sub-path. PixiJS is split into its own chunk, so game updates don't force players to re-download the engine.

## Controls

| Action | Input |
| --- | --- |
| Move (grid-based) | `W` `A` `S` `D` / arrow keys (tap to turn on the spot) |
| Interact with the lamp you're facing | `E` / `Space` / `Enter`, or click a lamp |
| Build mode | Hammer button or `B` |
| Room settings | Gear button or `Y` (`Y` / `Esc` closes it) |
| Master room lights | `L` |
| Rotate held or hovered furniture | `R` |
| Cancel held item | `Esc` |
| Remove | `Del`, right-click, or the Remove button |
| Place several copies | `Shift` + click |

## Features

- **Character creator:** choose a **race** (human, elf, dwarf, orc), skin tone, one of 6 **hair styles** in 11 colours, facial hair, eye colour, and one of 5 **starter outfits** (Wanderer, Ranger, Apprentice, Smith, Squire) in 3 colourways each. It opens on your first visit, and later from the portrait button (top left), the `C` key, or by using a mirror or wardrobe. The preview is live and animated, with turning and walk/idle, and there's a Randomise button.
- **Race builds:** dwarves are shorter and stockier, orcs are broader with tusks and a heavy brow, elves have pointed ears, and dwarves have a prominent nose.

- **Starter home:** a new player's room is nearly empty, with a small bed in the corner, a rug, and a desk with a chair. A **Quest Board** waits in storage.
- **Gold bars:** the currency, shown in the top-right corner of the HUD (new players start with 150). Spend them in the catalogue's **Shop** tab to buy any of the 50 catalogue items.
- **Owned furniture:** the catalogue's **Owned** tab lists only furniture you own, with how many copies are in storage. Placing an item uses a copy from storage; removing it puts the copy back. Ownership is stored as *total owned*, and storage is worked out as owned minus placed, so items can never be duplicated or lost.
- **Quest Board:** a placeable notice board. Press `E` in front of it, or click it, to open the quest board. Quests aren't implemented yet, so it shows an empty state for now.

- A 13×11-tile room with connected walls, corner posts, crown moulding and skirting boards. It comes with 7 wallpapers and 6 floors, all procedural pixel art.
- Layered 16×32 character sprites (legs → outfit → head → beard → hair → race features), palette-swapped per appearance and cached per look, with 4-direction idle and walk animations. Movement interpolates smoothly between tiles, collision uses the player's feet, and depth sorting lets you walk behind tall furniture.
- 50 furniture items in 10 categories. Many have 2 or 4 orientations. Items can cover several tiles, rugs are walkable, wall decor hangs on the back wall, and small items can sit on surfaces and move with them.
- Build mode with a grid over all 143 tiles, snapped previews (green when valid, red with the reason when not), and pick-up, move, rotate and remove.
- Lighting: a 2× light map is multiplied over the scene with screen-blended glows. There are per-lamp lights, flickering flames, window moonlight, soft shadows, a master switch, a brightness setting and a colour temperature setting (1800–6500 K).
- Everything autosaves to `localStorage`.

## Project structure

```
index.html              DOM HUD/panels + <script type="module" src="/src/main.ts">
public/_headers         Cloudflare Pages cache/security headers
wrangler.toml           Cloudflare Pages config (output: dist)
src/
  main.ts               entry: Pixi defaults, boot
  app/game.ts           Game: wires systems, frame loop (Pixi ticker)
  core/                 config, shared types, typed event bus, utils
  art/                  procedural pixel art → offscreen canvases
                        (room shell, furniture, decor, UI icons)
    character/          appearance model + layered character sprite generator
  data/                 furniture catalogue (metadata + art binding), default layout
  game/                 engine-agnostic simulation
    roomState.ts        authoritative room model + occupancy grids
    placement.ts        pure placement validation + operations
    collision.ts        walkability, nearest free tile
    player.ts           grid movement controller
    buildMode.ts        build-mode state machine
    input.ts            keyboard → directions/actions
    economy.ts          gold-bar Wallet + owned-furniture Inventory
    save.ts             SaveManager + swappable SaveAdapter (save format v2)
  render/               PixiJS v8 view layer
    renderer.ts         scene graph, sprite pools, depth sorting, overlays
    lighting.ts         light/glow map generation
    sprites.ts          sprite canvas cache, world geometry, pixel-accurate picking
    textures.ts         canvas → Pixi texture bridge
  net/                  multiplayer seam (offline today)
    protocol.ts         typed client/server messages
    transport.ts        NetworkTransport interface + OfflineTransport + factory
    roomSync.ts         event bus ⇄ transport bridge, remote players
  ui/                   DOM HUD, character creator, gold display, catalogue (owned/shop), quest board,
                        settings panel, tooltips
  styles/main.css       UI theme
```

The `game/` layer never imports PixiJS. Rendering only reads game state, and simulation code can run headless, for example on an authoritative room host.

## Adding Antics multiplayer later

The integration point is a single file:

1. Implement `NetworkTransport` (`src/net/transport.ts`) in `src/net/anticsTransport.ts`, wrapping the Antics client SDK: `connect`, `send`, `onMessage`, `onStatus`, `disconnect`.
2. Return it from `createTransport()` when `VITE_NET_MODE=antics` (see `.env.example`).

Everything else is already wired:

- `RoomSync` forwards local changes (`furniture:placed/moved/removed/updated`, `room:wallpaper/floor/lighting/reset`) as `ClientMessage`s. It also replicates player state at 10 Hz, and only when it changes.
- Incoming `ServerMessage`s are applied through `RoomState` with `{ remote: true }`, so they're never echoed back. Remote avatars are `Player` instances, and the renderer draws them automatically.
- `placement.validate()` is pure and deterministic, so the room host or server can enforce the same rules on untrusted intents.
- `PlayerIdentity` carries the player's name and `Appearance`. Peers render remote players with their own look, and a `player.appearance` message syncs changes.
- Item instances have stable `uid`s, catalogue items have stable ids, and every snapshot type is plain JSON.
- The economy is ready for server authority: buying emits a `shop.buy` intent, and an `economy.state` message from the server replaces the local wallet and inventory.
- `SaveManager` takes any `SaveAdapter`, so persistent online storage can replace `localStorage` without touching game code.
