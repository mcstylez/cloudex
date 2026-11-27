'use strict';
/* ================= Crime, courts & prison ================= */
const GANGS = ['the Iron Fists', 'the Night Owls', 'the Cobras', 'the Brotherhood', 'the Red Kings'];

function crimeLocked(c) {
  if (S.age < c.min) return `Must be ${c.min}+`;
  if (c.job && !S.job) return 'Requires a job';
  return null;
}
function crime(k) {
  const c = CRIMES[k];
  if (crimeLocked(c)) return say(crimeLocked(c), '🚫', '', { nolog: true });
  if (!useAct('crime_' + k, 2)) return say('The police are on high alert. Lay low until next year.', '🚓', '', { nolog: true });
  S.crimes++; karma(-5);
  let caught = c.caught + (S.fugitive ? 0.1 : 0) - (S.record.length ? 0 : 0.05);
  if (law('police') === 0) caught += 0.08; else if (law('police') === 1) caught -= 0.08;
  if (k === 'drugs') caught += law('cannabis') === 0 ? -0.15 : law('cannabis') === 1 ? 0.15 : 0;
  if (c.smarts && S.stats.smarts < c.smarts) caught += 0.3;
  if (chance(caught)) return arrest(c);
  let loot = rand(c.loot[0], c.loot[1]);
  if (k === 'drugs' && law('cannabis') === 0) loot = Math.round(loot / 2);
  if (k === 'embezzle') loot = Math.round(S.job.salary * rand(10, 80) / 100);
  if (k === 'assault') stat('health', -rand(0, 6));
  S.money += loot; stat('happy', loot ? 3 : 1);
  return say(`I ${c.verb}${loot ? ` and got away with ${fmt(loot)}` : ' and got away with it'}!`, c.icon, 'Got Away');
}

function arrest(c) {
  const years = S.age < 18 ? Math.min(rand(c.years[0], c.years[1]), 3) : rand(c.years[0], c.years[1]);
  if (years === 0) {
    const fine = Math.min(Math.max(S.money, 0), rand(1, 10) * 100);
    S.money -= fine; S.record.push(c.name);
    return say(`I was caught (${c.name.toLowerCase()}) and got off with ${fine ? `a ${fmt(fine)} fine` : 'a warning'}.`, '🚓', 'Caught');
  }
  log(`I was arrested for ${c.name.toLowerCase()}.`);
  const trial = (p, cost, who) => () => {
    S.money -= cost;
    if (chance(clamp(p + (S.karma - 50) / 300 - S.record.length * 0.04, 0.02, 0.9))) {
      S.flags.acquittals = (S.flags.acquittals || 0) + 1; stat('happy', 12);
      return { emoji: '⚖️', title: 'Not Guilty!', text: `${who} got me acquitted of ${c.name.toLowerCase()}. I'm free!` };
    }
    return goToJail(Math.round(years * rand(10, 13) / 10), c.name, `The jury found me guilty. `);
  };
  modal({ emoji: '🚔', title: 'Arrested!', text: `You've been arrested for ${c.name.toLowerCase()}. The prosecutor is seeking ${years} year${years > 1 ? 's' : ''}. How do you plead?`, options: [
    { label: 'Plead guilty (reduced sentence)', fn: () => goToJail(Math.max(1, Math.round(years * 0.6)), c.name, 'I pleaded guilty. ') },
    { label: 'Not guilty — public defender', fn: trial(0.15, 0, 'My public defender') },
    S.money >= 5000 ? { label: 'Not guilty — hire a lawyer ($5,000)', fn: trial(0.35, 5000, 'My lawyer') } : null,
    S.money >= 50000 ? { label: 'Not guilty — top lawyer ($50,000)', fn: trial(0.6, 50000, 'My high-priced lawyer') } : null
  ].filter(Boolean) }, true);
}

function prisonName(years) {
  if (S.age < 18) return `${S.city} Juvenile Detention Center`;
  return `${S.city} ${years <= 3 ? 'Minimum Security Correctional Facility' : years <= 9 ? 'State Penitentiary' : 'Maximum Security Prison'}`;
}
function goToJail(years, crimeName, prefix = '') {
  S.jail = years; S.record.push(crimeName); S.fugitive = false;
  if (S.pol && S.pol.office) { log(`I was removed as ${S.pol.office.title}.`); if (S.nation && S.nation.head && S.nation.head.player) S.nation.head = { name: npcName(), party: S.pol.party, since: S.age, player: false }; S.pol.office = null; }
  if (S.pol) S.pol.cand = null;
  S.prison = { name: prisonName(years), security: S.age < 18 ? 0 : years <= 3 ? 0 : years <= 9 ? 1 : 2, respect: S.prison ? Math.round(S.prison.respect / 2) : rand(5, 20), served: 0, total: years, gang: null, behavior: 0, parole: false, bribed: false };
  stat('happy', -20);
  if (S.job) { log(`I lost my job at ${S.job.company}.`); endJob(); }
  S.retired = false;
  if (S.edu.current) { log(`I was expelled from ${S.edu.current === 'school' ? 'school' : S.edu.uni || 'university'}.`); S.edu.current = null; S.edu.dropped = true; }
  const msg = `${prefix}I was convicted of ${crimeName.toLowerCase()} and sentenced to ${years} year${years > 1 ? 's' : ''} at ${S.prison.name}.`;
  log(msg);
  const p = getPartner();
  if (p && chance(p.type === 'spouse' ? 0.3 : 0.55)) { p.type = 'ex'; log(`${p.first} left me after my conviction.`); }
  closeSheet();
  return { text: msg, nolog: true, emoji: '⛓️', title: 'Sentenced' };
}

const SECURITY = ['Minimum', 'Medium', 'Maximum'];
function yearJail() {
  const pr = S.prison;
  S.jail--; pr.served++;
  stat('happy', -rand(2, 6));
  if (S.jail <= 0) { release('I was released from prison after serving my sentence!'); return; }
  log(`I have ${S.jail} year${S.jail > 1 ? 's' : ''} left on my sentence.`);
  if (!pr.parole && pr.served >= Math.ceil(pr.total / 2) && S.jail >= 1 && S.age >= 18) {
    pr.parole = true;
    const odds = () => clamp(0.25 + pr.behavior * 0.06 - (pr.riots || 0) * 0.12 - (pr.gang ? 0.1 : 0), 0.03, 0.85);
    const hear = (bonus, line) => () => {
      if (chance(odds() + bonus)) { release(`The parole board granted me early release. ${line}`); return null; }
      return { emoji: '🧑‍⚖️', title: 'Parole Denied', text: `The parole board denied my parole. ${line}` };
    };
    modal({ emoji: '🧑‍⚖️', title: 'Parole Hearing', text: `You're up for parole after ${pr.served} year${pr.served > 1 ? 's' : ''}. What do you tell the board?`, options: [
      { label: 'Show genuine remorse', fn: hear(0.1, 'I told them how sorry I was.') },
      { label: 'Talk about the classes you took', fn: hear(pr.behavior >= 2 ? 0.15 : -0.1, 'I talked about rehabilitating myself.') },
      { label: 'Insist you\'re innocent', fn: hear(-0.15, 'I insisted I was innocent.') },
      { label: 'Stay silent', fn: hear(-0.05, 'I said nothing.') }
    ] });
  }
}
function release(text) {
  S.jail = 0; stat('happy', 15);
  log(text);
  modal({ emoji: '🔓', title: 'Freedom!', text, options: [{ label: 'Finally' }] });
}
function yearFugitive() {
  if (!S.fugitive) return;
  if (chance(0.18)) {
    const yrs = (S.fugitiveLeft || 2) + rand(2, 5);
    S.fugitive = false;
    log('The police tracked me down and arrested me as an escaped convict.');
    const r = goToJail(yrs, 'Prison Escape');
    modal({ emoji: '🚨', title: 'Recaptured', text: r.text, options: [{ label: 'Ugh' }] });
  }
}
function turnSelfIn() {
  S.fugitive = false;
  const r = goToJail(Math.max(1, Math.round((S.fugitiveLeft || 2) * 0.8)), 'Prison Escape', 'I turned myself in to the police. ');
  return say(r.text, '🙋', 'Turned Myself In', { nolog: true });
}

/* ---------- prison activities ---------- */
function prisonSheet() {
  const pr = S.prison;
  return [
    { html: `<div class="big">⛓️</div><div class="ctitle">${esc(pr.name)}</div><div class="muted">${SECURITY[pr.security]} security</div>
      <div class="kv"><span>Time left</span><b>${S.jail} year${S.jail > 1 ? 's' : ''}</b></div><div class="kv"><span>Time served</span><b>${pr.served} of ${pr.total}</b></div>
      <div class="kv"><span>Gang</span><b>${pr.gang ? esc(pr.gang) : 'None'}</b></div><div class="kv"><span>Respect</span><b>${pr.respect}%</b></div>${barHtml(pr.respect)}` },
    { h: 'Yard' },
    { icon: '🏋️', title: 'Work out', sub: 'Health, looks, respect', fn: () => { if (!useAct('pgym', 2)) return say('You\'re sore. Rest up.', '😮‍💨', '', { nolog: true }); stat('health', rand(2, 6)); stat('looks', rand(0, 2)); pr.respect = clamp(pr.respect + rand(1, 4)); return say('I worked out in the prison yard.', '🏋️', ''); } },
    { icon: '🧑‍🤝‍🧑', title: 'Mingle with inmates', fn: () => {
      if (!useAct('pmingle', 2)) return say('Nobody wants to talk right now.', '🤐', '', { nolog: true });
      if (chance(0.5)) { const f = makePerson({ type: 'friend', age: Math.max(18, S.age + rand(-10, 15)), gender: S.gender }); f.job = 'Inmate'; S.rels.push(f); return say(`I made friends with an inmate named ${nm(f)}.`, '🤝', 'New Friend'); }
      if (chance(0.3)) { stat('health', -rand(4, 10)); return say('An inmate didn\'t like the way I looked at him and started a fight.', '👊', 'Fight'); }
      return say('I chatted with some inmates in the yard.', '💬', '');
    } },
    pr.gang ? { icon: '🦂', title: `Gang business (${pr.gang})`, fn: () => {
      if (!useAct('pgang', 1)) return say('The gang has nothing for you this year.', '🦂', '', { nolog: true });
      if (chance(0.6)) { pr.respect = clamp(pr.respect + rand(6, 14)); S.money += rand(100, 800); return say(`I ran contraband for ${pr.gang}.`, '🦂', 'Gang Job'); }
      const add = rand(1, 2); S.jail += add; return say(`Guards caught me running contraband. ${add} year${add > 1 ? 's' : ''} added.`, '🚨', 'Caught');
    } } : { icon: '🦂', title: 'Join a gang', sub: 'Respect and protection, but trouble', fn: () => {
      const g = pick(GANGS);
      if (chance(0.35 + pr.respect / 200)) { pr.gang = g; pr.respect = clamp(pr.respect + 20); return say(`I was initiated into ${g}.`, '🦂', 'Gang Member'); }
      stat('health', -rand(5, 12)); return say(`I tried to join ${g}, but they beat me up instead.`, '🦂', 'Rejected');
    } },
    { h: 'Rehabilitation' },
    { icon: '📚', title: 'Prison library', sub: 'Smarts', fn: () => { if (!useAct('pread', 2)) return say('You\'ve read everything worth reading.', '📚', '', { nolog: true }); stat('smarts', rand(2, 5)); return say('I read books in the prison library.', '📚', ''); } },
    { icon: '🧹', title: 'Prison job', sub: 'Earn a little, good behavior', fn: () => { if (!useAct('pjob', 1)) return say('You already worked your shifts this year.', '🧹', '', { nolog: true }); const pay = rand(150, 600); S.money += pay; pr.behavior++; return say(`I worked in the prison ${pick(['laundry', 'kitchen', 'library', 'license plate shop'])} and earned ${fmt(pay)}.`, '🧹', 'Prison Job'); } },
    { icon: '🎓', title: 'Rehab program', sub: 'Improves parole chances', fn: () => { if (!useAct('prehab', 1)) return say('You already completed a program this year.', '🎓', '', { nolog: true }); pr.behavior += 2; stat('happy', 3); karma(2); return say(`I completed a prison ${pick(['anger management', 'GED', 'addiction recovery', 'vocational'])} program.`, '🎓', 'Program Complete'); } },
    S.age >= 18 ? { icon: '⚖️', title: 'Appeal sentence', sub: 'Hire a lawyer ($5,000)', fn: () => {
      if (!useAct('appeal', 1)) return say('Your appeal is still being reviewed.', '⚖️', '', { nolog: true });
      if (S.money < 5000) return say('A lawyer costs $5,000.', '💳', '', { nolog: true });
      S.money -= 5000;
      if (chance(0.22)) { S.jail = Math.floor(S.jail / 2); if (!S.jail) { release('My appeal succeeded and my conviction was overturned!'); return; } return say(`My appeal succeeded. My sentence was cut to ${S.jail} years.`, '⚖️', 'Appeal Granted'); }
      return say('My appeal was denied.', '⚖️', 'Denied');
    } } : null,
    { h: 'Trouble' },
    { icon: '💵', title: 'Bribe a guard', sub: '$2,000 • Fewer guards on escape night', fn: () => {
      if (pr.bribed) return say('A guard is already on your payroll.', '💵', '', { nolog: true });
      if (S.money < 2000) return say('You need $2,000.', '💳', '', { nolog: true });
      S.money -= 2000;
      if (chance(0.6)) { pr.bribed = true; return say('A guard agreed to look the other way on escape night.', '🤫', 'Bribed'); }
      const add = rand(1, 2); S.jail += add; return say(`The guard reported me. ${add} year${add > 1 ? 's' : ''} added.`, '🚨', 'Reported');
    } },
    { icon: '🔥', title: 'Start a riot', sub: 'Minigame', cls: 'danger', fn: () => { if (!useAct('riot', 1)) return say('Things are on lockdown after the last riot. Try next year.', '🔒', '', { nolog: true }); startRiot(pr.security, riotResult); } },
    { icon: '🏃', title: 'Attempt escape', sub: 'Minigame', cls: 'danger', fn: () => { if (!useAct('escape', 1)) return say('Security is too tight right now. Try next year.', '🔒', '', { nolog: true }); startEscape(pr.security - (pr.bribed ? 1 : 0), escapeResult); } }
  ];
}
function escapeResult(ok) {
  const pr = S.prison;
  if (ok) {
    S.fugitiveLeft = S.jail; S.jail = 0; S.fugitive = true; pr.bribed = false;
    stat('happy', 20); S.flags.escaped = (S.flags.escaped || 0) + 1;
    say(`I escaped from ${pr.name}! I'm now a fugitive.`, '🏃', 'Escaped!');
  } else {
    const add = rand(1, 3); S.jail += add; pr.security = Math.min(2, pr.security + 1); pr.bribed = false;
    stat('health', -rand(4, 10)); pr.behavior = Math.max(0, pr.behavior - 2);
    say(`Guards caught me trying to escape. ${add} year${add > 1 ? 's were' : ' was'} added to my sentence and I was moved to ${SECURITY[pr.security].toLowerCase()} security.`, '🚨', 'Caught');
  }
  render(); save(); drawSheet();
}
function riotResult(ok) {
  const pr = S.prison;
  pr.riots = (pr.riots || 0) + 1;
  if (ok) {
    pr.respect = clamp(pr.respect + 25); stat('happy', 8);
    if (chance(0.2)) { S.fugitiveLeft = S.jail; S.jail = 0; S.fugitive = true; say('I led a riot that overran the guards, and slipped out in the chaos. I\'m a fugitive!', '🔥', 'Riot & Escape'); }
    else say('I led a riot that overpowered the guards. The inmates respect me now.', '🔥', 'Riot Won');
  } else {
    const add = rand(1, 2); S.jail += add; stat('health', -rand(6, 14)); pr.respect = clamp(pr.respect - 5);
    say(`The guards crushed my riot. I spent a month in solitary and got ${add} more year${add > 1 ? 's' : ''}.`, '🚨', 'Riot Crushed');
  }
  render(); save(); drawSheet();
}
