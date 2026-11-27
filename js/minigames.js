'use strict';
/* ================= Prison minigames ================= */
let MG = null; // active minigame { end(ok) }

function openGame(html) {
  const g = $('#game');
  g.innerHTML = html;
  g.classList.remove('hidden');
}
function closeGame() { const g = $('#game'); g.classList.add('hidden'); g.innerHTML = ''; }
function mgFinish(ok, done, text) {
  if (!MG) return;
  const m = MG; MG = null;
  m.cleanup && m.cleanup();
  const box = $('#game .mg-result');
  if (box) {
    box.innerHTML = `<div class="mg-res-emoji">${ok ? '🎉' : '🚨'}</div><div class="mg-res-text">${esc(text)}</div><button class="primary" id="mgDone">Continue</button>`;
    box.hidden = false;
    $('#mgDone').onclick = () => { closeGame(); done(ok); };
  } else { closeGame(); done(ok); }
}
/* test hook */
function mgForceEnd(ok) { if (MG) MG.end(ok); const b = $('#mgDone'); if (b) b.click(); }

/* ---------- Escape: a turn-based maze ---------- */
function startEscape(level, done) {
  level = clamp(level, -1, 2);
  const W = 13, H = 15;
  const g = Array.from({ length: H }, () => Array(W).fill(1));
  // carve a perfect maze (iterative DFS on odd cells)
  const st = [[1, 1]]; g[1][1] = 0;
  while (st.length) {
    const [x, y] = st[st.length - 1];
    const nb = [[2, 0], [-2, 0], [0, 2], [0, -2]].map(([dx, dy]) => [x + dx, y + dy, dx, dy]).filter(([nx, ny]) => nx > 0 && ny > 0 && nx < W - 1 && ny < H - 1 && g[ny][nx] === 1);
    if (!nb.length) { st.pop(); continue; }
    const [nx, ny, dx, dy] = pick(nb);
    g[y + dy / 2][x + dx / 2] = 0; g[ny][nx] = 0; st.push([nx, ny]);
  }
  // open extra passages so guards can be dodged
  for (let y = 1; y < H - 1; y++) for (let x = 1; x < W - 1; x++) {
    if (g[y][x] === 1 && chance(0.2) && ((g[y][x - 1] === 0 && g[y][x + 1] === 0) || (g[y - 1][x] === 0 && g[y + 1][x] === 0))) g[y][x] = 0;
  }
  const exitY = 2 * rand(Math.floor(H / 4), Math.floor((H - 2) / 2)) + 1;
  g[exitY][W - 1] = 0;
  const player = { x: 1, y: 1 };
  const exit = { x: W - 1, y: exitY };
  const floors = [];
  for (let y = 1; y < H - 1; y++) for (let x = 1; x < W - 1; x++) if (!g[y][x] && Math.abs(x - 1) + Math.abs(y - 1) >= 9) floors.push({ x, y });
  const nGuards = level < 0 ? 1 : [2, 3, 3][level];
  const guards = [];
  for (let i = 0; i < nGuards && floors.length; i++) { const f = floors.splice(rand(0, floors.length - 1), 1)[0]; guards.push({ x: f.x, y: f.y, dir: pick([[1, 0], [-1, 0], [0, 1], [0, -1]]), alert: 0, last: null }); }
  const sight = [3, 3, 4][Math.max(0, level)];
  const pace = [0.5, 0.6, 0.7][Math.max(0, level)]; // chance a guard moves each turn
  // shortest path length decides how long the night lasts
  const dist = (() => { const seen = new Set(['1,1']); let q = [[1, 1]], d = 0;
    while (q.length) { const nq = []; for (const [x, y] of q) { if (x === exit.x && y === exit.y) return d;
      for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const k = (x + dx) + ',' + (y + dy); if (x + dx >= 0 && x + dx < W && y + dy >= 0 && y + dy < H && !g[y + dy][x + dx] && !seen.has(k)) { seen.add(k); nq.push([x + dx, y + dy]); } } }
      q = nq; d++; } return 60; })();
  let movesLeft = dist + 24 - Math.max(0, level) * 5;
  const open = (x, y) => x >= 0 && y >= 0 && x < W && y < H && g[y][x] === 0;
  const seen = gd => {
    const cells = [];
    for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) for (let i = 1; i <= sight; i++) { const x = gd.x + dx * i, y = gd.y + dy * i; if (!open(x, y)) break; cells.push(x + ',' + y); }
    return cells;
  };
  const stepToward = (gd, tx, ty) => { // BFS first step
    const prev = new Map([[gd.x + ',' + gd.y, null]]), q = [[gd.x, gd.y]];
    while (q.length) {
      const [x, y] = q.shift();
      if (x === tx && y === ty) break;
      for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const k = (x + dx) + ',' + (y + dy); if (open(x + dx, y + dy) && !(x + dx === exit.x && y + dy === exit.y) && !prev.has(k)) { prev.set(k, [x, y]); q.push([x + dx, y + dy]); } }
    }
    let cur = [tx, ty], p = prev.get(tx + ',' + ty);
    if (p === undefined) return;
    while (p && !(p[0] === gd.x && p[1] === gd.y)) { cur = p; p = prev.get(p[0] + ',' + p[1]); }
    gd.x = cur[0]; gd.y = cur[1];
  };
  const moveGuards = () => {
    for (const gd of guards) {
      const sees = seen(gd).includes(player.x + ',' + player.y);
      if (!sees && !gd.alert && !chance(pace)) continue;
      if (sees) { gd.alert = 3; gd.last = { x: player.x, y: player.y }; }
      if (gd.alert > 0 && gd.last) { if (!sees && !chance(0.7)) continue; stepToward(gd, gd.last.x, gd.last.y); gd.alert--; if (gd.x === gd.last.x && gd.y === gd.last.y) gd.alert = 0; continue; }
      const dirs = [[1, 0], [-1, 0], [0, 1], [0, -1]].filter(([dx, dy]) => open(gd.x + dx, gd.y + dy) && gd.x + dx < W - 1);
      const fwd = dirs.filter(([dx, dy]) => !(dx === -gd.dir[0] && dy === -gd.dir[1]));
      const choice = fwd.find(d => d[0] === gd.dir[0] && d[1] === gd.dir[1]) && chance(0.7) ? gd.dir : pick(fwd.length ? fwd : dirs);
      if (choice) { gd.dir = choice; gd.x += choice[0]; gd.y += choice[1]; }
    }
  };
  const caught = () => guards.some(gd => gd.x === player.x && gd.y === player.y);
  const draw = () => {
    const danger = new Set(guards.flatMap(seen));
    let h = '';
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      const gd = guards.find(q => q.x === x && q.y === y);
      let cls = g[y][x] ? 'w' : danger.has(x + ',' + y) ? 'f d' : 'f', c = '';
      if (x === exit.x && y === exit.y) { c = '🚪'; cls = 'f e'; }
      if (gd) c = gd.alert ? '🚨' : '👮';
      if (x === player.x && y === player.y) c = '🏃';
      h += `<div class="${cls}">${c}</div>`;
    }
    $('#mgBoard').innerHTML = h;
    $('#mgInfo').textContent = `🌅 Sunrise in ${movesLeft} moves`;
  };
  const move = (dx, dy) => {
    if (!MG) return;
    const nx = player.x + dx, ny = player.y + dy;
    if (!open(nx, ny)) return;
    player.x = nx; player.y = ny; movesLeft--;
    if (nx === exit.x && ny === exit.y) { draw(); return MG.end(true); }
    if (caught()) { draw(); return MG.end(false); }
    moveGuards();
    draw();
    if (caught()) return MG.end(false);
    if (movesLeft <= 0) return MG.end(false, 'The sun came up and the search lights found you.');
  };
  openGame(`<div class="mg">
    <div class="mg-head"><div class="mg-title">🏃 Prison Escape</div><div id="mgInfo" class="mg-info"></div></div>
    <p class="mg-help">Reach the 🚪 before sunrise. Guards 👮 see along straight corridors (red). If they spot you, they'll chase you 🚨.</p>
    <div id="mgBoard" class="maze" style="grid-template-columns:repeat(${W},1fr)"></div>
    <div class="dpad"><button data-d="0,-1" aria-label="Up">▲</button><button data-d="-1,0" aria-label="Left">◀</button><button data-d="0,1" aria-label="Down">▼</button><button data-d="1,0" aria-label="Right">▶</button></div>
    <div class="mg-result" hidden></div></div>`);
  const keys = e => {
    const m = { ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0], w: [0, -1], s: [0, 1], a: [-1, 0], d: [1, 0] }[e.key];
    if (m) { e.preventDefault(); move(...m); }
  };
  document.addEventListener('keydown', keys);
  document.querySelectorAll('.dpad button').forEach(b => b.onclick = () => move(...b.dataset.d.split(',').map(Number)));
  let t0 = null;
  const board = $('#mgBoard');
  board.addEventListener('touchstart', e => { t0 = e.touches[0]; }, { passive: true });
  board.addEventListener('touchend', e => {
    if (!t0) return; const t = e.changedTouches[0], dx = t.clientX - t0.clientX, dy = t.clientY - t0.clientY; t0 = null;
    if (Math.max(Math.abs(dx), Math.abs(dy)) < 20) return;
    Math.abs(dx) > Math.abs(dy) ? move(Math.sign(dx), 0) : move(0, Math.sign(dy));
  });
  MG = {
    cleanup: () => document.removeEventListener('keydown', keys),
    end: (ok, why) => mgFinish(ok, done, ok ? 'You slipped through the gate and vanished into the night!' : (why || 'A guard tackled you to the ground.'))
  };
  draw();
}

/* ---------- Riot: knock out guards before time runs out ---------- */
function startRiot(level, done) {
  level = clamp(level, 0, 2);
  const target = 12 + level * 3, duration = 20000;
  const showFor = 1000 - level * 150, every = 620 - level * 70;
  let score = 0, started = 0, timers = [];
  openGame(`<div class="mg">
    <div class="mg-head"><div class="mg-title">🔥 Prison Riot</div><div id="mgInfo" class="mg-info">Knock out ${target} guards</div></div>
    <p class="mg-help">Tap the guards 👮 as they appear to take over the cell block. Don't hit your fellow inmates 🧑.</p>
    <div class="riot-bar"><i id="mgTime"></i></div>
    <div id="mgBoard" class="riot">${Array.from({ length: 9 }, (_, i) => `<button class="hole" data-i="${i}" aria-label="Cell ${i + 1}"></button>`).join('')}</div>
    <div class="riot-score"><span id="mgScore">0</span> / ${target}</div>
    <button id="mgGo" class="primary">Start the riot!</button>
    <div class="mg-result" hidden></div></div>`);
  const holes = [...document.querySelectorAll('.hole')];
  const setScore = d => { score = Math.max(0, score + d); $('#mgScore').textContent = score; };
  holes.forEach(h => h.addEventListener('pointerdown', e => {
    e.preventDefault();
    if (!h.dataset.who) return;
    if (h.dataset.who === 'guard') { setScore(1); h.textContent = '💥'; } else { setScore(-2); h.textContent = '😵'; }
    h.dataset.who = ''; h.classList.add('hit');
    setTimeout(() => { if (!h.dataset.who) { h.textContent = ''; h.classList.remove('hit'); } }, 220);
  }));
  const spawn = () => {
    const free = holes.filter(h => !h.dataset.who);
    if (!free.length) return;
    const h = pick(free), who = chance(0.22) ? 'inmate' : 'guard';
    h.dataset.who = who; h.textContent = who === 'guard' ? '👮' : '🧑'; h.classList.remove('hit');
    timers.push(setTimeout(() => { if (h.dataset.who === who) { h.dataset.who = ''; h.textContent = ''; } }, showFor + rand(-150, 150)));
  };
  let loop = null, tick = null;
  $('#mgGo').onclick = () => {
    $('#mgGo').hidden = true; started = Date.now();
    loop = setInterval(() => { spawn(); if (chance(0.3 + level * 0.1)) spawn(); }, every);
    tick = setInterval(() => {
      const left = Math.max(0, duration - (Date.now() - started));
      $('#mgTime').style.width = (left / duration * 100) + '%';
      if (score >= target) MG.end(true);
      else if (left <= 0) MG.end(false);
    }, 100);
  };
  MG = {
    cleanup: () => { clearInterval(loop); clearInterval(tick); timers.forEach(clearTimeout); holes.forEach(h => { h.dataset.who = ''; h.disabled = true; }); },
    end: ok => mgFinish(ok, done, ok ? `You knocked out ${score} guards and took over the cell block!` : `You only took down ${score} of ${target} guards. Reinforcements arrived.`)
  };
}
