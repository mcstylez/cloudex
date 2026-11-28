/*
 * Procedural pixel-art furniture (part 2): lighting, fireplace, rugs, plants,
 * wall decorations and small decorative objects.
 */
import { canvas, rng, mix, shade, R, P, ellipseBox, ellipseOutlined, outlineCanvas, type G } from './pixel';
import type { View, ArtState, ArtOpts, Pal } from './types';
import { WOOD, FAB, GOLD, IRON, OL, woodTop, woodFace } from './furnitureArt';


// ---------------------------------------------------------------- flames
function flame(g: G, cx: number, by: number, size: number, frame: number, on: boolean) {
  if (!on) {
    // smoking wick
    P(g, cx, by - 1, '#3a2a22');
    return;
  }
  const f = frame % 4;
  const sway = [0, 1, 0, -1][f];
  const h = size + [0, 1, 1, 0][f];
  for (let j = 0; j < h; j++) {
    const t = j / h;
    const w = t < 0.35 ? 1 : t < 0.75 ? (size > 2 ? 1 : 0) : 0;
    const col = t < 0.3 ? '#fff4c2' : t < 0.65 ? '#ffc44a' : '#f07a24';
    const x = cx + (t > 0.5 ? sway : 0);
    R(g, x - w, by - 1 - j, w * 2 + 1, 1, col);
  }
  P(g, cx + sway, by - h - 1, '#d85a1c');
}
function candleStick(g: G, cx: number, by: number, h: number, color: string, frame: number, on: boolean) {
  R(g, cx - 1, by - h, 3, h, OL);
  R(g, cx, by - h, 1, h - 1, color);
  P(g, cx, by - h, shade(color, 0.3));
  flame(g, cx, by - h, 3, frame, on);
}

// --------------------------------------------------------------- lamps
function lampShade(g: G, x: number, y: number, topW: number, botW: number, h: number, on: boolean, fab: Pal) {
  const cx = x + botW / 2;
  for (let j = 0; j < h; j++) {
    const w = Math.round(topW + ((botW - topW) * j) / (h - 1));
    const lx = Math.round(cx - w / 2);
    R(g, lx - 1, y + j, w + 2, 1, OL);
  }
  R(g, Math.round(cx - topW / 2), y - 1, topW, 1, OL);
  R(g, Math.round(cx - botW / 2) - 1, y + h, botW + 2, 1, OL);
  for (let j = 0; j < h; j++) {
    const w = Math.round(topW + ((botW - topW) * j) / (h - 1));
    const lx = Math.round(cx - w / 2);
    const t = j / (h - 1);
    const base = on ? mix('#ffeeb8', '#ffd479', t) : mix(fab.l, fab.m, t);
    R(g, lx, y + j, w, 1, base);
    P(g, lx, y + j, on ? '#ffe39a' : fab.h);
    P(g, lx + w - 1, y + j, on ? '#f2b85a' : fab.d);
  }
  // trim
  const bw = botW;
  const bx = Math.round(cx - bw / 2);
  R(g, bx, y + h - 1, bw, 1, on ? '#e8a840' : GOLD.d);
  for (let i = bx + 1; i < bx + bw; i += 2) P(g, i, y + h, on ? '#f4c060' : GOLD.m);
}

function floorLamp(g: G, v: View, W: number, H: number, st: ArtState) {
  const on = st.on;
  // base
  ellipseOutlined(g, 3, H - 5, 10, 5, '#5a4030', OL);
  R(g, 5, H - 4, 4, 1, '#8a6a48');
  // pole
  R(g, 7, 11, 3, H - 15, OL);
  R(g, 8, 11, 1, H - 16, GOLD.m);
  R(g, 7, H - 12, 3, 2, OL);
  P(g, 8, H - 11, GOLD.h);
  // shade
  lampShade(g, 2, 2, 7, 12, 9, on, FAB.cream);
  P(g, 8, 0, GOLD.m);
  P(g, 8, 1, OL);
  if (on) {
    R(g, 6, 11, 5, 1, '#fff7da');
  }
}

function tableLamp(g: G, v: View, W: number, H: number, st: ArtState) {
  const on = st.on;
  const by = H - 4;
  // ceramic base
  ellipseOutlined(g, 5, by - 8, 6, 8, '#3f6a9a', OL);
  P(g, 6, by - 6, '#8fb6dc');
  P(g, 6, by - 5, '#6a96c8');
  R(g, 5, by - 1, 6, 1, OL);
  R(g, 6, by - 2, 4, 1, '#2d4c72');
  R(g, 7, by - 10, 2, 3, OL);
  // shade
  lampShade(g, 3, by - 17, 6, 10, 7, on, FAB.cream);
  if (on) R(g, 5, by - 10, 6, 1, '#fff7da');
}

function candelabra(g: G, v: View, W: number, H: number, st: ArtState) {
  const by = H - 4,
    fr = st.frame || 0;
  // base and stem
  ellipseOutlined(g, 4, by - 3, 8, 4, GOLD.m, OL);
  R(g, 7, by - 9, 2, 7, OL);
  P(g, 7, by - 8, GOLD.h);
  // arms
  R(g, 2, by - 10, 12, 2, OL);
  R(g, 3, by - 10, 10, 1, GOLD.m);
  R(g, 2, by - 12, 3, 2, OL);
  R(g, 11, by - 12, 3, 2, OL);
  R(g, 6, by - 13, 4, 3, OL);
  P(g, 3, by - 12, GOLD.h);
  P(g, 12, by - 12, GOLD.h);
  candleStick(g, 3, by - 12, 4, '#f3ead6', fr, st.on);
  candleStick(g, 12, by - 12, 4, '#f3ead6', fr + 1, st.on);
  candleStick(g, 8, by - 13, 5, '#f3ead6', fr + 2, st.on);
}

function candle(g: G, v: View, W: number, H: number, st: ArtState) {
  const by = H - 4;
  ellipseOutlined(g, 4, by - 3, 8, 4, '#8a8c96', OL);
  P(g, 6, by - 2, '#c9ccd6');
  R(g, 11, by - 3, 2, 1, OL);
  R(g, 12, by - 4, 1, 2, OL);
  R(g, 6, by - 10, 4, 8, OL);
  R(g, 7, by - 9, 2, 7, '#efe2c4');
  P(g, 7, by - 9, '#fff6e0');
  P(g, 8, by - 6, '#d8c8a4');
  flame(g, 7, by - 9, 4, st.frame || 0, st.on);
}

function crystalBall(g: G, v: View, W: number, H: number, st: ArtState) {
  const by = H - 4,
    on = st.on;
  // stand
  R(g, 4, by - 3, 8, 3, OL);
  R(g, 5, by - 3, 6, 2, GOLD.m);
  R(g, 5, by - 3, 6, 1, GOLD.h);
  R(g, 3, by - 1, 10, 1, OL);
  // orb
  ellipseOutlined(g, 3, by - 13, 10, 11, on ? '#8a5ad8' : '#4a3a72', OL);
  ellipseBox(g, 5, by - 11, 6, 6, on ? '#b48af0' : '#5e4c8c');
  ellipseBox(g, 6, by - 10, 3, 3, on ? '#f0e0ff' : '#7a6aa8');
  P(g, 5, by - 11, '#ffffff');
  if (on) {
    const f = (st.frame || 0) % 4;
    P(g, 8 + [0, 1, 0, -1][f], by - 6, '#e8d0ff');
    P(g, 6 + [1, 0, -1, 0][f], by - 8, '#d4b8ff');
  }
}

function wallSconce(g: G, v: View, W: number, H: number, st: ArtState) {
  // ornate backplate
  R(g, 3, 4, 10, 11, OL);
  R(g, 4, 3, 8, 13, OL);
  R(g, 4, 5, 8, 9, GOLD.d);
  R(g, 5, 4, 6, 11, GOLD.d);
  R(g, 5, 4, 6, 1, GOLD.h);
  R(g, 4, 5, 1, 9, GOLD.m);
  P(g, 5, 13, GOLD.h);
  P(g, 10, 13, GOLD.m);
  // arm + cup
  R(g, 7, 12, 2, 3, OL);
  R(g, 4, 14, 8, 3, OL);
  R(g, 5, 14, 6, 1, GOLD.m);
  P(g, 5, 14, GOLD.h);
  // candle
  R(g, 6, 7, 4, 7, OL);
  R(g, 7, 8, 2, 6, '#efe2c4');
  P(g, 7, 8, '#fff6e0');
  flame(g, 7, 8, 4, st.frame || 0, st.on);
}

// ------------------------------------------------------------ fireplace
function fireplace(g: G, v: View, W: number, H: number, st: ArtState) {
  const on = st.on,
    fr = st.frame || 0;
  const r = rng(77);
  const stone = (x: number, y: number, w: number, h: number) => {
    const base = mix('#8e8070', '#a29482', r());
    R(g, x, y, w, h, base);
    R(g, x, y, w, 1, shade(base, 0.18));
    R(g, x, y + h - 1, w, 1, shade(base, -0.22));
    R(g, x + w - 1, y, 1, h, shade(base, -0.14));
    for (let k = 0; k < (w * h) / 10; k++) P(g, x + 1 + Math.floor(r() * (w - 2)), y + 1 + Math.floor(r() * (h - 2)), shade(base, -0.08));
  };
  const stoneWall = (x0: number, y0: number, w0: number, h0: number) => {
    R(g, x0, y0, w0, h0, '#4a3f38');
    let row = 0;
    for (let y = y0; y < y0 + h0; y += 6, row++) {
      for (let x = x0 - (row % 2 ? 5 : 0); x < x0 + w0; x += 10) {
        const sx = Math.max(x, x0),
          ex = Math.min(x + 10, x0 + w0);
        const sh = Math.min(6, y0 + h0 - y);
        if (ex - sx > 1 && sh > 1) stone(sx, y, ex - sx - 1, sh - 1);
      }
    }
  };
  // chimney breast: rises from the mantel all the way to the wooden wall cap
  const o = H - 46; // extra height above the classic 46px fireplace
  R(g, 5, 0, W - 10, 12 + o, OL);
  stoneWall(6, 0, W - 12, 12 + o);
  // flue collar where the stack meets the ceiling beam
  R(g, 4, 0, W - 8, 3, OL);
  R(g, 5, 0, W - 10, 1, '#6e5544');
  R(g, 5, 1, W - 10, 1, '#93775f');
  for (let i = 0; i < 4; i++) R(g, 6, 3 + i, W - 12, 1, `rgba(20,10,5,${0.32 - i * 0.07})`);
  R(g, 6, 3, 1, 9 + o - 3, 'rgba(20,10,5,0.18)');
  R(g, W - 7, 3, 1, 9 + o - 3, 'rgba(20,10,5,0.28)');
  // mantel shelf
  R(g, 0, 10 + o, W, 6, OL);
  woodTop(g, 1, 11 + o, W - 2, 2, WOOD.walnut, 5);
  woodFace(g, 1, 13 + o, W - 2, 2, WOOD.walnut, 6);
  R(g, 3, 16 + o, W - 6, 1, OL);
  // surround
  R(g, 2, 16 + o, W - 4, H - 19 - o, OL);
  stoneWall(3, 16 + o, W - 6, H - 19 - o);
  // firebox arch
  const fx = 12,
    fw = W - 24,
    fy = 21 + o,
    fh = H - 24 - o;
  R(g, fx - 1, fy + 2, fw + 2, fh - 1, OL);
  R(g, fx + 1, fy, fw - 2, 2, OL);
  R(g, fx, fy + 1, fw, fh, '#140a06');
  R(g, fx + 2, fy + 1, fw - 4, 1, '#140a06');
  // back bricks of the firebox
  for (let y = fy + 3; y < fy + fh - 2; y += 3)
    for (let x = fx + 1 + ((y / 3) % 2 ? 2 : 0); x < fx + fw - 2; x += 5) R(g, x, y, 4, 2, on ? '#4a1e10' : '#2a1610');
  // keystone
  R(g, (W >> 1) - 2, fy - 2, 4, 4, OL);
  R(g, (W >> 1) - 1, fy - 1, 2, 2, '#b8a890');
  // logs
  const ly = H - 7;
  R(g, fx + 3, ly, fw - 6, 3, OL);
  R(g, fx + 4, ly + 1, fw - 8, 1, '#6a4024');
  R(g, fx + 7, ly - 2, fw - 14, 3, OL);
  R(g, fx + 8, ly - 1, fw - 16, 1, '#7a4a2a');
  P(g, fx + 4, ly + 1, '#c08a50');
  P(g, fx + fw - 5, ly + 1, '#c08a50');
  // embers
  for (let x = fx + 3; x < fx + fw - 3; x += 2) P(g, x, ly + 3, on ? (x + fr) % 3 ? '#ff8a2a' : '#ffd05a' : '#5a2a18');
  if (on) {
    // animated flames
    const cols = ['#fff2b0', '#ffd25a', '#ff9a30', '#e2551c'];
    for (let i = 0; i < 7; i++) {
      const cx = fx + 4 + Math.round((i * (fw - 8)) / 6);
      const hgt = 6 + ((i * 7 + fr * 3) % 5) + (i === 3 ? 3 : 0);
      const sway = ((fr + i) % 4) - 1.5 > 0 ? 1 : 0;
      for (let j = 0; j < hgt; j++) {
        const t = j / hgt;
        const w = t < 0.5 ? 1 : 0;
        const col = cols[Math.min(3, Math.floor(t * 4 + (i % 2) * 0.5))];
        R(g, cx - w + (t > 0.4 ? sway : 0), ly - 1 - j, w * 2 + 1, 1, col);
      }
    }
    for (let i = 0; i < 3; i++) P(g, fx + 6 + ((fr * 5 + i * 9) % (fw - 10)), fy + 3 + ((fr + i * 3) % 5), '#ffd05a');
  }
  // hearth slab
  R(g, 0, H - 4, W, 4, OL);
  R(g, 1, H - 4, W - 2, 3, '#9a8c7a');
  R(g, 1, H - 4, W - 2, 1, '#bfb19c');
  for (let x = 12; x < W; x += 12) R(g, x, H - 3, 1, 2, '#6a5e50');
  // brass fire tools
  R(g, W - 6, 18 + o, 1, H - 22 - o, OL);
  P(g, W - 6, 17 + o, GOLD.h);
  R(g, W - 7, H - 7, 3, 2, IRON.m);
}

// ------------------------------------------------------------------ rugs
function fringe(g: G, W: number, H: number, color: string, horizontal: boolean) {
  if (horizontal) {
    for (let y = 1; y < H - 1; y += 2) {
      P(g, 0, y, color);
      P(g, W - 1, y, color);
    }
  } else {
    for (let x = 1; x < W - 1; x += 2) {
      P(g, x, 0, color);
      P(g, x, H - 1, color);
    }
  }
}
function rugRect(g: G, v: View, W: number, H: number, st: ArtState, o: ArtOpts) {
  const horiz = W >= H;
  const ix = horiz ? 1 : 0,
    iy = horiz ? 0 : 1;
  const x0 = ix,
    y0 = iy,
    w0 = W - ix * 2,
    h0 = H - iy * 2;
  fringe(g, W, H, o.fringe, horiz);
  R(g, x0, y0, w0, h0, shade(o.border, -0.35));
  R(g, x0 + 1, y0 + 1, w0 - 2, h0 - 2, o.border);
  R(g, x0 + 3, y0 + 3, w0 - 6, h0 - 6, o.trim);
  R(g, x0 + 4, y0 + 4, w0 - 8, h0 - 8, o.field);
  // border dots
  for (let x = x0 + 3; x < x0 + w0 - 3; x += 3) {
    P(g, x, y0 + 2, o.trim);
    P(g, x, y0 + h0 - 3, o.trim);
  }
  for (let y = y0 + 3; y < y0 + h0 - 3; y += 3) {
    P(g, x0 + 2, y, o.trim);
    P(g, x0 + w0 - 3, y, o.trim);
  }
  // field pattern
  const fx = x0 + 4,
    fy = y0 + 4,
    fw = w0 - 8,
    fh = h0 - 8;
  if (o.pattern === 'medallion') {
    const cx = fx + fw / 2 - 0.5,
      cy = fy + fh / 2 - 0.5;
    for (let y = fy; y < fy + fh; y++)
      for (let x = fx; x < fx + fw; x++) {
        const dx = Math.abs(x - cx) / (fw / 2),
          dy = Math.abs(y - cy) / (fh / 2);
        const dm = dx + dy;
        if (dm < 0.22) P(g, x, y, o.trim);
        else if (dm < 0.3) P(g, x, y, o.accent);
        else if (dm < 0.55 && (x + y) % 2 === 0) P(g, x, y, shade(o.field, 0.12));
        else if (dm > 0.55 && dm < 0.62) P(g, x, y, o.accent);
        else if ((x + y) % 4 === 0 && (x - y) % 4 === 0) P(g, x, y, shade(o.field, -0.18));
      }
    // corner motifs
    for (const [cx2, cy2] of [
      [fx + 2, fy + 2],
      [fx + fw - 3, fy + 2],
      [fx + 2, fy + fh - 3],
      [fx + fw - 3, fy + fh - 3],
    ]) {
      P(g, cx2, cy2, o.trim);
      P(g, cx2 - 1, cy2, o.accent);
      P(g, cx2 + 1, cy2, o.accent);
      P(g, cx2, cy2 - 1, o.accent);
      P(g, cx2, cy2 + 1, o.accent);
    }
  } else if (o.pattern === 'diamonds') {
    for (let y = fy; y < fy + fh; y++)
      for (let x = fx; x < fx + fw; x++) {
        const u = horiz ? x - fx : y - fy,
          w2 = horiz ? y - fy - fh / 2 + 0.5 : x - fx - fw / 2 + 0.5;
        const m = Math.abs((u % 10) - 4.5) + Math.abs(w2);
        if (m < 1.6) P(g, x, y, o.trim);
        else if (m < 3) P(g, x, y, o.accent);
      }
  } else if (o.pattern === 'stripes') {
    for (let y = fy; y < fy + fh; y++)
      for (let x = fx; x < fx + fw; x++) {
        const u = horiz ? x - fx : y - fy;
        const m = u % 8;
        if (m === 0) P(g, x, y, o.accent);
        else if (m === 1) P(g, x, y, o.trim);
        else if (m === 4 && (x + y) % 2 === 0) P(g, x, y, shade(o.field, 0.15));
      }
  }
}
function rugRound(g: G, v: View, W: number, H: number, st: ArtState, o: ArtOpts) {
  const rings = [shade(o.border, -0.35), o.border, o.trim, o.field, o.accent, o.field, o.trim];
  for (let i = 0; i < rings.length; i++) {
    const k = [0, 1, 3, 4, 8, 9, 12][i];
    if (W - k * 2 > 2) ellipseBox(g, k, k, W - k * 2, H - k * 2, rings[i]);
  }
  // radial dots in the band
  for (let a = 0; a < 16; a++) {
    const ang = (a / 16) * Math.PI * 2;
    P(g, Math.round(W / 2 - 0.5 + Math.cos(ang) * (W / 2 - 6)), Math.round(H / 2 - 0.5 + Math.sin(ang) * (H / 2 - 6)), o.trim);
  }
  ellipseBox(g, W / 2 - 2, H / 2 - 2, 4, 4, o.trim);
}
function rugFur(g: G, v: View, W: number, H: number, st: ArtState) {
  const r = rng(91);
  const tmp = canvas(W, H);
  const tg = tmp.g;
  ellipseBox(tg, 1, 1, W - 2, H - 2, '#e6dccb');
  // irregular tufted edge
  for (let i = 0; i < 40; i++) {
    const ang = r() * Math.PI * 2;
    const x = Math.round(W / 2 + Math.cos(ang) * (W / 2 - 1.5)),
      y = Math.round(H / 2 + Math.sin(ang) * (H / 2 - 1.5));
    P(tg, x, y, '#efe6d6');
  }
  const out = outlineCanvas(tmp.c, '#9a8a72');
  g.drawImage(out, 0, 0);
  for (let i = 0; i < (W * H) / 6; i++) {
    const x = 2 + Math.floor(r() * (W - 4)),
      y = 2 + Math.floor(r() * (H - 4));
    const t = Math.pow((x - W / 2) / (W / 2), 2) + Math.pow((y - H / 2) / (H / 2), 2);
    if (t < 0.7) P(g, x, y, r() < 0.5 ? '#f6f0e4' : '#d6c9b2');
  }
}

// ---------------------------------------------------------------- plants
function pot(g: G, cx: number, by: number, w: number, h: number, col: { d: string; m: string; h: string }) {
  const x = Math.round(cx - w / 2);
  R(g, x, by - h, w, h, OL);
  for (let j = 1; j < h - 1; j++) {
    const inset = Math.round((j / h) * 1.5);
    R(g, x + 1 + inset, by - h + j, w - 2 - inset * 2, 1, col.m);
    P(g, x + 1 + inset, by - h + j, col.h);
    P(g, x + w - 2 - inset, by - h + j, col.d);
  }
  // rim
  R(g, x - 1, by - h - 1, w + 2, 3, OL);
  R(g, x, by - h, w, 1, col.h);
  R(g, x, by - h + 1, w, 1, col.m);
  R(g, x + 1, by - 1, w - 2, 1, OL);
  // soil
  R(g, x + 1, by - h - 1, w - 2, 1, '#3a2418');
}
const TERRA = { d: '#7a3a20', m: '#b0582e', h: '#d27a48' };
const GLAZE = { d: '#1e4a52', m: '#2f6e78', h: '#5aa2a8' };

function leafBlob(g: G, x: number, y: number, w: number, h: number, base: string) {
  ellipseBox(g, x, y, w, h, base);
  ellipseBox(g, x + 1, y, Math.max(1, w - 3), Math.max(1, h - 2), shade(base, 0.18));
}
function plantCanvas(W: number, H: number, drawFn: (g: G) => void, ol?: string) {
  const t = canvas(W, H);
  drawFn(t.g);
  return outlineCanvas(t.c, ol || '#16301c');
}
function fern(g: G, v: View, W: number, H: number) {
  const by = H - 1;
  const leaves = plantCanvas(W, H, (tg: G) => {
    const cx = 8,
      cy = H - 9;
    const fr = [
      [-1.9, 7],
      [-1.4, 9],
      [-0.8, 10],
      [-0.25, 11],
      [0.25, 11],
      [0.8, 10],
      [1.4, 9],
      [1.9, 7],
      [-2.4, 5],
      [2.4, 5],
    ];
    for (const [a, len] of fr) {
      for (let i = 0; i < len; i++) {
        const t = i / len;
        const ang = a * 0.55 - Math.PI / 2 + a * t * 0.35;
        const x = cx + Math.cos(ang) * i,
          y = cy + Math.sin(ang) * i + t * t * 3;
        const col = t < 0.5 ? '#3f7a3a' : '#5a9a48';
        P(tg, Math.round(x), Math.round(y), col);
        if (i > 1 && i % 2 === 0) {
          P(tg, Math.round(x + Math.cos(ang + 1.5)), Math.round(y + Math.sin(ang + 1.5)), '#6fb056');
          P(tg, Math.round(x + Math.cos(ang - 1.5)), Math.round(y + Math.sin(ang - 1.5)), '#4e8c42');
        }
      }
    }
  });
  pot(g, 8, by, 9, 8, TERRA);
  g.drawImage(leaves, 0, 0);
}
function tallPlant(g: G, v: View, W: number, H: number) {
  const by = H - 1;
  const leaves = plantCanvas(W + 4, H, (tg: G) => {
    // stems
    R(tg, 9, H - 20, 1, 12, '#3a5a2a');
    R(tg, 7, H - 16, 1, 7, '#3a5a2a');
    R(tg, 11, H - 14, 1, 5, '#3a5a2a');
    const leaf: [number, number, number, number, string][] = [
      [3, H - 26, 8, 6, '#3c7a3e'],
      [9, H - 30, 8, 7, '#4a8a46'],
      [5, H - 34, 7, 6, '#58994e'],
      [11, H - 22, 8, 6, '#3c7a3e'],
      [1, H - 19, 7, 5, '#2f6634'],
      [12, H - 36, 6, 6, '#4a8a46'],
      [7, H - 24, 6, 5, '#62a454'],
    ];
    for (const [x, y, w, h, c] of leaf) {
      leafBlob(tg, x, y, w, h, c);
      // vein
      R(tg, x + 1, y + (h >> 1), w - 2, 1, shade(c, -0.25));
    }
  });
  pot(g, 8, by, 11, 10, GLAZE);
  R(g, 4, by - 6, 8, 1, shade(GLAZE.m, -0.2));
  g.drawImage(leaves, -2, 0);
}
function succulent(g: G, v: View, W: number, H: number) {
  const by = H - 4;
  pot(g, 8, by, 7, 5, TERRA);
  const leaves = plantCanvas(W, H, (tg: G) => {
    const cx = 8,
      cy = by - 7;
    ellipseBox(tg, cx - 4, cy - 1, 9, 4, '#6a9a7a');
    ellipseBox(tg, cx - 3, cy - 3, 7, 4, '#82b28e');
    ellipseBox(tg, cx - 1, cy - 4, 3, 3, '#a6d0ae');
    P(tg, cx - 4, cy + 1, '#c07a8a');
    P(tg, cx + 4, cy + 1, '#c07a8a');
  }, '#2a4a36');
  g.drawImage(leaves, 0, 0);
}
function flowerVase(g: G, v: View, W: number, H: number) {
  const by = H - 4;
  const stuff = plantCanvas(W, H, (tg: G) => {
    R(tg, 7, by - 14, 1, 6, '#3f7a3a');
    R(tg, 5, by - 12, 1, 4, '#3f7a3a');
    R(tg, 10, by - 12, 1, 4, '#3f7a3a');
    P(tg, 6, by - 11, '#5a9a48');
    P(tg, 9, by - 10, '#5a9a48');
    const fl: [number, number, string][] = [
      [7, by - 16, '#d8453a'],
      [4, by - 14, '#f2c94a'],
      [10, by - 14, '#e87aa0'],
      [8, by - 13, '#f2e6d6'],
      [5, by - 17, '#e87aa0'],
    ];
    for (const [x, y, c] of fl) {
      R(tg, x - 1, y, 3, 1, c);
      R(tg, x, y - 1, 1, 3, c);
      P(tg, x, y, '#f8e07a');
    }
  });
  g.drawImage(stuff, 0, 0);
  // vase
  R(g, 5, by - 8, 6, 8, OL);
  R(g, 4, by - 6, 8, 5, OL);
  R(g, 6, by - 8, 4, 1, '#3f6a9a');
  R(g, 5, by - 6, 6, 5, '#3f6a9a');
  R(g, 6, by - 7, 4, 1, '#3f6a9a');
  P(g, 5, by - 5, '#8fb6dc');
  P(g, 6, by - 6, '#8fb6dc');
  R(g, 5, by - 3, 6, 1, '#f2e6d6');
  R(g, 6, by - 1, 4, 1, '#2d4c72');
}

// ---------------------------------------------------------------- small
function bookStack(g: G, v: View, W: number, H: number) {
  const by = H - 4;
  const bk = (x: number, y: number, w: number, col: string) => {
    R(g, x, y, w, 4, OL);
    R(g, x + 1, y + 1, w - 2, 2, col);
    R(g, x + 1, y + 1, w - 2, 1, shade(col, 0.2));
    R(g, x + w - 3, y + 1, 2, 2, '#efe6d3');
    P(g, x + 2, y + 2, GOLD.m);
  };
  bk(2, by - 4, 12, '#2d4478');
  bk(3, by - 7, 10, '#8c2a33');
  bk(2, by - 10, 11, '#335f3e');
  // open book on top
  R(g, 4, by - 13, 9, 4, OL);
  R(g, 5, by - 12, 3, 2, '#f6eedc');
  R(g, 9, by - 12, 3, 2, '#e8dcc4');
  P(g, 8, by - 12, '#a8957a');
  P(g, 6, by - 11, '#8a7a62');
  P(g, 10, by - 11, '#8a7a62');
}
function potionSet(g: G, v: View, W: number, H: number) {
  const by = H - 4;
  const bottle = (x: number, w: number, h: number, col: string) => {
    const y = by - h;
    R(g, x, y + 3, w, h - 3, OL);
    R(g, x + (w >> 1) - 1, y, 3, 4, OL);
    R(g, x + (w >> 1), y, 1, 1, '#a8774a');
    R(g, x + 1, y + 4, w - 2, h - 5, col);
    R(g, x + 1, y + 4, w - 2, 1, '#e0eef4');
    P(g, x + 1, y + 5, '#ffffff');
    R(g, x + 1, y + h - 2, w - 2, 1, shade(col, -0.3));
  };
  bottle(1, 5, 9, '#c83a4a');
  bottle(10, 5, 8, '#3a9a5a');
  bottle(5, 6, 12, '#4a6ad8');
}
function teaSet(g: G, v: View, W: number, H: number) {
  const by = H - 4;
  // tray
  R(g, 0, by - 2, 16, 3, OL);
  R(g, 1, by - 2, 14, 1, '#b8bcc8');
  R(g, 1, by - 1, 14, 1, '#7d808c');
  // pot
  ellipseOutlined(g, 2, by - 9, 9, 8, '#f2ece0', OL);
  R(g, 4, by - 8, 2, 2, '#ffffff');
  R(g, 5, by - 6, 3, 1, '#4a6ad8');
  R(g, 5, by - 11, 3, 2, OL);
  P(g, 6, by - 11, '#d8c8a8');
  R(g, 0, by - 7, 3, 1, OL);
  P(g, 0, by - 8, OL);
  R(g, 10, by - 7, 2, 3, OL);
  // cup
  R(g, 11, by - 5, 4, 4, OL);
  R(g, 12, by - 5, 2, 2, '#f2ece0');
  P(g, 12, by - 5, '#8a5a30');
}

// ------------------------------------------------------------ wall items
function goldFrame(g: G, x: number, y: number, w: number, h: number) {
  R(g, x, y, w, h, OL);
  R(g, x + 1, y + 1, w - 2, h - 2, GOLD.m);
  R(g, x + 1, y + 1, w - 2, 1, GOLD.h);
  R(g, x + 1, y + 1, 1, h - 2, GOLD.h);
  R(g, x + 1, y + h - 2, w - 2, 1, GOLD.d);
  R(g, x + w - 2, y + 1, 1, h - 2, GOLD.d);
  R(g, x + 2, y + 2, w - 4, h - 4, OL);
  for (let i = x + 3; i < x + w - 2; i += 3) P(g, i, y + 1, '#fff0b0');
}
function windowItem(g: G, v: View, W: number, H: number, st: ArtState) {
  const fx = 4,
    fw = W - 8,
    fy = 1,
    fh = H - 5;
  // frame with arched top
  R(g, fx, fy + 3, fw, fh - 3, OL);
  R(g, fx + 2, fy + 1, fw - 4, 2, OL);
  R(g, fx + 4, fy, fw - 8, 1, OL);
  // glass: night sky
  const gx = fx + 2,
    gy = fy + 2,
    gw = fw - 4,
    gh = fh - 4;
  for (let j = 0; j < gh; j++) {
    const c = mix('#1c2a52', '#4a5a8a', j / gh);
    const inset = j === 0 ? 2 : j === 1 ? 1 : 0;
    R(g, gx + inset, gy + j, gw - inset * 2, 1, c);
  }
  const r = rng(5);
  for (let i = 0; i < 10; i++) P(g, gx + 1 + Math.floor(r() * (gw - 2)), gy + 1 + Math.floor(r() * (gh * 0.6)), i % 3 ? '#9aa6d6' : '#fff6c8');
  // moon
  ellipseBox(g, gx + gw - 8, gy + 3, 5, 5, '#f4ecc8');
  ellipseBox(g, gx + gw - 7, gy + 3, 4, 4, '#2a3a66');
  // distant hills
  for (let x = 0; x < gw; x++) {
    const hh = 3 + Math.round(Math.sin(x * 0.35) * 1.5 + Math.sin(x * 0.9) * 0.8);
    R(g, gx + x, gy + gh - hh, 1, hh, '#22304a');
  }
  // mullions
  const midX = fx + (fw >> 1) - 1;
  R(g, midX, gy, 2, gh, '#5c3a20');
  P(g, midX, gy, '#865530');
  R(g, gx, gy + Math.floor(gh / 2), gw, 2, '#5c3a20');
  R(g, gx, gy + Math.floor(gh / 2), gw, 1, '#865530');
  // frame wood
  R(g, fx + 1, fy + 3, 1, fh - 4, '#865530');
  R(g, fx + fw - 2, fy + 3, 1, fh - 4, '#5c3a20');
  P(g, fx + 2, fy + 2, '#865530');
  P(g, fx + fw - 3, fy + 2, '#5c3a20');
  R(g, fx + 3, fy + 1, fw - 6, 1, '#865530');
  // glass glint
  P(g, gx + 2, gy + 3, 'rgba(255,255,255,0.5)');
  P(g, gx + 3, gy + 2, 'rgba(255,255,255,0.4)');
  // sill
  R(g, fx - 2, H - 5, fw + 4, 5, OL);
  R(g, fx - 1, H - 4, fw + 2, 2, '#a86e3c');
  R(g, fx - 1, H - 4, fw + 2, 1, '#c88c52');
  R(g, fx - 1, H - 2, fw + 2, 1, '#5c3a20');
  // curtains
  for (const [cx, dir] of [
    [0, 1],
    [W - 6, -1],
  ]) {
    R(g, cx, 0, 6, H - 3, OL);
    for (let j = 1; j < H - 4; j++) {
      const tie = j > H * 0.55 && j < H * 0.62;
      const w = tie ? 3 : 4;
      const x = dir > 0 ? cx + 1 : cx + 1 + (4 - w);
      R(g, x, j, w, 1, tie ? GOLD.m : j % 4 === 0 ? FAB.red.d : FAB.red.m);
      P(g, x + (dir > 0 ? 0 : w - 1), j, tie ? GOLD.h : FAB.red.h);
    }
  }
  R(g, 0, 0, W, 2, OL);
  R(g, 1, 0, W - 2, 1, GOLD.d);
  P(g, 0, 0, GOLD.h);
  P(g, W - 1, 0, GOLD.h);
}
function landscape(g: G, v: View, W: number, H: number) {
  goldFrame(g, 0, 0, W, H);
  const x = 3,
    y = 3,
    w = W - 6,
    h = H - 6;
  for (let j = 0; j < h; j++) R(g, x, y + j, w, 1, mix('#f2c98a', '#8ab0d8', 1 - j / h));
  ellipseBox(g, x + w - 8, y + 2, 4, 4, '#fff2c0');
  // mountains
  for (let i = 0; i < w; i++) {
    const m = Math.max(0, 9 - Math.abs(i - 8) * 1.1, 7 - Math.abs(i - 17) * 0.9);
    if (m > 0) {
      R(g, x + i, y + h - 4 - m, 1, m, '#6a7a9a');
      if (m > 6) P(g, x + i, y + h - 4 - m, '#f2f2f2');
    }
  }
  R(g, x, y + h - 5, w, 5, '#4a7a3a');
  R(g, x, y + h - 5, w, 1, '#6a9a4a');
  R(g, x + 3, y + h - 3, 10, 2, '#5a8ac0');
  R(g, x + 4, y + h - 3, 4, 1, '#9ac4e8');
  for (const tx of [w - 6, w - 3, 1]) {
    R(g, x + tx, y + h - 9, 2, 5, '#2f5a2a');
    P(g, x + tx, y + h - 10, '#2f5a2a');
  }
}
function portrait(g: G, v: View, W: number, H: number) {
  const fx = 1;
  goldFrame(g, fx, 0, W - 2, H);
  const x = fx + 3,
    y = 3,
    w = W - 8,
    h = H - 6;
  R(g, x, y, w, h, '#3a2a4a');
  for (let j = 0; j < h; j++) if (j % 3 === 0) R(g, x, y + j, w, 1, '#42304f');
  // wizard: hat, face, beard, robe
  const cx = x + (w >> 1);
  R(g, cx - 1, y + 1, 2, 1, '#2d4478');
  R(g, cx - 2, y + 2, 4, 2, '#2d4478');
  R(g, cx - 3, y + 4, 6, 1, '#4262a0');
  P(g, cx, y + 2, '#f0d07a');
  R(g, cx - 2, y + 5, 4, 3, '#f1c4a0');
  P(g, cx - 1, y + 6, OL);
  P(g, cx + 1, y + 6, OL);
  R(g, cx - 2, y + 8, 4, 3, '#e8e8f0');
  P(g, cx, y + 11, '#e8e8f0');
  R(g, x, y + h - 3, w, 3, '#4262a0');
  R(g, cx - 3, y + 10, 6, h - 10, '#2d4478');
  R(g, cx - 2, y + 11, 4, h - 11, '#e8e8f0');
  R(g, cx - 3, y + 10, 1, h - 10, '#4262a0');
}
function tapestry(g: G, v: View, W: number, H: number) {
  // rod
  R(g, 0, 0, W, 3, OL);
  R(g, 1, 1, W - 2, 1, GOLD.m);
  P(g, 0, 1, GOLD.h);
  P(g, W - 1, 1, GOLD.h);
  const x = 2,
    w = W - 4;
  const bh = H - 6;
  R(g, x, 3, w, bh, OL);
  for (let j = 0; j < bh - 1; j++) R(g, x + 1, 3 + j, w - 2, 1, j % 2 ? FAB.green.m : mix(FAB.green.m, FAB.green.l, 0.3));
  // pointed bottom
  for (let i = 0; i < 4; i++) {
    R(g, x + i, 3 + bh - 4 + i, 1, 4 - i, 'rgba(0,0,0,0)');
  }
  g.clearRect(x, 3 + bh - 3, 3, 3);
  g.clearRect(x + w - 3, 3 + bh - 3, 3, 3);
  P(g, x + 2, 3 + bh - 3, OL);
  P(g, x + 3, 3 + bh - 2, OL);
  P(g, x + w - 3, 3 + bh - 3, OL);
  P(g, x + w - 4, 3 + bh - 2, OL);
  R(g, x + 4, 3 + bh - 1, w - 8, 1, OL);
  // gold border stripes
  R(g, x + 1, 4, 1, bh - 6, GOLD.m);
  R(g, x + w - 2, 4, 1, bh - 6, GOLD.m);
  // emblem: golden tree
  const cx = x + (w >> 1);
  R(g, cx - 1, 12, 2, 8, GOLD.d);
  ellipseBox(g, cx - 4, 6, 8, 7, GOLD.m);
  ellipseBox(g, cx - 3, 6, 5, 4, GOLD.h);
  R(g, cx - 3, 19, 6, 1, GOLD.d);
  // tassel
  R(g, cx, H - 3, 1, 3, GOLD.m);
  P(g, cx, H - 1, GOLD.h);
}
function wallClock(g: G, v: View, W: number, H: number, st: ArtState) {
  const cx = 8;
  // pendulum box
  R(g, 5, 12, 6, H - 12, OL);
  R(g, 6, 13, 4, H - 14, '#583421');
  const sw = [0, 1, 0, -1][(st.frame || 0) % 4];
  R(g, 7 + sw, 13, 1, H - 17, GOLD.d);
  R(g, 6 + sw, H - 5, 3, 3, GOLD.m);
  P(g, 6 + sw, H - 5, GOLD.h);
  // dial
  ellipseOutlined(g, 1, 0, 14, 14, '#734730', OL);
  ellipseOutlined(g, 3, 2, 10, 10, '#f2e8cc', GOLD.d);
  P(g, cx - 1, 3, OL);
  P(g, cx - 1, 10, OL);
  P(g, 4, 6, OL);
  P(g, 11, 6, OL);
  R(g, cx - 1, 4, 1, 3, OL);
  R(g, cx - 1, 6, 3, 1, '#8a2a2a');
  P(g, 5, 4, '#ffffff');
}
function mirror(g: G, v: View, W: number, H: number) {
  ellipseOutlined(g, 1, 0, 14, H, GOLD.m, OL);
  ellipseBox(g, 2, 1, 12, H - 2, GOLD.d);
  // glass with a vertical gradient, clipped to the oval
  const glass = canvas(10, H - 4);
  ellipseBox(glass.g, 0, 0, 10, H - 4, '#ffffff');
  glass.g.globalCompositeOperation = 'source-in';
  const lg = glass.g.createLinearGradient(0, 0, 0, H - 4);
  lg.addColorStop(0, '#d6eaf0');
  lg.addColorStop(1, '#6a879a');
  glass.g.fillStyle = lg;
  glass.g.fillRect(0, 0, 10, H - 4);
  g.drawImage(glass.c, 3, 2);
  // reflection streaks
  for (let i = 0; i < 6; i++) P(g, 5 + i, 5 + i, '#f4fbff');
  for (let i = 0; i < 4; i++) P(g, 5 + i, 9 + i, '#e0f0f8');
  P(g, 8, 0, GOLD.h);
  P(g, 7, 0, GOLD.h);
}
function shieldCrest(g: G, v: View, W: number, H: number) {
  // crossed swords
  for (let i = 0; i < H - 2; i++) {
    const x1 = 3 + Math.round((i * (W - 8)) / (H - 2));
    const x2 = W - 4 - Math.round((i * (W - 8)) / (H - 2));
    P(g, x1, i + 1, '#c8ccd8');
    P(g, x1 + 1, i + 1, '#8a8e9a');
    P(g, x2, i + 1, '#c8ccd8');
    P(g, x2 - 1, i + 1, '#8a8e9a');
  }
  R(g, 1, H - 4, 5, 2, GOLD.m);
  R(g, W - 6, H - 4, 5, 2, GOLD.m);
  R(g, 2, H - 3, 2, 3, '#5a3a22');
  R(g, W - 4, H - 3, 2, 3, '#5a3a22');
  // shield
  const sx = (W >> 1) - 7,
    sw = 14;
  R(g, sx, 2, sw, 10, OL);
  for (let j = 0; j < 7; j++) R(g, sx + 1 + j, 12 + j, sw - 2 - j * 2, 1, OL);
  R(g, sx + 1, 3, sw - 2, 9, '#2d4478');
  for (let j = 0; j < 6; j++) R(g, sx + 2 + j, 12 + j, sw - 4 - j * 2, 1, j % 2 ? '#2d4478' : '#3a5490');
  R(g, sx + (sw >> 1) - 1, 3, 2, 15, GOLD.m);
  R(g, sx + 1, 7, sw - 2, 2, GOLD.m);
  R(g, sx + 1, 3, sw - 2, 1, '#4262a0');
  P(g, sx + 2, 4, '#6687c4');
}
function wallShelf(g: G, v: View, W: number, H: number) {
  const sy = H - 6;
  // brackets
  for (const bx of [3, W - 6]) {
    R(g, bx, sy + 2, 3, 4, OL);
    P(g, bx + 1, sy + 3, WOOD.oak.m);
  }
  // plank
  R(g, 0, sy - 1, W, 4, OL);
  R(g, 1, sy, W - 2, 1, WOOD.oak.h);
  R(g, 1, sy + 1, W - 2, 1, WOOD.oak.m);
  // potions and a book on the shelf
  const bottle = (x: number, h: number, col: string) => {
    R(g, x, sy - h, 5, h, OL);
    R(g, x + 1, sy - h - 2, 3, 3, OL);
    P(g, x + 2, sy - h - 2, '#a8774a');
    R(g, x + 1, sy - h + 1, 3, h - 2, col);
    P(g, x + 1, sy - h + 1, '#ffffff');
  };
  bottle(2, 7, '#c83a4a');
  bottle(8, 5, '#3a9a5a');
  bottle(W - 8, 8, '#8a5ad8');
  R(g, 14, sy - 9, 3, 9, OL);
  R(g, 15, sy - 8, 1, 8, '#2d4478');
  R(g, 17, sy - 8, 3, 8, OL);
  R(g, 18, sy - 7, 1, 7, '#8c2a33');
  R(g, 20, sy - 7, 2, 7, OL);
  // tiny skull
  if (W >= 32) {
    R(g, 22, sy - 5, 4, 5, OL);
    R(g, 23, sy - 4, 2, 3, '#ece2cc');
  }
}
function worldMap(g: G, v: View, W: number, H: number) {
  // parchment with rolled ends
  R(g, 1, 1, W - 2, H - 2, OL);
  R(g, 2, 2, W - 4, H - 4, '#e6d2a2');
  const r = rng(12);
  for (let i = 0; i < 40; i++) P(g, 2 + Math.floor(r() * (W - 4)), 2 + Math.floor(r() * (H - 4)), '#d8c08a');
  for (const x of [0, W - 3]) {
    R(g, x, 0, 3, H, OL);
    R(g, x + 1, 1, 1, H - 2, '#c8ab72');
  }
  // continents
  ellipseBox(g, 5, 4, 9, 7, '#9ab070');
  ellipseBox(g, 12, 8, 8, 6, '#9ab070');
  ellipseBox(g, 20, 3, 7, 6, '#a8b878');
  P(g, 8, 6, '#6a7a4a');
  P(g, 15, 10, '#6a7a4a');
  // route + X
  for (let i = 0; i < 12; i += 2) P(g, 9 + i, 9 - Math.round(i / 3), '#8a2a2a');
  P(g, 22, 5, '#c83a2a');
  P(g, 23, 6, '#c83a2a');
  P(g, 23, 5, '#c83a2a');
  P(g, 22, 6, '#c83a2a');
  // compass
  P(g, W - 7, H - 5, '#5a3a22');
  P(g, W - 7, H - 7, '#5a3a22');
  P(g, W - 8, H - 6, '#5a3a22');
  P(g, W - 6, H - 6, '#5a3a22');
}


// ------------------------------------------------------------ quest board
function questBoard(g: G, v: View, W: number, H: number) {
  const wd = WOOD.oak,
    dk = WOOD.walnut;
  // posts
  for (const px of [3, W - 6]) {
    R(g, px, 6, 3, H - 6, OL);
    R(g, px + 1, 7, 1, H - 8, dk.l);
    P(g, px + 1, H - 2, dk.d);
  }
  // feet
  R(g, 1, H - 3, 7, 3, OL);
  R(g, 2, H - 3, 5, 1, dk.m);
  R(g, W - 8, H - 3, 7, 3, OL);
  R(g, W - 7, H - 3, 5, 1, dk.m);
  // crossbar below the board
  R(g, 5, H - 9, W - 10, 3, OL);
  R(g, 6, H - 8, W - 12, 1, wd.m);
  // board frame + planks
  const bx = 4,
    by = 8,
    bw = W - 8,
    bh = H - 19;
  R(g, bx, by, bw, bh, OL);
  R(g, bx + 1, by + 1, bw - 2, bh - 2, dk.m);
  R(g, bx + 1, by + 1, bw - 2, 1, dk.h);
  R(g, bx + 3, by + 3, bw - 6, bh - 6, '#b88a56');
  for (let y = by + 3 + 4; y < by + bh - 3; y += 5) R(g, bx + 3, y, bw - 6, 1, '#9c7244');
  R(g, bx + 3, by + 3, bw - 6, 1, '#d2a46a');
  // pinned notices
  const note = (x: number, y: number, w: number, h: number, pin: string, tilt: number) => {
    R(g, x, y, w, h, '#2a1a12');
    R(g, x + 1, y + 1, w - 2, h - 2, '#f1e4c2');
    R(g, x + 1, y + h - 2, w - 2, 1, '#d6c49c');
    for (let ly = y + 3; ly < y + h - 2; ly += 2) R(g, x + 2, ly, w - 4 - ((ly + tilt) % 3 === 0 ? 1 : 0), 1, '#a8957a');
    P(g, x + (w >> 1), y, pin);
    P(g, x + (w >> 1), y - 1, shade(pin, 0.3));
  };
  note(bx + 4, by + 5, 8, 10, '#c0392b', 0);
  note(bx + 13, by + 4, 9, 7, '#2d6fb8', 1);
  note(bx + 14, by + 13, 7, 8, '#3a9a5a', 2);
  // a wanted poster with a red seal
  R(g, bx + 5, by + 9, 2, 2, '#b8433a');
  // gabled roof
  for (let j = 0; j < 7; j++) {
    const x0 = 9 - j,
      x1 = W - 9 + j;
    R(g, x0 - 1, j, x1 - x0 + 2, 1, OL);
    if (j > 0) R(g, x0, j, x1 - x0, 1, j % 2 ? '#8a3a26' : '#a24a2e');
  }
  R(g, 1, 7, W - 2, 2, OL);
  R(g, 2, 7, W - 4, 1, '#6a2a1c');
  for (let x = 6; x < W - 6; x += 4) P(g, x, 3 + ((x / 4) % 2), '#c0603a');
  // golden quest emblem
  R(g, (W >> 1) - 2, 1, 4, 5, OL);
  R(g, (W >> 1) - 1, 2, 2, 2, GOLD.h);
  P(g, (W >> 1) - 1, 4, GOLD.m);
  P(g, W >> 1, 4, GOLD.m);
}

export const DecorArt = {
  questBoard,
  floorLamp,
  tableLamp,
  candelabra,
  candle,
  crystalBall,
  wallSconce,
  fireplace,
  rugRect,
  rugRound,
  rugFur,
  fern,
  tallPlant,
  succulent,
  flowerVase,
  bookStack,
  potionSet,
  teaSet,
  windowItem,
  landscape,
  portrait,
  tapestry,
  wallClock,
  mirror,
  shieldCrest,
  wallShelf,
  worldMap,
};
