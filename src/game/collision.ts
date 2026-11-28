/**
 * Collision queries. The player's feet occupy exactly one tile; a tile is
 * walkable when it is inside the room and holds no solid furniture. Rugs and
 * wall decorations never block movement.
 */
import { Config as C } from '../core/config';
import type { Tile } from '../core/types';
import type { RoomState } from './roomState';

export function inBounds(x: number, y: number): boolean {
  return x >= 0 && y >= 0 && x < C.COLS && y < C.ROWS;
}
export function isWalkable(room: RoomState, x: number, y: number): boolean {
  return inBounds(x, y) && !room.solidAt(x, y);
}
export function worldToTile(wx: number, wy: number): Tile {
  return { x: Math.floor((wx - C.FLOOR_X) / C.TILE), y: Math.floor((wy - C.FLOOR_Y) / C.TILE) };
}
/** Nearest walkable tile to (x, y) by breadth-first search. */
export function nearestWalkable(room: RoomState, x: number, y: number): Tile | null {
  const seen = new Set([x + ',' + y]);
  const q: Tile[] = [{ x, y }];
  while (q.length) {
    const t = q.shift()!;
    if (isWalkable(room, t.x, t.y)) return t;
    for (const [dx, dy] of [
      [1, 0],
      [-1, 0],
      [0, 1],
      [0, -1],
    ]) {
      const nx = t.x + dx,
        ny = t.y + dy,
        k = nx + ',' + ny;
      if (!seen.has(k) && inBounds(nx, ny)) {
        seen.add(k);
        q.push({ x: nx, y: ny });
      }
    }
  }
  return null;
}
