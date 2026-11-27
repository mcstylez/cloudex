/*
 * Persistence. Saves go through a small adapter interface ({load, save,
 * clear}) so the localStorage backend can later be swapped for a remote,
 * per-account database without touching game code.
 */
(function (HS) {
  'use strict';
  const C = HS.Config;
  const VERSION = 1;

  const LocalStorageAdapter = {
    name: 'localStorage',
    load(key) {
      try {
        const raw = window.localStorage.getItem(key);
        return raw ? JSON.parse(raw) : null;
      } catch (e) {
        console.warn('[save] load failed', e);
        return null;
      }
    },
    save(key, data) {
      try {
        window.localStorage.setItem(key, JSON.stringify(data));
        return true;
      } catch (e) {
        console.warn('[save] save failed', e);
        return false;
      }
    },
    clear(key) {
      try {
        window.localStorage.removeItem(key);
      } catch (e) {
        /* ignore */
      }
    },
  };

  const Save = {
    adapter: LocalStorageAdapter,
    key: C.SAVE_KEY,
    _timer: null,
    _getState: null,
    lastSavedAt: 0,

    snapshot(room, player) {
      return {
        v: VERSION,
        roomId: room.id,
        savedAt: Date.now(),
        room: room.serialize(),
        player: player.serialize(),
      };
    },
    load() {
      const data = this.adapter.load(this.key);
      if (!data || data.v !== VERSION || !data.room) return null;
      return data;
    },
    saveNow() {
      if (!this._getState) return;
      clearTimeout(this._timer);
      this._timer = null;
      if (this.adapter.save(this.key, this._getState())) {
        this.lastSavedAt = Date.now();
        HS.events.emit('save:done', { at: this.lastSavedAt });
      }
    },
    // Debounced save – many rapid edits produce a single write.
    schedule(delay = 350) {
      clearTimeout(this._timer);
      this._timer = setTimeout(() => this.saveNow(), delay);
    },
    bind(getState) {
      this._getState = getState;
      window.addEventListener('beforeunload', () => this.saveNow());
      document.addEventListener('visibilitychange', () => {
        if (document.visibilityState === 'hidden') this.saveNow();
      });
    },
    clear() {
      this.adapter.clear(this.key);
    },
  };

  HS.Save = Save;
})(window.HS);
