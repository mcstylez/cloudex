/**
 * PixiJS v8 renderer.
 *
 * Scene graph (all inside `world`, which is uniformly scaled – integer scale
 * whenever it fits – and centred; the camera never moves):
 *
 *   roomShadow   soft drop shadow under the room
 *   background   walls + floor (rebuilt when wallpaper / flooring change)
 *   walls        wall decorations (+ their shadows)
 *   rugs
 *   grid         build-mode grid (hidden outside build mode)
 *   shadows      contact shadows of furniture and players
 *   objects      furniture + players, depth-sorted by zIndex = feet Y
 *   light        light map, blendMode 'multiply'
 *   glow         light halos, blendMode 'screen'
 *   overlay      unlit UI: hover outlines, placement footprint and ghost
 */
import { Application, Container, Graphics, Sprite, type Texture } from 'pixi.js';
import { Config as C } from '../core/config';
import { events, type ViewRect } from '../core/events';
import type { Facing, ItemInstance } from '../core/types';
import { buildRoom } from '../art/roomArt';
import { PlayerArt } from '../art/playerArt';
import { canvas, outlineOnly, silhouette } from '../art/pixel';
import { Catalog } from '../data/catalog';
import { childOffsets } from '../game/placement';
import type { BuildMode } from '../game/buildMode';
import type { Player } from '../game/player';
import type { RoomState } from '../game/roomState';
import { LightMap, LIGHT_SCALE } from './lighting';
import { pick, placement, shadowCanvas, type Placement } from './sprites';
import { refresh, release, textureOf } from './textures';

const T = C.TILE;
const TOP_RESERVE = 58;
const BOTTOM_RESERVE = 14;
const SIDE_RESERVE = 12;

/** What the renderer needs to know each frame. */
export interface RenderState {
  room: RoomState;
  /** local player first; remote players later */
  players: Player[];
  build: BuildMode;
  hoverUid: string | null;
  time: number;
}

const derived = new WeakMap<HTMLCanvasElement, Record<string, HTMLCanvasElement>>();
function derive(src: HTMLCanvasElement, kind: string, make: (c: HTMLCanvasElement) => HTMLCanvasElement): HTMLCanvasElement {
  let m = derived.get(src);
  if (!m) derived.set(src, (m = {}));
  return (m[kind] ??= make(src));
}

class SpritePool {
  private map = new Map<string, Sprite>();
  private seen = new Set<string>();
  constructor(private parent: Container) {}
  begin(): void {
    this.seen.clear();
  }
  get(key: string, tex: Texture): Sprite {
    let s = this.map.get(key);
    if (!s) {
      s = new Sprite(tex);
      this.parent.addChild(s);
      this.map.set(key, s);
    } else if (s.texture !== tex) s.texture = tex;
    s.visible = true;
    this.seen.add(key);
    return s;
  }
  /** destroy sprites not used this frame */
  end(): void {
    for (const [k, s] of this.map)
      if (!this.seen.has(k)) {
        s.destroy();
        this.map.delete(k);
      }
  }
}

export class GameRenderer {
  readonly app = new Application();
  readonly world = new Container();
  /** device-pixel scale of one art pixel */
  scale = 1;
  pixelPerfect = true;
  drawList: Placement[] = [];

  private layers = {
    roomShadow: new Sprite(),
    background: new Sprite(),
    walls: new Container(),
    rugs: new Container(),
    grid: new Graphics(),
    shadows: new Container(),
    objects: new Container({ sortableChildren: true }),
    light: new Sprite(),
    glow: new Sprite(),
    overlay: new Container(),
  };
  private footprint = new Graphics();
  private overlaySprites!: SpritePool;
  private pools!: { walls: SpritePool; rugs: SpritePool; shadows: SpritePool; objects: SpritePool };
  private lightMap = new LightMap();
  private roomKey = '';
  private roomCanvas: HTMLCanvasElement | null = null;
  private gridScale = 0;
  private dpr = 1;

  async init(canvasEl: HTMLCanvasElement): Promise<void> {
    this.dpr = Math.min(3, window.devicePixelRatio || 1);
    await this.app.init({
      canvas: canvasEl,
      resizeTo: window,
      backgroundAlpha: 0,
      antialias: false,
      resolution: this.dpr,
      autoDensity: true,
      roundPixels: true,
      preference: 'webgl',
    });
    const L = this.layers;
    this.app.stage.addChild(this.world);
    this.world.addChild(L.roomShadow, L.background, L.walls, L.rugs, L.grid, L.shadows, L.objects, L.light, L.glow, L.overlay);
    L.overlay.addChild(this.footprint);
    L.light.texture = textureOf(this.lightMap.map.c, 'linear');
    L.light.scale.set(1 / LIGHT_SCALE);
    L.light.blendMode = 'multiply';
    L.glow.texture = textureOf(this.lightMap.glow.c, 'linear');
    L.glow.scale.set(1 / LIGHT_SCALE);
    L.glow.blendMode = 'screen';
    L.grid.visible = false;
    L.roomShadow.texture = textureOf(this.makeRoomShadow(), 'linear');
    L.roomShadow.position.set(-24, -20);
    this.pools = {
      walls: new SpritePool(L.walls),
      rugs: new SpritePool(L.rugs),
      shadows: new SpritePool(L.shadows),
      objects: new SpritePool(L.objects),
    };
    this.overlaySprites = new SpritePool(L.overlay);
    // pre-upload player frames so the first steps never hitch
    for (const c of PlayerArt.all()) textureOf(c);
    window.addEventListener('resize', () => requestAnimationFrame(() => this.resize()));
    this.resize();
  }

  private makeRoomShadow(): HTMLCanvasElement {
    const pad = 24;
    const { c, g } = canvas(C.WORLD_W + pad * 2, C.WORLD_H + pad * 2);
    g.shadowColor = 'rgba(0,0,0,0.7)';
    g.shadowBlur = 14;
    g.shadowOffsetY = 4;
    g.fillStyle = '#000';
    g.fillRect(pad, pad - 4, C.WORLD_W, C.WORLD_H);
    return c;
  }

  // ---------------------------------------------------------------- view
  resize(): void {
    const dpr = this.dpr;
    const cw = window.innerWidth,
      ch = window.innerHeight;
    const W = cw * dpr,
      H = ch * dpr;
    const portrait = ch > cw * 1.1;
    const top = (portrait ? 72 : TOP_RESERVE) * dpr;
    const bottom = (portrait ? 92 : BOTTOM_RESERVE) * dpr;
    const side = SIDE_RESERVE * dpr;
    const aw = W - side * 2,
      ah = H - top - bottom;
    const fit = Math.max(0.5, Math.min(aw / C.WORLD_W, ah / C.WORLD_H));
    const fl = Math.floor(fit),
      ce = Math.ceil(fit);
    const ceFits = ce * C.WORLD_W <= W - 8 * dpr && ce * C.WORLD_H <= H - 16 * dpr;
    // prefer pixel-perfect integer scaling
    if (ce <= fit * 1.06 && ceFits) this.scale = ce;
    else this.scale = fl >= 1 && fl >= fit * 0.84 ? fl : fit;
    this.pixelPerfect = Number.isInteger(this.scale);
    const ox = Math.round((W - C.WORLD_W * this.scale) / 2);
    const oy = Math.round(Math.max(4 * dpr, Math.min(top + (ah - C.WORLD_H * this.scale) / 2, H - C.WORLD_H * this.scale - 4 * dpr)));
    this.world.scale.set(this.scale / dpr);
    this.world.position.set(ox / dpr, oy / dpr);
    this.drawGrid();
    events.emit('view:resized', this.viewRect());
  }
  viewRect(): ViewRect {
    return { x: this.world.x, y: this.world.y, w: C.WORLD_W * this.world.scale.x, h: C.WORLD_H * this.world.scale.y, scale: this.world.scale.x };
  }
  clientToWorld(cx: number, cy: number): { x: number; y: number } {
    return { x: (cx - this.world.x) / this.world.scale.x, y: (cy - this.world.y) / this.world.scale.y };
  }
  worldToClient(wx: number, wy: number): { x: number; y: number } {
    return { x: wx * this.world.scale.x + this.world.x, y: wy * this.world.scale.y + this.world.y };
  }
  /** one device pixel in world units */
  private get px(): number {
    return Math.max(1, Math.round(this.dpr)) / this.scale;
  }
  private snap(v: number): number {
    return Math.round(v * this.scale) / this.scale;
  }

  pick(wx: number, wy: number, filter?: (p: Placement) => boolean): Placement | null {
    return pick(this.drawList, wx, wy, filter);
  }

  // --------------------------------------------------------------- frame
  render(s: RenderState): void {
    const { room, time } = s;
    const L = this.layers;
    this.ensureRoom(room);
    this.drawList = room.items.map((it) => placement(room, it, time));

    const P = this.pools;
    for (const p of Object.values(P)) p.begin();

    for (const p of this.drawList) {
      const tex = textureOf(p.spr);
      if (p.def.layer === 'wall') {
        const sh = P.walls.get(p.it.uid + ':sh', textureOf(derive(p.spr, 'sil', (c) => silhouette(c, '#1a0c06'))));
        sh.position.set(p.x + 1, p.y + 1);
        sh.alpha = 0.3;
        sh.zIndex = 0;
        P.walls.get(p.it.uid, tex).position.set(p.x, p.y);
      } else if (p.def.layer === 'rug') {
        P.rugs.get(p.it.uid, tex).position.set(p.x, p.y);
      } else {
        const spr = P.objects.get(p.it.uid, tex);
        spr.position.set(p.x, p.y);
        spr.zIndex = p.sortY;
        if (p.def.layer === 'small') {
          if (!p.it.host) P.shadows.get(p.it.uid, textureOf(shadowCanvas(10, 3))).position.set(p.fx + 1, p.fy + T - 7);
        } else {
          P.shadows.get(p.it.uid, textureOf(shadowCanvas(p.fw - 2, Math.max(4, p.fh - 6)))).position.set(p.fx - 1, p.fy + 3);
        }
      }
    }

    for (const pl of s.players) this.drawPlayer(pl);
    for (const p of Object.values(P)) p.end();

    // lighting
    this.lightMap.render(room, time);
    refresh(this.lightMap.map.c);
    refresh(this.lightMap.glow.c);

    // overlays
    L.grid.visible = s.build.active;
    this.footprint.clear();
    this.overlaySprites.begin();
    if (s.build.active) this.drawBuildOverlay(s);
    else if (s.hoverUid) this.drawHover(s.hoverUid, time);
    this.overlaySprites.end();
    this.layers.overlay.setChildIndex(this.footprint, 0);
  }

  private drawPlayer(pl: Player): void {
    const P = this.pools;
    const pp = pl.pos;
    let px = C.FLOOR_X + pp.x * T,
      py = C.FLOOR_Y + (pp.y + 1) * T - 32;
    if (pl.bump > 0) {
      const d: Record<Facing, [number, number]> = { up: [0, -1], down: [0, 1], left: [-1, 0], right: [1, 0] };
      const k = Math.sin((pl.bump / 0.12) * Math.PI);
      px += d[pl.facing][0] * k;
      py += d[pl.facing][1] * k;
    }
    px = this.snap(px);
    py = this.snap(py);
    const an = pl.animation();
    const spr = P.objects.get('player:' + pl.id, textureOf(PlayerArt.get(pl.facing, an.anim, an.frame)));
    spr.position.set(px, py);
    spr.zIndex = C.FLOOR_Y + (pp.y + 1) * T + 0.25;
    P.shadows.get('player:' + pl.id, textureOf(shadowCanvas(10, 3))).position.set(px + 1, py + 27);
  }

  private ensureRoom(room: RoomState): void {
    const key = room.wallpaper + '|' + room.floor;
    if (key === this.roomKey) return;
    if (this.roomCanvas) release(this.roomCanvas);
    const c = buildRoom(room.wallpaper, room.floor);
    this.roomCanvas = c;
    this.layers.background.texture = textureOf(c);
    this.roomKey = key;
  }

  private drawGrid(): void {
    if (this.gridScale === this.scale) return;
    this.gridScale = this.scale;
    const g = this.layers.grid.clear();
    const lw = this.px;
    const X = C.FLOOR_X,
      Y = C.FLOOR_Y;
    // dark + light hairlines read on both light and dark floors
    for (let i = 1; i < C.COLS; i++) g.rect(X + i * T, Y, lw, C.FLOOR_H);
    for (let j = 1; j < C.ROWS; j++) g.rect(X, Y + j * T, C.FLOOR_W, lw);
    g.fill({ color: 0x140a04, alpha: 0.28 });
    for (let i = 1; i < C.COLS; i++) g.rect(X + i * T - lw, Y, lw, C.FLOOR_H);
    for (let j = 1; j < C.ROWS; j++) g.rect(X, Y + j * T - lw, C.FLOOR_W, lw);
    g.fill({ color: 0xfff0cd, alpha: 0.3 });
    g.rect(X, Y, C.FLOOR_W, lw).rect(X, Y + C.FLOOR_H - lw, C.FLOOR_W, lw).rect(X, Y, lw, C.FLOOR_H).rect(X + C.FLOOR_W - lw, Y, lw, C.FLOOR_H);
    g.fill({ color: 0xffeec8, alpha: 0.45 });
    const d = 3 * lw;
    for (let i = 1; i < C.COLS; i++) for (let j = 1; j < C.ROWS; j++) g.rect(X + i * T - d / 2, Y + j * T - d / 2, d, d);
    g.fill({ color: 0xffeec8, alpha: 0.55 });
  }

  private drawHover(uid: string, time: number): void {
    const p = this.drawList.find((q) => q.it.uid === uid);
    if (!p) return;
    const o = this.overlaySprites.get('hover', textureOf(derive(p.spr, 'outline', (c) => outlineOnly(c, '#ffe7a0'))));
    o.position.set(p.x - 1, p.y - 1);
    o.alpha = 0.75 + Math.sin(time * 6) * 0.25;
  }

  private drawBuildOverlay(s: RenderState): void {
    const b = s.build;
    if (!b.held && b.hover) {
      this.drawHover(b.hover, s.time);
      const it = s.room.get(b.hover);
      if (it) this.drawFootprint(it, 0xffdc78, 0.18, 0.7);
    }
    const tgt = b.target;
    if (!b.held || !tgt) return;
    const ok = tgt.ok;
    const ghost: ItemInstance = { uid: 'ghost', id: b.held.def.id, x: tgt.x, y: tgt.y, dir: b.held.dir, lit: b.held.src ? b.held.src.lit : true, host: tgt.host };
    this.drawFootprint(ghost, ok ? 0x46dc78 : 0xeb463c, ok ? 0.3 : 0.34, 0.95);
    const hostDef = tgt.host ? Catalog.def(s.room.get(tgt.host)!.id) : null;
    const lift = b.held.def.layer === 'small' && hostDef ? (hostDef.surfaceH ?? 0) : 0;
    const p = placement(s.room, ghost, s.time, lift);
    const g = this.overlaySprites.get('ghost', textureOf(p.spr));
    g.position.set(p.x, p.y);
    g.alpha = ok ? 0.78 : 0.55;
    if (!ok) {
      const red = this.overlaySprites.get('ghost:red', textureOf(derive(p.spr, 'red', (c) => silhouette(c, '#ff3a2a'))));
      red.position.set(p.x, p.y);
      red.alpha = 0.35;
    }
    const hostLift = b.held.def.surfaceH ?? 0;
    childOffsets(b.held).forEach(({ child, dx, dy }, i) => {
      const cp = placement(s.room, { ...child, x: tgt.x + dx, y: tgt.y + dy }, s.time, hostLift);
      const cs = this.overlaySprites.get('ghost:child:' + i, textureOf(cp.spr));
      cs.position.set(cp.x, cp.y);
      cs.alpha = ok ? 0.78 : 0.5;
    });
  }

  private drawFootprint(it: ItemInstance, color: number, fillAlpha: number, lineAlpha: number): void {
    const def = Catalog.def(it.id);
    const sz = Catalog.size(def, it.dir);
    let x = C.FLOOR_X + it.x * T,
      y: number,
      w = sz.w * T,
      h: number;
    if (def.layer === 'wall') {
      y = C.WALL_FACE_Y + C.CROWN_H;
      h = C.WALL_FACE - C.CROWN_H - C.SKIRTING_H;
    } else {
      y = C.FLOOR_Y + it.y * T;
      h = sz.h * T;
      // clip to the floor so out-of-bounds previews stay readable
      const x2 = Math.min(x + w, C.FLOOR_X + C.FLOOR_W),
        y2 = Math.min(y + h, C.FLOOR_Y + C.FLOOR_H);
      x = Math.max(x, C.FLOOR_X);
      y = Math.max(y, C.FLOOR_Y);
      w = x2 - x;
      h = y2 - y;
      if (w <= 0 || h <= 0) return;
    }
    const lw = this.px;
    const g = this.footprint;
    g.rect(x, y, w, h).fill({ color, alpha: fillAlpha });
    g.rect(x, y, w, lw).rect(x, y + h - lw, w, lw).rect(x, y, lw, h).rect(x + w - lw, y, lw, h).fill({ color, alpha: lineAlpha });
  }
}
