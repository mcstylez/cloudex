/**
 * Build-mode interaction state machine.
 *
 *  idle     – hovering highlights placed furniture
 *             click: pick it up · right-click / Del: remove · R: rotate in place
 *  holding  – a translucent preview follows the cursor and snaps to the grid
 *             click: place (if valid) · R: rotate · Esc: cancel · Del: discard
 */
import { Config as C } from '../core/config';
import { events } from '../core/events';
import { clamp } from '../core/util';
import { Catalog } from '../data/catalog';
import * as P from './placement';
import type { Held } from './placement';
import type { RoomState } from './roomState';
import type { Player } from './player';
import type { Placement } from '../render/sprites';

export interface BuildContext {
  room: RoomState;
  player: Player;
  pick(wx: number, wy: number, filter?: (p: Placement) => boolean): Placement | null;
  /** copies of an item in storage (owned but not placed) */
  available(id: string): number;
}

export interface BuildTarget {
  x: number;
  y: number;
  ok: boolean;
  reason?: string;
  host: string | null;
}

export class BuildMode {
  active = false;
  held: Held | null = null;
  hover: string | null = null;
  target: BuildTarget | null = null;
  mouse: { x: number; y: number } | null = null;

  constructor(private ctx: BuildContext) {}

  toggle(force?: boolean): void {
    const next = force == null ? !this.active : force;
    if (next === this.active) return;
    if (!next) this.cancel();
    this.active = next;
    this.hover = null;
    events.emit('build:toggled', { active: next });
  }

  selectFromCatalog(id: string): void {
    const def = Catalog.get(id);
    if (!def) return;
    if (this.ctx.available(id) <= 0) {
      events.emit('toast', { text: `No ${def.name} in storage`, bad: true });
      return;
    }
    if (this.held) this.cancel(true);
    this.held = { def, dir: 0, src: null, children: [], turns: 0 };
    this.updateTarget();
    events.emit('build:held', { id });
  }
  pickUp(uid: string): void {
    const held = P.pickUp(this.ctx.room, uid);
    if (!held) return;
    this.held = held;
    this.hover = null;
    this.updateTarget();
    events.emit('build:held', { id: held.def.id, uid });
  }
  cancel(silent = false): boolean {
    if (!this.held) return false;
    P.restore(this.ctx.room, this.held);
    this.held = null;
    this.target = null;
    if (!silent) events.emit('build:held', { id: null });
    return true;
  }
  discardHeld(): boolean {
    if (!this.held) return false;
    const { def, src } = this.held;
    this.held = null;
    this.target = null;
    if (src) events.emit('furniture:removed', { uid: src.uid, item: src, remote: false });
    events.emit('build:held', { id: null });
    events.emit('toast', { text: src ? `${def.name} returned to storage` : `Put away ${def.name}` });
    return true;
  }
  rotate(): void {
    if (this.held) {
      if (this.held.def.rot === 1) {
        events.emit('toast', { text: this.held.def.name + " can't be rotated" });
        return;
      }
      this.held.dir = Catalog.nextDir(this.held.def, this.held.dir);
      this.held.turns += 1;
      this.updateTarget();
      return;
    }
    if (this.hover) this.rotateInPlace(this.hover);
  }
  rotateInPlace(uid: string): void {
    const room = this.ctx.room;
    const it = room.get(uid);
    if (!it) return;
    const def = Catalog.def(it.id);
    if (def.rot === 1) {
      events.emit('toast', { text: def.name + " can't be rotated" });
      return;
    }
    const held = P.pickUp(room, uid)!;
    held.dir = Catalog.nextDir(def, held.dir);
    held.turns = 1;
    const res = P.place(room, held, it.x, it.y, { player: this.ctx.player.occupied() });
    if (!res.ok) {
      P.restore(room, held);
      events.emit('toast', { text: 'Not enough space to rotate', bad: true });
    } else this.hover = res.item!.uid;
  }
  removeHovered(): void {
    const it = this.ctx.room.get(this.hover);
    if (!it) return;
    P.removeWithChildren(this.ctx.room, it.uid);
    events.emit('toast', { text: `${Catalog.def(it.id).name} returned to storage` });
    this.hover = null;
  }

  setMouse(world: { x: number; y: number } | null): void {
    this.mouse = world;
    if (this.held) this.updateTarget();
    else this.updateHover();
  }
  updateHover(): void {
    const p = this.mouse ? this.ctx.pick(this.mouse.x, this.mouse.y) : null;
    this.hover = p ? p.it.uid : null;
  }
  updateTarget(): void {
    const held = this.held;
    if (!held || !this.mouse) {
      this.target = null;
      return;
    }
    const def = held.def;
    const s = Catalog.size(def, held.dir);
    const fx = (this.mouse.x - C.FLOOR_X) / C.TILE,
      fy = (this.mouse.y - C.FLOOR_Y) / C.TILE;
    let x: number, y: number;
    if (def.layer === 'wall') {
      x = Math.round(fx - s.w / 2);
      y = 0;
    } else if (def.layer === 'small') {
      x = Math.floor(fx);
      y = Math.floor(fy);
      // pointing at a raised surface (e.g. the mantel): use the surface under the cursor
      const p = this.ctx.pick(this.mouse.x, this.mouse.y, (q) => !!q.def.surface);
      if (p) {
        const hs = Catalog.size(p.def, p.it.dir);
        x = p.it.x + clamp(Math.floor((this.mouse.x - p.fx) / C.TILE), 0, hs.w - 1);
        y = p.it.y + clamp(Math.floor((this.mouse.y + (p.def.surfaceH ?? 0) - p.fy) / C.TILE), 0, hs.h - 1);
      }
    } else {
      x = Math.round(fx - s.w / 2);
      y = def.backWall ? 0 : Math.round(fy - s.h / 2);
    }
    const out = fx < -2 || fx > C.COLS + 2 || fy < (def.layer === 'wall' ? -4 : -3) || fy > C.ROWS + 2;
    if (out) {
      this.target = null;
      return;
    }
    const res = P.validate(this.ctx.room, def, x, y, held.dir, { player: this.ctx.player.occupied() });
    this.target = { x, y, ok: res.ok, reason: res.reason, host: res.host ?? null };
  }

  click(shift: boolean): void {
    if (!this.active) return;
    if (this.held) {
      this.updateTarget();
      const t = this.target;
      if (!t) return;
      if (!t.ok) {
        events.emit('toast', { text: t.reason ?? "Can't place here", bad: true });
        return;
      }
      const def = this.held.def;
      const wasNew = !this.held.src;
      const res = P.place(this.ctx.room, this.held, t.x, t.y, { player: this.ctx.player.occupied() });
      if (!res.ok) return;
      if (wasNew && shift && this.ctx.available(def.id) > 0) {
        this.held = { def, dir: this.held.dir, src: null, children: [], turns: 0 };
        this.updateTarget();
      } else {
        this.held = null;
        this.target = null;
        this.hover = res.item!.uid;
        events.emit('build:held', { id: null });
      }
      return;
    }
    if (this.hover) this.pickUp(this.hover);
  }
}
