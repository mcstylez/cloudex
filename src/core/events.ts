/**
 * Strongly typed event bus.
 *
 * Every state change made by the local player is emitted as a semantic event.
 * The network bridge (src/net) listens to the `furniture:*`, `room:*` and
 * `player:*` events to forward them to the multiplayer service, and applies
 * remote changes through RoomState with `remote: true` so they are not echoed
 * back.
 */
import type { Facing, ItemInstance, LightingSettings } from './types';

export interface ViewRect {
  x: number;
  y: number;
  w: number;
  h: number;
  scale: number;
}

export interface GameEvents {
  'furniture:placed': { item: ItemInstance; remote: boolean };
  'furniture:moved': { item: ItemInstance; remote: boolean };
  'furniture:removed': { uid: string; item: ItemInstance; remote: boolean };
  'furniture:updated': { uid: string; patch: Partial<ItemInstance>; remote: boolean };
  'room:wallpaper': { id: string; remote: boolean };
  'room:floor': { id: string; remote: boolean };
  'room:lighting': { patch: Partial<LightingSettings>; remote: boolean };
  'room:reset': { remote: boolean };
  'player:moved': { x: number; y: number; facing: Facing };
  'build:toggled': { active: boolean };
  'build:held': { id: string | null; uid?: string };
  toast: { text: string; bad?: boolean };
  'save:done': { at: number };
  'view:resized': ViewRect;
  'wallet:changed': { gold: number; delta: number; reason: string };
  'inventory:changed': { id: string; owned: number };
  'economy:purchase': { id: string; price: number };
  'player:appearance': { id: string; name: string; appearance: import('../art/character/appearance').Appearance };
  'net:status': { status: 'offline' | 'connecting' | 'online'; detail?: string };
}

type Handler<T> = (data: T) => void;
type AnyHandler = <K extends keyof GameEvents>(evt: K, data: GameEvents[K]) => void;

export class EventBus<E extends object = GameEvents> {
  private map = new Map<keyof E, Set<Handler<never>>>();
  private any = new Set<(evt: keyof E, data: unknown) => void>();

  on<K extends keyof E>(evt: K, fn: Handler<E[K]>): () => void {
    let set = this.map.get(evt);
    if (!set) this.map.set(evt, (set = new Set()));
    set.add(fn as Handler<never>);
    return () => this.off(evt, fn);
  }
  off<K extends keyof E>(evt: K, fn: Handler<E[K]>): void {
    this.map.get(evt)?.delete(fn as Handler<never>);
  }
  /** Subscribe to every event (used by the network bridge and debugging). */
  onAny(fn: (evt: keyof E, data: unknown) => void): () => void {
    this.any.add(fn);
    return () => this.any.delete(fn);
  }
  emit<K extends keyof E>(evt: K, data: E[K]): void {
    const set = this.map.get(evt);
    if (set) for (const fn of [...set]) (fn as Handler<E[K]>)(data);
    for (const fn of [...this.any]) fn(evt, data);
  }
}

export const events = new EventBus<GameEvents>();
export type { AnyHandler };
