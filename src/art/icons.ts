/*
 * Pixel-art UI icons generated at runtime. Each icon is returned as a data URL
 * so it can be used by <img> tags and CSS; the HUD scales them with
 * `image-rendering: pixelated`.
 */
import { canvas, R, P, outlineCanvas, drawMap } from './pixel';

const OL = '#1c110b';

function sample(size: number, fn: (x: number, y: number) => string | null) {
  const { c, g } = canvas(size, size);
  for (let y = 0; y < size; y++)
    for (let x = 0; x < size; x++) {
      const col = fn(x + 0.5, y + 0.5);
      if (col) P(g, x, y, col);
    }
  return c;
}

function hammer() {
  const S = 22;
  const s2 = Math.SQRT1_2;
  const base = sample(S, (x: number, y: number) => {
    // rotated frame: u along handle (towards upper-right), v along head
    const cx = x - 11,
      cy = y - 11;
    const u = (cx - cy) * s2,
      v = (cx + cy) * s2;
    // head
    const hu = u - 4.6;
    if (Math.abs(hu) < 2.6 && v > -6.2 && v < 5.2) {
      if (v < -4.6) return Math.abs(hu) < 1.6 ? '#7d8494' : null; // tapered face
      const t = hu / 2.6;
      if (v > 3.8) return '#596070'; // striking face (dark)
      return t < -0.35 ? '#e6eaf2' : t < 0.3 ? '#a8afbd' : '#6e7585';
    }
    // gold collar where the head meets the handle
    if (Math.abs(v) < 1.6 && u > 1.0 && u < 2.2) return '#e3b84f';
    // handle
    if (Math.abs(v) < 1.25 && u > -9.6 && u <= 2.2) {
      if (u < -7.6) return '#4a2c18'; // grip end
      if (u < -3.5 && Math.abs(Math.round(u * 1.4)) % 2 === 0) return '#6b3f22'; // wrapped grip
      return v < -0.2 ? '#c88a52' : '#8a5530';
    }
    return null;
  });
  return outlineCanvas(base, OL);
}

function gear() {
  const S = 18;
  const base = sample(S, (x: number, y: number) => {
    const cx = x - 9,
      cy = y - 9;
    const r = Math.hypot(cx, cy);
    const a = Math.atan2(cy, cx);
    const tooth = Math.cos(a * 8) > 0.3;
    const outer = tooth ? 7.6 : 5.9;
    if (r < 2.4) return null;
    if (r < outer) {
      const lit = cx + cy < -1;
      if (r < 3.4) return '#8a6427';
      return lit ? '#f0d07a' : r > 5 ? '#b8862f' : '#d8a848';
    }
    return null;
  });
  return outlineCanvas(base, OL);
}

function menu() {
  const { c, g } = canvas(16, 16);
  for (const y of [3, 7, 11]) {
    R(g, 2, y, 12, 3, OL);
    R(g, 3, y + 1, 10, 1, '#f0d07a');
    P(g, 3, y + 1, '#fff2c0');
  }
  return c;
}

function close() {
  const { c, g } = canvas(12, 12);
  for (let i = 0; i < 8; i++) {
    R(g, 1 + i, 1 + i, 3, 3, OL);
    R(g, 8 - i, 1 + i, 3, 3, OL);
  }
  for (let i = 0; i < 8; i++) {
    P(g, 2 + i, 2 + i, '#f0d07a');
    P(g, 9 - i, 2 + i, '#f0d07a');
  }
  return c;
}

function arc(cw: boolean) {
  const S = 16;
  const base = sample(S, (x: number, y: number) => {
    const cx = x - 8,
      cy = y - 8;
    const r = Math.hypot(cx, cy);
    let a = Math.atan2(cy, cx);
    if (!cw) a = Math.atan2(cy, -cx);
    if (r > 3.6 && r < 6.2 && !(a > -1.9 && a < -0.5)) return r < 4.8 ? '#f0d07a' : '#c89a45';
    // arrow head
    const ax = cw ? cx - 3.2 : -cx - 3.2,
      ay = cy + 6.0;
    if (ay > -1 && ay < 3.2 && Math.abs(ax) < 3.2 - ay * 0.95 + 0.5) return '#f0d07a';
    return null;
  });
  return outlineCanvas(base, OL);
}

function trash() {
  const { c, g } = canvas(16, 16);
  const map = [
    '................',
    '......oooo......',
    '..oooooooooooo..',
    '..ollllllllllo..',
    '..oooooooooooo..',
    '...ommmmmmmmo...',
    '...omdmmdmmdo...',
    '...omdmmdmmdo...',
    '...omdmmdmmdo...',
    '...omdmmdmmdo...',
    '...omdmmdmmdo...',
    '...omdmmdmmdo...',
    '...ommmmmmmmo...',
    '....oooooooo....',
  ];
  drawMap(g, map, { o: OL, l: '#e6eaf2', m: '#a8afbd', d: '#6e7585' }, 0, 1);
  return c;
}

function bulb(on: boolean) {
  const { c, g } = canvas(16, 16);
  const map = [
    '.....oooooo.....',
    '....oyyyyyyo....',
    '...oywwyyyyyo...',
    '...oywyyyyyyo...',
    '...oyyyyyyyyo...',
    '...oyyyyyyyYo...',
    '....oyyyyyYo....',
    '.....oyyyYo.....',
    '.....ogggGo.....',
    '.....oGGGGo.....',
    '.....ogggGo.....',
    '......oooo......',
  ];
  const pal = on
    ? { o: OL, y: '#ffd860', Y: '#e0a030', w: '#fff8d8', g: '#c8ccd8', G: '#8a8e9a' }
    : { o: OL, y: '#7a7468', Y: '#5a554c', w: '#a8a294', g: '#8a8e9a', G: '#5a5e6a' };
  drawMap(g, map, pal, 0, 2);
  return c;
}

function moveArrows() {
  const { c, g } = canvas(16, 16);
  const map = [
    '.......oo.......',
    '......oyyo......',
    '.....oyyyyo.....',
    '....ooooyoooo...',
    '...o...oyo...o..',
    '..oo...oyo...oo.',
    '.oyooooyyyooooyo',
    'oyyyyyyyyyyyyyyo',
    '.oyooooyyyooooyo',
    '..oo...oyo...oo.',
    '...o...oyo...o..',
    '....ooooyoooo...',
    '.....oyyyyo.....',
    '......oyyo......',
    '.......oo.......',
  ];
  drawMap(g, map, { o: OL, y: '#f0d07a' }, 0, 0);
  return c;
}


/** A small pyramid of three gold bars. */
function goldBar(): HTMLCanvasElement {
  const { c, g } = canvas(16, 16);
  const O = '#3a240c';
  const ingot = (x: number, y: number) => {
    R(g, x + 1, y, 6, 1, O);
    R(g, x, y + 1, 8, 4, O);
    R(g, x + 1, y + 5, 6, 1, O);
    R(g, x + 1, y + 1, 6, 1, '#fff1a8');
    R(g, x + 1, y + 2, 6, 1, '#f4cb4c');
    R(g, x + 1, y + 3, 6, 1, '#d99f2e');
    R(g, x + 1, y + 4, 6, 1, '#a8701e');
    P(g, x + 6, y + 2, '#d99f2e');
    P(g, x + 2, y + 1, '#ffffff');
  };
  ingot(0, 9);
  ingot(8, 9);
  ingot(4, 4);
  // sparkle
  P(g, 13, 2, '#fff6d0');
  P(g, 12, 3, '#fff6d0');
  P(g, 14, 3, '#fff6d0');
  P(g, 13, 4, '#fff6d0');
  P(g, 13, 3, '#ffffff');
  return c;
}

export type IconName = 'goldBar' | 'hammer' | 'gear' | 'menu' | 'close' | 'rotate' | 'reset' | 'trash' | 'bulbOn' | 'bulbOff' | 'move';
const MAKERS: Record<IconName, () => HTMLCanvasElement> = {
  goldBar,
  hammer,
  gear,
  menu,
  close,
  rotate: () => arc(true),
  reset: () => arc(false),
  trash,
  bulbOn: () => bulb(true),
  bulbOff: () => bulb(false),
  move: moveArrows,
};
const cache = new Map<string, string>();
/** Data URL of a pixel-art icon (used by <img> tags in the HUD). */
function url(name: string): string {
  let u = cache.get(name);
  if (u) return u;
  const make = MAKERS[name as IconName];
  if (!make) throw new Error('Unknown icon ' + name);
  u = make().toDataURL();
  cache.set(name, u);
  return u;
}

export const Icons = { url };
