/**
 * The starter home layout. Coordinates are the tile of the footprint's
 * top-left corner; dir 0 = facing south, 1 = west, 2 = north, 3 = east.
 * `on` names the surface (by its `k` key) a small item rests on; wall items
 * only use `x`.
 */
import type { Dir, Facing, LightingSettings } from '../core/types';

export interface LayoutEntry {
  id: string;
  x: number;
  y?: number;
  dir?: Dir;
  /** key other entries can reference via `on` */
  k?: string;
  on?: string;
}
export interface Layout {
  wallpaper: string;
  floor: string;
  lighting: LightingSettings;
  player: { x: number; y: number; facing: Facing };
  items: LayoutEntry[];
}

export const DefaultLayout: Layout = {
  wallpaper: 'cream_damask',
  floor: 'oak',
  lighting: { master: true, brightness: 0.78, temperature: 3300 },
  player: { x: 6, y: 7, facing: 'down' },
  // A new home starts nearly empty: a small bed tucked into a corner, a rug,
  // and a desk with a chair. The quest board starts in storage.
  items: [
    { id: 'single_bed', x: 0, y: 0, dir: 0 },
    { id: 'rug_gold', x: 5, y: 4 },
    { id: 'desk', x: 10, y: 0, dir: 0 },
    { id: 'wooden_chair', x: 10, y: 1, dir: 2 },
  ],

};
