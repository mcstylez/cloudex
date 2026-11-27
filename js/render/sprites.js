/*
 * Sprite cache and world-space geometry for furniture. Every sprite is drawn
 * once per (item, orientation, on/off, animation frame) and reused.
 */
(function (HS) {
  'use strict';
  const C = HS.Config;
  const Cat = HS.Catalog;
  const { canvas, flipH, R } = HS.Pix;
  const T = C.TILE;

  const cache = new Map();
  const masks = new WeakMap();

  function view(def, dir) {
    if (def.rot === 1 || def.layer === 'wall') return { v: 'S', flip: false };
    if (def.rot === 2) return { v: dir % 2 ? 'W' : 'S', flip: false };
    return { v: ['S', 'W', 'N', 'W'][dir], flip: dir === 3 };
  }

  function spriteSize(def, dir) {
    if (def.layer === 'wall') return { W: def.wall.pxW, H: def.wall.pxH };
    const s = Cat.size(def, dir);
    return { W: s.w * T, H: s.h * T + (def.up || 0) };
  }

  function frameFor(def, lit, time) {
    if (!def.anim) return 0;
    if (def.toggle && !lit) return 0;
    return Math.floor(time * (def.animFps || 6)) % def.anim;
  }

  function get(def, dir, lit, frame) {
    const key = def.id + '|' + dir + '|' + (lit ? 1 : 0) + '|' + frame;
    let c = cache.get(key);
    if (c) return c;
    const { v, flip } = view(def, dir);
    const { W, H } = spriteSize(def, dir);
    const pad = def.pad || 0;
    const cv = canvas(W + pad * 2, H);
    cv.g.translate(pad, 0);
    def.art(cv.g, v, W, H, { on: !!lit, frame });
    c = flip ? flipH(cv.c) : cv.c;
    c._pad = pad;
    cache.set(key, c);
    return c;
  }

  function alphaMask(c) {
    let m = masks.get(c);
    if (m) return m;
    const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
    m = new Uint8Array(c.width * c.height);
    for (let i = 0; i < m.length; i++) m[i] = d[i * 4 + 3] > 20 ? 1 : 0;
    masks.set(c, m);
    return m;
  }

  // Lift (px) of a small item resting on a surface.
  function liftOf(room, it) {
    if (!it.host) return 0;
    const h = room.get(it.host);
    if (!h) return 0;
    const hd = Cat.get(h.id);
    return hd.surfaceH || 0;
  }

  // World-space draw information for one placed (or previewed) item.
  function placement(room, it, time, overrideLift) {
    const def = Cat.get(it.id);
    const lit = def.toggle ? it.lit !== false : true;
    const spr = get(def, it.dir || 0, lit, frameFor(def, lit, time));
    const pad = spr._pad || 0;
    if (def.layer === 'wall') {
      const x = C.FLOOR_X + it.x * T + Math.round((def.w * T - def.wall.pxW) / 2);
      const y = C.WALL_FACE_Y + def.wall.y;
      return { def, spr, x, y, sortY: -1000, w: spr.width, h: spr.height };
    }
    const s = Cat.size(def, it.dir || 0);
    const fx = C.FLOOR_X + it.x * T,
      fy = C.FLOOR_Y + it.y * T;
    const lift = overrideLift != null ? overrideLift : def.layer === 'small' ? liftOf(room, it) : 0;
    const bottom = fy + s.h * T - lift;
    let sortY = fy + s.h * T;
    if (def.layer === 'small' && it.host) {
      const h = room.get(it.host);
      if (h) {
        const hs = Cat.size(Cat.get(h.id), h.dir || 0);
        sortY = C.FLOOR_Y + (h.y + hs.h) * T + 0.5;
      }
    }
    if (def.layer === 'rug') sortY = -500;
    return { def, spr, x: fx - pad, y: bottom - spr.height, sortY, fx, fy, fw: s.w * T, fh: s.h * T, lift, w: spr.width, h: spr.height };
  }

  function lightPos(room, it) {
    const def = Cat.get(it.id);
    const L = def.light;
    if (!L) return null;
    if (def.layer === 'wall') {
      const x0 = C.FLOOR_X + it.x * T + Math.round((def.w * T - def.wall.pxW) / 2);
      if (L.floor) return { x: C.FLOOR_X + it.x * T + (def.w * T) / 2, y: C.FLOOR_Y + 14 };
      return { x: x0 + L.wx, y: C.WALL_FACE_Y + def.wall.y + L.wy };
    }
    const s = Cat.size(def, it.dir || 0);
    const lift = def.layer === 'small' ? liftOf(room, it) : 0;
    return { x: C.FLOOR_X + it.x * T + (s.w * T) / 2, y: C.FLOOR_Y + (it.y + s.h) * T - lift - L.up };
  }

  // Soft pixel shadow (two-tone rounded blob) for a footprint size in px.
  const shadowCache = new Map();
  function shadow(w, h) {
    const key = w + 'x' + h;
    let c = shadowCache.get(key);
    if (c) return c;
    const cv = canvas(w + 4, h + 4);
    const g = cv.g;
    HS.Pix.ellipseBox(g, 0, 0, w + 4, h + 4, 'rgba(25,12,6,0.16)');
    if (w > 6 && h > 4) {
      g.fillStyle = 'rgba(25,12,6,0.2)';
      HS.Pix.rrect(g, 2, 2, w, h, 'rgba(25,12,6,0.2)', 2);
    }
    c = cv.c;
    shadowCache.set(key, c);
    return c;
  }

  // Catalogue thumbnail: sprite fitted with integer scaling into a square.
  function thumb(def, size) {
    const spr = get(def, 0, true, 0);
    const cv = canvas(size, size);
    const s = Math.max(1, Math.floor(Math.min((size - 4) / spr.width, (size - 4) / spr.height)));
    const w = spr.width * s,
      h = spr.height * s;
    const x = Math.floor((size - w) / 2),
      y = Math.floor((size - h) / 2);
    // contact shadow
    if (def.layer !== 'wall' && def.layer !== 'rug') {
      cv.g.fillStyle = 'rgba(0,0,0,0.25)';
      HS.Pix.ellipseBox(cv.g, x + 2, y + h - 3 * s, w - 4, 4 * s, 'rgba(0,0,0,0.22)');
    }
    cv.g.drawImage(spr, x, y, w, h);
    return cv.c;
  }

  function clear() {
    cache.clear();
  }

  HS.Sprites = { get, view, spriteSize, frameFor, placement, lightPos, shadow, thumb, alphaMask, clear, R };
})(window.HS);
