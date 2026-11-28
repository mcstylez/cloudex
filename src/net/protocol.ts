/**
 * Wire protocol for room multiplayer.
 *
 * These messages are transport-agnostic: the future Antics integration (or
 * any WebSocket / WebRTC service) only has to move them between clients and
 * the authoritative room host. All payloads are plain JSON.
 *
 * Authority model (planned): the room owner's client or a hosted room service
 * is authoritative for furniture. Clients send *intents*; the host validates
 * them with the same `validate()` used locally (src/game/placement.ts) and
 * broadcasts the accepted result. Player movement is client-authoritative and
 * only collision-checked by peers.
 */
import type { Facing, ItemInstance, LightingSettings, RoomSnapshot } from '../core/types';
import type { Appearance } from '../art/character/appearance';

export const PROTOCOL_VERSION = 1;

export interface PlayerIdentity {
  id: string;
  name: string;
  /** race, hair, outfit… – peers render this player with it */
  appearance: Appearance;
}

export interface PlayerState {
  id: string;
  x: number;
  y: number;
  facing: Facing;
  moving: boolean;
}

/** client → room host */
export type ClientMessage =
  | { t: 'hello'; v: number; roomId: string; player: PlayerIdentity }
  | { t: 'furniture.place'; item: ItemInstance }
  | { t: 'furniture.move'; item: ItemInstance }
  | { t: 'furniture.remove'; uid: string }
  | { t: 'furniture.update'; uid: string; patch: Partial<ItemInstance> }
  | { t: 'room.wallpaper'; id: string }
  | { t: 'room.floor'; id: string }
  | { t: 'room.lighting'; patch: Partial<LightingSettings> }
  | { t: 'room.reset' }
  | { t: 'player.state'; state: PlayerState }
  /** purchase intent – the server checks the price and the balance */
  | { t: 'shop.buy'; id: string }
  | { t: 'player.appearance'; name: string; appearance: Appearance };

/** room host → clients */
export type ServerMessage =
  | { t: 'welcome'; v: number; you: string; room: RoomSnapshot; players: (PlayerState & { identity?: PlayerIdentity })[] }
  | { t: 'furniture.placed'; item: ItemInstance; by: string }
  | { t: 'furniture.moved'; item: ItemInstance; by: string }
  | { t: 'furniture.removed'; uid: string; by: string }
  | { t: 'furniture.updated'; uid: string; patch: Partial<ItemInstance>; by: string }
  | { t: 'room.state'; room: RoomSnapshot }
  | { t: 'room.wallpaper'; id: string }
  | { t: 'room.floor'; id: string }
  | { t: 'room.lighting'; patch: Partial<LightingSettings> }
  | { t: 'player.joined'; player: PlayerIdentity; state: PlayerState }
  | { t: 'player.left'; id: string }
  | { t: 'player.appearance'; id: string; name: string; appearance: Appearance }
  | { t: 'player.state'; state: PlayerState }
  /** authoritative account economy (gold bars + owned furniture) */
  | { t: 'economy.state'; gold: number; owned: Record<string, number> }
  | { t: 'error'; code: string; message: string };
