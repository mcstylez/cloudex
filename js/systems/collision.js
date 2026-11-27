/*
 * Collision queries. The player's feet occupy exactly one tile; a tile is
 * walkable when it is inside the room and holds no solid furniture. Rugs and
 * wall decorations never block movement.
 */
(function (HS) {
  'use strict';
  const C = HS.Config;

  HS.Collision = {
    inBounds(x, y) {
      return x >= 0 && y >= 0 && x < C.COLS && y < C.ROWS;
    },
    isWalkable(room, x, y) {
      return this.inBounds(x, y) && !room.solidAt(x, y);
    },
    // Converts world pixel coordinates to a floor tile (may be out of range).
    worldToTile(wx, wy) {
      return { x: Math.floor((wx - C.FLOOR_X) / C.TILE), y: Math.floor((wy - C.FLOOR_Y) / C.TILE) };
    },
    tileToWorld(tx, ty) {
      return { x: C.FLOOR_X + tx * C.TILE, y: C.FLOOR_Y + ty * C.TILE };
    },
  };
})(window.HS);
