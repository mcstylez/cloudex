/**
 * Sprite canvases and world-space geometry for furniture.
 *
 * Every sprite is drawn once per (item, orientation, on/off, frame) into an
 * offscreen canvas. The PixiJS renderer turns those canvases into textures;
 * hit-testing uses their alpha so picks are pixel-accurate.
 */
import { Config as C } from '../core/config';
import type { Dir, ItemInstance } from '../core/types';
import { canvas, flipH, ellipseBox, rrect } from '../art/pixel';
import type { View } from '../art/types';
import { Catalog, type ItemDef } from '../data/catalog';
import type { RoomState } from '../game/roomState';

const T = C.TILE;

export interface SpriteCanvas extends HTMLCanvasElement {
  _pad?: number;
  _key?: string;
}

const cache = new Map<string, SpriteCanvas>();
const masks = new WeakMap<HTMLCanvasElement, Uint8Array>();

export function viewFor(def: ItemDef, dir: Dir): { v: View; flip: boolean } {
  if (def.rot === 1 || def.layer === 'wall') return { v: 'S', flip: false };
  if (def.rot === 2) return { v: dir % 2 ? 'W' : 'S', flip: false };
  return { v: (['S', 'W', 'N', 'W'] as const)[dir], flip: dir === 3 };
}

export function spriteSize(def: ItemDef, dir: Dir): { W: number; H: number } {
  if (def.layer === 'wall' && def.wall) return { W: def.wall.pxW, H: def.wall.pxH };
  const s = Catalog.size(def, dir);
  return { W: s.w * T, H: s.h * T + def.up };
}

export function frameFor(def: ItemDef, lit: boolean, time: number): number {
  if (!def.anim) return 0;
  if (def.toggle && !lit) return 0;
  return Math.floor(time * (def.animFps ?? 6)) % def.anim;
}

export function spriteCanvas(def: ItemDef, dir: Dir, lit: boolean, frame: number): SpriteCanvas {
  const key = def.id + '|' + dir + '|' + (lit ? 1 : 0) + '|' + frame;
  let c = cache.get(key);
  if (c) return c;
  const { v, flip } = viewFor(def, dir);
  const { W, H } = spriteSize(def, dir);
  const pad = def.pad ?? 0;
  const cv = canvas(W + pad * 2, H);
  cv.g.translate(pad, 0);
  def.art(cv.g, v, W, H, { on: lit, frame });
  c = (flip ? flipH(cv.c) : cv.c) as SpriteCanvas;
  c._pad = pad;
  c._key = key;
  cache.set(key, c);
  return c;
}

export function alphaMask(c: HTMLCanvasElement): Uint8Array {
  let m = masks.get(c);
  if (m) return m;
  const d = c.getContext('2d')!.getImageData(0, 0, c.width, c.height).data;
  m = new Uint8Array(c.width * c.height);
  for (let i = 0; i < m.length; i++) m[i] = d[i * 4 + 3] > 20 ? 1 : 0;
  masks.set(c, m);
  return m;
}

/** Lift (px) of a small item resting on a surface. */
export function liftOf(room: RoomState, it: ItemInstance): number {
  if (!it.host) return 0;
  const h = room.get(it.host);
  return h ? (Catalog.def(h.id).surfaceH ?? 0) : 0;
}

export interface Placement {
  it: ItemInstance;
  def: ItemDef;
  spr: SpriteCanvas;
  /** top-left draw position in world px */
  x: number;
  y: number;
  w: number;
  h: number;
  /** depth key: bottom edge of the footprint */
  sortY: number;
  /** footprint rect in world px */
  fx: number;
  fy: number;
  fw: number;
  fh: number;
}

/** World-space draw information for one placed (or previewed) item. */
export function placement(room: RoomState, it: ItemInstance, time: number, overrideLift?: number): Placement {
  const def = Catalog.def(it.id);
  const lit = def.toggle ? it.lit !== false : true;
  const spr = spriteCanvas(def, it.dir, lit, frameFor(def, lit, time));
  const pad = spr._pad ?? 0;
  if (def.layer === 'wall' && def.wall) {
    const x = C.FLOOR_X + it.x * T + Math.round((def.w * T - def.wall.pxW) / 2);
    const y = C.WALL_FACE_Y + def.wall.y;
    return { it, def, spr, x, y, w: spr.width, h: spr.height, sortY: -1000, fx: C.FLOOR_X + it.x * T, fy: C.WALL_FACE_Y, fw: def.w * T, fh: C.WALL_FACE };
  }
  const s = Catalog.size(def, it.dir);
  const fx = C.FLOOR_X + it.x * T,
    fy = C.FLOOR_Y + it.y * T;
  const lift = overrideLift ?? (def.layer === 'small' ? liftOf(room, it) : 0);
  const bottom = fy + s.h * T - lift;
  let sortY = fy + s.h * T;
  if (def.layer === 'small' && it.host) {
    const h = room.get(it.host);
    if (h) sortY = C.FLOOR_Y + (h.y + Catalog.size(Catalog.def(h.id), h.dir).h) * T + 0.5;
  }
  if (def.layer === 'rug') sortY = -500;
  return { it, def, spr, x: fx - pad, y: bottom - spr.height, w: spr.width, h: spr.height, sortY, fx, fy, fw: s.w * T, fh: s.h * T };
}

export function lightPos(room: RoomState, it: ItemInstance): { x: number; y: number } | null {
  const def = Catalog.def(it.id);
  const L = def.light;
  if (!L) return null;
  if (def.layer === 'wall' && def.wall) {
    if (L.floor) return { x: C.FLOOR_X + it.x * T + (def.w * T) / 2, y: C.FLOOR_Y + 14 };
    const x0 = C.FLOOR_X + it.x * T + Math.round((def.w * T - def.wall.pxW) / 2);
    return { x: x0 + (L.wx ?? 0), y: C.WALL_FACE_Y + def.wall.y + (L.wy ?? 0) };
  }
  const s = Catalog.size(def, it.dir);
  return { x: C.FLOOR_X + it.x * T + (s.w * T) / 2, y: C.FLOOR_Y + (it.y + s.h) * T - liftOf(room, it) - (L.up ?? 0) };
}

const layerRank = (p: Placement) => ({ small: 3, floor: 2, wall: 1, rug: 0 })[p.def.layer];

/** Pixel-accurate pick of the topmost item under a world point. */
export function pick(list: Placement[], wx: number, wy: number, filter?: (p: Placement) => boolean): Placement | null {
  const order = [...list].sort((a, b) => layerRank(b) - layerRank(a) || b.sortY - a.sortY);
  for (const p of order) {
    if (filter && !filter(p)) continue;
    const lx = Math.floor(wx - p.x),
      ly = Math.floor(wy - p.y);
    if (lx < 0 || ly < 0 || lx >= p.w || ly >= p.h) continue;
    if (alphaMask(p.spr)[ly * p.w + lx]) return p;
  }
  return null;
}

const shadowCache = new Map<string, HTMLCanvasElement>();
/** Soft two-tone pixel shadow blob for a footprint size. */
export function shadowCanvas(w: number, h: number): HTMLCanvasElement {
  const key = w + 'x' + h;
  let c = shadowCache.get(key);
  if (c) return c;
  const cv = canvas(w + 4, h + 4);
  ellipseBox(cv.g, 0, 0, w + 4, h + 4, 'rgba(25,12,6,0.16)');
  if (w > 6 && h > 4) rrect(cv.g, 2, 2, w, h, 'rgba(25,12,6,0.2)', 2);
  c = cv.c;
  shadowCache.set(key, c);
  return c;
}

/** Catalogue thumbnail: sprite fitted with integer scaling into a square. */
export function thumbnail(def: ItemDef, size: number): HTMLCanvasElement {
  const spr = spriteCanvas(def, 0, true, 0);
  const cv = canvas(size, size);
  const s = Math.max(1, Math.floor(Math.min((size - 4) / spr.width, (size - 4) / spr.height)));
  const w = spr.width * s,
    h = spr.height * s;
  const x = Math.floor((size - w) / 2),
    y = Math.floor((size - h) / 2);
  if (def.layer !== 'wall' && def.layer !== 'rug') ellipseBox(cv.g, x + 2, y + h - 3 * s, w - 4, 4 * s, 'rgba(0,0,0,0.22)');
  cv.g.drawImage(spr, x, y, w, h);
  return cv.c;
}
