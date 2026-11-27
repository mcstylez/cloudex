/*
 * Main HUD: menu button, room plaque, build (hammer) and settings buttons,
 * build toolbar, interaction prompt and toasts.
 */
(function (HS) {
  'use strict';
  const $ = (id) => document.getElementById(id);

  const HUD = {
    init(game) {
      this.game = game;
      // inject pixel icons
      document.querySelectorAll('img[data-icon]').forEach((img) => (img.src = HS.Icons.url(img.dataset.icon)));
      $('room-name').textContent = game.room.name;

      const press = (btn) => {
        btn.classList.add('pressed');
        setTimeout(() => btn.classList.remove('pressed'), 140);
      };
      $('btn-menu').addEventListener('click', (e) => {
        press(e.currentTarget);
        this.toast('The main menu is coming soon');
      });
      $('btn-build').addEventListener('click', () => game.toggleBuild());
      $('btn-settings').addEventListener('click', () => game.toggleSettings());
      $('bb-rotate').addEventListener('click', () => game.build.rotate());
      $('bb-remove').addEventListener('click', () => {
        if (!game.build.discardHeld()) game.build.removeHovered();
      });
      $('bb-cancel').addEventListener('click', () => {
        if (!game.build.cancel()) game.toggleBuild(false);
      });

      HS.events.on('build:toggled', ({ active }) => {
        $('btn-build').classList.toggle('active', active);
        $('btn-build').setAttribute('aria-pressed', String(active));
        $('build-bar').classList.toggle('open', active);
        $('build-bar').setAttribute('aria-hidden', String(!active));
        $('btn-build').dataset.tip = active ? 'Exit Build Mode' : 'Build Mode';
        HS.Tooltip.refresh();
        this.updateBuildBar();
      });
      HS.events.on('build:held', () => this.updateBuildBar());
      HS.events.on('toast', ({ text, bad }) => this.toast(text, bad));
      HS.events.on('player:moved', () => this.fadeHint());
    },

    fadeHint() {
      if (this._hintTimer) return;
      this._hintTimer = setTimeout(() => $('controls-hint').classList.add('faded'), 6000);
    },

    updateBuildBar() {
      const b = this.game.build;
      const held = !!b.held;
      $('bb-rotate').disabled = held ? b.held.def.rot === 1 : !b.hover;
      $('bb-remove').disabled = !held && !b.hover;
      const hint = $('bb-hint');
      if (held) {
        const def = b.held.def;
        let extra = def.layer === 'wall' ? 'Hangs on the back wall' : def.layer === 'rug' ? 'Rugs can be walked on' : def.layer === 'small' ? 'Place on a table or the floor' : def.backWall ? 'Back wall only' : 'Click to place';
        if (b.target && !b.target.ok) extra = `<span style="color:var(--bad)">${b.target.reason}</span>`;
        hint.innerHTML = `<b>${def.name}</b> · ${extra}`;
      } else if (b.hover) {
        const it = this.game.room.get(b.hover);
        const def = it && HS.Catalog.get(it.id);
        hint.innerHTML = def ? `<b>${def.name}</b> · Click to move · R rotate · Right-click remove` : '';
      } else {
        hint.innerHTML = 'Pick furniture from the catalogue, or click an item to move it';
      }
    },

    toast(text, bad) {
      const t = $('toast');
      t.textContent = text;
      t.classList.toggle('bad', !!bad);
      t.classList.add('show');
      clearTimeout(this._toastTimer);
      this._toastTimer = setTimeout(() => t.classList.remove('show'), 1800);
    },

    // Contextual "E" prompt above the interactable the player is facing.
    showPrompt(text, wx, wy) {
      const p = $('prompt');
      if (!text) {
        p.classList.remove('show');
        return;
      }
      const c = this.game.renderer.worldToClient(wx, wy);
      $('prompt-text').textContent = text;
      p.style.left = Math.round(c.x) + 'px';
      p.style.top = Math.round(c.y - 4) + 'px';
      p.classList.add('show');
    },
  };

  HS.HUD = HUD;
})(window.HS);
