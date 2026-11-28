/**
 * Network transport abstraction.
 *
 * The game only ever talks to `NetworkTransport`. To add Antics multiplayer,
 * implement this interface in `src/net/anticsTransport.ts` (wrapping the
 * Antics client SDK), then return it from `createTransport()` when
 * `VITE_NET_MODE=antics`. Nothing else in the game needs to change.
 */
import type { ClientMessage, PlayerIdentity, ServerMessage } from './protocol';

export type NetStatus = 'offline' | 'connecting' | 'online';

export interface NetworkTransport {
  readonly name: string;
  readonly status: NetStatus;
  connect(roomId: string, player: PlayerIdentity): Promise<void>;
  disconnect(): void;
  send(msg: ClientMessage): void;
  onMessage(fn: (msg: ServerMessage) => void): () => void;
  onStatus(fn: (s: NetStatus) => void): () => void;
}

/**
 * Single-player transport used today: it accepts every message and never
 * receives any, so the game behaves exactly as an offline prototype.
 */
export class OfflineTransport implements NetworkTransport {
  readonly name = 'offline';
  readonly status: NetStatus = 'offline';
  sent = 0;
  async connect(): Promise<void> {
    /* nothing to connect to */
  }
  disconnect(): void {}
  send(_msg: ClientMessage): void {
    this.sent++;
  }
  onMessage(): () => void {
    return () => {};
  }
  onStatus(fn: (s: NetStatus) => void): () => void {
    fn('offline');
    return () => {};
  }
}

export type NetMode = 'offline';

export function createTransport(mode: string = import.meta.env.VITE_NET_MODE ?? 'offline'): NetworkTransport {
  switch (mode) {
    // case 'antics': return new AnticsTransport(import.meta.env.VITE_ANTICS_PROJECT);
    case 'offline':
    default:
      if (mode !== 'offline') console.warn(`[net] unknown VITE_NET_MODE "${mode}", staying offline`);
      return new OfflineTransport();
  }
}
