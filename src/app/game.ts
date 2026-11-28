/**
 * Game – wires the systems together and runs the frame loop.
 *
 *   RoomState (model) · Player (movement) · BuildMode (editing)
 *   GameRenderer + LightMap (PixiJS view) · HUD / panels (DOM UI)
 *   SaveManager (persistence) · RoomSync + NetworkTransport (multiplayer seam)
 */
import type { Ticker } from 'pixi.js';
import { events } from '../core/events';
import { byId } from '../core/util';
import type { ItemInstance } from '../core/types';
import { Catalog } from '../data/catalog';
import { DefaultLayout } from '../data/defaultLayout';
import { RoomState } from '../game/roomState';
import { Player } from '../game/player';
import { Input, type Action } from '../game/input';
import { BuildMode } from '../game/buildMode';
import { isWalkable, nearestWalkable } from '../game/collision';
import { SaveManager, snapshot } from '../game/save';
import { Economy } from '../game/economy';
import { GameRenderer } from '../render/renderer';
import { placement } from '../render/sprites';
import { RoomSync } from '../net/roomSync';
import { createTransport } from '../net/transport';
import { HUD } from '../ui/hud';
import { CatalogPanel } from '../ui/catalogPanel';
import { SettingsPanel } from '../ui/settingsPanel';
import { GoldDisplay } from '../ui/goldDisplay';
import { QuestPanel } from '../ui/questPanel';
import { CharacterPanel } from '../ui/characterPanel';
import { sanitizeAppearance } from '../art/character/appearance';
import { Tooltip } from '../ui/tooltip';

const isInteractable = (id: string): boolean => {
  const d = Catalog.def(id);
  return !!(d.toggle || d.interact);
};
const NO_INPUT = { heldDirection: () => null, justPressed: () => false };

export class Game {
  readonly room = new RoomState();
  readonly player: Player;
  readonly renderer = new GameRenderer();
  readonly build: BuildMode;
  readonly input = new Input(window);
  readonly save: SaveManager;
  readonly economy: Economy;
  readonly net: RoomSync;
  hud!: HUD;
  settings!: SettingsPanel;
  quests!: QuestPanel;
  character!: CharacterPanel;
  /** true for a brand-new player (no save yet): opens the character creator */
  private isNewPlayer = false;
  hoverUid: string | null = null;
  settingsOpen = false;
  time = 0;
  private canvas: HTMLCanvasElement;
  private mouseWorld: { x: number; y: number } | null = null;
  private barKey = '';

  constructor() {
    this.canvas = byId<HTMLCanvasElement>('game');
    this.save = new SaveManager(() => snapshot(this.room.serialize(), this.player.serialize(), this.economy.serialize()));
    this.economy = new Economy(this.room);
    const saved = this.save.load();
    let pl = DefaultLayout.player;
    if (saved) {
      this.room.load(saved.room);
      if (saved.player) pl = { ...pl, ...saved.player };
      if (saved.economy) this.economy.load(saved.economy);
      // v2 saves predate characters: let the player create one
      if (!saved.player?.appearance) this.isNewPlayer = true;
    } else {
      this.room.loadLayout(DefaultLayout);
      this.isNewPlayer = true;
    }
    this.economy.inventory.reconcile(this.room);
    this.player = new Player(pl.x, pl.y, pl.facing);
    const saved2 = saved?.player;
    if (saved2?.appearance) this.player.appearance = sanitizeAppearance(saved2.appearance);
    if (saved2?.name) this.player.name = String(saved2.name).slice(0, 16);
    this.ensurePlayerFree();
    this.build = new BuildMode({ room: this.room, player: this.player, pick: (x, y, f) => this.renderer.pick(x, y, f), available: (id) => this.economy.available(id) });
    this.net = new RoomSync(createTransport(), this.room, this.player, { id: this.player.id, name: this.player.name, appearance: this.player.appearance });
    this.net.onEconomy = (gold, owned) => this.economy.load({ gold, owned });
  }

  async start(): Promise<void> {
    await this.renderer.init(this.canvas);
    Tooltip.init();
    this.hud = new HUD(this);
    new CatalogPanel(this);
    this.settings = new SettingsPanel(this);
    this.quests = new QuestPanel(this);
    this.character = new CharacterPanel(this);
    byId('btn-character').addEventListener('click', () => this.character.setOpen(!this.character.open));
    new GoldDisplay(this);
    this.input.onAction = (a) => this.action(a);
    this.bindPointer();

    for (const evt of ['furniture:placed', 'furniture:removed', 'furniture:updated', 'furniture:moved', 'room:wallpaper', 'room:floor', 'room:lighting', 'player:moved', 'wallet:changed', 'inventory:changed', 'player:appearance'] as const) {
      events.on(evt, () => this.save.schedule());
    }
    await this.net.start();
    this.renderer.app.ticker.add((t) => this.frame(t));
    byId('loading').classList.add('done');
    if (this.isNewPlayer) this.character.setOpen(true, 'create');
  }

  private ensurePlayerFree(): void {
    const p = this.player;
    if (isWalkable(this.room, p.tx, p.ty)) return;
    const t = nearestWalkable(this.room, p.tx, p.ty);
    if (t) p.teleport(t.x, t.y);
  }

  // ------------------------------------------------------------ actions
  action(a: Action): void {
    // the character creator is modal
    if (this.character?.open && a !== 'escape' && a !== 'character') return;
    switch (a) {
      case 'build':
        this.toggleBuild();
        break;
      case 'settings':
        this.toggleSettings();
        break;
      case 'rotate':
        if (this.build.active) this.build.rotate();
        break;
      case 'delete':
        if (this.build.active && !this.build.discardHeld()) this.build.removeHovered();
        break;
      case 'lights':
        this.setMasterLight(!this.room.lighting.master);
        break;
      case 'interact':
        if (this.quests.open) this.quests.setOpen(false);
        else if (!this.build.held) this.interact();
        break;
      case 'character':
        if (!this.character.open) this.character.setOpen(true);
        else this.character.cancel();
        break;
      case 'escape':
        if (this.character.open) this.character.cancel();
        else if (this.quests.open) this.quests.setOpen(false);
        else if (this.build.held) this.build.cancel();
        else if (this.settingsOpen) this.toggleSettings(false);
        else if (this.build.active) this.toggleBuild(false);
        break;
    }
    this.hud.updateBuildBar();
  }
  toggleBuild(force?: boolean): void {
    this.build.toggle(force);
    this.canvas.classList.toggle('build', this.build.active);
    if (this.build.active && this.mouseWorld) this.build.setMouse(this.mouseWorld);
    this.hoverUid = null;
  }
  toggleSettings(force?: boolean): void {
    this.settingsOpen = force ?? !this.settingsOpen;
    this.settings.setOpen(this.settingsOpen);
  }
  setMasterLight(on: boolean): void {
    this.room.setLighting({ master: on });
    this.hud.toast(on ? 'Room lights on' : 'Room lights off');
  }
  setAllLamps(on: boolean): void {
    let n = 0;
    for (const it of this.room.items) {
      if (Catalog.def(it.id).toggle && it.lit !== on) {
        this.room.update(it.uid, { lit: on });
        n++;
      }
    }
    this.hud.toast(n ? `${on ? 'Lit' : 'Extinguished'} ${n} light${n > 1 ? 's' : ''}` : `All lights are already ${on ? 'on' : 'off'}`);
  }
  toggleLamp(uid: string): void {
    const it = this.room.get(uid);
    if (!it) return;
    this.room.update(uid, { lit: it.lit === false });
    this.hud.toast(`${Catalog.def(it.id).name} ${it.lit ? 'on' : 'off'}`);
  }
  resetRoom(): void {
    this.build.cancel(true);
    this.build.hover = null;
    this.room.loadLayout(DefaultLayout);
    const p = DefaultLayout.player;
    this.player.teleport(p.x, p.y, p.facing);
    events.emit('room:reset', { remote: false });
    events.emit('build:held', { id: null });
    this.save.saveNow();
    this.hud.toast('Room restored to its original layout');
  }

  /** Use an item: toggle a light or open the quest board. */
  use(uid: string): void {
    const it = this.room.get(uid);
    if (!it) return;
    const def = Catalog.def(it.id);
    if (def.interact === 'quests') this.quests.setOpen(true);
    else if (def.interact === 'appearance') this.character.setOpen(true);
    else if (def.toggle) this.toggleLamp(uid);
  }
  /** Prompt label for an interactable item. */
  useLabel(it: ItemInstance): string {
    const def = Catalog.def(it.id);
    if (def.interact === 'quests') return `Read ${def.name}`;
    if (def.interact === 'appearance') return def.id === 'mirror' ? 'Change appearance' : 'Change outfit';
    return `${it.lit !== false ? 'Turn off' : 'Turn on'} ${def.name}`;
  }

  /** The interactable item in front of the player, if any. */
  facingInteractable(): ItemInstance | null {
    const p = this.player;
    if (p.moving) return null;
    const f = p.facingTile();
    const cand = [this.room.at('small', f.x, f.y), this.room.solidAt(f.x, f.y)];
    if (p.facing === 'up' && p.ty === 0) cand.push(this.room.wallAt(p.tx));
    for (const uid of cand) {
      const it = this.room.get(uid);
      if (it && isInteractable(it.id)) return it;
    }
    return null;
  }
  interact(): void {
    const it = this.facingInteractable();
    if (it) this.use(it.uid);
  }

  // ------------------------------------------------------------ pointer
  private bindPointer(): void {
    const cv = this.canvas;
    const toggles = (q: { it: ItemInstance }) => isInteractable(q.it.id);
    cv.addEventListener('pointermove', (e) => {
      this.mouseWorld = this.renderer.clientToWorld(e.clientX, e.clientY);
      if (this.build.active) {
        this.build.setMouse(this.mouseWorld);
        this.hud.updateBuildBar();
      } else {
        const p = this.renderer.pick(this.mouseWorld.x, this.mouseWorld.y, toggles);
        this.hoverUid = p ? p.it.uid : null;
      }
      this.updateCursor();
    });
    cv.addEventListener('pointerleave', () => {
      this.mouseWorld = null;
      this.build.setMouse(null);
      this.hoverUid = null;
      this.hud.updateBuildBar();
    });
    cv.addEventListener('pointerdown', (e) => {
      if (e.button !== 0) return;
      this.mouseWorld = this.renderer.clientToWorld(e.clientX, e.clientY);
      if (this.build.active) {
        this.build.setMouse(this.mouseWorld);
        this.build.click(e.shiftKey);
        this.hud.updateBuildBar();
      } else {
        const p = this.renderer.pick(this.mouseWorld.x, this.mouseWorld.y, toggles);
        if (p) this.use(p.it.uid);
      }
      this.updateCursor();
    });
    cv.addEventListener('contextmenu', (e) => {
      e.preventDefault();
      if (!this.build.active) return;
      if (this.build.held) this.build.cancel();
      else this.build.removeHovered();
      this.hud.updateBuildBar();
    });
  }
  private updateCursor(): void {
    const cv = this.canvas,
      b = this.build;
    cv.classList.toggle('pointer', !b.active && !!this.hoverUid);
    cv.classList.toggle('grab', b.active && !b.held && !!b.hover);
    cv.classList.toggle('grabbing', b.active && !!b.held);
  }

  // --------------------------------------------------------------- loop
  private frame(ticker: Ticker): void {
    const dt = Math.max(0, Math.min(0.05, ticker.deltaMS / 1000));
    this.time += dt;
    const modal = this.quests.open || this.character.open;
    this.player.update(dt, modal ? NO_INPUT : this.input, this.room);
    this.input.endFrame();
    for (const rp of this.net.remotePlayers.values()) rp.update(dt, NO_INPUT, this.room);
    this.net.update(dt);

    const b = this.build;
    if (b.active && this.mouseWorld) {
      if (b.held) b.updateTarget();
      else b.updateHover();
      const key = (b.held ? b.held.def.id + String(b.target?.ok) : '') + '|' + b.hover;
      if (key !== this.barKey) {
        this.barKey = key;
        this.hud.updateBuildBar();
        this.updateCursor();
      }
    }

    this.renderer.render({ room: this.room, players: [this.player, ...this.net.remotePlayers.values()], build: b, hoverUid: this.hoverUid, time: this.time });

    const it = !b.active && !modal ? this.facingInteractable() : null;
    if (it) {
      const p = placement(this.room, it, this.time);
      this.hud.showPrompt(this.useLabel(it), p.x + p.w / 2, p.y);
    } else this.hud.showPrompt(null);
  }
}
