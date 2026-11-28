/**
 * The furnished starting layout. Coordinates are the tile of the footprint's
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
  player: { x: 6, y: 6, facing: 'down' },
  items: [
    // living area around the hearth
    { k: 'hearth', id: 'fireplace', x: 5, y: 0 },
    { id: 'rug_ornate', x: 5, y: 1, dir: 1 },
    { id: 'armchair', x: 4, y: 2, dir: 3 },
    { id: 'armchair', x: 8, y: 2, dir: 1 },
    { id: 'sofa', x: 5, y: 5, dir: 2 },
    { id: 'floor_lamp', x: 4, y: 4 },
    { k: 'side', id: 'side_table', x: 8, y: 4 },
    { id: 'candle', x: 8, y: 4, on: 'side' },
    { id: 'potted_fern', x: 4, y: 0 },
    { id: 'potted_fern', x: 8, y: 0 },
    { id: 'succulent', x: 5, y: 0, on: 'hearth' },
    { id: 'potion_set', x: 7, y: 0, on: 'hearth' },
    // bedroom corner
    { id: 'double_bed', x: 10, y: 0 },
    { k: 'bs1', id: 'bedside_table', x: 9, y: 0 },
    { k: 'bs2', id: 'bedside_table', x: 12, y: 0 },
    { id: 'table_lamp', x: 9, y: 0, on: 'bs1' },
    { id: 'flower_vase', x: 12, y: 0, on: 'bs2' },
    { k: 'chest', id: 'chest', x: 10, y: 2 },
    { id: 'crystal_ball', x: 10, y: 2, on: 'chest' },
    { id: 'rug_fur', x: 10, y: 3 },
    { id: 'wardrobe', x: 12, y: 3, dir: 1 },
    // library wall
    { id: 'tall_plant', x: 0, y: 0 },
    { id: 'bookshelf', x: 0, y: 2, dir: 3 },
    { id: 'small_bookcase', x: 0, y: 4, dir: 3 },
    { id: 'grandfather_clock', x: 0, y: 5 },
    // dining
    { k: 'dine', id: 'dining_table', x: 1, y: 7 },
    { id: 'wooden_chair', x: 1, y: 6, dir: 0 },
    { id: 'wooden_chair', x: 3, y: 6, dir: 0 },
    { id: 'wooden_chair', x: 1, y: 9, dir: 2 },
    { id: 'wooden_chair', x: 3, y: 9, dir: 2 },
    { id: 'wooden_chair', x: 0, y: 8, dir: 3 },
    { id: 'wooden_chair', x: 4, y: 7, dir: 1 },
    { id: 'candelabra', x: 2, y: 7, on: 'dine' },
    { id: 'flower_vase', x: 1, y: 8, on: 'dine' },
    { id: 'tea_set', x: 3, y: 8, on: 'dine' },
    { id: 'potted_fern', x: 0, y: 10 },
    // study
    { k: 'desk', id: 'desk', x: 10, y: 7 },
    { id: 'wooden_chair', x: 10, y: 8, dir: 2 },
    { id: 'table_lamp', x: 11, y: 7, on: 'desk' },
    { id: 'book_stack', x: 10, y: 7, on: 'desk' },
    { id: 'bookshelf', x: 12, y: 7, dir: 1 },
    { id: 'tall_plant', x: 12, y: 10 },
    // cosy corner
    { id: 'rug_round', x: 6, y: 8 },
    { id: 'bean_bag_red', x: 6, y: 9 },
    { id: 'bean_bag_blue', x: 7, y: 9 },
    // walls
    { id: 'window', x: 1 },
    { id: 'painting_portrait', x: 3 },
    { id: 'wall_sconce', x: 4 },
    { id: 'wall_sconce', x: 8 },
    { id: 'painting_landscape', x: 10 },
    { id: 'mirror', x: 12 },
  ],

};
