/*
 * Furniture placement rules and atomic placement operations.
 *
 * validate() is pure and side-effect free, so the same rules can be run on a
 * server to reject illegal placements from untrusted clients.
 */
(function (HS) {
  'use strict';
  const C = HS.Config;
  const Cat = HS.Catalog;

  function validate(room, def, x, y, dir, opts = {}) {
    const ignore = opts.ignore || null;
    const ign = (uid) => uid && ignore && ignore.has(uid);
    const blocked = (uid) => uid && !ign(uid);
    const s = Cat.size(def, dir);
    const player = opts.player || [];
    const onPlayer = (tx, ty) => player.some((p) => p.x === tx && p.y === ty);

    if (def.layer === 'wall') {
      if (x < 0 || x + s.w > C.COLS) return { ok: false, reason: 'Outside the wall' };
      for (let i = 0; i < s.w; i++) if (blocked(room.wallAt(x + i))) return { ok: false, reason: 'Wall space taken' };
      return { ok: true };
    }
    if (x < 0 || y < 0 || x + s.w > C.COLS || y + s.h > C.ROWS) return { ok: false, reason: 'Outside the room' };

    if (def.layer === 'rug') {
      for (let j = 0; j < s.h; j++) for (let i = 0; i < s.w; i++) if (blocked(room.at('rug', x + i, y + j))) return { ok: false, reason: 'Overlaps another rug' };
      return { ok: true };
    }

    if (def.layer === 'small') {
      const host = room.at('surface', x, y);
      if (host && !ign(host)) {
        if (blocked(room.at('small', x, y))) return { ok: false, reason: 'Surface already used' };
        return { ok: true, host };
      }
      if (blocked(room.solidAt(x, y))) return { ok: false, reason: 'Space occupied' };
      if (onPlayer(x, y)) return { ok: false, reason: 'You are standing there' };
      return { ok: true, host: null };
    }

    if (def.backWall && y !== 0) return { ok: false, reason: 'Must stand against the back wall' };
    for (let j = 0; j < s.h; j++)
      for (let i = 0; i < s.w; i++) {
        const tx = x + i,
          ty = y + j;
        if (blocked(room.solidAt(tx, ty))) return { ok: false, reason: 'Space occupied' };
        const sm = room.at('small', tx, ty);
        if (blocked(sm)) return { ok: false, reason: 'Space occupied' };
        if (onPlayer(tx, ty)) return { ok: false, reason: 'You are standing there' };
      }
    return { ok: true };
  }

  // Rotate a tile offset inside a w×h footprint by one clockwise quarter turn.
  function rotateOffset(dx, dy, w, h) {
    return { dx: h - 1 - dy, dy: dx };
  }

  // Remove an item (and anything resting on it) from the room, returning a
  // "held" bundle that can later be placed or restored.
  function pickUp(room, uid) {
    const it = room.get(uid);
    if (!it) return null;
    const def = Cat.get(it.id);
    const children = room.childrenOf(uid).map((c) => ({ ...c, dx: c.x - it.x, dy: c.y - it.y }));
    for (const c of children) room.remove(c.uid, { silent: true });
    room.remove(uid, { silent: true });
    return { def, dir: it.dir, src: { ...it }, children, turns: 0 };
  }

  function restore(room, held) {
    if (!held.src) return;
    room.add(held.src, { silent: true });
    for (const c of held.children) room.add({ ...c, host: held.src.uid }, { silent: true });
  }

  // Children offsets after `turns` clockwise rotations of the host.
  function childOffsets(held) {
    const def = held.def;
    let sz = Cat.size(def, held.src ? held.src.dir : 0);
    return held.children.map((c) => {
      let o = { dx: c.dx, dy: c.dy },
        w = sz.w,
        h = sz.h;
      for (let i = 0; i < held.turns % 4; i++) {
        o = rotateOffset(o.dx, o.dy, w, h);
        [w, h] = [h, w];
      }
      return { child: c, dx: o.dx, dy: o.dy };
    });
  }

  function place(room, held, x, y, opts = {}) {
    const def = held.def;
    const res = validate(room, def, x, y, held.dir, opts);
    if (!res.ok) return { ok: false, reason: res.reason };
    const base = held.src ? { ...held.src } : { id: def.id };
    const placed = room.add({ ...base, id: def.id, x, y, dir: held.dir, host: res.host || null }, { silent: true });
    const moved = !!held.src;
    // carried children
    for (const { child, dx, dy } of childOffsets(held)) {
      const cdef = Cat.get(child.id);
      const cr = validate(room, cdef, x + dx, y + dy, 0, {});
      if (cr.ok) room.add({ ...child, x: x + dx, y: y + dy, host: cr.host || null }, { silent: true });
    }
    HS.events.emit(moved ? 'furniture:moved' : 'furniture:placed', { item: { ...placed } });
    return { ok: true, item: placed };
  }

  function removeWithChildren(room, uid) {
    const it = room.get(uid);
    if (!it) return null;
    for (const c of room.childrenOf(uid)) room.remove(c.uid);
    return room.remove(uid);
  }

  HS.Placement = { validate, pickUp, restore, place, removeWithChildren, childOffsets };
})(window.HS);
