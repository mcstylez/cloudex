'use strict';
/* ================= Appearance & avatars =================
   Every person (player and NPC) gets an `app` object:
   { skin, hair, style, eyes, height (cm), build, shirt, freckles, glasses, beard } */

function wpick(weights) {
  const total = weights.reduce((a, b) => a + b, 0);
  let r = Math.random() * total;
  for (let i = 0; i < weights.length; i++) { r -= weights[i]; if (r <= 0) return i; }
  return weights.length - 1;
}
function styleWeights(gender, look) {
  const afro = look === 'africa' || look === 'za' ? 3 : look === 'latam' || look === 'mixed' ? 0.4 : 0.05;
  //            Short Buzz Curly Long Pony  Bun  Afro  Bald Wavy Mohawk Bob Braids
  return gender === 'male'
    ? [5, 3, 2, .5, .3, .3, afro, .8, 1.5, .3, .1, afro / 3]
    : [1.2, .2, 2, 5, 2.5, 2, afro, .05, 3, .1, 2, afro];
}
function heightFor(gender) { return Math.round((gender === 'male' ? 176 : 163) + (Math.random() + Math.random() + Math.random() - 1.5) * 12); }

function randomAppearance(gender, countryName) {
  const look = LOOKS[(COUNTRIES.find(c => c.name === countryName) || COUNTRIES[0]).look];
  return {
    skin: wpick(look.skin), hair: wpick(look.hair), style: wpick(styleWeights(gender, look === LOOKS.africa ? 'africa' : '')),
    eyes: wpick(look.eyes), height: heightFor(gender), build: wpick([2, 4, 2, 1.5, 1.5]),
    shirt: rand(0, SHIRTS.length - 1), freckles: chance(0.12), glasses: chance(0.18), beard: gender === 'male' && chance(0.3)
  };
}
/* a child mixes both parents' features */
function inheritAppearance(a, b, gender, countryName) {
  const base = randomAppearance(gender, countryName);
  if (!a && !b) return base;
  a = a || b; b = b || a;
  const lo = Math.min(a.skin, b.skin), hi = Math.max(a.skin, b.skin);
  base.skin = rand(lo, hi);
  base.hair = chance(0.9) ? (chance(0.5) ? natural(a.hair) : natural(b.hair)) : base.hair;
  base.eyes = chance(0.9) ? (chance(0.5) ? a.eyes : b.eyes) : base.eyes;
  base.height = Math.round(((a.height + b.height) / 2) + (gender === 'male' ? 6 : -6) + rand(-6, 6));
  base.freckles = (a.freckles || b.freckles) ? chance(0.5) : chance(0.05);
  return base;
}
function natural(h) { return HAIR_COLORS[h] && HAIR_COLORS[h].dye ? rand(0, 6) : h; }
/* parents generated to resemble a customised child */
function parentFromChild(childApp, gender, countryName, shareSkin) {
  const a = randomAppearance(gender, countryName);
  a.skin = clamp(childApp.skin + (shareSkin ? 0 : rand(-1, 1)), 0, 4);
  if (chance(0.6)) a.hair = natural(childApp.hair);
  if (chance(0.6)) a.eyes = childApp.eyes;
  return a;
}
function describeLook(app, gender) {
  if (!app) return '';
  const ft = Math.floor(app.height / 30.48), inch = Math.round((app.height / 2.54) % 12);
  return `${SKIN_TONES[app.skin].name} skin • ${HAIR_COLORS[app.hair].name.toLowerCase()} ${HAIR_STYLES[app.style].toLowerCase()} hair • ${EYE_COLORS[app.eyes].name.toLowerCase()} eyes • ${app.height} cm (${ft}'${inch}") • ${BUILDS[app.build].toLowerCase()} build`;
}

/* ---------- SVG avatar ---------- */
function avatarSVG(p, size = 44) {
  const app = p.app;
  if (!app) return `<span style="font-size:${size * 0.6}px">${personEmoji(p)}</span>`;
  const age = p.age || 0;
  const skin = SKIN_TONES[app.skin].hex;
  let hair = HAIR_COLORS[app.hair].hex;
  if (age >= 68 && !HAIR_COLORS[app.hair].dye) hair = '#d9d9d9';
  else if (age >= 52 && !HAIR_COLORS[app.hair].dye) hair = mix(hair, '#bdbdbd', 0.5);
  const eye = EYE_COLORS[app.eyes].hex;
  const shirt = SHIRTS[app.shirt % SHIRTS.length];
  const baby = age < 3, kid = age < 13;
  let style = HAIR_STYLES[app.style];
  if (baby) style = 'Baby';
  else if (p.gender === 'male' && age >= 45 && app.style === 0 && app.height % 3 === 0) style = 'Balding';
  const hs = kid ? 0.92 : 1; // head scale
  const back = { Long: `<path d="M21 46 Q19 15 50 15 Q81 15 79 46 L82 86 Q66 92 50 92 Q34 92 18 86Z"/>`,
    Wavy: `<path d="M22 46 Q20 15 50 15 Q80 15 78 46 Q84 58 78 70 Q66 76 50 74 Q34 76 22 70 Q16 58 22 46Z"/>`,
    Afro: `<circle cx="50" cy="40" r="35"/>`,
    Ponytail: `<path d="M72 30 Q90 40 84 66 Q80 76 74 70 Q80 52 70 40Z"/>`,
    Bun: `<circle cx="50" cy="13" r="10"/>`,
    Braids: `<path d="M22 44 L18 88 L26 88 L28 52Z"/><path d="M78 44 L82 88 L74 88 L72 52Z"/>`,
    Bob: `<path d="M21 46 Q19 15 50 15 Q81 15 79 46 L80 66 Q72 70 66 64 L34 64 Q28 70 20 66Z"/>` }[style] || '';
  const front = {
    Short: `<path d="M24 48 Q22 17 50 17 Q78 17 76 48 Q72 30 58 28 Q44 34 28 34 Q25 40 24 48Z"/>`,
    'Buzz Cut': `<path d="M26 44 Q27 20 50 20 Q73 20 74 44 Q70 30 50 28 Q30 30 26 44Z" opacity=".85"/>`,
    Curly: [26, 34, 42, 50, 58, 66, 74].map((x, i) => `<circle cx="${x}" cy="${i % 2 ? 22 : 26}" r="8"/>`).join('') + `<circle cx="24" cy="36" r="6"/><circle cx="76" cy="36" r="6"/>`,
    Long: `<path d="M24 50 Q22 17 50 17 Q78 17 76 50 Q70 28 50 28 Q36 30 30 38 Q26 44 24 50Z"/>`,
    Ponytail: `<path d="M24 46 Q22 17 50 17 Q78 17 76 46 Q72 28 50 26 Q28 28 24 46Z"/>`,
    Bun: `<path d="M24 46 Q22 18 50 18 Q78 18 76 46 Q72 28 50 26 Q28 28 24 46Z"/>`,
    Afro: '', Bald: '', Baby: `<path d="M46 22 Q50 14 54 22 Q50 19 46 22Z"/>`,
    Balding: `<path d="M24 46 Q24 34 30 30 L32 40Z"/><path d="M76 46 Q76 34 70 30 L68 40Z"/>`,
    Wavy: `<path d="M24 48 Q22 17 50 17 Q78 17 76 48 Q74 34 64 30 Q58 36 50 30 Q42 36 36 30 Q26 36 24 48Z"/>`,
    Mohawk: `<path d="M44 34 Q44 6 50 4 Q56 6 56 34Z"/>`,
    Bob: `<path d="M24 48 Q22 17 50 17 Q78 17 76 48 Q70 30 50 30 Q30 30 24 48Z"/>`,
    Braids: `<path d="M24 46 Q22 17 50 17 Q78 17 76 46 Q72 28 50 26 Q28 28 24 46Z"/><path d="M50 18 L50 30" stroke="${shade(hair, -0.3)}" stroke-width="1.5"/>`
  }[style] || '';
  const beard = app.beard && age >= 18 && p.gender === 'male' ? `<path d="M30 58 Q32 80 50 82 Q68 80 70 58 Q66 70 50 72 Q34 70 30 58Z" fill="${hair}" opacity=".9"/>` : '';
  const freckles = app.freckles ? `<g fill="${shade(skin, -0.25)}"><circle cx="36" cy="60" r="1"/><circle cx="40" cy="62" r="1"/><circle cx="34" cy="63" r="1"/><circle cx="64" cy="60" r="1"/><circle cx="60" cy="62" r="1"/><circle cx="66" cy="63" r="1"/></g>` : '';
  const glasses = app.glasses && age >= 6 ? `<g fill="none" stroke="#2b2b2b" stroke-width="2"><circle cx="40" cy="52" r="7"/><circle cx="60" cy="52" r="7"/><path d="M47 52 L53 52"/></g>` : '';
  const wrinkles = age >= 60 ? `<g stroke="${shade(skin, -0.3)}" stroke-width="1" fill="none"><path d="M30 50 Q32 52 31 54"/><path d="M70 50 Q68 52 69 54"/><path d="M42 40 Q50 38 58 40"/></g>` : '';
  const eyeY = baby ? 54 : 52;
  const bodyW = [0, 2, 4, 5, 9][app.build] || 0;
  return `<svg class="av" viewBox="0 0 100 100" width="${size}" height="${size}" aria-hidden="true">
    <g fill="${hair}">${back}</g>
    <path d="M${16 - bodyW} 102 Q${18 - bodyW} 80 50 78 Q${82 + bodyW} 80 ${84 + bodyW} 102Z" fill="${shirt}"/>
    <rect x="43" y="68" width="14" height="12" rx="4" fill="${shade(skin, -0.08)}"/>
    <g transform="translate(50 50) scale(${hs}) translate(-50 -50)">
      <circle cx="24" cy="54" r="5" fill="${shade(skin, -0.05)}"/><circle cx="76" cy="54" r="5" fill="${shade(skin, -0.05)}"/>
      <ellipse cx="50" cy="50" rx="26" ry="${baby ? 27 : 29}" fill="${skin}"/>
      ${freckles}${wrinkles}
      <g fill="#fff"><ellipse cx="40" cy="${eyeY}" rx="4.6" ry="${baby ? 4.6 : 3.8}"/><ellipse cx="60" cy="${eyeY}" rx="4.6" ry="${baby ? 4.6 : 3.8}"/></g>
      <g fill="${eye}"><circle cx="40.6" cy="${eyeY}" r="2.6"/><circle cx="60.6" cy="${eyeY}" r="2.6"/></g>
      <g fill="#111"><circle cx="40.8" cy="${eyeY}" r="1.2"/><circle cx="60.8" cy="${eyeY}" r="1.2"/></g>
      ${baby ? '' : `<g stroke="${style === 'Bald' ? shade(skin, -0.35) : hair}" stroke-width="2.4" stroke-linecap="round"><path d="M35 45 Q40 42 45 44"/><path d="M55 44 Q60 42 65 45"/></g>`}
      <path d="M48 58 Q50 61 52 58" stroke="${shade(skin, -0.3)}" stroke-width="1.6" fill="none" stroke-linecap="round"/>
      <path d="M43 66 Q50 ${p.alive === false ? 64 : 71} 57 66" stroke="#9c3d3d" stroke-width="2.2" fill="none" stroke-linecap="round"/>
      ${beard}${glasses}
      <g fill="${hair}">${front}</g>
    </g></svg>`;
}
function hexToRgb(h) { const n = parseInt(h.slice(1), 16); return [n >> 16, (n >> 8) & 255, n & 255]; }
function rgbToHex(r, g, b) { return '#' + [r, g, b].map(v => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, '0')).join(''); }
function shade(h, amt) { const [r, g, b] = hexToRgb(h); return amt < 0 ? rgbToHex(r * (1 + amt), g * (1 + amt), b * (1 + amt)) : rgbToHex(r + (255 - r) * amt, g + (255 - g) * amt, b + (255 - b) * amt); }
function mix(a, b, t) { const x = hexToRgb(a), y = hexToRgb(b); return rgbToHex(x[0] + (y[0] - x[0]) * t, x[1] + (y[1] - x[1]) * t, x[2] + (y[2] - x[2]) * t); }
