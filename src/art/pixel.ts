/**
 * Low-level pixel-art helpers used by every procedural art generator. Art is
 * drawn into small offscreen 2D canvases which are then uploaded to PixiJS as
 * nearest-neighbour textures.
 */
export type G = CanvasRenderingContext2D;
export interface PCanvas {
  c: HTMLCanvasElement;
  g: G;
}

export const OUTLINE = '#2a1a12';

export function canvas(w: number, h: number): PCanvas {
  const c = document.createElement('canvas');
  c.width = Math.max(1, w | 0);
  c.height = Math.max(1, h | 0);
  const g = c.getContext('2d', { willReadFrequently: true })!;
  g.imageSmoothingEnabled = false;
  return { c, g };
}

/** Deterministic PRNG (mulberry32) so textures look identical on every load. */
export function rng(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const rgbCache = new Map<string, [number, number, number]>();
export function hex2rgb(hex: string): [number, number, number] {
  let v = rgbCache.get(hex);
  if (v) return v;
  let h = hex.replace('#', '');
  if (h.length === 3) h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2];
  const n = parseInt(h, 16);
  v = [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  rgbCache.set(hex, v);
  return v;
}
export function rgb2hex(r: number, g: number, b: number): string {
  const f = (x: number) => Math.max(0, Math.min(255, Math.round(x))).toString(16).padStart(2, '0');
  return '#' + f(r) + f(g) + f(b);
}
export function mix(a: string, b: string, t: number): string {
  const A = hex2rgb(a),
    B = hex2rgb(b);
  return rgb2hex(A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t, A[2] + (B[2] - A[2]) * t);
}
/** t > 0 lightens toward warm white, t < 0 darkens toward warm black. */
export function shade(hex: string, t: number): string {
  return t >= 0 ? mix(hex, '#fff6e6', t) : mix(hex, '#1a0f0a', -t);
}

export function R(g: G, x: number, y: number, w: number, h: number, c: string): void {
  if (w <= 0 || h <= 0) return;
  g.fillStyle = c;
  g.fillRect(x | 0, y | 0, w | 0, h | 0);
}
export function P(g: G, x: number, y: number, c: string): void {
  g.fillStyle = c;
  g.fillRect(x | 0, y | 0, 1, 1);
}

/** Ellipse spanning an exact pixel box (x,y,w,h), drawn with whole pixels. */
export function ellipseBox(g: G, x: number, y: number, w: number, h: number, c: string): void {
  g.fillStyle = c;
  const cx = x + w / 2,
    cy = y + h / 2,
    rx = w / 2,
    ry = h / 2;
  for (let j = 0; j < h; j++) {
    const py = y + j + 0.5;
    const t = 1 - ((py - cy) * (py - cy)) / (ry * ry);
    if (t <= 0) continue;
    const hw = rx * Math.sqrt(t);
    const x0 = Math.round(cx - hw),
      x1 = Math.round(cx + hw);
    if (x1 > x0) g.fillRect(x0, y + j, x1 - x0, 1);
  }
}
export function ellipseOutlined(g: G, x: number, y: number, w: number, h: number, fill: string, ol: string): void {
  ellipseBox(g, x, y, w, h, ol);
  ellipseBox(g, x + 1, y + 1, w - 2, h - 2, fill);
}

/** Rounded rectangle with 1–2px corner cuts – keeps pixel art crisp. */
export function rrect(g: G, x: number, y: number, w: number, h: number, c: string, r = 1): void {
  if (r <= 0) return R(g, x, y, w, h, c);
  R(g, x + r, y, w - 2 * r, h, c);
  R(g, x, y + r, w, h - 2 * r, c);
  if (r >= 2) R(g, x + 1, y + 1, w - 2, h - 2, c);
}
export function rrectOutlined(g: G, x: number, y: number, w: number, h: number, fill: string, ol: string, r = 1): void {
  rrect(g, x, y, w, h, ol, r);
  rrect(g, x + 1, y + 1, w - 2, h - 2, fill, Math.max(0, r - 1));
}

export function flipH(src: HTMLCanvasElement): HTMLCanvasElement {
  const { c, g } = canvas(src.width, src.height);
  g.translate(src.width, 0);
  g.scale(-1, 1);
  g.drawImage(src, 0, 0);
  return c;
}

/** Draws a character map; '.' and ' ' are transparent. */
export function drawMap(g: G, map: readonly string[], pal: Record<string, string>, ox = 0, oy = 0): void {
  for (let y = 0; y < map.length; y++) {
    const row = map[y];
    for (let x = 0; x < row.length; x++) {
      const ch = row[x];
      if (ch === '.' || ch === ' ') continue;
      const col = pal[ch];
      if (!col) continue;
      g.fillStyle = col;
      g.fillRect(ox + x, oy + y, 1, 1);
    }
  }
}

/** Adds a 1px outline around every opaque pixel (for organic silhouettes). */
export function outlineCanvas(src: HTMLCanvasElement, color: string): HTMLCanvasElement {
  const w = src.width,
    h = src.height;
  const data = src.getContext('2d')!.getImageData(0, 0, w, h).data;
  const { c, g } = canvas(w, h);
  const [r, gg, b] = hex2rgb(color);
  const out = g.createImageData(w, h);
  const o = out.data;
  const A = (x: number, y: number) => (x < 0 || y < 0 || x >= w || y >= h ? 0 : data[(y * w + x) * 4 + 3]);
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      if (A(x, y) > 0) continue;
      if (A(x - 1, y) || A(x + 1, y) || A(x, y - 1) || A(x, y + 1)) {
        const i = (y * w + x) * 4;
        o[i] = r;
        o[i + 1] = gg;
        o[i + 2] = b;
        o[i + 3] = 255;
      }
    }
  g.putImageData(out, 0, 0);
  g.drawImage(src, 0, 0);
  return c;
}

/** A tinted copy of a sprite's silhouette. */
export function silhouette(src: HTMLCanvasElement, color: string): HTMLCanvasElement {
  const { c, g } = canvas(src.width, src.height);
  g.drawImage(src, 0, 0);
  g.globalCompositeOperation = 'source-in';
  g.fillStyle = color;
  g.fillRect(0, 0, src.width, src.height);
  return c;
}

/** 1px glowing outline drawn around a sprite (hover highlight). */
export function outlineOnly(src: HTMLCanvasElement, color: string): HTMLCanvasElement {
  const { c, g } = canvas(src.width + 2, src.height + 2);
  const sil = silhouette(src, color);
  for (const [dx, dy] of [
    [0, 1],
    [2, 1],
    [1, 0],
    [1, 2],
  ])
    g.drawImage(sil, dx, dy);
  g.globalCompositeOperation = 'destination-out';
  g.drawImage(src, 1, 1);
  return c;
}
