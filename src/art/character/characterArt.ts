/*
 * Layered, palette-swapped character sprites.
 *
 * A frame is composited from hand-drawn character maps, back to front:
 *   legs → outfit torso (→ robe skirt) → side arm → head → beard → hair →
 *   race features (ears, tusks)
 * Map letters are semantic (skin, hair, cloth, …) and are resolved against
 * the palettes chosen in the Appearance. Broad races (dwarves, orcs) reuse
 * the same maps, widened by duplicating the centre columns; dwarves are also
 * drawn lower to make them shorter.
 *
 * Frames are 16×32 px: four directions, a two-frame idle loop and a
 * four-frame walk cycle. Sheets are cached per appearance.
 */
import { canvas, R, P, drawMap, flipH, shade, type G } from '../pixel';
import type { Facing } from '../../core/types';
import { appearanceKey, EYE_COLORS, HAIR_COLORS, OUTFIT_PALETTES, SKIN_TONES, type Appearance, type Outfit, type HairStyle, type Beard, type Race } from './appearance';

type Dir3 = 'down' | 'up' | 'left';
type Map16 = readonly string[];
interface Pose {
  leg: number;
  bob: number;
  arm: number;
}

const OL = '#231611';

// ------------------------------------------------------------ row helpers
/** front/back torso row: arm(2) + body(6) + arm(2) */
const F = (l: string, t: string, r: string) => '..o' + l + t + r + 'o..';
/** 8-wide neck / hem row */
const N8 = (t: string) => '...o' + t + 'o...';
/** 6-wide row (neck, side torso) */
const N6 = (t: string) => '....o' + t + 'o....';
/** 4-wide row (side neck / side hip) */
const N4 = (t: string) => '.....o' + t + 'o.....';
const HIP = N6('pppPPP');
const SIDE_HIP = N4('pppP');

/** Duplicate the centre columns: makes a map 2px broader (orcs, dwarves). */
function widen(m: Map16): string[] {
  return m.map((r) => (r.length === 16 ? r.slice(1, 8) + r[7] + r[8] + r.slice(8, 15) : r));
}

// ------------------------------------------------------------- bald heads
// prettier-ignore
const HEAD: Record<Dir3, Map16> = {
  down: [
    '................',
    '......oooo......',
    '....oossssoo....',
    '...osssssssso...',
    '..osssssssssSo..',
    '..osssssssssSo..',
    '..osssssssssSo..',
    '..ossbssssbsSo..',
    '..ossessssesSo..',
    '..ossEssssEsSo..',
    '..oSssssssssSo..',
    '...oSssskssSo...',
    '....ooSSSSoo....',
  ],
  up: [
    '................',
    '......oooo......',
    '....oossssoo....',
    '...osssssssSo...',
    '..osssssssssSo..',
    '..osssssssssSo..',
    '..osssssssssSo..',
    '..osssssssssSo..',
    '..osssssssssSo..',
    '..oSssssssssSo..',
    '..oSSsssssSSSo..',
    '...oSSSSSSSSo...',
    '....oSSSSSSo....',
  ],
  left: [
    '................',
    '......oooo......',
    '....oossssoo....',
    '...osssssssSo...',
    '..osssssssssSo..',
    '..osssssssssSo..',
    '..osssssssssSo..',
    '..osbssssssSSo..',
    '..osessSSssSSo..',
    '..osEssSksSSSo..',
    '.osssssSssSSo...',
    '..oksssssSSo....',
    '...ooSSSSoo.....',
  ],
};

// ------------------------------------------------------------------ hair
// '.' = transparent (skin from the head shows through)
// prettier-ignore
const HAIR_TOP = [
  '................',
  '......oooo......',
  '....oohhiioo....',
  '...ohhhijjhho...',
  '..ohhhhhiihhho..',
];
// prettier-ignore
const HAIR: Record<Exclude<HairStyle, 'bald'>, Record<Dir3, Map16>> = {
  short: {
    down: [...HAIR_TOP,
      '..ohHhhhhhhhHo..',
      '..oHhH.hh.HhHo..',
      '..oH........Ho..',
      '..oH........Ho..',
      '..oH........Ho..'],
    up: [...HAIR_TOP,
      '..ohHhhhhhhhHo..',
      '..oHhhiihhhhHo..',
      '..oHhihhhhhhHo..',
      '..oHhhhhhhhhHo..',
      '..oHHhhhhhhHHo..',
      '..oHHHhhhhHHHo..',
      '...oHHHHHHHHo...'],
    left: [...HAIR_TOP,
      '..ohhhhhhhhhHo..',
      '..ohhHhhhhhhHo..',
      '...o..HhhhhhHo..',
      '.........hhhHo..',
      '.........hhhHo..',
      '.........hhHo...',
      '..........HHo...'],
  },
  long: {
    down: [...HAIR_TOP,
      '.ohHhhhhhhhhHho.',
      '.ohHhhh..hhhHho.',
      '.ohH........Hho.',
      '.ohH........Hho.',
      '.ohH........Hho.',
      '.ohH........Hho.',
      '.ohHo......oHho.',
      '.ohHo......oHho.',
      '.ohHo......oHho.',
      '.oHHo......oHHo.',
      '..oo........oo..'],
    up: [...HAIR_TOP,
      '.ohHhhhhhhhhHho.',
      '.ohHhhiihhhhHho.',
      '.ohHhihhhhhhHho.',
      '.ohHhhhhhhhhHho.',
      '.ohHhhhhhhhhHho.',
      '.ohHHhhhhhhHHho.',
      '.ohHHhhhhhhHHho.',
      '.ohHHhhhhhhHHho.',
      '.ohHHHhhhhHHHho.',
      '..oHHHhhhhHHHo..',
      '...oHHHHHHHHo...',
      '....oooooooo....'],
    left: [...HAIR_TOP,
      '..ohhhhhhhhhHHo.',
      '..ohhHhhhhhhHHo.',
      '...o..HhhhhhHHo.',
      '.......hhhhhHHo.',
      '.......hhhhhHHo.',
      '........hhhhHHo.',
      '.........hhhHHo.',
      '.........hhhHHo.',
      '.........hhHHo..',
      '.........hHHo...',
      '..........oo....'],
  },
  ponytail: { down: [], up: [], left: [] }, // built from 'short' + a tail (see drawHair)
  braids: { down: [], up: [], left: [] }, // built from 'short' + braids
  mohawk: {
    down: [
      '.......oo.......',
      '......ohjo......',
      '......ohio......',
      '......ohho......',
      '......ohho......',
      '......oHHo......',
      '.......oo.......'],
    up: [
      '.......oo.......',
      '......ohjo......',
      '......ohio......',
      '......ohho......',
      '......ohHo......',
      '......ohHo......',
      '......oHHo......',
      '......oHHo......',
      '......oHHo......',
      '.......oo.......'],
    left: [
      '.....o.o.o......',
      '....ohohohoo....',
      '....ohjhhhhho...',
      '.....ohhhhhhho..',
      '.......ooHHHHo..',
      '...........oo...'],
  },
};

// ----------------------------------------------------------------- beards
// rows are relative to the head origin
// prettier-ignore
const BEARD: Record<Exclude<Beard, 'none'>, Partial<Record<Dir3, Map16>>> = {
  short: {
    down: ['', '', '', '', '', '', '', '', '',
      '..oH........Ho..',
      '..oHh......hHo..',
      '..oHhhhh.hhhHo..',
      '...oHhhhhhhHo...',
      '....oooooooo....'],
    left: ['', '', '', '', '', '', '', '', '',
      '.........Ho.....',
      '....ohhhhHo.....',
      '..ohhhhhhHo.....',
      '...ohhhhHo......',
      '....oooo........'],
  },
  long: {
    down: ['', '', '', '', '', '', '', '', '',
      '..oH........Ho..',
      '..oHh......hHo..',
      '..oHhhhh.hhhHo..',
      '..oHhhhhhhhhHo..',
      '...oHhhihhhHo...',
      '....oHhihhHo....',
      '.....oHhhHo.....',
      '......oHHo......',
      '.......oo.......'],
    left: ['', '', '', '', '', '', '', '', '',
      '.........Ho.....',
      '....ohhhhHo.....',
      '..ohhhhhhHo.....',
      '.ohhhhhhhHo.....',
      '.ohhihhhHo......',
      '..ohihhHo.......',
      '...ohhHo........',
      '....oHo.........',
      '.....o..........'],
  },
  moustache: {
    down: ['', '', '', '', '', '', '', '', '', '',
      '....oHhhhhhHo...',
      '....oH.....Ho...'],
    left: ['', '', '', '', '', '', '', '', '', '',
      '..ohhhHo........',
      '..oHo...........'],
  },
};
// moustache rows are offset one column to sit under the nose
(BEARD.moustache.down as string[])[10] = '....oHhhhhHo....';
(BEARD.moustache.down as string[])[11] = '....oH....Ho....';

// ---------------------------------------------------------------- outfits
interface OutfitDef {
  maps: Record<Dir3, Map16>;
  robe?: boolean;
  bareForearms?: boolean;
  /** side-view sleeve colours: main, light, shade */
  arm: [string, string, string];
}
// prettier-ignore
const OUTFIT_MAPS: Record<Outfit, OutfitDef> = {
  wanderer: {
    arm: ['a', 'c', 'A'],
    maps: {
      down: [N6('ffqqff'), N8('aFffffFa'), F('ca', 'dafFad', 'aA'), F('ca', 'dafFad', 'aA'), F('ca', 'daaAad', 'aA'), F('ca', 'daaAad', 'aA'),
        F('sS', 'llGgll', 'sS'), F('Ss', 'dDdDdD', 'sS'), N8('daaaaaAD'), HIP],
      up: [N6('ffffff'), N8('aFffffFa'), F('ca', 'ddfFdd', 'aA'), F('ca', 'ddfFdd', 'aA'), F('ca', 'dddDdd', 'aA'), F('ca', 'dddDdd', 'aA'),
        F('sS', 'llllll', 'sS'), F('Ss', 'aaaaaa', 'sS'), N8('aaaaaaAA'), HIP],
      left: [N4('ffqf'), N6('fFffFa'), N6('adaadA'), N6('adaadA'), N6('adaadA'), N6('adaadA'), N6('lGglll'), N6('daaaaD'), N6('daaaAD'), SIDE_HIP],
    },
  },
  ranger: {
    arm: ['d', 'd', 'D'],
    maps: {
      down: [N8('DddddddD'), F('dd', 'aaccaa', 'dD'), F('dd', 'aacaaa', 'dD'), F('dd', 'aaaaaa', 'dD'), F('fd', 'aaaaaa', 'df'), F('fd', 'aaaaaa', 'df'),
        F('sS', 'llgGll', 'sS'), F('Ss', 'Daaaad', 'sS'), N8('DaaaaaaD'), HIP],
      up: [N8('dddddddd'), F('dd', 'dddddd', 'dD'), F('dd', 'ddDddd', 'dD'), F('dd', 'dddddd', 'DD'), F('fd', 'dddDdd', 'Df'), F('fd', 'dddddd', 'Df'),
        F('sS', 'dddddd', 'sS'), F('Ss', 'ddDddd', 'sS'), N8('ddddddDD'), HIP],
      left: [N4('DddD'), N6('ddaaDd'), N6('ddaaaD'), N6('ddaaaD'), N6('ddaaaD'), N6('ddaaaD'), N6('dlgglD'), N6('daaaaD'), N6('daaaDD'), SIDE_HIP],
    },
  },
  apprentice: {
    arm: ['a', 'c', 'A'],
    robe: true,
    maps: {
      down: [N6('acccca'), N8('aAcaacAa'), F('ca', 'aacaaa', 'aA'), F('ca', 'aacaaa', 'aA'), F('ca', 'aacaaa', 'aA'), F('ca', 'aacaaa', 'aA'),
        F('sS', 'fffFff', 'sS'), F('Ss', 'aacaaA', 'sS'), N8('aaacaaAA'), N8('aaacaaAA')],
      up: [N6('aaaaaa'), N8('aAaaaaAa'), F('ca', 'aaaaaa', 'aA'), F('ca', 'aaAaaa', 'aA'), F('ca', 'aaaaaa', 'aA'), F('ca', 'aaAaaa', 'aA'),
        F('sS', 'ffffff', 'sS'), F('Ss', 'aaaaaA', 'sS'), N8('aaaaaaAA'), N8('aaaaaaAA')],
      left: [N4('acca'), N6('caaaaA'), N6('caaaaA'), N6('caaaaA'), N6('caaaaA'), N6('caaaaA'), N6('ffFfff'), N6('caaaaA'), N6('caaaAA'), N6('caaaAA')],
    },
  },
  smith: {
    arm: ['a', 'c', 'A'],
    bareForearms: true,
    maps: {
      down: [N6('acsSca'), N8('aaDddDaa'), F('ca', 'dddddd', 'aA'), F('ca', 'dddddd', 'aA'), F('sa', 'dddddd', 'aS'), F('sS', 'dddddd', 'sS'),
        F('sS', 'ldddDl', 'sS'), F('Ss', 'dddddD', 'sS'), N8('addddDDa'), N6('pdddDP')],
      up: [N6('aaaaaa'), N8('aaDaaDaa'), F('ca', 'aDaaDa', 'aA'), F('ca', 'aDaaDa', 'aA'), F('sa', 'aDaaDa', 'aS'), F('sS', 'aDaaDa', 'sS'),
        F('sS', 'DDDDDD', 'sS'), F('Ss', 'aaaaaA', 'sS'), N8('aaaaaaAA'), HIP],
      left: [N4('acsa'), N6('dddaaa'), N6('dddaaA'), N6('dddaaA'), N6('dddaaA'), N6('dddaaA'), N6('dDdllA'), N6('ddddaA'), N6('ddddAA'), N4('dddP')],
    },
  },
  noble: {
    arm: ['a', 'c', 'A'],
    maps: {
      down: [N6('ffffff'), N8('ccagFacc'), F('cc', 'aagFaa', 'cA'), F('aa', 'aagFaa', 'aA'), F('aa', 'aagFaa', 'aA'), F('aa', 'aagFaa', 'aA'),
        F('sS', 'llGgll', 'sS'), F('Ss', 'aagFaA', 'sS'), N8('aaagFaAA'), HIP],
      up: [N6('ffffff'), N8('ccaaaacc'), F('cc', 'aaaaaa', 'cA'), F('aa', 'aaAaaa', 'aA'), F('aa', 'aaaaaa', 'aA'), F('aa', 'aaAaaa', 'aA'),
        F('sS', 'llllll', 'sS'), F('Ss', 'aaaaaA', 'sS'), N8('aaaaaaAA'), HIP],
      left: [N4('ffff'), N6('gacaaA'), N6('gaaaaA'), N6('gaaaaA'), N6('gaaaaA'), N6('gaaaaA'), N6('Glllll'), N6('gaaaaA'), N6('aaaaAA'), SIDE_HIP],
    },
  },
};

// ------------------------------------------------------------ race layout
interface Layout {
  headY: number;
  torsoY: number;
  legTop: number;
  broad: boolean;
}
const LAYOUT: Record<Race, Layout> = {
  human: { headY: 0, torsoY: 13, legTop: 21, broad: false },
  elf: { headY: 0, torsoY: 13, legTop: 21, broad: false },
  dwarf: { headY: 4, torsoY: 16, legTop: 24, broad: true },
  orc: { headY: 0, torsoY: 13, legTop: 21, broad: true },
};

// ---------------------------------------------------------------- palette
type Pal = Record<string, string>;
function buildPalette(a: Appearance): Pal {
  const skin = SKIN_TONES[a.race][a.skin] ?? SKIN_TONES[a.race][0];
  const hair = HAIR_COLORS[a.hairColor]?.c ?? HAIR_COLORS[0].c;
  const eye = EYE_COLORS[a.eyes]?.c ?? EYE_COLORS[0].c;
  const op = OUTFIT_PALETTES[a.outfit][a.outfitColor] ?? OUTFIT_PALETTES[a.outfit][0];
  const light = hair === '#f5f3ee' || hair === '#efe2bd';
  return {
    o: OL,
    s: skin,
    S: shade(skin, -0.16),
    k: shade(skin, -0.38),
    e: '#1c1822',
    E: eye,
    b: shade(hair, light ? -0.35 : -0.25),
    H: shade(hair, light ? -0.32 : -0.38),
    h: hair,
    i: shade(hair, 0.16),
    j: shade(hair, 0.34),
    x: '#8c2a2a',
    w: '#f2ead2',
    W: '#c8bc98',
    ...op,
  } as unknown as Pal;
}

// ------------------------------------------------------------------- legs
type Part = [number, number, number, number, string];
function outlined(g: G, list: Part[]): void {
  for (const p of list) R(g, p[0] - 1, p[1] - 1, p[2] + 2, p[3] + 2, OL);
  for (const p of list) R(g, p[0], p[1], p[2], p[3], p[4]);
}

function legsFront(g: G, pal: Pal, L: Layout, leg: number): void {
  const o = L.broad ? 1 : 0;
  const top = L.legTop;
  const lb = 30 - (leg < 0 ? 1 : 0),
    rb = 30 - (leg > 0 ? 1 : 0);
  outlined(g, [
    [5 - o, top, 3, lb - top - 2, pal.p],
    [8 + o, top, 3, rb - top - 2, pal.p],
    [4 - o, lb - 2, 4, 3, pal.t],
    [8 + o, rb - 2, 4, 3, pal.t],
  ]);
  R(g, 5 - o, top + 2, 1, lb - top - 4, pal.u);
  R(g, 7 - o, top + 2, 1, lb - top - 4, pal.P);
  R(g, 8 + o, top + 2, 1, rb - top - 4, pal.P);
  R(g, 4 - o, lb - 2, 4, 1, pal.y);
  R(g, 4 - o, lb, 4, 1, pal.T);
  R(g, 8 + o, rb - 2, 4, 1, pal.y);
  R(g, 8 + o, rb, 4, 1, pal.T);
}

function legsSide(g: G, pal: Pal, L: Layout, leg: number): void {
  const top = L.legTop;
  const short = top - 21; // dwarves: shorter shins
  if (leg === 0) {
    outlined(g, [
      [6, top, 4, 28 - top, pal.p],
      [5, 28, 5, 3, pal.t],
    ]);
    R(g, 6, top + 2, 1, Math.max(1, 26 - top), pal.u);
    R(g, 9, top + 2, 1, Math.max(1, 26 - top), pal.P);
    R(g, 5, 28, 5, 1, pal.y);
    R(g, 5, 30, 5, 1, pal.T);
    return;
  }
  const kh = Math.max(1, 3 - short); // thigh rows
  const front: Part[] = [
    [5, top, 3, kh, pal.p],
    [4, top + kh, 3, 28 - top - kh, pal.p],
    [3, 28, 4, 3, pal.t],
  ];
  const back: Part[] = [
    [8, top, 3, kh, pal.p],
    [9, top + kh, 3, 28 - top - kh, pal.p],
    [9, 28, 4, 3, pal.t],
  ];
  const darken = (ps: Part[]): Part[] => ps.map((p) => [p[0], p[1], p[2], p[3], p[4] === pal.p ? pal.P : pal.T] as Part);
  if (leg > 0) {
    outlined(g, darken(back));
    outlined(g, front);
    R(g, 3, 28, 4, 1, pal.y);
  } else {
    outlined(g, darken(front));
    outlined(g, back);
    R(g, 9, 28, 4, 1, pal.y);
  }
}

/** Robe skirt hanging over the legs (front/back or side). */
function robeSkirt(g: G, pal: Pal, L: Layout, side: boolean, leg: number, y0: number): void {
  const y1 = 27; // bottom row (boots show below)
  const o = L.broad ? 1 : 0;
  for (let y = y0; y <= y1; y++) {
    const grow = y >= y1 - 1 ? 1 : 0;
    const sway = side ? (leg > 0 && y > y1 - 2 ? -1 : leg < 0 && y > y1 - 2 ? 1 : 0) : 0;
    const x0 = (side ? 5 : 4 - o) - grow + sway,
      w = (side ? 6 : 8 + 2 * o) + grow * 2;
    R(g, x0 - 1, y, w + 2, 1, OL);
    R(g, x0, y, w, 1, pal.a);
    P(g, x0, y, pal.c);
    P(g, x0 + w - 1, y, pal.A);
  }
  const w = (side ? 6 : 8 + 2 * o) + 2,
    x0 = (side ? 5 : 4 - o) - 1;
  R(g, x0, y1, w, 1, pal.c);
  R(g, x0 - 1, y1 + 1, w + 2, 1, OL);
  if (!side) R(g, 7, y0, 2, y1 - y0, pal.A);
}

function armSide(g: G, pal: Pal, def: OutfitDef, L: Layout, u: number, arm: number): void {
  const x = 7 - arm * 2;
  const y = L.torsoY + 2 + u;
  const [m, li, sh] = def.arm.map((k) => pal[k]);
  if (def.bareForearms) {
    R(g, x, y, 2, 2, m);
    R(g, x, y, 1, 2, li);
    R(g, x, y + 2, 2, 2, pal.s);
    P(g, x + 1, y + 3, pal.S);
  } else {
    R(g, x, y, 2, 4, m);
    R(g, x, y, 1, 4, li);
  }
  R(g, x + 2, y, 1, 4, sh);
  if (x < 5) R(g, x - 1, y, 1, 6, OL);
  R(g, x, y + 4, 2, 2, pal.s);
  P(g, x + 1, y + 5, pal.S);
  R(g, x, y + 6, 2, 1, OL);
}

// ------------------------------------------------------------- hair extras
function ponytail(g: G, pal: Pal, dir: Dir3, hx: number, hy: number): void {
  if (dir === 'up') {
    outlined(g, [[hx + 7, hy + 11, 2, 6, pal.h]]);
    R(g, hx + 8, hy + 11, 1, 6, pal.H);
    R(g, hx + 7, hy + 11, 2, 1, pal.x);
    P(g, hx + 7, hy + 13, pal.i);
  } else if (dir === 'left') {
    outlined(g, [[hx + 13, hy + 7, 2, 6, pal.h]]);
    R(g, hx + 14, hy + 7, 1, 6, pal.H);
    R(g, hx + 13, hy + 7, 2, 1, pal.x);
  }
}
function braids(g: G, pal: Pal, dir: Dir3, hx: number, hy: number, broad: boolean): void {
  const b = broad ? 1 : 0;
  const braid = (x: number, y: number, n: number) => {
    outlined(g, [[x, y, 2, n, pal.h]]);
    for (let i = 0; i < n; i += 2) R(g, x, y + i, 2, 1, pal.H);
    R(g, x, y + n - 2, 2, 1, pal.x);
    P(g, x, y + 1, pal.i);
  };
  if (dir === 'down') {
    braid(hx + 2 - b, hy + 8, broad ? 7 : 9);
    braid(hx + 12 + b, hy + 8, broad ? 7 : 9);
  } else if (dir === 'up') {
    braid(hx + 2 - b, hy + 9, 7);
    braid(hx + 12 + b, hy + 9, 7);
  } else braid(hx + 9, hy + 9, 8);
}

// ------------------------------------------------------------ race extras
function ears(g: G, pal: Pal, race: Race, dir: Dir3, hy: number, broad: boolean, front: boolean): void {
  const b = broad ? 1 : 0;
  const elf = race === 'elf';
  if (dir === 'left') {
    if (!elf || !front) return;
    // pointed ear sweeping back and up, drawn over the hair
    drawMap(g, ['...o', '..os', '.osS', 'osSo', 'oSo.'], pal, 8, hy + 5);
    return;
  }
  if (elf) {
    if (!front) return;
    drawMap(g, ['o..', 'os.', 'oss', 'oSs', '.oo'], pal, 0 - b, hy + 5);
    drawMap(g, ['..o', '.so', 'sSo', 'sSo', 'oo.'], pal, 13 + b, hy + 5);
    return;
  }
  if (front) return;
  if (race === 'orc') {
    drawMap(g, ['oo.', 'oSs', '.os'], pal, 0 - b, hy + 7);
    drawMap(g, ['.oo', 'sSo', 'so.'], pal, 13 + b, hy + 7);
  } else {
    drawMap(g, ['o.', 'oS', 'oS', '.o'], pal, 1 - b, hy + 7);
    drawMap(g, ['.o', 'So', 'So', 'o.'], pal, 13 + b, hy + 7);
  }
}
/** Column of an original 16px-map pixel after widen() (or unchanged). */
const col = (c: number, broad: boolean) => (!broad ? c : c <= 7 ? c - 1 : c + 1);

function raceFace(g: G, pal: Pal, race: Race, dir: Dir3, hy: number, broad: boolean): void {
  if (race === 'orc') {
    if (dir === 'down') {
      // heavy brow above each eye, tusks at the corners of the mouth
      R(g, col(4, broad), hy + 7, 3, 1, pal.k);
      R(g, col(9, broad), hy + 7, 3, 1, pal.k);
      for (const x of [col(6, broad), col(9, broad)]) {
        P(g, x, hy + 10, pal.w);
        P(g, x, hy + 11, pal.W);
      }
    } else if (dir === 'left') {
      R(g, 3, hy + 7, 3, 1, pal.k);
      P(g, 4, hy + 10, pal.w);
      P(g, 4, hy + 11, pal.W);
    }
  } else if (race === 'dwarf') {
    if (dir === 'down') {
      R(g, 7, hy + 9, 2, 1, pal.S);
      R(g, 7, hy + 10, 2, 1, pal.k);
      P(g, 7, hy + 9, pal.s);
    } else if (dir === 'left') {
      R(g, 1, hy + 9, 2, 2, pal.s);
      P(g, 0, hy + 10, OL);
      P(g, 1, hy + 11, OL);
    }
  } else if (race === 'elf' && dir === 'down') {
    // finer, higher cheekbones
    P(g, 4, hy + 10, pal.S);
    P(g, 11, hy + 10, pal.S);
  }
}

// ------------------------------------------------------------------ frame
function drawFrame(a: Appearance, pal: Pal, dir: Dir3, pose: Pose): HTMLCanvasElement {
  const { c, g } = canvas(16, 32);
  const L = LAYOUT[a.race];
  const def = OUTFIT_MAPS[a.outfit];
  const u = pose.bob;
  const W = (m: Map16) => (L.broad ? widen(m) : (m as string[]));
  const hy = L.headY + u;

  // legs + body
  if (dir === 'left') legsSide(g, pal, L, pose.leg);
  else legsFront(g, pal, L, pose.leg);
  drawMap(g, W(def.maps[dir]), pal, 0, L.torsoY + u);
  if (def.robe) robeSkirt(g, pal, L, dir === 'left', pose.leg, L.torsoY + 10 + u);
  if (dir === 'left') {
    // scarf tail streaming behind (wanderer)
    if (a.outfit === 'wanderer') {
      const t = pose.leg === 0 ? 0 : 1;
      R(g, 11, L.torsoY + 1 + u, 2, 2 + t, OL);
      R(g, 11, L.torsoY + 1 + u, 1, 1 + t, pal.F);
      P(g, 12, L.torsoY + 2 + u + t, pal.f);
    }
    armSide(g, pal, def, L, u, pose.arm);
  }

  // head
  ears(g, pal, a.race, dir, hy, L.broad, false);
  drawMap(g, W(HEAD[dir]), pal, 0, hy);
  raceFace(g, pal, a.race, dir, hy, L.broad);
  if (a.beard !== 'none' && dir !== 'up') {
    const m = BEARD[a.beard][dir];
    if (m) drawMap(g, W(m), pal, 0, hy);
  }
  // hair
  const style = a.hair;
  if (style !== 'bald') {
    const base = style === 'ponytail' || style === 'braids' ? HAIR.short : HAIR[style];
    drawMap(g, W(base[dir]), pal, 0, hy);
    if (style === 'ponytail') ponytail(g, pal, dir, L.broad ? 1 : 0, hy);
    if (style === 'braids') braids(g, pal, dir, 0, hy, L.broad);
  } else if (dir !== 'left') {
    // a little shine on a bald head
    P(g, 6, hy + 3, shade(pal.s, 0.3));
    P(g, 7, hy + 3, shade(pal.s, 0.2));
  }
  ears(g, pal, a.race, dir, hy, L.broad, true);
  return c;
}

// ------------------------------------------------------------------ sheet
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

export type Anim = 'idle' | 'walk';
export type Sheet = Record<Facing, Record<Anim, HTMLCanvasElement[]>>;

const sheets = new Map<string, Sheet>();

export function buildSheet(a: Appearance): Sheet {
  const key = appearanceKey(a);
  const cached = sheets.get(key);
  if (cached) return cached;
  const pal = buildPalette(a);
  const make = (dir: Dir3) => ({ idle: IDLE.map((p) => drawFrame(a, pal, dir, p)), walk: WALK.map((p) => drawFrame(a, pal, dir, p)) });
  const left = make('left');
  const sheet: Sheet = { down: make('down'), up: make('up'), left, right: { idle: left.idle.map(flipH), walk: left.walk.map(flipH) } };
  sheets.set(key, sheet);
  // keep the cache small: other players' and preview sheets come and go
  if (sheets.size > 48) sheets.delete(sheets.keys().next().value as string);
  return sheet;
}

export const CharacterArt = {
  frame(a: Appearance, dir: Facing, anim: Anim, i: number): HTMLCanvasElement {
    const set = buildSheet(a)[dir][anim];
    return set[((i % set.length) + set.length) % set.length];
  },
  all(a: Appearance): HTMLCanvasElement[] {
    return Object.values(buildSheet(a)).flatMap((d) => [...d.idle, ...d.walk]);
  },
};

// dev aid: every hand-drawn row must be exactly 16 px wide
if (import.meta.env?.DEV) {
  const all: Map16[] = [...Object.values(HEAD), ...Object.values(HAIR).flatMap((d) => Object.values(d)), ...Object.values(BEARD).flatMap((d) => Object.values(d) as Map16[]), ...Object.values(OUTFIT_MAPS).flatMap((d) => Object.values(d.maps))];
  for (const m of all) for (const r of m) if (r && r.length !== 16) console.warn('[characterArt] bad row', JSON.stringify(r), r.length);
}
