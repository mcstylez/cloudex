/**
 * Furniture placement rules and atomic placement operations.
 *
 * validate() is pure and deterministic so the multiplayer service can run the
 * exact same rules to reject illegal placements from untrusted clients.
 */
import { Config as C } from '../core/config';
import { events } from '../core/events';
import type { Dir, ItemInstance, Tile } from '../core/types';
import { Catalog, type ItemDef } from '../data/catalog';
import type { RoomState } from './roomState';

export interface ValidateOpts {
  /** uids to treat as absent (e.g. the item being moved) */
  ignore?: Set<string>;
  /** tiles occupied by players */
  player?: Tile[];
}
export interface ValidateResult {
  ok: boolean;
  reason?: string;
  /** surface a small item would rest on */
  host?: string | null;
}

export function validate(room: RoomState, def: ItemDef, x: number, y: number, dir: Dir | number, opts: ValidateOpts = {}): ValidateResult {
  const ignore = opts.ignore;
  const ign = (u: string | null) => !!u && !!ignore && ignore.has(u);
  const blocked = (u: string | null) => !!u && !ign(u);
  const s = Catalog.size(def, dir);
  const players = opts.player ?? [];
  const onPlayer = (tx: number, ty: number) => players.some((p) => p.x === tx && p.y === ty);

  if (def.layer === 'wall') {
    if (x < 0 || x + s.w > C.COLS) return { ok: false, reason: 'Outside the wall' };
    for (let i = 0; i < s.w; i++) if (blocked(room.wallAt(x + i))) return { ok: false, reason: 'Wall space taken' };
    return { ok: true };
  }
  if (x < 0 || y < 0 || x + s.w > C.COLS || y + s.h > C.ROWS) return { ok: false, reason: 'Outside the room' };

  if (def.layer === 'rug') {
    for (let j = 0; j < s.h; j++) for (let i = 0; i < s.w; i++) if (blocked(room.at('rug', x + i, y + j))) return { ok: false, reason: 'Overlaps another rug' };
    return { ok: true };
  }

  if (def.layer === 'small') {
    const host = room.at('surface', x, y);
    if (host && !ign(host)) {
      if (blocked(room.at('small', x, y))) return { ok: false, reason: 'Surface already used' };
      return { ok: true, host };
    }
    if (blocked(room.solidAt(x, y))) return { ok: false, reason: 'Space occupied' };
    if (onPlayer(x, y)) return { ok: false, reason: 'You are standing there' };
    return { ok: true, host: null };
  }

  if (def.backWall && y !== 0) return { ok: false, reason: 'Must stand against the back wall' };
  for (let j = 0; j < s.h; j++)
    for (let i = 0; i < s.w; i++) {
      const tx = x + i,
        ty = y + j;
      if (blocked(room.solidAt(tx, ty)) || blocked(room.at('small', tx, ty))) return { ok: false, reason: 'Space occupied' };
      if (onPlayer(tx, ty)) return { ok: false, reason: 'You are standing there' };
    }
  return { ok: true };
}

/** A carried item plus anything resting on it. */
export interface HeldChild extends ItemInstance {
  dx: number;
  dy: number;
}
export interface Held {
  def: ItemDef;
  dir: Dir;
  /** original instance when moving an existing item, null for new items */
  src: ItemInstance | null;
  children: HeldChild[];
  /** clockwise quarter turns applied since pickup */
  turns: number;
}

export function pickUp(room: RoomState, uid: string): Held | null {
  const it = room.get(uid);
  if (!it) return null;
  const def = Catalog.def(it.id);
  const children = room.childrenOf(uid).map((c) => ({ ...c, dx: c.x - it.x, dy: c.y - it.y }));
  for (const c of children) room.remove(c.uid, { silent: true });
  room.remove(uid, { silent: true });
  return { def, dir: it.dir, src: { ...it }, children, turns: 0 };
}

export function restore(room: RoomState, held: Held): void {
  if (!held.src) return;
  room.add(held.src, { silent: true });
  for (const c of held.children) room.add(stripChild(c, held.src.uid), { silent: true });
}

function stripChild(c: HeldChild, host: string): ItemInstance {
  const { dx: _dx, dy: _dy, ...rest } = c;
  return { ...rest, host };
}

/** Children offsets after `turns` clockwise rotations of the host. */
export function childOffsets(held: Held): { child: HeldChild; dx: number; dy: number }[] {
  const base = Catalog.size(held.def, held.src ? held.src.dir : 0);
  return held.children.map((c) => {
    let dx = c.dx,
      dy = c.dy,
      w = base.w,
      h = base.h;
    for (let i = 0; i < held.turns % 4; i++) {
      [dx, dy] = [h - 1 - dy, dx];
      [w, h] = [h, w];
    }
    return { child: c, dx, dy };
  });
}

export function place(room: RoomState, held: Held, x: number, y: number, opts: ValidateOpts = {}): { ok: boolean; reason?: string; item?: ItemInstance } {
  const def = held.def;
  const res = validate(room, def, x, y, held.dir, opts);
  if (!res.ok) return { ok: false, reason: res.reason };
  const base: Partial<ItemInstance> = held.src ? { ...held.src } : {};
  const placed = room.add({ ...base, id: def.id, x, y, dir: held.dir, host: res.host ?? null }, { silent: true })!;
  for (const { child, dx, dy } of childOffsets(held)) {
    const cdef = Catalog.def(child.id);
    const cr = validate(room, cdef, x + dx, y + dy, 0, {});
    if (cr.ok) room.add({ ...stripChild(child, placed.uid), x: x + dx, y: y + dy, host: cr.host ?? null }, { silent: true });
  }
  if (held.src) events.emit('furniture:moved', { item: { ...placed }, remote: false });
  else events.emit('furniture:placed', { item: { ...placed }, remote: false });
  return { ok: true, item: placed };
}

export function removeWithChildren(room: RoomState, uid: string): ItemInstance | null {
  if (!room.get(uid)) return null;
  for (const c of room.childrenOf(uid)) room.remove(c.uid);
  return room.remove(uid);
}
