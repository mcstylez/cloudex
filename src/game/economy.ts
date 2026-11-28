/**
 * Economy: the player's gold bars and owned furniture.
 *
 *  Wallet     – gold bar balance. All changes go through earn()/spend() and
 *               are broadcast as `wallet:changed`.
 *  Inventory  – how many of each catalogue item the player OWNS in total.
 *               Items in storage = owned − placed in the room, so moving,
 *               removing or resetting furniture can never duplicate or lose
 *               anything.
 *
 * Both are client-side today. With multiplayer they become server-owned
 * account data: the client sends a `shop.buy` intent and the server replies
 * with the authoritative wallet/inventory (see src/net/protocol.ts).
 */
import { events } from '../core/events';
import { Catalog } from '../data/catalog';
import type { RoomState } from './roomState';

export const STARTING_GOLD = 150;
/** The starter kit: the only furniture a new player owns. */
export const STARTER_OWNED: Record<string, number> = {
  single_bed: 1,
  rug_gold: 1,
  desk: 1,
  wooden_chair: 1,
  quest_board: 1,
};

export interface EconomySnapshot {
  gold: number;
  owned: Record<string, number>;
}

export class Wallet {
  constructor(private _gold = STARTING_GOLD) {}
  get gold(): number {
    return this._gold;
  }
  canAfford(n: number): boolean {
    return n <= this._gold;
  }
  earn(n: number, reason: string): void {
    if (n <= 0) return;
    this._gold += Math.floor(n);
    events.emit('wallet:changed', { gold: this._gold, delta: Math.floor(n), reason });
  }
  spend(n: number, reason: string): boolean {
    if (n < 0 || !this.canAfford(n)) return false;
    this._gold -= n;
    events.emit('wallet:changed', { gold: this._gold, delta: -n, reason });
    return true;
  }
  set(n: number): void {
    this._gold = Math.max(0, Math.floor(n));
    events.emit('wallet:changed', { gold: this._gold, delta: 0, reason: 'sync' });
  }
}

export class Inventory {
  private owned = new Map<string, number>(Object.entries(STARTER_OWNED));

  ownedCount(id: string): number {
    return this.owned.get(id) ?? 0;
  }
  placedCount(room: RoomState, id: string): number {
    let n = 0;
    for (const it of room.items) if (it.id === id) n++;
    return n;
  }
  /** Copies in storage, i.e. available to place. */
  available(room: RoomState, id: string): number {
    return Math.max(0, this.ownedCount(id) - this.placedCount(room, id));
  }
  ownedIds(): string[] {
    return [...this.owned.entries()].filter(([, n]) => n > 0).map(([id]) => id);
  }
  add(id: string, n = 1): void {
    if (!Catalog.get(id)) return;
    this.owned.set(id, this.ownedCount(id) + n);
    events.emit('inventory:changed', { id, owned: this.ownedCount(id) });
  }
  /** Ensure everything placed in the room is counted as owned (old/corrupt saves). */
  reconcile(room: RoomState): void {
    for (const it of room.items) {
      const placed = this.placedCount(room, it.id);
      if (this.ownedCount(it.id) < placed) this.owned.set(it.id, placed);
    }
  }
  load(owned: Record<string, number>): void {
    this.owned = new Map(Object.entries(owned).filter(([id, n]) => Catalog.get(id) && n > 0));
  }
  serialize(): Record<string, number> {
    return Object.fromEntries(this.owned);
  }
}

export class Economy {
  readonly wallet = new Wallet();
  readonly inventory = new Inventory();

  constructor(private room: RoomState) {}

  price(id: string): number {
    return Catalog.get(id)?.price ?? 0;
  }
  /** Buy one copy of a catalogue item with gold bars. */
  buy(id: string): { ok: boolean; reason?: string } {
    const def = Catalog.get(id);
    if (!def) return { ok: false, reason: 'Unknown item' };
    if (!this.wallet.canAfford(def.price)) return { ok: false, reason: `You need ${def.price - this.wallet.gold} more gold bars` };
    this.wallet.spend(def.price, 'buy:' + id);
    this.inventory.add(id);
    events.emit('economy:purchase', { id, price: def.price });
    return { ok: true };
  }
  available(id: string): number {
    return this.inventory.available(this.room, id);
  }
  load(s: EconomySnapshot): void {
    this.wallet.set(s.gold);
    this.inventory.load(s.owned);
    this.inventory.reconcile(this.room);
  }
  serialize(): EconomySnapshot {
    return { gold: this.wallet.gold, owned: this.inventory.serialize() };
  }
}
