/*
 * Original player character: a young adventurer with tousled auburn hair, a
 * green tunic with gold trim, a burgundy travelling cape and a leather
 * satchel. 16x32 px (one tile wide, two tiles tall) with four directions, a
 * two-frame idle "breathing" loop and a four-frame walk cycle.
 *
 * Heads are hand-drawn character maps; the body is assembled from shaded
 * parts so the walk cycle can move legs, arms and cape independently.
 */
import { canvas, R, P, drawMap, flipH, type G } from './pixel';
import type { Facing } from '../core/types';

interface Pose {
  leg: number;
  bob: number;
  arm: number;
}

const OL = '#2a1812';
const HEAD_PAL: Record<string, string> = {
  o: OL,
  h: '#8e4a26',
  H: '#5e2f1a',
  i: '#b9693a',
  j: '#de9a5a',
  s: '#f6d1ad',
  S: '#dfa47f',
  k: '#c4856a',
  e: '#2a2338',
  E: '#3e6cae',
  w: '#ffffff',
  b: '#f0a08e',
  m: '#a9564b',
};
const C = {
  t: '#3f8a4f',
  T: '#2c633b',
  D: '#1f4a2c',
  l: '#66b06b',
  c: '#f1e6cb',
  cs: '#cdb994',
  g: '#ebc25a',
  G: '#a87c2c',
  belt: '#6a4026',
  beltD: '#43281a',
  strap: '#7d5230',
  bag: '#9a6438',
  bagL: '#c08550',
  pant: '#5b4838',
  pantD: '#3f3128',
  pantL: '#6f5a47',
  boot: '#55331f',
  bootD: '#33200f',
  bootL: '#7a5034',
  cape: '#8a2a35',
  capeD: '#5e1a24',
  capeL: '#b0404a',
  skin: '#f6d1ad',
  skinS: '#dfa47f',
};

// prettier-ignore
const HEAD_DOWN = [
  '................',
  '.....oooooo.....',
  '...oohhiijhoo...',
  '..ohhhijjihhHo..',
  '.ohhhhiihhhhhHo.',
  '.ohhhhhhhhhhhHo.',
  'ohHhhhhhhhhhhHHo',
  'ohHhhHhhhhHhhHHo',
  'ohHhHsHhhHssHhHo',
  'ohHssssssssssHHo',
  'ohHsHHssssHHsHHo',
  'ohHseessssseesHo',
  'ohHswEsssswEsHHo',
  'ohHbEEssssEEbHHo',
  '.oHSsssmmsssSHo.',
  '..ooSSSSSSSSoo..',
];
// prettier-ignore
const HEAD_UP = [
  '................',
  '.....oooooo.....',
  '...oohhiijhoo...',
  '..ohhhijjihhHo..',
  '.ohhhiiihhhhhHo.',
  '.ohhhihhhhhhhHo.',
  'ohHhhhHhhhhHhHHo',
  'ohHhhhHhhhhHhHHo',
  'ohHhhHhhhhhHhHHo',
  'ohHhhHhhhHhhHHHo',
  'ohHHhhhhhHhhHHHo',
  'ohHHhhhhhhHhHHHo',
  'ohHHHhhhhhHHHHHo',
  '.oHHhHhhhHhHHHo.',
  '.ooHHHHHHHHHHoo.',
  '...oSSSSSSSSo...',
];
// prettier-ignore
const HEAD_LEFT = [
  '................',
  '.....oooooo.....',
  '...oohhhiihoo...',
  '..ohhhhijjihHo..',
  '.ohhhhhiihhhhHo.',
  '.ohhhhhhhhhhhHo.',
  'ohhhhhhhhhhhhHHo',
  'ohHhhhhhhhhhhHHo',
  'oshHshhhhhhhhHHo',
  'osssssshhhhhhHHo',
  'osHHssssShhhhHHo',
  'oseessssSkhhhHHo',
  'oswEsssssShhHHHo',
  'osEEbssssShHHHo.',
  '.osmssssSHHHHo..',
  '..ooSSSSoHHHo...',
];

type Part = [number, number, number, number, string];

/** Draws parts with a shared 1px outline around the combined silhouette. */
function parts(g: G, list: Part[]): void {
  for (const p of list) R(g, p[0] - 1, p[1] - 1, p[2] + 2, p[3] + 2, OL);
  for (const p of list) R(g, p[0], p[1], p[2], p[3], p[4]);
}

function boot(g: G, x: number, bottom: number, w: number, toeLeft: boolean): void {
  R(g, x, bottom - 2, w, 3, C.boot);
  R(g, x, bottom, w, 1, C.bootD);
  R(g, toeLeft ? x : x + w - 2, bottom - 2, 1, 1, C.bootL);
  R(g, x, bottom - 2, w, 1, C.bootL);
}

function frontBack(g: G, back: boolean, pose: Pose): void {
  const u = pose.bob,
    arm = pose.arm,
    leg = pose.leg;
  const yL = 30 - (leg < 0 ? 1 : 0);
  const yR = 30 - (leg > 0 ? 1 : 0);
  // cape behind the body (visible from the back, peeking at the sides from the front)
  const list: Part[] = [
    ...(back ? [] : ([[3, 17 + u, 10, 7, C.capeD]] as Part[])),
    [5, 24, 3, yL - 26, C.pant],
    [8, 24, 3, yR - 26, C.pant],
    [4, yL - 2, 4, 3, C.boot],
    [8, yR - 2, 4, 3, C.boot],
    [2, 17 + u, 2, 5 + arm, C.T],
    [12, 17 + u, 2, 5 - arm, C.T],
    [4, 16 + u, 8, 6, C.t],
    [3, 21 + u, 10, 3, C.t],
  ];
  parts(g, list);
  // legs
  R(g, 5, 24, 1, yL - 26, C.pantL);
  R(g, 7, 24, 1, yL - 26, C.pantD);
  R(g, 10, 24, 1, yR - 26, C.pantD);
  boot(g, 4, yL, 4, true);
  boot(g, 8, yR, 4, false);
  // hands + gold cuffs
  R(g, 2, 21 + u + arm, 2, 2, C.skin);
  R(g, 3, 22 + u + arm, 1, 1, C.skinS);
  R(g, 12, 21 + u - arm, 2, 2, C.skin);
  R(g, 13, 22 + u - arm, 1, 1, C.skinS);
  R(g, 2, 20 + u + arm, 2, 1, C.g);
  R(g, 12, 20 + u - arm, 2, 1, C.g);
  // sleeves shading
  R(g, 2, 17 + u, 1, 3 + arm, C.t);
  R(g, 13, 17 + u, 1, 3 - arm, C.D);
  // tunic shading + hem trim
  R(g, 4, 16 + u, 1, 5, C.l);
  R(g, 11, 16 + u, 1, 5, C.T);
  R(g, 12, 21 + u, 1, 2, C.T);
  R(g, 3, 23 + u, 10, 1, C.g);
  P(g, 12, 23 + u, C.G);
  // belt
  R(g, 4, 20 + u, 8, 1, C.belt);
  if (!back) {
    // collar, V-neck, centre seam and buckle
    R(g, 6, 16 + u, 4, 1, C.c);
    R(g, 7, 17 + u, 2, 1, C.c);
    P(g, 9, 16 + u, C.cs);
    R(g, 8, 18 + u, 1, 2, C.T);
    R(g, 7, 20 + u, 2, 1, C.g);
    P(g, 8, 20 + u, C.G);
    // satchel strap across the chest + cape clasp
    for (let i = 0; i < 5; i++) P(g, 5 + i, 16 + u + i, C.strap);
    P(g, 4, 16 + u, C.g);
    P(g, 11, 16 + u, C.g);
    // satchel on the hip
    R(g, 10, 21 + u, 3, 2, C.bag);
    P(g, 10, 21 + u, C.bagL);
  } else {
    // the cape hangs over the back of the tunic
    parts(g, [[4, 16 + u, 8, 1, C.cape], [3, 17 + u, 10, 8 + (leg === 0 ? 0 : 1), C.cape]]);
    const ch = 8 + (leg === 0 ? 0 : 1);
    R(g, 3, 17 + u, 1, ch, C.capeL);
    R(g, 4, 16 + u, 7, 1, C.capeL);
    R(g, 12, 17 + u, 1, ch, C.capeD);
    // soft folds that sway with the stride
    const sw = leg;
    R(g, 6 + (sw > 0 ? 1 : 0), 20 + u, 1, ch - 4, C.capeD);
    R(g, 9 + (sw < 0 ? -1 : 0), 21 + u, 1, ch - 5, C.capeD);
    R(g, 7, 19 + u, 1, 2, C.capeL);
    R(g, 3, 16 + u + ch, 10, 1, C.capeD);
    // gold clasps on the shoulders
    P(g, 4, 16 + u, C.g);
    P(g, 11, 16 + u, C.g);
  }
}

function side(g: G, pose: Pose): void {
  const u = pose.bob,
    leg = pose.leg,
    arm = pose.arm;
  const list: Part[] = [];
  // cape trails behind (to the right when facing left)
  list.push([9, 17 + u, 4, 8 + (leg === 0 ? 0 : 1), C.cape]);
  let front: [number, number], backL: [number, number] | null;
  if (leg === 0) {
    front = [6, 4];
    backL = null;
  } else {
    front = [4, 3];
    backL = [9, 3];
  }
  if (backL) {
    list.push([backL[0], 24, backL[1], 4, leg > 0 ? C.pantD : C.pant]);
    list.push([backL[0], 28, 4, 3, C.boot]);
  }
  list.push([front[0], 24, front[1], 4, leg < 0 ? C.pantD : C.pant]);
  list.push([front[0] - 1, 28, front[1] + 1, 3, C.boot]);
  list.push([5, 16 + u, 6, 6, C.t]);
  list.push([4, 21 + u, 8, 3, C.t]);
  parts(g, list);
  // cape shading
  R(g, 12, 18 + u, 1, 6, C.capeD);
  R(g, 10, 17 + u, 1, 7, C.capeL);
  // boots
  boot(g, front[0] - 1, 30, front[1] + 1, true);
  if (backL) {
    R(g, backL[0], 28, 4, 3, C.bootD);
    R(g, backL[0], 28, 4, 1, C.boot);
  }
  R(g, front[0], 24, 1, 4, C.pantL);
  // tunic
  R(g, 5, 16 + u, 1, 5, C.l);
  R(g, 4, 23 + u, 8, 1, C.g);
  R(g, 5, 20 + u, 6, 1, C.belt);
  R(g, 5, 16 + u, 2, 1, C.c);
  // satchel
  R(g, 8, 20 + u, 3, 3, OL);
  R(g, 8, 21 + u, 3, 2, C.bag);
  P(g, 9, 21 + u, C.g);
  // near arm swings forward/back
  const ax = 7 - arm * 2;
  R(g, ax - 1, 16 + u, 4, 8, OL);
  R(g, ax, 17 + u, 2, 4, C.T);
  R(g, ax, 17 + u, 1, 3, C.t);
  R(g, ax, 20 + u, 2, 1, C.g);
  R(g, ax, 21 + u, 2, 2, C.skin);
  P(g, ax + 1, 22 + u, C.skinS);
}

const WALK: Pose[] = [
  { leg: 1, bob: 0, arm: 1 },
  { leg: 0, bob: -1, arm: 0 },
  { leg: -1, bob: 0, arm: -1 },
  { leg: 0, bob: -1, arm: 0 },
];
const IDLE: Pose[] = [
  { leg: 0, bob: 0, arm: 0 },
  { leg: 0, bob: 1, arm: 0 },
];

function frame(dir: Facing, pose: Pose): HTMLCanvasElement {
  const { c, g } = canvas(16, 32);
  if (dir === 'down' || dir === 'up') {
    frontBack(g, dir === 'up', pose);
    drawMap(g, dir === 'up' ? HEAD_UP : HEAD_DOWN, HEAD_PAL, 0, pose.bob);
  } else {
    side(g, pose);
    drawMap(g, HEAD_LEFT, HEAD_PAL, 0, pose.bob);
  }
  return c;
}

type Anim = 'idle' | 'walk';
type Sheet = Record<Facing, Record<Anim, HTMLCanvasElement[]>>;
let sheet: Sheet | null = null;
function build(): Sheet {
  const make = (dir: Facing) => ({ idle: IDLE.map((p) => frame(dir, p)), walk: WALK.map((p) => frame(dir, p)) });
  const left = make('left');
  sheet = {
    down: make('down'),
    up: make('up'),
    left,
    right: { idle: left.idle.map(flipH), walk: left.walk.map(flipH) },
  };
  return sheet;
}

export const PlayerArt = {
  get(dir: Facing, anim: Anim, i: number): HTMLCanvasElement {
    const set = (sheet ?? build())[dir][anim];
    return set[((i % set.length) + set.length) % set.length];
  },
  /** All frames, used to pre-upload player textures to the GPU. */
  all(): HTMLCanvasElement[] {
    const s = sheet ?? build();
    return Object.values(s).flatMap((d) => [...d.idle, ...d.walk]);
  },
};
