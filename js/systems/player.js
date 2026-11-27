/*
 * Player controller: grid-based movement with smooth interpolation between
 * tiles. The logical position (tx, ty) is always a whole tile – the tile under
 * the player's feet – which is what collision and placement use.
 */
(function (HS) {
  'use strict';
  const C = HS.Config;
  const DIRS = {
    up: { x: 0, y: -1 },
    down: { x: 0, y: 1 },
    left: { x: -1, y: 0 },
    right: { x: 1, y: 0 },
  };
  const TURN_DELAY = 0.085; // a quick tap turns on the spot

  class Player {
    constructor(x, y, facing = 'down') {
      this.id = 'local'; // future: network player id
      this.tx = x;
      this.ty = y;
      this.facing = facing;
      this.moving = false;
      this.from = { x, y };
      this.to = { x, y };
      this.t = 0;
      this.turnTimer = 0;
      this.walkDist = 0;
      this.idleTime = 0;
      this.bump = 0;
    }
    // Interpolated position in tiles (for rendering)
    get pos() {
      if (!this.moving) return { x: this.tx, y: this.ty };
      return { x: HS.util.lerp(this.from.x, this.to.x, this.t), y: HS.util.lerp(this.from.y, this.to.y, this.t) };
    }
    // Tiles the player currently blocks (both tiles while mid-step)
    occupied() {
      const a = [{ x: this.tx, y: this.ty }];
      if (this.moving) a.push({ x: this.to.x, y: this.to.y });
      return a;
    }
    facingTile() {
      const d = DIRS[this.facing];
      return { x: this.tx + d.x, y: this.ty + d.y };
    }
    teleport(x, y, facing) {
      this.tx = x;
      this.ty = y;
      this.moving = false;
      this.from = { x, y };
      this.to = { x, y };
      if (facing) this.facing = facing;
    }

    tryStep(dir, room) {
      const d = DIRS[dir];
      const nx = this.tx + d.x,
        ny = this.ty + d.y;
      this.facing = dir;
      if (!HS.Collision.isWalkable(room, nx, ny)) {
        this.bump = 0.12;
        return false;
      }
      this.moving = true;
      this.from = { x: this.tx, y: this.ty };
      this.to = { x: nx, y: ny };
      this.t = 0;
      return true;
    }

    update(dt, input, room) {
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
          // chain into the next step without a pause for fluid walking
          if (want && this.tryStep(want, room)) this.t = Math.min(extra, 0.5);
          if (!this.moving) HS.events.emit('player:moved', { x: this.tx, y: this.ty, facing: this.facing });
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

    animation() {
      if (this.moving) return { anim: 'walk', frame: Math.floor(this.walkDist * 2.2) % 4 };
      return { anim: 'idle', frame: Math.floor(this.idleTime * 1.6) % 2 };
    }

    serialize() {
      return { x: this.tx, y: this.ty, facing: this.facing };
    }
  }

  HS.Player = Player;
})(window.HS);
