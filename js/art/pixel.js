/*
 * Low-level pixel-art helpers used by every procedural art generator.
 */
(function (HS) {
  'use strict';

  function canvas(w, h) {
    const c = document.createElement('canvas');
    c.width = Math.max(1, w | 0);
    c.height = Math.max(1, h | 0);
    const g = c.getContext('2d');
    g.imageSmoothingEnabled = false;
    return { c, g };
  }

  // Deterministic PRNG so textures look identical on every load.
  function rng(seed) {
    let a = seed >>> 0;
    return function () {
      a |= 0;
      a = (a + 0x6d2b79f5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  const cache = new Map();
  function hex2rgb(hex) {
    let v = cache.get(hex);
    if (v) return v;
    let h = hex.replace('#', '');
    if (h.length === 3) h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2];
    const n = parseInt(h, 16);
    v = [(n >> 16) & 255, (n >> 8) & 255, n & 255];
    cache.set(hex, v);
    return v;
  }
  function rgb2hex(r, g, b) {
    const f = (x) => Math.max(0, Math.min(255, Math.round(x))).toString(16).padStart(2, '0');
    return '#' + f(r) + f(g) + f(b);
  }
  function mix(a, b, t) {
    const A = hex2rgb(a),
      B = hex2rgb(b);
    return rgb2hex(A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t, A[2] + (B[2] - A[2]) * t);
  }
  // t > 0 lightens toward a warm white, t < 0 darkens toward a warm black.
  function shade(hex, t) {
    return t >= 0 ? mix(hex, '#fff6e6', t) : mix(hex, '#1a0f0a', -t);
  }

  function R(g, x, y, w, h, c) {
    if (w <= 0 || h <= 0) return;
    g.fillStyle = c;
    g.fillRect(x | 0, y | 0, w | 0, h | 0);
  }
  function P(g, x, y, c) {
    g.fillStyle = c;
    g.fillRect(x | 0, y | 0, 1, 1);
  }

  // Filled ellipse made of whole pixels (integer scanlines).
  function ellipse(g, cx, cy, rx, ry, c) {
    g.fillStyle = c;
    for (let y = -ry; y <= ry; y++) {
      const t = 1 - (y * y) / ((ry + 0.5) * (ry + 0.5));
      if (t < 0) continue;
      const hw = Math.round(rx * Math.sqrt(t));
      g.fillRect(Math.round(cx - hw), Math.round(cy + y), hw * 2 + 1, 1);
    }
  }
  // Ellipse spanning an exact pixel box (x,y,w,h).
  function ellipseBox(g, x, y, w, h, c) {
    g.fillStyle = c;
    const cx = x + w / 2,
      cy = y + h / 2,
      rx = w / 2,
      ry = h / 2;
    for (let j = 0; j < h; j++) {
      const py = y + j + 0.5;
      const t = 1 - ((py - cy) * (py - cy)) / (ry * ry);
      if (t <= 0) continue;
      const hw = rx * Math.sqrt(t);
      const x0 = Math.round(cx - hw),
        x1 = Math.round(cx + hw);
      if (x1 > x0) g.fillRect(x0, y + j, x1 - x0, 1);
    }
  }
  // Draws an outlined ellipse box: outline colour then fill inset by one.
  function ellipseOutlined(g, x, y, w, h, fill, ol) {
    ellipseBox(g, x, y, w, h, ol);
    ellipseBox(g, x + 1, y + 1, w - 2, h - 2, fill);
  }

  // Rounded rectangle (corner cut of 1 or 2 pixels) – keeps pixel art crisp.
  function rrect(g, x, y, w, h, c, r = 1) {
    if (r <= 0) return R(g, x, y, w, h, c);
    R(g, x + r, y, w - 2 * r, h, c);
    R(g, x, y + r, w, h - 2 * r, c);
    if (r >= 2) {
      R(g, x + 1, y + 1, w - 2, h - 2, c);
    }
  }
  function rrectOutlined(g, x, y, w, h, fill, ol, r = 1) {
    rrect(g, x, y, w, h, ol, r);
    rrect(g, x + 1, y + 1, w - 2, h - 2, fill, Math.max(0, r - 1));
  }

  function flipH(src) {
    const { c, g } = canvas(src.width, src.height);
    g.translate(src.width, 0);
    g.scale(-1, 1);
    g.drawImage(src, 0, 0);
    return c;
  }

  // Draw a character map. `map` is an array of strings, `pal` maps chars to
  // colours; '.' and ' ' are transparent.
  function drawMap(g, map, pal, ox = 0, oy = 0) {
    for (let y = 0; y < map.length; y++) {
      const row = map[y];
      for (let x = 0; x < row.length; x++) {
        const ch = row[x];
        if (ch === '.' || ch === ' ') continue;
        const col = pal[ch];
        if (!col) continue;
        g.fillStyle = col;
        g.fillRect(ox + x, oy + y, 1, 1);
      }
    }
  }

  // Applies a 1px outline around every opaque pixel of a canvas (used for
  // complex silhouettes such as plants).
  function outlineCanvas(src, color) {
    const w = src.width,
      h = src.height;
    const sg = src.getContext('2d');
    const data = sg.getImageData(0, 0, w, h).data;
    const { c, g } = canvas(w, h);
    const [r, gg, b] = hex2rgb(color);
    const out = g.createImageData(w, h);
    const o = out.data;
    const A = (x, y) => (x < 0 || y < 0 || x >= w || y >= h ? 0 : data[(y * w + x) * 4 + 3]);
    for (let y = 0; y < h; y++)
      for (let x = 0; x < w; x++) {
        if (A(x, y) > 0) continue;
        if (A(x - 1, y) || A(x + 1, y) || A(x, y - 1) || A(x, y + 1)) {
          const i = (y * w + x) * 4;
          o[i] = r;
          o[i + 1] = gg;
          o[i + 2] = b;
          o[i + 3] = 255;
        }
      }
    g.putImageData(out, 0, 0);
    g.drawImage(src, 0, 0);
    return c;
  }

  HS.Pix = {
    canvas,
    rng,
    hex2rgb,
    rgb2hex,
    mix,
    shade,
    R,
    P,
    ellipse,
    ellipseBox,
    ellipseOutlined,
    rrect,
    rrectOutlined,
    flipH,
    drawMap,
    outlineCanvas,
    OUTLINE: '#2a1a12',
  };
})(window.HS);
