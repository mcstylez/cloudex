/**
 * Furniture catalogue: gameplay metadata for every placeable item plus the
 * binding to its procedural art. Item ids are stable and are what gets saved
 * and, later, what the multiplayer service validates against.
 *
 *  w,h        footprint in tiles for dir 0 (rotated footprints swap w/h)
 *  layer      'floor' | 'rug' | 'small' | 'wall'
 *  rot        number of distinct orientations (1, 2 or 4)
 *  up         sprite height above its footprint, in px
 *  surface    small items may be placed on top; surfaceH = lift in px
 *  light      emitted light
 *  toggle     can be switched on/off by interacting with it
 *  backWall   must be placed against the back wall (row 0)
 *  wall       size and vertical offset on the back wall
 */
import { FurnitureArt, WOOD, FAB } from '../art/furnitureArt';
import { DecorArt } from '../art/decorArt';
import { opts, type View, type ArtState } from '../art/types';
import type { G } from '../art/pixel';
import type { Dir, Layer } from '../core/types';

const FA = { ...FurnitureArt, ...DecorArt };

export type DrawFn = (g: G, v: View, W: number, H: number, st: ArtState) => void;

export interface LightDef {
  /** px above the footprint bottom (floor/small items) */
  up?: number;
  /** offset inside the sprite (wall items) */
  wx?: number;
  wy?: number;
  /** casts a pool of light onto the floor below (windows) */
  floor?: boolean;
  radius: number;
  /** 'warm' follows the room colour temperature */
  color: string;
  intensity: number;
  flicker?: number;
}

export interface ItemDef {
  id: string;
  name: string;
  cat: string;
  desc: string;
  w: number;
  h: number;
  layer: Layer;
  rot: 1 | 2 | 4;
  up: number;
  solid: boolean;
  pad?: number;
  surface?: boolean;
  surfaceH?: number;
  light?: LightDef;
  toggle?: boolean;
  defaultOn?: boolean;
  backWall?: boolean;
  /** non-toggle interaction triggered with E / click (e.g. the quest board) */
  interact?: 'quests' | 'appearance';
  /** shop price in gold bars */
  price: number;
  anim?: number;
  animFps?: number;
  wall?: { pxW: number; pxH: number; y: number };
  art: DrawFn;
}

export interface CategoryDef {
  id: string;
  name: string;
  icon: string;
}

export const CATEGORIES: CategoryDef[] = [
  { id: 'all', name: 'All Items', icon: 'potted_fern' },
  { id: 'beds', name: 'Beds', icon: 'single_bed' },
  { id: 'seating', name: 'Seating', icon: 'armchair' },
  { id: 'tables', name: 'Tables & Desks', icon: 'side_table' },
  { id: 'storage', name: 'Storage', icon: 'chest' },
  { id: 'lighting', name: 'Lighting', icon: 'floor_lamp' },
  { id: 'rugs', name: 'Rugs', icon: 'rug_round' },
  { id: 'plants', name: 'Plants', icon: 'tall_plant' },
  { id: 'wall', name: 'Wall Decor', icon: 'painting_landscape' },
  { id: 'decor', name: 'Ornaments', icon: 'potion_set' },
  { id: 'utility', name: 'Utility', icon: 'quest_board' },
];

const WARM = 'warm';
const FLAME = '#ffb35c';

const RAW: Array<Omit<ItemDef, 'layer' | 'solid' | 'up' | 'price'> & { layer?: Layer; up?: number; price?: number }> = [
  // ---- beds
  { id: 'single_bed', name: 'Cottage Single Bed', cat: 'beds', w: 1, h: 2, up: 8, rot: 4, desc: 'A snug oak bed with a cornflower quilt.', art: (g, v, W, H, s) => FA.bed(g, v, W, H, s, opts({ wood: WOOD.oak, quilt: FAB.blue })) },
  { id: 'double_bed', name: 'Rosewood Double Bed', cat: 'beds', w: 2, h: 2, up: 8, rot: 4, desc: 'Cherrywood frame, crimson patchwork quilt.', art: (g, v, W, H, s) => FA.bed(g, v, W, H, s, opts({ wood: WOOD.cherry, quilt: FAB.red, double: true })) },
  // ---- seating
  { id: 'sofa', name: 'Velvet Sofa', cat: 'seating', w: 3, h: 1, up: 10, rot: 4, desc: 'Deep-buttoned crimson velvet, seats three.', art: (g, v, W, H, s) => FA.sofa(g, v, W, H, s, opts({ fab: FAB.red })) },
  { id: 'loveseat', name: 'Moss Loveseat', cat: 'seating', w: 2, h: 1, up: 10, rot: 4, desc: 'A forest-green two-seater.', art: (g, v, W, H, s) => FA.sofa(g, v, W, H, s, opts({ fab: FAB.green })) },
  { id: 'armchair', name: 'Reading Armchair', cat: 'seating', w: 1, h: 1, up: 10, rot: 4, desc: 'Plum upholstery made for long evenings.', art: (g, v, W, H, s) => FA.sofa(g, v, W, H, s, opts({ fab: FAB.plum })) },
  { id: 'wooden_chair', name: 'Oak Dining Chair', cat: 'seating', w: 1, h: 1, up: 12, rot: 4, desc: 'Spindle-back chair with a red cushion.', art: (g, v, W, H, s) => FA.chair(g, v, W, H, s, opts({ wood: WOOD.oak, cushion: FAB.red })) },
  { id: 'stool', name: 'Tavern Stool', cat: 'seating', w: 1, h: 1, up: 8, rot: 1, desc: 'Three legs, one green cushion.', art: (g, v, W, H, s) => FA.stool(g, v, W, H, s, opts({ wood: WOOD.pine, cushion: FAB.green })) },
  { id: 'bean_bag_red', name: 'Ember Bean Bag', cat: 'seating', w: 1, h: 1, up: 4, rot: 1, desc: 'Squashy and warm.', art: (g, v, W, H, s) => FA.beanBag(g, v, W, H, s, opts({ fab: FAB.red })) },
  { id: 'bean_bag_blue', name: 'Tide Bean Bag', cat: 'seating', w: 1, h: 1, up: 4, rot: 1, desc: 'Squashy and cool.', art: (g, v, W, H, s) => FA.beanBag(g, v, W, H, s, opts({ fab: FAB.teal })) },
  // ---- tables
  { id: 'dining_table', name: 'Banquet Table', cat: 'tables', w: 3, h: 2, up: 10, rot: 2, surface: true, surfaceH: 14, desc: 'Long oak table with a linen runner.', art: (g, v, W, H, s) => FA.table(g, v, W, H, s, opts({ wood: WOOD.oak, up: 10, runner: FAB.cream })) },
  { id: 'coffee_table', name: 'Low Tea Table', cat: 'tables', w: 2, h: 1, up: 7, rot: 2, surface: true, surfaceH: 11, desc: 'Walnut, with a shelf for books.', art: (g, v, W, H, s) => FA.table(g, v, W, H, s, opts({ wood: WOOD.walnut, up: 7, shelf: true })) },
  { id: 'side_table', name: 'Round Side Table', cat: 'tables', w: 1, h: 1, up: 8, rot: 1, surface: true, surfaceH: 13, desc: 'Pedestal table for lamps and tea.', art: (g, v, W, H, s) => FA.roundTable(g, v, W, H, s, opts({ wood: WOOD.oak })) },
  { id: 'desk', name: "Scholar's Desk", cat: 'tables', w: 2, h: 1, up: 12, rot: 4, surface: true, surfaceH: 16, desc: 'Leather blotter, two drawers.', art: (g, v, W, H, s) => FA.desk(g, v, W, H, s, opts({ wood: WOOD.walnut, up: 12 })) },
  // ---- storage
  { id: 'bookshelf', name: 'Tall Bookshelf', cat: 'storage', w: 2, h: 1, up: 28, rot: 4, desc: 'Three shelves of well-thumbed tomes.', art: (g, v, W, H, s) => FA.bookshelf(g, v, W, H, s, opts({ wood: WOOD.walnut, up: 28, depth: 8, seed: 3 })) },
  { id: 'small_bookcase', name: 'Narrow Bookcase', cat: 'storage', w: 1, h: 1, up: 20, rot: 4, desc: 'For the overflow.', art: (g, v, W, H, s) => FA.bookshelf(g, v, W, H, s, opts({ wood: WOOD.oak, up: 20, depth: 8, seed: 9 })) },
  { id: 'wardrobe', name: 'Carved Wardrobe', cat: 'storage', w: 2, h: 1, up: 30, rot: 4, interact: 'appearance', desc: 'Panelled doors and brass pulls. Use it to change your outfit.', art: (g, v, W, H, s) => FA.wardrobe(g, v, W, H, s, opts({ wood: WOOD.cherry, up: 30, depth: 10 })) },
  { id: 'chest', name: 'Iron-Bound Chest', cat: 'storage', w: 1, h: 1, up: 9, rot: 4, surface: true, surfaceH: 13, desc: "An adventurer's trunk.", art: (g, v, W, H, s) => FA.chest(g, v, W, H, s, opts({ wood: WOOD.oak, up: 9 })) },
  { id: 'cabinet', name: 'Oak Sideboard', cat: 'storage', w: 2, h: 1, up: 12, rot: 4, surface: true, surfaceH: 14, desc: 'Drawers above, cupboards below.', art: (g, v, W, H, s) => FA.cabinet(g, v, W, H, s, opts({ wood: WOOD.oak, up: 12, depth: 12 })) },
  { id: 'bedside_table', name: 'Bedside Table', cat: 'storage', w: 1, h: 1, up: 10, rot: 4, surface: true, surfaceH: 12, desc: 'One drawer, one cupboard.', art: (g, v, W, H, s) => FA.cabinet(g, v, W, H, s, opts({ wood: WOOD.cherry, up: 10, depth: 12 })) },
  { id: 'barrel', name: 'Cider Barrel', cat: 'storage', w: 1, h: 1, up: 10, rot: 1, surface: true, surfaceH: 17, desc: 'Iron hoops, oak staves.', art: (g, v, W, H, s) => FA.barrel(g, v, W, H, s, opts({ wood: WOOD.oak })) },
  { id: 'grandfather_clock', name: 'Longcase Clock', cat: 'storage', w: 1, h: 1, up: 28, rot: 1, anim: 4, animFps: 2, desc: 'Tick... tock...', art: (g, v, W, H, s) => FA.grandfatherClock(g, v, W, H, s, opts({ wood: WOOD.walnut, up: 28 })) },
  // ---- lighting
  { id: 'floor_lamp', name: 'Brass Floor Lamp', cat: 'lighting', w: 1, h: 1, up: 22, rot: 1, toggle: true, light: { up: 31, radius: 72, color: WARM, intensity: 0.9 }, desc: 'Click or press E to switch.', art: FA.floorLamp },
  { id: 'table_lamp', name: 'Porcelain Table Lamp', cat: 'lighting', layer: 'small', w: 1, h: 1, up: 12, rot: 1, toggle: true, light: { up: 17, radius: 56, color: WARM, intensity: 0.8 }, desc: 'Sits on tables, desks and cabinets.', art: FA.tableLamp },
  { id: 'candelabra', name: 'Gilded Candelabra', cat: 'lighting', layer: 'small', w: 1, h: 1, up: 12, rot: 1, toggle: true, anim: 4, animFps: 8, light: { up: 20, radius: 50, color: FLAME, intensity: 0.75, flicker: 0.12 }, desc: 'Three tall candles.', art: FA.candelabra },
  { id: 'candle', name: 'Pewter Candle', cat: 'lighting', layer: 'small', w: 1, h: 1, up: 10, rot: 1, toggle: true, anim: 4, animFps: 8, light: { up: 16, radius: 36, color: FLAME, intensity: 0.65, flicker: 0.15 }, desc: 'A single flickering flame.', art: FA.candle },
  { id: 'crystal_ball', name: 'Scrying Orb', cat: 'lighting', layer: 'small', w: 1, h: 1, up: 10, rot: 1, toggle: true, anim: 4, animFps: 4, light: { up: 12, radius: 44, color: '#b48cff', intensity: 0.7, flicker: 0.05 }, desc: 'Swirls with arcane light.', art: FA.crystalBall },
  { id: 'wall_sconce', name: 'Brass Wall Sconce', cat: 'lighting', layer: 'wall', w: 1, h: 1, rot: 1, toggle: true, anim: 4, animFps: 8, wall: { pxW: 16, pxH: 18, y: 10 }, light: { wx: 8, wy: 5, radius: 52, color: FLAME, intensity: 0.7, flicker: 0.1 }, desc: 'A candle in a brass cup.', art: FA.wallSconce },
  { id: 'fireplace', name: 'Hearthstone Fireplace', cat: 'lighting', w: 3, h: 1, up: 40, price: 180, rot: 1, backWall: true, toggle: true, anim: 4, animFps: 8, surface: true, surfaceH: 31, light: { up: 12, radius: 96, color: '#ff9a48', intensity: 1.0, flicker: 0.14 }, desc: 'Must stand against the back wall.', art: FA.fireplace },
  // ---- rugs
  { id: 'rug_round', name: 'Round Crimson Rug', cat: 'rugs', layer: 'rug', w: 2, h: 2, rot: 1, desc: 'Walkable.', art: (g, v, W, H, s) => FA.rugRound(g, v, W, H, s, opts({ border: '#7a2632', trim: '#d9b25a', field: '#a83c48', accent: '#5a1820' })) },
  { id: 'rug_ornate', name: 'Grand Azure Rug', cat: 'rugs', layer: 'rug', w: 4, h: 3, rot: 2, desc: 'Walkable. Hand-knotted medallion.', art: (g, v, W, H, s) => FA.rugRect(g, v, W, H, s, opts({ border: '#1e2c50', trim: '#d9b25a', field: '#2d4478', accent: '#a83c48', fringe: '#efe3c6', pattern: 'medallion' })) },
  { id: 'rug_runner', name: 'Fern Runner', cat: 'rugs', layer: 'rug', w: 1, h: 3, rot: 2, desc: 'Walkable.', art: (g, v, W, H, s) => FA.rugRect(g, v, W, H, s, opts({ border: '#22402c', trim: '#e6c26a', field: '#335f3e', accent: '#a8822a', fringe: '#efe3c6', pattern: 'diamonds' })) },
  { id: 'rug_gold', name: 'Harvest Stripe Rug', cat: 'rugs', layer: 'rug', w: 3, h: 2, rot: 2, desc: 'Walkable.', art: (g, v, W, H, s) => FA.rugRect(g, v, W, H, s, opts({ border: '#6b3d22', trim: '#e6c26a', field: '#a8822a', accent: '#7a2632', fringe: '#efe3c6', pattern: 'stripes' })) },
  { id: 'rug_fur', name: 'Sheepskin Rug', cat: 'rugs', layer: 'rug', w: 2, h: 1, rot: 2, desc: 'Walkable. Very soft.', art: FA.rugFur },
  // ---- plants
  { id: 'potted_fern', name: 'Potted Fern', cat: 'plants', w: 1, h: 1, up: 8, rot: 1, desc: 'Terracotta and fronds.', art: FA.fern },
  { id: 'tall_plant', name: 'Glazed Fig Tree', cat: 'plants', w: 1, h: 1, up: 22, rot: 1, pad: 2, desc: 'Broad leaves in a teal pot.', art: FA.tallPlant },
  { id: 'succulent', name: 'Little Succulent', cat: 'plants', layer: 'small', w: 1, h: 1, up: 6, rot: 1, desc: 'Practically unkillable.', art: FA.succulent },
  { id: 'flower_vase', name: 'Wildflower Vase', cat: 'plants', layer: 'small', w: 1, h: 1, up: 10, rot: 1, desc: 'Freshly picked.', art: FA.flowerVase },
  // ---- wall decor
  { id: 'window', name: 'Arched Window', cat: 'wall', layer: 'wall', w: 2, h: 1, rot: 1, wall: { pxW: 32, pxH: 28, y: 4 }, light: { floor: true, radius: 58, color: '#8fb0ff', intensity: 0.35 }, desc: 'Moonlight spills onto the floor.', art: FA.windowItem },
  { id: 'painting_landscape', name: 'Vale Landscape', cat: 'wall', layer: 'wall', w: 2, h: 1, rot: 1, wall: { pxW: 32, pxH: 20, y: 7 }, desc: 'Oil on canvas, gilded frame.', art: FA.landscape },
  { id: 'painting_portrait', name: 'Portrait of a Wizard', cat: 'wall', layer: 'wall', w: 1, h: 1, rot: 1, wall: { pxW: 16, pxH: 22, y: 6 }, desc: 'Great-great-uncle Aldric.', art: FA.portrait },
  { id: 'tapestry', name: 'Oakheart Tapestry', cat: 'wall', layer: 'wall', w: 1, h: 1, rot: 1, wall: { pxW: 16, pxH: 30, y: 3 }, desc: 'A woven family crest.', art: FA.tapestry },
  { id: 'wall_clock', name: 'Pendulum Wall Clock', cat: 'wall', layer: 'wall', w: 1, h: 1, rot: 1, anim: 4, animFps: 2, wall: { pxW: 16, pxH: 24, y: 5 }, desc: 'Always five minutes fast.', art: FA.wallClock },
  { id: 'mirror', name: 'Oval Mirror', cat: 'wall', layer: 'wall', w: 1, h: 1, rot: 1, interact: 'appearance', wall: { pxW: 16, pxH: 20, y: 7 }, desc: 'Gilt-framed looking glass. Use it to change your appearance.', art: FA.mirror },
  { id: 'shield_crest', name: 'Shield & Swords', cat: 'wall', layer: 'wall', w: 2, h: 1, rot: 1, wall: { pxW: 32, pxH: 22, y: 5 }, desc: 'Retired, but polished.', art: FA.shieldCrest },
  { id: 'wall_shelf', name: "Alchemist's Shelf", cat: 'wall', layer: 'wall', w: 2, h: 1, rot: 1, wall: { pxW: 32, pxH: 18, y: 9 }, desc: 'Potions, books and a tiny skull.', art: FA.wallShelf },
  { id: 'world_map', name: 'Map of the Realm', cat: 'wall', layer: 'wall', w: 2, h: 1, rot: 1, wall: { pxW: 32, pxH: 18, y: 8 }, desc: 'X marks the spot.', art: FA.worldMap },
  // ---- ornaments
  { id: 'book_stack', name: 'Stack of Tomes', cat: 'decor', layer: 'small', w: 1, h: 1, up: 10, rot: 1, desc: 'One of them is open.', art: FA.bookStack },
  { id: 'potion_set', name: 'Potion Bottles', cat: 'decor', layer: 'small', w: 1, h: 1, up: 10, rot: 1, desc: 'Do not drink the blue one.', art: FA.potionSet },
  // ---- utility
  { id: 'quest_board', name: 'Quest Board', cat: 'utility', w: 2, h: 1, up: 26, rot: 1, interact: 'quests', price: 60, desc: 'Notices, bounties and requests from the realm. Press E to read.', art: FA.questBoard },
  { id: 'tea_set', name: 'Porcelain Tea Set', cat: 'decor', layer: 'small', w: 1, h: 1, up: 8, rot: 1, desc: 'Still warm.', art: FA.teaSet },
];


/** Default shop price: category base plus a little per tile, rounded to 5. */
const BASE_PRICE: Record<string, number> = { beds: 40, seating: 18, tables: 22, storage: 28, lighting: 24, rugs: 10, plants: 12, wall: 16, decor: 8, utility: 40 };
function defaultPrice(it: { cat: string; w: number; h: number; layer?: Layer }): number {
  const tiles = it.layer === 'wall' ? it.w : it.w * it.h;
  return Math.round(((BASE_PRICE[it.cat] ?? 20) + tiles * 6) / 5) * 5;
}

export const ITEMS: ItemDef[] = RAW.map((it) => {
  const layer: Layer = it.layer ?? 'floor';
  return {
    ...it,
    price: it.price ?? defaultPrice(it),
    layer,
    up: it.up ?? 0,
    solid: layer === 'floor' || layer === 'small',
    defaultOn: it.toggle ? (it.defaultOn ?? true) : undefined,
  };
});
const BY_ID = new Map(ITEMS.map((i) => [i.id, i]));

export const Catalog = {
  CATEGORIES,
  items: ITEMS,
  get(id: string): ItemDef | undefined {
    return BY_ID.get(id);
  },
  /** Like get() but throws – for ids that are known to be valid. */
  def(id: string): ItemDef {
    const d = BY_ID.get(id);
    if (!d) throw new Error('Unknown item ' + id);
    return d;
  },
  /** Footprint size for a given orientation. */
  size(def: ItemDef, dir: Dir | number): { w: number; h: number } {
    if (def.layer === 'wall') return { w: def.w, h: 1 };
    return dir % 2 === 1 && def.rot > 1 ? { w: def.h, h: def.w } : { w: def.w, h: def.h };
  },
  nextDir(def: ItemDef, dir: Dir): Dir {
    if (def.rot === 1) return 0;
    if (def.rot === 2) return dir % 2 === 0 ? 1 : 0;
    return ((dir + 1) % 4) as Dir;
  },
};
