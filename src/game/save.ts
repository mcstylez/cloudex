/**
 * Persistence. Saves go through a small adapter interface so the
 * localStorage backend can later be swapped for the online database (or the
 * multiplayer service's room persistence) without touching game code.
 */
import { Config as C } from '../core/config';
import { events } from '../core/events';
import type { PlayerSnapshot, RoomSnapshot } from '../core/types';
import type { EconomySnapshot } from './economy';

/** v2 added the economy (gold bars + owned furniture); v3 adds name + appearance. */
export const SAVE_VERSION = 3;
const COMPATIBLE = new Set([2, 3]);

export interface SaveData {
  v: number;
  roomId: string;
  savedAt: number;
  room: RoomSnapshot;
  player: PlayerSnapshot;
  economy: EconomySnapshot;
}

export interface SaveAdapter {
  readonly name: string;
  load(key: string): SaveData | null;
  save(key: string, data: SaveData): boolean;
  clear(key: string): void;
}

export const localStorageAdapter: SaveAdapter = {
  name: 'localStorage',
  load(key) {
    try {
      const raw = window.localStorage.getItem(key);
      return raw ? (JSON.parse(raw) as SaveData) : null;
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
    } catch {
      /* storage unavailable */
    }
  },
};

export class SaveManager {
  lastSavedAt = 0;
  private timer: ReturnType<typeof setTimeout> | null = null;

  constructor(
    private getState: () => SaveData,
    public adapter: SaveAdapter = localStorageAdapter,
    public key: string = C.SAVE_KEY,
  ) {
    window.addEventListener('beforeunload', () => this.saveNow());
    document.addEventListener('visibilitychange', () => {
      if (document.visibilityState === 'hidden') this.saveNow();
    });
  }

  load(): SaveData | null {
    const d = this.adapter.load(this.key);
    if (!d || !COMPATIBLE.has(d.v) || !d.room) return null;
    return d;
  }
  saveNow(): void {
    if (this.timer) clearTimeout(this.timer);
    this.timer = null;
    if (this.adapter.save(this.key, this.getState())) {
      this.lastSavedAt = Date.now();
      events.emit('save:done', { at: this.lastSavedAt });
    }
  }
  /** Debounced save – many rapid edits produce a single write. */
  schedule(delay = 350): void {
    if (this.timer) clearTimeout(this.timer);
    this.timer = setTimeout(() => this.saveNow(), delay);
  }
  clear(): void {
    this.adapter.clear(this.key);
  }
}

export function snapshot(room: RoomSnapshot, player: PlayerSnapshot, economy: EconomySnapshot): SaveData {
  return { v: SAVE_VERSION, roomId: room.id, savedAt: Date.now(), room, player, economy };
}
