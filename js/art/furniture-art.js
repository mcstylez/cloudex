/*
 * Procedural pixel-art furniture (part 1): beds, seating, tables, storage.
 *
 * Projection: a consistent oblique top-down view. Every sprite's bottom edge
 * sits on the bottom edge of its footprint. A box-like object of height `up`
 * and depth `d` shows a top surface `d` px deep directly above a front face
 * `up` px tall. Light comes from the upper-left; outlines are dark umber.
 *
 * Draw signature: (g, view, W, H, state) where view is 'S' (facing the
 * viewer), 'N' (facing away) or 'W' (facing left; 'E' is mirrored from it).
 */
(function (HS) {
  'use strict';
  const { rng, mix, shade, R, P, rrect, rrectOutlined, ellipseBox, ellipseOutlined } = HS.Pix;
  const OL = HS.Pix.OUTLINE;

  const WOOD = {
    oak: { o: OL, d: '#5c3a20', m: '#865530', l: '#a86e3c', h: '#c88c52' },
    walnut: { o: '#1f120b', d: '#3b2215', m: '#583421', l: '#734730', h: '#8e5d3e' },
    pine: { o: OL, d: '#7a5432', m: '#a2784a', l: '#c29660', h: '#dcb47a' },
    cherry: { o: '#28110b', d: '#5a2418', m: '#7c3522', l: '#9a4a2e', h: '#b8653f' },
  };
  const FAB = {
    red: { d: '#5a1820', m: '#86283a', l: '#a83c48', h: '#cc5f60' },
    green: { d: '#22402c', m: '#335f3e', l: '#4a8052', h: '#67a068' },
    blue: { d: '#1e2c50', m: '#2d4478', l: '#4262a0', h: '#6687c4' },
    cream: { d: '#9e8a6c', m: '#c8b48f', l: '#e0d0b0', h: '#f3e8d0' },
    plum: { d: '#3a1f3e', m: '#5a3060', l: '#7a4682', h: '#9c66a2' },
    mustard: { d: '#7a5a18', m: '#a8822a', l: '#cba142', h: '#e6c26a' },
    teal: { d: '#16403e', m: '#215e5a', l: '#2f807a', h: '#4fa29a' },
  };
  const GOLD = { d: '#8a6427', m: '#c89a45', h: '#f0d07a' };
  const IRON = { d: '#26262b', m: '#45454d', h: '#75757f' };

  // ----------------------------------------------------------- primitives
  function woodTop(g, x, y, w, h, pal, seed, vertical) {
    R(g, x, y, w, h, pal.l);
    const r = rng(seed);
    if (!vertical) {
      for (let i = 0; i < (w * h) / 14; i++) {
        const gx = x + Math.floor(r() * w),
          gy = y + 1 + Math.floor(r() * Math.max(1, h - 1));
        R(g, gx, gy, Math.min(2 + Math.floor(r() * 5), x + w - gx), 1, r() < 0.6 ? mix(pal.l, pal.m, 0.55) : mix(pal.l, pal.h, 0.5));
      }
    } else {
      for (let i = 0; i < (w * h) / 14; i++) {
        const gx = x + Math.floor(r() * w),
          gy = y + 1 + Math.floor(r() * Math.max(1, h - 1));
        R(g, gx, gy, 1, Math.min(2 + Math.floor(r() * 5), y + h - gy), r() < 0.6 ? mix(pal.l, pal.m, 0.55) : mix(pal.l, pal.h, 0.5));
      }
    }
    R(g, x, y, w, 1, pal.h);
  }
  function woodFace(g, x, y, w, h, pal, seed) {
    R(g, x, y, w, h, pal.m);
    const r = rng(seed);
    for (let i = 0; i < (w * h) / 18; i++) {
      const gx = x + Math.floor(r() * w),
        gy = y + 1 + Math.floor(r() * Math.max(1, h - 2));
      R(g, gx, gy, Math.min(2 + Math.floor(r() * 4), x + w - gx), 1, mix(pal.m, pal.d, 0.5));
    }
    R(g, x, y, w, 1, pal.h);
    if (h > 2) R(g, x, y + h - 1, w, 1, pal.d);
  }
  // Generic oblique box: outline + top surface + front face.
  function box(g, x, y, w, d, up, pal, seed = 1, opts = {}) {
    R(g, x, y, w, d + up, pal.o || OL);
    woodTop(g, x + 1, y + 1, w - 2, d - 1, pal, seed, opts.vertical);
    woodFace(g, x + 1, y + d, w - 2, up - 1, pal, seed + 7);
  }
  function knob(g, x, y) {
    P(g, x, y, GOLD.h);
    P(g, x + 1, y, GOLD.m);
    P(g, x, y + 1, GOLD.m);
    P(g, x + 1, y + 1, GOLD.d);
  }
  function panel(g, x, y, w, h, pal) {
    R(g, x, y, w, h, pal.d);
    R(g, x + 1, y + 1, w - 2, h - 2, mix(pal.m, pal.l, 0.35));
    R(g, x + 1, y + 1, w - 2, 1, pal.h);
    R(g, x + 1, y + 1, 1, h - 2, mix(pal.l, pal.h, 0.3));
    R(g, x + 1, y + h - 2, w - 2, 1, mix(pal.m, pal.d, 0.4));
  }
  function drawer(g, x, y, w, h, pal) {
    R(g, x, y, w, h, pal.d);
    R(g, x + 1, y + 1, w - 2, h - 2, pal.m);
    R(g, x + 1, y + 1, w - 2, 1, pal.l);
    knob(g, x + (w >> 1) - 1, y + (h >> 1) - 1 + (h > 4 ? 0 : 0));
  }
  function leg(g, x, y, w, h, pal) {
    R(g, x, y, w, h, pal.o || OL);
    R(g, x + 1, y, w - 2, h - 1, pal.m);
    if (w > 2) R(g, x + 1, y, 1, h - 1, pal.l);
  }
  // Panelled back side of a cabinet (used for 'N' views)
  function backPanel(g, x, y, w, h, pal, seed) {
    R(g, x, y, w, h, pal.o || OL);
    R(g, x + 1, y + 1, w - 2, h - 2, mix(pal.m, pal.d, 0.3));
    const r = rng(seed);
    for (let px = x + 1 + 5; px < x + w - 2; px += 5 + Math.floor(r() * 2)) R(g, px, y + 1, 1, h - 2, pal.d);
    R(g, x + 1, y + 1, w - 2, 1, pal.m);
    R(g, x + 1, y + h - 2, w - 2, 1, pal.d);
  }

  // ----------------------------------------------------------------- beds
  function quiltPattern(g, x, y, w, h, q) {
    R(g, x, y, w, h, q.m);
    for (let j = 0; j < h; j++)
      for (let i = 0; i < w; i++) {
        const u = i % 6,
          v = j % 6;
        if (u === 0 || v === 0) P(g, x + i, y + j, q.d);
        else if (u + v === 6) P(g, x + i, y + j, q.l);
        else if (u === 3 && v === 3) P(g, x + i, y + j, q.h);
      }
  }
  function pillow(g, x, y, w, h) {
    rrectOutlined(g, x, y, w, h, '#efe6d3', OL, 2);
    R(g, x + 2, y + 1, w - 4, 1, '#fffaf0');
    R(g, x + 1, y + h - 2, w - 2, 1, '#cdbf9f');
    P(g, x + 1, y + 1, '#fffaf0');
    R(g, x + (w >> 1), y + 2, 1, h - 4, '#ddd1b6');
  }
  function bed(g, v, W, H, st, o) {
    const wd = o.wood,
      q = o.quilt,
      dbl = o.double;
    if (v === 'S') {
      // headboard
      R(g, 0, 1, W, 12, OL);
      woodFace(g, 1, 2, W - 2, 10, wd, 5);
      R(g, 1, 2, W - 2, 2, wd.l);
      R(g, 1, 2, W - 2, 1, wd.h);
      panel(g, 4, 5, W - 8, 6, wd);
      if (dbl) R(g, (W >> 1) - 1, 5, 2, 6, wd.d);
      // posts
      for (const px of [0, W - 3]) {
        R(g, px, 0, 3, 16, OL);
        R(g, px + 1, 1, 1, 14, wd.l);
        P(g, px + 1, 0, wd.h);
      }
      // frame + mattress
      const faceY = H - 9;
      R(g, 1, 12, W - 2, H - 12, OL);
      R(g, 2, 12, W - 4, faceY - 12, '#f1e8d6'); // sheet
      // pillows
      if (dbl) {
        pillow(g, 3, 12, 12, 7);
        pillow(g, W - 15, 12, 12, 7);
      } else pillow(g, 3, 12, W - 6, 7);
      // blanket with turned-down sheet
      const by = 20;
      quiltPattern(g, 2, by + 3, W - 4, faceY - by - 3, q);
      R(g, 2, by, W - 4, 3, '#f6efe0');
      R(g, 2, by + 2, W - 4, 1, '#d8ccb1');
      R(g, 2, by + 3, W - 4, 1, q.l);
      // front: blanket drape then footboard
      R(g, 2, faceY, W - 4, 4, q.d);
      for (let x = 4; x < W - 3; x += 5) R(g, x, faceY + 1, 1, 3, shade(q.d, -0.2));
      R(g, 2, faceY, W - 4, 1, q.m);
      woodFace(g, 1, faceY + 4, W - 2, 4, wd, 9);
      R(g, 0, faceY + 4, W, 1, OL);
      R(g, 0, H - 1, W, 1, OL);
      R(g, 0, faceY + 4, 1, 5, OL);
      R(g, W - 1, faceY + 4, 1, 5, OL);
      leg(g, 1, H - 2, 3, 2, wd);
      leg(g, W - 4, H - 2, 3, 2, wd);
    } else if (v === 'N') {
      // footboard (far) – low rail
      R(g, 1, 2, W - 2, 6, OL);
      woodTop(g, 2, 3, W - 4, 2, wd, 3);
      woodFace(g, 2, 5, W - 4, 2, wd, 4);
      // body
      R(g, 1, 7, W - 2, H - 9, OL);
      quiltPattern(g, 2, 7, W - 4, H - 26, q);
      R(g, 2, H - 21, W - 4, 3, '#f6efe0');
      R(g, 2, H - 21, W - 4, 1, q.l);
      R(g, 2, H - 18, W - 4, 4, '#f1e8d6');
      if (dbl) {
        pillow(g, 3, H - 20, 12, 6);
        pillow(g, W - 15, H - 20, 12, 6);
      } else pillow(g, 3, H - 20, W - 6, 6);
      // headboard back (near)
      R(g, 0, H - 15, W, 15, OL);
      backPanel(g, 1, H - 14, W - 2, 13, wd, 7);
      R(g, 1, H - 14, W - 2, 2, wd.l);
      for (const px of [0, W - 3]) {
        R(g, px, H - 17, 3, 17, OL);
        R(g, px + 1, H - 16, 1, 15, wd.l);
      }
    } else {
      // 'W' – head on the right (east), foot on the left
      const faceY = H - 9;
      // body
      R(g, 1, 3, W - 4, H - 3, OL);
      R(g, 2, 4, W - 6, faceY - 4, '#f1e8d6');
      const bx = 2,
        bw = W - 18;
      quiltPattern(g, bx, 4, bw, faceY - 4, q);
      R(g, bx + bw, 4, 3, faceY - 4, '#f6efe0');
      R(g, bx + bw + 2, 4, 1, faceY - 4, '#d8ccb1');
      R(g, bx + bw - 1, 4, 1, faceY - 4, q.l);
      // pillows near the headboard
      if (dbl) {
        pillow(g, W - 13, 5, 8, 11);
        pillow(g, W - 13, 18, 8, 11);
      } else pillow(g, W - 13, 4, 8, faceY - 5 > 11 ? 11 : faceY - 5);
      // side drape + rail
      R(g, 2, faceY, W - 6, 4, q.d);
      R(g, 2, faceY, W - 6, 1, q.m);
      for (let x = 4; x < W - 6; x += 5) R(g, x, faceY + 1, 1, 3, shade(q.d, -0.2));
      R(g, W - 15, faceY, 11, 4, '#e0d5bd');
      R(g, W - 15, faceY, 11, 1, '#f6efe0');
      woodFace(g, 2, faceY + 4, W - 6, 4, wd, 9);
      R(g, 1, faceY + 4, W - 4, 1, OL);
      R(g, 1, H - 1, W - 4, 1, OL);
      // footboard (left, low)
      R(g, 0, 2, 3, H - 2, OL);
      R(g, 1, 3, 1, H - 4, wd.l);
      // headboard (right, tall)
      R(g, W - 4, 0, 4, H, OL);
      R(g, W - 3, 1, 2, H - 2, wd.m);
      R(g, W - 3, 1, 1, H - 2, wd.h);
      R(g, W - 3, H - 6, 2, 5, wd.d);
    }
  }

  // -------------------------------------------------------------- seating
  function tufts(g, x, y, w, f) {
    for (let i = x + 3; i < x + w - 2; i += 5) {
      P(g, i, y, f.d);
      P(g, i, y - 1, f.h);
    }
  }
  function sofa(g, v, W, H, st, o) {
    const f = o.fab,
      wd = o.wood || WOOD.walnut;
    if (v === 'S') {
      const seats = Math.max(1, Math.round(W / 16));
      const aw = W >= 32 ? 6 : 4;
      // back
      rrectOutlined(g, 1, 0, W - 2, 14, f.m, OL, 2);
      R(g, 3, 1, W - 6, 2, f.l);
      R(g, 3, 1, W - 6, 1, f.h);
      R(g, 2, 10, W - 4, 3, f.d);
      tufts(g, 2, 6, W - 4, f);
      // seat cushions
      const sx = aw - 1,
        sw = W - (aw - 1) * 2,
        cw = sw / seats;
      R(g, sx - 1, 11, sw + 2, 8, OL);
      for (let i = 0; i < seats; i++) {
        const cx = Math.round(sx + i * cw),
          cwi = Math.round(sx + (i + 1) * cw) - cx;
        R(g, cx, 12, cwi, 6, f.l);
        R(g, cx, 12, cwi, 1, f.h);
        R(g, cx, 17, cwi, 1, f.m);
        if (i > 0) R(g, cx, 12, 1, 6, f.d);
      }
      // front face
      R(g, 1, 18, W - 2, H - 20, OL);
      R(g, 2, 18, W - 4, H - 22, f.m);
      R(g, 2, 18, W - 4, 1, f.d);
      R(g, 2, H - 4, W - 4, 1, f.d);
      // arms
      for (const ax of [0, W - aw]) {
        rrectOutlined(g, ax, 6, aw, H - 8, f.m, OL, 2);
        R(g, ax + 1, 7, aw - 2, 3, f.l);
        R(g, ax + 1, 7, aw - 3, 1, f.h);
        R(g, ax + 1, 10, aw - 2, 1, f.d);
      }
      leg(g, 2, H - 3, 3, 3, wd);
      leg(g, W - 5, H - 3, 3, 3, wd);
    } else if (v === 'N') {
      const aw = W >= 32 ? 6 : 4;
      for (const ax of [0, W - aw]) {
        rrectOutlined(g, ax, 3, aw, H - 5, f.m, OL, 2);
        R(g, ax + 1, 4, aw - 2, 2, f.l);
      }
      rrectOutlined(g, 1, 6, W - 2, H - 8, f.d, OL, 2);
      R(g, 3, 7, W - 6, 3, f.m);
      R(g, 3, 7, W - 6, 1, f.l);
      R(g, 2, 11, W - 4, 1, shade(f.d, -0.2));
      const seats = Math.max(1, Math.round(W / 16));
      for (let i = 1; i < seats; i++) R(g, Math.round((W * i) / seats), 12, 1, H - 16, shade(f.d, -0.25));
      R(g, 2, H - 4, W - 4, 1, shade(f.d, -0.25));
      leg(g, 2, H - 3, 3, 3, wd);
      leg(g, W - 5, H - 3, 3, 3, wd);
    } else {
      // facing west: back on the right
      const seats = Math.max(1, Math.round((H - 10) / 16));
      // seat
      R(g, 1, 5, W - 6, H - 14, OL);
      const sh = H - 16,
        ch = sh / seats;
      for (let i = 0; i < seats; i++) {
        const cy = Math.round(6 + i * ch),
          chh = Math.round(6 + (i + 1) * ch) - cy;
        R(g, 2, cy, W - 8, chh, f.l);
        R(g, 2, cy, W - 8, 1, f.h);
        if (i > 0) R(g, 2, cy, W - 8, 1, f.d);
      }
      R(g, 2, 6, 1, sh, f.m);
      // back (right)
      rrectOutlined(g, W - 7, 0, 7, H - 3, f.m, OL, 2);
      R(g, W - 6, 2, 2, H - 8, f.l);
      R(g, W - 6, 2, 1, H - 8, f.h);
      for (let y = 5; y < H - 8; y += 5) P(g, W - 3, y, f.d);
      R(g, W - 6, H - 9, 5, 5, f.d);
      // north arm
      rrectOutlined(g, 0, 0, W - 4, 8, f.m, OL, 2);
      R(g, 1, 1, W - 6, 3, f.l);
      R(g, 2, 1, W - 8, 1, f.h);
      // south arm (front)
      rrectOutlined(g, 0, H - 13, W - 4, 11, f.m, OL, 2);
      R(g, 1, H - 12, W - 6, 3, f.l);
      R(g, 2, H - 12, W - 8, 1, f.h);
      R(g, 1, H - 8, W - 6, 1, f.d);
      leg(g, 1, H - 3, 3, 3, wd);
      leg(g, W - 6, H - 3, 3, 3, wd);
    }
  }

  function chair(g, v, W, H, st, o) {
    const wd = o.wood,
      c = o.cushion;
    const seatCushion = (x, y, w, h) => {
      rrect(g, x, y, w, h, c.m, 1);
      R(g, x + 1, y, w - 2, 1, c.h);
      R(g, x + 1, y + h - 1, w - 2, 1, c.d);
      P(g, x + (w >> 1), y + (h >> 1), c.d);
    };
    if (v === 'S') {
      // back legs peeking under seat
      R(g, 4, 19, 2, 5, wd.d);
      R(g, 10, 19, 2, 5, wd.d);
      // backrest
      for (const px of [2, 12]) {
        R(g, px, 1, 3, 18, OL);
        R(g, px + 1, 2, 1, 16, wd.l);
      }
      R(g, 2, 0, 13, 5, OL);
      woodFace(g, 3, 1, 11, 3, wd, 2);
      R(g, 5, 4, 2, 8, OL);
      R(g, 10, 4, 2, 8, OL);
      P(g, 5, 5, wd.m);
      P(g, 10, 5, wd.m);
      R(g, 7, 4, 3, 8, OL);
      R(g, 8, 4, 1, 7, wd.m);
      // seat
      R(g, 1, 12, 15, 9, OL);
      woodTop(g, 2, 13, 13, 5, wd, 3);
      seatCushion(3, 13, 11, 4);
      woodFace(g, 2, 18, 13, 2, wd, 4);
      // front legs
      leg(g, 2, 20, 3, 8, wd);
      leg(g, 12, 20, 3, 8, wd);
      R(g, 4, 24, 9, 1, wd.d);
    } else if (v === 'N') {
      R(g, 1, 8, 15, 9, OL);
      woodTop(g, 2, 9, 13, 5, wd, 3);
      seatCushion(3, 9, 11, 4);
      woodFace(g, 2, 14, 13, 2, wd, 4);
      leg(g, 2, 16, 3, 12, wd);
      leg(g, 12, 16, 3, 12, wd);
      R(g, 4, 23, 9, 1, wd.d);
      // backrest in front
      R(g, 2, 3, 13, 5, OL);
      woodFace(g, 3, 4, 11, 3, wd, 2);
      for (const px of [5, 8, 11]) {
        R(g, px - 1, 7, 3, 12, OL);
        R(g, px, 7, 1, 11, wd.m);
      }
      R(g, 2, 15, 13, 3, OL);
      R(g, 3, 16, 11, 1, wd.m);
    } else {
      // seat
      R(g, 0, 12, 14, 9, OL);
      woodTop(g, 1, 13, 12, 5, wd, 3);
      seatCushion(1, 13, 10, 4);
      woodFace(g, 1, 18, 12, 2, wd, 4);
      leg(g, 1, 20, 3, 8, wd);
      leg(g, 10, 20, 3, 8, wd);
      R(g, 3, 24, 7, 1, wd.d);
      // backrest seen edge-on (right side)
      R(g, 11, 0, 5, 21, OL);
      R(g, 12, 1, 3, 19, wd.m);
      R(g, 12, 1, 1, 19, wd.h);
      R(g, 12, 1, 3, 2, wd.l);
    }
  }

  function stool(g, v, W, H, st, o) {
    const wd = o.wood;
    // legs
    leg(g, 3, 13, 3, 11, wd);
    leg(g, 10, 13, 3, 11, wd);
    leg(g, 7, 15, 2, 9, wd);
    R(g, 4, 19, 8, 1, wd.d);
    // seat
    ellipseOutlined(g, 1, 4, 14, 11, wd.m, OL);
    ellipseBox(g, 2, 5, 12, 7, wd.l);
    ellipseBox(g, 3, 6, 10, 5, o.cushion.m);
    ellipseBox(g, 4, 6, 6, 2, o.cushion.h);
    P(g, 8, 8, o.cushion.d);
  }

  function beanBag(g, v, W, H, st, o) {
    const f = o.fab;
    ellipseOutlined(g, 0, 4, 16, 16, f.m, OL);
    ellipseBox(g, 2, 5, 11, 9, f.l);
    ellipseBox(g, 4, 6, 6, 4, f.h);
    // soft dent where someone last sat
    ellipseBox(g, 5, 9, 7, 4, f.m);
    R(g, 6, 12, 5, 1, mix(f.m, f.d, 0.5));
    P(g, 5, 11, mix(f.m, f.d, 0.5));
    // seams
    P(g, 3, 15, f.d);
    P(g, 4, 16, f.d);
    P(g, 12, 15, f.d);
    P(g, 11, 16, f.d);
    R(g, 3, 17, 10, 1, f.d);
    R(g, 4, 18, 8, 1, shade(f.d, -0.2));
  }

  // --------------------------------------------------------------- tables
  function table(g, v, W, H, st, o) {
    const wd = o.wood,
      up = o.up,
      d = H - up;
    const legH = up - 3;
    // legs (back pair darker, front pair full)
    if (W >= 32) {
      R(g, 4, d, 2, legH, wd.d);
      R(g, W - 6, d, 2, legH, wd.d);
    }
    leg(g, 1, H - legH - 1, 3, legH + 1, wd);
    leg(g, W - 4, H - legH - 1, 3, legH + 1, wd);
    if (o.shelf) {
      R(g, 2, H - 5, W - 4, 3, OL);
      R(g, 3, H - 4, W - 6, 1, wd.m);
    }
    // top
    R(g, 0, 1, W, d + 2, wd.o || OL);
    woodTop(g, 1, 2, W - 2, d - 2, wd, W * 3 + H, W < H);
    // plank seams
    if (W >= H) for (let y = 2 + 7; y < d - 1; y += 8) R(g, 1, y, W - 2, 1, mix(wd.l, wd.d, 0.45));
    else for (let x = 1 + 7; x < W - 2; x += 8) R(g, x, 2, 1, d - 2, mix(wd.l, wd.d, 0.45));
    // apron
    woodFace(g, 1, d, W - 2, 2, wd, 5);
    if (o.runner) {
      const rc = o.runner;
      if (W >= H) {
        const ry = 2 + Math.round((d - 2) / 2) - 4;
        R(g, 3, ry, W - 6, 8, rc.d);
        R(g, 3, ry + 1, W - 6, 6, rc.m);
        R(g, 3, ry + 1, W - 6, 1, rc.h);
        for (let x = 5; x < W - 5; x += 4) P(g, x, ry + 4, GOLD.m);
      } else {
        const rx = 1 + Math.round((W - 2) / 2) - 4;
        R(g, rx, 3, 8, d - 4, rc.d);
        R(g, rx + 1, 3, 6, d - 4, rc.m);
        R(g, rx + 1, 3, 1, d - 4, rc.h);
        for (let y = 5; y < d - 3; y += 4) P(g, rx + 4, y, GOLD.m);
      }
    }
  }

  function roundTable(g, v, W, H, st, o) {
    const wd = o.wood;
    // pedestal and feet
    R(g, 6, 11, 4, 9, OL);
    R(g, 7, 11, 2, 8, wd.m);
    R(g, 7, 11, 1, 8, wd.l);
    ellipseOutlined(g, 3, 19, 10, 5, wd.m, OL);
    R(g, 5, 20, 5, 1, wd.l);
    // top
    ellipseOutlined(g, 0, 1, 16, 13, wd.m, OL);
    ellipseBox(g, 1, 2, 14, 9, wd.l);
    ellipseBox(g, 3, 3, 7, 3, mix(wd.l, wd.h, 0.6));
    R(g, 5, 7, 6, 1, mix(wd.l, wd.m, 0.5));
  }

  function desk(g, v, W, H, st, o) {
    const wd = o.wood,
      up = o.up,
      d = H - up;
    if (v === 'S') {
      box(g, 0, 0, W, d, up, wd, 21);
      // blotter
      R(g, 3, 3, 13, 8, '#1e3a2a');
      R(g, 4, 4, 11, 6, '#2f5a40');
      R(g, 4, 4, 11, 1, '#46785a');
      R(g, 3, 3, 1, 8, '#7a5a30');
      // kneehole
      R(g, 3, d + 2, (W >> 1) - 4, up - 3, '#1e110a');
      R(g, 3, d + 2, (W >> 1) - 4, 1, '#3a2215');
      // drawers
      const dx = (W >> 1) + 1,
        dw = W - dx - 2;
      const n = 2,
        dh = Math.floor((up - 3) / n);
      for (let i = 0; i < n; i++) drawer(g, dx, d + 1 + i * dh, dw, dh, wd);
      R(g, 1, d + 1, 2, up - 2, wd.m);
    } else if (v === 'N') {
      box(g, 0, 0, W, d, up, wd, 21);
      backPanel(g, 1, d, W - 2, up - 1, wd, 4);
    } else {
      box(g, 0, 0, W, d, up, wd, 21, { vertical: true });
      R(g, 3, 3, 8, 12, '#1e3a2a');
      R(g, 4, 4, 6, 10, '#2f5a40');
      R(g, 4, 4, 6, 1, '#46785a');
      panel(g, 2, d + 1, W - 4, up - 3, wd);
    }
  }

  // -------------------------------------------------------------- storage
  const BOOK_COLS = ['#8c2a33', '#2d4478', '#335f3e', '#a8822a', '#5a3060', '#c8b48f', '#6b3d22', '#215e5a'];
  function books(g, x, y, w, h, seed) {
    const r = rng(seed);
    R(g, x, y, w, h, '#24140c');
    let bx = x;
    while (bx < x + w) {
      const bw = 2 + (r() < 0.3 ? 1 : 0);
      if (bx + bw > x + w) break;
      if (r() < 0.1) {
        bx += 2;
        continue;
      }
      const bh = h - Math.floor(r() * 3);
      const col = BOOK_COLS[Math.floor(r() * BOOK_COLS.length)];
      R(g, bx, y + h - bh, bw, bh, col);
      R(g, bx, y + h - bh, 1, bh, shade(col, 0.18));
      if (bh > 3) R(g, bx, y + h - bh + 1, bw, 1, r() < 0.5 ? GOLD.m : shade(col, -0.3));
      R(g, bx + bw - 1, y + h - bh, 1, bh, shade(col, -0.25));
      bx += bw;
    }
  }
  function bookshelf(g, v, W, H, st, o) {
    const wd = o.wood,
      up = o.up,
      dd = o.depth;
    if (v === 'S' || v === 'N') {
      const ty = H - up - dd;
      R(g, 0, ty, W, dd + up, OL);
      woodTop(g, 1, ty + 1, W - 2, dd - 1, wd, 3);
      R(g, 1, ty + 1, W - 2, 1, wd.h);
      const fy = H - up;
      if (v === 'N') {
        backPanel(g, 1, fy, W - 2, up - 1, wd, 9);
        return;
      }
      woodFace(g, 1, fy, W - 2, up - 1, wd, 8);
      // compartments
      const inner = up - 5;
      const shelves = Math.max(2, Math.round(inner / 8));
      const sh = Math.floor(inner / shelves);
      for (let i = 0; i < shelves; i++) {
        const sy = fy + 2 + i * sh;
        books(g, 3, sy, W - 6, sh - 1, o.seed + i * 13 + W);
        R(g, 2, sy + sh - 1, W - 4, 1, wd.l);
      }
      R(g, 1, fy + 1, 2, up - 3, wd.m);
      R(g, W - 3, fy + 1, 2, up - 3, wd.d);
      if (W >= 32) R(g, (W >> 1) - 1, fy + 2, 2, up - 5, wd.m);
      R(g, 1, H - 3, W - 2, 2, wd.d);
    } else {
      // facing west: shallow case along the right edge, full length
      const bw = dd + 1,
        bx = W - bw;
      const ty = H - up - (H - up);
      R(g, bx, ty, bw, H - ty, OL);
      woodTop(g, bx + 1, ty + 1, bw - 2, H - up - 2, wd, 4, true);
      // book tops peeking along the open (west) edge
      const r = rng(o.seed);
      for (let y = ty + 2; y < H - up - 2; y++) P(g, bx + 1, y, BOOK_COLS[Math.floor(r() * BOOK_COLS.length)]);
      R(g, bx + 2, ty + 1, 1, H - up - 2, wd.d);
      woodFace(g, bx + 1, H - up, bw - 2, up - 1, wd, 5);
      panel(g, bx + 2, H - up + 2, bw - 4, up - 5, wd);
    }
  }

  function wardrobe(g, v, W, H, st, o) {
    const wd = o.wood,
      up = o.up,
      dd = o.depth;
    const ty = H - up - dd;
    if (v === 'S' || v === 'N') {
      R(g, 0, ty, W, dd + up, OL);
      woodTop(g, 1, ty + 1, W - 2, dd - 1, wd, 6);
      const fy = H - up;
      if (v === 'N') {
        backPanel(g, 1, fy, W - 2, up - 1, wd, 6);
        R(g, 1, fy, W - 2, 3, wd.l);
        return;
      }
      woodFace(g, 1, fy, W - 2, up - 1, wd, 3);
      // crown
      R(g, 1, fy, W - 2, 3, wd.l);
      R(g, 1, fy, W - 2, 1, wd.h);
      R(g, 1, fy + 3, W - 2, 1, wd.d);
      // doors
      const dw = (W - 4) >> 1;
      for (let i = 0; i < 2; i++) {
        const dx = 2 + i * dw;
        R(g, dx, fy + 4, dw, up - 9, wd.d);
        R(g, dx + 1, fy + 5, dw - 2, up - 11, wd.m);
        panel(g, dx + 2, fy + 6, dw - 4, 8, wd);
        panel(g, dx + 2, fy + 15, dw - 4, up - 22, wd);
      }
      knob(g, (W >> 1) - 3, fy + 14);
      knob(g, (W >> 1) + 1, fy + 14);
      // plinth
      R(g, 1, H - 5, W - 2, 1, wd.d);
      R(g, 1, H - 4, W - 2, 3, wd.m);
      R(g, 1, H - 4, W - 2, 1, wd.l);
      leg(g, 1, H - 2, 3, 2, wd);
      leg(g, W - 4, H - 2, 3, 2, wd);
    } else {
      const bw = dd + 2,
        bx = W - bw;
      R(g, bx, 0, bw, H, OL);
      woodTop(g, bx + 1, 1, bw - 2, H - up - 2, wd, 4, true);
      const fy = H - up;
      woodFace(g, bx + 1, fy, bw - 2, up - 1, wd, 3);
      R(g, bx + 1, fy, bw - 2, 3, wd.l);
      R(g, bx + 1, fy + 3, bw - 2, 1, wd.d);
      panel(g, bx + 2, fy + 5, bw - 4, up - 11, wd);
      R(g, bx + 1, H - 4, bw - 2, 3, wd.m);
      R(g, bx + 1, H - 4, bw - 2, 1, wd.l);
    }
  }

  function chest(g, v, W, H, st, o) {
    const wd = o.wood,
      up = o.up,
      dd = H - up;
    const ty = 1;
    R(g, 0, ty, W, H - ty, OL);
    // curved lid (top)
    const lidH = dd - ty;
    for (let j = 1; j < lidH; j++) {
      const t = j / lidH;
      const col = t < 0.25 ? wd.h : t < 0.6 ? wd.l : wd.m;
      R(g, 1, ty + j, W - 2, 1, col);
    }
    R(g, 1, ty + 1, W - 2, 1, mix(wd.h, '#fff', 0.15));
    // front
    woodFace(g, 1, dd, W - 2, up - 1, wd, 3);
    R(g, 1, dd, W - 2, 1, wd.d);
    // iron bands
    const bands = v === 'W' ? [2, W - 4] : [2, W - 4];
    for (const bx of bands) {
      R(g, bx, ty + 1, 2, H - ty - 2, IRON.m);
      R(g, bx, ty + 1, 1, H - ty - 2, IRON.h);
      P(g, bx, dd + 2, GOLD.h);
      P(g, bx, H - 3, GOLD.h);
    }
    R(g, 1, dd - 1, W - 2, 1, IRON.d);
    if (v === 'S') {
      // lock plate
      R(g, 6, dd - 1, 4, 5, OL);
      R(g, 7, dd, 2, 3, GOLD.m);
      P(g, 7, dd, GOLD.h);
      P(g, 8, dd + 2, '#2a1a12');
    } else if (v === 'W') {
      // side handle
      R(g, 6, dd + 2, 4, 1, IRON.d);
      R(g, 6, dd + 3, 1, 2, IRON.m);
      R(g, 9, dd + 3, 1, 2, IRON.m);
      R(g, 6, dd + 5, 4, 1, IRON.h);
    } else {
      R(g, 5, dd + 2, 6, 1, IRON.d);
      P(g, 5, dd + 3, IRON.m);
      P(g, 10, dd + 3, IRON.m);
    }
    R(g, 1, H - 2, W - 2, 1, wd.d);
  }

  function cabinet(g, v, W, H, st, o) {
    const wd = o.wood,
      up = o.up,
      dd = o.depth;
    const ty = H - up - dd;
    const fy = H - up;
    if (v === 'W') {
      const bw = dd + 2,
        bx = W - bw;
      R(g, bx, ty < 0 ? 0 : 0, bw, H, OL);
      woodTop(g, bx + 1, 1, bw - 2, fy - 2, wd, 4, true);
      woodFace(g, bx + 1, fy, bw - 2, up - 1, wd, 3);
      panel(g, bx + 2, fy + 2, bw - 4, up - 6, wd);
      leg(g, bx + 1, H - 2, 2, 2, wd);
      leg(g, W - 3, H - 2, 2, 2, wd);
      return;
    }
    R(g, 0, ty, W, dd + up - 1, OL);
    woodTop(g, 1, ty + 1, W - 2, dd - 1, wd, 2);
    if (v === 'N') {
      backPanel(g, 1, fy, W - 2, up - 3, wd, 4);
    } else {
      woodFace(g, 1, fy, W - 2, up - 3, wd, 6);
      if (W >= 32) {
        const n = 2,
          dw = Math.floor((W - 4) / n);
        for (let i = 0; i < n; i++) drawer(g, 2 + i * dw, fy + 1, dw, 4, wd);
        for (let i = 0; i < n; i++) {
          const dx = 2 + i * dw;
          R(g, dx, fy + 5, dw, up - 9, wd.d);
          panel(g, dx + 1, fy + 6, dw - 2, up - 11, wd);
          knob(g, i === 0 ? dx + dw - 4 : dx + 2, fy + 8);
        }
      } else {
        drawer(g, 2, fy + 1, W - 4, 5, wd);
        R(g, 2, fy + 6, W - 4, up - 10, wd.d);
        panel(g, 3, fy + 7, W - 6, up - 12, wd);
      }
    }
    leg(g, 1, H - 3, 3, 3, wd);
    leg(g, W - 4, H - 3, 3, 3, wd);
  }

  function barrel(g, v, W, H, st, o) {
    const wd = o.wood;
    // body
    R(g, 1, 5, 14, H - 6, OL);
    for (let x = 2; x < 14; x++) {
      const t = (x - 2) / 11;
      const col = t < 0.2 ? wd.l : t < 0.6 ? wd.m : wd.d;
      R(g, x, 6, 1, H - 8, col);
    }
    for (let x = 4; x < 14; x += 3) R(g, x, 9, 1, H - 11, mix(wd.d, OL, 0.4));
    P(g, 0, 9, OL);
    P(g, 15, 9, OL);
    R(g, 0, 9, 1, H - 13, OL);
    R(g, 15, 9, 1, H - 13, OL);
    for (const hy of [9, H - 6]) {
      R(g, 1, hy, 14, 2, IRON.m);
      R(g, 1, hy, 14, 1, IRON.h);
      R(g, 12, hy, 3, 2, IRON.d);
    }
    // lid
    ellipseOutlined(g, 1, 1, 14, 9, wd.m, OL);
    ellipseBox(g, 2, 2, 12, 6, wd.l);
    R(g, 5, 2, 1, 6, wd.m);
    R(g, 10, 2, 1, 6, wd.m);
    ellipseBox(g, 3, 2, 5, 2, wd.h);
  }

  function grandfatherClock(g, v, W, H, st, o) {
    const wd = o.wood,
      up = o.up;
    const bx = 2,
      bw = 12;
    // top of case
    R(g, bx, H - up - 6, bw, up + 6, OL);
    woodTop(g, bx + 1, H - up - 5, bw - 2, 4, wd, 3);
    const fy = H - up - 1;
    woodFace(g, bx + 1, fy, bw - 2, up, wd, 5);
    // bonnet crest
    R(g, bx + 1, fy, bw - 2, 2, wd.l);
    R(g, bx + 3, H - up - 8, bw - 6, 3, OL);
    R(g, bx + 4, H - up - 7, bw - 8, 1, GOLD.m);
    // dial
    ellipseOutlined(g, bx + 2, fy + 3, 8, 8, '#efe3c4', GOLD.d);
    P(g, bx + 5, fy + 5, OL);
    P(g, bx + 5, fy + 6, OL);
    P(g, bx + 6, fy + 7, OL);
    P(g, bx + 7, fy + 7, OL);
    P(g, bx + 3, fy + 5, '#c8b48f');
    // pendulum window
    const py = fy + 12,
      ph = up - 17;
    R(g, bx + 3, py, 6, ph, OL);
    R(g, bx + 4, py + 1, 4, ph - 2, '#2a1c18');
    const sw = [0, 1, 0, -1][(st.frame || 0) % 4];
    R(g, bx + 5 + sw, py + 1, 1, ph - 5, GOLD.d);
    R(g, bx + 4 + sw, py + ph - 5, 3, 3, GOLD.m);
    P(g, bx + 4 + sw, py + ph - 5, GOLD.h);
    P(g, bx + 4, py + 1, 'rgba(255,255,255,0.25)');
    // base
    R(g, bx, H - 4, bw, 4, OL);
    R(g, bx + 1, H - 4, bw - 2, 3, wd.m);
    R(g, bx + 1, H - 4, bw - 2, 1, wd.l);
  }

  HS.FurnitureArt = HS.FurnitureArt || {};
  Object.assign(HS.FurnitureArt, {
    _lib: { WOOD, FAB, GOLD, IRON, OL, woodTop, woodFace, box, knob, panel, drawer, leg, backPanel, books },
    bed,
    sofa,
    chair,
    stool,
    beanBag,
    table,
    roundTable,
    desk,
    bookshelf,
    wardrobe,
    chest,
    cabinet,
    barrel,
    grandfatherClock,
  });
})(window.HS);
