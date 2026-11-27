/*
 * Room settings panel (Y): lighting controls, wallpaper and flooring pickers
 * with live previews, and room reset.
 */
(function (HS) {
  'use strict';
  const $ = (id) => document.getElementById(id);

  const SettingsPanel = {
    open: false,
    init(game) {
      this.game = game;
      const room = game.room;
      $('settings-close').addEventListener('click', () => game.toggleSettings(false));
      $('toggle-master').addEventListener('click', () => game.setMasterLight(!room.lighting.master));

      const bright = $('range-bright'),
        temp = $('range-temp');
      bright.addEventListener('input', () => {
        room.setLighting({ brightness: bright.value / 100 });
        this.sync();
      });
      temp.addEventListener('input', () => {
        room.setLighting({ temperature: +temp.value });
        this.sync();
      });
      for (const r of [bright, temp]) r.addEventListener('change', () => r.blur());

      $('lamps-on').addEventListener('click', () => game.setAllLamps(true));
      $('lamps-off').addEventListener('click', () => game.setAllLamps(false));

      this.buildSwatches('wall-swatches', HS.RoomArt.WALLPAPERS, (id) => HS.RoomArt.wallpaperPreview(id, 48, 40), () => room.wallpaper, (id) => room.setWallpaper(id));
      this.buildSwatches('floor-swatches', HS.RoomArt.FLOORS, (id) => HS.RoomArt.floorPreview(id, 48), () => room.floor, (id) => room.setFloor(id));

      const reset = $('btn-reset');
      reset.addEventListener('click', () => {
        if (!reset.classList.contains('confirm')) {
          reset.classList.add('confirm');
          $('reset-label').textContent = 'Click again to confirm';
          clearTimeout(this._resetTimer);
          this._resetTimer = setTimeout(() => this.disarmReset(), 3000);
          return;
        }
        this.disarmReset();
        game.resetRoom();
      });

      HS.events.on('room:lighting', () => this.sync());
      HS.events.on('room:wallpaper', () => this.sync());
      HS.events.on('room:floor', () => this.sync());
      HS.events.on('room:reset', () => this.sync());
      $('settings-scroll') && $('settings-scroll').addEventListener('wheel', (e) => e.stopPropagation(), { passive: true });
      this.sync();
    },
    disarmReset() {
      const reset = $('btn-reset');
      reset.classList.remove('confirm');
      $('reset-label').textContent = 'Reset to original layout';
    },
    buildSwatches(containerId, list, preview, current, apply) {
      const box = $(containerId);
      box.innerHTML = '';
      for (const item of list) {
        const b = document.createElement('button');
        b.className = 'swatch';
        b.dataset.id = item.id;
        b.dataset.tip = item.name;
        b.setAttribute('aria-label', item.name);
        const src = preview(item.id);
        const cv = document.createElement('canvas');
        cv.width = src.width;
        cv.height = src.height;
        cv.getContext('2d').drawImage(src, 0, 0);
        b.appendChild(cv);
        b.addEventListener('click', () => {
          apply(item.id);
          this.sync();
        });
        box.appendChild(b);
      }
      box._current = current;
      box._list = list;
    },
    setOpen(open) {
      this.open = open;
      $('settings').classList.toggle('open', open);
      $('settings').setAttribute('aria-hidden', String(!open));
      $('btn-settings').classList.toggle('selected', open);
      if (!open) this.disarmReset();
      this.sync();
    },
    sync() {
      const L = this.game.room.lighting;
      const m = $('toggle-master');
      m.setAttribute('aria-checked', String(!!L.master));
      $('master-icon').src = HS.Icons.url(L.master ? 'bulbOn' : 'bulbOff');
      const b = $('range-bright'),
        t = $('range-temp');
      b.value = Math.round(L.brightness * 100);
      t.value = L.temperature;
      b.style.setProperty('--fill', b.value + '%');
      $('val-bright').textContent = b.value + '%';
      $('val-temp').textContent = Math.round(L.temperature / 50) * 50 + 'K';
      for (const id of ['wall-swatches', 'floor-swatches']) {
        const box = $(id);
        const cur = box._current();
        box.querySelectorAll('.swatch').forEach((s) => s.classList.toggle('selected', s.dataset.id === cur));
        const name = box._list.find((x) => x.id === cur);
        $(id === 'wall-swatches' ? 'val-wall' : 'val-floor').textContent = name ? name.name : '';
      }
    },
  };

  HS.SettingsPanel = SettingsPanel;
})(window.HS);
