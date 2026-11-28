/**
 * RoomState – the authoritative, serialisable model of one housing room:
 * placed furniture, wallpaper, flooring and lighting settings.
 *
 * All mutations go through add / remove / update / set* so the occupancy
 * grids stay in sync and every change is broadcast on the event bus. The
 * network bridge applies remote changes through the same methods with
 * `{ remote: true }`, which suppresses re-broadcasting to the server.
 */
import { Config as C } from '../core/config';
import { events } from '../core/events';
import { uid as makeUid } from '../core/util';
import type { Dir, ItemInstance, LightingSettings, RoomSnapshot } from '../core/types';
import { Catalog } from '../data/catalog';
import { WALLPAPERS, FLOORS } from '../art/roomArt';
import type { Layout } from '../data/defaultLayout';
import { validate } from './placement';

export interface MutationOpts {
  /** don't emit events at all (bulk loads) */
  silent?: boolean;
  /** change originated from the server / another player */
  remote?: boolean;
}

type Uid = string | null;
interface Occupancy {
  solid: Uid[];
  surface: Uid[];
  small: Uid[];
  rug: Uid[];
  wall: Uid[];
}
export type OccLayer = Exclude<keyof Occupancy, 'wall'>;

export interface Rect {
  x: number;
  y: number;
  w: number;
  h: number;
}

export class RoomState {
  id: string = C.ROOM_ID;
  name: string = C.ROOM_NAME;
  items: ItemInstance[] = [];
  wallpaper = 'cream_damask';
  floor = 'oak';
  lighting: LightingSettings = { master: true, brightness: 0.78, temperature: 3300 };

  private byUid = new Map<string, ItemInstance>();
  private occ: Occupancy | null = null;

  static inBounds(x: number, y: number): boolean {
    return x >= 0 && y >= 0 && x < C.COLS && y < C.ROWS;
  }

  rect(it: ItemInstance): Rect {
    const def = Catalog.def(it.id);
    const s = Catalog.size(def, it.dir);
    return { x: it.x, y: def.layer === 'wall' ? -1 : it.y, w: s.w, h: s.h };
  }

  // ------------------------------------------------------------ occupancy
  private rebuild(): Occupancy {
    const N = C.COLS * C.ROWS;
    const occ: Occupancy = {
      solid: new Array<Uid>(N).fill(null),
      surface: new Array<Uid>(N).fill(null),
      small: new Array<Uid>(N).fill(null),
      rug: new Array<Uid>(N).fill(null),
      wall: new Array<Uid>(C.COLS).fill(null),
    };
    for (const it of this.items) {
      const def = Catalog.def(it.id);
      const r = this.rect(it);
      if (def.layer === 'wall') {
        for (let i = 0; i < r.w; i++) if (r.x + i >= 0 && r.x + i < C.COLS) occ.wall[r.x + i] = it.uid;
        continue;
      }
      for (let j = 0; j < r.h; j++)
        for (let i = 0; i < r.w; i++) {
          const x = r.x + i,
            y = r.y + j;
          if (!RoomState.inBounds(x, y)) continue;
          const k = y * C.COLS + x;
          if (def.layer === 'rug') occ.rug[k] = it.uid;
          else if (def.layer === 'small') {
            occ.small[k] = it.uid;
            if (!it.host) occ.solid[k] = it.uid;
          } else {
            occ.solid[k] = it.uid;
            if (def.surface) occ.surface[k] = it.uid;
          }
        }
    }
    this.occ = occ;
    return occ;
  }
  private grid(): Occupancy {
    return this.occ ?? this.rebuild();
  }
  private dirty(): void {
    this.occ = null;
  }
  at(layer: OccLayer, x: number, y: number): Uid {
    if (!RoomState.inBounds(x, y)) return null;
    return this.grid()[layer][y * C.COLS + x];
  }
  solidAt(x: number, y: number): Uid {
    return this.at('solid', x, y);
  }
  wallAt(x: number): Uid {
    if (x < 0 || x >= C.COLS) return null;
    return this.grid().wall[x];
  }

  // ------------------------------------------------------------- mutation
  get(uid: string | null | undefined): ItemInstance | undefined {
    return uid ? this.byUid.get(uid) : undefined;
  }
  add(inst: Partial<ItemInstance> & { id: string }, opts: MutationOpts = {}): ItemInstance | null {
    const def = Catalog.get(inst.id);
    if (!def) return null;
    const it: ItemInstance = {
      uid: inst.uid || makeUid(),
      id: inst.id,
      x: (inst.x ?? 0) | 0,
      y: def.layer === 'wall' ? 0 : (inst.y ?? 0) | 0,
      dir: ((inst.dir ?? 0) | 0) as Dir,
      host: inst.host ?? null,
    };
    if (def.toggle) it.lit = inst.lit == null ? def.defaultOn !== false : !!inst.lit;
    this.items.push(it);
    this.byUid.set(it.uid, it);
    this.dirty();
    if (!opts.silent) events.emit('furniture:placed', { item: { ...it }, remote: !!opts.remote });
    return it;
  }
  remove(uid: string, opts: MutationOpts = {}): ItemInstance | null {
    const it = this.byUid.get(uid);
    if (!it) return null;
    this.items.splice(this.items.indexOf(it), 1);
    this.byUid.delete(uid);
    this.dirty();
    if (!opts.silent) events.emit('furniture:removed', { uid, item: { ...it }, remote: !!opts.remote });
    return it;
  }
  update(uid: string, patch: Partial<ItemInstance>, opts: MutationOpts = {}): ItemInstance | null {
    const it = this.byUid.get(uid);
    if (!it) return null;
    Object.assign(it, patch);
    this.dirty();
    if (!opts.silent) events.emit('furniture:updated', { uid, patch, remote: !!opts.remote });
    return it;
  }
  childrenOf(uid: string): ItemInstance[] {
    return this.items.filter((i) => i.host === uid);
  }
  clear(): void {
    this.items = [];
    this.byUid.clear();
    this.dirty();
  }

  setWallpaper(id: string, opts: MutationOpts = {}): void {
    if (!WALLPAPERS.some((w) => w.id === id)) return;
    this.wallpaper = id;
    if (!opts.silent) events.emit('room:wallpaper', { id, remote: !!opts.remote });
  }
  setFloor(id: string, opts: MutationOpts = {}): void {
    if (!FLOORS.some((f) => f.id === id)) return;
    this.floor = id;
    if (!opts.silent) events.emit('room:floor', { id, remote: !!opts.remote });
  }
  setLighting(patch: Partial<LightingSettings>, opts: MutationOpts = {}): void {
    Object.assign(this.lighting, patch);
    if (!opts.silent) events.emit('room:lighting', { patch, remote: !!opts.remote });
  }

  // -------------------------------------------------------- serialisation
  serialize(): RoomSnapshot {
    return {
      id: this.id,
      wallpaper: this.wallpaper,
      floor: this.floor,
      lighting: { ...this.lighting },
      items: this.items.map((i) => ({ ...i })),
    };
  }

  /**
   * Loads a snapshot (local save or server state). Unknown or overlapping
   * items are dropped so corrupted data can never produce an invalid room.
   */
  load(data: Partial<RoomSnapshot>): void {
    this.clear();
    if (data.wallpaper && WALLPAPERS.some((w) => w.id === data.wallpaper)) this.wallpaper = data.wallpaper;
    if (data.floor && FLOORS.some((f) => f.id === data.floor)) this.floor = data.floor;
    if (data.lighting) Object.assign(this.lighting, data.lighting);
    const list = (data.items ?? []).filter((i) => Catalog.get(i.id));
    list.sort((a, b) => (a.host ? 1 : 0) - (b.host ? 1 : 0)); // hosts first
    for (const it of list) {
      const def = Catalog.def(it.id);
      const res = validate(this, def, it.x, it.y, it.dir ?? 0, {});
      if (!res.ok) continue;
      this.add({ ...it, host: def.layer === 'small' ? (res.host ?? null) : null }, { silent: true });
    }
  }

  loadLayout(layout: Layout): void {
    this.clear();
    this.wallpaper = layout.wallpaper;
    this.floor = layout.floor;
    this.lighting = { ...layout.lighting };
    const keys: Record<string, string> = {};
    for (const e of layout.items) {
      const def = Catalog.get(e.id);
      if (!def) continue;
      const res = validate(this, def, e.x, e.y ?? 0, e.dir ?? 0, {});
      if (!res.ok) {
        console.warn('[layout] skipped invalid item', e, res.reason);
        continue;
      }
      if (e.on && keys[e.on] && res.host !== keys[e.on]) console.warn('[layout] host mismatch', e);
      const it = this.add({ id: e.id, x: e.x, y: e.y ?? 0, dir: e.dir ?? 0, host: res.host ?? null }, { silent: true });
      if (it && e.k) keys[e.k] = it.uid;
    }
  }
}
