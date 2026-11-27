/*
 * Global layout constants. All world coordinates are in "art pixels"; the
 * renderer scales the whole world uniformly to fit the screen.
 */
(function (HS) {
  'use strict';
  const TILE = 16;
  const COLS = 13;
  const ROWS = 11;
  const WALL_SIDE = 8; // thickness of the left/right wall caps
  const WALL_CAP = 8; // thickness of the top (back) wall cap
  const WALL_FACE = 40; // height of the visible back-wall face (incl. skirting)
  const WALL_BOTTOM = 10; // thickness of the front wall cap

  const FLOOR_X = WALL_SIDE;
  const FLOOR_Y = WALL_CAP + WALL_FACE;
  const FLOOR_W = COLS * TILE;
  const FLOOR_H = ROWS * TILE;

  HS.Config = Object.freeze({
    TILE,
    COLS,
    ROWS,
    WALL_SIDE,
    WALL_CAP,
    WALL_FACE,
    WALL_BOTTOM,
    FLOOR_X,
    FLOOR_Y,
    FLOOR_W,
    FLOOR_H,
    WORLD_W: WALL_SIDE * 2 + FLOOR_W,
    WORLD_H: FLOOR_Y + FLOOR_H + WALL_BOTTOM,
    WALL_FACE_Y: WALL_CAP, // top of wall face
    SKIRTING_H: 6,
    CROWN_H: 3,
    PLAYER_SPEED: 5.2, // tiles per second
    SAVE_KEY: 'hearthwood.housing.v1',
    ROOM_ID: 'hearthwood-cottage', // future: server-side room identifier
    ROOM_NAME: 'Hearthwood Cottage',
  });
})(window.HS);
