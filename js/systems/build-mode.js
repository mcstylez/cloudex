/*
 * Build-mode interaction state machine.
 *
 *  idle     – hovering highlights placed furniture
 *             click: pick it up · right-click / Del: remove · R: rotate in place
 *  holding  – a translucent preview follows the cursor and snaps to the grid
 *             click: place (if valid) · R: rotate · Esc: cancel · Del: discard
 */
(function (HS) {
  'use strict';
  const C = HS.Config;
  const Cat = HS.Catalog;
  const P = HS.Placement;

  class BuildMode {
    constructor(game) {
      this.game = game;
      this.active = false;
      this.held = null;
      this.hover = null;
      this.target = null;
      this.mouse = null; // world coords
    }

    toggle(force) {
      const next = force == null ? !this.active : !!force;
      if (next === this.active) return;
      if (!next) this.cancel();
      this.active = next;
      this.hover = null;
      HS.events.emit('build:toggled', { active: next });
    }

    // --------------------------------------------------------- holding
    selectFromCatalog(id) {
      const def = Cat.get(id);
      if (!def) return;
      if (this.held) this.cancel(true);
      this.held = { def, dir: 0, src: null, children: [], turns: 0 };
      this.updateTarget();
      HS.events.emit('build:held', { id });
    }
    pickUp(uid) {
      const held = P.pickUp(this.game.room, uid);
      if (!held) return;
      this.held = held;
      this.hover = null;
      this.updateTarget();
      HS.events.emit('build:held', { id: held.def.id, uid });
      HS.Audio && HS.Audio.play('pick');
    }
    cancel(silent) {
      if (!this.held) return false;
      P.restore(this.game.room, this.held);
      this.held = null;
      this.target = null;
      if (!silent) HS.events.emit('build:held', { id: null });
      return true;
    }
    discardHeld() {
      if (!this.held) return false;
      const name = this.held.def.name;
      const src = this.held.src;
      this.held = null;
      this.target = null;
      if (src) HS.events.emit('furniture:removed', { uid: src.uid, item: src });
      HS.events.emit('build:held', { id: null });
      HS.events.emit('toast', { text: (src ? 'Removed ' : 'Discarded ') + name });
      return true;
    }
    rotate() {
      if (this.held) {
        const nd = Cat.nextDir(this.held.def, this.held.dir);
        if (nd !== this.held.dir || this.held.def.rot > 1) {
          this.held.dir = nd;
          this.held.turns += 1;
        }
        if (this.held.def.rot === 1) HS.events.emit('toast', { text: this.held.def.name + " can't be rotated" });
        this.updateTarget();
        return;
      }
      if (this.hover) this.rotateInPlace(this.hover);
    }
    rotateInPlace(uid) {
      const room = this.game.room;
      const it = room.get(uid);
      if (!it) return;
      const def = Cat.get(it.id);
      if (def.rot === 1) {
        HS.events.emit('toast', { text: def.name + " can't be rotated" });
        return;
      }
      const held = P.pickUp(room, uid);
      held.dir = Cat.nextDir(def, held.dir);
      held.turns = 1;
      const res = P.place(room, held, it.x, it.y, { player: this.game.player.occupied() });
      if (!res.ok) {
        P.restore(room, { ...held, dir: held.src.dir, turns: 0 });
        HS.events.emit('toast', { text: 'Not enough space to rotate', bad: true });
      } else {
        this.hover = res.item.uid;
      }
    }

    removeHovered() {
      if (!this.hover) return;
      const it = this.game.room.get(this.hover);
      if (!it) return;
      const def = Cat.get(it.id);
      P.removeWithChildren(this.game.room, this.hover);
      HS.events.emit('toast', { text: 'Removed ' + def.name });
      this.hover = null;
    }

    // ---------------------------------------------------------- pointer
    setMouse(world) {
      this.mouse = world;
      if (this.held) this.updateTarget();
      else this.updateHover();
    }
    updateHover() {
      if (!this.mouse) return (this.hover = null);
      const p = this.game.renderer.pick(this.mouse.x, this.mouse.y);
      this.hover = p ? p.it.uid : null;
    }
    updateTarget() {
      const held = this.held;
      if (!held || !this.mouse) {
        this.target = null;
        return;
      }
      const def = held.def;
      const s = Cat.size(def, held.dir);
      const fx = (this.mouse.x - C.FLOOR_X) / C.TILE,
        fy = (this.mouse.y - C.FLOOR_Y) / C.TILE;
      let x, y;
      if (def.layer === 'wall') {
        x = Math.round(fx - s.w / 2);
        y = 0;
      } else if (def.layer === 'small') {
        x = Math.floor(fx);
        y = Math.floor(fy);
        // pointing at a raised surface (e.g. the mantel) – find the host under the cursor
        const p = this.game.renderer.pick(this.mouse.x, this.mouse.y, (q) => q.def.surface);
        if (p) {
          const hs = Cat.size(p.def, p.it.dir);
          const cx = HS.util.clamp(Math.floor((this.mouse.x - p.fx) / C.TILE), 0, hs.w - 1);
          const cy = HS.util.clamp(Math.floor((this.mouse.y + p.def.surfaceH - p.fy) / C.TILE), 0, hs.h - 1);
          x = p.it.x + cx;
          y = p.it.y + cy;
        }
      } else {
        x = Math.round(fx - s.w / 2);
        y = def.backWall ? 0 : Math.round(fy - s.h / 2);
      }
      // the cursor is far outside the room: hide the preview
      const out = fx < -2 || fx > C.COLS + 2 || fy < (def.layer === 'wall' ? -4 : -3) || fy > C.ROWS + 2;
      if (out) {
        this.target = null;
        return;
      }
      const res = P.validate(this.game.room, def, x, y, held.dir, { player: this.game.player.occupied() });
      this.target = { x, y, ok: res.ok, reason: res.reason, host: res.host || null };
    }

    click(shift) {
      if (!this.active) return;
      if (this.held) {
        this.updateTarget();
        const t = this.target;
        if (!t) return;
        if (!t.ok) {
          HS.events.emit('toast', { text: t.reason || "Can't place here", bad: true });
          return;
        }
        const def = this.held.def;
        const wasNew = !this.held.src;
        const res = P.place(this.game.room, this.held, t.x, t.y, { player: this.game.player.occupied() });
        if (!res.ok) return;
        HS.Audio && HS.Audio.play('place');
        if (wasNew && shift) {
          this.held = { def, dir: this.held.dir, src: null, children: [], turns: 0 };
          this.updateTarget();
        } else {
          this.held = null;
          this.target = null;
          this.hover = res.item.uid;
          HS.events.emit('build:held', { id: null });
        }
        return;
      }
      if (this.hover) this.pickUp(this.hover);
    }
  }

  HS.BuildMode = BuildMode;
})(window.HS);
