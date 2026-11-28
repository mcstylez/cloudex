/**
 * 2D lighting.
 *
 * Each frame two small canvases are drawn at 2× world resolution:
 *  - the light map: ambient colour (warm when the room lights are on, moonlit
 *    blue when off) plus a smooth radial gradient per active light
 *    ('lighter'); PixiJS multiplies it over the scene,
 *  - the glow map: faint halos around light sources, composited with 'screen'.
 * Both are uploaded as linearly-filtered textures, so the falloff is smooth
 * while the pixel art itself stays crisp.
 */
import { Config as C } from '../core/config';
import type { LightingSettings } from '../core/types';
import { canvas, hex2rgb, type PCanvas } from '../art/pixel';
import { Catalog, type LightDef } from '../data/catalog';
import type { RoomState } from '../game/roomState';
import { lightPos } from './sprites';

export const LIGHT_SCALE = 2;
type RGB = [number, number, number];

/** Black-body colour approximation (Tanner Helland). */
export function kelvin(k: number): RGB {
  const t = k / 100;
  let r: number, g: number, b: number;
  if (t <= 66) {
    r = 255;
    g = 99.47 * Math.log(t) - 161.12;
    b = t <= 19 ? 0 : 138.52 * Math.log(t - 10) - 305.04;
  } else {
    r = 329.7 * Math.pow(t - 60, -0.1332);
    g = 288.12 * Math.pow(t - 60, -0.0755);
    b = 255;
  }
  const c = (v: number) => Math.max(0, Math.min(255, v));
  return [c(r), c(g), c(b)];
}

export interface ActiveLight {
  x: number;
  y: number;
  r: number;
  c: RGB;
  I: number;
  floor: boolean;
}

export function ambientFor(s: LightingSettings): RGB {
  const b = s.brightness;
  if (s.master) {
    const k = kelvin(s.temperature);
    const f = 0.5 + 0.5 * b;
    return [0, 1, 2].map((i) => (255 * 0.42 + k[i] * 0.58) * f) as RGB;
  }
  const f = 0.8 + 0.3 * b;
  return [38 * f, 44 * f, 78 * f];
}

function lampColor(L: LightDef, s: LightingSettings): RGB {
  if (L.color === 'warm') return kelvin(Math.max(1600, s.temperature - 600));
  const c = hex2rgb(L.color);
  const k = kelvin(s.temperature);
  return [0, 1, 2].map((i) => c[i] * 0.85 + k[i] * 0.15) as RGB;
}

export function gatherLights(room: RoomState, time: number): ActiveLight[] {
  const out: ActiveLight[] = [];
  const s = room.lighting;
  for (const it of room.items) {
    const def = Catalog.def(it.id);
    const L = def.light;
    if (!L) continue;
    if (def.toggle && it.lit === false) continue;
    const p = lightPos(room, it);
    if (!p) continue;
    let I = L.intensity;
    let r = L.radius;
    if (L.flicker) {
      const ph = (it.x * 7.13 + it.y * 3.71) % 6.28;
      const n = Math.sin(time * 9.1 + ph) * 0.5 + Math.sin(time * 15.7 + ph * 2) * 0.3 + Math.sin(time * 4.3 + ph * 3) * 0.2;
      I *= 1 + n * L.flicker;
      r *= 1 + Math.sin(time * 6 + it.x) * 0.015;
    }
    // moonlight through the window matters most when the room is dark
    if (L.floor) I *= s.master ? 0.35 : 1.0;
    out.push({ x: p.x, y: p.y, r, c: lampColor(L, s), I, floor: !!L.floor });
  }
  return out;
}

const STOPS: [number, number][] = [
  [0, 1],
  [0.18, 0.82],
  [0.42, 0.45],
  [0.7, 0.16],
  [1, 0],
];

export class LightMap {
  readonly map: PCanvas = canvas(C.WORLD_W * LIGHT_SCALE, C.WORLD_H * LIGHT_SCALE);
  readonly glow: PCanvas = canvas(C.WORLD_W * LIGHT_SCALE, C.WORLD_H * LIGHT_SCALE);
  lights: ActiveLight[] = [];

  render(room: RoomState, time: number): void {
    const s = room.lighting;
    const g = this.map.g;
    const W = this.map.c.width,
      H = this.map.c.height;
    const LS = LIGHT_SCALE;
    const amb = ambientFor(s);
    g.globalCompositeOperation = 'source-over';
    g.fillStyle = `rgb(${amb[0] | 0},${amb[1] | 0},${amb[2] | 0})`;
    g.fillRect(0, 0, W, H);
    if (!s.master) {
      const vg = g.createRadialGradient(W / 2, H * 0.45, W * 0.2, W / 2, H * 0.5, W * 0.75);
      vg.addColorStop(0, 'rgba(0,0,0,0)');
      vg.addColorStop(1, 'rgba(0,0,10,0.25)');
      g.fillStyle = vg;
      g.fillRect(0, 0, W, H);
    }
    g.globalCompositeOperation = 'lighter';
    const lampScale = s.master ? 0.55 : 1.0;
    this.lights = gatherLights(room, time);
    for (const L of this.lights) {
      const x = L.x * LS,
        y = L.y * LS,
        r = L.r * LS;
      const I = Math.min(1.4, L.I * (L.floor ? 1 : lampScale));
      const [cr, cg, cb] = L.c.map((v) => v | 0);
      const cy = L.floor ? y + r * 0.2 : y;
      const grad = g.createRadialGradient(x, cy, 0, x, cy, r);
      for (const [o, a] of STOPS) grad.addColorStop(o, `rgba(${cr},${cg},${cb},${Math.max(0, Math.min(1, a * I))})`);
      g.fillStyle = grad;
      if (L.floor) {
        g.save();
        g.translate(x, y);
        g.scale(1, 0.75);
        g.translate(-x, -y);
        g.fillRect(x - r, y - r, r * 2, r * 2.6);
        g.restore();
      } else g.fillRect(x - r, y - r, r * 2, r * 2);
    }
    g.globalCompositeOperation = 'source-over';

    // glow halos
    const gg = this.glow.g;
    gg.clearRect(0, 0, W, H);
    const dark = s.master ? 0.55 : 1;
    for (const L of this.lights) {
      if (L.floor) continue;
      const r = L.r * 0.42 * LS,
        x = L.x * LS,
        y = L.y * LS;
      const [cr, cg, cb] = L.c.map((v) => v | 0);
      const a = Math.min(0.26, 0.16 * L.I * dark);
      const grad = gg.createRadialGradient(x, y, 0, x, y, r);
      grad.addColorStop(0, `rgba(${cr},${cg},${cb},${a})`);
      grad.addColorStop(0.5, `rgba(${cr},${cg},${cb},${a * 0.35})`);
      grad.addColorStop(1, `rgba(${cr},${cg},${cb},0)`);
      gg.fillStyle = grad;
      gg.fillRect(x - r, y - r, r * 2, r * 2);
    }
  }
}
