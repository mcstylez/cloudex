/*
 * Renderer: draws the room, furniture and player with correct depth sorting,
 * applies lighting and the build-mode overlays. The whole world is scaled
 * uniformly (integer scale whenever it fits well) and centred; the camera
 * never moves.
 */
(function (HS) {
  'use strict';
  const C = HS.Config;
  const Cat = HS.Catalog;
  const T = C.TILE;
  const TOP_RESERVE = 58; // css px kept free for the top HUD
  const BOTTOM_RESERVE = 14;
  const SIDE_RESERVE = 12;

  const silhouettes = new WeakMap();
  function silhouette(spr, color) {
    let m = silhouettes.get(spr);
    if (!m) m = {};
    if (m[color]) return m[color];
    const cv = HS.Pix.canvas(spr.width, spr.height);
    cv.g.drawImage(spr, 0, 0);
    cv.g.globalCompositeOperation = 'source-in';
    cv.g.fillStyle = color;
    cv.g.fillRect(0, 0, spr.width, spr.height);
    m[color] = cv.c;
    silhouettes.set(spr, m);
    return cv.c;
  }
  const outlines = new WeakMap();
  function outline(spr) {
    let o = outlines.get(spr);
    if (o) return o;
    const w = spr.width + 2,
      h = spr.height + 2;
    const cv = HS.Pix.canvas(w, h);
    const sil = silhouette(spr, '#ffe7a0');
    for (const [dx, dy] of [
      [0, 1],
      [2, 1],
      [1, 0],
      [1, 2],
    ])
      cv.g.drawImage(sil, dx, dy);
    cv.g.globalCompositeOperation = 'destination-out';
    cv.g.drawImage(spr, 1, 1);
    outlines.set(spr, cv.c);
    return cv.c;
  }

  class Renderer {
    constructor(canvas) {
      this.canvas = canvas;
      this.ctx = canvas.getContext('2d');
      this.lighting = new HS.Lighting();
      this.roomCanvas = null;
      this.roomKey = '';
      this.scale = 1;
      this.ox = 0;
      this.oy = 0;
      this.dpr = 1;
      this.drawList = [];
      this.resize();
    }

    resize() {
      const dpr = Math.min(3, window.devicePixelRatio || 1);
      this.dpr = dpr;
      const cw = window.innerWidth,
        ch = window.innerHeight;
      this.canvas.width = Math.round(cw * dpr);
      this.canvas.height = Math.round(ch * dpr);
      this.canvas.style.width = cw + 'px';
      this.canvas.style.height = ch + 'px';
      const portrait = ch > cw * 1.1;
      const top = (portrait ? 72 : TOP_RESERVE) * dpr;
      const bottom = (portrait ? 92 : BOTTOM_RESERVE) * dpr;
      const side = SIDE_RESERVE * dpr;
      const aw = this.canvas.width - side * 2,
        ah = this.canvas.height - top - bottom;
      const fit = Math.max(0.5, Math.min(aw / C.WORLD_W, ah / C.WORLD_H));
      const fl = Math.floor(fit);
      // Prefer pixel-perfect integer scaling when it doesn't waste much room.
      const ce = Math.ceil(fit);
      const ceFits = ce * C.WORLD_W <= this.canvas.width - 8 * dpr && ce * C.WORLD_H <= this.canvas.height - 16 * dpr;
      if (ce <= fit * 1.06 && ceFits) this.scale = ce;
      else this.scale = fl >= 1 && fl >= fit * 0.84 ? fl : fit;
      this.pixelPerfect = Number.isInteger(this.scale);
      this.ox = Math.round((this.canvas.width - C.WORLD_W * this.scale) / 2);
      this.oy = Math.round(Math.max(4 * dpr, Math.min(top + (ah - C.WORLD_H * this.scale) / 2, this.canvas.height - C.WORLD_H * this.scale - 4 * dpr)));
      HS.events.emit('view:resized', this.viewRect());
    }
    viewRect() {
      const d = this.dpr;
      return { x: this.ox / d, y: this.oy / d, w: (C.WORLD_W * this.scale) / d, h: (C.WORLD_H * this.scale) / d, scale: this.scale / d };
    }
    clientToWorld(cx, cy) {
      return { x: (cx * this.dpr - this.ox) / this.scale, y: (cy * this.dpr - this.oy) / this.scale };
    }
    worldToClient(wx, wy) {
      return { x: (wx * this.scale + this.ox) / this.dpr, y: (wy * this.scale + this.oy) / this.dpr };
    }

    ensureRoom(room) {
      const key = room.wallpaper + '|' + room.floor;
      if (key !== this.roomKey) {
        this.roomCanvas = HS.RoomArt.buildRoom(room.wallpaper, room.floor);
        this.roomKey = key;
      }
    }

    snap(v) {
      return Math.round(v * this.scale) / this.scale;
    }

    // Builds the depth-sorted draw list (also used for mouse hit-testing).
    buildList(game, time) {
      const room = game.room;
      const list = [];
      for (const it of room.items) {
        const p = HS.Sprites.placement(room, it, time);
        p.it = it;
        list.push(p);
      }
      this.drawList = list;
      return list;
    }

    // Pixel-accurate pick of the topmost item under a world point.
    pick(wx, wy, filter) {
      const order = [...this.drawList].sort((a, b) => layerRank(b) - layerRank(a) || b.sortY - a.sortY);
      for (const p of order) {
        if (filter && !filter(p)) continue;
        const lx = Math.floor(wx - p.x),
          ly = Math.floor(wy - p.y);
        if (lx < 0 || ly < 0 || lx >= p.w || ly >= p.h) continue;
        const m = HS.Sprites.alphaMask(p.spr);
        if (m[ly * p.w + lx]) return p;
      }
      return null;
    }

    render(game, time) {
      const ctx = this.ctx;
      const room = game.room;
      const S = this.scale;
      this.ensureRoom(room);
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
      ctx.setTransform(S, 0, 0, S, this.ox, this.oy);
      ctx.imageSmoothingEnabled = false;

      // soft drop shadow of the whole room onto the backdrop
      ctx.save();
      ctx.shadowColor = 'rgba(0,0,0,0.55)';
      ctx.shadowBlur = 18 * this.dpr;
      ctx.shadowOffsetY = 4 * this.dpr;
      ctx.fillStyle = '#1a100a';
      ctx.fillRect(0, 0, C.WORLD_W, C.WORLD_H);
      ctx.restore();

      ctx.drawImage(this.roomCanvas, 0, 0);
      const list = this.buildList(game, time);
      const walls = list.filter((p) => p.def.layer === 'wall').sort((a, b) => a.x - b.x);
      const rugs = list.filter((p) => p.def.layer === 'rug');
      const objs = list.filter((p) => p.def.layer === 'floor' || p.def.layer === 'small');

      // wall decorations with a soft drop shadow onto the wallpaper
      for (const p of walls) {
        ctx.globalAlpha = 0.3;
        ctx.drawImage(silhouette(p.spr, '#1a0c06'), p.x + 1, p.y + 1);
        ctx.globalAlpha = 1;
        ctx.drawImage(p.spr, p.x, p.y);
      }
      for (const p of rugs) ctx.drawImage(p.spr, p.x, p.y);

      if (game.build.active) this.drawGrid(ctx, game);

      // shadows
      for (const p of objs) {
        if (p.def.layer === 'small') {
          if (p.it.host) continue;
          ctx.drawImage(HS.Sprites.shadow(10, 3), p.fx + 1, p.fy + T - 7);
          continue;
        }
        const sh = HS.Sprites.shadow(p.fw - 2, Math.max(4, p.fh - 6));
        ctx.drawImage(sh, p.fx - 1, p.fy + 3);
      }
      // player
      const pl = game.player;
      const pp = pl.pos;
      let px = C.FLOOR_X + pp.x * T,
        py = C.FLOOR_Y + (pp.y + 1) * T - 32;
      if (pl.bump > 0) {
        const d = { up: [0, -1], down: [0, 1], left: [-1, 0], right: [1, 0] }[pl.facing];
        const k = Math.sin((pl.bump / 0.12) * Math.PI) * 1;
        px += d[0] * k;
        py += d[1] * k;
      }
      px = this.snap(px);
      py = this.snap(py);
      ctx.drawImage(HS.Sprites.shadow(10, 3), px + 1, py + 32 - 5);
      const an = pl.animation();
      const playerSpr = HS.PlayerArt.get(pl.facing, an.anim, an.frame);

      const sorted = objs.map((p) => ({ p, y: p.sortY }));
      sorted.push({ player: true, y: C.FLOOR_Y + (pp.y + 1) * T + 0.25 });
      sorted.sort((a, b) => a.y - b.y);
      for (const s of sorted) {
        if (s.player) ctx.drawImage(playerSpr, px, py);
        else ctx.drawImage(s.p.spr, s.p.x, s.p.y);
      }

      // lighting
      this.lighting.render(room, time);
      this.lighting.composite(ctx, room);

      // overlays (unlit so they stay readable)
      if (game.build.active) this.drawBuildOverlay(ctx, game, time);
      else if (game.hoverUid) {
        const p = list.find((q) => q.it.uid === game.hoverUid);
        if (p) {
          ctx.globalAlpha = 0.7 + Math.sin(time * 6) * 0.2;
          ctx.drawImage(outline(p.spr), p.x - 1, p.y - 1);
          ctx.globalAlpha = 1;
        }
      }
    }

    drawGrid(ctx, game) {
      const S = this.scale;
      const lw = Math.max(1, Math.round(this.dpr)) / S;
      const X = C.FLOOR_X,
        Y = C.FLOOR_Y;
      // dark hairline + light hairline reads on both light and dark floors
      ctx.fillStyle = 'rgba(20,10,4,0.28)';
      for (let i = 1; i < C.COLS; i++) ctx.fillRect(X + i * T, Y, lw, C.FLOOR_H);
      for (let j = 1; j < C.ROWS; j++) ctx.fillRect(X, Y + j * T, C.FLOOR_W, lw);
      ctx.fillStyle = 'rgba(255,240,205,0.30)';
      for (let i = 1; i < C.COLS; i++) ctx.fillRect(X + i * T - lw, Y, lw, C.FLOOR_H);
      for (let j = 1; j < C.ROWS; j++) ctx.fillRect(X, Y + j * T - lw, C.FLOOR_W, lw);
      ctx.fillStyle = 'rgba(255,238,200,0.45)';
      ctx.fillRect(X, Y, C.FLOOR_W, lw);
      ctx.fillRect(X, Y + C.FLOOR_H - lw, C.FLOOR_W, lw);
      ctx.fillRect(X, Y, lw, C.FLOOR_H);
      ctx.fillRect(X + C.FLOOR_W - lw, Y, lw, C.FLOOR_H);
      const d = 3 * lw;
      ctx.fillStyle = 'rgba(255,238,200,0.55)';
      for (let i = 1; i < C.COLS; i++) for (let j = 1; j < C.ROWS; j++) ctx.fillRect(X + i * T - d / 2, Y + j * T - d / 2, d, d);
    }

    drawBuildOverlay(ctx, game, time) {
      const b = game.build;
      const lw = Math.max(1, Math.round(this.dpr)) / this.scale;
      // hovered placed item
      if (!b.held && b.hover) {
        const p = this.drawList.find((q) => q.it.uid === b.hover);
        if (p) {
          ctx.globalAlpha = 0.75 + Math.sin(time * 6) * 0.25;
          ctx.drawImage(outline(p.spr), p.x - 1, p.y - 1);
          ctx.globalAlpha = 1;
          this.footprint(ctx, game.room, p.it, 'rgba(255,220,120,0.18)', 'rgba(255,220,120,0.7)', lw);
        }
      }
      // held item preview
      const tgt = b.target;
      if (b.held && tgt) {
        const ok = tgt.ok;
        const fill = ok ? 'rgba(70,220,120,0.30)' : 'rgba(235,70,60,0.34)';
        const line = ok ? 'rgba(120,255,160,0.95)' : 'rgba(255,110,95,0.95)';
        const ghost = { id: b.held.def.id, x: tgt.x, y: tgt.y, dir: b.held.dir, lit: b.held.src ? b.held.src.lit : true, host: tgt.host || null };
        this.footprint(ctx, game.room, ghost, fill, line, lw);
        const lift = b.held.def.layer === 'small' && tgt.host ? Cat.get(game.room.get(tgt.host).id).surfaceH : 0;
        const p = HS.Sprites.placement(game.room, ghost, time, lift);
        ctx.globalAlpha = ok ? 0.78 : 0.55;
        ctx.drawImage(p.spr, p.x, p.y);
        if (!ok) {
          ctx.globalAlpha = 0.35;
          ctx.drawImage(silhouette(p.spr, '#ff3a2a'), p.x, p.y);
        }
        ctx.globalAlpha = 1;
        // children carried along
        for (const { child, dx, dy } of HS.Placement.childOffsets(b.held)) {
          const cdef = Cat.get(child.id);
          const host = Cat.get(b.held.def.id);
          const cp = HS.Sprites.placement(game.room, { ...child, x: tgt.x + dx, y: tgt.y + dy }, time, host.surfaceH || 0);
          ctx.globalAlpha = ok ? 0.78 : 0.5;
          ctx.drawImage(cp.spr, cp.x, cp.y);
          ctx.globalAlpha = 1;
          void cdef;
        }
      }
    }

    footprint(ctx, room, it, fill, line, lw) {
      const def = Cat.get(it.id);
      const s = Cat.size(def, it.dir || 0);
      let x, y, w, h;
      if (def.layer === 'wall') {
        x = C.FLOOR_X + it.x * T;
        y = C.WALL_FACE_Y + C.CROWN_H;
        w = s.w * T;
        h = C.WALL_FACE - C.CROWN_H - C.SKIRTING_H;
      } else {
        x = C.FLOOR_X + it.x * T;
        y = C.FLOOR_Y + it.y * T;
        w = s.w * T;
        h = s.h * T;
        // clip to the floor so out-of-bounds previews stay readable
        const x2 = Math.min(x + w, C.FLOOR_X + C.FLOOR_W),
          y2 = Math.min(y + h, C.FLOOR_Y + C.FLOOR_H);
        x = Math.max(x, C.FLOOR_X);
        y = Math.max(y, C.FLOOR_Y);
        w = x2 - x;
        h = y2 - y;
        if (w <= 0 || h <= 0) return;
      }
      ctx.fillStyle = fill;
      ctx.fillRect(x, y, w, h);
      ctx.fillStyle = line;
      ctx.fillRect(x, y, w, lw);
      ctx.fillRect(x, y + h - lw, w, lw);
      ctx.fillRect(x, y, lw, h);
      ctx.fillRect(x + w - lw, y, lw, h);
    }
  }

  function layerRank(p) {
    const l = p.def.layer;
    return l === 'small' ? 3 : l === 'floor' ? 2 : l === 'wall' ? 1 : 0;
  }

  HS.Renderer = Renderer;
})(window.HS);
