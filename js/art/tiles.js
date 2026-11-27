/*
 * Procedural room-shell art: flooring, wallpaper, wall caps, corner posts and
 * skirting boards. Generates one fully-filled background canvas for the room.
 */
(function (HS) {
  'use strict';
  const { canvas, rng, mix, shade, R, P } = HS.Pix;
  const C = HS.Config;

  // ---------------------------------------------------------------- floors
  const FLOORS = [
    { id: 'oak', name: 'Honey Oak Planks' },
    { id: 'walnut', name: 'Walnut Boards' },
    { id: 'parquet', name: 'Basketweave Parquet' },
    { id: 'flagstone', name: 'Hearth Flagstone' },
    { id: 'checker', name: 'Terracotta Checker' },
    { id: 'carpet', name: 'Royal Carpet' },
  ];

  function planks(g, W, H, seed, pal, ph) {
    const r = rng(seed);
    for (let row = 0; row * ph < H; row++) {
      const y = row * ph;
      let x = -Math.floor(r() * 44);
      while (x < W) {
        const len = 26 + Math.floor(r() * 40);
        const base = mix(pal.m, r() < 0.5 ? pal.l : pal.d, r() * 0.5);
        R(g, x, y, len, ph, base);
        R(g, x, y, len, 1, shade(base, 0.12));
        R(g, x, y + ph - 2, len, 1, shade(base, -0.08));
        R(g, x, y + ph - 1, len, 1, pal.seam);
        for (let k = 0; k < 5; k++) {
          const gy = y + 1 + Math.floor(r() * (ph - 3));
          const gx = x + Math.floor(r() * len);
          const gl = 3 + Math.floor(r() * 14);
          R(g, gx, gy, Math.min(gl, x + len - gx - 1), 1, shade(base, r() < 0.55 ? -0.1 : 0.07));
        }
        if (r() < 0.3) {
          const kx = x + 4 + Math.floor(r() * Math.max(1, len - 8));
          const ky = y + 2 + Math.floor(r() * (ph - 4));
          P(g, kx, ky, shade(base, -0.3));
          P(g, kx + 1, ky, shade(base, -0.18));
          P(g, kx - 1, ky, shade(base, -0.1));
        }
        R(g, x + len - 1, y, 1, ph - 1, pal.seam);
        P(g, x + len - 2, y + 1, shade(base, -0.12));
        // nail heads
        if (r() < 0.6) {
          P(g, x + 2, y + ((ph / 2) | 0), shade(base, -0.28));
          P(g, x + len - 4, y + ((ph / 2) | 0), shade(base, -0.28));
        }
        x += len;
      }
    }
  }

  const FLOOR_DRAW = {
    oak(g, W, H) {
      planks(g, W, H, 11, { d: '#8a5a2e', m: '#a66f3a', l: '#c48a4c', seam: '#5a3618' }, 8);
    },
    walnut(g, W, H) {
      // vertical boards: draw rotated
      g.save();
      g.translate(W, 0);
      g.rotate(Math.PI / 2);
      planks(g, H, W, 29, { d: '#4a2b19', m: '#5e3a22', l: '#74492b', seam: '#2c180d' }, 8);
      g.restore();
    },
    parquet(g, W, H) {
      const r = rng(7);
      const pal = ['#9b6436', '#a96f3d', '#8d5a31', '#b47a45'];
      for (let by = 0; by < H; by += 16)
        for (let bx = 0; bx < W; bx += 16) {
          const vert = ((bx + by) / 16) % 2 === 0;
          for (let s = 0; s < 4; s++) {
            const base = pal[Math.floor(r() * pal.length)];
            const sx = vert ? bx + s * 4 : bx,
              sy = vert ? by : by + s * 4;
            const sw = vert ? 4 : 16,
              sh = vert ? 16 : 4;
            R(g, sx, sy, sw, sh, base);
            if (vert) {
              R(g, sx, sy, 1, sh, shade(base, 0.12));
              R(g, sx + 3, sy, 1, sh, shade(base, -0.22));
              for (let k = 0; k < 3; k++) P(g, sx + 1 + Math.floor(r() * 2), sy + Math.floor(r() * 16), shade(base, -0.1));
            } else {
              R(g, sx, sy, sw, 1, shade(base, 0.12));
              R(g, sx, sy + 3, sw, 1, shade(base, -0.22));
              for (let k = 0; k < 3; k++) P(g, sx + Math.floor(r() * 16), sy + 1 + Math.floor(r() * 2), shade(base, -0.1));
            }
          }
          R(g, bx, by + 15, 16, 1, '#5a3519');
          R(g, bx + 15, by, 1, 16, '#5a3519');
        }
    },
    flagstone(g, W, H) {
      const r = rng(5);
      R(g, 0, 0, W, H, '#3b332e');
      const stones = ['#8b7f70', '#958877', '#7f7466', '#9c8f7b', '#867a69'];
      let y = 0,
        rowi = 0;
      while (y < H) {
        const rh = [12, 16, 14, 18][rowi++ % 4];
        let x = -Math.floor(r() * 10);
        while (x < W) {
          const w = 14 + Math.floor(r() * 16);
          const base = stones[Math.floor(r() * stones.length)];
          const sx = x + 1,
            sy = y + 1,
            sw = w - 1,
            sh = rh - 1;
          R(g, sx, sy, sw, sh, base);
          // bevel
          R(g, sx, sy, sw, 1, shade(base, 0.16));
          R(g, sx, sy, 1, sh, shade(base, 0.1));
          R(g, sx, sy + sh - 1, sw, 1, shade(base, -0.22));
          R(g, sx + sw - 1, sy, 1, sh, shade(base, -0.16));
          // cut corners
          P(g, sx, sy, '#3b332e');
          P(g, sx + sw - 1, sy + sh - 1, '#3b332e');
          // speckle / wear
          for (let k = 0; k < (sw * sh) / 14; k++)
            P(g, sx + 1 + Math.floor(r() * (sw - 2)), sy + 1 + Math.floor(r() * (sh - 2)), shade(base, r() < 0.5 ? -0.09 : 0.07));
          if (r() < 0.18) {
            // hairline crack
            let cx = sx + 3 + Math.floor(r() * (sw - 6)),
              cy = sy + 2;
            for (let k = 0; k < sh - 4; k++) {
              P(g, cx, cy + k, shade(base, -0.3));
              if (r() < 0.4) cx += r() < 0.5 ? -1 : 1;
            }
          }
          x += w;
        }
        y += rh;
      }
    },
    checker(g, W, H) {
      const r = rng(17);
      for (let y = 0; y < H; y += 16)
        for (let x = 0; x < W; x += 16) {
          const dark = ((x + y) / 16) % 2 === 1;
          const base = dark ? mix('#a3553a', '#b5643f', r()) : mix('#e8d6b3', '#efe0c2', r());
          R(g, x, y, 16, 16, '#6d4a36');
          R(g, x + 1, y + 1, 15, 15, base);
          R(g, x + 1, y + 1, 15, 1, shade(base, 0.14));
          R(g, x + 1, y + 1, 1, 15, shade(base, 0.08));
          R(g, x + 1, y + 15, 15, 1, shade(base, -0.14));
          R(g, x + 15, y + 1, 1, 15, shade(base, -0.1));
          // glaze sheen
          P(g, x + 4, y + 3, shade(base, 0.25));
          P(g, x + 3, y + 4, shade(base, 0.18));
          P(g, x + 5, y + 3, shade(base, 0.12));
          for (let k = 0; k < 6; k++) P(g, x + 2 + Math.floor(r() * 12), y + 2 + Math.floor(r() * 12), shade(base, -0.06));
        }
    },
    carpet(g, W, H) {
      const r = rng(23);
      const base = '#7a2632';
      for (let y = 0; y < H; y++)
        for (let x = 0; x < W; x++) {
          const k = (x + y * 2) % 4 === 0 ? -0.06 : (x * 7 + y * 3) % 5 === 0 ? 0.04 : 0;
          P(g, x, y, k ? shade(base, k + (r() - 0.5) * 0.03) : base);
        }
      // lattice of small medallions
      for (let y = 8; y < H; y += 16)
        for (let x = 8; x < W; x += 16) {
          const ox = (y / 16) % 2 < 1 ? 0 : 0;
          const cx = x + ox,
            cy = y;
          P(g, cx, cy, '#d9b25a');
          P(g, cx - 1, cy, '#a4402f');
          P(g, cx + 1, cy, '#a4402f');
          P(g, cx, cy - 1, '#a4402f');
          P(g, cx, cy + 1, '#a4402f');
          P(g, cx - 2, cy, '#5c1a24');
          P(g, cx + 2, cy, '#5c1a24');
          P(g, cx, cy - 2, '#5c1a24');
          P(g, cx, cy + 2, '#5c1a24');
        }
      for (let y = 0; y < H; y += 16)
        for (let x = 0; x < W; x += 16) {
          P(g, x, y, '#b98a3e');
        }
      // border band hugging the walls
      const band = (i, c) => {
        R(g, i, i, W - i * 2, 1, c);
        R(g, i, H - 1 - i, W - i * 2, 1, c);
        R(g, i, i, 1, H - i * 2, c);
        R(g, W - 1 - i, i, 1, H - i * 2, c);
      };
      band(2, '#c79a45');
      band(3, '#5c1a24');
      band(4, '#5c1a24');
      band(5, '#c79a45');
      for (let x = 7; x < W - 6; x += 4) {
        P(g, x, 3, '#d9b25a');
        P(g, x, H - 4, '#d9b25a');
      }
      for (let y = 7; y < H - 6; y += 4) {
        P(g, 3, y, '#d9b25a');
        P(g, W - 4, y, '#d9b25a');
      }
    },
  };

  // -------------------------------------------------------------- wallpapers
  const WALLPAPERS = [
    { id: 'cream_damask', name: 'Cream Damask' },
    { id: 'sage_stripe', name: 'Sage Stripe' },
    { id: 'burgundy_lattice', name: 'Burgundy Lattice' },
    { id: 'midnight_stars', name: 'Midnight Stars' },
    { id: 'oak_wainscot', name: 'Oak Wainscot' },
    { id: 'stone_brick', name: 'Keep Stone' },
    { id: 'rose_floral', name: 'Rose Garden' },
  ];

  const DAMASK = ['...a...', '..aba..', '.a.b.a.', 'abbcbba', '.a.b.a.', '..aba..', '...a...', '...a...', '..a.a..'];
  const FLOWER = ['.p.', 'pcp', '.p.'];

  const WALL_DRAW = {
    cream_damask(g, W, H) {
      const r = rng(3);
      R(g, 0, 0, W, H, '#e6d3ab');
      for (let y = 0; y < H; y++)
        for (let x = 0; x < W; x++) if (r() < 0.06) P(g, x, y, r() < 0.5 ? '#dcc79d' : '#eedfbe');
      const pal = { a: '#d0b783', b: '#c4a56e', c: '#b48f55' };
      for (let row = 0, y = 1; y < H; row++, y += 12)
        for (let x = row % 2 ? 4 : -4; x < W; x += 16) HS.Pix.drawMap(g, DAMASK, pal, x, y);
    },
    sage_stripe(g, W, H) {
      for (let x = 0; x < W; x++) {
        const m = x % 16;
        let c = '#7f9872';
        if (m <= 6) c = '#93ab83';
        else if (m === 7 || m === 9) c = '#6a825f';
        else if (m === 8) c = '#c8a75a';
        R(g, x, 0, 1, H, c);
      }
      const r = rng(9);
      for (let x = 12; x < W; x += 16)
        for (let y = 3; y < H; y += 8) {
          P(g, x, y, '#5e7a55');
          P(g, x + 1, y - 1, '#5e7a55');
          P(g, x - 1, y + 1, '#6f8c63');
        }
      for (let i = 0; i < W * H * 0.04; i++) P(g, Math.floor(r() * W), Math.floor(r() * H), 'rgba(255,255,240,0.08)');
    },
    burgundy_lattice(g, W, H) {
      R(g, 0, 0, W, H, '#6b2230');
      for (let y = 0; y < H; y++)
        for (let x = 0; x < W; x++) {
          const a = (x + y) % 12 === 0,
            b = (x - y + 240) % 12 === 0;
          if (a && b) P(g, x, y, '#e2bb62');
          else if (a || b) P(g, x, y, '#9d763a');
          else if ((x + y + 6) % 12 === 0 && (x - y + 246) % 12 === 0) {
            P(g, x, y, '#86303f');
          }
        }
      for (let y = 0; y < H; y++)
        for (let x = 0; x < W; x++) if ((x + 6) % 12 === 0 && y % 12 === 0) P(g, x, y, '#8e3646');
    },
    midnight_stars(g, W, H) {
      for (let y = 0; y < H; y++) R(g, 0, y, W, 1, mix('#1d2446', '#2e386a', y / H));
      const r = rng(41);
      for (let i = 0; i < 40; i++) {
        const x = Math.floor(r() * W),
          y = Math.floor(r() * (H - 2)) + 1;
        if (i % 9 === 0) {
          // crescent moon
          P(g, x, y - 1, '#f0dc9a');
          P(g, x - 1, y, '#f0dc9a');
          P(g, x - 1, y + 1, '#e8cf82');
          P(g, x, y + 2, '#d8bb6a');
        } else if (i % 3 === 0) {
          P(g, x, y, '#f6e7b0');
          P(g, x - 1, y, '#a9a36f');
          P(g, x + 1, y, '#a9a36f');
          P(g, x, y - 1, '#a9a36f');
          P(g, x, y + 1, '#a9a36f');
        } else P(g, x, y, r() < 0.5 ? '#8f96c8' : '#c9c4a0');
      }
    },
    oak_wainscot(g, W, H) {
      const r = rng(13);
      const split = 14;
      R(g, 0, 0, W, split, '#dccbad');
      for (let y = 0; y < split; y++)
        for (let x = 0; x < W; x++) if (r() < 0.12) P(g, x, y, r() < 0.5 ? '#d2bf9e' : '#e5d7bc');
      // chair rail
      R(g, 0, split, W, 1, '#3b2414');
      R(g, 0, split + 1, W, 1, '#b07a44');
      R(g, 0, split + 2, W, 1, '#8a5a30');
      R(g, 0, split + 3, W, 1, '#4d2f1a');
      // panels
      const py = split + 4,
        ph = H - py;
      R(g, 0, py, W, ph, '#7a4d2a');
      for (let x = 2; x < W; x += 16) {
        R(g, x, py + 2, 12, ph - 3, '#5a361d');
        R(g, x + 1, py + 3, 10, ph - 5, '#8d5b32');
        R(g, x + 1, py + 3, 10, 1, '#a46e3e');
        R(g, x + 1, py + 3, 1, ph - 5, '#9a6638');
        for (let k = 0; k < 3; k++) R(g, x + 3 + Math.floor(r() * 6), py + 5 + Math.floor(r() * (ph - 8)), 3, 1, '#80512d');
      }
    },
    stone_brick(g, W, H) {
      const r = rng(31);
      R(g, 0, 0, W, H, '#4a3f38');
      for (let row = 0, y = 0; y < H; row++, y += 8) {
        for (let x = row % 2 ? -8 : 0; x < W; x += 16) {
          const base = mix('#a0907c', '#8a7b6a', r());
          R(g, x + 1, y + 1, 15, 7, base);
          R(g, x + 1, y + 1, 15, 1, shade(base, 0.16));
          R(g, x + 1, y + 7, 15, 1, shade(base, -0.2));
          R(g, x + 15, y + 1, 1, 7, shade(base, -0.14));
          for (let k = 0; k < 6; k++) P(g, x + 2 + Math.floor(r() * 12), y + 2 + Math.floor(r() * 5), shade(base, r() < 0.5 ? -0.1 : 0.06));
        }
      }
    },
    rose_floral(g, W, H) {
      const r = rng(19);
      R(g, 0, 0, W, H, '#c99894');
      for (let y = 0; y < H; y++)
        for (let x = 0; x < W; x++) if (r() < 0.05) P(g, x, y, '#bf8d89');
      for (let row = 0, y = 2; y < H; row++, y += 9)
        for (let x = row % 2 ? 7 : 1; x < W; x += 12) {
          HS.Pix.drawMap(g, FLOWER, { p: '#f1dccb', c: '#d8a648' }, x, y);
          P(g, x + 3, y + 3, '#6f8a5a');
          P(g, x + 4, y + 2, '#86a26c');
          P(g, x - 1, y + 3, '#6f8a5a');
        }
    },
  };

  // ------------------------------------------------------------ room shell
  const WALLTOP = { o: '#22150e', d: '#3a271c', m: '#523829', l: '#6b4c37', h: '#87654a' };

  function capStrip(g, x, y, w, h, horizontal) {
    R(g, x, y, w, h, WALLTOP.m);
    // stone/timber texture on the cap
    const r = rng(x * 31 + y * 17 + w);
    if (horizontal) {
      R(g, x, y, w, 1, WALLTOP.o);
      R(g, x, y + 1, w, 1, WALLTOP.h);
      R(g, x, y + h - 2, w, 1, WALLTOP.d);
      R(g, x, y + h - 1, w, 1, WALLTOP.o);
      for (let i = x + 4 + Math.floor(r() * 6); i < x + w; i += 12 + Math.floor(r() * 10)) {
        R(g, i, y + 2, 1, h - 4, WALLTOP.d);
        P(g, i + 1, y + 2, WALLTOP.l);
      }
    } else {
      R(g, x, y, 1, h, WALLTOP.o);
      R(g, x + 1, y, 1, h, WALLTOP.h);
      R(g, x + w - 2, y, 1, h, WALLTOP.d);
      R(g, x + w - 1, y, 1, h, WALLTOP.o);
      for (let i = y + 4 + Math.floor(r() * 6); i < y + h; i += 12 + Math.floor(r() * 10)) {
        R(g, x + 2, i, w - 4, 1, WALLTOP.d);
        P(g, x + 2, i + 1, WALLTOP.l);
      }
    }
    for (let k = 0; k < (w * h) / 10; k++) {
      const px = x + 2 + Math.floor(r() * Math.max(1, w - 4)),
        py = y + 2 + Math.floor(r() * Math.max(1, h - 4));
      P(g, px, py, r() < 0.5 ? WALLTOP.l : WALLTOP.d);
    }
  }

  function cornerPost(g, x, y, w, h) {
    R(g, x, y, w, h, WALLTOP.o);
    R(g, x + 1, y + 1, w - 2, h - 2, '#6e5544');
    R(g, x + 1, y + 1, w - 2, 1, '#93775f');
    R(g, x + 1, y + 1, 1, h - 2, '#85694f');
    R(g, x + 1, y + h - 2, w - 2, 1, '#4a382c');
    R(g, x + w - 2, y + 1, 1, h - 2, '#54402f');
    // brass stud
    const cx = x + (w >> 1) - 1,
      cy = y + (h >> 1) - 1;
    R(g, cx, cy, 2, 2, '#c89a45');
    P(g, cx, cy, '#f0d07a');
    P(g, cx + 1, cy + 1, '#8a6427');
  }

  function buildRoom(wallpaperId, floorId) {
    const { c, g } = canvas(C.WORLD_W, C.WORLD_H);
    const fx = C.FLOOR_X,
      fy = C.FLOOR_Y,
      fw = C.FLOOR_W,
      fh = C.FLOOR_H;

    // Floor
    const fl = canvas(fw, fh);
    (FLOOR_DRAW[floorId] || FLOOR_DRAW.oak)(fl.g, fw, fh);
    g.drawImage(fl.c, fx, fy);

    // Ambient occlusion on the floor along the walls.
    const ao = [
      [0, 'rgba(20,10,5,0.42)'],
      [1, 'rgba(20,10,5,0.30)'],
      [2, 'rgba(20,10,5,0.18)'],
      [3, 'rgba(20,10,5,0.10)'],
      [4, 'rgba(20,10,5,0.05)'],
    ];
    for (const [i, col] of ao) R(g, fx, fy + i, fw, 1, col);
    for (const [i, col] of ao.slice(0, 3)) {
      R(g, fx + i, fy, 1, fh, col);
      R(g, fx + fw - 1 - i, fy, 1, fh, col);
    }
    R(g, fx, fy + fh - 1, fw, 1, 'rgba(20,10,5,0.25)');

    // Back wall face
    const wy = C.WALL_FACE_Y;
    const wpH = C.WALL_FACE - C.CROWN_H - C.SKIRTING_H;
    const wp = canvas(fw, wpH);
    (WALL_DRAW[wallpaperId] || WALL_DRAW.cream_damask)(wp.g, fw, wpH);
    g.drawImage(wp.c, fx, wy + C.CROWN_H);
    // depth shading on wallpaper: darker under crown and toward corners
    for (let i = 0; i < 5; i++) R(g, fx, wy + C.CROWN_H + i, fw, 1, `rgba(25,12,6,${0.28 - i * 0.055})`);
    for (let i = 0; i < 3; i++) {
      R(g, fx + i, wy + C.CROWN_H, 1, wpH, `rgba(25,12,6,${0.3 - i * 0.1})`);
      R(g, fx + fw - 1 - i, wy + C.CROWN_H, 1, wpH, `rgba(25,12,6,${0.3 - i * 0.1})`);
    }
    // crown moulding
    R(g, fx, wy, fw, 1, '#3a2416');
    R(g, fx, wy + 1, fw, 1, '#a8743f');
    R(g, fx, wy + 2, fw, 1, '#6e4524');
    // skirting board
    const sy = wy + C.WALL_FACE - C.SKIRTING_H;
    R(g, fx, sy, fw, 1, '#2e1b10');
    R(g, fx, sy + 1, fw, 1, '#c08a50');
    R(g, fx, sy + 2, fw, 1, '#8f5d32');
    R(g, fx, sy + 3, fw, 2, '#7a4c28');
    R(g, fx, sy + 5, fw, 1, '#3a2213');
    for (let x = fx + 9; x < fx + fw; x += 26) {
      R(g, x, sy + 2, 1, 3, '#5d391e');
    }

    // Side & front skirting (seen from above as a thin lip on the floor edge)
    R(g, fx, fy, 2, fh, '#7a4c28');
    R(g, fx + 1, fy, 1, fh, '#9c6a3a');
    R(g, fx + fw - 2, fy, 2, fh, '#6a4022');
    R(g, fx + fw - 2, fy, 1, fh, '#8f5d32');
    R(g, fx, fy + fh - 2, fw, 2, '#6a4022');
    R(g, fx, fy + fh - 2, fw, 1, '#8f5d32');
    // shadow the side skirting casts onto the floor
    R(g, fx + 2, fy, 1, fh - 2, 'rgba(20,10,5,0.28)');
    R(g, fx + fw - 3, fy, 1, fh - 2, 'rgba(20,10,5,0.28)');

    // Wall caps
    capStrip(g, 0, 0, C.WORLD_W, C.WALL_CAP, true);
    capStrip(g, 0, 0, C.WALL_SIDE, C.WORLD_H, false);
    capStrip(g, C.WORLD_W - C.WALL_SIDE, 0, C.WALL_SIDE, C.WORLD_H, false);
    const by = fy + fh;
    capStrip(g, 0, by, C.WORLD_W, C.WALL_BOTTOM - 3, true);
    // front wall outer face (gives the front wall some thickness)
    R(g, 0, C.WORLD_H - 3, C.WORLD_W, 3, '#2b1a11');
    R(g, 0, C.WORLD_H - 3, C.WORLD_W, 1, '#43291a');
    // where side caps meet the back wall face: inner bevel
    R(g, C.WALL_SIDE - 1, wy, 1, C.WALL_FACE, WALLTOP.o);
    R(g, C.WORLD_W - C.WALL_SIDE, wy, 1, C.WALL_FACE, WALLTOP.o);
    R(g, C.WALL_SIDE - 1, fy, 1, fh, WALLTOP.o);
    R(g, C.WORLD_W - C.WALL_SIDE, fy, 1, fh, WALLTOP.o);
    R(g, C.WALL_SIDE, wy - 1, fw, 1, WALLTOP.o);
    R(g, C.WALL_SIDE - 1, by, fw + 2, 1, WALLTOP.o);

    // Corner posts
    cornerPost(g, 0, 0, C.WALL_SIDE + 2, C.WALL_CAP + 2);
    cornerPost(g, C.WORLD_W - C.WALL_SIDE - 2, 0, C.WALL_SIDE + 2, C.WALL_CAP + 2);
    cornerPost(g, 0, by - 1, C.WALL_SIDE + 2, C.WALL_BOTTOM - 1);
    cornerPost(g, C.WORLD_W - C.WALL_SIDE - 2, by - 1, C.WALL_SIDE + 2, C.WALL_BOTTOM - 1);
    // Pilaster bases where the back wall meets the floor corners
    for (const x of [C.WALL_SIDE, C.WORLD_W - C.WALL_SIDE - 3]) {
      R(g, x, sy - 1, 3, C.SKIRTING_H + 1, '#5d391e');
      R(g, x, sy - 1, 3, 1, '#c08a50');
    }
    return c;
  }

  function floorPreview(id, size = 48) {
    const { c, g } = canvas(size, size);
    const big = canvas(64, 64);
    (FLOOR_DRAW[id] || FLOOR_DRAW.oak)(big.g, 64, 64);
    g.drawImage(big.c, 8, 8, size, size, 0, 0, size, size);
    return c;
  }
  function wallpaperPreview(id, w = 48, h = 40) {
    const { c, g } = canvas(w, h);
    const wpH = h - 7;
    const wp = canvas(w, wpH);
    (WALL_DRAW[id] || WALL_DRAW.cream_damask)(wp.g, w, wpH);
    g.drawImage(wp.c, 0, 2);
    R(g, 0, 0, w, 1, '#3a2416');
    R(g, 0, 1, w, 1, '#a8743f');
    for (let i = 0; i < 3; i++) R(g, 0, 2 + i, w, 1, `rgba(25,12,6,${0.25 - i * 0.07})`);
    const sy = h - 5;
    R(g, 0, sy, w, 1, '#2e1b10');
    R(g, 0, sy + 1, w, 1, '#c08a50');
    R(g, 0, sy + 2, w, 2, '#7a4c28');
    R(g, 0, sy + 4, w, 1, '#3a2213');
    return c;
  }

  HS.RoomArt = { FLOORS, WALLPAPERS, buildRoom, floorPreview, wallpaperPreview };
})(window.HS);
