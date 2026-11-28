/**
 * Global layout constants. All world coordinates are in "art pixels"; the
 * renderer scales the whole world uniformly to fit the screen.
 */
const TILE = 16;
const COLS = 13;
const ROWS = 11;
const WALL_SIDE = 8;
const WALL_CAP = 8;
const WALL_FACE = 40;
const WALL_BOTTOM = 10;

export const Config = {
  TILE,
  COLS,
  ROWS,
  WALL_SIDE,
  WALL_CAP,
  WALL_FACE,
  WALL_BOTTOM,
  FLOOR_X: WALL_SIDE,
  FLOOR_Y: WALL_CAP + WALL_FACE,
  FLOOR_W: COLS * TILE,
  FLOOR_H: ROWS * TILE,
  WORLD_W: WALL_SIDE * 2 + COLS * TILE,
  WORLD_H: WALL_CAP + WALL_FACE + ROWS * TILE + WALL_BOTTOM,
  WALL_FACE_Y: WALL_CAP,
  SKIRTING_H: 6,
  CROWN_H: 3,
  PLAYER_SPEED: 5.2,
  SAVE_KEY: 'hearthwood.housing.v1',
  ROOM_ID: 'hearthwood-cottage',
  ROOM_NAME: 'Hearthwood Cottage',
} as const;
