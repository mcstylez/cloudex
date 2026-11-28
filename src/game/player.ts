/**
 * Player controller: grid-based movement with smooth interpolation between
 * tiles. The logical position (tx, ty) is always a whole tile – the tile under
 * the player's feet – which is what collision and placement use. Remote
 * players will reuse this class, driven by network snapshots instead of input.
 */
import { Config as C } from '../core/config';
import { events } from '../core/events';
import { lerp } from '../core/util';
import type { Facing, PlayerSnapshot, Tile } from '../core/types';
import { isWalkable } from './collision';
import type { RoomState } from './roomState';
import { DEFAULT_APPEARANCE, type Appearance } from '../art/character/appearance';

const DIRS: Record<Facing, Tile> = {
  up: { x: 0, y: -1 },
  down: { x: 0, y: 1 },
  left: { x: -1, y: 0 },
  right: { x: 1, y: 0 },
};
const TURN_DELAY = 0.085; // a quick tap turns on the spot

export interface DirectionSource {
  heldDirection(): Facing | null;
  justPressed(dir: Facing): boolean;
}

export class Player {
  id = 'local';
  name = 'Wanderer';
  appearance: Appearance = { ...DEFAULT_APPEARANCE };
  tx: number;
  ty: number;
  facing: Facing;
  moving = false;
  from: Tile;
  to: Tile;
  t = 0;
  bump = 0;
  private turnTimer = 0;
  private walkDist = 0;
  private idleTime = 0;

  constructor(x: number, y: number, facing: Facing = 'down') {
    this.tx = x;
    this.ty = y;
    this.facing = facing;
    this.from = { x, y };
    this.to = { x, y };
  }

  /** Interpolated position in tiles (for rendering). */
  get pos(): Tile {
    if (!this.moving) return { x: this.tx, y: this.ty };
    return { x: lerp(this.from.x, this.to.x, this.t), y: lerp(this.from.y, this.to.y, this.t) };
  }
  /** Tiles the player blocks (both tiles while mid-step). */
  occupied(): Tile[] {
    const a = [{ x: this.tx, y: this.ty }];
    if (this.moving) a.push({ ...this.to });
    return a;
  }
  facingTile(): Tile {
    const d = DIRS[this.facing];
    return { x: this.tx + d.x, y: this.ty + d.y };
  }
  teleport(x: number, y: number, facing?: Facing): void {
    this.tx = x;
    this.ty = y;
    this.moving = false;
    this.from = { x, y };
    this.to = { x, y };
    if (facing) this.facing = facing;
  }

  private tryStep(dir: Facing, room: RoomState): boolean {
    const d = DIRS[dir];
    const nx = this.tx + d.x,
      ny = this.ty + d.y;
    this.facing = dir;
    if (!isWalkable(room, nx, ny)) {
      this.bump = 0.12;
      return false;
    }
    this.moving = true;
    this.from = { x: this.tx, y: this.ty };
    this.to = { x: nx, y: ny };
    this.t = 0;
    return true;
  }

  update(dt: number, input: DirectionSource, room: RoomState): void {
    const want = input.heldDirection();
    if (this.bump > 0) this.bump -= dt;
    if (this.moving) {
      this.t += dt * C.PLAYER_SPEED;
      this.walkDist += dt * C.PLAYER_SPEED;
      if (this.t >= 1) {
        const extra = this.t - 1;
        this.tx = this.to.x;
        this.ty = this.to.y;
        this.moving = false;
        this.t = 0;
        // chain straight into the next step for fluid walking
        if (want && this.tryStep(want, room)) this.t = Math.min(extra, 0.5);
        if (!this.moving) events.emit('player:moved', { x: this.tx, y: this.ty, facing: this.facing });
      }
    } else if (want) {
      if (want !== this.facing && input.justPressed(want)) {
        this.facing = want;
        this.turnTimer = TURN_DELAY;
      } else if (this.turnTimer > 0) {
        this.turnTimer -= dt;
      } else {
        this.tryStep(want, room);
      }
    } else {
      this.turnTimer = 0;
    }
    if (this.moving) this.idleTime = 0;
    else this.idleTime += dt;
  }

  animation(): { anim: 'idle' | 'walk'; frame: number } {
    if (this.moving) return { anim: 'walk', frame: Math.floor(this.walkDist * 2.2) % 4 };
    return { anim: 'idle', frame: Math.floor(this.idleTime * 1.6) % 2 };
  }

  serialize(): PlayerSnapshot {
    return { x: this.tx, y: this.ty, facing: this.facing, name: this.name, appearance: { ...this.appearance } };
  }
}
