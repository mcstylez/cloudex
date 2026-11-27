/*
 * Hearthwood Housing — core namespace, utilities and event bus.
 *
 * Every module attaches itself to the global `HS` namespace. Plain scripts are
 * used (instead of ES modules) so the prototype runs straight from file:// as
 * well as from any static host such as Cloudflare Pages.
 *
 * The event bus is the seam for future multiplayer: every state change made by
 * the local player is emitted as a semantic event (furniture:placed, etc.) that
 * a network layer can forward to a server, and remote events can be applied
 * through the same RoomState API.
 */
(function () {
  'use strict';
  const HS = (window.HS = window.HS || {});

  HS.util = {
    clamp: (v, a, b) => (v < a ? a : v > b ? b : v),
    lerp: (a, b, t) => a + (b - a) * t,
    easeOutCubic: (t) => 1 - Math.pow(1 - t, 3),
    easeInOut: (t) => (t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2),
    uid() {
      return 'f' + Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
    },
    deepClone: (o) => JSON.parse(JSON.stringify(o)),
  };

  class EventBus {
    constructor() {
      this.map = new Map();
    }
    on(evt, fn) {
      if (!this.map.has(evt)) this.map.set(evt, new Set());
      this.map.get(evt).add(fn);
      return () => this.off(evt, fn);
    }
    off(evt, fn) {
      const s = this.map.get(evt);
      if (s) s.delete(fn);
    }
    emit(evt, data) {
      const s = this.map.get(evt);
      if (s) for (const fn of [...s]) fn(data);
      const any = this.map.get('*');
      if (any) for (const fn of [...any]) fn(evt, data);
    }
  }
  HS.EventBus = EventBus;
  HS.events = new EventBus();
})();
