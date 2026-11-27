/*
 * RoomState – the authoritative, serialisable model of one housing room:
 * placed furniture, wallpaper, flooring and lighting settings.
 *
 * All mutations go through add/remove/update so that occupancy grids stay in
 * sync and every change is broadcast on HS.events. A future network layer can
 * listen to those events (local → server) and call the same methods with
 * {remote:true} to apply authoritative updates (server → local).
 */
(function (HS) {
  'use strict';
  const C = HS.Config;
  const Cat = HS.Catalog;

  class RoomState {
    constructor() {
      this.id = C.ROOM_ID;
      this.name = C.ROOM_NAME;
      this.items = [];
      this.byUid = new Map();
      this.wallpaper = 'cream_damask';
      this.floor = 'oak';
      this.lighting = { master: true, brightness: 0.78, temperature: 3300 };
      this._dirty = true;
      this.occ = null;
    }

    // ------------------------------------------------------------ geometry
    rect(inst) {
      const def = Cat.get(inst.id);
      const s = Cat.size(def, inst.dir || 0);
      return { x: inst.x, y: def.layer === 'wall' ? -1 : inst.y, w: s.w, h: s.h };
    }
    static inBounds(x, y) {
      return x >= 0 && y >= 0 && x < C.COLS && y < C.ROWS;
    }

    // --------------------------------------------------------- occupancy
    _rebuild() {
      const N = C.COLS * C.ROWS;
      const occ = {
        solid: new Array(N).fill(null),
        surface: new Array(N).fill(null),
        small: new Array(N).fill(null),
        rug: new Array(N).fill(null),
        wall: new Array(C.COLS).fill(null),
      };
      for (const it of this.items) {
        const def = Cat.get(it.id);
        const r = this.rect(it);
        if (def.layer === 'wall') {
          for (let i = 0; i < r.w; i++) if (r.x + i >= 0 && r.x + i < C.COLS) occ.wall[r.x + i] = it.uid;
          continue;
        }
        for (let j = 0; j < r.h; j++)
          for (let i = 0; i < r.w; i++) {
            const x = r.x + i,
              y = r.y + j;
            if (!RoomState.inBounds(x, y)) continue;
            const k = y * C.COLS + x;
            if (def.layer === 'rug') occ.rug[k] = it.uid;
            else if (def.layer === 'small') {
              occ.small[k] = it.uid;
              if (!it.host) occ.solid[k] = it.uid;
            } else {
              occ.solid[k] = it.uid;
              if (def.surface) occ.surface[k] = it.uid;
            }
          }
      }
      this.occ = occ;
      this._dirty = false;
    }
    grid() {
      if (this._dirty || !this.occ) this._rebuild();
      return this.occ;
    }
    at(layer, x, y) {
      if (!RoomState.inBounds(x, y)) return null;
      return this.grid()[layer][y * C.COLS + x];
    }
    solidAt(x, y) {
      return this.at('solid', x, y);
    }
    wallAt(x) {
      if (x < 0 || x >= C.COLS) return null;
      return this.grid().wall[x];
    }

    // ---------------------------------------------------------- mutation
    get(uid) {
      return this.byUid.get(uid);
    }
    add(inst, opts = {}) {
      const def = Cat.get(inst.id);
      if (!def) return null;
      const it = {
        uid: inst.uid || HS.util.uid(),
        id: inst.id,
        x: inst.x | 0,
        y: def.layer === 'wall' ? 0 : inst.y | 0,
        dir: inst.dir | 0,
        host: inst.host || null,
      };
      if (def.toggle) it.lit = inst.lit == null ? def.defaultOn : !!inst.lit;
      this.items.push(it);
      this.byUid.set(it.uid, it);
      this._dirty = true;
      if (!opts.silent) HS.events.emit('furniture:placed', { item: { ...it }, remote: !!opts.remote });
      return it;
    }
    remove(uid, opts = {}) {
      const it = this.byUid.get(uid);
      if (!it) return null;
      this.items.splice(this.items.indexOf(it), 1);
      this.byUid.delete(uid);
      this._dirty = true;
      if (!opts.silent) HS.events.emit('furniture:removed', { uid, item: { ...it }, remote: !!opts.remote });
      return it;
    }
    update(uid, patch, opts = {}) {
      const it = this.byUid.get(uid);
      if (!it) return null;
      Object.assign(it, patch);
      this._dirty = true;
      if (!opts.silent) HS.events.emit('furniture:updated', { uid, patch, remote: !!opts.remote });
      return it;
    }
    childrenOf(uid) {
      return this.items.filter((i) => i.host === uid);
    }
    clear() {
      this.items = [];
      this.byUid.clear();
      this._dirty = true;
    }

    setWallpaper(id, opts = {}) {
      this.wallpaper = id;
      if (!opts.silent) HS.events.emit('room:wallpaper', { id, remote: !!opts.remote });
    }
    setFloor(id, opts = {}) {
      this.floor = id;
      if (!opts.silent) HS.events.emit('room:floor', { id, remote: !!opts.remote });
    }
    setLighting(patch, opts = {}) {
      Object.assign(this.lighting, patch);
      if (!opts.silent) HS.events.emit('room:lighting', { patch, remote: !!opts.remote });
    }

    // ----------------------------------------------------- serialisation
    serialize() {
      return {
        id: this.id,
        wallpaper: this.wallpaper,
        floor: this.floor,
        lighting: { ...this.lighting },
        items: this.items.map((i) => ({ ...i })),
      };
    }
    // Loads a serialised room, dropping anything unknown or overlapping so a
    // corrupted save can never produce an invalid room.
    load(data) {
      this.clear();
      if (data.wallpaper && HS.RoomArt.WALLPAPERS.some((w) => w.id === data.wallpaper)) this.wallpaper = data.wallpaper;
      if (data.floor && HS.RoomArt.FLOORS.some((f) => f.id === data.floor)) this.floor = data.floor;
      if (data.lighting) Object.assign(this.lighting, data.lighting);
      const list = (data.items || []).filter((i) => Cat.get(i.id));
      // hosts first so that small items can find their surface
      list.sort((a, b) => (a.host ? 1 : 0) - (b.host ? 1 : 0));
      for (const it of list) {
        const def = Cat.get(it.id);
        const res = HS.Placement.validate(this, def, it.x, it.y, it.dir || 0, {});
        if (!res.ok) continue;
        this.add({ ...it, host: def.layer === 'small' ? res.host || null : null }, { silent: true });
      }
    }
    loadLayout(layout) {
      this.clear();
      this.wallpaper = layout.wallpaper;
      this.floor = layout.floor;
      this.lighting = { ...layout.lighting };
      const keys = {};
      for (const e of layout.items) {
        const def = Cat.get(e.id);
        if (!def) continue;
        const res = HS.Placement.validate(this, def, e.x, e.y || 0, e.dir || 0, {});
        if (!res.ok) {
          console.warn('[layout] skipped invalid item', e, res.reason);
          continue;
        }
        if (e.on && keys[e.on] && res.host !== keys[e.on]) console.warn('[layout] host mismatch', e);
        const it = this.add({ id: e.id, x: e.x, y: e.y || 0, dir: e.dir || 0, host: res.host || null }, { silent: true });
        if (e.k) keys[e.k] = it.uid;
      }
    }
  }

  HS.RoomState = RoomState;
})(window.HS);
