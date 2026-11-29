'use strict';
/* ================= Cult DLC engine =================
   You found a movement, pick what it believes, choose 3 silly rules, buy a commune and grow it.
   Meters: belief (faith), followers vs commune capacity, treasury, police attention (heat), mistreatment.
   Being kind keeps you safe. Mistreating followers and silencing people who leave and speak out
   builds heat, and that can end in a police siege. */
const cuTier = () => CULT_COMMUNES[S.cult.tier];
const cuBelief = () => CULT_BELIEFS.find(b => b.id === S.cult.belief);
const cuObj = () => CULT_OBJECTS.find(o => o.id === S.cult.object);
const cuRules = () => S.cult.rules.map(id => CULT_RULES.find(r => r.id === id));
const cuExps = () => S.cult.exps.map(id => CULT_EXPANSIONS.find(e => e.id === id));
const cuCap = () => cuTier().cap + cuExps().reduce((s, e) => s + (e.cap || 0), 0);
const cuWeird = () => cuRules().reduce((s, r) => s + r.weird, 0);
const cuCruelty = () => { const c = S.cult; return clamp([0, 8, 22][c.policy.tithe] + [0, 10, 30][c.policy.exit] + [0, 20][c.policy.regimen] + Math.round(c.scars)); };
const cuLieutenants = () => S.cult.core.filter(f => f.role === 'Lieutenant').length;
const faithLabel = f => f < 15 ? 'Collapsing' : f < 35 ? 'Doubtful' : f < 60 ? 'Curious' : f < 80 ? 'Devoted' : 'Fanatical';
const cF = d => { S.cult.faith = clamp(S.cult.faith + d); };
const cH = d => { S.cult.heat = clamp(S.cult.heat + d); };
const cM = d => { S.cult.funds += Math.round(d); };
const cS = d => { S.cult.scars = clamp(S.cult.scars + d); };
const objName = () => cuObj().name;
function binom(n, p) { if (n > 400) return Math.max(0, Math.round(n * p + randn() * Math.sqrt(n * p * (1 - p)))); let k = 0; for (let i = 0; i < n; i++) if (Math.random() < p) k++; return k; }

function cuSpend(amt) {
  const c = S.cult;
  if (Math.max(0, c.funds) + S.money < amt) return false;
  const fromFunds = Math.min(Math.max(0, c.funds), amt);
  c.funds -= fromFunds; S.money -= amt - fromFunds;
  return true;
}
function cuSyncCore() {
  const c = S.cult, want = Math.min(8, Math.ceil(c.followers / 4));
  while (c.core.length < want) c.core.push({ id: S.nextId++, name: npcName(), quirk: pick(CULT_QUIRKS), loyalty: rand(45, 90), role: 'Follower', acts: 0 });
  while (c.core.length > want) { const i = c.core.findIndex(f => f.role !== 'Lieutenant'); c.core.splice(i < 0 ? 0 : i, 1); }
}
/* add followers, limited by how much room the commune has */
function cuGain(n) {
  const c = S.cult, room = Math.max(0, cuCap() - c.followers), add = Math.min(Math.max(0, n), room);
  c.followers += add; c.peak = Math.max(c.peak, c.followers); cuSyncCore();
  return [add, Math.max(0, n) - add];
}
function cuLose(n) { const c = S.cult, k = Math.min(Math.max(0, n), c.followers); c.followers -= k; c.exes += k; cuSyncCore(); return k; }
function cuDissolve(how) {
  const c = S.cult;
  S.cultLegacy = { name: c.name, peak: c.peak, how, deaths: c.deaths };
  S.cult = null;
}

/* ---------- founding ---------- */
function foundCult() {
  if (S.age < 18) return say('You must be 18 to start a movement.', '🔮', '', { nolog: true });
  if (S.cult) return;
  modal({ emoji: '🔮', title: 'Found a Cult', text: 'Every movement needs a name. What will yours be called?', input: { placeholder: 'e.g. Church of the Holy Waffle', max: 40 }, options: [
    { label: 'Next', fn: v => { cuStepTitle({ name: (v || '').trim() || `The ${S.last} Enlightenment` }); return null; } },
    { label: 'Cancel' }] });
}
function cuStepTitle(d) {
  modal({ emoji: '👑', title: 'Your Title', text: `What will your followers call you?`, options: CULT_TITLES.map(t => ({ label: t, fn: () => { cuStepBelief(Object.assign({}, d, { title: t })); return null; } })) }, true);
}
function cuStepBelief(d) {
  modal({ emoji: '🙏', title: 'What Do You Believe In?', text: 'Your belief decides how well you recruit.', options: CULT_BELIEFS.map(b => ({ label: `${b.icon} ${b.name}: ${b.blurb}`, fn: () => { cuStepObject(Object.assign({}, d, { belief: b.id })); return null; } })) }, true);
}
function cuStepObject(d) {
  modal({ emoji: '🛐', title: 'Sacred Object', text: 'Choose the object your followers will pray to.', options: CULT_OBJECTS.map(o => ({ label: `${o.icon} The ${o.name}`, fn: () => { cuStepRule(Object.assign({}, d, { object: o.id, rules: [] })); return null; } })) }, true);
}
function cuStepRule(d) {
  const n = d.rules.length + 1;
  modal({ emoji: '📜', title: `Silly Rule ${n} of 3`, text: 'Weird rules attract curious people but can wear out their patience.', options: CULT_RULES.filter(r => !d.rules.includes(r.id)).map(r => ({ label: `${r.icon} ${r.text}`, fn: () => {
    const nd = Object.assign({}, d, { rules: d.rules.concat(r.id) });
    if (nd.rules.length < 3) cuStepRule(nd); else cuStepCommune(nd);
    return null;
  } })) }, true);
}
function cuStepCommune(d) {
  const opts = CULT_COMMUNES.slice(0, 4).map((t, i) => ({ t, i })).filter(({ t }) => t.price <= S.money).map(({ t, i }) => ({ label: `${t.icon} ${t.name} (${t.price ? fmt(t.price) : 'free'}, fits ${t.cap})`, fn: () => {
    cuCreate(Object.assign({}, d, { tier: i }));
    const c = S.cult;
    return { emoji: '🔮', title: 'A Cult Is Born', text: `I founded ${c.name}, devoted to ${cuBelief().name}. I am its ${c.title}. We began with ${c.followers} follower${c.followers > 1 ? 's' : ''} in ${t.name.toLowerCase()}.`, nolog: true };
  } }));
  modal({ emoji: '🏠', title: 'Buy a Commune', text: 'Where will your followers live? You can upgrade later.', options: opts }, true);
}
function cuCreate(d) {
  const tier = CULT_COMMUNES[d.tier];
  S.money -= tier.price;
  S.cult = { name: d.name, title: d.title, belief: d.belief, object: d.object, rules: d.rules, tier: d.tier, exps: [], followers: Math.min(tier.cap, rand(2, 5) + Math.round(fame() / 12)), exes: 0,
    faith: 60, funds: 0, heat: 0, scars: 0, critics: 0, silenced: 0, deaths: 0, founded: S.age, policy: { tithe: 0, exit: 0, regimen: 0 }, core: [], peak: 0 };
  S.cult.peak = S.cult.followers; cuSyncCore();
  log(`I founded ${d.name}, a movement devoted to ${cuBelief().name}. I am its ${d.title}. Home base: ${tier.name}.`);
  stat('happy', 10);
}

/* ---------- spreading the word ---------- */
const CU_RECRUIT = {
  park: { icon: '🌳', title: 'Preach in the park', sub: 'Free · 3 a year', cost: 0, base: [3, 12], max: 3, verb: 'preached from a soapbox in the park' },
  flyers: { icon: '📄', title: 'Hand out flyers', sub: '$100 · 3 a year', cost: 100, base: [8, 25], max: 3, verb: 'handed out flyers downtown' },
  door: { icon: '🚪', title: 'Door-to-door recruiting', sub: 'Free · tiring', cost: 0, base: [5, 15], max: 2, verb: 'knocked on doors until my knuckles hurt', fx: () => stat('health', -1) },
  online: { icon: '📱', title: 'Livestream a sermon', sub: 'More fame, more followers', cost: 0, base: [8, 30], max: 2, verb: 'livestreamed a sermon', fame: 1 },
  campus: { icon: '🎓', title: 'Recruit at a university', sub: 'Free', cost: 0, base: [10, 30], max: 2, verb: 'recruited on a university campus' },
  billboard: { icon: '🪧', title: 'Rent a billboard', sub: '$5,000', cost: 5000, base: [40, 120], max: 1, verb: 'put our logo on a giant billboard' },
  tv: { icon: '📺', title: 'Appear on a talk show', sub: '100+ followers or fame 30%+', cost: 0, base: [100, 400], max: 1, verb: 'appeared on a daytime talk show', heat: 3, need: () => S.cult.followers >= 100 || fame() >= 30 },
  tour: { icon: '🚌', title: 'Go on a revival tour', sub: '$25,000 · 200+ followers', cost: 25000, base: [250, 900], max: 1, verb: 'went on a nationwide revival tour', heat: 4, need: () => S.cult.followers >= 200 }
};
function cuRecruit(k) {
  const c = S.cult, R = CU_RECRUIT[k];
  if (R.need && !R.need()) return say(`You're not big enough for that yet (${R.sub}).`, '🚫', '', { nolog: true });
  if (!useAct('cu_' + k, R.max)) return say('You\'ve done enough of that this year.', '😮‍💨', '', { nolog: true });
  if (R.cost && !cuSpend(R.cost)) { S.yearActs['cu_' + k]--; return say(`You need ${fmt(R.cost)}.`, '💳', '', { nolog: true }); }
  if (R.fx) R.fx();
  const charisma = 0.7 + (S.stats.looks + S.stats.smarts + S.stats.happy) / 3 / 150;
  let n = rand(R.base[0], R.base[1]) * cuBelief().pull * (1 + cuWeird() * 0.06) * (0.6 + c.faith / 100 * 0.8) * charisma * (1 + c.tier * 0.35);
  if (R.fame) n *= 1 + fame() / 40;
  n = Math.max(0, Math.round(n));
  if (R.heat) cH(R.heat);
  const [add, over] = cuGain(n);
  if (add) cF(rand(1, 3));
  return say(`I ${R.verb}. ${add ? `${add.toLocaleString()} new follower${add > 1 ? 's' : ''} joined ${c.name}.` : 'Nobody joined.'}${over ? ` We were out of room and turned away ${over.toLocaleString()} eager people. (Upgrade your commune!)` : ''}`, R.icon, add ? 'New Followers' : 'No Takers');
}

/* ---------- money ---------- */
const CU_FUND = {
  plate: { icon: '🥣', title: 'Pass the collection plate', sub: 'Free', max: 2, cost: 0, need: () => true, gain: c => c.followers * rand(5, 30) * (0.5 + c.faith / 100), text: 'passed the collection plate' },
  merch: { icon: '👕', title: 'Sell official merch', sub: '$200 · 10+ followers', max: 2, cost: 200, need: () => S.cult.followers >= 10, gain: c => c.followers * rand(10, 60), text: 'sold official merch, including a limited-edition colander' },
  water: { icon: '💧', title: 'Sell Blessed Tap Water', sub: '$100 · attracts attention', max: 2, cost: 100, need: () => S.cult.followers >= 5, heat: 2, gain: c => c.followers * rand(8, 40), text: 'sold bottles of Blessed Tap Water' },
  retreat: { icon: '🏞️', title: 'Host a paid retreat', sub: '40+ followers · costs belief', max: 1, cost: 0, need: () => S.cult.followers >= 40, faith: -2, gain: c => c.followers * rand(60, 200), text: 'hosted a very expensive wellness retreat' },
  book: { icon: '📖', title: 'Publish a book', sub: '20+ followers, smarts 40%+', max: 1, cost: 0, need: () => S.cult.followers >= 20 && S.stats.smarts >= 40, faith: 2, gain: c => c.followers * rand(20, 80) + fame() * 100, text: 'published a book called "You Are the Sandwich"' }
};
function cuFund(k) {
  const c = S.cult, F = CU_FUND[k];
  if (!F.need()) return say(`You can't do that yet (${F.sub}).`, '🚫', '', { nolog: true });
  if (!useAct('cuf_' + k, F.max)) return say('The market is saturated. Try again next year.', '😮‍💨', '', { nolog: true });
  if (F.cost && !cuSpend(F.cost)) { S.yearActs['cuf_' + k]--; return say(`You need ${fmt(F.cost)}.`, '💳', '', { nolog: true }); }
  const g = Math.round(F.gain(c)); cM(g);
  if (F.heat) cH(F.heat);
  if (F.faith) cF(F.faith);
  return say(`I ${F.text} and raised ${fmt(g)} for the treasury.`, F.icon, 'Fundraising');
}
function cuWithdraw(amt) {
  const c = S.cult, a = amt === 'all' ? Math.max(0, c.funds) : Math.min(amt, Math.max(0, c.funds));
  if (a <= 0) return say('The treasury is empty.', '💳', '', { nolog: true });
  c.funds -= a; S.money += a;
  if (a > c.followers * 500) { cF(-2); return say(`I moved ${fmt(a)} from the treasury into my own pocket. A few followers noticed.`, '💰', 'Treasury'); }
  return say(`I moved ${fmt(a)} from the treasury into my personal account.`, '💰', 'Treasury');
}
function cuDeposit(amt) {
  const a = Math.min(amt, Math.max(0, S.money));
  if (a <= 0) return say('You have no money to deposit.', '💳', '', { nolog: true });
  S.money -= a; S.cult.funds += a;
  return say(`I put ${fmt(a)} of my own money into the cult treasury.`, '🏦', 'Treasury');
}

/* ---------- worship ---------- */
function cuPray() {
  if (!useAct('cu_pray', 3)) return say('The object needs some alone time.', '🛐', '', { nolog: true });
  const [t, f] = pick(CULT_PRAYERS);
  cF(f);
  return say(t.replace('{o}', objName()), cuObj().icon, f >= 0 ? 'Prayer' : 'Prayer Mishap');
}
function cuSermon() {
  if (!useAct('cu_sermon', 3)) return say('Your voice is hoarse.', '🎤', '', { nolog: true });
  const f = rand(3, 8) + (S.stats.smarts > 60 ? 2 : 0);
  cF(f);
  return say(`I delivered a sermon titled ${pick(CULT_SERMONS)}. ${f >= 8 ? 'Several followers fainted.' : f >= 5 ? 'The room was moved.' : 'Mostly polite nodding.'}`, '🎤', 'Sermon');
}
function cuFeast() {
  const cost = Math.max(100, S.cult.followers * 15);
  if (!useAct('cu_feast', 2)) return say('Everyone is still full from the last one.', '🍽️', '', { nolog: true });
  if (!cuSpend(cost)) { S.yearActs.cu_feast--; return say(`A feast for ${S.cult.followers} costs ${fmt(cost)}.`, '💳', '', { nolog: true }); }
  cF(rand(4, 9)); stat('happy', 3);
  return say(`I threw a feast for the whole commune (${fmt(cost)}). ${pick(['Someone made a speech about gravy.', 'The dessert-first rule was strictly enforced.', 'A food fight broke out and was declared a sacrament.'])}`, '🍽️', 'Feast');
}
function cuRitual(R) {
  const c = S.cult;
  if (c.followers < 3) return say('You need at least 3 followers for a proper ritual.', '🔮', '', { nolog: true });
  if (!useAct('cu_rit', 3)) return say('The followers are ritualed out for this year.', '😵', '', { nolog: true });
  if (R.cost && !cuSpend(R.cost)) { S.yearActs.cu_rit--; return say(`This ritual costs ${fmt(R.cost)}.`, '💳', '', { nolog: true }); }
  const r = Math.random(), good = 0.5 + c.faith / 400, okay = good + 0.3;
  if (r < good) { cF(R.faith + rand(0, 3)); if (chance(0.3)) { const [a] = cuGain(rand(1, 6)); if (a) return say(`${R.text[0]} ${a} onlookers joined.`, R.icon, R.name); } return say(R.text[0], R.icon, R.name); }
  if (r < okay) { cF(Math.round(R.faith / 2)); return say(R.text[1], R.icon, R.name); }
  cF(-2); if (R.heat) cH(R.heat + 2);
  return say(R.text[2], R.icon, 'Ritual Mishap');
}
function cuMingle() {
  if (!useAct('cu_mingle', 3)) return say('You\'ve mingled enough.', '🫂', '', { nolog: true });
  const [t, f, h] = pick(CULT_MINGLE);
  cF(f); stat('happy', h);
  return say(t, '🫂', 'Quality Time');
}

/* ---------- commune ---------- */
function cuUpgrade() {
  const c = S.cult;
  if (c.tier >= CULT_COMMUNES.length - 1) return say('You already live in a volcano. There is nowhere left to go.', '🌋', '', { nolog: true });
  const next = CULT_COMMUNES[c.tier + 1], price = Math.max(0, next.price - Math.round(cuTier().price * 0.5));
  if (!cuSpend(price)) return say(`${next.name} costs ${fmt(price)} after trading in your current place.`, '💳', '', { nolog: true });
  c.tier++; stat('happy', 6); cF(3);
  return say(`I moved ${c.name} into ${next.name}. It fits ${cuCap().toLocaleString()} followers!`, next.icon, 'New Commune');
}
function cuBuyExp(e) {
  const c = S.cult;
  if (c.tier < e.min) return say(`You need ${CULT_COMMUNES[e.min].name} or better for that.`, '🔒', '', { nolog: true });
  if (!cuSpend(e.cost)) return say(`The ${e.name} costs ${fmt(e.cost)}.`, '💳', '', { nolog: true });
  c.exps.push(e.id); if (e.faith) cF(e.faith + 2); stat('happy', 4);
  return say(`I built a ${e.name} for ${fmt(e.cost)}. ${e.desc}`, e.icon, 'Expansion Built');
}

/* ---------- the dark path ---------- */
function cuDark(kind) {
  const c = S.cult;
  if (!useAct('cu_dark_' + kind, 2)) return say('Even you need a break from being awful.', '😮‍💨', '', { nolog: true });
  if (kind === 'punish') { cS(6); cF(3); karma(-6); if (c.core.length) pick(c.core).loyalty = Math.max(5, c.core[0].loyalty - 15); return say('I publicly punished a follower for doubting me. Everyone suddenly got very quiet.', '😠', 'Punishment'); }
  if (kind === 'phones') { cS(8); cH(2); karma(-6); cF(-2); return say('I confiscated everyone\'s phones and passports "for their own protection."', '📵', 'Confiscation'); }
  if (kind === 'confess') { cS(5); cF(5); karma(-4); return say('I held a mandatory public confession night. The things I learned will be useful later.', '📣', 'Confession Night'); }
  if (kind === 'silence') {
    if (c.critics <= 0) { S.yearActs.cu_dark_silence--; return say('Nobody is speaking out against you right now.', '🤫', '', { nolog: true }); }
    return cuSilence();
  }
}
function cuSilence(who) {
  const c = S.cult;
  c.silenced++; c.deaths++; c.critics = Math.max(0, c.critics - 1); cS(22); cH(18); karma(-30); stat('happy', -6);
  log(`${who || 'A vocal ex-member'} stopped speaking out, permanently. I did that.`);
  if (chance(0.12)) return goToJail(rand(15, 30), 'Murder', 'Investigators traced it back to me. ');
  return say(`${who || 'The critic'} is no longer a problem. Investigators are paying very close attention to ${c.name}.`, '🤫', 'Silenced', { nolog: true });
}

/* ---------- followers ---------- */
function cuInteract(f, kind) {
  const c = S.cult;
  if (f.acts >= 3) return say(`${f.name} needs some space.`, '🙄', '', { nolog: true });
  f.acts++;
  switch (kind) {
    case 'snack': f.loyalty = clamp(f.loyalty + rand(3, 8)); return say(`I shared a snack with ${f.name}, who ${f.quirk}. We bonded over crackers.`, '🍪', '');
    case 'advice': { const w = pick(CULT_ADVICE); f.loyalty = clamp(f.loyalty + rand(2, 6)); if (chance(0.2)) { cF(-2); return say(`I asked ${f.name} for advice. They said: "${w}" It was not helpful.`, '🤔', ''); } return say(`${f.name} gave me advice: "${w}" I wrote it down.`, '🤔', ''); }
    case 'bless': cF(1); f.loyalty = clamp(f.loyalty + 5); return say(`I blessed ${f.name} with ${pick(['a sacred noodle', 'a firm handshake', 'a tiny crown', 'a slightly damp towel'])}. They have not stopped smiling.`, '✨', '');
    case 'hug': f.loyalty = clamp(f.loyalty + 5); stat('happy', 2); return say(`I hugged ${f.name}. They whispered "${pick(['the soup knows', 'thank you', 'put me down', 'I am a lighthouse'])}."`, '🫂', '');
    case 'chore': f.loyalty = clamp(f.loyalty - 2); cM(rand(50, 300)); return say(`I put ${f.name} in charge of ${pick(['the chickens', 'the sacred laundry', 'polishing the object', 'guarding the snack closet'])}. The commune saved a little money.`, '🧹', '');
    case 'donate': f.loyalty = clamp(f.loyalty - 6); { const g = rand(100, 1000); cM(g); return say(`I asked ${f.name} for a donation and got ${fmt(g)}. They said it was fine. It wasn't.`, '💵', ''); }
    case 'promote':
      if (f.role === 'Lieutenant') return say(`${f.name} is already a Lieutenant.`, '🎖️', '', { nolog: true });
      if (f.loyalty < 60) return say(`${f.name} isn't loyal enough to be promoted (60+ needed).`, '🎖️', '', { nolog: true });
      if (cuLieutenants() >= 4) return say('You can only have 4 Lieutenants.', '🎖️', '', { nolog: true });
      f.role = 'Lieutenant'; f.loyalty = clamp(f.loyalty + 8);
      return say(`I promoted ${f.name} to Lieutenant. Recruitment will grow faster.`, '🎖️', 'Promoted');
    case 'banish': c.core = c.core.filter(x => x !== f); cuLose(1); if (f.loyalty < 50 && chance(0.6)) { c.critics++; cH(2); return say(`I banished ${f.name}. They left angry and started telling people about us.`, '🚪', ''); } cF(-2); return say(`I banished ${f.name} from the commune.`, '🚪', '');
  }
}

/* ---------- yearly upkeep ---------- */
function yearCult() {
  const c = S.cult; if (!c || !S.alive) return;
  c.core.forEach(f => { f.acts = 0; f.loyalty = clamp(f.loyalty + rand(-4, 2)); });
  const jailed = S.jail > 0, cr = cuCruelty(), exps = cuExps(), rules = cuRules();
  // money
  const tithe = [1, 2.1, 3.8][c.policy.tithe], reg = [1, 1.5][c.policy.regimen];
  let gross = c.followers * (60 + c.faith * 2.2) * tithe * reg + exps.reduce((s, e) => s + (e.income || 0), 0);
  gross *= 1 + rules.reduce((s, r) => s + (r.income || 0), 0);
  if (jailed) gross *= 0.3;
  const upkeep = cuTier().upkeep + c.followers * 220 + exps.reduce((s, e) => s + e.cost * 0.008, 0);
  const net = Math.round(gross - upkeep); c.funds += net;
  // belief
  let df = -4 + exps.reduce((s, e) => s + (e.faith || 0), 0) + rules.reduce((s, r) => s + (r.faith || 0), 0) + [0, -2, -6][c.policy.tithe] + [0, -4][c.policy.regimen] + [0, -1, -4][c.policy.exit];
  if (c.funds < 0) df -= 5;
  if (jailed) df -= 8;
  c.faith = clamp(c.faith + clamp(df, -15, 8));
  // growth: bigger communes attract more people
  let grow = Math.round(c.followers * 0.05 * (1 + c.tier * 0.25) * (c.faith / 60) * cuBelief().pull * (1 + cuLieutenants() * 0.1)) + rand(0, 3 + c.tier * 2);
  if (jailed) grow = 0;
  const [added, over] = cuGain(grow);
  // people leave
  let rate = 0.04 + (60 - c.faith) / 400 + cr / 450 + cuWeird() * 0.006 + (c.followers / Math.max(1, cuCap()) > 0.97 ? 0.03 : 0) + (jailed ? 0.08 : 0) + (c.funds < 0 ? 0.08 : 0) + (c.faith < 15 ? 0.25 : 0);
  rate = clamp(rate * [1, 0.7, 0.12][c.policy.exit], 0.01, 0.6);
  const left = cuLose(Math.round(c.followers * rate));
  const pCrit = clamp(0.06 + cr / 180 + [0, 0.12, 0.25][c.policy.exit], 0, 0.8);
  const newCritics = binom(Math.min(left, 5000), pCrit);
  c.critics = Math.round(c.critics * 0.7) + newCritics;
  // police attention
  const heat = c.heat * 0.75 + cr / 20 + c.silenced * 3 + Math.min(c.critics, 10) * 1.2 + Math.log10(c.followers + 1) * 1.5 + exps.reduce((s, e) => s + (e.heat || 0), 0) / 2 + rules.reduce((s, r) => s + (r.heat || 0), 0);
  c.heat = clamp(Math.round(heat));
  c.scars = Math.max(0, c.scars - 3);
  cuSyncCore();
  log(`${c.name}: ${added ? `+${added.toLocaleString()} joined, ` : ''}${left ? `${left.toLocaleString()} left${newCritics ? ` (${newCritics.toLocaleString()} badmouthing us)` : ''}, ` : ''}${net >= 0 ? 'earned' : 'lost'} ${fmt(Math.abs(net))} this year.${over ? ' We turned people away for lack of room.' : ''}`);
  if (c.followers <= 0) { log('My last follower left. The movement is over.'); modal({ emoji: '🪑', title: 'Empty Compound', text: `Nobody is left in ${c.name}. It's just you and ${objName() ? 'the ' + objName() : 'the silence'}.`, options: [{ label: 'Sigh' }] }); cuDissolve('collapse'); return; }
  if (jailed) return;
  if (c.faith < 15) log('My followers are losing faith fast. The movement is falling apart.');
  // sieges happen only to abusive, bloody cults
  if (cuSiegeEligible() && c.heat >= 50 && chance(clamp(0.25 + (c.heat - 50) / 120 + c.silenced * 0.06, 0.1, 0.85))) { startSiege(); return; }
  if (newCritics > 0 && chance(0.6)) cuCriticEvent(newCritics);
  cuRandomEvents();
}
const cuSiegeEligible = () => { const c = S.cult, cr = cuCruelty(); return c.silenced >= 2 || (cr >= 60 && (c.critics >= 2 || c.deaths >= 1)); };

/* ---------- ex-members speaking out ---------- */
function cuCriticEvent(n) {
  const c = S.cult, who = npcName();
  modal({ emoji: '📰', title: 'Ex-Member Speaks Out', text: `${who}, a former member, is telling anyone who will listen that ${c.name} ${cuCruelty() >= 40 ? 'treated people terribly' : 'is full of weird rules and overpriced snacks'}.${n > 1 ? ` ${n - 1} other leavers are saying the same.` : ''}`, options: [
    { label: 'Ignore it', fn: () => { cH(3); return `I ignored ${who}'s criticism. It spread anyway.`; } },
    { label: 'Pay for their silence ($5,000)', fn: () => { if (!cuSpend(5000)) return { text: 'You can\'t afford the hush money, and word spread.', emoji: '💳', title: 'No Deal', nolog: true }; c.critics = Math.max(0, c.critics - 1); cH(-4); karma(-2); return `I paid ${who} $5,000 to be quiet.`; } },
    { label: 'Sue them for defamation ($3,000)', fn: () => { if (!cuSpend(3000)) return { text: 'You can\'t afford the lawyers.', emoji: '💳', title: 'No Deal', nolog: true }; if (chance(0.5)) { c.critics = Math.max(0, c.critics - 1); return `I sued ${who} for defamation and won.`; } cH(5); return `I sued ${who} for defamation and lost. The headlines were awful.`; } },
    { label: 'Apologize and reform', fn: () => { cS(-14); c.policy.exit = 0; cF(-2); cH(-6); karma(4); return `I apologized publicly, opened the doors and promised to do better. ${who} was cautiously impressed.`; } },
    { label: 'Make the problem disappear (permanently)', fn: () => cuSilence(who) }
  ] }, true);
}

/* ---------- the police siege ---------- */
function startSiege() {
  const c = S.cult, hasBunker = c.exps.includes('bunker');
  log(`The police surrounded ${c.name}.`);
  modal({ emoji: '🚨', title: 'The Siege', text: `Dozens of police vehicles surround ${c.name}. A megaphone orders you to come out. ${c.followers.toLocaleString()} followers are inside with you, and they are watching you. What do you do?`, options: [
    { label: 'Surrender peacefully', fn: () => siegeEnd('surrender') },
    { label: 'Negotiate', fn: () => chance(0.2 + S.stats.smarts / 250) ? siegeEnd('negotiated') : siegeHold('Negotiations broke down. ') },
    { label: 'Hold the compound', fn: () => siegeHold('') },
    hasBunker ? { label: 'Slip out through the bunker tunnel', fn: () => chance(0.5) ? siegeEnd('escape') : siegeHold('The tunnel was found. ') } : null
  ].filter(Boolean) });
}
function siegeEnd(how) {
  const c = S.cult, name = c.name;
  if (how === 'escape') { S.fugitive = true; S.fugitiveLeft = 10; cuDissolve('escaped'); stat('happy', -10); return { emoji: '🏃', title: 'Vanished', text: `I slipped away through the tunnel and left ${name} behind. I'm a fugitive now.`, nolog: false }; }
  const years = how === 'negotiated' ? rand(3, 8) : rand(6, 15) + c.silenced;
  cuDissolve(how);
  const r = goToJail(years, 'Cult Crimes', how === 'negotiated' ? 'Negotiations worked and everyone came out peacefully. ' : 'I surrendered and everyone was taken into custody. ');
  return r;
}
function siegeHold(prefix) {
  const c = S.cult, dead = Math.round(c.followers * rand(55, 95) / 100), name = c.name;
  c.deaths += dead;
  const iDie = chance(0.5);
  const text = `${prefix}The standoff at ${name} ended in tragedy. ${dead.toLocaleString()} of my followers did not survive. ${iDie ? 'I did not make it out either.' : 'I survived, and I was taken into custody.'}`;
  log(text);
  if (iDie) { cuDissolve('siege'); die('a police siege of my compound'); return { emoji: '🕯️', title: 'The End', text, nolog: true }; }
  cuDissolve('siege');
  const r = goToJail(rand(20, 40), 'Cult Crimes', '');
  return { emoji: '🕯️', title: 'The Siege Ends', text: `${text} ${r.text}`, nolog: true };
}

/* ---------- random events ---------- */
const CULT_EVENTS = [
  { id: 'c_alien', w: () => S.cult.belief === 'aliens' ? 4 : 0.8, emoji: '🛸', title: 'Close Encounter', text: 'A beam of light lifts you from your bed. A saucer hums above the commune. You are being abducted by aliens!', options: [
    { label: 'Go quietly', fn: () => { if (S.cult.belief === 'aliens') cF(8); const r = rand(1, 4);
      if (r === 1) { cF(10); return 'Aliens abducted me and returned me with a prophecy written on a napkin. My followers framed it.'; }
      if (r === 2) { const l = Math.min(Math.max(0, S.money), rand(2, 9) * 100); S.money -= l; return `Aliens abducted me and probed my wallet. I lost ${fmt(l)}.`; }
      if (r === 3) { const [n] = cuGain(rand(5, 25)); return `Aliens abducted me and returned me with a fabulous new haircut. ${n} people joined after seeing it.`; }
      stat('happy', 6); return 'Aliens kept me for a month. The commune ran itself beautifully. Apparently I was not needed.'; } },
    { label: 'Demand to speak to the manager', fn: () => chance(0.5) ? (cF(6), 'I demanded to see the alien manager. It was a houseplant. My followers were awestruck.') : (cF(-3), 'I demanded the alien manager and was returned to my bed with a coupon.') },
    { label: 'Try to sell them merch', fn: () => { const g = rand(5, 40) * 100; cM(g); return `I sold ${fmt(g)} of merch to the aliens. Interstellar exchange rates are generous.`; } },
    { label: 'Bite the probe', fn: () => { stat('happy', 4); cF(2); return 'I bit the alien probe. The aliens were confused and left me alone.'; } }] },
  { id: 'c_pizza', emoji: '🍕', title: 'Mistaken Messiah', text: 'A pizza delivery guy wandered into the commune with a stack of boxes. Your followers are convinced he is the chosen one.', options: [
    { label: 'Declare him a prophet', fn: () => { const [n] = cuGain(rand(4, 15)); cF(4); return `I declared the pizza guy a prophet. He's mortified, but ${n} people joined.`; } },
    { label: 'Tip him generously', fn: () => { S.money -= 60; karma(1); return 'I tipped the pizza guy $60 and sent him home. A follower is still hugging his bike.'; } },
    { label: 'Eat the pizza', fn: () => { cF(2); return 'I ate the pizza. Everyone agreed it was a sacrament.'; } }] },
  { id: 'c_goat', emoji: '🐐', title: 'A Goat Appears', text: 'A goat wandered into the compound and ate part of the sacred altar. Followers are whispering about omens.', options: [
    { label: 'Crown it Prophet Gary', fn: () => { cF(5); stat('happy', 4); return 'I crowned the goat Prophet Gary. Attendance at sermons is up 40%.'; } },
    { label: 'Send it home', fn: () => 'I sent the goat home. The followers are in mourning.' },
    { label: 'Ask what the goat wants', fn: () => { cF(3); return 'I asked the goat what it wanted. It stared at me. A deep conversation followed.'; } }] },
  { id: 'c_reporter', emoji: '🕵️', title: 'Undercover Reporter', text: 'A journalist has been secretly living in the commune for two weeks, taking notes.', options: [
    { label: 'Give a friendly tour', fn: () => { if (cuCruelty() < 30) { const [n] = cuGain(rand(5, 20)); cF(3); return `I gave a reporter a friendly tour and the article was glowing. ${n} people joined.`; } S.cult.critics += 2; cH(10); return 'I gave a reporter a tour. The exposé that followed was brutal.'; } },
    { label: 'Throw them out', fn: () => { cH(4); return 'I threw a reporter out of the commune. The story wrote itself.'; } },
    { label: 'Make them an honorary member', fn: () => { cF(2); return 'I made the reporter an honorary member. They wrote a softer piece than expected.'; } }] },
  { id: 'c_ebay', emoji: '🛒', title: 'Item for Sale', text: () => `A follower tried to sell the sacred ${objName()} online.`, options: [
    { label: 'Forgive them', fn: () => { cF(3); return 'I forgave a follower who tried to sell the sacred object online.'; } },
    { label: 'Public shaming', fn: () => { cS(3); cF(2); return 'I publicly shamed a follower who tried to sell the sacred object.'; } },
    { label: 'Buy it back ($300)', fn: () => { if (!cuSpend(300)) return 'I couldn\'t afford to buy the sacred object back. A new one was bought on the sly.'; return 'I bought the sacred object back for $300.'; } }] },
  { id: 'c_coop', cond: () => S.cult.exps.includes('coop'), emoji: '🐔', title: 'Chicken Uprising', text: 'The chickens in the coop have formed a union and are demanding better feed.', options: [
    { label: 'Negotiate with the chickens', fn: () => { cF(3); return 'I negotiated with the chickens. We agreed on more corn and fewer sermons.'; } },
    { label: 'Join the revolution', fn: () => { stat('happy', 5); return 'I joined the chicken revolution. We marched to the farm gate and clucked.'; } },
    { label: 'Fire them', fn: () => { cM(-300); return 'I fired the chickens. The eggs have gone on strike too. It cost us $300.'; } }] },
  { id: 'c_wifi', emoji: '📶', title: 'Wi-Fi Outage', text: 'The commune lost its internet connection. A follower is crying.', options: [
    { label: 'Pray for signal', fn: () => { if (S.cult.belief === 'wifi') cF(-10); else cF(3); return S.cult.belief === 'wifi' ? 'The Wi-Fi went down and my followers had a crisis of faith.' : 'I prayed for signal. It came back an hour later. Credit taken.'; } },
    { label: 'Declare a digital fast', fn: () => { cF(4); return 'I declared a holy digital fast. People actually talked to each other.'; } },
    { label: 'Call the provider', fn: () => { stat('happy', -2); return 'I spent four hours on hold with the internet provider. This is my cross to bear.'; } }] },
  { id: 'c_rival', emoji: '💃', title: 'Rival Cult', text: 'A rival cult has challenged you to a dance-off for the soul of the neighborhood.', options: [
    { label: 'Accept the challenge', fn: () => { if (chance(0.5)) { const [n] = cuGain(rand(8, 25)); cF(5); return `We won the dance-off. ${n} rival members defected.`; } const k = cuLose(rand(2, 8)); cF(-4); return `We lost the dance-off in a humiliating routine. ${k} members defected.`; } },
    { label: 'Challenge them to arm-wrestling', fn: () => chance(0.4) ? (cF(4), 'I arm-wrestled the rival leader and won. The crowd went wild.') : (stat('health', -3), cF(-2), 'I lost the arm-wrestling match and my pride.') },
    { label: 'Decline politely', fn: () => 'I declined a dance-off with a rival cult.' }] },
  { id: 'c_tax', cond: () => S.cult.funds > 15000, emoji: '🧾', title: 'Tax Inspector', text: 'A man with a clipboard says he wants to inspect the cult\'s finances.', options: [
    { label: 'Show the books', fn: () => { const f = Math.round(S.cult.funds * rand(3, 12) / 100); cM(-f); cH(-3); return `I let the tax inspector see the books and paid ${fmt(f)} in back taxes.`; } },
    { label: 'Declare tax-exempt religion', fn: () => chance(0.6) ? 'I declared the cult a tax-exempt religion. The inspector shrugged and left.' : (cH(10), 'I declared tax-exempt religion. The inspector called for backup.') },
    { label: 'Hide in the chicken coop', fn: () => { cH(5); return 'I hid in the chicken coop until the inspector left. He came back with a warrant.'; } }] },
  { id: 'c_moon', emoji: '🌕', title: 'The Moon Turns Pink', text: 'The moon looks distinctly pink tonight. Everyone is staring at you for an explanation.', options: [
    { label: 'Claim credit', fn: () => { cF(8); return 'I took credit for the pink moon. My followers wept.'; } },
    { label: 'Admit it\'s an eclipse', fn: () => { cF(-2); karma(2); return 'I admitted the pink moon was just an eclipse. A few followers looked disappointed.'; } },
    { label: 'Sell Pink Moon T-shirts', fn: () => { const g = rand(8, 40) * 100; cM(g); return `I sold ${fmt(g)} of Pink Moon T-shirts by morning.`; } }] },
  { id: 'c_savings', emoji: '💰', title: 'A Generous Follower', setup: () => ({ amt: rand(10, 90) * 1000 }), text: c => `An elderly follower insists on handing over their entire life savings of ${fmt(c.amt)}.`, options: [
    { label: 'Accept it all', fn: c => { cM(c.amt); cS(6); karma(-5); if (chance(0.4)) S.cult.critics++; return `I accepted a follower's entire life savings of ${fmt(c.amt)}. Their family is asking questions.`; } },
    { label: 'Accept half', fn: c => { cM(c.amt / 2); return `I accepted half of a follower's savings (${fmt(c.amt / 2)}) and sent them home with soup.`; } },
    { label: 'Refuse kindly', fn: () => { cF(4); karma(4); return 'I refused a follower\'s life savings. The followers are touched.'; } }] },
  { id: 'c_dream', emoji: '🥄', title: 'Mass Dream', text: 'Every follower dreamed about spoons last night. Everyone wants to know what it means.', options: [
    { label: 'It means we need more spoons ($500)', fn: () => { cuSpend(500); cF(6); return 'I interpreted the spoon dream as a sign and bought 400 spoons.'; } },
    { label: 'It\'s probably dinner', fn: () => { cF(-1); return 'I said the spoon dream was just about dinner. A follower threw a spoon at me.'; } },
    { label: 'Start a spoon-based religion', fn: () => { cF(5); stat('happy', 3); return 'I started a sub-sect called Spoonism. It has 7 members.'; } }] },
  { id: 'c_cows', emoji: '🐄', title: 'Cow Stampede', text: 'A herd of cows burst through the commune during the morning chanting.', options: [
    { label: 'Ride one', fn: () => { stat('happy', 6); cF(3); return 'I rode a cow through the commune. It went exactly as you would expect.'; } },
    { label: 'Chant at them calmly', fn: () => chance(0.5) ? (cF(5), 'My calm chanting parted the cows like the sea. A miracle.') : (stat('health', -3), 'The cows ignored my chanting and walked all over me.') },
    { label: 'Sell tickets', fn: () => { cM(rand(2, 12) * 100); return 'I sold tickets to watch the cow chaos. People paid.'; } }] },
  { id: 'c_roomba', emoji: '🤖', title: 'Reincarnation', setup: () => ({ f: pick(S.cult.core) }), cond: () => S.cult.core.length > 0, text: c => `${c.f.name} says they are the reincarnation of a Roomba and demands to be recognized.`, options: [
    { label: 'Validate them', fn: c => { c.f.loyalty = clamp(c.f.loyalty + 10); return `I validated ${c.f.name}'s Roomba reincarnation. They bumped into a wall in gratitude.`; } },
    { label: 'Gently correct them', fn: c => { c.f.loyalty = clamp(c.f.loyalty - 5); return `I gently told ${c.f.name} they're not a Roomba. They beeped sadly.`; } },
    { label: 'Vacuum together', fn: c => { c.f.loyalty = clamp(c.f.loyalty + 6); stat('happy', 3); return `${c.f.name} and I vacuumed the commune together. It was the cleanest it's ever been.`; } }] },
  { id: 'c_noise', emoji: '🔊', title: 'Noise Complaint', text: 'Neighbors say the midnight chanting and gong are keeping them awake.', options: [
    { label: 'Apologize with muffins', fn: () => { cH(-3); return 'I apologized to the neighbors with muffins. The muffins were a hit.'; } },
    { label: 'Louder gong', fn: () => { cH(5); cF(2); return 'I responded to the noise complaint with a louder gong.'; } },
    { label: 'Buy the neighbor\'s house ($30,000)', cond: () => Math.max(0, S.cult.funds) + S.money >= 30000, fn: () => { cuSpend(30000); cF(3); return 'I bought the neighbor\'s house. Problem solved, in the most cult way possible.'; } }] },
  { id: 'c_doc', emoji: '🎥', title: 'Documentary Crew', text: 'A film crew wants to make a documentary about your movement.', options: [
    { label: 'Allow full access', fn: () => { if (cuCruelty() < 30) { const [n] = cuGain(rand(10, 40)); cF(4); return `The documentary was a hit. ${n} people joined after watching it.`; } S.cult.critics += 2; cH(10); return 'The documentary exposed the dark side of my movement.'; } },
    { label: 'Control the narrative ($2,000)', fn: () => { if (!cuSpend(2000)) return 'I couldn\'t afford to control the narrative.'; const [n] = cuGain(rand(2, 10)); return `I gave the crew a carefully curated tour. ${n} people joined.`; } },
    { label: 'Refuse', fn: () => 'I turned down a documentary crew.' }] },
  { id: 'c_viral', emoji: '📱', title: 'Gone Viral', text: 'A video of your midnight ritual is going viral online.', options: [
    { label: 'Lean in', fn: () => { const [n] = cuGain(rand(15, 60)); cH(2); return `My ritual video went viral. ${n} new people showed up.`; } },
    { label: 'Ask them to take it down', fn: () => { cH(-1); return 'I asked for the viral ritual video to be taken down. It only got bigger.'; } }] },
  { id: 'c_bake', emoji: '🧁', title: 'Bake Sale', text: 'Your followers want to hold a bake sale for the commune.', options: [
    { label: 'Make it huge', fn: () => { const g = rand(10, 60) * 100; cM(g); cF(3); return `The bake sale raised ${fmt(g)}. The lemon bars were legendary.`; } },
    { label: 'Make it holy', fn: () => { cF(6); return 'I blessed every cupcake. Sales were modest. Spirits were high.'; } }] },
  { id: 'c_doomsday', once: true, min: 0, emoji: '🌍', title: 'End of the World?', text: 'Some followers believe the world will end soon. Should you set a date?', options: [
    { label: 'Predict the end of the world', fn: () => { cF(10); S.flags.doomsdayAge = S.age; return 'I announced that the world will end next year. Everyone is cleaning their houses.'; } },
    { label: 'Say no, the world is fine', fn: () => 'I told my followers the world is not ending.' }] },
  { id: 'c_doomsday2', once: true, cond: () => S.flags.doomsdayAge != null && S.age > S.flags.doomsdayAge, emoji: '🌤️', title: 'The World Did Not End', text: 'The date has passed. Everyone is looking at you.', options: [
    { label: 'Claim our prayers saved us', fn: () => { cF(8); return 'I told everyone our prayers saved the world. They believed it, mostly.'; } },
    { label: 'Pick a new date', fn: () => { cF(2); return 'I picked a new date. A few followers are suspicious.'; } },
    { label: 'Blame a math error', fn: () => { cF(-6); const k = cuLose(rand(2, 8)); return `I blamed a math error. ${k} followers left for being mad about the "wasted weekend."`; } }] },
  { id: 'c_schism', emoji: '🍍', title: 'The Pineapple Schism', text: 'The community is split: half want pineapple on the sacred pizza, half call it heresy.', options: [
    { label: 'Side with pineapple', fn: () => { const k = cuLose(rand(1, 6)); cF(2); return `I sided with pineapple. ${k} anti-pineapple members left.`; } },
    { label: 'Ban pineapple', fn: () => { const k = cuLose(rand(1, 6)); cF(2); return `I banned pineapple. ${k} members left.`; } },
    { label: 'Declare pizza itself heresy', fn: () => { cF(-3); return 'I declared pizza heresy. Everyone is grumpy but united.'; } }] },
  { id: 'c_wedding', emoji: '💒', title: 'Wedding', text: 'Two followers want you to officiate their wedding.', options: [
    { label: 'Officiate in costume', fn: () => { cF(4); cM(rand(2, 10) * 100); return 'I officiated a follower wedding dressed as a giant sandwich. Gifts poured in.'; } },
    { label: 'Officiate normally', fn: () => { cF(2); return 'I officiated a follower wedding. It was lovely.'; } }] },
  { id: 'c_timetravel', emoji: '⏳', title: 'Time Traveler', text: 'A man in a metallic jacket claims to be from the future and says he knows how this ends.', options: [
    { label: 'Ask for lottery numbers', fn: () => chance(0.15) ? (cM(50000), 'The time traveler gave me lottery numbers and they won $50,000!') : 'The time traveler gave me lottery numbers. They were from last week.' },
    { label: 'Ask how it ends', fn: () => { cF(-2); stat('happy', -3); return 'The time traveler said "it depends" and then vanished.'; } },
    { label: 'Recruit him', fn: () => { const [n] = cuGain(1); cF(3); return n ? 'I recruited the time traveler. He says he will be a member before he joins.' : 'I tried to recruit the time traveler but we were full.'; } }] },
  { id: 'c_bigfoot', emoji: '🦶', title: 'Bigfoot Wants to Join', text: 'A very large hairy visitor appears at the commune gates and asks for membership.', options: [
    { label: 'Welcome him', fn: () => { const [n] = cuGain(rand(5, 30)); cF(5); return `Bigfoot joined ${S.cult.name}. Photographs brought ${n} curious people.`; } },
    { label: 'Ask for ID', fn: () => 'I asked Bigfoot for ID. He left offended.' }] },
  { id: 'c_meteor', once: true, emoji: '☄️', title: 'A Meteorite Lands', text: 'A small meteorite crashed into the garden. Followers are fighting over the pieces.', options: [
    { label: 'Make it the new sacred object', fn: () => { cF(10); return 'I made the meteorite the new sacred object. Everyone is thrilled.'; } },
    { label: 'Sell it ($10,000)', fn: () => { cM(10000); cF(-3); return 'I sold the meteorite for $10,000. Followers are not thrilled.'; } }] },
  { id: 'c_poach', emoji: '🦹', title: 'Rival Guru', text: 'A rival guru is poaching your followers with free yoga.', options: [
    { label: 'Offer free yoga too', fn: () => { cM(-500); cF(3); return 'I started offering free yoga too. The turf war goes on.'; } },
    { label: 'Spread rumors', fn: () => { karma(-3); cS(2); return 'I spread rumors about the rival guru. It worked, a little.'; } },
    { label: 'Wish them well', fn: () => { karma(3); const k = cuLose(rand(1, 5)); return `I wished the rival guru well. ${k} followers left for yoga.`; } }] },
  { id: 'c_missing', emoji: '🔍', title: 'The Missing Object', text: () => `The sacred ${objName()} has vanished from its pedestal!`, options: [
    { label: 'Launch a full investigation', fn: () => { cF(3); return `I searched the compound for the sacred ${objName()}. It was in the goat all along. Well, behind the goat.`; } },
    { label: 'Claim it ascended', fn: () => { cF(6); return `I told everyone the ${objName()} ascended to heaven. Someone found it behind the fridge two days later. I hid it.`; } },
    { label: 'Buy a replacement ($100)', fn: () => { cuSpend(100); return 'I quietly bought a replacement. Nobody noticed. I think.'; } }] },
  { id: 'c_sued', cond: () => cuCruelty() >= 20 || S.cult.critics >= 1, emoji: '⚖️', title: 'Family Lawsuit', text: 'A follower\'s family is suing the cult for emotional distress.', options: [
    { label: 'Settle quietly ($15,000)', fn: () => { if (!cuSpend(15000)) { cH(5); return 'I couldn\'t afford to settle. The case went to trial.'; } cH(-3); return 'I settled a lawsuit for $15,000. Nobody speaks about it.'; } },
    { label: 'Fight in court', fn: () => chance(0.5) ? 'I won the lawsuit. The judge looked deeply confused.' : (cH(8), cM(-20000), 'I lost the lawsuit and it cost $20,000.') },
    { label: 'Intimidate the family', fn: () => { cS(8); cH(8); karma(-8); return 'I had the family intimidated. It worked, and it was very much a bad idea.'; } }] },
  { id: 'c_deprog', cond: () => cuCruelty() >= 15, emoji: '🕵️', title: 'Deprogrammer', text: 'A deprogrammer hired by a follower\'s parents is trying to break in to rescue them.', options: [
    { label: 'Lock the gates', fn: () => { cS(4); cH(4); return 'I locked the gates against a deprogrammer. Everyone felt a little trapped.'; } },
    { label: 'Debate them', fn: () => chance(0.4 + S.stats.smarts / 250) ? (cF(5), 'I debated the deprogrammer and won. They stayed for dinner.') : (cF(-4), cuLose(rand(1, 4)), 'The deprogrammer out-argued me. A few followers left with them.') },
    { label: 'Offer snacks', fn: () => chance(0.5) ? (cuGain(1), 'I offered the deprogrammer snacks. They joined the cult.') : 'I offered the deprogrammer snacks. They took them and left.' }] },
  { id: 'c_ghost', emoji: '👻', title: 'Ghost in the Kitchen', text: 'Something is stealing leftovers from the commune kitchen. Followers say it is a ghost.', options: [
    { label: 'Hire an exorcist ($500)', fn: () => { cuSpend(500); cF(2); return 'I hired an exorcist. The "ghost" turned out to be a raccoon.'; } },
    { label: 'Make it a deacon', fn: () => { cF(4); return 'I made the ghost a deacon. The leftovers keep disappearing.'; } }] },
  { id: 'c_scam', emoji: '☎️', title: 'Phone Scammer', text: 'A phone scammer called the commune pretending to be tech support.', options: [
    { label: 'Sell them a membership', fn: () => { cM(rand(1, 5) * 100); return 'I sold the scammer a membership. They paid $500 and joined the chat.'; } },
    { label: 'Chant at them', fn: () => { cF(2); return 'I chanted at the phone scammer until they hung up.'; } }] },
  { id: 'c_coals', emoji: '🔥', title: 'Fire-Walking', text: 'Followers propose a fire-walking ceremony.', options: [
    { label: 'Walk first', fn: () => chance(0.7) ? (cF(8), 'I walked across hot coals without flinching. Faith is at an all-time high.') : (stat('health', -8), cF(-2), 'I walked across hot coals and burned my feet. I hid it from everyone.') },
    { label: 'Let them go first', fn: () => { cF(2); cH(3); return 'My followers walked on hot coals. A few blisters, no fatalities.'; } },
    { label: 'Substitute with warm sand', fn: () => { cF(1); return 'I replaced the coals with warm sand. Safety first.'; } }] },
  { id: 'c_celeb', cond: () => S.cult.followers >= 100, emoji: '🌟', title: 'Celebrity Visit', text: 'A famous actor visits the commune "to find themselves."', options: [
    { label: 'Give them the VIP tour', fn: () => { const [n] = cuGain(rand(20, 100)); cF(4); return `A celebrity visited the commune and posted about it. ${n} people joined.`; } },
    { label: 'Ask for a donation', fn: () => { const g = rand(10, 100) * 1000; cM(g); return `A celebrity donated ${fmt(g)} to the commune.`; } }] },
  { id: 'c_fast', cond: () => cuCruelty() >= 40, emoji: '🚑', title: 'A Follower Collapses', text: 'A follower collapsed during a long mandatory fast. They need medical help.', options: [
    { label: 'Call an ambulance', fn: () => { cH(2); cF(-2); cS(-4); return 'I called an ambulance for a collapsed follower. They recovered, and I eased the fasting rules.'; } },
    { label: 'Call it a "spiritual episode"', fn: () => { S.cult.deaths++; cH(12); cS(10); karma(-12); return 'I called it a "spiritual episode" and refused outside help. A follower died. Everyone is looking at me.'; } }] },
  { id: 'c_roof', emoji: '🏚️', title: 'Leaky Roof', text: 'The dormitory roof is leaking again.', options: [
    { label: 'Fix it ($1,500)', fn: () => { cuSpend(1500); cF(1); return 'I fixed the roof for $1,500.'; } },
    { label: 'Declare it a holy shower', fn: () => { cF(3); stat('happy', -2); return 'I declared the leak a holy shower. Nobody was fooled, but they all got wet.'; } }] },
  { id: 'c_hugs', emoji: '🫶', title: 'Spontaneous Group Hug', text: 'Without warning, the whole commune stops and starts hugging.', options: [
    { label: 'Join in', fn: () => { cF(4); stat('happy', 6); return 'I joined a spontaneous group hug. It was weirdly healing.'; } },
    { label: 'Make it a holiday', fn: () => { cF(5); return 'I declared Spontaneous Hug Day a permanent holiday. Calendar updated.'; } }] }
];
function cuRandomEvents() {
  let n = chance(0.85) ? 1 : 0; if (chance(0.3)) n++;
  const used = new Set();
  for (let i = 0; i < n; i++) {
    if (!S.cult) return;
    const pool = CULT_EVENTS.filter(e => !used.has(e.id) && (!e.cond || e.cond()) && !(e.once && S.flags['ev_' + e.id]));
    if (!pool.length) return;
    const wt = e => typeof e.w === 'function' ? e.w() : (e.w || 1);
    let r = Math.random() * pool.reduce((s, e) => s + wt(e), 0), ev = pool[0];
    for (const e of pool) { r -= wt(e); if (r <= 0) { ev = e; break; } }
    used.add(ev.id); fireEvent(ev);
  }
}

/* ---------- menus ---------- */
const barInv = v => `<div class="bar"><i style="width:${v}%;background:${barColor(100 - v)}"></i></div>`;
function cultIntroSheet() {
  return [{ html: `<div class="big">🔮</div><div class="ctitle">Cult DLC</div><p>Found your own movement. Choose what it believes in, pick three silly rules, buy a commune and welcome followers. Pray to a sacred object, throw ridiculous rituals and build lavish expansions.</p><p><b>Stay on the right side of the law.</b> Mistreat your followers or silence people who speak out and you'll attract police attention, and that can end badly.</p>${S.age < 18 ? '<p class="muted">You must be 18 to start.</p>' : ''}` },
    S.age >= 18 && !S.jail ? { icon: '🔮', title: 'Found a cult', fn: foundCult } : null];
}
function cultSheet() {
  if (!S.cult) return cultIntroSheet();
  const c = S.cult, t = cuTier(), b = cuBelief(), cap = cuCap(), cr = cuCruelty();
  const items = [{ html: `<div class="big">${b.icon}</div><div class="ctitle">${esc(c.name)}</div><div class="muted">${esc(c.title)} ${esc(S.first + ' ' + S.last)} · ${esc(b.name)}</div>
    <div class="kv"><span>Followers</span><b>${c.followers.toLocaleString()} / ${cap.toLocaleString()}</b></div>${barHtml(Math.min(100, Math.round(c.followers / cap * 100)))}
    <div class="kv"><span>Belief meter</span><b>${c.faith}% · ${faithLabel(c.faith)}</b></div>${barHtml(c.faith)}
    <div class="kv"><span>Treasury</span><b class="${c.funds < 0 ? 'neg' : ''}">${fmt(c.funds)}</b></div>
    <div class="kv"><span>Police attention</span><b>${c.heat}%</b></div>${barInv(c.heat)}
    <div class="kv"><span>Mistreatment</span><b>${cr}%</b></div>${barInv(cr)}
    <div class="kv"><span>Home</span><b>${t.icon} ${esc(t.name)}</b></div>
    <div class="kv"><span>Sacred object</span><b>${cuObj().icon} The ${esc(cuObj().name)}</b></div>
    ${cuRules().map((r, i) => `<div class="kv"><span>Rule ${i + 1}</span><b>${r.icon} ${esc(r.text)}</b></div>`).join('')}
    ${c.deaths ? `<div class="kv"><span>Deaths on your watch</span><b class="neg">${c.deaths}</b></div>` : ''}` }];
  if (S.jail) return items.concat([{ html: '<p class="muted">You\'re in prison. Your followers are drifting away without their leader.</p>' }]);
  items.push({ h: 'Spread the Word' });
  Object.entries(CU_RECRUIT).forEach(([k, R]) => { const lock = R.need && !R.need(); items.push({ icon: lock ? '🔒' : R.icon, title: R.title, sub: lock ? R.sub : `${R.sub}`, cls: lock ? 'locked' : '', fn: lock ? null : () => cuRecruit(k) }); });
  items.push({ h: 'Worship' });
  items.push({ icon: cuObj().icon, title: `Pray to the ${cuObj().name}`, sub: 'Belief · 3 a year', fn: cuPray });
  items.push({ icon: '🎤', title: 'Give a sermon', sub: 'Belief', fn: cuSermon });
  items.push({ icon: '🍽️', title: 'Throw a feast', sub: `${fmt(Math.max(100, c.followers * 15))}`, fn: cuFeast });
  items.push({ icon: '🔮', title: 'Perform a ritual', sub: 'Ridiculous. Effective.', fn: () => openSheet('Rituals', ritualSheet) });
  items.push({ icon: '🫂', title: 'Mingle with followers', sub: 'Funny conversations', fn: cuMingle });
  items.push({ icon: '👥', title: 'Followers', sub: `${c.core.length} notable members`, fn: () => openSheet('Followers', followersSheet) });
  items.push({ h: 'Money' });
  Object.entries(CU_FUND).forEach(([k, F]) => { const lock = !F.need(); items.push({ icon: lock ? '🔒' : F.icon, title: F.title, sub: F.sub, cls: lock ? 'locked' : '', fn: lock ? null : () => cuFund(k) }); });
  items.push({ icon: '💰', title: 'Take money from the treasury', sub: 'Move cash into your own account', fn: () => openSheet('Treasury', treasurySheet) });
  items.push({ h: 'Commune' });
  const next = CULT_COMMUNES[c.tier + 1];
  if (next) items.push({ icon: next.icon, title: `Move to ${next.name}`, sub: `${fmt(Math.max(0, next.price - Math.round(t.price * 0.5)))} · fits ${next.cap.toLocaleString()}`, fn: cuUpgrade });
  items.push({ icon: '🏗️', title: 'Lavish expansions', sub: `${c.exps.length} built`, fn: () => openSheet('Expansions', expansionSheet) });
  items.push({ h: 'Leadership' });
  items.push({ icon: '📜', title: 'Cult policies', sub: 'Tithes, leaving, daily routine', fn: () => openSheet('Policies', policySheet) });
  if (c.followers >= 5) items.push({ icon: '🌑', title: 'The dark path', sub: 'Unethical. Ends badly.', cls: 'danger', fn: () => openSheet('The Dark Path', darkSheet) });
  items.push({ icon: '🚪', title: 'Disband the cult', cls: 'danger', fn: () => confirmThen(`Disband ${c.name}? Everyone goes home.`, () => { const n = c.name; cuDissolve('disbanded'); log(`I disbanded ${n}.`); return null; }) });
  return items;
}
function ritualSheet() { return [{ html: '<p class="muted">Three rituals a year. Better belief means better outcomes. Expect the occasional mishap.</p>' }].concat(CULT_RITUALS.map(R => ({ icon: R.icon, title: R.name, sub: R.cost ? fmt(R.cost) : 'Free', fn: () => cuRitual(R) }))); }
function treasurySheet() {
  const c = S.cult;
  return [{ html: `<div class="kv"><span>Treasury</span><b>${fmt(c.funds)}</b></div><div class="kv"><span>Your money</span><b>${fmt(S.money)}</b></div><p class="muted">Taking huge sums makes followers grumble.</p>` },
    { h: 'Withdraw' }, { icon: '💵', title: 'Take $1,000', fn: () => cuWithdraw(1000) }, { icon: '💵', title: 'Take $10,000', fn: () => cuWithdraw(10000) }, { icon: '💵', title: 'Take $100,000', fn: () => cuWithdraw(100000) }, { icon: '🏦', title: 'Take everything', fn: () => cuWithdraw('all') },
    { h: 'Deposit' }, { icon: '🪙', title: 'Put in $1,000', fn: () => cuDeposit(1000) }, { icon: '🪙', title: 'Put in $10,000', fn: () => cuDeposit(10000) }];
}
function expansionSheet() {
  const c = S.cult;
  return [{ html: `<p class="muted">Expansions can add room, income and belief, and some attract attention. Paid from the treasury first, then your own money.</p>` }]
    .concat(CULT_EXPANSIONS.map(e => { const own = c.exps.includes(e.id), lock = c.tier < e.min;
      const fx = [e.cap ? `+${e.cap} room` : '', e.income ? `+${fmt(e.income)}/yr` : '', e.faith ? `+${e.faith} belief/yr` : '', e.heat ? 'draws attention' : ''].filter(Boolean).join(' · ');
      return { icon: own ? '✅' : lock ? '🔒' : e.icon, title: e.name, sub: own ? `Built · ${e.desc}` : lock ? `Needs ${CULT_COMMUNES[e.min].name}` : `${e.desc}${fx ? ' · ' + fx : ''}`, right: own ? '' : fmt(e.cost), cls: lock ? 'locked' : '', fn: own || lock ? null : () => cuBuyExp(e) }; }));
}
function policySheet() {
  const c = S.cult;
  const sets = [
    ['tithe', 'Tithe', ['Voluntary donations', 'Mandatory 10% tithe (mistreatment +8)', 'Hand over ALL possessions (mistreatment +22)'], ['💝', '💸', '🏦']],
    ['exit', 'Leaving policy', ['The door is always open', 'Guilt-trip leavers (30% fewer leave, mistreatment +10)', 'Locked gates (almost nobody leaves, mistreatment +30)'], ['🚪', '😢', '🔒']],
    ['regimen', 'Daily routine', ['Relaxed', 'Strict 16-hour days (+50% income, mistreatment +20)'], ['🛋️', '⏱️']]
  ];
  const items = [{ html: '<p class="muted">Harsh policies bring in money and keep people from leaving, but they count as mistreatment. That draws police attention.</p>' }];
  for (const [k, h, labels, icons] of sets) { items.push({ h }); labels.forEach((l, i) => items.push({ icon: icons[i], title: (c.policy[k] === i ? '✔ ' : '') + l, cls: i > 0 ? 'danger' : '', fn: () => { if (c.policy[k] === i) return; c.policy[k] = i; if (i > 0 && k === 'tithe') cF(-3); if (i > 0) karma(-3); log(`I changed the cult's ${h.toLowerCase()} policy: ${l.split(' (')[0].toLowerCase()}.`); } })); }
  return items;
}
function darkSheet() {
  const c = S.cult;
  return [{ html: `<p class="muted"><b>Warning:</b> these options are cruel and they have consequences. Police attention builds, and a cult that mistreats people or silences those who leave and speak out can end in a police siege.</p><div class="kv"><span>Ex-members speaking out</span><b>${c.critics}</b></div><div class="kv"><span>People silenced</span><b>${c.silenced}</b></div>` },
    { icon: '😠', title: 'Punish a doubter', fn: () => cuDark('punish') },
    { icon: '📵', title: 'Confiscate phones and passports', fn: () => cuDark('phones') },
    { icon: '📣', title: 'Mandatory public confession night', fn: () => cuDark('confess') },
    { icon: '🤫', title: 'Silence a critic', sub: c.critics ? `${c.critics} critic${c.critics > 1 ? 's' : ''} out there` : 'No critics right now', cls: 'danger', fn: () => cuDark('silence') }];
}
function followersSheet() {
  const c = S.cult;
  const items = [{ html: `<div class="kv"><span>Total followers</span><b>${c.followers.toLocaleString()}</b></div><div class="kv"><span>Lieutenants</span><b>${cuLieutenants()} / 4</b></div><div class="kv"><span>People who left</span><b>${c.exes.toLocaleString()}</b></div><div class="kv"><span>Speaking out against you</span><b>${c.critics}</b></div>` }];
  c.core.forEach(f => items.push({ icon: '🙂', title: `${f.name}${f.role === 'Lieutenant' ? ' 🎖️' : ''}`, sub: `${f.role} · ${f.quirk}`, bar: f.loyalty, fn: () => openSheet(f.name, () => followerSheet(f)) }));
  return items;
}
function followerSheet(f) {
  if (!S.cult || !S.cult.core.includes(f)) { stack.pop(); return []; }
  const A = (icon, title, kind, extra = {}) => Object.assign({ icon, title, fn: () => cuInteract(f, kind) }, extra);
  return [{ html: `<div class="big">🙂</div><div class="ctitle">${esc(f.name)}</div><div class="muted">${esc(f.role)} · ${esc(f.quirk)}</div><div class="kv"><span>Loyalty</span><b>${f.loyalty}%</b></div>${barHtml(f.loyalty)}` },
    A('🍪', 'Share a snack', 'snack'), A('🤔', 'Ask for advice', 'advice'), A('✨', 'Give a blessing', 'bless'), A('🫂', 'Hug', 'hug'), A('🧹', 'Assign a chore', 'chore'),
    A('🎖️', 'Promote to Lieutenant', 'promote'), A('💵', 'Ask for a donation', 'donate', { cls: 'danger' }), A('🚪', 'Banish from the commune', 'banish', { cls: 'danger' })];
}
