/*
 * Original player character: a young adventurer in a green tunic with a
 * leather satchel. 16x32 px (one tile wide, two tiles tall), with four
 * directions, a two-frame idle "breathing" loop and a four-frame walk cycle.
 */
(function (HS) {
  'use strict';
  const { canvas, R, drawMap, flipH } = HS.Pix;

  const PAL = {
    o: '#24160f',
    h: '#7a4426',
    H: '#55301b',
    i: '#a2643a',
    s: '#f3c9a4',
    S: '#d9a17e',
    e: '#2b1f33',
    w: '#ffffff',
    b: '#eda48e',
    m: '#b5675a',
  };
  const BODY = {
    t: '#3f7d4c',
    T: '#2c5a37',
    l: '#5c9d63',
    c: '#efe3c6',
    g: '#e3b84f',
    B: '#5d3a22',
    p: '#5a4636',
    P: '#40312a',
    k: '#4d2f1d',
    K: '#2f1c11',
    s: PAL.s,
    S: PAL.S,
    strap: '#7a4f2c',
  };

  // prettier-ignore
  const HEAD_DOWN = [
    '................',
    '......oooo......',
    '....oohhhhoo....',
    '...ohhiihhhho...',
    '..ohhiihhhhhHo..',
    '..ohihhhhhhhHo..',
    '.ohhhhhhhhhhHHo.',
    '.ohhhhhhhhhhhHo.',
    '.ohhsshhhhsshHo.',
    '.ohssssssssssHo.',
    '.ohswesssswesHo.',
    '.ohseesssseesHo.',
    '.ohsbssssssbsHo.',
    '..oSsssmmsssSo..',
    '....oSSSSSSo....',
  ];
  // prettier-ignore
  const HEAD_UP = [
    '................',
    '......oooo......',
    '....oohhhhoo....',
    '...ohhiihhhho...',
    '..ohhiihhhhhHo..',
    '..ohihhhhhhhHo..',
    '.ohhhhhhhhhhHHo.',
    '.ohhhhhhhhhhhHo.',
    '.ohhhhhhhhhhhHo.',
    '.ohhhhHhhhhhhHo.',
    '.ohhhhhhhHhhhHo.',
    '.oHhhhhhhhhhHHo.',
    '.oHhHhhhhhHhHHo.',
    '..oHhhhhhhhhHo..',
    '....oHHHHHHo....',
  ];
  // prettier-ignore
  const HEAD_LEFT = [
    '................',
    '......oooo......',
    '....oohhhhoo....',
    '...ohhhiihhho...',
    '..ohhhhiihhhHo..',
    '..ohhhhhhhhhHo..',
    '.ohhhhhhhhhhHHo.',
    '.osshhhhhhhhhHo.',
    '.ossshhhhhhhhHo.',
    '.osssssshhhhhHo.',
    '.osewssSShhhhHo.',
    'ossesssSShhhhHo.',
    '.osbssssShhhHHo.',
    '..osmsssSShhHo..',
    '...oSSSSSoHHo...',
  ];

  function partsPass(g, parts) {
    for (const p of parts) R(g, p[0] - 1, p[1] - 1, p[2] + 2, p[3] + 2, PAL.o);
    for (const p of parts) R(g, p[0], p[1], p[2], p[3], p[4]);
  }

  function frontBack(g, back, legPhase, bob, arm) {
    const u = bob;
    const yL = 31 - (legPhase < 0 ? 1 : 0) - 1;
    const yR = 31 - (legPhase > 0 ? 1 : 0) - 1;
    const parts = [
      // legs (pants)
      [5, 24, 3, yL - 24 - 1, BODY.p],
      [8, 24, 3, yR - 24 - 1, BODY.p],
      // boots
      [4, yL - 2, 4, 3, BODY.k],
      [8, yR - 2, 4, 3, BODY.k],
      // arms
      [2, 16 + u, 2, 6 + arm, BODY.T],
      [12, 16 + u, 2, 6 - arm, BODY.T],
      // torso + skirt
      [4, 15 + u, 8, 7, BODY.t],
      [3, 20 + u, 10, 4, BODY.t],
    ];
    partsPass(g, parts);
    // boots shading
    R(g, 4, yL, 4, 1, BODY.K);
    R(g, 8, yR, 4, 1, BODY.K);
    R(g, 5, yL - 2, 1, 1, '#6a4430');
    R(g, 9, yR - 2, 1, 1, '#6a4430');
    // pants shade between legs
    R(g, 7, 24, 1, Math.min(yL, yR) - 25, BODY.P);
    R(g, 10, 24, 1, yR - 25, BODY.P);
    // hands
    R(g, 2, 21 + u + arm, 2, 2, BODY.s);
    R(g, 12, 21 + u - arm, 2, 2, BODY.s);
    R(g, 3, 22 + u + arm, 1, 1, BODY.S);
    R(g, 13, 22 + u - arm, 1, 1, BODY.S);
    // sleeves highlight
    R(g, 2, 16 + u, 1, 4, BODY.t);
    R(g, 12, 16 + u, 1, 4, BODY.t);
    R(g, 2, 20 + u + arm, 2, 1, BODY.g);
    R(g, 12, 20 + u - arm, 2, 1, BODY.g);
    // torso shading
    R(g, 4, 15 + u, 1, 6, BODY.l);
    R(g, 11, 15 + u, 1, 6, BODY.T);
    R(g, 3, 23 + u, 10, 1, BODY.g);
    R(g, 12, 21 + u, 1, 2, BODY.T);
    // belt
    R(g, 4, 20 + u, 8, 1, BODY.B);
    if (!back) {
      // collar / undershirt V and buckle
      R(g, 6, 15 + u, 4, 1, BODY.c);
      R(g, 7, 16 + u, 2, 1, BODY.c);
      R(g, 7, 20 + u, 2, 1, BODY.g);
      // satchel strap (diagonal)
      for (let i = 0; i < 5; i++) R(g, 5 + i, 15 + u + i, 1, 1, BODY.strap);
      // tunic seam
      R(g, 8, 17 + u, 1, 3, BODY.T);
    } else {
      for (let i = 0; i < 5; i++) R(g, 10 - i, 15 + u + i, 1, 1, BODY.strap);
      R(g, 6, 15 + u, 4, 1, BODY.T);
      R(g, 8, 21 + u, 1, 2, BODY.T);
    }
    // neck
    R(g, 7, 14 + u, 2, 1, BODY.S);
  }

  function side(g, legPhase, bob, arm) {
    const u = bob;
    const parts = [];
    let front, backL;
    if (legPhase === 0) {
      front = [6, 24, 4, 5];
      backL = null;
    } else {
      front = [4, 24, 3, 5];
      backL = [9, 24, 3, 5];
    }
    // far leg first (darker)
    if (backL) {
      parts.push([backL[0], backL[1], backL[2], backL[3], legPhase > 0 ? BODY.P : BODY.p]);
      parts.push([backL[0], 29, 4, 2, BODY.K]);
    }
    parts.push([front[0], front[1], front[2], front[3], legPhase < 0 ? BODY.P : BODY.p]);
    parts.push([front[0] - 1, 29, front[2] + 1, 2, BODY.k]);
    // torso
    parts.push([5, 15 + u, 6, 7, BODY.t]);
    parts.push([4, 20 + u, 8, 4, BODY.t]);
    // satchel on the hip (back side)
    parts.push([10, 19 + u, 3, 4, '#8a5a32']);
    partsPass(g, parts);
    R(g, 10, 19 + u, 3, 1, '#a8743f');
    R(g, 11, 20 + u, 1, 1, BODY.g);
    // belt + trim
    R(g, 5, 20 + u, 5, 1, BODY.B);
    R(g, 4, 23 + u, 6, 1, BODY.g);
    R(g, 5, 15 + u, 1, 5, BODY.l);
    // collar
    R(g, 5, 15 + u, 2, 1, BODY.c);
    // arm (near side) swings forward/back
    const ax = 7 - arm * 2;
    R(g, ax - 1, 15 + u, 4, 8, PAL.o);
    R(g, ax, 16 + u, 2, 5, BODY.T);
    R(g, ax, 16 + u, 1, 4, BODY.t);
    R(g, ax, 20 + u, 2, 1, BODY.g);
    R(g, ax, 21 + u, 2, 1, BODY.s);
    // boot highlight
    R(g, front[0], 29, 1, 1, '#6a4430');
    R(g, 7, 14 + u, 2, 1, BODY.S);
  }

  const WALK = [
    { leg: 1, bob: 0, arm: 1 },
    { leg: 0, bob: -1, arm: 0 },
    { leg: -1, bob: 0, arm: -1 },
    { leg: 0, bob: -1, arm: 0 },
  ];
  const IDLE = [
    { leg: 0, bob: 0, arm: 0 },
    { leg: 0, bob: 1, arm: 0 },
  ];

  function frame(dir, pose) {
    const { c, g } = canvas(16, 32);
    if (dir === 'down' || dir === 'up') {
      frontBack(g, dir === 'up', pose.leg, pose.bob, pose.arm);
      drawMap(g, dir === 'up' ? HEAD_UP : HEAD_DOWN, PAL, 0, pose.bob);
    } else {
      side(g, pose.leg, pose.bob, pose.arm);
      drawMap(g, HEAD_LEFT, PAL, 0, pose.bob);
    }
    return c;
  }

  let sheet = null;
  function build() {
    sheet = {};
    for (const dir of ['down', 'up', 'left']) {
      sheet[dir] = { idle: IDLE.map((p) => frame(dir, p)), walk: WALK.map((p) => frame(dir, p)) };
    }
    sheet.right = { idle: sheet.left.idle.map(flipH), walk: sheet.left.walk.map(flipH) };
    return sheet;
  }

  HS.PlayerArt = {
    get(dir, anim, i) {
      if (!sheet) build();
      const set = sheet[dir][anim];
      return set[i % set.length];
    },
    portrait() {
      if (!sheet) build();
      return sheet.down.idle[0];
    },
  };
})(window.HS);
