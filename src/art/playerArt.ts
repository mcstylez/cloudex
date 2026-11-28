/*
 * Original player character: "the Wanderer" – short tousled dark hair, a red
 * scarf, a leather vest over a blue tunic, gold belt buckle, dark trousers
 * and travel boots.
 *
 * 16x32 px (one tile wide, two tiles tall). Head and torso are hand-drawn
 * character maps per direction; legs (and the side-view arm) are drawn per
 * frame so the four-frame walk cycle and two-frame idle loop can animate.
 */
import { canvas, R, P, drawMap, flipH, type G } from './pixel';
import type { Facing } from '../core/types';

interface Pose {
  leg: number;
  bob: number;
  arm: number;
}

const OL = '#231611';
const PAL: Record<string, string> = {
  o: OL,
  // hair
  H: '#2c1b14',
  h: '#4a2d1f',
  i: '#6e4631',
  j: '#94603f',
  // skin
  s: '#f0c39e',
  S: '#d39b78',
  k: '#a8644f',
  e: '#1c1822',
  // scarf
  r: '#c8443a',
  R: '#8c2a2a',
  q: '#e8735a',
  // tunic
  b: '#4569a0',
  B: '#2e4a74',
  n: '#6890c8',
  // vest
  v: '#7d4c2c',
  V: '#5a3420',
  x: '#a06a42',
  // belt
  l: '#3a2418',
  g: '#ecc462',
  G: '#b08a3a',
  // trousers (hip row)
  p: '#4a4038',
  P: '#332c26',
};
const LEG = { p: '#4a4038', P: '#332c26', u: '#62564b', t: '#6e4227', T: '#47291a', y: '#94603a' };

// ------------------------------------------------------------------ maps
// prettier-ignore
const HEAD_DOWN = [
  '................',
  '......oooo......',
  '....oohhiioo....',
  '...ohhhijjhho...',
  '..ohhhhhiihhho..',
  '..ohHhhhhhhhHo..',
  '..oHhHshhsHhHo..',
  '..oHssssssssHo..',
  '..oHsessssesHo..',
  '..oHsessssesHo..',
  '..oSssssssssSo..',
  '...oSssskssSo...',
  '....ooSSSSoo....',
];
// prettier-ignore
const HEAD_UP = [
  '................',
  '......oooo......',
  '....oohhiioo....',
  '...ohhhijjhho...',
  '..ohhhhhiihhho..',
  '..ohHhhhhhhhHo..',
  '..oHhhiihhhhHo..',
  '..oHhihhhhhhHo..',
  '..oHhhhhhhhhHo..',
  '..oHHhhhhhhHHo..',
  '..oHHHhhhhHHHo..',
  '...oHHHHHHHHo...',
  '....oSSSSSSo....',
];
// prettier-ignore
const HEAD_LEFT = [
  '................',
  '......oooo......',
  '....oohhiioo....',
  '...ohhhijjhho...',
  '..ohhhhhiihhho..',
  '..ohhhhhhhhhHo..',
  '..oshHhhhhhhHo..',
  '..ossssHhhhhHo..',
  '..osessSShhhHo..',
  '..osessSkhhhHo..',
  '.osssssShhHo....',
  '..oksssSShHo....',
  '...ooSSSoHo.....',
];
// prettier-ignore
const TORSO_DOWN = [
  '....orrqqrro....',
  '...obRrrrrRbo...',
  '..onbvbrRbvbBo..',
  '..onbvbrRbvbBo..',
  '..onbvbbBbvbBo..',
  '..onbvbbBbvbBo..',
  '..osSllGgllsSo..',
  '..oSsvVvVvVsSo..',
  '...ovbbbbbBVo...',
  '....opppPPPo....',
];
// prettier-ignore
const TORSO_UP = [
  '....orrrrrro....',
  '...obRrrrrRbo...',
  '..onbvvrRvvbBo..',
  '..onbvvrRvvbBo..',
  '..onbvvvVvvbBo..',
  '..onbvvvVvvbBo..',
  '..osSllllllsSo..',
  '..oSsbbbbbbsSo..',
  '...obbbbbbBBo...',
  '....opppPPPo....',
];
// prettier-ignore
const TORSO_LEFT = [
  '.....orrqro.....',
  '....orRrrRbo....',
  '....obvbbvBo....',
  '....obvbbvBo....',
  '....obvbbvBo....',
  '....obvbbvBo....',
  '....olGglllo....',
  '....ovbbbbVo....',
  '....ovbbbBVo....',
  '.....opppPo.....',
];

const TORSO_Y = 13;

// ------------------------------------------------------------------ legs
type Part = [number, number, number, number, string];
function outlined(g: G, list: Part[]): void {
  for (const p of list) R(g, p[0] - 1, p[1] - 1, p[2] + 2, p[3] + 2, OL);
  for (const p of list) R(g, p[0], p[1], p[2], p[3], p[4]);
}

/** Front/back legs: both vertical; the stepping foot lifts by 1px. */
function legsFront(g: G, leg: number): void {
  const lb = 30 - (leg < 0 ? 1 : 0),
    rb = 30 - (leg > 0 ? 1 : 0);
  outlined(g, [
    [5, 21, 3, lb - 23, LEG.p],
    [8, 21, 3, rb - 23, LEG.p],
    [4, lb - 2, 4, 3, LEG.t],
    [8, rb - 2, 4, 3, LEG.t],
  ]);
  // trouser shading: light outer edge, dark inner seam
  R(g, 5, 23, 1, lb - 25, LEG.u);
  R(g, 7, 23, 1, lb - 25, LEG.P);
  R(g, 8, 23, 1, rb - 25, LEG.P);
  // boots: cuff highlight and dark sole
  R(g, 4, lb - 2, 4, 1, LEG.y);
  R(g, 4, lb, 4, 1, LEG.T);
  R(g, 8, rb - 2, 4, 1, LEG.y);
  R(g, 8, rb, 4, 1, LEG.T);
}

/** Side legs: neutral stance or a stride (front leg forward, back leg behind). */
function legsSide(g: G, leg: number): void {
  if (leg === 0) {
    outlined(g, [
      [6, 21, 4, 7, LEG.p],
      [5, 28, 5, 3, LEG.t],
    ]);
    R(g, 6, 23, 1, 5, LEG.u);
    R(g, 9, 23, 1, 5, LEG.P);
    R(g, 5, 28, 5, 1, LEG.y);
    R(g, 5, 30, 5, 1, LEG.T);
    return;
  }
  const front: Part[] = [
    [5, 21, 3, 3, LEG.p],
    [4, 24, 3, 4, LEG.p],
    [3, 28, 4, 3, LEG.t],
  ];
  const back: Part[] = [
    [8, 21, 3, 3, LEG.p],
    [9, 24, 3, 4, LEG.p],
    [9, 28, 4, 3, LEG.t],
  ];
  const darken = (ps: Part[]): Part[] => ps.map((p) => [p[0], p[1], p[2], p[3], p[4] === LEG.p ? LEG.P : LEG.T] as Part);
  // the far leg is drawn first and darker
  if (leg > 0) {
    outlined(g, darken(back));
    outlined(g, front);
    R(g, 3, 28, 4, 1, LEG.y);
    R(g, 4, 24, 1, 4, LEG.u);
  } else {
    outlined(g, darken(front));
    outlined(g, back);
    R(g, 9, 28, 4, 1, LEG.y);
    R(g, 9, 24, 1, 4, LEG.u);
  }
}

/** Near arm in side view, swinging forward/back with the stride. */
function armSide(g: G, u: number, arm: number): void {
  const x = 7 - arm * 2;
  const y = TORSO_Y + 2 + u;
  // sleeve: lit front edge, shaded back edge – no heavy outline over the torso
  R(g, x, y, 2, 4, PAL.b);
  R(g, x, y, 1, 4, PAL.n);
  R(g, x + 2, y, 1, 4, PAL.B);
  if (x < 5) R(g, x - 1, y, 1, 6, OL); // only outline where it leaves the body
  R(g, x, y + 4, 2, 2, PAL.s);
  P(g, x + 1, y + 5, PAL.S);
  R(g, x, y + 6, 2, 1, OL);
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
  const u = pose.bob;
  if (dir === 'down' || dir === 'up') {
    legsFront(g, pose.leg);
    drawMap(g, dir === 'up' ? TORSO_UP : TORSO_DOWN, PAL, 0, TORSO_Y + u);
    drawMap(g, dir === 'up' ? HEAD_UP : HEAD_DOWN, PAL, 0, u);
  } else {
    legsSide(g, pose.leg);
    drawMap(g, TORSO_LEFT, PAL, 0, TORSO_Y + u);
    // scarf tail streaming behind
    const t = pose.leg === 0 ? 0 : 1;
    R(g, 11, TORSO_Y + 1 + u, 2, 2 + t, OL);
    R(g, 11, TORSO_Y + 1 + u, 1, 1 + t, PAL.R);
    P(g, 12, TORSO_Y + 2 + u + t, PAL.r);
    armSide(g, u, pose.arm);
    drawMap(g, HEAD_LEFT, PAL, 0, u);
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
