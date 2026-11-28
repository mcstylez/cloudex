/**
 * Character appearance: the player's chosen race, hair, beard, eyes and
 * starter outfit. Plain JSON so it can be saved locally today and sent to
 * other players by the multiplayer service later (see net/protocol.ts).
 */
import { shade } from '../pixel';

export type Race = 'human' | 'elf' | 'dwarf' | 'orc';
export type HairStyle = 'short' | 'long' | 'ponytail' | 'braids' | 'mohawk' | 'bald';
export type Beard = 'none' | 'short' | 'long' | 'moustache';
export type Outfit = 'wanderer' | 'ranger' | 'apprentice' | 'smith' | 'noble';

export interface Appearance {
  race: Race;
  /** index into the race's skin tones */
  skin: number;
  hair: HairStyle;
  hairColor: number;
  beard: Beard;
  eyes: number;
  outfit: Outfit;
  /** index into the outfit's colourways */
  outfitColor: number;
}

export interface Option<T extends string> {
  id: T;
  name: string;
}

export const RACES: (Option<Race> & { desc: string })[] = [
  { id: 'human', name: 'Human', desc: 'Adaptable folk found in every corner of the realm.' },
  { id: 'elf', name: 'Elf', desc: 'Graceful, long-lived and keen of ear.' },
  { id: 'dwarf', name: 'Dwarf', desc: 'Short, sturdy and famously bearded.' },
  { id: 'orc', name: 'Orc', desc: 'Broad-shouldered, tusked and fiercely loyal.' },
];
export const HAIR_STYLES: Option<HairStyle>[] = [
  { id: 'short', name: 'Tousled' },
  { id: 'long', name: 'Long' },
  { id: 'ponytail', name: 'Ponytail' },
  { id: 'braids', name: 'Braids' },
  { id: 'mohawk', name: 'Mohawk' },
  { id: 'bald', name: 'Bald' },
];
export const BEARDS: Option<Beard>[] = [
  { id: 'none', name: 'None' },
  { id: 'short', name: 'Short beard' },
  { id: 'long', name: 'Long beard' },
  { id: 'moustache', name: 'Moustache' },
];
export const OUTFITS: (Option<Outfit> & { desc: string })[] = [
  { id: 'wanderer', name: 'Wanderer', desc: 'Tunic, leather vest and scarf.' },
  { id: 'ranger', name: 'Ranger', desc: 'Hooded travelling cloak and bracers.' },
  { id: 'apprentice', name: 'Apprentice', desc: 'A scholar’s robe with a silk sash.' },
  { id: 'smith', name: 'Smith', desc: 'Work shirt and a heavy leather apron.' },
  { id: 'noble', name: 'Squire', desc: 'A buttoned doublet with a high collar.' },
];

export const SKIN_TONES: Record<Race, string[]> = {
  human: ['#f6d2b0', '#e8b48c', '#c68a5e', '#8d5a3b'],
  elf: ['#fbe4d2', '#f0cfb2', '#d6b38c', '#b9a6cc'],
  dwarf: ['#f2c09c', '#dca27c', '#b67a52', '#8a5a3e'],
  orc: ['#82a85c', '#6a8f4c', '#8f9c6c', '#a07c5a'],
};
export const HAIR_COLORS: { name: string; c: string }[] = [
  { name: 'Raven', c: '#2b2523' },
  { name: 'Chestnut', c: '#4f2f1f' },
  { name: 'Brown', c: '#7a4b2b' },
  { name: 'Auburn', c: '#a4502c' },
  { name: 'Copper', c: '#cf5a2e' },
  { name: 'Golden', c: '#d9ae5a' },
  { name: 'Platinum', c: '#efe2bd' },
  { name: 'Silver', c: '#b9bac4' },
  { name: 'Snow', c: '#f5f3ee' },
  { name: 'Midnight', c: '#33508c' },
  { name: 'Moss', c: '#5b8a46' },
];
export const EYE_COLORS: { name: string; c: string }[] = [
  { name: 'Blue', c: '#3d6fb4' },
  { name: 'Green', c: '#4a8a3a' },
  { name: 'Brown', c: '#6b4226' },
  { name: 'Amber', c: '#c8901e' },
  { name: 'Violet', c: '#8050b4' },
  { name: 'Crimson', c: '#b83a2a' },
  { name: 'Grey', c: '#7a8088' },
];

/** Outfit colourway: letters used by the outfit maps. */
export interface OutfitPalette {
  name: string;
  /** main cloth, shade, light */
  a: string;
  A: string;
  c: string;
  /** secondary layer (vest, cloak, apron) */
  d: string;
  D: string;
  /** accent (scarf, sash, collar, bracers) */
  f: string;
  F: string;
  q: string;
  /** belt, metal */
  l: string;
  g: string;
  G: string;
  /** trousers */
  p: string;
  P: string;
  u: string;
  /** boots */
  t: string;
  T: string;
  y: string;
}

const pal = (name: string, main: string, sec: string, acc: string, trousers: string, boots: string, metal = '#ecc462', belt = '#3a2418'): OutfitPalette => ({
  name,
  a: main,
  A: shade(main, -0.28),
  c: shade(main, 0.2),
  d: sec,
  D: shade(sec, -0.3),
  f: acc,
  F: shade(acc, -0.3),
  q: shade(acc, 0.25),
  l: belt,
  g: metal,
  G: shade(metal, -0.3),
  p: trousers,
  P: shade(trousers, -0.28),
  u: shade(trousers, 0.14),
  t: boots,
  T: shade(boots, -0.32),
  y: shade(boots, 0.22),
});

export const OUTFIT_PALETTES: Record<Outfit, OutfitPalette[]> = {
  wanderer: [
    pal('Azure', '#4569a0', '#7d4c2c', '#c8443a', '#4a4038', '#6e4227'),
    pal('Meadow', '#4f8a4a', '#3b2f2a', '#e0b040', '#4f4234', '#5a3a22'),
    pal('Wine', '#8a3442', '#b58a5a', '#2f8a86', '#3c3a44', '#4a2e1e'),
  ],
  ranger: [
    pal('Forest', '#6d7a46', '#2f5a34', '#7a5034', '#4a4234', '#5a3a22', '#c8ccd4'),
    pal('Ash', '#8a8070', '#55585e', '#3a2a22', '#3a3a3e', '#2e2620', '#c8ccd4'),
    pal('Autumn', '#a0703a', '#7a3a24', '#5a3a22', '#4a3a2c', '#4a2c1a', '#ecc462'),
  ],
  apprentice: [
    pal('Sapphire', '#3a4f9a', '#3a4f9a', '#e2b84a', '#2c2c38', '#3a2a22', '#ecc462'),
    pal('Amethyst', '#6a3c8a', '#6a3c8a', '#c8ccd8', '#2c2834', '#3a2a22', '#c8ccd8'),
    pal('Ember', '#a83a2c', '#a83a2c', '#2a2226', '#2c2424', '#2a1e18', '#ecc462'),
  ],
  smith: [
    pal('Linen', '#e2d6bc', '#6e4428', '#6e4428', '#4a4038', '#4a2e1c', '#9aa0aa'),
    pal('Soot', '#8a8c90', '#2e2a28', '#2e2a28', '#3a3634', '#2a201a', '#9aa0aa'),
    pal('Indigo', '#4c5f8a', '#a07a4a', '#a07a4a', '#3e3a36', '#5a3a22', '#9aa0aa'),
  ],
  noble: [
    pal('Crimson', '#9a2c34', '#9a2c34', '#ecc462', '#2e2a30', '#3a2418', '#ecc462'),
    pal('Navy', '#2e3f70', '#2e3f70', '#d0d4dc', '#2a2a32', '#2a1e18', '#d0d4dc'),
    pal('Emerald', '#2d7050', '#2d7050', '#ecc462', '#2e2a26', '#3a2418', '#ecc462'),
  ],
};

export const DEFAULT_APPEARANCE: Appearance = { race: 'human', skin: 1, hair: 'short', hairColor: 1, beard: 'none', eyes: 2, outfit: 'wanderer', outfitColor: 0 };

/** A sensible starting look for each race (used when switching race). */
export const RACE_PRESETS: Record<Race, Partial<Appearance>> = {
  human: { hair: 'short', hairColor: 1, beard: 'none' },
  elf: { hair: 'long', hairColor: 6, beard: 'none', eyes: 1 },
  dwarf: { hair: 'short', hairColor: 3, beard: 'long', eyes: 2, skin: 0 },
  orc: { hair: 'mohawk', hairColor: 0, beard: 'none', eyes: 5 },
};

/** Clamp/repair an appearance from untrusted data (saves, network). */
export function sanitizeAppearance(a: Partial<Appearance> | null | undefined): Appearance {
  const d = DEFAULT_APPEARANCE;
  const pick = <T extends string>(v: unknown, list: Option<T>[], def: T): T => (list.some((o) => o.id === v) ? (v as T) : def);
  const idx = (v: unknown, n: number, def: number) => (Number.isInteger(v) && (v as number) >= 0 && (v as number) < n ? (v as number) : def);
  const race = pick(a?.race, RACES, d.race);
  const outfit = pick(a?.outfit, OUTFITS, d.outfit);
  return {
    race,
    skin: idx(a?.skin, SKIN_TONES[race].length, 0),
    hair: pick(a?.hair, HAIR_STYLES, d.hair),
    hairColor: idx(a?.hairColor, HAIR_COLORS.length, d.hairColor),
    beard: pick(a?.beard, BEARDS, d.beard),
    eyes: idx(a?.eyes, EYE_COLORS.length, d.eyes),
    outfit,
    outfitColor: idx(a?.outfitColor, OUTFIT_PALETTES[outfit].length, 0),
  };
}

export function randomAppearance(rand: () => number = Math.random): Appearance {
  const r = <T>(list: T[]) => list[Math.floor(rand() * list.length)];
  const race = r(RACES).id;
  const outfit = r(OUTFITS).id;
  const beardPool: Beard[] = race === 'dwarf' ? ['long', 'long', 'short'] : race === 'elf' ? ['none'] : ['none', 'none', 'short', 'moustache'];
  return {
    race,
    skin: Math.floor(rand() * SKIN_TONES[race].length),
    hair: r(HAIR_STYLES).id,
    hairColor: Math.floor(rand() * HAIR_COLORS.length),
    beard: r(beardPool),
    eyes: Math.floor(rand() * EYE_COLORS.length),
    outfit,
    outfitColor: Math.floor(rand() * OUTFIT_PALETTES[outfit].length),
  };
}

export function appearanceKey(a: Appearance): string {
  return [a.race, a.skin, a.hair, a.hairColor, a.beard, a.eyes, a.outfit, a.outfitColor].join('.');
}
