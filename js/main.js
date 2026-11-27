/*
 * Game bootstrap and main loop. Wires the systems together:
 *   RoomState (model) · Player (movement) · BuildMode (editing)
 *   Renderer + Lighting (view) · HUD / panels (UI) · Save (persistence)
 */
(function (HS) {
  'use strict';
  const C = HS.Config;
  const Cat = HS.Catalog;

  class Game {
    constructor() {
      this.canvas = document.getElementById('game');
      this.room = new HS.RoomState();
      const saved = HS.Save.load();
      let pl = HS.DefaultLayout.player;
      if (saved) {
        this.room.load(saved.room);
        if (saved.player) pl = saved.player;
      } else {
        this.room.loadLayout(HS.DefaultLayout);
      }
      this.player = new HS.Player(pl.x, pl.y, pl.facing);
      this.ensurePlayerFree();

      this.renderer = new HS.Renderer(this.canvas);
      this.build = new HS.BuildMode(this);
      this.input = new HS.Input(window);
      this.input.onAction = (a, e) => this.action(a, e);
      this.hoverUid = null;
      this.time = 0;
      this.settingsOpen = false;

      HS.Tooltip.init();
      HS.HUD.init(this);
      HS.CatalogPanel.init(this);
      HS.SettingsPanel.init(this);
      this.bindPointer();

      // persistence: any meaningful change schedules a debounced save
      HS.Save.bind(() => HS.Save.snapshot(this.room, this.player));
      for (const evt of ['furniture:placed', 'furniture:removed', 'furniture:updated', 'furniture:moved', 'room:wallpaper', 'room:floor', 'room:lighting', 'player:moved']) {
        HS.events.on(evt, () => HS.Save.schedule());
      }
      window.addEventListener('resize', () => this.renderer.resize());

      this.last = performance.now();
      requestAnimationFrame((t) => this.frame(t));
      setTimeout(() => document.getElementById('loading').classList.add('done'), 80);
    }

    // If furniture ended up on the player's tile, move to the nearest free one.
    ensurePlayerFree() {
      const p = this.player;
      if (HS.Collision.isWalkable(this.room, p.tx, p.ty)) return;
      const seen = new Set([p.tx + ',' + p.ty]);
      const q = [[p.tx, p.ty]];
      while (q.length) {
        const [x, y] = q.shift();
        if (HS.Collision.isWalkable(this.room, x, y)) return p.teleport(x, y);
        for (const [dx, dy] of [
          [1, 0],
          [-1, 0],
          [0, 1],
          [0, -1],
        ]) {
          const k = x + dx + ',' + (y + dy);
          if (!seen.has(k) && HS.Collision.inBounds(x + dx, y + dy)) {
            seen.add(k);
            q.push([x + dx, y + dy]);
          }
        }
      }
    }

    // -------------------------------------------------------------- actions
    action(name, e) {
      switch (name) {
        case 'build':
          this.toggleBuild();
          break;
        case 'settings':
          this.toggleSettings();
          break;
        case 'rotate':
          if (this.build.active) this.build.rotate();
          break;
        case 'delete':
          if (this.build.active && !this.build.discardHeld()) this.build.removeHovered();
          break;
        case 'lights':
          this.setMasterLight(!this.room.lighting.master);
          break;
        case 'interact':
          if (!this.build.held) this.interact();
          break;
        case 'escape':
          if (this.build.held) this.build.cancel();
          else if (this.settingsOpen) this.toggleSettings(false);
          else if (this.build.active) this.toggleBuild(false);
          break;
      }
      HS.HUD.updateBuildBar();
      void e;
    }
    toggleBuild(force) {
      this.build.toggle(force);
      this.canvas.classList.toggle('build', this.build.active);
      if (this.build.active && this.mouseWorld) this.build.setMouse(this.mouseWorld);
      this.hoverUid = null;
    }
    toggleSettings(force) {
      this.settingsOpen = force == null ? !this.settingsOpen : !!force;
      HS.SettingsPanel.setOpen(this.settingsOpen);
    }
    setMasterLight(on) {
      this.room.setLighting({ master: !!on });
      HS.HUD.toast(on ? 'Room lights on' : 'Room lights off');
    }
    setAllLamps(on) {
      let n = 0;
      for (const it of this.room.items) {
        const def = Cat.get(it.id);
        if (def.toggle && it.lit !== on) {
          this.room.update(it.uid, { lit: on });
          n++;
        }
      }
      HS.HUD.toast(n ? `${on ? 'Lit' : 'Extinguished'} ${n} light${n > 1 ? 's' : ''}` : on ? 'All lights are already on' : 'All lights are already off');
    }
    toggleLamp(uid) {
      const it = this.room.get(uid);
      if (!it) return;
      const def = Cat.get(it.id);
      this.room.update(uid, { lit: !(it.lit !== false) });
      HS.HUD.toast(`${def.name} ${it.lit ? 'on' : 'off'}`);
    }
    resetRoom() {
      this.build.cancel(true);
      this.build.hover = null;
      this.room.loadLayout(HS.DefaultLayout);
      const p = HS.DefaultLayout.player;
      this.player.teleport(p.x, p.y, p.facing);
      HS.events.emit('room:reset', {});
      HS.events.emit('build:held', { id: null });
      HS.Save.saveNow();
      HS.HUD.toast('Room restored to its original layout');
    }

    // The interactable (toggleable) item in front of the player, if any.
    facingInteractable() {
      const p = this.player;
      if (p.moving) return null;
      const f = p.facingTile();
      const room = this.room;
      const cand = [];
      const sm = room.at('small', f.x, f.y);
      if (sm) cand.push(sm);
      const so = room.solidAt(f.x, f.y);
      if (so) cand.push(so);
      if (p.facing === 'up' && p.ty === 0) {
        const w = room.wallAt(p.tx);
        if (w) cand.push(w);
      }
      for (const uid of cand) {
        const it = room.get(uid);
        if (it && Cat.get(it.id).toggle) return it;
      }
      return null;
    }
    interact() {
      const it = this.facingInteractable();
      if (it) this.toggleLamp(it.uid);
    }

    // -------------------------------------------------------------- pointer
    bindPointer() {
      const cv = this.canvas;
      cv.addEventListener('pointermove', (e) => {
        this.mouseWorld = this.renderer.clientToWorld(e.clientX, e.clientY);
        this.mouseShift = e.shiftKey;
        if (this.build.active) {
          this.build.setMouse(this.mouseWorld);
          HS.HUD.updateBuildBar();
        } else {
          const p = this.renderer.pick(this.mouseWorld.x, this.mouseWorld.y, (q) => q.def.toggle);
          this.hoverUid = p ? p.it.uid : null;
        }
        this.updateCursor();
      });
      cv.addEventListener('pointerleave', () => {
        this.mouseWorld = null;
        this.build.setMouse(null);
        this.hoverUid = null;
        HS.HUD.updateBuildBar();
      });
      cv.addEventListener('pointerdown', (e) => {
        if (e.button !== 0) return;
        this.mouseWorld = this.renderer.clientToWorld(e.clientX, e.clientY);
        if (this.build.active) {
          this.build.setMouse(this.mouseWorld);
          this.build.click(e.shiftKey);
          HS.HUD.updateBuildBar();
        } else {
          const p = this.renderer.pick(this.mouseWorld.x, this.mouseWorld.y, (q) => q.def.toggle);
          if (p) this.toggleLamp(p.it.uid);
        }
        this.updateCursor();
      });
      cv.addEventListener('contextmenu', (e) => {
        e.preventDefault();
        if (!this.build.active) return;
        if (this.build.held) this.build.cancel();
        else this.build.removeHovered();
        HS.HUD.updateBuildBar();
      });
    }
    updateCursor() {
      const cv = this.canvas;
      cv.classList.toggle('pointer', !this.build.active && !!this.hoverUid);
      cv.classList.toggle('grab', this.build.active && !this.build.held && !!this.build.hover);
      cv.classList.toggle('grabbing', this.build.active && !!this.build.held);
    }

    // ----------------------------------------------------------------- loop
    frame(now) {
      const dt = Math.max(0, Math.min(0.05, (now - this.last) / 1000));
      this.last = now;
      this.time += dt;
      this.player.update(dt, this.input, this.room);
      this.input.endFrame();

      if (this.build.active && this.mouseWorld) {
        if (this.build.held) this.build.updateTarget();
        const key = (this.build.held ? this.build.held.def.id + (this.build.target ? this.build.target.ok : '') : '') + '|' + this.build.hover;
        if (key !== this._barKey) {
          this._barKey = key;
          HS.HUD.updateBuildBar();
        }
      }
      this.renderer.render(this, this.time);

      // interaction prompt
      const it = !this.build.active && this.facingInteractable();
      if (it) {
        const p = HS.Sprites.placement(this.room, it, this.time);
        const def = Cat.get(it.id);
        HS.HUD.showPrompt(`${it.lit !== false ? 'Turn off' : 'Turn on'} ${def.name}`, p.x + p.w / 2, p.y);
      } else HS.HUD.showPrompt(null);

      requestAnimationFrame((t) => this.frame(t));
    }
  }

  window.addEventListener('DOMContentLoaded', () => {
    try {
      HS.game = new Game();
      window.game = HS.game; // handy for debugging in the console
    } catch (err) {
      console.error(err);
      const l = document.getElementById('loading');
      if (l) l.querySelector('.loading-inner').textContent = 'Something went wrong: ' + err.message;
    }
  });
})(window.HS);
