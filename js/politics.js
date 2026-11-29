'use strict';
/* ================= Politics engine ================= */
const P = () => POL[S.country];
const IDEO_STEPS = [[-60, 'Far-left'], [-30, 'Left'], [-10, 'Centre-left'], [10, 'Centre'], [30, 'Centre-right'], [60, 'Right'], [101, 'Far-right']];
const ideoName = v => IDEO_STEPS.find(([max]) => v <= max)[1];
const randn = () => { let u = 0, v = 0; while (!u) u = Math.random(); while (!v) v = Math.random(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); };
const ord = n => n + (['th', 'st', 'nd', 'rd'][(n % 100 - 20) % 10] || ['th', 'st', 'nd', 'rd'][n % 100] || 'th');
const OFFICE_PAY = { council: 25000, mayor: 95000, regional: 150000, legis: 140000, minister: 190000, head: 320000 };
const CHINA_PAY = [6000, 12000, 25000, 45000, 80000, 120000, 160000, 250000];
const ORD_DISTRICTS = ['United States', 'Japan', 'Philippines', 'Mexico', 'Russia', 'Nigeria'];

function npcName(g) {
  const np = NAMES[countryOf().names]; g = g || pick(['male', 'female']);
  return `${pick(g === 'male' ? np.m : np.f)} ${pick(np.last)}`;
}
function law(k) { return S.nation && S.nation.laws ? S.nation.laws[k] : undefined; }
function regionOf(city = S.city) { const c = countryOf(); const i = c.cities.indexOf(city); return P().region && i >= 0 ? P().regions[i] : null; }
function districtNames(city) {
  const c = countryOf(), p = P();
  const n = 2 + (c.cities.indexOf(city) % 3);
  if (ORD_DISTRICTS.includes(S.country)) { const base = rand(1, 20); const reg = (p.region && regionOf(city)) || city; return Array.from({ length: n }, (_, i) => `${reg} ${ord(base + i)} District`); }
  return ['Central', 'North', 'South', 'East', 'West'].slice(0, n).map(d => `${city} ${d}`);
}
function normSupport(parties) {
  parties.forEach(p => p.support = Math.max(0.2, p.support));
  const t = parties.reduce((s, p) => s + p.support, 0);
  parties.forEach(p => p.support = Math.round(p.support / t * 1000) / 10);
}
function partyByName(name) { return S.nation.parties.find(p => p.name === name); }
function myParty() { return S.pol.party ? partyByName(S.pol.party) : null; }

function polInit() {
  if (!S.pol) S.pol = { party: null, rep: 0, funds: 0, office: null, cand: null, leader: false, camp: 0, scandal: 0, guanxi: 0, history: [], bribes: 0, debated: false };
  if (S.pol.enabled === undefined) S.pol.enabled = !!(S.pol.party || S.pol.office || S.pol.cand || (S.pol.history && S.pol.history.length));
  if (!S.nation || S.nation.country !== S.country) initNation();
}
function enterPolitics() {
  polInit(); if (S.pol.enabled) return;
  S.pol.enabled = true;
  log('I started taking a serious interest in politics.');
}
function initNation() {
  const p = P();
  const parties = p.parties.map(([name, short, ideo, color, support]) => ({ name, short, ideo, color, support, leader: npcName(), own: false }));
  normSupport(parties);
  const n = S.nation = { country: S.country, parties, seats: {}, govt: [], majority: true, head: null, mayor: null, regional: null, rep: null, laws: {}, mood: {}, map: [], lean: {}, lastResult: '',
    nextNat: S.age + rand(1, p.term), nextHead: p.headMode === 'direct' ? S.age + rand(1, p.headTerm) : null, nextLocal: S.age + rand(1, p.localTerm) };
  for (const k in ISSUES) n.mood[k] = Math.round((Math.random() * 2 - 1) * 100) / 100;
  // starting laws that reflect each country today
  const L = (k, v, list) => list.includes(S.country) && (n.laws[k] = v);
  L('health', 0, ['Canada', 'United Kingdom', 'Ireland', 'France', 'Germany', 'Netherlands', 'Sweden', 'Spain', 'Italy', 'Poland', 'Japan', 'South Korea', 'Australia', 'New Zealand', 'Brazil', 'Argentina', 'Russia', 'China']);
  L('health', 1, ['United States']);
  L('tuition', 0, ['Germany', 'France', 'Sweden', 'Argentina', 'Brazil', 'Poland', 'Egypt', 'Turkey', 'Mexico']);
  L('cannabis', 0, ['Canada', 'Germany', 'Mexico']);
  L('cannabis', 1, ['China', 'Japan', 'South Korea', 'Philippines', 'Egypt', 'Turkey', 'Russia', 'Nigeria']);
  parties.forEach(pt => n.lean[pt.name] = rand(-6, 6));
  n.district = p.elec === 'pr' ? `${regionOf() || S.city} list` : pick(districtNames(S.city));
  runNational(true);
  if (p.headMode === 'direct') { const top = [...parties].sort((a, b) => b.support - a.support)[0]; n.head = { name: top.leader, party: top.name, since: S.age - rand(0, 3), player: false }; }
  runLocal(true);
}
function shares(noise = 3) {
  const out = {};
  S.nation.parties.forEach(p => out[p.name] = Math.max(0.1, p.support + randn() * noise));
  const t = Object.values(out).reduce((a, b) => a + b, 0);
  for (const k in out) out[k] = out[k] / t * 100;
  return out;
}
function localWinner(sh, sd = 7, lean = {}) {
  let best = null, bv = -1e9;
  for (const k in sh) { const v = sh[k] + (lean[k] || 0) + randn() * sd; if (v > bv) { bv = v; best = k; } }
  return best;
}
function dhondt(sh, seats, threshold) {
  const elig = Object.entries(sh).filter(([, v]) => v >= threshold);
  const q = {}; elig.forEach(([k]) => q[k] = 0);
  for (let i = 0; i < seats; i++) { let best = null, bv = -1; for (const [k, v] of elig) { const x = v / (q[k] + 1); if (x > bv) { bv = x; best = k; } } q[best]++; }
  return q;
}
function allocate(sh) {
  const p = P(), seats = {};
  S.nation.parties.forEach(pt => seats[pt.name] = 0);
  const fptp = k => { for (let i = 0; i < k; i++) seats[localWinner(sh, 8)]++; };
  const pr = k => { const q = dhondt(sh, k, p.threshold); for (const x in q) seats[x] += q[x]; };
  if (p.elec === 'none') { const q = dhondt(sh, p.seats, 0); for (const x in q) seats[x] += q[x]; }
  else if (p.elec === 'fptp' || p.elec === 'tworound') fptp(p.seats);
  else if (p.elec === 'mixed') { fptp(Math.floor(p.seats / 2)); pr(p.seats - Math.floor(p.seats / 2)); }
  else pr(p.seats);
  return seats;
}
function formGovt(seats) {
  const total = Object.values(seats).reduce((a, b) => a + b, 0), maj = Math.floor(total / 2) + 1;
  const sorted = S.nation.parties.filter(p => seats[p.name] > 0).sort((a, b) => seats[b.name] - seats[a.name]);
  const lead = sorted[0]; const govt = [lead.name]; let sum = seats[lead.name];
  const dist = x => Math.abs(x.ideo - lead.ideo);
  // prefer one compatible partner that is enough on its own; otherwise build a bloc from the closest parties
  const solo = sum < maj && sorted.slice(1).filter(o => sum + seats[o.name] >= maj && dist(o) <= 75).sort((a, b) => dist(a) - dist(b))[0];
  if (solo) { govt.push(solo.name); sum += seats[solo.name]; }
  const rest = sorted.slice(1).sort((a, b) => dist(a) - dist(b));
  for (const o of rest) { if (sum >= maj) break; if (Math.abs(o.ideo - lead.ideo) > 75) continue; govt.push(o.name); sum += seats[o.name]; }
  return { govt, majority: sum >= maj, maj, total };
}
/* simulate a full national legislative election */
function runNational(silent) {
  const p = P(), n = S.nation, pl = S.pol;
  const sh = shares(3);
  const seats = allocate(sh);
  const prevLead = n.govt[0];
  n.seats = seats; n.lastShares = sh;
  Object.assign(n, formGovt(seats));
  const lead = partyByName(n.govt[0]);
  // the district map: every city's districts (or regional lists)
  n.map = countryOf().cities.map((city, i) => {
    const lean = {}; n.parties.forEach(pt => lean[pt.name] = rand(-8, 8));
    if (p.elec === 'pr' || p.elec === 'none') return { place: (p.region && p.regions[i]) || city, list: dhondt(Object.fromEntries(Object.entries(sh).map(([k, v]) => [k, Math.max(0.1, v + lean[k])])), 6 + (i % 4) * 3, p.threshold) };
    return { place: (p.region && p.regions[i]) || city, districts: districtNames(city).map(d => ({ name: d, party: localWinner(sh, 6, lean) })) };
  });
  // your local representative
  if (p.elec !== 'pr' && p.elec !== 'none') { const w = localWinner(sh, 6, n.lean); n.rep = { name: npcName(), party: w }; }
  else n.rep = null;
  // who leads the government
  if (p.headMode === 'parliament') {
    const playerLeads = pl && pl.leader && pl.party === lead.name && pl.office && ['legis', 'head', 'minister'].includes(pl.office.key);
    n.head = playerLeads ? { name: `${S.first} ${S.last}`, party: lead.name, since: S.age, player: true } : (n.head && n.head.party === lead.name && !n.head.player ? n.head : { name: lead.leader, party: lead.name, since: S.age, player: false });
  }
  if (p.headMode === 'party') n.head = n.head && n.head.player ? n.head : (n.head || { name: lead.leader, party: lead.name, since: S.age - rand(0, 8), player: false });
  const coalition = n.govt.length > 1 ? ` in coalition with ${n.govt.slice(1).map(x => partyByName(x).short).join(', ')}` : n.majority ? ' with a majority' : ' as a minority government';
  n.lastResult = `${lead.name} won ${seats[lead.name]} of ${p.seats} seats and governs${coalition}.`;
  if (!silent && prevLead !== n.govt[0]) npcLaws(lead);
  return n.lastResult;
}
function npcLaws(party) {
  const keys = Object.keys(ISSUES).sort(() => Math.random() - 0.5).slice(0, rand(1, 2));
  for (const k of keys) {
    const idx = ISSUES[k].opts.findIndex(o => Math.sign(o[1]) === Math.sign(party.ideo || 1));
    if (idx >= 0 && S.nation.laws[k] !== idx && chance(0.6)) { S.nation.laws[k] = idx; log(`The new ${party.name} government passed a law: ${ISSUES[k].opts[idx][0].toLowerCase()}.`); }
  }
}
function runLocal(silent) {
  const n = S.nation, p = P(), sh = shares(5);
  const keepPlayer = (k) => S.pol && S.pol.office && S.pol.office.key === k;
  if (!keepPlayer('mayor')) { const w = p.flags.includes('appointedMayors') || p.flags.includes('oneparty') ? n.govt[0] : localWinner(sh, 9); n.mayor = { name: npcName(), party: w }; }
  if (p.region && regionOf() && !keepPlayer('regional')) n.regional = { name: npcName(), party: p.flags.includes('oneparty') ? n.govt[0] : localWinner(sh, 9), place: regionOf() };
  if (!silent) log(`Local elections: ${n.mayor.name} (${partyByName(n.mayor.party).short}) is ${p.local} of ${S.city}.`);
}

/* ---------- yearly politics ---------- */
function yearPolitics() {
  polInit();
  const p = P(), n = S.nation, pl = S.pol;
  // opinion drifts; governing parties suffer fatigue; your own party grows with your work
  if (!p.flags.includes('oneparty')) n.parties.forEach(pt => {
    pt.support += randn() * 1.2 - (n.govt.includes(pt.name) ? 0.35 : 0);
    if (pt.own) pt.support += (pt.members || 0) / 8000 + pl.rep / 60 + fame() / 40 - 0.4;
  });
  normSupport(n.parties);
  for (const k in n.mood) n.mood[k] = clamp(n.mood[k] + (Math.random() - 0.5) * 0.2, -1, 1);
  pl.rep = clamp(pl.rep - (pl.office ? 0 : 1));
  if (pl.office) {
    const key = pl.office.key;
    S.money += Math.round((key === 'china' ? CHINA_PAY[pl.office.rank] : OFFICE_PAY[key]) * 0.75);
    pl.office.approval = clamp(pl.office.approval + rand(-6, 4));
    pl.rep = clamp(pl.rep + 2);
    if (chance(0.4)) firePolEvent();
  }
  pl.scandal = Math.max(0, pl.scandal - 0.5);
  if (p.flags.includes('dominant') || p.flags.includes('pressure')) pressureCheck();
  if (p.flags.includes('oneparty')) return;
  if (S.age >= n.nextLocal) { n.nextLocal = S.age + p.localTerm; localElection(); }
  if (S.age >= n.nextNat) { n.nextNat = S.age + p.term; nationalElection(); }
  if (p.headMode === 'direct' && S.age >= n.nextHead) { n.nextHead = S.age + p.headTerm; headElection(); }
}
function canVote() { return S.age >= P().votingAge && S.jail === 0 && !P().flags.includes('oneparty'); }

function personalBonus(incumbent) {
  const pl = S.pol;
  return (pl.rep - 50) / 8 + Math.min(pl.camp, 8) + Math.min(6, Math.log10(pl.funds + 1)) + fame() * 0.06 + (S.stats.looks - 50) / 25 + (S.stats.smarts - 50) / 50
    + (incumbent && pl.office ? (pl.office.approval - 50) / 6 : 0) - pl.scandal * 4 - (S.record.length ? 6 : 0);
}
function suppress(partyName) { const p = P(); return (p.flags.includes('dominant') && partyName !== p.parties[0][0]) ? -10 : p.flags.includes('pressure') && partyName !== p.parties[0][0] ? -3 : 0; }
/* a race between you and the other parties' candidates; returns sorted results */
function contest(myParty, bonus, sh, field = 4) {
  const mine = myParty ? sh[myParty] + (S.nation.lean[myParty] || 0) : 3;
  const res = [{ name: `${S.first} ${S.last}`, party: myParty, pct: Math.max(0.5, mine + bonus + suppress(myParty) + randn() * 3), me: true }];
  Object.entries(sh).filter(([k]) => k !== myParty).sort((a, b) => b[1] - a[1]).slice(0, field).forEach(([k, v]) => res.push({ name: npcName(), party: k, pct: Math.max(0.3, v + (S.nation.lean[k] || 0) + randn() * 3) }));
  const t = res.reduce((s, r) => s + r.pct, 0);
  res.forEach(r => r.pct = Math.round(r.pct / t * 1000) / 10);
  return res.sort((a, b) => b.pct - a.pct);
}
function resultLines(res) { return res.map(r => `${r.me ? '⭐ ' : ''}${r.name}${r.party ? ` (${partyByName(r.party) ? partyByName(r.party).short : 'IND'})` : ' (IND)'}: ${r.pct}%`).join('\n'); }
function officeTitle(key, extra) {
  const p = P();
  return { council: `${p.council} Member, ${S.city}`, mayor: `${p.local} of ${S.city}`, regional: `${p.region} of ${regionOf()}`,
    legis: p.elec === 'pr' ? p.member : `${p.member} for ${S.nation.district}`, head: p.head, minister: `Minister of ${extra}` }[key];
}
function takeOffice(key, extra) {
  const pl = S.pol;
  if (S.job && key !== 'council') { log(`I left my job at ${S.job.company} to serve full-time.`); endJob(); }
  const terms = pl.office && pl.office.key === key ? pl.office.terms + 1 : 1;
  const isNew = !pl.office || pl.office.key !== key || pl.office.portfolio !== extra;
  if (key === 'head') pl.headTerms = (pl.headTerms || 0) + 1;
  if (key === 'legis' && !(pl.office && ['legis', 'minister', 'head'].includes(pl.office.key))) pl.legisSince = S.age;
  pl.office = { key, title: officeTitle(key, extra), since: pl.office && pl.office.key === key ? pl.office.since : S.age, approval: pl.office && pl.office.key === key ? pl.office.approval : 55, terms, portfolio: extra };
  if (isNew) pl.history.push(`${pl.office.title} (age ${S.age})`);
  pl.rep = clamp(pl.rep + (isNew ? 10 : 3)); stat('happy', isNew ? 12 : 5);
}
function loseOffice(why) {
  const o = S.pol.office; if (!o) return;
  if (o.key === 'head' && S.nation.head && S.nation.head.player) S.nation.head = { name: npcName(), party: S.pol.party, since: S.age, player: false };
  S.pol.office = null; log(`${why} I am no longer ${o.title}.`);
}
function endCampaign() { S.pol.cand = null; S.pol.camp = 0; S.pol.debated = false; }

function localElection() {
  const pl = S.pol, n = S.nation;
  const mine = pl.cand && ['council', 'mayor', 'regional'].includes(pl.cand.office) ? pl.cand.office : (pl.office && ['council', 'mayor', 'regional'].includes(pl.office.key) && !pl.office.retiring ? pl.office.key : null);
  runLocal(true);
  if (!mine) { if (pl.office && pl.office.retiring && ['council', 'mayor', 'regional'].includes(pl.office.key)) loseOffice('I retired from local politics.'); return; }
  if (mine === 'council') {
    const won = chance(clamp(0.35 + personalBonus(pl.office && pl.office.key === 'council') / 40 + (pl.party ? 0.1 : 0), 0.05, 0.92));
    endCampaign();
    if (won) { takeOffice('council'); return say(`I won a seat on the ${P().council} of ${S.city}!`, '🗳️', 'Elected!'); }
    if (pl.office && pl.office.key === 'council') loseOffice('I lost my council seat.');
    stat('happy', -6); pl.rep = clamp(pl.rep + 2);
    return say(`I ran for ${P().council} in ${S.city} and lost.`, '🗳️', 'Defeated');
  }
  const res = contest(pl.party, personalBonus(pl.office && pl.office.key === mine) + (mine === 'regional' ? -2 : 0), shares(5), 3);
  const won = res[0].me, title = mine === 'mayor' ? `${P().local} of ${S.city}` : `${P().region} of ${regionOf()}`;
  endCampaign();
  if (won) {
    takeOffice(mine);
    if (mine === 'mayor') n.mayor = { name: `${S.first} ${S.last}`, party: pl.party || null }; else n.regional = { name: `${S.first} ${S.last}`, party: pl.party, place: regionOf() };
    log(`I was elected ${title} with ${res[0].pct}% of the vote!`);
  } else { if (pl.office && pl.office.key === mine) loseOffice('I lost my re-election.'); log(`I lost the race for ${title}.`); stat('happy', -8); pl.rep = clamp(pl.rep + 3); }
  modal({ emoji: won ? '🎉' : '🗳️', title: won ? 'You Won!' : 'Defeated', text: `${title} results:\n${resultLines(res)}`, options: [{ label: 'OK' }] });
}

function nationalElection() {
  const p = P(), n = S.nation, pl = S.pol;
  if (pl.office && pl.office.retiring && (['legis', 'minister'].includes(pl.office.key) || (pl.office.key === 'head' && p.headMode === 'parliament'))) loseOffice('I retired from national politics.');
  const running = (pl.cand && pl.cand.office === 'legis') || (pl.office && ['legis', 'minister', 'head'].includes(pl.office.key) && p.headMode === 'parliament' && !pl.office.retiring) || (pl.office && ['legis', 'minister'].includes(pl.office.key) && !pl.office.retiring);
  // in presidential systems, a legislative election only matters if you're on the ballot
  if (!running && p.headMode !== 'parliament') { runNational(true); return; }
  let personal = '';
  if (running) {
    if (p.elec === 'pr') {
      const sh = shares(3);
      const listSize = 12, myShare = pl.party ? sh[pl.party] + suppress(pl.party) : 2;
      const rank = Math.max(1, Math.round((100 - pl.rep) / 7 - (pl.leader ? 20 : 0) - personalBonus(true) / 3));
      const seatsWon = Math.round(myShare / 100 * listSize * 1.1);
      if (rank <= seatsWon) { if (pl.office && ['head', 'minister'].includes(pl.office.key)) pl.office.terms++; else takeOffice('legis'); personal = `I was #${rank} on the ${pl.party ? partyByName(pl.party).short : 'independent'} list in ${n.district}. My list won ${seatsWon} seats, so I was elected ${p.member}!`; }
      else { if (pl.office && ['legis', 'minister', 'head'].includes(pl.office.key)) loseOffice('My list did not win enough seats.'); personal = `I was #${rank} on my party's list in ${n.district}, but the list only won ${seatsWon} seats. I wasn't elected.`; }
      n.lastPersonal = null;
    } else {
      const res = contest(pl.party, personalBonus(pl.office && pl.office.key !== 'council'), shares(4), 3);
      if (res[0].me) { if (!pl.office || !['legis', 'minister', 'head'].includes(pl.office.key)) takeOffice('legis'); else { pl.office.terms++; pl.office.title = pl.office.key === 'legis' ? officeTitle('legis') : pl.office.title; } personal = `I won ${n.district} with ${res[0].pct}% of the vote!`; }
      else { if (pl.office && ['legis', 'minister', 'head'].includes(pl.office.key)) loseOffice('I lost my seat.'); personal = `I lost in ${n.district}.`; }
      n.lastPersonal = `${n.district} results:\n${resultLines(res)}`;
    }
    endCampaign();
  }
  const wasHead = pl.office && pl.office.key === 'head';
  const summary = runNational(false);
  // parliamentary systems: party leaders who win become head of government
  if (p.headMode === 'parliament') {
    const lead = n.govt[0];
    if (pl.office && pl.leader && pl.party === lead && ['legis', 'minister', 'head'].includes(pl.office.key)) { if (!wasHead) { takeOffice('head'); personal += ` My party won, so I became ${p.head}!`; } n.head = { name: `${S.first} ${S.last}`, party: lead, since: wasHead ? n.head.since : S.age, player: true }; }
    else if (wasHead) { if (pl.office && pl.office.key === 'head') { pl.office = { key: 'legis', title: officeTitle('legis'), since: S.age, approval: 50, terms: 1 }; } personal += ` My party lost power. I am no longer ${p.head}.`; }
    else if (pl.office && pl.office.key === 'legis' && pl.party && n.govt.includes(pl.party) && pl.rep >= 50 && S.age - (pl.legisSince || S.age) >= 3 && chance(0.35)) {
      const port = pick(['Finance', 'Health', 'Education', 'Defence', 'Foreign Affairs', 'Justice', 'Transport', 'Environment']);
      takeOffice('minister', port); personal += ` I was appointed Minister of ${port}!`;
    }
  }
  if (pl.office && pl.office.key === 'minister' && !n.govt.includes(pl.party)) { pl.office = { key: 'legis', title: officeTitle('legis'), since: S.age, approval: 50, terms: 1 }; personal += ' My party left government, so I lost my ministry.'; }
  log(`National election: ${summary}`);
  if (personal) log(personal);
  const full = `${summary}${n.head ? `\n${n.head.player ? 'You are' : n.head.name + ' is'} ${p.headMode === 'parliament' ? p.head : 'leading the ' + p.legis}.` : ''}${personal ? `\n\n${personal}` : ''}${n.lastPersonal && running && p.elec !== 'pr' ? `\n\n${n.lastPersonal}` : ''}`;
  const show = () => modal({ emoji: '🏛️', title: `${p.legis} Election`, text: full, options: [{ label: 'OK' }] }, true);
  if (canVote() && !running) ballot(`It's election day for the ${p.legis}. Which party gets your vote${p.elec === 'mmp' ? ' (party vote)' : ''}?`, n.parties.slice().sort((a, b) => b.support - a.support).slice(0, 6).map(pt => ({ label: `${pt.name} (${ideoName(pt.ideo)})`, party: pt.name })), (party) => { show(); if (party && n.govt[0] === party) stat('happy', 3); return null; });
  else modal({ emoji: '🏛️', title: `${p.legis} Election`, text: full, options: [{ label: 'OK' }] });
}
function ballot(text, choices, after) {
  const comp = P().flags.includes('compulsory');
  modal({ emoji: '🗳️', title: 'Election Day', text, options: choices.map(c => ({ label: c.label, fn: () => { log(`I voted for ${c.party || c.label}.`); karma(1); return after(c.party || c.label); } }))
    .concat([{ label: comp ? 'Skip voting (fine)' : 'Don\'t vote', fn: () => { if (comp) { S.money -= 50; log('I skipped compulsory voting and was fined $50.'); } return after(null); } }]) });
  if (P().flags.includes('sausage') && chance(0.6)) log('I grabbed a democracy sausage at the polling booth.');
}
function headElection() {
  const p = P(), n = S.nation, pl = S.pol;
  const incumbentMe = !!(n.head && n.head.player && pl.office && pl.office.key === 'head');
  if (n.head && n.head.player && !incumbentMe) n.head.player = false;
  const running = (pl.cand && pl.cand.office === 'head') || (incumbentMe && !pl.office.retiring && (!p.headLimit || (pl.headTerms || 0) < p.headLimit));
  const sh = shares(4);
  let res;
  if (running) res = contest(pl.party, personalBonus(incumbentMe) * 0.6, sh, 3);
  else { res = Object.entries(sh).sort((a, b) => b[1] - a[1]).slice(0, 4).map(([k, v]) => ({ name: n.head && n.head.party === k && !n.head.player && S.age - n.head.since < p.headTerm * (p.headLimit || 9) ? n.head.name : partyByName(k).leader, party: k, pct: v + randn() * 3 })); const t = res.reduce((s, r) => s + r.pct, 0); res.forEach(r => r.pct = Math.round(r.pct / t * 1000) / 10); res.sort((a, b) => b.pct - a.pct); }
  let text = `First round:\n${resultLines(res)}`;
  let winner = res[0];
  if (p.twoRound && res[0].pct < 50) {
    const a = res[0], b = res[1];
    const ideoA = a.party ? partyByName(a.party).ideo : 0, ideoB = b.party ? partyByName(b.party).ideo : 0;
    let pa = a.pct, pb = b.pct;
    res.slice(2).forEach(r => { const io = r.party ? partyByName(r.party).ideo : 0; Math.abs(io - ideoA) < Math.abs(io - ideoB) ? pa += r.pct * 0.8 : pb += r.pct * 0.8; });
    pa += randn() * 3; pb += randn() * 3;
    const ta = Math.round(pa / (pa + pb) * 1000) / 10;
    text += `\n\nRunoff:\n${a.me ? '⭐ ' : ''}${a.name}: ${ta}%\n${b.me ? '⭐ ' : ''}${b.name}: ${Math.round((100 - ta) * 10) / 10}%`;
    winner = ta >= 50 ? a : b;
  }
  if (running) {
    endCampaign();
    if (winner.me) { takeOffice('head'); n.head = { name: `${S.first} ${S.last}`, party: pl.party, since: incumbentMe ? n.head.since : S.age, player: true }; log(`I was elected ${p.head} of ${S.country}!`); }
    else { if (incumbentMe) loseOffice(`I lost my re-election as ${p.head}.`); n.head = { name: winner.name, party: winner.party, since: S.age, player: false }; log(`I lost the race for ${p.head}.`); stat('happy', -10); }
  } else {
    if (incumbentMe) loseOffice(`My time as ${p.head} came to an end.`);
    const prev = n.head && n.head.party;
    n.head = { name: winner.name, party: winner.party, since: n.head && n.head.name === winner.name ? n.head.since : S.age, player: false };
    if (prev !== winner.party) npcLaws(partyByName(winner.party));
    log(`${winner.name} (${partyByName(winner.party).short}) was elected ${p.head} of ${S.country}.`);
  }
  const show = () => modal({ emoji: running && winner.me ? '🎉' : '🗳️', title: p.head === 'President' ? 'Presidential Election' : `${p.head} Election`, text, options: [{ label: 'OK' }] }, true);
  if (canVote() && !running) ballot(`Who gets your vote for ${p.head}?`, res.map(r => ({ label: `${r.name} (${partyByName(r.party).short}, ${ideoName(partyByName(r.party).ideo)})`, party: r.party })), () => { show(); return null; });
  else show();
}

/* ---------- pressure on the opposition (dominant-party states) ---------- */
function pressureCheck() {
  const pl = S.pol, p = P();
  if (!pl.enabled || !pl.party || pl.party === p.parties[0][0] || pl.rep < 30 || S.jail) return;
  if (!chance(p.flags.includes('dominant') ? 0.12 : 0.05)) return;
  modal({ emoji: '🚨', title: 'Knock at the Door', text: `Police raided your ${partyByName(pl.party).short} office and are asking questions about "extremism".`, options: [
    { label: 'Stand firm', fn: () => { pl.rep = clamp(pl.rep + 12); if (chance(0.45)) return goToJail(rand(1, 4), 'Extremism (political charges)', 'I refused to back down. '); return 'I refused to back down, and the charges were quietly dropped.'; } },
    { label: 'Leave the country', fn: () => { const c = pick(COUNTRIES.filter(c => !POL[c.name].flags.includes('dominant') && c.name !== S.country)); emigrate(c.name); return null; } },
    { label: 'Join the ruling party', fn: () => { joinParty(p.parties[0][0], true); pl.rep = clamp(pl.rep - 15); karma(-3); return `I switched to ${p.parties[0][0]}. The raids stopped.`; } }
  ] });
}

/* ---------- events for office holders ---------- */
const POL_EVENTS = [
  { id: 'pe_expenses', emoji: '🧾', title: 'Expenses Scandal', text: 'Reporters found you charged a luxury holiday to your office expenses.', options: [
    { label: 'Repay it and apologize', fn: () => { S.money -= 5000; S.pol.office.approval = clamp(S.pol.office.approval - 5); return 'I repaid my expenses and apologized.'; } },
    { label: 'Deny everything', fn: () => { if (chance(0.5)) { S.pol.office.approval = clamp(S.pol.office.approval - 20); S.pol.scandal += 2; return 'I denied the expenses scandal, then the receipts leaked.'; } return 'I denied the expenses scandal and it blew over.'; } },
    { label: 'Blame a staffer', fn: () => { karma(-4); S.pol.office.approval = clamp(S.pol.office.approval - 3); return 'I blamed a junior staffer for my expenses.'; } } ] },
  { id: 'pe_lobby', emoji: '💼', title: 'Lobbyist', setup: () => ({ amt: rand(2, 10) * 10000, ind: pick(['an oil company', 'a tobacco giant', 'a tech firm', 'a property developer', 'a defence contractor']) }),
    text: c => `A lobbyist for ${c.ind} offers you ${fmt(c.amt)} to vote their way.`, options: [
    { label: 'Take the money', fn: c => { S.money += c.amt; S.pol.bribes++; karma(-8); if (chance(0.3)) { S.pol.scandal += 3; if (chance(0.5)) { loseOffice('I resigned over a bribery scandal.'); return goToJail(rand(1, 5), 'Corruption', 'Investigators traced the money. '); } S.pol.office.approval = clamp(S.pol.office.approval - 25); return 'I took a lobbyist\'s bribe, and the press found out.'; } return `I quietly accepted ${fmt(c.amt)} from a lobbyist.`; } },
    { label: 'Report them', fn: () => { karma(5); S.pol.office.approval = clamp(S.pol.office.approval + 6); S.pol.rep = clamp(S.pol.rep + 4); return 'I reported a lobbyist who tried to bribe me.'; } },
    { label: 'Decline politely', fn: () => { karma(2); return 'I declined a lobbyist\'s offer.'; } } ] },
  { id: 'pe_protest', emoji: '📣', title: 'Protest', text: 'Hundreds of protesters have gathered outside your office.', options: [
    { label: 'Go out and listen', fn: () => { S.pol.office.approval = clamp(S.pol.office.approval + rand(2, 8)); return 'I went out to listen to protesters outside my office.'; } },
    { label: 'Ignore them', fn: () => { S.pol.office.approval = clamp(S.pol.office.approval - 3); return 'I ignored protesters outside my office.'; } },
    { label: 'Call the police', fn: () => { S.pol.office.approval = clamp(S.pol.office.approval - rand(4, 12)); return 'I had police clear protesters from outside my office.'; } } ] },
  { id: 'pe_disaster', cond: () => ['mayor', 'regional', 'head', 'minister'].includes(S.pol.office.key), emoji: '🌊', title: 'Disaster', setup: () => ({ d: pick(['Flooding', 'A wildfire', 'An earthquake', 'A heatwave', 'A storm']) }),
    text: c => `${c.d} has hit the area you're responsible for.`, options: [
    { label: 'Visit and fund relief', fn: c => { S.pol.office.approval = clamp(S.pol.office.approval + rand(6, 14)); return `I visited the ${c.d.toLowerCase().replace(/^(a|an) /, '')} zone and fast-tracked relief funding.`; } },
    { label: 'Stay on vacation', fn: c => { S.pol.office.approval = clamp(S.pol.office.approval - rand(10, 20)); S.pol.scandal++; return `I stayed on vacation during ${c.d.toLowerCase()}. The photos went viral.`; } } ] },
  { id: 'pe_interview', emoji: '🎤', title: 'Tough Interview', text: 'A TV host asks a question designed to trip you up.', options: [
    { label: 'Answer honestly', fn: () => { const d = rand(-3, 7); S.pol.office.approval = clamp(S.pol.office.approval + d); return `I answered a tough interview question honestly.`; } },
    { label: 'Dodge the question', fn: () => { S.pol.office.approval = clamp(S.pol.office.approval - 2); return 'I dodged a question in a TV interview.'; } },
    { label: 'Attack the journalist', fn: () => { const d = chance(0.4) ? 6 : -8; S.pol.office.approval = clamp(S.pol.office.approval + d); return d > 0 ? 'I attacked a journalist on live TV and my base loved it.' : 'I attacked a journalist on live TV. It went badly.'; } } ] },
  { id: 'pe_coalition', cond: () => S.pol.office.key === 'head' && S.nation.govt.length > 1, emoji: '🤝', title: 'Coalition Crisis', setup: () => ({ partner: partyByName(S.nation.govt[1]) }), text: c => `${c.partner.name} threatens to quit your coalition unless you give in on a key policy.`, options: [
    { label: 'Compromise', fn: c => { S.pol.office.approval = clamp(S.pol.office.approval - 2); return `I compromised with ${c.partner.short} to keep the coalition together.`; } },
    { label: 'Call their bluff', fn: c => { if (chance(0.5)) return `${c.partner.short} backed down.`; S.nation.nextNat = S.age + 1; return `${c.partner.short} quit the coalition. Snap elections are coming next year.`; } } ] },
  { id: 'pe_summit', cond: () => S.pol.office.key === 'head', emoji: '🌐', title: 'Global Summit', text: 'You\'re representing your country at an international summit.', options: [
    { label: 'Push for a trade deal', fn: () => { const d = rand(-4, 10); S.pol.office.approval = clamp(S.pol.office.approval + d); return d >= 0 ? 'I signed a trade deal at an international summit.' : 'My trade deal collapsed at the summit.'; } },
    { label: 'Give a fiery speech', fn: () => { S.pol.office.approval = clamp(S.pol.office.approval + rand(-5, 8)); return 'I gave a fiery speech at an international summit.'; } } ] }
];
function firePolEvent() { const pool = POL_EVENTS.filter(e => !e.cond || e.cond()); if (pool.length) fireEvent(pick(pool)); }

/* ---------- actions ---------- */
function joinParty(name, quiet) {
  const pl = S.pol;
  if (pl.party && partyByName(pl.party) && partyByName(pl.party).own && name !== pl.party) { const old = partyByName(pl.party); old.leader = npcName(); old.own = false; }
  if (pl.party && pl.party !== name) pl.rep = clamp(pl.rep - 5);
  pl.party = name; pl.leader = !!(partyByName(name) && partyByName(name).own);
  if (!quiet) return say(`I joined ${name}.`, '🎟️', 'Party Member');
}
function leaveParty() {
  const pl = S.pol, pt = myParty();
  if (pt && pt.own) { pt.own = false; pt.leader = npcName(); }
  log(`I left ${pl.party}.`); pl.party = null; pl.leader = false; pl.rep = clamp(pl.rep - 3);
}
function foundParty() {
  const p = P();
  if (S.age < 18) return say('You must be 18 to register a political party.', '🚫', '', { nolog: true });
  if (p.flags.includes('oneparty')) {
    return confirmThen('Founding an opposition party is illegal here. Do it anyway?', () => { if (chance(0.75)) return goToJail(rand(3, 8), 'Subversion of State Power', 'I tried to found an independent political party. '); S.pol.rep = clamp(S.pol.rep + 10); return 'I secretly founded an underground political movement. For now, no one has noticed.'; });
  }
  if (S.money < 5000) return say('Registering a party costs $5,000 in fees and signature drives.', '💳', '', { nolog: true });
  modal({ emoji: '🏗️', title: 'Found a Party', text: 'What will your party be called?', input: { placeholder: 'e.g. The Common Ground Party', max: 40 }, options: [
    { label: 'Next', fn: (val) => {
      const name = (val || '').trim() || `${S.last} Movement`;
      if (S.nation.parties.some(x => x.name.toLowerCase() === name.toLowerCase())) return { text: 'A party with that name already exists.', nolog: true, emoji: '🚫', title: 'Name Taken' };
      modal({ emoji: '🧭', title: name, text: 'Where does your party stand?', options: [[-75, 'Far-left'], [-45, 'Left'], [-20, 'Centre-left'], [0, 'Centre'], [20, 'Centre-right'], [45, 'Right'], [75, 'Far-right']].map(([v, l]) => ({ label: l, fn: () => {
        S.money -= 5000;
        const used = S.nation.parties.map(x => x.color);
        const pt = { name, short: name.split(/\s+/).filter(w => /^[A-ZÀ-Ý]/.test(w)).map(w => w[0]).join('').slice(0, 4) || name.slice(0, 3).toUpperCase(), ideo: v, color: PARTY_COLORS.find(c => !used.includes(c)) || pick(PARTY_COLORS), support: 0.5, leader: `${S.first} ${S.last}`, own: true, members: 40, founded: S.age };
        S.nation.parties.push(pt); S.nation.lean[pt.name] = rand(-3, 6);
        normSupport(S.nation.parties);
        joinParty(name, true); S.pol.leader = true; S.pol.rep = clamp(S.pol.rep + 8);
        return { emoji: '🎉', title: 'Party Founded', text: `I founded ${name}, a ${l.toLowerCase()} party, and became its leader.` };
      } })) }, true);
      return null;
    } },
    { label: 'Cancel' }
  ] });
}
function growParty(kind) {
  const pt = myParty(), pl = S.pol;
  if (!useAct('grow', 3)) return say('Your volunteers need a rest. Try again next year.', '😮‍💨', '', { nolog: true });
  if (kind === 'recruit') { const m = rand(20, 200) + Math.round(fame() * 20); pt.members += m; pt.support += 0.2; return say(`I recruited ${m.toLocaleString()} new members to ${pt.short}.`, '🙋', 'Recruitment'); }
  if (kind === 'rally') { if (pl.funds < 5000) return say('A national rally costs $5,000 from campaign funds.', '💳', '', { nolog: true }); pl.funds -= 5000; pt.support += rand(5, 15) / 10; pt.members += rand(100, 600); pl.rep = clamp(pl.rep + 3); return say(`I held a national rally for ${pt.name}.`, '📣', 'Rally'); }
  if (kind === 'media') { if (pl.funds < 20000) return say('A media blitz costs $20,000 from campaign funds.', '💳', '', { nolog: true }); pl.funds -= 20000; pt.support += rand(10, 25) / 10 + fame() / 50; return say(`I ran a nationwide media blitz for ${pt.name}.`, '📺', 'Media Blitz'); }
}
function volunteer() {
  if (!useAct('volunteer', 2)) return say('You\'ve done plenty of volunteering this year.', '😮‍💨', '', { nolog: true });
  const g = rand(2, 6); S.pol.rep = clamp(S.pol.rep + g); stat('happy', 1);
  return say(S.pol.party ? `I knocked on doors and made phone calls for ${S.pol.party}.` : `I volunteered for a local campaign in ${S.city}.`, '🤝', 'Volunteering');
}
function publicSpeaking(kind) {
  if (!useAct('speak', 2)) return say('You\'ve been in the spotlight enough this year.', '🎤', '', { nolog: true });
  const good = chance(0.45 + S.stats.smarts / 250 + S.stats.looks / 500);
  const g = good ? rand(3, 8) : -rand(1, 4);
  S.pol.rep = clamp(S.pol.rep + g);
  if (S.pol.office) S.pol.office.approval = clamp(S.pol.office.approval + Math.round(g / 2));
  const what = { speech: 'gave a public speech', oped: 'wrote an op-ed in the newspaper', tv: 'appeared on a TV debate show', protest: 'led a protest march' }[kind];
  return say(`I ${what}. ${good ? 'People loved it.' : 'It didn\'t go well.'}`, '🎤', good ? 'Well Received' : 'Flop');
}
function fundraise() {
  if (!useAct('fund', 2)) return say('Donors are tapped out this year.', '💸', '', { nolog: true });
  const amt = Math.round((S.pol.rep * rand(40, 160) + (S.pol.party ? 2000 : 300) + fame() * 300) * (S.pol.office ? 2 : 1));
  S.pol.funds += amt;
  return say(`I held a fundraiser and raised ${fmt(amt)} for my campaign fund.`, '💸', 'Fundraiser');
}
function donateToCampaign() {
  const amt = Math.min(Math.max(0, S.money), 10000);
  if (!amt) return say('You have no money to donate.', '💳', '', { nolog: true });
  S.money -= amt; S.pol.funds += amt;
  return say(`I put ${fmt(amt)} of my own money into my campaign fund.`, '🏦', '');
}
function officeOptions() {
  const p = P(), n = S.nation, pl = S.pol, out = [];
  const has = k => pl.office && pl.office.key === k;
  const add = (key, label, req, when, fee) => out.push({ key, label, req, when, fee });
  add('council', `${p.council} (${S.city})`, S.age < 18 ? 'Must be 18+' : null, n.nextLocal, 500);
  if (p.flags.includes('appointedMayors')) out.push({ key: 'appoint', label: `${p.local} of ${S.city} (appointed by the Crown)`, req: S.age < 25 ? 'Must be 25+' : pl.rep < 40 ? 'Needs 40% reputation' : !pl.party || !n.govt.includes(pl.party) ? 'Your party must be in government' : null, when: null, fee: 0 });
  else add('mayor', `${p.local} of ${S.city}`, S.age < 21 ? 'Must be 21+' : pl.rep < 15 ? 'Needs 15% reputation' : null, n.nextLocal, 2000);
  if (p.region && regionOf()) add('regional', `${p.region} of ${regionOf()}`, S.age < 25 ? 'Must be 25+' : pl.rep < 30 ? 'Needs 30% reputation' : null, n.nextLocal, 5000);
  add('legis', `${p.member}${p.elec === 'pr' ? ` (${n.district})` : ` for ${n.district}`}`, S.age < p.minAge ? `Must be ${p.minAge}+` : pl.rep < 20 ? 'Needs 20% reputation' : null, n.nextNat, 5000);
  if (p.headMode === 'direct') add('head', `${p.head} of ${S.country}`, S.age < p.headMinAge ? `Must be ${p.headMinAge}+` : pl.rep < 50 ? 'Needs 50% reputation' : (p.headLimit && (pl.headTerms || 0) >= p.headLimit) ? `Term limit reached (${p.headLimit})` : null, n.nextHead, 50000);
  return out.filter(o => !has(o.key));
}
function registerCandidacy(o) {
  const pl = S.pol, p = P();
  if (pl.cand) return say(`You're already running for ${pl.cand.label}.`, '🗳️', '', { nolog: true });
  if (o.key === 'appoint') {
    if (!useAct('appoint', 1)) return say('Your application is still under review.', '📨', '', { nolog: true });
    if (chance(0.25 + pl.rep / 300)) { takeOffice('mayor'); S.nation.mayor = { name: `${S.first} ${S.last}`, party: pl.party }; return say(`The Crown appointed me ${p.local} of ${S.city}!`, '👑', 'Appointed'); }
    return say(`My application to become ${p.local} of ${S.city} was turned down.`, '📨', 'Not Selected');
  }
  if (o.key === 'head' && pl.party && !(myParty() && myParty().own)) {
    // party primary / nomination
    if (!chance(clamp(0.15 + pl.rep / 120 + fame() / 300 - (pl.leader ? -0.3 : 0), 0.05, 0.95))) { pl.rep = clamp(pl.rep + 2); return say(`I sought the ${pl.party} nomination for ${p.head} but lost the primary.`, '🗳️', 'Lost the Primary'); }
    log(`I won the ${pl.party} nomination for ${p.head}!`);
  }
  const fee = o.fee;
  if (pl.funds + S.money < fee) return say(`The filing fee and paperwork cost ${fmt(fee)}.`, '💳', '', { nolog: true });
  const fromFunds = Math.min(pl.funds, fee); pl.funds -= fromFunds; S.money -= fee - fromFunds;
  pl.cand = { office: o.key, label: o.label, age: o.when };
  pl.camp = 0; pl.debated = false;
  return say(`I registered as a candidate for ${o.label}. Election in ${Math.max(0, o.when - S.age)} year${o.when - S.age === 1 ? '' : 's'}.`, '📝', 'Candidate');
}
function campaign(kind) {
  const pl = S.pol;
  if (!useAct('camp', 3)) return say('You\'ve campaigned all you can this year.', '😮‍💨', '', { nolog: true });
  if (kind === 'doors') { pl.camp += 0.6; stat('health', -1); return say('I went door-to-door meeting voters.', '🚪', 'Door Knocking'); }
  if (kind === 'rally') { if (pl.funds < 2000) return say('A rally costs $2,000 from campaign funds.', '💳', '', { nolog: true }); pl.funds -= 2000; pl.camp += 0.8 + pl.rep / 100; return say('I held a campaign rally.', '📣', 'Rally'); }
  if (kind === 'ads') { if (pl.funds < 10000) return say('An ad campaign costs $10,000.', '💳', '', { nolog: true }); pl.funds -= 10000; pl.camp += 1.5; return say('I ran TV and online ads.', '📺', 'Ad Campaign'); }
  if (kind === 'social') { const b = Math.round(fame() / 30 * 10) / 10; pl.camp += b; return say(`I campaigned on social media${b >= 2 ? ' and my followers showed up for me' : ', but I don\'t have much of a following'}.`, '📱', 'Online Campaign'); }
  if (kind === 'debate') {
    if (pl.debated) return say('You already debated this campaign.', '🎙️', '', { nolog: true });
    pl.debated = true;
    modal({ emoji: '🎙️', title: 'Candidate Debate', text: 'Your opponent says you have no real plan. How do you respond?', options: [
      { label: 'Lay out your policy plan', fn: () => { const d = S.stats.smarts > 55 ? rand(1, 3) : rand(-2, 1); pl.camp += d; return `I laid out my policy plan in the debate.${d > 2 ? ' Commentators said I won.' : ''}`; } },
      { label: 'Zinger: "At least I have a plan for my hair."', fn: () => { const d = chance(0.5) ? 2 : -2; pl.camp += d; return d > 0 ? 'My debate zinger went viral.' : 'My debate zinger fell flat.'; } },
      { label: 'Attack their record', fn: () => { const d = rand(-2, 3); pl.camp += d; return 'I attacked my opponent\'s record in the debate.'; } }
    ] });
  }
}
function propose(scope) { openSheet(scope === 'local' ? 'Local Proposals' : 'Propose a Law', () => scope === 'local' ? localProposals() : nationalProposals()); }
function localProposals() {
  return LOCAL_ISSUES.map(([label, lean, icon]) => ({ icon, title: label, fn: () => {
    if (!useAct('policy', 2)) return say('The agenda is full until next year.', '📋', '', { nolog: true });
    const pl = S.pol, chancePass = pl.office.key === 'council' ? 0.45 : 0.7;
    if (!chance(chancePass)) { pl.office.approval = clamp(pl.office.approval - 2); return say(`My proposal to ${label.toLowerCase()} was voted down.`, '❌', 'Rejected'); }
    const party = myParty(); const fit = party ? 1 - Math.abs(party.ideo - lean) / 120 : 0.5;
    const d = Math.round(rand(-2, 6) + fit * 3); pl.office.approval = clamp(pl.office.approval + d); pl.rep = clamp(pl.rep + 2);
    return say(`I got approval to ${label.toLowerCase()} in ${S.city}. ${d >= 0 ? 'Residents are happy.' : 'Some residents are angry.'}`, icon, 'Passed');
  } }));
}
function nationalProposals() {
  const items = [{ html: '<p class="muted">Laws passed here really change the game, from taxes on your salary to doctor costs and crime.</p>' }];
  for (const k in ISSUES) {
    const I = ISSUES[k], cur = law(k);
    items.push({ h: `${I.icon} ${I.name}${cur != null ? ` · now: ${I.opts[cur][0]}` : ''}` });
    I.opts.forEach((o, i) => { if (cur !== i) items.push({ icon: i ? '⬇️' : '⬆️', title: o[0], sub: I.effect[i], fn: () => passLaw(k, i) }); });
  }
  return items;
}
function passLaw(k, i) {
  const pl = S.pol, n = S.nation, I = ISSUES[k], key = pl.office.key;
  if (!useAct('policy', key === 'head' ? 3 : 2)) return say('Your legislative agenda is full this year.', '📋', '', { nolog: true });
  const inGovt = pl.party && n.govt.includes(pl.party);
  let p = key === 'head' ? (P().headMode === 'direct' ? 0.45 + (n.govt[0] === pl.party ? 0.3 : 0) : (n.majority ? 0.8 : 0.55)) : key === 'minister' ? 0.5 : 0.12 + (inGovt ? 0.25 : 0) + pl.rep / 400;
  const party = myParty(); const lean = I.opts[i][1];
  if (party && Math.sign(lean) !== Math.sign(party.ideo) && Math.abs(party.ideo) > 15) p -= 0.15;
  if (!chance(clamp(p, 0.03, 0.95))) { pl.office.approval = clamp(pl.office.approval - 2); return say(`My bill to ${I.opts[i][0].toLowerCase()} failed in the ${P().legis}.`, '❌', 'Bill Defeated'); }
  n.laws[k] = i;
  const mood = n.mood[k] * (i === 0 ? 1 : -1);
  const d = Math.round(mood * 10 + rand(-2, 3));
  pl.office.approval = clamp(pl.office.approval + d); pl.rep = clamp(pl.rep + 3);
  if (party && Math.sign(lean) !== Math.sign(party.ideo) && Math.abs(party.ideo) > 15) { party.support -= 0.5; log(`Members of ${party.short} were unhappy I broke with the party line.`); }
  return say(`My law to ${I.opts[i][0].toLowerCase()} passed! ${I.effect[i]}. ${d >= 3 ? 'The public mostly supports it.' : d <= -3 ? 'It\'s unpopular with the public.' : 'Public opinion is split.'}`, I.icon, 'Law Passed');
}
function challengeLeader() {
  const pl = S.pol, pt = myParty();
  if (!useAct('leader', 1)) return say('You can only challenge once a year.', '⚔️', '', { nolog: true });
  const yrs = S.age - (pl.legisSince || pl.office.since);
  if (yrs < 6) return say(`Party members won't back a newcomer. Serve at least 6 years in the ${P().legis} first (${yrs} so far).`, '⚔️', '', { nolog: true });
  if (chance(clamp(0.03 + (pl.rep - 60) / 150 + Math.min(yrs, 12) * 0.02 + fame() / 600 + (pl.office.key === 'minister' ? 0.08 : 0), 0.02, 0.35))) {
    const old = pt.leader; pt.leader = `${S.first} ${S.last}`; pl.leader = true; pl.rep = clamp(pl.rep + 8);
    let extra = '';
    if (P().headMode === 'parliament' && S.nation.govt[0] === pt.name) { takeOffice('head'); S.nation.head = { name: `${S.first} ${S.last}`, party: pt.name, since: S.age, player: true }; extra = ` Because ${pt.short} leads the government, I became ${P().head}!`; }
    return say(`I defeated ${old} to become leader of ${pt.name}.${extra}`, '👑', 'Party Leader');
  }
  pl.rep = clamp(pl.rep - 6); return say(`I challenged ${pt.leader} for the leadership of ${pt.short} and lost.`, '⚔️', 'Challenge Failed');
}
function chinaPromote() {
  const pl = S.pol;
  if (!useAct('promo_c', 1)) return say('Promotions are decided once a year.', '📜', '', { nolog: true });
  const r = pl.office ? pl.office.rank : 0;
  if (r >= CHINA_RANKS.length - 1) return say('You already lead the Party.', '👑', '', { nolog: true });
  const minAge = [18, 22, 28, 33, 40, 48, 55, 58][r + 1], minYears = [0, 2, 3, 3, 4, 5, 5, 5][r + 1];
  if (S.age < minAge) return say(`Officials at the next level are rarely younger than ${minAge}.`, '📜', '', { nolog: true });
  if (pl.office && S.age - pl.office.since < minYears) return say(`You need ${minYears} years at your current rank before promotion.`, '📜', '', { nolog: true });
  if (chance(clamp(0.12 + pl.rep / 300 + S.stats.smarts / 600 + pl.guanxi * 0.04 - r * 0.06, 0.02, 0.6))) {
    pl.office = { key: 'china', rank: r + 1, title: CHINA_RANKS[r + 1], since: S.age, approval: 60, terms: 1 };
    pl.history.push(`${CHINA_RANKS[r + 1]} (age ${S.age})`); pl.rep = clamp(pl.rep + 6); stat('happy', 8);
    if (S.job && r + 1 >= 2) { log(`I left my job at ${S.job.company} for party work.`); endJob(); }
    if (r + 1 === CHINA_RANKS.length - 1) S.nation.head = { name: `${S.first} ${S.last}`, party: 'Communist Party', since: S.age, player: true };
    return say(`I was promoted to ${CHINA_RANKS[r + 1]}!`, '📈', 'Promoted');
  }
  return say('I was passed over for promotion this year.', '📜', 'Passed Over');
}
function guanxi() {
  const pl = S.pol, cost = 2000 * (1 + (pl.office ? pl.office.rank : 0));
  if (S.money < cost) return say(`Banquets and gifts for officials cost ${fmt(cost)}.`, '💳', '', { nolog: true });
  if (!useAct('guanxi', 1)) return say('You already hosted a banquet this year.', '🍲', '', { nolog: true });
  S.money -= cost; pl.guanxi++; karma(-2);
  if (pl.guanxi > 3 && chance(0.12 * (pl.guanxi - 3))) { pl.office = null; return say(goToJail(rand(3, 10), 'Corruption', 'An anti-corruption probe uncovered my gifts to officials. ').text, '🚨', 'Investigated', { nolog: true }); }
  return say('I hosted a banquet and built connections (guanxi) with senior officials.', '🍲', 'Guanxi');
}

/* ---------- sheets ---------- */
function explainPolitics() {
  const p = P();
  const parts = [`<b>${esc(S.country)}</b> is a ${esc(p.system.toLowerCase())}.`];
  if (p.headMode === 'party') parts.push(`The ${esc(p.parties[0][0])} holds all real power. There are no competitive elections. You rise by joining the party and climbing its ranks, all the way to ${esc(p.head)}.`);
  else {
    parts.push(p.headMode === 'direct' ? `Voters elect the <b>${esc(p.head)}</b> directly every ${p.headTerm} years${p.twoRound ? ', with a runoff if nobody gets 50%' : ''}${p.headLimit ? ` (max ${p.headLimit} term${p.headLimit > 1 ? 's' : ''})` : ''}.` : `The party or coalition with a majority of the <b>${p.seats}</b> seats in the ${esc(p.legis)} forms the government, and its leader becomes <b>${esc(p.head)}</b>.`);
    parts.push({ fptp: `Each ${esc(p.district)} elects one ${esc(p.member)}. Whoever gets the most votes wins.`, tworound: `Each ${esc(p.district)} elects one ${esc(p.member)}, with a second round if needed.`,
      pr: `Seats are shared out in proportion to each party's votes${p.threshold ? ` (parties need ${p.threshold}% to get in)` : ''}. Candidates are elected from ranked party lists, so your list position matters.`,
      mixed: `About half the ${p.seats} seats are won in single-member districts; the rest are shared out by party vote.`, mmp: `You have two votes: one for your local ${esc(p.district)} MP and one for a party. The party vote decides the overall share of seats${p.threshold ? ` (${p.threshold}% threshold)` : ''}.` }[p.elec]);
    parts.push(`${esc(p.legis)} elections are every ${p.term} years; local elections every ${p.localTerm}. Voting age: ${p.votingAge}.`);
  }
  if (p.note && p.headMode !== 'party') parts.push(esc(p.note));
  return parts.map(x => `<p>${x}</p>`).join('');
}
function seatBar() {
  const n = S.nation, p = P();
  const total = Object.values(n.seats).reduce((a, b) => a + b, 0) || 1;
  const order = n.parties.filter(pt => n.seats[pt.name] > 0).sort((a, b) => a.ideo - b.ideo);
  return `<div class="seatbar" role="img" aria-label="Seats by party">${order.map(pt => `<i style="width:${n.seats[pt.name] / total * 100}%;background:${pt.color}" title="${esc(pt.name)}: ${n.seats[pt.name]}"></i>`).join('')}<b class="majline"></b></div>
    <div class="muted small">Majority: ${Math.floor(total / 2) + 1} of ${p.seats} seats</div>
    <div class="legend">${n.parties.slice().sort((a, b) => (n.seats[b.name] || 0) - (n.seats[a.name] || 0) || b.support - a.support).map(pt => `<div class="lg"><span class="dot" style="background:${pt.color}"></span><span class="lg-n">${esc(pt.name)}${n.govt.includes(pt.name) ? ' <em>gov</em>' : ''}${pt.own ? ' ⭐' : ''}</span><span class="lg-v">${n.seats[pt.name] || 0} seats · ${pt.support}% poll</span></div>`).join('')}</div>`;
}
function partyDot(name) { const pt = name && partyByName(name); return pt ? `<span class="dot" style="background:${pt.color}"></span>${esc(pt.short)}` : 'Independent'; }
function politicsSheet() {
  polInit();
  const p = P(), n = S.nation, pl = S.pol, items = [];
  items.push({ html: `<div class="pol-head"><span class="pol-flag">${countryOf().flag}</span><div class="ctitle">Politics in ${esc(S.country)}</div></div><div class="pol-explain">${explainPolitics()}</div>` });
  const rows = [[p.head, n.head ? `${esc(n.head.player ? 'You' : n.head.name)} · ${partyDot(n.head.party)}` : '—'],
    ['Government', n.govt.map(partyDot).join(' + ') + (n.govt.length && !n.majority ? ' (minority)' : '')],
    [p.flags.includes('appointedMayors') ? `${p.local} (appointed)` : p.local, n.mayor ? `${esc(n.mayor.name)} · ${partyDot(n.mayor.party)}` : '—']];
  if (n.regional) rows.push([`${p.region} of ${regionOf()}`, `${esc(n.regional.name)} · ${partyDot(n.regional.party)}`]);
  if (n.rep) rows.push([`Your ${p.member} (${n.district})`, `${esc(n.rep.name)} · ${partyDot(n.rep.party)}`]);
  else if (!p.flags.includes('oneparty')) rows.push(['Your electoral area', esc(n.district)]);
  if (!p.flags.includes('oneparty')) { rows.push([`Next ${p.legis} election`, `in ${n.nextNat - S.age} yr`]); if (p.headMode === 'direct') rows.push([`Next ${p.head} election`, `in ${n.nextHead - S.age} yr`]); rows.push(['Next local election', `in ${n.nextLocal - S.age} yr`]); }
  items.push({ html: `<div class="ctitle sm">${esc(p.legis)}</div>${seatBar()}${rows.map(([k, v]) => `<div class="kv"><span>${esc(k)}</span><b>${v}</b></div>`).join('')}` });
  items.push({ icon: '🗺️', title: 'Election map', sub: p.elec === 'pr' || p.elec === 'none' ? 'Seats won in each region' : `Who holds each ${p.district}`, fn: () => openSheet('Election Map', mapSheet) });
  items.push({ icon: '🎟️', title: 'Parties', sub: `${n.parties.length} parties`, fn: () => openSheet('Parties', partiesSheet) });
  items.push({ icon: '📜', title: 'National laws', sub: `${Object.keys(n.laws).length} in force`, fn: () => openSheet('National Laws', lawsSheet) });

  items.push({ h: 'Your Political Career' });
  const pt = myParty();
  items.push({ html: `<div class="kv"><span>Party</span><b>${pl.party ? partyDot(pl.party) + (pl.leader ? ' (Leader)' : '') : 'None'}</b></div>
    <div class="kv"><span>Position</span><b>${pl.office ? esc(pl.office.title) : pl.cand ? `Candidate: ${esc(pl.cand.label)}` : 'Citizen'}</b></div>
    ${pl.office && pl.office.key !== 'china' ? `<div class="kv"><span>Approval rating</span><b>${pl.office.approval}%</b></div>${barHtml(pl.office.approval)}` : ''}
    <div class="kv"><span>Reputation</span><b>${pl.rep}%</b></div>${barHtml(pl.rep)}
    ${p.flags.includes('oneparty') ? `<div class="kv"><span>Guanxi (connections)</span><b>${pl.guanxi}</b></div>` : `<div class="kv"><span>Campaign fund</span><b>${fmt(pl.funds)}</b></div>`}
    ${pl.cand ? `<div class="kv"><span>Campaign strength</span><b>${pl.camp >= 0 ? '+' : ''}${Math.round(pl.camp * 10) / 10}</b></div><div class="kv"><span>Election</span><b>in ${Math.max(0, pl.cand.age - S.age)} yr</b></div>` : ''}` });
  if (S.jail) return items.concat([{ html: '<p class="muted">You can\'t do politics from prison.</p>' }]);
  if (S.age < 14) return items.concat([{ html: '<p class="muted">Politics opens up at 14. Until then, you can watch elections happen.</p>' }]);

  if (p.flags.includes('oneparty')) {
    if (!pl.party) items.push({ icon: '🟥', title: `Apply to join the ${p.parties[0][0]}`, sub: 'Must be 18+', disabled: S.age < 18, fn: () => { if (!useAct('cjoin', 1)) return say('Wait for your application to be reviewed.', '📨', '', { nolog: true }); if (S.record.length || !chance(0.4 + S.stats.smarts / 250)) return say('My party application was rejected.', '📨', 'Rejected'); pl.party = p.parties[0][0]; pl.office = { key: 'china', rank: 0, title: CHINA_RANKS[0], since: S.age, approval: 60, terms: 1 }; return say(`I was admitted to the ${p.parties[0][0]}.`, '🟥', 'Party Member'); } });
    else { items.push({ icon: '📈', title: 'Seek promotion', sub: pl.office ? `Next: ${CHINA_RANKS[pl.office.rank + 1] || '—'}` : '', fn: chinaPromote }); items.push({ icon: '🍲', title: 'Build guanxi', sub: 'Gifts and banquets for officials (risky)', fn: guanxi }); items.push({ icon: '📖', title: 'Study party theory', sub: 'Reputation', fn: () => { if (!useAct('theory', 2)) return say('You\'ve studied enough this year.', '📖', '', { nolog: true }); pl.rep = clamp(pl.rep + rand(2, 5)); return say('I studied party theory and attended political education sessions.', '📖', ''); } }); }
    items.push({ icon: '🏗️', title: 'Found an independent party', sub: 'Illegal', cls: 'danger', fn: foundParty });
    return items;
  }
  items.push({ icon: '🤝', title: 'Volunteer', sub: 'Build reputation', fn: volunteer });
  items.push({ icon: '🎤', title: 'Give a public speech', fn: () => publicSpeaking('speech') });
  if (S.age >= 16) { items.push({ icon: '📰', title: 'Write an op-ed', fn: () => publicSpeaking('oped') }); items.push({ icon: '📣', title: 'Lead a protest march', fn: () => publicSpeaking('protest') }); }
  items.push({ h: 'Party' });
  if (pl.party) {
    items.push({ icon: '🎟️', title: pl.party, sub: `${ideoName(pt.ideo)} · ${pt.support}% in polls${pt.own ? ` · ${pt.members.toLocaleString()} members` : ''}`, fn: () => openSheet(pt.name, () => partySheet(pt)) });
    if (pt.own) { items.push({ icon: '🙋', title: 'Recruit members', fn: () => growParty('recruit') }); items.push({ icon: '📣', title: 'National rally', sub: '$5,000 from campaign fund', fn: () => growParty('rally') }); items.push({ icon: '📺', title: 'Media blitz', sub: '$20,000 from campaign fund', fn: () => growParty('media') }); }
    else if (pl.office && ['legis', 'minister', 'head'].includes(pl.office.key) && !pl.leader) items.push({ icon: '⚔️', title: 'Challenge for party leadership', sub: `Current leader: ${pt.leader}`, fn: challengeLeader });
    items.push({ icon: '🚪', title: 'Leave party', cls: 'danger', fn: () => confirmThen(`Leave ${pl.party}?`, () => { leaveParty(); return null; }) });
  } else items.push({ icon: '🎟️', title: 'Join a party', sub: 'Browse parties', fn: () => openSheet('Parties', partiesSheet) });
  items.push({ icon: '🏗️', title: 'Found your own party', sub: '$5,000 · 18+', fn: foundParty });
  if (S.age >= 18) {
    items.push({ h: 'Elections' });
    items.push({ icon: '💸', title: 'Hold a fundraiser', fn: fundraise });
    items.push({ icon: '🏦', title: 'Donate to your campaign', sub: 'Up to $10,000 of your money', fn: donateToCampaign });
    if (!pl.cand) items.push({ icon: '🗳️', title: 'Run for office', sub: 'See available races', fn: () => openSheet('Run for Office', runSheet) });
    else {
      items.push({ icon: '🚪', title: 'Knock on doors', fn: () => campaign('doors') });
      items.push({ icon: '📣', title: 'Campaign rally', sub: '$2,000', fn: () => campaign('rally') });
      items.push({ icon: '📺', title: 'Ad campaign', sub: '$10,000', fn: () => campaign('ads') });
      items.push({ icon: '📱', title: 'Social media campaign', sub: `Your fame: ${fame()}`, fn: () => campaign('social') });
      items.push({ icon: '🎙️', title: 'Debate your opponent', fn: () => campaign('debate') });
      items.push({ icon: '✖️', title: 'Drop out of the race', cls: 'danger', fn: () => confirmThen('Withdraw your candidacy?', () => { const l = pl.cand.label; endCampaign(); return `I dropped out of the race for ${l}.`; }) });
    }
  }
  if (pl.office) {
    items.push({ h: pl.office.title });
    const local = ['council', 'mayor', 'regional'].includes(pl.office.key);
    items.push({ icon: '📋', title: local ? 'Propose a local policy' : 'Propose a law', fn: () => propose(local ? 'local' : 'national') });
    items.push({ icon: '🏛️', title: 'Hold a town hall', fn: () => { if (!useAct('townhall', 2)) return say('You\'ve held enough town halls this year.', '🏛️', '', { nolog: true }); const d = rand(-2, 7); pl.office.approval = clamp(pl.office.approval + d); return say(`I held a town hall meeting. ${d > 2 ? 'It went great.' : d < 0 ? 'People yelled at me.' : 'It was fine.'}`, '🏛️', 'Town Hall'); } });
    if (pl.office.key === 'head' && p.headMode === 'parliament') items.push({ icon: '🗳️', title: 'Call a snap election', sub: 'Election next year', fn: () => confirmThen('Call an early election for next year?', () => { S.nation.nextNat = S.age + 1; return 'I called a snap election for next year.'; }) });
    items.push({ icon: pl.office.retiring ? '↩️' : '🌅', title: pl.office.retiring ? 'Seek re-election after all' : 'Don\'t seek re-election', fn: () => { pl.office.retiring = !pl.office.retiring; return say(pl.office.retiring ? 'I announced I won\'t run again.' : 'I announced I will run for re-election.', '📢', ''); } });
    items.push({ icon: '✋', title: 'Resign', cls: 'danger', fn: () => confirmThen(`Resign as ${pl.office.title}?`, () => { const t = pl.office.title; if (pl.office.key === 'head') S.nation.head = { name: myParty() ? npcName() : npcName(), party: pl.party, since: S.age, player: false }; pl.office = null; return `I resigned as ${t}.`; }) });
  }
  return items;
}
function runSheet() {
  const opts = officeOptions();
  const items = [{ html: '<p class="muted">Register now, then campaign until election day. Reputation, campaign funds, your party\'s popularity, fame and looks all affect your vote share.</p>' }];
  opts.forEach(o => items.push({ icon: o.req ? '🔒' : '🗳️', title: o.label, sub: o.req || (o.when != null ? `Election in ${Math.max(0, o.when - S.age)} yr · filing fee ${fmt(o.fee)}` : 'Apply for appointment'), cls: o.req ? 'locked' : '', fn: o.req ? null : () => { registerCandidacy(o); stack.pop(); } }));
  return items;
}
function partiesSheet() {
  const n = S.nation;
  return n.parties.slice().sort((a, b) => b.support - a.support).map(pt => ({ icon: `<span class="dot big-dot" style="background:${pt.color}"></span>`, title: pt.name + (pt.own ? ' ⭐' : ''), sub: `${ideoName(pt.ideo)} · ${pt.support}% · ${n.seats[pt.name] || 0} seats${n.govt.includes(pt.name) ? ' · in government' : ''}`, fn: () => openSheet(pt.name, () => partySheet(pt)) }));
}
function partySheet(pt) {
  const n = S.nation, pl = S.pol, mine = pl.party === pt.name;
  const items = [{ html: `<div class="big"><span class="dot huge-dot" style="background:${pt.color}"></span></div><div class="ctitle">${esc(pt.name)}</div><div class="muted">${esc(pt.short)} · ${ideoName(pt.ideo)}</div>
    <div class="kv"><span>Leader</span><b>${esc(pt.own || (mine && pl.leader) ? 'You' : pt.leader)}</b></div><div class="kv"><span>Polling</span><b>${pt.support}%</b></div>${barHtml(Math.min(100, pt.support * 2))}
    <div class="kv"><span>Seats</span><b>${n.seats[pt.name] || 0}</b></div><div class="kv"><span>Status</span><b>${n.govt[0] === pt.name ? 'Leads government' : n.govt.includes(pt.name) ? 'Coalition partner' : 'Opposition'}</b></div>
    <div class="ideo"><span>Left</span><div class="ideo-track"><i style="left:${(pt.ideo + 100) / 2}%;background:${pt.color}"></i></div><span>Right</span></div>
    <p class="muted">Typical positions: ${Object.values(ISSUES).map(I => I.opts.find(o => Math.sign(o[1]) === Math.sign(pt.ideo || -1))).filter(Boolean).sort(() => Math.random() - 0.5).slice(0, 4).map(o => o[0].toLowerCase()).join('; ')}.</p>` }];
  if (S.age >= 14 && !S.jail && !mine && !P().flags.includes('oneparty')) items.push({ icon: '🎟️', title: `Join ${pt.short}`, fn: () => confirmThen(`Join ${pt.name}${pl.party ? ` and leave ${pl.party}` : ''}?`, () => { joinParty(pt.name, true); return `I joined ${pt.name}.`; }) });
  return items;
}
function lawsSheet() {
  const items = [{ html: '<p class="muted">Laws are passed by whoever holds power, and that could be you. They change things in your life.</p>' }];
  for (const k in ISSUES) { const I = ISSUES[k], cur = law(k); items.push({ icon: I.icon, title: I.name, sub: cur == null ? 'No change from the default' : `${I.opts[cur][0]} · ${I.effect[cur]}` }); }
  return items;
}
function mapSheet() {
  const n = S.nation, items = [{ html: `<p class="muted">${esc(n.lastResult || '')}</p>` }];
  for (const r of n.map) {
    items.push({ h: r.place });
    if (r.list) items.push({ html: `<div class="list-seats">${Object.entries(r.list).filter(([, v]) => v > 0).sort((a, b) => b[1] - a[1]).map(([k, v]) => `<span class="ls" style="--c:${partyByName(k) ? partyByName(k).color : '#888'}">${esc(partyByName(k) ? partyByName(k).short : k)} ${v}</span>`).join('')}</div>` });
    else r.districts.forEach(d => items.push({ icon: `<span class="dot big-dot" style="background:${partyByName(d.party) ? partyByName(d.party).color : '#888'}"></span>`, title: d.name, sub: `${partyByName(d.party) ? partyByName(d.party).name : d.party}${d.name === n.district ? ' · your district' : ''}` }));
  }
  items.push({ html: `<p class="muted small">Showing districts around ${countryOf().cities.length} major cities. All ${P().seats} seats are simulated in national totals.</p>` });
  return items;
}

EVENTS.push({ id: 'polinterest', min: 15, max: 50, once: true, w: 0.5, cond: () => S.pol && !S.pol.enabled, emoji: '🏛️', title: 'Political Spark',
  text: 'A friendly volunteer from a local political party invites you to their next meeting.', options: [
  { label: 'Check it out', fn: () => { enterPolitics(); return 'I went to a political meeting and caught the bug. Politics is now on my radar. (Find it under Activities.)'; } },
  { label: 'Not interested', fn: () => 'I turned down an invitation to a political meeting.' } ] });
