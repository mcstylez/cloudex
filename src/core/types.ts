/**
 * Shared domain types. These are the shapes that are saved locally today and
 * will be exchanged with the multiplayer service later, so keep them plain,
 * JSON-serialisable data.
 */

/** 0 = facing south (towards the viewer), 1 = west, 2 = north, 3 = east */
export type Dir = 0 | 1 | 2 | 3;
export type Facing = 'up' | 'down' | 'left' | 'right';
export type Layer = 'floor' | 'rug' | 'small' | 'wall';

export interface ItemInstance {
  uid: string;
  /** catalogue id, e.g. "floor_lamp" */
  id: string;
  x: number;
  y: number;
  dir: Dir;
  /** uid of the surface this small item rests on */
  host: string | null;
  /** on/off state for toggleable items */
  lit?: boolean;
}

export interface LightingSettings {
  master: boolean;
  /** 0..1 */
  brightness: number;
  /** colour temperature in kelvin */
  temperature: number;
}

export interface RoomSnapshot {
  id: string;
  wallpaper: string;
  floor: string;
  lighting: LightingSettings;
  items: ItemInstance[];
}

export interface PlayerSnapshot {
  x: number;
  y: number;
  facing: Facing;
  /** display name chosen in the character creator */
  name?: string;
  /** character look (see art/character/appearance.ts) */
  appearance?: import('../art/character/appearance').Appearance;
}

export interface Tile {
  x: number;
  y: number;
}
