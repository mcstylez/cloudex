/**
 * Canvas → PixiJS texture bridge. Procedural art lives in 2D canvases; each
 * canvas gets exactly one GPU texture (nearest-neighbour for pixel art,
 * linear for smooth light maps).
 */
import { CanvasSource, Texture, type SCALE_MODE } from 'pixi.js';

const textures = new WeakMap<HTMLCanvasElement, Texture>();

export function textureOf(c: HTMLCanvasElement, scaleMode: SCALE_MODE = 'nearest'): Texture {
  let t = textures.get(c);
  if (!t) {
    t = new Texture({ source: new CanvasSource({ resource: c, scaleMode, autoGenerateMipmaps: false }) });
    textures.set(c, t);
  }
  return t;
}

/** Re-upload a canvas whose pixels changed (dynamic light maps). */
export function refresh(c: HTMLCanvasElement): void {
  textures.get(c)?.source.update();
}

export function release(c: HTMLCanvasElement): void {
  const t = textures.get(c);
  if (t) {
    t.destroy(true);
    textures.delete(c);
  }
}
