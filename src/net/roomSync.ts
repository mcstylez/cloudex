/**
 * Bridges local game events and the network transport.
 *
 *  outgoing: local (remote:false) furniture / room events → ClientMessages,
 *            player state is sent on change, throttled
 *  incoming: ServerMessages → RoomState mutations with { remote: true }
 *            and a table of remote players for the renderer
 */
import { events } from '../core/events';
import type { RoomState } from '../game/roomState';
import { Player } from '../game/player';
import { PROTOCOL_VERSION, type PlayerIdentity, type PlayerState, type ServerMessage } from './protocol';
import type { NetworkTransport } from './transport';
import { sanitizeAppearance } from '../art/character/appearance';

const PLAYER_SEND_INTERVAL = 0.1; // seconds

export class RoomSync {
  readonly remotePlayers = new Map<string, Player>();
  private lastSent = '';
  private sendTimer = 0;
  private offs: (() => void)[] = [];
  /** set by the game to apply server-authoritative economy state */
  onEconomy: ((gold: number, owned: Record<string, number>) => void) | null = null;

  constructor(
    private transport: NetworkTransport,
    private room: RoomState,
    private local: Player,
    private identity: PlayerIdentity,
  ) {}

  async start(): Promise<void> {
    const tx = this.transport;
    this.offs.push(tx.onStatus((status) => events.emit('net:status', { status, detail: tx.name })));
    this.offs.push(tx.onMessage((m) => this.receive(m)));
    this.offs.push(
      events.on('furniture:placed', (e) => !e.remote && tx.send({ t: 'furniture.place', item: e.item })),
      events.on('furniture:moved', (e) => !e.remote && tx.send({ t: 'furniture.move', item: e.item })),
      events.on('furniture:removed', (e) => !e.remote && tx.send({ t: 'furniture.remove', uid: e.uid })),
      events.on('furniture:updated', (e) => !e.remote && tx.send({ t: 'furniture.update', uid: e.uid, patch: e.patch })),
      events.on('room:wallpaper', (e) => !e.remote && tx.send({ t: 'room.wallpaper', id: e.id })),
      events.on('room:floor', (e) => !e.remote && tx.send({ t: 'room.floor', id: e.id })),
      events.on('room:lighting', (e) => !e.remote && tx.send({ t: 'room.lighting', patch: e.patch })),
      events.on('room:reset', (e) => !e.remote && tx.send({ t: 'room.reset' })),
      events.on('economy:purchase', (e) => tx.send({ t: 'shop.buy', id: e.id })),
      events.on('player:appearance', (e) => {
        if (e.id !== this.local.id) return;
        this.identity = { ...this.identity, name: e.name, appearance: e.appearance };
        tx.send({ t: 'player.appearance', name: e.name, appearance: e.appearance });
      }),
    );
    await tx.connect(this.room.id, this.identity);
    tx.send({ t: 'hello', v: PROTOCOL_VERSION, roomId: this.room.id, player: this.identity });
  }

  stop(): void {
    for (const off of this.offs) off();
    this.offs = [];
    this.transport.disconnect();
  }

  /** Called every frame: throttled player-state replication. */
  update(dt: number): void {
    this.sendTimer -= dt;
    if (this.sendTimer > 0) return;
    const p = this.local;
    const state: PlayerState = { id: this.identity.id, x: p.moving ? p.to.x : p.tx, y: p.moving ? p.to.y : p.ty, facing: p.facing, moving: p.moving };
    const key = `${state.x},${state.y},${state.facing},${state.moving}`;
    if (key !== this.lastSent) {
      this.transport.send({ t: 'player.state', state });
      this.lastSent = key;
      this.sendTimer = PLAYER_SEND_INTERVAL;
    }
  }

  private receive(m: ServerMessage): void {
    const room = this.room;
    const opts = { remote: true };
    switch (m.t) {
      case 'welcome':
      case 'room.state':
        room.load(m.room);
        if (m.t === 'welcome') for (const s of m.players) if (s.id !== m.you) this.upsertPlayer(s, s.identity);
        break;
      case 'furniture.placed':
        room.add(m.item, opts);
        break;
      case 'furniture.moved':
        room.remove(m.item.uid, { silent: true });
        room.add(m.item, opts);
        break;
      case 'furniture.removed':
        room.remove(m.uid, opts);
        break;
      case 'furniture.updated':
        room.update(m.uid, m.patch, opts);
        break;
      case 'room.wallpaper':
        room.setWallpaper(m.id, opts);
        break;
      case 'room.floor':
        room.setFloor(m.id, opts);
        break;
      case 'room.lighting':
        room.setLighting(m.patch, opts);
        break;
      case 'player.joined':
        this.upsertPlayer(m.state, m.player);
        break;
      case 'player.state':
        this.upsertPlayer(m.state);
        break;
      case 'player.appearance': {
        const p = this.remotePlayers.get(m.id);
        if (p) {
          p.name = m.name;
          p.appearance = sanitizeAppearance(m.appearance);
        }
        break;
      }
      case 'player.left':
        this.remotePlayers.delete(m.id);
        break;
      case 'economy.state':
        this.onEconomy?.(m.gold, m.owned);
        break;
      case 'error':
        events.emit('toast', { text: m.message, bad: true });
        break;
    }
  }

  private upsertPlayer(s: PlayerState, identity?: PlayerIdentity): void {
    let p = this.remotePlayers.get(s.id);
    if (!p) {
      p = new Player(s.x, s.y, s.facing);
      p.id = s.id;
      this.remotePlayers.set(s.id, p);
    }
    if (identity) {
      p.name = identity.name;
      p.appearance = sanitizeAppearance(identity.appearance);
    }
    // remote avatars glide toward their reported tile
    if (p.tx !== s.x || p.ty !== s.y) {
      p.from = { x: p.tx, y: p.ty };
      p.to = { x: s.x, y: s.y };
      p.moving = true;
      p.t = 0;
      p.tx = s.x;
      p.ty = s.y;
    }
    p.facing = s.facing;
  }
}
