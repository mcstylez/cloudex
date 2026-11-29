'use strict';
/* ================= Utilities ================= */
const $ = s => document.querySelector(s);
const rand = (a, b) => Math.floor(Math.random() * (b - a + 1)) + a;
const chance = p => Math.random() < p;
const pick = a => a[Math.floor(Math.random() * a.length)];
const clamp = (v, lo = 0, hi = 100) => Math.max(lo, Math.min(hi, v));
const fmt = n => (n < 0 ? '-$' : '$') + Math.abs(Math.round(n)).toLocaleString('en-US');
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const opposite = g => g === 'male' ? 'female' : 'male';
const aOrAn = w => /^[aeiou]/i.test(w) ? 'an' : 'a';
const SAVE_KEY = 'lifetime-save-v1'; // key kept so older saves migrate

let S = null; // the current life

/* ================= State helpers ================= */
function countryOf(name) { return COUNTRIES.find(c => c.name === (name || S.country)) || COUNTRIES[0]; }
function stat(k, d) { S.stats[k] = clamp(S.stats[k] + d); }
function karma(d) { S.karma = clamp(S.karma + d); }
function log(text) { if (text) S.log[S.log.length - 1].lines.push(text); }
function startYear() { S.log.push({ age: S.age, lines: [] }); if (S.log.length > 200) S.log.shift(); }
function taxRate() { const t = typeof law === 'function' ? law('tax') : undefined; return t === 0 ? 0.8 : t === 1 ? 0.68 : 0.75; }
function healthCost() { const h = typeof law === 'function' ? law('health') : undefined; return h === 0 ? 0.25 : h === 1 ? 1.3 : 1; }
function yearLaws() {
  if (law('climate') === 0) stat('health', 1);
  if (law('climate') === 1 && S.age >= 18) S.money += 300;
}
function useAct(key, max) { S.yearActs[key] = (S.yearActs[key] || 0) + 1; return S.yearActs[key] <= max; }

const getPartner = () => S.rels.find(r => r.alive && ['partner', 'fiance', 'spouse'].includes(r.type));
const parents = () => S.rels.filter(r => r.alive && (r.type === 'mother' || r.type === 'father'));
const kids = () => S.rels.filter(r => r.alive && r.type === 'child');
const hasPet = () => S.rels.some(r => r.alive && r.type === 'pet');
const relAdj = (p, d) => { if (p) p.rel = clamp(p.rel + d); };
const parentsAdj = d => parents().forEach(p => relAdj(p, d));
const nm = p => p.type === 'pet' ? p.first : `${p.first} ${p.last}`;

function makePerson(o = {}) {
  const np = NAMES[countryOf().names];
  const gender = o.gender || pick(['male', 'female']);
  const p = { id: S.nextId++, type: 'friend', gender, first: pick(gender === 'male' ? np.m : np.f), last: pick(np.last),
    age: 0, rel: rand(50, 90), alive: true, looks: rand(10, 100), smarts: rand(10, 100), job: null, acts: 0 };
  for (const k in o) if (o[k] !== undefined && k !== 'parents') p[k] = o[k];
  p.gender = gender;
  if (!o.first && ['sibling', 'child'].includes(p.type)) { // avoid repeating names inside a family
    const taken = new Set(S.rels.map(r => r.first).concat(S.first));
    for (let t = 0; t < 8 && taken.has(p.first); t++) p.first = pick(gender === 'male' ? np.m : np.f);
  }
  if (!p.app) p.app = o.parents ? inheritAppearance(o.parents[0], o.parents[1], gender, S.country) : randomAppearance(gender, S.country);
  if (!p.trait) p.trait = pick(TRAITS);
  if (p.age >= 18 && !p.job) p.job = pick(PARENT_JOBS);
  return p;
}
function addPet(species) {
  const def = PETS.find(p => p.species === species);
  const pet = { id: S.nextId++, type: 'pet', species, icon: def.icon, gender: pick(['male', 'female']), first: pick(PET_NAMES), last: '',
    age: rand(0, 2), rel: rand(70, 95), alive: true, lifespan: rand(def.life[0], def.life[1]), acts: 0 };
  S.rels.push(pet);
  return pet;
}
function relLabel(p) {
  const m = p.gender === 'male';
  switch (p.type) {
    case 'father': return 'Father';
    case 'mother': return 'Mother';
    case 'sibling': return m ? 'Brother' : 'Sister';
    case 'partner': return m ? 'Boyfriend' : 'Girlfriend';
    case 'fiance': return m ? 'Fiancé' : 'Fiancée';
    case 'spouse': return m ? 'Husband' : 'Wife';
    case 'child': return m ? 'Son' : 'Daughter';
    case 'ex': return m ? 'Ex-partner' : 'Ex-partner';
    case 'pet': return p.species;
    default: return 'Friend';
  }
}
function personEmoji(p) {
  if (p.type === 'pet') return p.icon;
  const m = p.gender === 'male';
  if (p.age < 3) return '👶';
  if (p.age < 13) return m ? '👦' : '👧';
  if (p.age < 60) return m ? '👨' : '👩';
  return m ? '👴' : '👵';
}
function jobPhrase(job) { return job === 'Unemployed' ? 'who is unemployed' : `${aOrAn(job)} ${job.toLowerCase()}`; }
function wealthFor(job) { return rand(2, 60) * 1000 * (RICH_JOBS.includes(job) ? 6 : job === 'Unemployed' ? 0.2 : 1); }
function assetValue() { return S.assets.reduce((s, a) => s + a.value, 0); }
function netWorth() { return S.money + assetValue() - S.loans; }

/* ================= New life ================= */
function baseLife(o) {
  return {
    v: 2, first: o.first, last: o.last, gender: o.gender, age: o.age || 0, country: o.country, city: o.city, alive: true,
    stats: { happy: rand(70, 100), health: rand(80, 100), smarts: rand(5, 100), looks: rand(5, 100) },
    karma: 50, money: 0, loans: 0,
    edu: { level: 0, current: null, year: 0, major: null, gradType: null, fund: null, degrees: [], majors: [], grads: [], dropped: false, exams: [], examScore: null, uni: null, prestige: 0, tuition: 0 },
    app: o.app || randomAppearance(o.gender, o.country), prison: null, pol: null, nation: null, social: null, cult: null, cultLegacy: null, fugitive: false, fugitiveLeft: 0,
    job: null, jobs: [], retired: false, pension: 0,
    jail: 0, record: [], crimes: 0, diseases: [], rels: [], assets: [], log: [], nextId: 1,
    flags: {}, yearActs: {}, pregnant: false, license: false, cause: null, generation: 1, lineage: [],
    market: null, jobBoard: null, birth: { month: pick(MONTHS), day: rand(1, 28) }
  };
}

function newLife(o = {}) {
  const country = o.country ? countryOf(o.country) : pick(COUNTRIES);
  const np = NAMES[country.names];
  const gender = o.gender || pick(['male', 'female']);
  S = baseLife({ first: o.first || pick(gender === 'male' ? np.m : np.f), last: o.last || pick(np.last), gender, country: country.name, city: pick(country.cities), app: o.app });
  startYear();
  const shareSkin = chance(0.5);
  const dad = makePerson({ type: 'father', gender: 'male', age: rand(20, 48), last: S.last, rel: rand(55, 100), app: parentFromChild(S.app, 'male', S.country, shareSkin) });
  const mom = makePerson({ type: 'mother', gender: 'female', age: rand(18, 42), last: S.last, rel: rand(60, 100), app: parentFromChild(S.app, 'female', S.country, !shareSkin) });
  dad.wealth = wealthFor(dad.job); mom.wealth = wealthFor(mom.job);
  if (chance(0.06)) dad.alive = false; // absent/deceased father occasionally
  S.rels.push(dad, mom);
  log(`I was born a ${gender} in ${S.city}, ${S.country}.`);
  log(`My birthday is ${S.birth.month} ${S.birth.day}. My name is ${S.first} ${S.last}.`);
  if (dad.alive) log(`My father is ${nm(dad)}, ${jobPhrase(dad.job)} (age ${dad.age}).`);
  else log(`My father, ${nm(dad)}, passed away before I was born.`);
  log(`My mother is ${nm(mom)}, ${jobPhrase(mom.job)} (age ${mom.age}).`);
  const sibs = mom.age >= 20 ? rand(0, 2) : 0;
  for (let i = 0; i < sibs; i++) {
    const s = makePerson({ type: 'sibling', age: rand(1, Math.min(12, mom.age - 18)), last: S.last, rel: rand(40, 90), parents: [dad.app, mom.app] });
    S.rels.push(s);
    log(`I have an older ${relLabel(s).toLowerCase()}, ${s.first} (age ${s.age}).`);
  }
  polInit();
  closeSheet();
  hideScreen();
  save(); render();
}

/* ================= Aging up ================= */
function ageUp() {
  if (!S || !S.alive || modalOpen) return;
  closeSheet();
  S.age++;
  startYear();
  yearSocial(); // uses last year's activity before it resets
  S.yearActs = {};
  yearRelatives();
  yearFamily();
  if (S.jail > 0) yearJail(); else { yearEducation(); yearJob(); yearFugitive(); }
  yearMoney();
  yearHealth();
  yearMilestones();
  yearPolitics();
  yearLaws();
  if (S.alive) yearCult();
  if (S.alive) checkDeath();
  if (S.alive) yearEvents();
  render(); save();
  if (!modalOpen) showModal();
}

function mortality(age) {
  if (age < 1) return 0.002;
  if (age < 18) return 0.0002;
  if (age < 50) return 0.0007;
  return Math.min(0.9, 0.002 * Math.exp((age - 50) / 9));
}

function yearRelatives() {
  for (const p of S.rels) {
    if (!p.alive) continue;
    p.age++; p.acts = 0;
    if (p.type !== 'ex') p.rel = clamp(p.rel - rand(0, 3));
    const dies = p.type === 'pet' ? (p.age >= p.lifespan && chance(0.5)) : chance(mortality(p.age));
    if (dies) { p.alive = false; onRelDeath(p); continue; }
    if (p.type === 'child' && p.age === 18) { p.job = pick(PARENT_JOBS.filter(j => j !== 'Unemployed')); log(`My ${relLabel(p).toLowerCase()} ${p.first} turned 18 and moved out.`); }
    if (p.type === 'friend' && p.rel < 10 && chance(0.5)) { p.type = 'gone'; log(`My friendship with ${nm(p)} faded away.`); }
    if ((p.type === 'partner' || p.type === 'fiance') && p.rel < 15 && chance(0.5)) {
      p.type = 'ex'; stat('happy', -10);
      log(`${p.first} broke up with me.`);
      modal({ emoji: '💔', title: 'Dumped', text: `${p.first} broke up with you.`, options: [{ label: 'OK' }] });
    }
  }
  S.rels = S.rels.filter(r => r.type !== 'gone');
}

function onRelDeath(p) {
  const label = relLabel(p).toLowerCase();
  const cause = p.type === 'pet' ? 'old age' : p.age > 70 ? 'old age' : pick(['a heart attack', 'a car accident', 'cancer', 'a stroke', 'pneumonia']);
  log(`My ${label} ${nm(p)} died at age ${p.age} from ${cause}.`);
  stat('happy', -Math.round(p.rel / 5));
  let text = `Your ${label} ${nm(p)} has died at age ${p.age} from ${cause}.`;
  if ((p.type === 'mother' || p.type === 'father') && p.wealth && chance(0.4 + p.rel / 200)) {
    const inh = Math.round(p.wealth * (0.4 + Math.random() * 0.6) * (1 + p.age / 40));
    S.money += inh;
    log(`I inherited ${fmt(inh)} from my ${label}.`);
    text += ` You inherited ${fmt(inh)}.`;
  }
  modal({ emoji: p.type === 'pet' ? '🌈' : '⚰️', title: 'Rest in Peace', text, options: [{ label: 'OK' }] });
}

function yearFamily() {
  if (S.pregnant) {
    S.pregnant = false;
    const other = S.rels.find(r => r.id === S.pregnantWith);
    const baby = makePerson({ type: 'child', age: 0, last: S.last, rel: rand(80, 100), parents: [S.app, other && other.app] });
    S.rels.push(baby);
    stat('happy', 12);
    const who = S.gender === 'female' ? 'I' : (other ? other.first : 'My partner');
    log(`${who} gave birth to a baby ${baby.gender === 'male' ? 'boy' : 'girl'}, ${baby.first}!`);
    modal({ emoji: '👶', title: 'It\'s a ' + (baby.gender === 'male' ? 'Boy' : 'Girl') + '!', text: `Welcome to the world, ${baby.first} ${baby.last}!`, options: [{ label: 'Yay!' }] });
  }
  const mom = S.rels.find(r => r.type === 'mother');
  if (mom && mom.alive && mom.age < 42 && S.age < 16 && chance(0.07)) {
    const dad = S.rels.find(r => r.type === 'father');
    const sib = makePerson({ type: 'sibling', age: 0, last: S.last, rel: rand(50, 90), parents: [mom.app, dad && dad.app] });
    S.rels.push(sib);
    log(`My mother gave birth to a baby ${sib.gender === 'male' ? 'brother' : 'sister'}, ${sib.first}.`);
  }
}

function chargeTuition() {
  const e = S.edu;
  const t = Math.round((e.tuition || (e.current === 'uni' ? schoolOf().tuition : gradTuition(e.gradType))) * (law('tuition') === 0 ? 0 : law('tuition') === 1 ? 1.3 : 1));
  if (e.fund === 'loans') S.loans += t;
  else if (e.fund === 'self') S.money -= t;
}

function leaveStudent() {
  if (S.job && S.job.pt) { S.job.pt = false; S.job.salary *= 2; log(`My job as ${aOrAn(S.job.title)} ${S.job.title} became full-time.`); }
}

function yearEducation() {
  const e = S.edu;
  const sc = schoolOf();
  if (S.age === sc.stages[0][0] && !e.current && e.level === 0 && !e.dropped) { e.current = 'school'; log(`I started ${sc.stages[0][1]}.`); schoolStartEvents(); return; }
  if (e.current === 'school') {
    const st = sc.stages.find(x => x[0] === S.age);
    if (st && S.age !== sc.stages[0][0]) log(`I started ${st[1]}.`);
    stat('smarts', rand(0, 2));
    const ex = sc.exams.find(x => x.age === S.age);
    if (ex && S.age < 18) examEvent(ex);
    if (S.age >= 18) {
      e.current = null;
      const fe = finalExam();
      const passed = fe && e.examScore != null ? e.examScore >= 40 : (S.stats.smarts >= 8 || chance(0.6));
      if (passed) {
        e.level = 1; e.degrees.push(sc.diploma);
        log(`I graduated from ${stageName(17)} with my ${sc.diploma}!`);
        stat('happy', 6);
        leaveStudent();
        graduationChoice();
      } else { log(`I failed ${fe ? 'my ' + fe.name : 'my final exams'} and didn't graduate.`); stat('happy', -10); leaveStudent(); }
    }
  } else if (e.current === 'uni') {
    e.year++; stat('smarts', rand(1, 3));
    if (e.year >= 4) {
      e.current = null; e.level = Math.max(e.level, 2); e.degrees.push(`Bachelor's in ${e.major}`); e.majors.push(e.major);
      log(`I graduated from ${e.uni || 'university'} with a degree in ${e.major}!`); stat('happy', 10); leaveStudent();
      modal({ emoji: '🎓', title: 'Graduation!', text: `You earned a Bachelor's degree in ${e.major}! Check Occupation for jobs or graduate school.`, options: [{ label: 'Woohoo!' }] });
    } else chargeTuition();
  } else if (e.current === 'grad') {
    e.year++; stat('smarts', rand(1, 3));
    const g = GRAD[e.gradType];
    if (e.year >= g.years) {
      e.current = null; e.level = 3; e.degrees.push(g.degree); e.grads.push(e.gradType);
      log(`I graduated from ${g.name.toLowerCase()} with a ${g.degree}!`); stat('happy', 12); leaveStudent();
      modal({ emoji: '🎓', title: 'Graduation!', text: `You graduated from ${g.name}! New careers are open to you.`, options: [{ label: 'Excellent' }] });
    } else chargeTuition();
  }
}

function yearJob() {
  const j = S.job;
  if (j) {
    S.money += Math.round(j.salary * taxRate()); // after taxes
    j.years++; j.levelYears++;
    j.perf = clamp(j.perf + rand(-10, 7) + Math.round((S.stats.smarts - 50) / 25) + Math.round((S.stats.happy - 50) / 30));
    j.salary = Math.round(j.salary * (law('immigration') === 0 ? 1.03 : law('immigration') === 1 ? 1.015 : 1.02));
    if (j.perf < 15 && chance(0.6)) {
      log(`I was fired from my job as ${aOrAn(j.title)} ${j.title} at ${j.company}.`);
      stat('happy', -12); endJob();
      modal({ emoji: '📦', title: 'Fired!', text: `You were fired from ${j.company} for poor performance.`, options: [{ label: 'Ugh' }] });
    }
  }
  if (S.retired) S.money += Math.round(S.pension * (law('pensions') === 0 ? 1.25 : law('pensions') === 1 ? 0.85 : 1));
  S.jobBoard = null;
}

function endJob() { if (S.job) S.jobs.push({ title: S.job.title, company: S.job.company, years: S.job.years }); S.job = null; }

function yearJail() {
  S.jail--;
  stat('happy', -rand(2, 6));
  if (S.jail <= 0) {
    S.jail = 0;
    log('I was released from prison!');
    stat('happy', 15);
    modal({ emoji: '🔓', title: 'Freedom!', text: 'You have been released from prison.', options: [{ label: 'Finally' }] });
  } else log(`I have ${S.jail} year${S.jail > 1 ? 's' : ''} left on my prison sentence.`);
}

function yearMoney() {
  if (S.loans > 0 && S.age >= 18 && !S.edu.current && S.jail === 0) {
    const pay = Math.min(S.loans, Math.max(2000, Math.round(S.loans * 0.1)));
    S.loans -= pay; S.money -= pay;
    if (S.loans === 0) log('I finished paying off all my debt!');
  }
  for (const a of S.assets) {
    if (a.kind === 'house') { a.value = Math.round(a.value * (1 + (rand(-4, 8) + (law('housing') === 1 ? 2 : 0)) / 100)); S.money -= Math.round(a.value * 0.01); }
    else { a.value = Math.round(a.value * 0.86); S.money -= Math.round(a.paid * 0.02); }
  }
  if (S.money < 0 && S.age >= 18) { stat('happy', -4); if (S.money < -10000) log('I\'m struggling with debt.'); }
}

function yearHealth() {
  const a = S.age;
  if (a < 50) stat('health', rand(0, 2) + (S.stats.health < 50 ? 1 : 0));
  if (a > 40) stat('health', -rand(0, 2));
  if (a > 60) stat('health', -rand(0, 3));
  if (a > 75) stat('health', -rand(1, 4));
  if (a > 35) stat('looks', -rand(0, 1));
  if (a > 55) stat('looks', -rand(0, 2));
  if (S.flags.smoker) stat('health', -2);
  for (const d of S.diseases.slice()) {
    const D = DISEASES[d];
    stat('health', -D.drain);
    if (D.happyDrain) stat('happy', -D.happyDrain);
    if (D.smartsDrain) stat('smarts', -D.smartsDrain);
    if (D.looksDrain) stat('looks', -D.looksDrain);
    if (D.selfHeal && chance(D.selfHeal)) { S.diseases = S.diseases.filter(x => x !== d); log(`My ${d.toLowerCase()} went away on its own.`); }
  }
  // parents look after sick children
  if (a < 18 && parents().length && S.diseases.length && chance(0.7)) {
    const d = S.diseases.shift();
    log(`My parents took me to the doctor and I was treated for ${d.toLowerCase()}.`);
  }
  if (chance(0.02 + a / 1500 + (S.stats.health < 40 ? 0.03 : 0))) {
    const opts = Object.keys(DISEASES).filter(n => { const D = DISEASES[n]; return !S.diseases.includes(n) && a >= (D.minAge || 0) && a <= (D.maxAge || 200) && (!D.countries || D.countries.includes(S.country)); });
    if (opts.length) {
      const d = pick(opts);
      S.diseases.push(d);
      log(`I was diagnosed with ${d.toLowerCase()}.`);
      modal({ emoji: '🤒', title: 'Diagnosis', text: `You've been diagnosed with ${d}. Visit the doctor in Activities to get treated.`, options: [{ label: 'OK' }] });
    }
  }
  // happiness drifts toward a baseline
  stat('happy', Math.sign(60 - S.stats.happy) * rand(0, 2) + rand(-2, 2));
}

function yearMilestones() {
  const a = S.age;
  if (a === 1) log(`I said my first word: "${pick(['mama', 'dada', 'no', 'doggy', 'ball', 'uh-oh'])}".`);
  if (a === 2) log('I took my first steps.');
  if (a === 18) log('I am now a legal adult.');
  if (a === 65 && S.job) log('Many of my peers are retiring.');
}

function checkDeath() {
  let p = mortality(S.age);
  const h = S.stats.health;
  if (h < 50) p *= 1 + (50 - h) / 12;
  let lethal = null;
  for (const d of S.diseases) if (DISEASES[d].lethal) { p += DISEASES[d].lethal; lethal = d; }
  if (h <= 0) p = 1;
  if (chance(p)) {
    const cause = lethal && chance(0.7) ? lethal.toLowerCase() : S.age >= 75 ? 'old age' : h < 25 ? 'poor health' : pick(['a heart attack', 'a stroke', 'a car accident', 'an aneurysm']);
    die(cause);
  }
}

function yearEvents() {
  if (S.jail > 0) { const pe = PRISON_EVENTS.filter(e => !e.cond || e.cond()); if (chance(0.6) && pe.length) fireEvent(pick(pe)); return; }
  let n = chance(0.75) ? 1 : 0;
  if (chance(0.3)) n++;
  const used = new Set();
  for (let i = 0; i < n; i++) {
    const pool = EVENTS.filter(e => !used.has(e.id) && S.age >= e.min && S.age <= (e.max || 200) && (!e.cond || e.cond()) && !(e.once && S.flags['ev_' + e.id]));
    if (!pool.length) break;
    const total = pool.reduce((s, e) => s + (e.w || 1), 0);
    let r = Math.random() * total, ev = pool[0];
    for (const e of pool) { r -= (e.w || 1); if (r <= 0) { ev = e; break; } }
    used.add(ev.id);
    fireEvent(ev);
  }
}

function fireEvent(e) {
  S.flags['ev_' + e.id] = 1;
  if (e.auto) { log(e.fn()); return; }
  const ctx = e.setup ? e.setup() : {};
  if (!ctx) return;
  const opts = e.options.filter(o => !o.cond || o.cond(ctx)).map(o => ({ label: o.label, fn: () => o.fn(ctx) }));
  modal({ emoji: e.emoji, title: typeof e.title === 'function' ? e.title(ctx) : e.title, text: typeof e.text === 'function' ? e.text(ctx) : e.text, options: opts });
}

/* ================= Education ================= */
function graduationChoice() {
  modal({ emoji: '🎓', title: 'Graduate!', text: `You earned your ${schoolOf().diploma}! What's next?`, options: [
    { label: 'Go to university', fn: () => { universityFlow(); return null; } },
    { label: 'Get a job', fn: () => 'I decided to skip college and enter the workforce.' },
    { label: 'Take a gap year', fn: () => { stat('happy', 5); return 'I decided to take a gap year.'; } }
  ] }, true);
}

function fundingChoice(tuition, enroll) {
  const opts = [];
  if (parents().length) opts.push({ label: 'Ask my parents to pay', fn: () => {
    const best = Math.max(...parents().map(p => p.rel));
    const rich = parents().some(p => RICH_JOBS.includes(p.job));
    if (chance(best / 200 + (rich ? 0.35 : 0.05))) return enroll('parents') + ' My parents are paying my tuition.';
    log('My parents refused to pay for my education.');
    fundingChoice(tuition, enroll);
    return { text: 'Your parents refused to pay. Choose another option.', nolog: true };
  } });
  opts.push({ label: `Take student loans (${fmt(tuition)}/yr)`, fn: () => enroll('loans') });
  if (S.money >= tuition) opts.push({ label: `Pay myself (${fmt(tuition)}/yr)`, fn: () => enroll('self') });
  if (S.stats.smarts >= 85) opts.push({ label: 'Apply for a scholarship', fn: () => chance(0.6) ? enroll('scholarship') + ' I won a full scholarship!' : (fundingChoice(tuition, enroll), { text: 'Your scholarship application was denied.', nolog: true }) });
  opts.push({ label: 'Never mind', fn: () => null });
  modal({ emoji: '💸', title: 'Tuition', text: `Tuition is ${fmt(tuition)} per year. How will you pay?`, options: opts }, true);
}

function applyGrad(type) {
  const g = GRAD[type];
  if (S.stats.smarts < g.smarts && !chance(0.15)) { stat('happy', -5); return say(`I was rejected from ${g.name.toLowerCase()}.`, '📨', 'Rejected'); }
  const tuition = gradTuition(type);
  fundingChoice(tuition, fund => {
    Object.assign(S.edu, { current: 'grad', year: 0, gradType: type, fund, tuition });
    chargeTuition();
    return `I was accepted to ${g.name.toLowerCase()}!`;
  });
}

/* ================= Jobs ================= */
function jobReq(c) {
  const e = S.edu;
  const student = !!e.current;
  if (S.age < (c.minAge || 18)) return `Must be ${c.minAge || 18}+`;
  if ((S.age < 18 || student) && !c.pt) return 'Full-time only';
  if (e.level < c.edu) return `Requires ${EDU_NAMES[c.edu]}`;
  if (c.grad && !e.grads.includes(c.grad)) return `Requires ${GRAD[c.grad].degree}`;
  if (c.major && !e.majors.some(m => c.major.includes(m)) && S.stats.smarts < 85) return `Requires ${c.major.join(' or ')} degree`;
  if (c.noRecord && S.record.length) return 'No criminal records';
  if (c.minHealth && S.stats.health < c.minHealth) return 'Fails physical exam';
  return null;
}

function jobBoard() {
  if (!S.jobBoard) {
    const wage = c => c.edu === 0 ? (law('wage') === 0 ? 1.15 : law('wage') === 1 ? 0.9 : 1) : 1;
    S.jobBoard = CAREERS.map(c => ({ career: c.id, company: pick(c.co || DEFAULT_CO), salary: Math.round(c.pay[0] * wage(c) * (0.9 + Math.random() * 0.25) / 100) * 100 }));
  }
  return S.jobBoard;
}

function applyJob(listing) {
  const c = CAREER[listing.career];
  const q = pick(INTERVIEW_QS);
  const bonuses = [0.25, 0, -0.2].sort(() => Math.random() - 0.5);
  modal({ emoji: '🤝', title: `Interview at ${listing.company}`, text: `"${q.q}"`, options: q.a.map((ans, i) => ({ label: ans, fn: () => {
    let p = 0.45 + (S.stats.smarts - 50) / 200 + (S.stats.looks - 50) / 300 + bonuses[i];
    if (c.looks) p += (S.stats.looks - c.looks) / 100 + fame() / 200;
    if (S.record.length) p -= 0.15;
    if (S.fugitive) p -= 0.2;
    p += (S.edu.prestige || 0) * 0.03;
    if (chance(clamp(p, 0.05, 0.95))) {
      if (S.job) { log(`I quit my job at ${S.job.company}.`); endJob(); }
      const pt = S.age < 18 || !!S.edu.current;
      S.job = { career: c.id, level: 0, title: c.titles[0], company: listing.company, salary: pt ? Math.round(listing.salary / 2) : listing.salary, perf: 50, years: 0, levelYears: 0, pt };
      S.retired = false;
      stat('happy', 8);
      closeSheet();
      return { emoji: '🎉', title: 'Hired!', text: `I was hired as ${aOrAn(c.titles[0])} ${c.titles[0]}${pt ? ' (part-time)' : ''} at ${listing.company}!` };
    }
    stat('happy', -4);
    return { emoji: '😞', title: 'Rejected', text: `I interviewed for a job as ${aOrAn(c.titles[0])} ${c.titles[0]} at ${listing.company}, but didn't get it.` };
  } })) });
}

function promote() {
  if (!S.job) return;
  const j = S.job, c = CAREER[j.career];
  if (!useAct('promo', 1)) return say('You already asked for a promotion this year.', '⏳', '', { nolog: true });
  if (j.level >= c.titles.length - 1) return say('You are already at the top of your career!', '🏆', '', { nolog: true });
  if (j.levelYears >= 1 && chance((j.perf - 35) / 70)) {
    j.level++; j.levelYears = 0; j.title = c.titles[j.level];
    const base = Math.round(c.pay[j.level] * (0.95 + Math.random() * 0.15));
    j.salary = Math.max(Math.round(j.salary * 1.08), j.pt ? Math.round(base / 2) : base);
    stat('happy', 10);
    return say(`I was promoted to ${j.title}! My new salary is ${fmt(j.salary)}.`, '📈', 'Promoted!');
  }
  j.perf = clamp(j.perf - 4); stat('happy', -3);
  return say(`I asked for a promotion and was denied.`, '🙅', 'Denied');
}
function askRaise() {
  if (!S.job) return;
  const j = S.job;
  if (!useAct('raise', 1)) return say('You already asked for a raise this year.', '⏳', '', { nolog: true });
  if (chance(j.perf / 150)) { const r = rand(4, 12); j.salary = Math.round(j.salary * (1 + r / 100)); return say(`I asked for a raise and got a ${r}% bump to ${fmt(j.salary)}!`, '💰', 'Raise!'); }
  j.perf = clamp(j.perf - 7); return say('I asked for a raise and was turned down.', '🙅', 'Denied');
}
function workHarder() {
  if (!S.job) return;
  if (!useAct('work', 3)) return say('You\'re burnt out. Try again next year.', '😩', '', { nolog: true });
  S.job.perf = clamp(S.job.perf + rand(4, 12)); stat('happy', -rand(0, 3)); stat('health', -rand(0, 1));
  return say('I worked harder at my job.', '💪', 'Hard Work');
}
function retire() {
  const j = S.job;
  S.pension = Math.round(j.salary * 0.4 * Math.min(1, j.years / 20 + 0.3));
  log(`I retired from my job as ${aOrAn(j.title)} ${j.title}. My pension is ${fmt(S.pension)}/yr.`);
  endJob(); S.retired = true; stat('happy', 10);
  closeSheet();
  say(`You retired with a pension of ${fmt(S.pension)} per year. Enjoy!`, '🏖️', 'Retired', { nolog: true });
}

function oddJob(kind) {
  const jobs = { lawn: ['mowed lawns', 20, 120], babysit: ['babysat for the neighbors', 30, 150], lemonade: ['ran a lemonade stand', 0, 60], car: ['washed cars', 15, 90] };
  const [verb, lo, hi] = jobs[kind];
  if (!useAct('odd', 2)) return say('You\'ve done enough odd jobs this year.', '😴', '', { nolog: true });
  const amt = rand(lo, hi); S.money += amt;
  return say(`I ${verb} and earned ${fmt(amt)}.`, '🪙', 'Odd Job');
}

/* ================= Activities ================= */
function selfCare(key, max, msg, fx) {
  if (!useAct(key, max)) return say('You\'re worn out. Try something else this year.', '😮‍💨', '', { nolog: true });
  for (const k in fx) stat(k, rand(fx[k][0], fx[k][1]));
  return say(msg, '✨', '');
}
function doctor(d) {
  const D = Object.assign({}, DISEASES[d], { cost: Math.round(DISEASES[d].cost * healthCost()) });
  if (S.money < D.cost && S.age >= 18) return say(`You can't afford treatment (${fmt(D.cost)}).`, '💳', '', { nolog: true });
  if (S.age >= 18) S.money -= D.cost;
  if (chance(D.cure)) { S.diseases = S.diseases.filter(x => x !== d); stat('health', rand(3, 10)); stat('happy', 5); return say(`The doctor successfully treated my ${d.toLowerCase()}.`, '🩺', 'Cured!'); }
  return say(`I was treated for ${d.toLowerCase()}, but it didn't work.`, '🩺', 'No Luck');
}
function checkup() {
  if (!useAct('checkup', 1)) return say('You already had a check-up this year.', '🩺', '', { nolog: true });
  const cost = S.age >= 18 ? Math.round(150 * healthCost()) : 0; S.money -= cost;
  stat('health', rand(1, 5));
  return say(S.diseases.length ? `I had a check-up. The doctor reminded me about my ${S.diseases.join(', ').toLowerCase()}.` : 'I had a check-up and the doctor said I\'m in good shape.', '🩺', 'Check-up');
}
function surgery() {
  const cost = 8000;
  if (S.money < cost) return say(`You need ${fmt(cost)} for plastic surgery.`, '💳', '', { nolog: true });
  S.money -= cost;
  if (chance(0.12)) { stat('looks', -rand(8, 20)); stat('happy', -12); return say('My plastic surgery was botched!', '😱', 'Botched'); }
  stat('looks', rand(8, 20)); stat('happy', 6);
  return say('I got plastic surgery and I look fantastic.', '💅', 'New Look');
}
function vacation() {
  const cost = rand(15, 60) * 100;
  if (S.money < cost) return say(`You can't afford a vacation right now (${fmt(cost)}).`, '💳', '', { nolog: true });
  if (!useAct('vacation', 1)) return say('You already took a vacation this year.', '🧳', '', { nolog: true });
  S.money -= cost; stat('happy', rand(10, 20)); stat('health', rand(0, 3));
  return say(`I took a vacation to ${pick(['Paris', 'Bali', 'Tokyo', 'Cancún', 'Iceland', 'Rome', 'Cape Town', 'Hawaii', 'New Zealand'])} for ${fmt(cost)}.`, '✈️', 'Vacation');
}
function lottery() {
  if (S.money < 20) return say('You need $20 for a ticket.', '💳', '', { nolog: true });
  S.money -= 20;
  const r = Math.random();
  if (r < 0.0002) { const w = rand(1, 80) * 1000000; S.money += w; S.flags.lotto = true; stat('happy', 40); return say(`I WON THE LOTTERY JACKPOT: ${fmt(w)}!!!`, '🤑', 'JACKPOT!'); }
  if (r < 0.006) { const w = rand(1, 20) * 500; S.money += w; stat('happy', 8); return say(`I won ${fmt(w)} on a lottery ticket!`, '🎟️', 'Winner'); }
  if (r < 0.06) { S.money += 50; return say('I won $50 on a lottery ticket.', '🎟️', 'Small Win'); }
  return say('I bought a lottery ticket and didn\'t win.', '🎟️', 'No Luck', { nolog: true });
}
function casino() {
  const bets = [100, 1000, 10000, 100000].filter(b => S.money >= b);
  if (!bets.length) return say('You need at least $100 to gamble.', '💳', '', { nolog: true });
  modal({ emoji: '🎰', title: 'Casino', text: 'Pick a game and a bet.', options: bets.flatMap(b => [
    { label: `Blackjack — ${fmt(b)}`, fn: () => gamble(b, 0.47, 2, 'blackjack') },
    { label: `Slots — ${fmt(b)}`, fn: () => gamble(b, 0.08, 10, 'the slots') }
  ]).concat([{ label: 'Leave' }]) });
}
function gamble(bet, p, mult, game) {
  S.money -= bet;
  if (chance(p)) { S.money += bet * mult; stat('happy', 6); return { emoji: '🎉', title: 'Winner!', text: `I won ${fmt(bet * mult)} playing ${game} at the casino.` }; }
  stat('happy', -4); return { emoji: '💸', title: 'Lost', text: `I lost ${fmt(bet)} playing ${game} at the casino.` };
}
function adoptPet(species) {
  const def = PETS.find(p => p.species === species);
  if (S.money < def.cost) return say(`You need ${fmt(def.cost)} to adopt a ${species.toLowerCase()}.`, '💳', '', { nolog: true });
  S.money -= def.cost;
  const p = addPet(species); stat('happy', 8);
  return say(`I adopted a ${species.toLowerCase()} and named it ${p.first}.`, def.icon, 'New Pet');
}
function drivingTest() {
  if (!useAct('drive', 2)) return say('The DMV is closed for you this year. Try again next year.', '🚦', '', { nolog: true });
  if (chance(0.55 + S.stats.smarts / 300)) { S.license = true; stat('happy', 6); return say('I passed my driving test and got my license!', '🚗', 'Licensed!'); }
  stat('happy', -4); return say(`I failed my driving test. I ${pick(['ran a stop sign', 'hit a cone', 'forgot to signal', 'parked on the curb'])}.`, '🚦', 'Failed');
}
function emigrate(country) {
  const c = countryOf(country);
  S.country = c.name; S.city = pick(c.cities);
  if (S.job) { log(`I quit my job at ${S.job.company}.`); endJob(); }
  S.jobBoard = null; S.market = null;
  if (S.pol) { if (S.pol.office) log(`I gave up my position as ${S.pol.office.title}.`); Object.assign(S.pol, { office: null, cand: null, party: null, leader: false, camp: 0 }); S.pol.rep = Math.round(S.pol.rep / 3); }
  polInit();
  stat('happy', 5);
  closeSheet();
  return say(`I emigrated to ${S.city}, ${c.name}.`, c.flag, 'New Home');
}
function findDate(gender) {
  if (!useAct('date', 4)) return say('Nobody is swiping right anymore. Try again next year.', '📱', '', { nolog: true });
  const age = S.age < 18 ? clamp(S.age + rand(-1, 1), 16, 17) : Math.max(18, S.age + rand(-6, 6));
  const p = makePerson({ type: 'partner', gender, age, rel: rand(45, 75) });
  modal({ emoji: '💘', title: 'Match!', text: `You matched with ${nm(p)}, age ${p.age}${p.job ? `, ${aOrAn(p.job)} ${p.job.toLowerCase()}` : ''}.\nLooks: ${p.looks}%  •  Smarts: ${p.smarts}%`, options: [
    { label: 'Ask them out', fn: () => {
      if (chance(clamp(0.4 + (S.stats.looks - p.looks) / 150 + (S.stats.happy - 50) / 300 + fame() / 300, 0.08, 0.95))) { S.rels.push(p); stat('happy', 8); return { emoji: '❤️', title: 'It\'s a Date!', text: `I started dating ${nm(p)}.` }; }
      stat('happy', -4); return { emoji: '💔', title: 'Rejected', text: `${p.first} turned me down.` };
    } },
    { label: 'Keep looking', fn: () => { findDate(gender); return null; } },
    { label: 'Done', fn: () => null }
  ] }, true);
}

/* ================= Relationships ================= */
function interact(p, kind) {
  if (!p.alive) return;
  const lbl = relLabel(p).toLowerCase();
  const tired = () => say(`${p.first} needs some space right now.`, '🙄', '', { nolog: true });
  if (!['propose', 'wedding', 'breakup', 'divorce', 'unfriend', 'rehome'].includes(kind)) { p.acts = (p.acts || 0) + 1; if (p.acts > 4) return tired(); }
  switch (kind) {
    case 'time': relAdj(p, rand(3, 10)); stat('happy', rand(1, 4)); return say(`I spent quality time with my ${lbl} ${p.first}.`, '🫶', '');
    case 'talk': {
      const topic = pick(['the weather', 'sports', 'politics', 'movies', 'their job', 'the meaning of life', 'old memories', 'food']);
      if (chance(0.75)) { relAdj(p, rand(2, 6)); return say(`I had a nice conversation with my ${lbl} ${p.first} about ${topic}.`, '💬', ''); }
      relAdj(p, -rand(2, 6)); return say(`I tried talking to my ${lbl} ${p.first} about ${topic}, but it turned into an argument.`, '💬', '');
    }
    case 'compliment': relAdj(p, rand(2, 7)); return say(`I told my ${lbl} ${p.first} they ${pick(['look great', 'are really smart', 'have a great sense of humor', 'are a wonderful person'])}.`, '😊', '');
    case 'gift': {
      const cost = S.age < 18 ? 10 : rand(5, 30) * 10;
      if (S.money < cost) return say(`You can't afford a gift (${fmt(cost)}).`, '💳', '', { nolog: true });
      S.money -= cost; relAdj(p, rand(5, 12));
      const g = pick(['scarf', 'book', 'box of chocolates', 'watch', 'bouquet of flowers', 'video game', 'candle', 'umbrella']);
      return say(`I gave my ${lbl} ${p.first} ${aOrAn(g)} ${g} worth ${fmt(cost)}.`, '🎁', '');
    }
    case 'insult': karma(-2); relAdj(p, -rand(8, 18)); return say(`I called my ${lbl} ${p.first} ${pick(['a clown', 'a loser', 'boring', 'ugly', 'a disappointment'])}.`, '🤬', '');
    case 'money': {
      if (chance(p.rel / 140) && useAct('askmoney' + p.id, 1)) {
        const amt = S.age < 18 ? rand(1, 10) * 5 : Math.round(rand(1, 20) * 50 * (RICH_JOBS.includes(p.job) ? 5 : 1));
        S.money += amt; relAdj(p, -2);
        return say(`I asked my ${lbl} ${p.first} for money and got ${fmt(amt)}.`, '💵', '');
      }
      relAdj(p, -4); return say(`I asked my ${lbl} ${p.first} for money and they said no.`, '🙅', '');
    }
    case 'givemoney': {
      const amt = Math.min(S.money, 1000);
      if (amt <= 0) return say('You have no money to give.', '💳', '', { nolog: true });
      S.money -= amt; relAdj(p, rand(6, 14)); karma(1);
      return say(`I gave my ${lbl} ${p.first} ${fmt(amt)}.`, '💵', '');
    }
    case 'date': {
      const cost = S.age >= 18 ? rand(5, 25) * 10 : 0;
      S.money -= cost; relAdj(p, rand(4, 12)); stat('happy', rand(3, 6));
      return say(`I took ${p.first} on a date to ${pick(['the movies', 'a fancy restaurant', 'the beach', 'a concert', 'a picnic', 'an escape room'])}.`, '🌹', '');
    }
    case 'propose': {
      if (S.age < 18) return say('You\'re too young to get engaged.', '💍', '', { nolog: true });
      const cost = rand(5, 50) * 100;
      if (S.money < cost) return say(`You need ${fmt(cost)} for a ring.`, '💳', '', { nolog: true });
      S.money -= cost;
      if (chance(clamp((p.rel - 30) / 60, 0.05, 0.95))) { p.type = 'fiance'; stat('happy', 15); return say(`I proposed to ${p.first} with a ${fmt(cost)} ring and they said YES!`, '💍', 'Engaged!'); }
      relAdj(p, -15); stat('happy', -15); return say(`I proposed to ${p.first} and they said no.`, '💔', 'Rejected');
    }
    case 'wedding': {
      const opts = [{ label: 'Courthouse ($200)', cost: 200, h: 5 }, { label: 'Small wedding ($10,000)', cost: 10000, h: 12 }, { label: 'Lavish wedding ($60,000)', cost: 60000, h: 20 }].filter(o => S.money >= o.cost);
      if (!opts.length) return say('You can\'t afford a wedding yet.', '💳', '', { nolog: true });
      modal({ emoji: '💒', title: 'Plan the Wedding', text: `How do you want to marry ${p.first}?`, options: opts.map(o => ({ label: o.label, fn: () => {
        S.money -= o.cost; p.type = 'spouse'; p.last = p.last; stat('happy', o.h); relAdj(p, 10);
        return { emoji: '💒', title: 'Just Married!', text: `I married ${nm(p)} in a ${o.label.split(' (')[0].toLowerCase()} ceremony.` };
      } })).concat([{ label: 'Not yet' }]) });
      return;
    }
    case 'baby': {
      if (S.age < 18) return say('You\'re too young for that.', '🍼', '', { nolog: true });
      if (S.pregnant) return say('A baby is already on the way!', '🍼', '', { nolog: true });
      if (S.gender === p.gender) return say('You two can\'t conceive together, but you can adopt!', '🍼', '', { nolog: true });
      const mom = S.gender === 'female' ? S.age : p.age;
      if (mom > 50) return say('Unfortunately, it\'s too late to conceive naturally. Consider adoption.', '🍼', '', { nolog: true });
      if (!useAct('baby', 2)) return say('Give it some time.', '🍼', '', { nolog: true });
      relAdj(p, rand(2, 6));
      if (chance(mom < 35 ? 0.5 : 0.25)) { S.pregnant = true; S.pregnantWith = p.id; return say(S.gender === 'female' ? 'I\'m pregnant!' : `${p.first} is pregnant!`, '🤰', 'Baby on the Way'); }
      return say(`${p.first} and I tried for a baby, but no luck this time.`, '🍼', '');
    }
    case 'adopt': {
      const cost = 25000;
      if (S.age < 21) return say('You must be 21+ to adopt.', '🍼', '', { nolog: true });
      if (S.money < cost) return say(`Adoption costs ${fmt(cost)}.`, '💳', '', { nolog: true });
      S.money -= cost;
      const c = makePerson({ type: 'child', age: rand(0, 8), last: S.last, rel: rand(65, 90) });
      S.rels.push(c); stat('happy', 12);
      return say(`I adopted a ${c.age}-year-old ${c.gender === 'male' ? 'boy' : 'girl'} named ${c.first}!`, '🧸', 'Adopted!');
    }
    case 'breakup': return say(breakUp(p, false), '💔', 'Break Up', { nolog: true });
    case 'divorce': {
      const half = S.money > 0 ? Math.round(S.money / 2) : 0;
      S.money -= half; p.type = 'ex'; stat('happy', -15);
      return say(`I divorced ${nm(p)}.${half ? ` They got ${fmt(half)} in the settlement.` : ''}`, '📜', 'Divorced');
    }
    case 'hangout': relAdj(p, rand(4, 10)); stat('happy', rand(2, 5)); return say(`I hung out with my friend ${p.first} at ${pick(['the mall', 'the park', 'a coffee shop', 'the arcade', 'their place', 'a bar'])}.`, '🎳', '');
    case 'unfriend': S.rels = S.rels.filter(r => r !== p); return say(`I ended my friendship with ${nm(p)}.`, '✂️', '');
    case 'play': relAdj(p, rand(5, 12)); stat('happy', rand(2, 5)); return say(`I played with my ${lbl.toLowerCase()} ${p.first}.`, p.icon, '');
    case 'walk': relAdj(p, rand(4, 9)); stat('health', rand(1, 3)); return say(`I took my ${lbl.toLowerCase()} ${p.first} for a walk.`, p.icon, '');
    case 'rehome': S.rels = S.rels.filter(r => r !== p); karma(-2); stat('happy', -5); return say(`I gave away my ${lbl.toLowerCase()} ${p.first}.`, p.icon, '');
  }
}
function breakUp(p, theyLeft) {
  p.type = 'ex'; stat('happy', -10);
  const t = theyLeft ? `${p.first} found out I was flirting with a coworker and broke up with me.` : `I broke up with ${nm(p)}.`;
  log(t);
  return t;
}

/* ================= Assets ================= */
function market() {
  if (!S.market || S.market.age !== S.age) {
    S.market = {
      age: S.age,
      houses: Array.from({ length: 6 }, () => { const t = pick(HOUSE_TYPES); return { kind: 'house', icon: t.icon, name: t.name, beds: rand(1, 6), price: Math.round(rand(t.min, t.max) * (law('housing') === 0 ? 0.9 : law('housing') === 1 ? 0.95 : 1) / 1000) * 1000, built: 2026 - rand(0, 90) }; }),
      cars: Array.from({ length: 6 }, () => { const t = pick(CAR_TYPES); return { kind: 'car', icon: t.icon, name: `${pick(CAR_BRANDS)} ${t.name}`, price: Math.round(rand(t.min, t.max) / 100) * 100 }; })
    };
  }
  return S.market;
}
function buyAsset(l) {
  const opts = [];
  if (S.money >= l.price) opts.push({ label: `Pay cash (${fmt(l.price)})`, fn: () => finalizeBuy(l, 0) });
  const down = Math.round(l.price * 0.2);
  if (l.kind === 'house' && S.money >= down && (S.job || S.money > l.price * 0.5)) opts.push({ label: `Mortgage: ${fmt(down)} down`, fn: () => finalizeBuy(l, l.price - down) });
  if (!opts.length) return say(`You can't afford this ${l.kind === 'house' ? 'property' : 'vehicle'}.`, '💳', '', { nolog: true });
  opts.push({ label: 'Cancel' });
  modal({ emoji: l.icon, title: l.name, text: `Price: ${fmt(l.price)}. How would you like to pay?`, options: opts });
}
function finalizeBuy(l, loan) {
  S.money -= l.price - loan; S.loans += loan;
  S.assets.push({ id: S.nextId++, kind: l.kind, icon: l.icon, name: l.name, value: l.price, paid: l.price, year: S.age });
  const m = S.market; m.houses = m.houses.filter(x => x !== l); m.cars = m.cars.filter(x => x !== l);
  stat('happy', 8);
  return { emoji: l.icon, title: 'Purchased!', text: `I bought a ${l.name.toLowerCase()} for ${fmt(l.price)}${loan ? ` with a ${fmt(loan)} mortgage` : ''}.` };
}
function sellAsset(a) {
  S.money += a.value; S.assets = S.assets.filter(x => x !== a);
  return say(`I sold my ${a.name.toLowerCase()} for ${fmt(a.value)}.`, a.icon, 'Sold');
}
function payDebt() {
  const amt = Math.min(Math.max(S.money, 0), S.loans);
  if (amt <= 0) return say('You have no cash to pay down debt.', '💳', '', { nolog: true });
  S.money -= amt; S.loans -= amt;
  return say(`I paid off ${fmt(amt)} of debt.`, '🏦', 'Debt Payment');
}

/* ================= Death & generations ================= */
function die(cause) {
  if (!S.alive) return;
  S.alive = false; S.cause = cause;
  log(`I died from ${cause} at age ${S.age}.`);
  closeSheet();
}
function ribbon() {
  const nw = netWorth();
  if (S.age >= 100) return ['🕰️', 'Ancient'];
  if (S.age < 18) return ['🥀', 'Short-Lived'];
  if (nw >= 10000000) return ['💰', 'Rich'];
  if (S.pol && S.pol.history.some(h => h.startsWith(POL[S.country].head) || h.startsWith('General Secretary'))) return ['🏛️', 'Head of State'];
  if (S.cultLegacy && S.cultLegacy.how === 'siege') return ['🕯️', 'Doomed Prophet'];
  if ((S.cult && S.cult.peak >= 500) || (S.cultLegacy && S.cultLegacy.peak >= 500)) return ['🔮', 'Cult Leader'];
  if (S.pol && S.pol.history.length >= 2) return ['🗳️', 'Politician'];
  if (S.social && totalFollowers() >= 1000000) return ['🤳', 'Influencer'];
  if (S.fugitive) return ['🕵️', 'Outlaw'];
  if (S.flags.escaped) return ['🏃', 'Escape Artist'];
  if (S.record.length >= 3) return ['🔫', 'Criminal'];
  if (S.flags.lotto) return ['🍀', 'Lucky'];
  if (S.edu.level >= 3 && S.stats.smarts >= 80) return ['🎓', 'Scholar'];
  if (S.rels.filter(r => r.type === 'child').length >= 4) return ['👨‍👩‍👧‍👦', 'Family-Oriented'];
  if (S.karma >= 80) return ['😇', 'Saint'];
  if (S.karma <= 20) return ['😈', 'Wicked'];
  if (S.stats.happy >= 85) return ['😁', 'Cheerful'];
  if (S.job && CAREER[S.job.career].titles.length - 1 === S.job.level) return ['🏆', 'Top of the Ladder'];
  if (S.stats.looks >= 85) return ['😍', 'Gorgeous'];
  return ['🎗️', 'Ordinary'];
}
function heirs() { return S.rels.filter(r => r.alive && r.type === 'child'); }
function continueAs(childId) {
  const old = S, ch = old.rels.find(r => r.id === childId);
  const oldRibbon = ribbon();
  const hs = heirs();
  const estate = Math.max(0, netWorth());
  const share = Math.round(estate * 0.85 / hs.length);
  const other = old.rels.find(r => r.alive && r.type === 'spouse') || old.rels.find(r => r.alive && (r.type === 'partner' || r.type === 'fiance'));
  S = baseLife({ first: ch.first, last: ch.last, gender: ch.gender, age: ch.age, country: old.country, city: old.city, app: ch.app });
  S.nextId = old.nextId; S.generation = old.generation + 1;
  if (old.nation && old.nation.country === S.country) { S.nation = old.nation; if (S.nation.head && S.nation.head.player) S.nation.head = { name: npcName(), party: S.nation.head.party, since: S.age, player: false }; S.nation.parties.forEach(pt => { if (pt.own) { pt.own = false; pt.leader = npcName(); } }); }
  polInit();
  S.lineage = old.lineage.concat([{ name: `${old.first} ${old.last}`, age: old.age, cause: old.cause, ribbon: oldRibbon }]);
  S.stats.smarts = ch.smarts; S.stats.looks = ch.looks;
  S.money = share;
  S.rels.push({ id: S.nextId++, type: old.gender === 'male' ? 'father' : 'mother', first: old.first, last: old.last, gender: old.gender, age: old.age, alive: false, rel: ch.rel, acts: 0, app: old.app, trait: 'Late' });
  if (other) S.rels.push(Object.assign({}, other, { type: other.gender === 'male' ? 'father' : 'mother', rel: rand(50, 90), wealth: rand(5, 80) * 1000 }));
  old.rels.filter(r => r.type === 'child' && r.id !== ch.id).forEach(r => S.rels.push(Object.assign({}, r, { type: 'sibling', rel: rand(40, 85) })));
  if (ch.age >= schoolOf().stages[0][0] && ch.age < 18) S.edu.current = 'school';
  if (ch.age >= 18) { S.edu.level = 1; S.edu.degrees.push(schoolOf().diploma); }
  startYear();
  log(`I am ${S.first} ${S.last}, ${aOrAn(relLabel(ch).toLowerCase())} ${relLabel(ch).toLowerCase()} of the late ${old.first} ${old.last} (generation ${S.generation}).`);
  if (share) log(`I inherited ${fmt(share)} from my ${old.gender === 'male' ? 'father' : 'mother'}'s estate.`);
  hideScreen(); save(); render();
}

/* ================= Modal system ================= */
const Q = [];
let modalOpen = false, handling = false;
function modal(m, front) { front ? Q.unshift(m) : Q.push(m); if (!modalOpen && !handling) showModal(); }
function say(text, emoji = '💬', title = '', opts = {}) {
  if (!opts.nolog) log(text);
  modal({ emoji, title, text, options: [{ label: 'OK' }] }, true);
}
function showResult(r, parent) {
  const o = typeof r === 'string' ? { text: r } : r;
  if (!o.nolog) log(o.text);
  Q.unshift({ emoji: o.emoji || parent.emoji, title: o.title || parent.title, text: o.text, options: [{ label: 'OK' }] });
}
function showModal() {
  const wrap = $('#modalWrap'), box = $('#modal');
  if (!Q.length) {
    wrap.classList.add('hidden'); modalOpen = false;
    if (S && !S.alive) showDeath();
    return;
  }
  const m = Q[0];
  modalOpen = true;
  wrap.classList.remove('hidden');
  box.innerHTML = `<div class="m-emoji">${m.emoji || '💬'}</div>${m.title ? `<div class="m-title">${esc(m.title)}</div>` : ''}<div class="m-text">${esc(m.text || '').replace(/\n/g, '<br>')}</div>${m.input ? `<input id="mInput" class="m-input" maxlength="${m.input.max || 30}" placeholder="${esc(m.input.placeholder || '')}" aria-label="${esc(m.title || 'Input')}">` : ''}<div class="m-opts"></div>`;
  const wrapOpts = box.querySelector('.m-opts');
  m.options.forEach(o => {
    const b = document.createElement('button');
    b.className = 'm-btn';
    b.textContent = o.label;
    b.onclick = () => {
      const val = m.input ? $('#mInput').value : undefined;
      Q.shift(); handling = true;
      try { const r = o.fn ? o.fn(val) : null; if (r) showResult(r, m); }
      catch (err) { console.error(err); }
      finally { handling = false; }
      showModal(); render(); save(); drawSheet();
    };
    wrapOpts.appendChild(b);
  });
  box.classList.remove('pop'); void box.offsetWidth; box.classList.add('pop');
  if (m.input) setTimeout(() => { const i = $('#mInput'); if (i) i.focus(); }, 50);
}

/* ================= Sheets (menus) ================= */
const stack = [];
function openSheet(title, build) { stack.push({ title, build }); drawSheet(); }
function closeSheet() { stack.length = 0; drawSheet(); }
function drawSheet() {
  const el = $('#sheet');
  if (!stack.length || !S) { el.classList.add('hidden'); return; }
  const top = stack[stack.length - 1];
  el.classList.remove('hidden');
  $('#sheetTitle').textContent = top.title;
  $('#sheetBack').style.visibility = stack.length > 1 ? 'visible' : 'hidden';
  const body = $('#sheetBody');
  const scroll = body.dataset.title === top.title ? body.scrollTop : 0;
  body.innerHTML = '';
  body.dataset.title = top.title;
  const items = top.build();
  if (stack[stack.length - 1] !== top) return drawSheet();
  for (const it of items) if (it) body.appendChild(itemEl(it));
  body.scrollTop = scroll;
}
function barHtml(v, cls = '') { return `<div class="bar ${cls}"><i style="width:${v}%;background:${barColor(v)}"></i></div>`; }
function barColor(v) { return v < 25 ? '#e5484d' : v < 50 ? '#f5a524' : v < 75 ? '#9ccc3c' : '#22b45e'; }
function itemEl(it) {
  const d = document.createElement('div');
  if (it.h) { d.className = 'sec'; d.textContent = it.h; return d; }
  if (it.html) { d.className = 'card'; d.innerHTML = it.html; return d; }
  d.className = 'item' + (it.disabled ? ' disabled' : '') + (it.cls ? ' ' + it.cls : '');
  d.innerHTML = `<div class="ic">${it.icon || ''}</div><div class="tx"><div class="t">${esc(it.title)}</div>${it.sub ? `<div class="s">${esc(it.sub)}</div>` : ''}${it.bar != null ? barHtml(it.bar, 'mini') : ''}</div>${it.right ? `<div class="rt">${esc(it.right)}</div>` : ''}${it.fn && !it.disabled ? '<div class="chev">›</div>' : ''}`;
  if (it.fn && !it.disabled) d.onclick = () => { it.fn(); render(); save(); drawSheet(); };
  return d;
}
function confirmThen(text, fn) {
  modal({ emoji: '❓', title: 'Are you sure?', text, options: [{ label: 'Yes', fn }, { label: 'Cancel' }] });
}

/* ---------- Occupation ---------- */
function schoolName() {
  const e = S.edu;
  if (e.current === 'school') return stageName();
  if (e.current === 'uni') return `${e.uni || 'University'}: ${e.major} (Year ${e.year + 1})`;
  if (e.current === 'grad') return `${GRAD[e.gradType].name} (Year ${e.year + 1})`;
  return null;
}
function occupationSheet() {
  const items = [];
  if (S.jail > 0) return [{ html: `<div class="big">⛓️</div><p>You are serving time. <b>${S.jail}</b> year${S.jail > 1 ? 's' : ''} remaining.</p><p class="muted">Check Activities for things to do in prison.</p>` }];
  const e = S.edu;
  items.push({ h: 'Education' });
  if (S.age < schoolOf().stages[0][0] && !e.current) items.push({ icon: '🧸', title: 'Too young for school', sub: `${schoolOf().stages[0][1]} starts at age ${schoolOf().stages[0][0]} in ${S.country}` });
  if (e.current) {
    items.push({ icon: '🏫', title: schoolName(), sub: e.current === 'school' ? `${S.country} • ${schoolOf().diploma} at 18` : `Highest level: ${EDU_NAMES[e.level]}` });
    items.push({ icon: '📖', title: 'Study harder', sub: 'Improve your smarts', fn: () => selfCare('study', 3, 'I studied harder at school.', { smarts: [2, 5], happy: [-2, 0] }) });
    if (e.current !== 'school' || S.age >= 16) items.push({ icon: '🚪', title: 'Drop out', sub: 'Leave school', fn: () => confirmThen('Drop out of school?', () => { const n = e.current === 'school' ? 'high school' : e.current === 'uni' ? 'university' : GRAD[e.gradType].name.toLowerCase(); e.current = null; e.dropped = true; stat('happy', -5); leaveStudent(); return `I dropped out of ${n}.`; }) });
  } else if (S.age >= 18) {
    items.push({ icon: '📜', title: EDU_NAMES[e.level], sub: e.degrees.join(' • ') || 'No diplomas' });
    if (e.level === 0) items.push({ icon: '📝', title: finalExam() ? `Retake the ${finalExam().name}` : 'Get an equivalency diploma', sub: `Earn your ${schoolOf().diploma} ($300)`, fn: retakeFinal });
    if (e.level >= 1) items.push({ icon: '🏛️', title: e.level === 1 ? 'Apply to University' : 'Another Bachelor\'s Degree', sub: `${S.country} universities • 4 years`, fn: () => universityFlow() });
    if (e.level >= 2) for (const k in GRAD) if (!e.grads.includes(k)) items.push({ icon: k === 'med' ? '🩺' : k === 'law' ? '⚖️' : '📊', title: GRAD[k].name, sub: `${fmt(gradTuition(k))}/yr • ${GRAD[k].years} years`, fn: () => applyGrad(k) });
  }
  if (e.exams.length) {
    items.push({ h: 'Exam Results' });
    e.exams.forEach(x => items.push({ icon: x.score >= 75 ? '🌟' : x.score >= 40 ? '📄' : '❌', title: x.name, sub: `Age ${x.age}: ${gradeFor((schoolOf().exams.find(q => q.name === x.name) || {}).scale, x.score)}` }));
  }
  items.push({ h: 'Career' });
  if (S.job) {
    const j = S.job;
    items.push({ icon: '💼', title: `${j.title}${j.pt ? ' (Part-time)' : ''}`, sub: `${j.company} • ${fmt(j.salary)}/yr • ${j.years} yr${j.years === 1 ? '' : 's'}`, bar: j.perf, fn: () => openSheet(j.company, jobSheet) });
  } else if (S.retired) items.push({ icon: '🏖️', title: 'Retired', sub: `Pension: ${fmt(S.pension)}/yr` });
  if (S.age >= 14) items.push({ icon: '📋', title: 'Job Listings', sub: 'Find a new job', fn: () => openSheet('Job Listings', jobsSheet) });
  if (S.age >= 8 && S.age < 18) {
    items.push({ h: 'Odd Jobs' });
    items.push({ icon: '🌱', title: 'Mow lawns', fn: () => oddJob('lawn') });
    if (S.age >= 12) items.push({ icon: '🍼', title: 'Babysit', fn: () => oddJob('babysit') });
    items.push({ icon: '🍋', title: 'Lemonade stand', fn: () => oddJob('lemonade') });
    items.push({ icon: '🧽', title: 'Wash cars', fn: () => oddJob('car') });
  }
  if (S.jobs.length) {
    items.push({ h: 'Job History' });
    S.jobs.slice(-6).reverse().forEach(h => items.push({ icon: '🗂️', title: h.title, sub: `${h.company} • ${h.years} yr${h.years === 1 ? '' : 's'}` }));
  }
  return items;
}
function jobSheet() {
  const j = S.job;
  if (!j) { stack.pop(); return []; }
  const c = CAREER[j.career];
  return [
    { html: `<div class="big">💼</div><div class="ctitle">${esc(j.title)}</div><div class="muted">${esc(j.company)} • ${esc(c.name)}</div><div class="kv"><span>Salary</span><b>${fmt(j.salary)}/yr</b></div><div class="kv"><span>Years</span><b>${j.years}</b></div><div class="kv"><span>Performance</span><b>${j.perf}%</b></div>${barHtml(j.perf)}<div class="kv"><span>Next title</span><b>${esc(c.titles[j.level + 1] || '—')}</b></div>` },
    { icon: '💪', title: 'Work harder', sub: 'Boost your performance', fn: workHarder },
    { icon: '📈', title: 'Ask for a promotion', fn: promote },
    { icon: '💰', title: 'Ask for a raise', fn: askRaise },
    { icon: '☕', title: 'Chat with coworkers', fn: () => selfCare('chat', 2, 'I chatted with my coworkers by the coffee machine.', { happy: [1, 4] }) },
    S.age >= 60 && !j.pt ? { icon: '🏖️', title: 'Retire', sub: 'Collect a pension', fn: () => confirmThen('Retire from your job?', () => { retire(); return null; }) } : null,
    { icon: '🚪', title: 'Quit job', cls: 'danger', fn: () => confirmThen(`Quit your job at ${j.company}?`, () => { const t = `I quit my job as ${aOrAn(j.title)} ${j.title} at ${j.company}.`; endJob(); stack.pop(); return t; }) }
  ];
}
function jobsSheet() {
  const items = [{ html: '<p class="muted">Tap a listing to apply. Requirements shown in red aren\'t met yet.</p>' }];
  const student = S.age < 18 || !!S.edu.current;
  const list = jobBoard().map(l => ({ l, c: CAREER[l.career], req: jobReq(CAREER[l.career]) })).sort((a, b) => (!!a.req - !!b.req) || (a.l.salary - b.l.salary));
  for (const { l, c, req } of list) {
    if (student && !c.pt && S.age < 18) continue;
    items.push({ icon: req ? '🔒' : '📄', title: `${c.titles[0]}${student && c.pt ? ' (PT)' : ''}`, sub: req ? `${l.company} • ${req}` : `${l.company} • ${c.name}`, right: fmt(student && c.pt ? l.salary / 2 : l.salary), cls: req ? 'locked' : '', fn: req ? null : () => applyJob(l) });
  }
  return items;
}

/* ---------- Activities ---------- */
function activitiesSheet() {
  const a = S.age, items = [];
  if (S.jail > 0) return prisonSheet();
  items.push({ h: 'Public Life' });
  if (S.pol && S.pol.enabled) items.push({ icon: '🏛️', title: 'Politics', sub: S.pol.office ? S.pol.office.title : `${POL[S.country].head} · ${POL[S.country].legis}`, fn: () => openSheet('Politics', politicsSheet) });
  items.push({ icon: '📱', title: 'Social Media', sub: S.age < 13 ? 'Opens at 13' : `Fame ${fame()}% · ${compact(S.social ? totalFollowers() : 0)} followers`, fn: () => openSheet('Social Media', socialSheet) });
  if (a >= 18) items.push({ icon: '🔮', title: 'Cult (DLC)', sub: S.cult ? `${S.cult.name} · ${compact(S.cult.followers)} followers` : 'Found your own commune', fn: () => openSheet('Cult', cultSheet) });
  if (a < 3) return items.concat([{ html: '<div class="big">🍼</div><p>You\'re just a baby! Age up to unlock more activities.</p>' }]);
  if (S.fugitive) items.push({ html: '<div class="big">🕵️</div><p>You are a <b>fugitive</b>. The police are looking for you, and every year there\'s a chance they find you.</p>' }, { icon: '🙋', title: 'Turn yourself in', sub: 'A shorter sentence than getting caught', fn: () => confirmThen('Turn yourself in to the police?', () => { turnSelfIn(); return null; }) });
  items.push({ h: 'Mind & Body' });
  items.push({ icon: '🚶', title: 'Go for a walk', fn: () => selfCare('walk', 2, `I went for a walk around ${S.city}.`, { health: [0, 3], happy: [1, 3] }) });
  if (a >= 6) items.push({ icon: '📚', title: 'Library', sub: 'Read some books', fn: () => selfCare('library', 2, 'I went to the library and read some books.', { smarts: [1, 5] }) });
  if (a >= 8) items.push({ icon: '🧘', title: 'Meditate', sub: 'Find inner peace', fn: () => selfCare('meditate', 2, 'I meditated.', { happy: [2, 7], health: [0, 2] }) });
  if (a >= 12) items.push({ icon: '🏋️', title: 'Gym', sub: 'Get in shape', fn: () => selfCare('gym', 2, 'I worked out at the gym.', { health: [2, 6], looks: [0, 3], happy: [0, 2] }) });
  items.push({ h: 'Health' });
  items.push({ icon: '🩺', title: 'Doctor', sub: S.diseases.length ? `${S.diseases.length} condition${S.diseases.length > 1 ? 's' : ''} to treat` : 'Get a check-up', fn: () => openSheet('Doctor', doctorSheet) });
  if (a >= 10) items.push({ icon: '💇', title: 'Salon', sub: 'Change your hairstyle or color', fn: () => openSheet('Salon', salonSheet) });
  if (a >= 18) items.push({ icon: '💉', title: 'Plastic Surgery', sub: '$8,000 • Risky', fn: () => confirmThen('Get plastic surgery for $8,000?', () => { surgery(); return null; }) });
  if (S.flags.smoker && a >= 13) items.push({ icon: '🚭', title: 'Quit smoking', fn: () => { if (chance(0.4)) { S.flags.smoker = false; return say('I quit smoking!', '🚭', 'Smoke-Free'); } return say('I tried to quit smoking but relapsed.', '🚬', ''); } });
  if (a >= 16) {
    items.push({ h: 'Love' });
    const p = getPartner();
    if (p) items.push({ icon: '💞', title: 'Dating', sub: `You're with ${p.first}`, disabled: true });
    else {
      items.push({ icon: '👨', title: 'Date a man', fn: () => findDate('male') });
      items.push({ icon: '👩', title: 'Date a woman', fn: () => findDate('female') });
    }
  }
  items.push({ h: 'Leisure' });
  if (a >= 18) {
    items.push({ icon: '✈️', title: 'Vacation', fn: vacation });
    items.push({ icon: '🎰', title: 'Casino', fn: casino });
    items.push({ icon: '🎟️', title: 'Lottery', sub: '$20 per ticket', fn: lottery });
  }
  if (a >= 10) items.push({ icon: '🐾', title: 'Pet Store', sub: 'Adopt a pet', fn: () => openSheet('Pet Store', () => PETS.map(p => ({ icon: p.icon, title: p.species, right: fmt(p.cost), fn: () => adoptPet(p.species) }))) });
  if (a >= 16 && !S.license) items.push({ icon: '🚦', title: 'Driving Test', fn: drivingTest });
  if (a >= 18) items.push({ icon: '🌍', title: 'Emigrate', sub: `Currently in ${S.country}`, fn: () => openSheet('Emigrate', () => COUNTRIES.filter(c => c.name !== S.country).map(c => ({ icon: c.flag, title: c.name, fn: () => confirmThen(`Move to ${c.name}?`, () => { emigrate(c.name); return null; }) }))) });
  if (a >= 12) {
    items.push({ h: 'Crime' });
    for (const k in CRIMES) { const c = CRIMES[k]; const lock = crimeLocked(c); items.push({ icon: lock ? '🔒' : c.icon, title: c.name, sub: lock || `Up to ${c.years[1]} year${c.years[1] > 1 ? 's' : ''} in prison`, cls: lock ? 'locked' : 'danger', fn: lock ? null : () => crime(k) }); }
  }
  return items;
}
function doctorSheet() {
  const items = [{ icon: '📋', title: 'General check-up', sub: S.age >= 18 ? '$150' : 'Free (parents pay)', fn: checkup }];
  if (S.diseases.length) items.push({ h: 'My Conditions' });
  for (const d of S.diseases) { const D = DISEASES[d]; items.push({ icon: '🤒', title: d, sub: `Treatment: ${S.age >= 18 ? fmt(D.cost * healthCost()) : 'parents pay'} • ${Math.round(D.cure * 100)}% success`, fn: () => doctor(d) }); }
  if (!S.diseases.length) items.push({ html: '<p class="muted">You have no known health conditions. 🎉</p>' });
  return items;
}

function salonSheet() {
  const items = [{ html: `<div class="big">${avatarSVG(S, 96)}</div><div class="muted">${esc(describeLook(S.app))}</div>` }, { h: 'Haircut ($40)' }];
  HAIR_STYLES.forEach((st, i) => { if (i !== S.app.style) items.push({ icon: '✂️', title: st, fn: () => { if (S.money < 40 && S.age >= 18) return say('A haircut costs $40.', '💳', '', { nolog: true }); if (S.age >= 18) S.money -= 40; S.app.style = i; stat('looks', rand(-2, 4)); return say(`I got a new ${st.toLowerCase()} hairstyle.`, '💇', 'New Look'); } }); });
  items.push({ h: 'Hair color ($90)' });
  HAIR_COLORS.forEach((c, i) => { if (i !== S.app.hair) items.push({ icon: `<span class="swatch" style="background:${c.hex}"></span>`, title: c.name, fn: () => { if (S.money < 90 && S.age >= 18) return say('Hair dye costs $90.', '💳', '', { nolog: true }); if (S.age >= 18) S.money -= 90; S.app.hair = i; stat('happy', 2); return say(`I dyed my hair ${c.name.toLowerCase()}.`, '🎨', 'New Color'); } }); });
  items.push({ h: 'Extras' });
  items.push({ icon: '👓', title: S.app.glasses ? 'Get contact lenses' : 'Get glasses', fn: () => { S.app.glasses = !S.app.glasses; return say(S.app.glasses ? 'I started wearing glasses.' : 'I switched to contact lenses.', '👓', ''); } });
  if (S.gender === 'male' && S.age >= 16) items.push({ icon: '🧔', title: S.app.beard ? 'Shave beard' : 'Grow a beard', fn: () => { S.app.beard = !S.app.beard; return say(S.app.beard ? 'I grew a beard.' : 'I shaved my beard.', '🧔', ''); } });
  return items;
}

/* ---------- Relationships ---------- */
function relationshipsSheet() {
  const groups = [
    ['Family', r => ['mother', 'father', 'sibling'].includes(r.type)],
    ['Love', r => ['partner', 'fiance', 'spouse'].includes(r.type)],
    ['Children', r => r.type === 'child'],
    ['Friends', r => r.type === 'friend'],
    ['Pets', r => r.type === 'pet'],
    ['Exes', r => r.type === 'ex']
  ];
  const items = [];
  for (const [h, f] of groups) {
    const list = S.rels.filter(r => r.alive && f(r));
    if (!list.length) continue;
    items.push({ h });
    list.forEach(p => items.push({ icon: p.type === 'pet' ? personEmoji(p) : avatarSVG(p, 36), title: nm(p), sub: `${relLabel(p)} • Age ${p.age}`, bar: p.rel, fn: () => openSheet(nm(p), () => personSheet(p)) }));
  }
  const dead = S.rels.filter(r => !r.alive);
  if (dead.length) { items.push({ h: 'Deceased' }); dead.forEach(p => items.push({ icon: '🪦', title: nm(p), sub: `${relLabel(p)} • Died at ${p.age}`, cls: 'dead' })); }
  if (!items.length) items.push({ html: '<p class="muted">You have no relationships.</p>' });
  return items;
}
function personSheet(p) {
  if (!S.rels.includes(p) || !p.alive) { stack.pop(); return []; }
  const items = [{ html: `<div class="big">${p.type === 'pet' ? personEmoji(p) : avatarSVG(p, 96)}</div><div class="ctitle">${esc(nm(p))}</div><div class="muted">${esc(relLabel(p))} • Age ${p.age}${p.job && p.type !== 'pet' ? ' • ' + esc(p.job) : ''}</div>${p.type !== 'pet' && p.app ? `<div class="chips"><span class="chip">${esc(p.trait || '')}</span></div><div class="muted small">${esc(describeLook(p.app))}</div>` : ''}<div class="kv"><span>Relationship</span><b>${p.rel}%</b></div>${barHtml(p.rel)}${p.looks != null && p.type !== 'pet' ? `<div class="kv"><span>Looks</span><b>${p.looks}%</b></div><div class="kv"><span>Smarts</span><b>${p.smarts}%</b></div>` : ''}` }];
  const A = (icon, title, kind, extra = {}) => items.push(Object.assign({ icon, title, fn: () => interact(p, kind) }, extra));
  if (p.type === 'pet') { A('🎾', 'Play', 'play'); A('🦮', 'Walk', 'walk'); A('🏠', 'Give away', 'rehome', { cls: 'danger' }); return items; }
  if (p.type === 'ex') { A('💬', 'Conversation', 'talk'); A('🤬', 'Insult', 'insult'); return items; }
  A('🫶', 'Spend time', 'time');
  A('💬', 'Conversation', 'talk');
  A('😊', 'Compliment', 'compliment');
  A('🎁', 'Give a gift', 'gift');
  if (['mother', 'father'].includes(p.type) || (p.type === 'sibling' && p.age >= 18)) A('💵', 'Ask for money', 'money');
  if (p.type === 'child' || (p.type === 'mother' || p.type === 'father') && S.age >= 25) A('💸', 'Give money', 'givemoney');
  if (p.type === 'friend') A('🎳', 'Hang out', 'hangout');
  if (['partner', 'fiance', 'spouse'].includes(p.type)) A('🌹', 'Go on a date', 'date');
  if (p.type === 'partner') A('💍', 'Propose', 'propose');
  if (p.type === 'fiance') A('💒', 'Plan the wedding', 'wedding');
  if (['partner', 'fiance', 'spouse'].includes(p.type) && S.age >= 18) { A('🍼', 'Try for a baby', 'baby'); if (p.type === 'spouse') A('🧸', 'Adopt a child', 'adopt'); }
  A('🤬', 'Insult', 'insult', { cls: 'danger' });
  if (p.type === 'friend') A('✂️', 'End friendship', 'unfriend', { cls: 'danger' });
  if (p.type === 'partner' || p.type === 'fiance') items.push({ icon: '💔', title: 'Break up', cls: 'danger', fn: () => confirmThen(`Break up with ${p.first}?`, () => { interact(p, 'breakup'); return null; }) });
  if (p.type === 'spouse') items.push({ icon: '📜', title: 'Divorce', cls: 'danger', fn: () => confirmThen(`Divorce ${p.first}? They'll take half your cash.`, () => { interact(p, 'divorce'); return null; }) });
  return items;
}

/* ---------- Assets ---------- */
function assetsSheet() {
  const items = [{ html: `<div class="kv"><span>Bank balance</span><b class="${S.money < 0 ? 'neg' : ''}">${fmt(S.money)}</b></div><div class="kv"><span>Assets</span><b>${fmt(assetValue())}</b></div><div class="kv"><span>Debt</span><b class="${S.loans ? 'neg' : ''}">${fmt(S.loans)}</b></div><div class="kv total"><span>Net worth</span><b>${fmt(netWorth())}</b></div>` }];
  if (S.loans > 0) items.push({ icon: '🏦', title: 'Pay down debt', sub: `Owed: ${fmt(S.loans)}`, fn: payDebt });
  items.push({ h: 'My Assets' });
  if (!S.assets.length) items.push({ html: '<p class="muted">You don\'t own anything yet.</p>' });
  S.assets.forEach(a => items.push({ icon: a.icon, title: a.name, sub: `Value: ${fmt(a.value)}`, fn: () => openSheet(a.name, () => assetSheet(a)) }));
  if (S.jail > 0) return items;
  if (S.age >= 18) {
    items.push({ h: 'Shopping' });
    items.push({ icon: '🏡', title: 'Real Estate', sub: 'Browse homes for sale', fn: () => openSheet('Real Estate', () => market().houses.map(h => ({ icon: h.icon, title: h.name, sub: `${h.beds} bed • Built ${h.built}`, right: fmt(h.price), fn: () => buyAsset(h) }))) });
    items.push({ icon: '🚗', title: 'Car Dealership', sub: S.license ? 'Browse vehicles' : 'Requires a driver\'s license', disabled: !S.license, fn: () => openSheet('Car Dealership', () => market().cars.map(c => ({ icon: c.icon, title: c.name, right: fmt(c.price), fn: () => buyAsset(c) }))) });
  } else items.push({ html: '<p class="muted">You can shop for homes and cars at 18.</p>' });
  return items;
}
function assetSheet(a) {
  if (!S.assets.includes(a)) { stack.pop(); return []; }
  const items = [{ html: `<div class="big">${a.icon}</div><div class="ctitle">${esc(a.name)}</div><div class="kv"><span>Purchase price</span><b>${fmt(a.paid)}</b></div><div class="kv"><span>Current value</span><b>${fmt(a.value)}</b></div>` }];
  if (a.kind === 'house') {
    items.push({ icon: '🎉', title: 'Throw a party', sub: '$500', fn: () => { if (!useAct('party', 1)) return say('You already threw a party this year.', '🎉', '', { nolog: true }); S.money -= 500; stat('happy', rand(5, 10)); S.rels.filter(r => r.alive && r.type === 'friend').forEach(r => relAdj(r, 5)); return say('I threw a party at my house.', '🎉', 'Party!'); } });
    items.push({ icon: '🛠️', title: 'Renovate', sub: `${fmt(a.value * 0.1)}`, fn: () => { const c = Math.round(a.value * 0.1); if (S.money < c) return say(`Renovation costs ${fmt(c)}.`, '💳', '', { nolog: true }); if (!useAct('reno' + a.id, 1)) return say('Renovations are already underway.', '🛠️', '', { nolog: true }); S.money -= c; a.value = Math.round(a.value * (1.05 + Math.random() * 0.15)); return say(`I renovated my ${a.name.toLowerCase()}. It's now worth ${fmt(a.value)}.`, '🛠️', 'Renovated'); } });
  } else {
    items.push({ icon: '🛣️', title: 'Go for a drive', fn: () => selfCare('drive' + a.id, 2, `I went for a drive in my ${a.name}.`, { happy: [2, 5] }) });
  }
  items.push({ icon: '🏷️', title: `Sell for ${fmt(a.value)}`, cls: 'danger', fn: () => confirmThen(`Sell your ${a.name}?`, () => { sellAsset(a); return null; }) });
  return items;
}

/* ---------- Profile & menu ---------- */
function profileSheet() {
  const e = S.edu;
  const rows = [
    ['Age', `${S.age}`], ['Birthday', `${S.birth.month} ${S.birth.day}`], ['Gender', S.gender[0].toUpperCase() + S.gender.slice(1)],
    ['Home', `${S.city}, ${S.country}`], ['Education', EDU_NAMES[e.level]], ['Occupation', occupationLabel()],
    ['Net worth', fmt(netWorth())], ['Driver\'s license', S.license ? 'Yes' : 'No'], ['Criminal record', S.record.length ? S.record.join(', ') : 'Clean'],
    ['Health conditions', S.diseases.length ? S.diseases.join(', ') : 'None'], ['Generation', `${S.generation}`]
  ];
  rows.splice(3, 0, ['Look', describeLook(S.app)]);
  if (S.edu.uni) rows.push(['University', S.edu.uni]);
  if (S.fugitive) rows.push(['Status', 'Fugitive']);
  rows.push(['Fame', `${fame()}%`]);
  if (S.pol && S.pol.party) rows.push(['Political party', S.pol.party]);
  if (S.cult) rows.push(['Cult', `${S.cult.name} (${compact(S.cult.followers)} followers)`]);
  if (S.pol && S.pol.history.length) rows.push(['Political career', S.pol.history.join(' → ')]);
  const items = [{ html: `<div class="big">${avatarSVG(S, 110)}</div><div class="ctitle">${esc(S.first + ' ' + S.last)}</div>` + rows.map(([k, v]) => `<div class="kv"><span>${k}</span><b>${esc(v)}</b></div>`).join('') }];
  if (S.lineage.length) { items.push({ h: 'Family Tree' }); S.lineage.forEach((l, i) => items.push({ icon: l.ribbon ? l.ribbon[0] : '🪦', title: l.name, sub: `Generation ${i + 1} • Died at ${l.age} from ${l.cause}` })); }
  return items;
}
function menuSheet() {
  return [
    { icon: '👤', title: 'Profile', fn: () => openSheet('Profile', profileSheet) },
    S.pol && !S.pol.enabled && S.age >= 14 ? { icon: '🏛️', title: 'Get into politics', sub: 'Unlock parties, elections and laws', fn: () => confirmThen('Take up politics? Parties, campaigns and offices will appear under Activities.', () => { enterPolitics(); return null; }) } : null,
    { icon: '🌱', title: 'Start a new life', fn: () => confirmThen('Abandon this life and start over?', () => { closeSheet(); showStart(); return null; }) },
    { icon: '❓', title: 'How to play', fn: () => openSheet('How to Play', () => [{ html: `<p>Press the big green <b>Age</b> button to live another year. Random events will pop up — your choices shape your life.</p><p><b>Occupation</b>: school, university, jobs and promotions.<br><b>Assets</b>: buy homes and cars, manage debt.<br><b>Relationships</b>: family, love, kids, friends and pets.<br><b>Activities</b>: improve your stats, see the doctor, gamble, travel, or turn to crime.</p><p>Keep an eye on your four stats. If your health hits zero... well. When you die, you can continue as one of your children.</p><p class="muted">Your life is saved automatically in this browser.</p>` }]) }
  ];
}

/* ================= Rendering ================= */
function avatar() {
  if (!S.alive) return '🪦';
  if (S.jail > 0) return '🧑‍⚖️';
  return personEmoji({ age: S.age, gender: S.gender });
}
function occupationLabel() {
  if (!S.alive) return 'Deceased';
  if (S.jail > 0) return 'Prisoner';
  if (S.fugitive && !S.job) return 'Fugitive';
  if (S.cult && !S.job) return S.cult.title;
  if (S.pol && S.pol.office && S.pol.office.key !== 'council' && !(S.pol.office.key === 'china' && S.pol.office.rank === 0)) return S.pol.office.title;
  if (!S.job && !S.edu.current && S.social && S.social.yearEarned >= 15000) return 'Content Creator';
  if (S.job) return S.job.title;
  if (S.edu.current) return S.edu.current === 'school' ? `${stageName()} Student` : S.edu.current === 'uni' ? `${S.edu.uni || 'University'} Student` : `${GRAD[S.edu.gradType].name} Student`;
  if (S.retired) return 'Retired';
  if (S.age < 5) return S.age < 2 ? 'Baby' : 'Toddler';
  return 'Unemployed';
}
function render() {
  if (!S) return;
  $('#avatar').innerHTML = S.alive ? avatarSVG(S, 46) : '🪦';
  $('#avatar').classList.toggle('jailed', S.jail > 0);
  $('#pname').textContent = `${S.first} ${S.last}`;
  $('#psub').textContent = `${occupationLabel()} • ${countryOf().flag} ${S.city}`;
  const m = $('#pmoney'); m.textContent = fmt(S.money); m.classList.toggle('neg', S.money < 0);
  const logEl = $('#log');
  logEl.innerHTML = S.log.map(y => `<div class="year"><h4>Age ${y.age} year${y.age === 1 ? '' : 's'}</h4>${y.lines.map(l => `<p>${esc(l)}</p>`).join('')}</div>`).join('');
  logEl.scrollTop = logEl.scrollHeight;
  const st = [['happy', '😊', 'Happiness'], ['health', '❤️', 'Health'], ['smarts', '🧠', 'Smarts'], ['looks', '💅', 'Looks']];
  $('#stats').innerHTML = st.map(([k, e, l]) => `<div class="stat"><span class="lbl">${e} ${l}</span>${barHtml(S.stats[k])}<span class="pct">${S.stats[k]}%</span></div>`).join('');
  $('#ageBtn').classList.toggle('dead', !S.alive);
  if (!S.alive && !modalOpen) showDeath();
}

/* ================= Screens ================= */
function hideScreen() { $('#screen').classList.add('hidden'); $('#screen').dataset.kind = ''; }
function showStart() {
  const scr = $('#screen');
  scr.dataset.kind = 'start';
  scr.classList.remove('hidden');
  const st = { gender: pick(['male', 'female']), country: pick(COUNTRIES).name, app: null, touched: false };
  st.app = randomAppearance(st.gender, st.country);
  const swatches = (list, key) => list.map((c, i) => `<button class="sw" data-k="${key}" data-i="${i}" style="background:${c.hex}" aria-label="${esc(c.name)}" title="${esc(c.name)}"></button>`).join('');
  scr.innerHTML = `<div class="start">
    <div class="brand"><span class="brand-mark">L</span><div><h1>Lifetime</h1><p class="tag">One life. Every choice is yours.</p></div></div>
    <div class="preview"><div id="cPrev" class="cprev"></div><div><div id="cName" class="cname"></div><div id="cDesc" class="cdesc"></div></div></div>
    <div class="form">
      <div class="row2">
        <label for="sFirst">First name<input id="sFirst" maxlength="20" placeholder="Random"></label>
        <label for="sLast">Last name<input id="sLast" maxlength="20" placeholder="Random"></label>
      </div>
      <div class="seg" role="group" aria-label="Gender"><button data-g="male">Male</button><button data-g="female">Female</button></div>
      <label for="sCountry">Country<select id="sCountry">${COUNTRIES.map(c => `<option value="${esc(c.name)}">${c.flag} ${esc(c.name)}</option>`).join('')}</select></label>
      <details class="custom" open>
        <summary>Appearance</summary>
        <div class="field"><span>Skin tone</span><div class="sws">${swatches(SKIN_TONES, 'skin')}</div></div>
        <div class="field"><span>Hair color</span><div class="sws">${swatches(HAIR_COLORS, 'hair')}</div></div>
        <div class="field"><span>Eye color</span><div class="sws">${swatches(EYE_COLORS, 'eyes')}</div></div>
        <div class="row2">
          <label for="sStyle">Hairstyle<select id="sStyle">${HAIR_STYLES.map((h, i) => `<option value="${i}">${h}</option>`).join('')}</select></label>
          <label for="sBuild">Build<select id="sBuild">${BUILDS.map((b, i) => `<option value="${i}">${b}</option>`).join('')}</select></label>
        </div>
        <label for="sHeight">Adult height: <b id="sHeightV"></b><input id="sHeight" type="range" min="145" max="205"></label>
        <div class="toggles">
          <label class="tg"><input type="checkbox" id="sGlasses"> Glasses</label>
          <label class="tg"><input type="checkbox" id="sFreckles"> Freckles</label>
          <label class="tg" id="sBeardWrap"><input type="checkbox" id="sBeard"> Beard (as adult)</label>
        </div>
        <button id="sRollLook" class="secondary small-btn">Randomize appearance</button>
      </details>
      <button id="sGo" class="primary">Start Life</button>
      <button id="sRand" class="secondary">Random Life</button>
    </div></div>`;
  const sync = () => {
    const a = st.app;
    scr.querySelectorAll('.seg button').forEach(b => b.classList.toggle('on', b.dataset.g === st.gender));
    scr.querySelectorAll('.sw').forEach(b => b.classList.toggle('on', +b.dataset.i === a[b.dataset.k]));
    $('#sCountry').value = st.country; $('#sStyle').value = a.style; $('#sBuild').value = a.build; $('#sHeight').value = a.height;
    $('#sHeightV').textContent = `${a.height} cm`;
    $('#sGlasses').checked = a.glasses; $('#sFreckles').checked = a.freckles; $('#sBeard').checked = a.beard;
    $('#sBeardWrap').hidden = st.gender !== 'male';
    $('#cPrev').innerHTML = avatarSVG({ app: a, age: 25, gender: st.gender }, 92);
    const f = $('#sFirst').value.trim(), l = $('#sLast').value.trim();
    $('#cName').textContent = (f || l) ? `${f || '?'} ${l || ''}` : 'Your character';
    $('#cDesc').textContent = describeLook(a);
  };
  const reroll = () => { st.app = randomAppearance(st.gender, st.country); sync(); };
  scr.querySelectorAll('.seg button').forEach(b => b.onclick = () => { st.gender = b.dataset.g; if (!st.touched) reroll(); else { if (st.gender === 'female') st.app.beard = false; sync(); } });
  scr.querySelectorAll('.sw').forEach(b => b.onclick = () => { st.app[b.dataset.k] = +b.dataset.i; st.touched = true; sync(); });
  $('#sCountry').onchange = e => { st.country = e.target.value; if (!st.touched) reroll(); };
  $('#sStyle').onchange = e => { st.app.style = +e.target.value; st.touched = true; sync(); };
  $('#sBuild').onchange = e => { st.app.build = +e.target.value; st.touched = true; sync(); };
  $('#sHeight').oninput = e => { st.app.height = +e.target.value; st.touched = true; sync(); };
  ['Glasses', 'Freckles', 'Beard'].forEach(k => $('#s' + k).onchange = e => { st.app[k.toLowerCase()] = e.target.checked; st.touched = true; sync(); });
  $('#sFirst').oninput = $('#sLast').oninput = sync;
  $('#sRollLook').onclick = () => { st.touched = false; reroll(); };
  $('#sGo').onclick = () => newLife({ first: $('#sFirst').value.trim(), last: $('#sLast').value.trim(), gender: st.gender, country: st.country, app: st.app });
  $('#sRand').onclick = () => newLife({});
  sync();
}
function showDeath() {
  const scr = $('#screen');
  if (scr.dataset.kind === 'death') return;
  scr.dataset.kind = 'death';
  scr.classList.remove('hidden');
  closeSheet();
  const [ri, rn] = ribbon();
  const sp = S.rels.filter(r => r.type === 'spouse');
  const kidsAll = S.rels.filter(r => r.type === 'child');
  const facts = [
    `Born in ${S.city}, ${S.country}`,
    `Education: ${EDU_NAMES[S.edu.level]}`,
    `Occupation: ${S.job ? S.job.title : S.retired ? 'Retired' : S.jobs.length ? 'Last worked as ' + S.jobs[S.jobs.length - 1].title : 'None'}`,
    `Net worth: ${fmt(netWorth())}`,
    sp.length ? `Spouse: ${sp.map(nm).join(', ')}` : 'Never married',
    `Children: ${kidsAll.length ? kidsAll.map(k => k.first).join(', ') : 'None'}`,
    S.record.length ? `Criminal record: ${S.record.join(', ')}` : 'Clean criminal record',
    S.pol && S.pol.history.length ? `Political career: ${S.pol.history.join(' → ')}` : null,
    S.social && totalFollowers() ? `Social media: ${compact(totalFollowers())} followers` : null,
    S.cult ? `Cult: ${S.cult.name} (${compact(S.cult.followers)} followers)` : S.cultLegacy ? `Founded the cult ${S.cultLegacy.name} (peak ${compact(S.cultLegacy.peak)} followers, ${S.cultLegacy.how === 'siege' ? 'ended in a police siege' : S.cultLegacy.how})` : null
  ].filter(Boolean);
  const hs = heirs();
  scr.innerHTML = `<div class="death">
    <div class="tomb">${avatarSVG(Object.assign({}, S, { alive: false }), 96)}<span>🪦</span></div>
    <h2>${esc(S.first + ' ' + S.last)}</h2>
    <div class="muted">Age ${S.age} • Died from ${esc(S.cause)}</div>
    <div class="ribbon"><span>${ri}</span> ${rn}</div>
    <ul>${facts.map(f => `<li>${esc(f)}</li>`).join('')}</ul>
    ${hs.length ? `<h3>Continue as…</h3><div class="heirs">${hs.map(h => `<button class="secondary heir" data-id="${h.id}">${avatarSVG(h, 34)} ${esc(h.first)} (${h.age})</button>`).join('')}</div>` : ''}
    <button id="dNew" class="primary">🌱 New Life</button>
    <button id="dLog" class="link">View life story</button>
  </div>`;
  scr.querySelectorAll('.heirs button').forEach(b => b.onclick = () => continueAs(+b.dataset.id));
  $('#dNew').onclick = showStart;
  $('#dLog').onclick = () => { hideScreen(); scr.dataset.kind = 'deathLog'; };
}

/* ================= Persistence ================= */
function save() { try { if (S) localStorage.setItem(SAVE_KEY, JSON.stringify(S)); } catch (e) { /* storage unavailable */ } }
function load() { try { const raw = localStorage.getItem(SAVE_KEY); return raw ? JSON.parse(raw) : null; } catch (e) { return null; } }
/* bring older saves up to date */
function migrate(x) {
  if (!x || !x.v) return null;
  if (x.v < 2) {
    const prev = S; S = x;
    if (!COUNTRIES.find(c => c.name === x.country)) x.country = COUNTRIES[0].name;
    x.app = x.app || randomAppearance(x.gender, x.country);
    x.rels.forEach(r => { if (r.type !== 'pet') { r.app = r.app || randomAppearance(r.gender, x.country); r.trait = r.trait || pick(TRAITS); } });
    Object.assign(x.edu, { exams: x.edu.exams || [], examScore: null, uni: null, prestige: 0, tuition: 0 });
    if (x.jail > 0) x.prison = { name: `${x.city} Correctional Facility`, security: 1, respect: 10, served: 0, total: x.jail, gang: null, behavior: 0, parole: false, bribed: false };
    x.fugitive = false; x.v = 2; S = prev;
  }
  return x;
}
/* ================= Boot ================= */
function boot() {
  $('#ageBtn').onclick = () => {
    if (S && !S.alive) { $('#screen').dataset.kind = ''; showDeath(); return; }
    ageUp();
  };
  const tabs = { occupation: ['Occupation', occupationSheet], assets: ['Assets', assetsSheet], relationships: ['Relationships', relationshipsSheet], activities: ['Activities', activitiesSheet] };
  document.querySelectorAll('#nav [data-tab]').forEach(b => b.onclick = () => {
    if (!S || !S.alive) return;
    const [t, f] = tabs[b.dataset.tab];
    stack.length = 0; openSheet(t, f);
  });
  $('#sheetBack').onclick = () => { stack.pop(); drawSheet(); };
  $('#sheetClose').onclick = closeSheet;
  $('#menuBtn').onclick = () => { if (S) { stack.length = 0; openSheet('Menu', menuSheet); } };
  $('#profile').onclick = () => { if (S) { stack.length = 0; openSheet('Profile', profileSheet); } };
  const hot = window.claude && window.claude.hot;
  if (hot && hot.snapshot) hot.snapshot(() => ({ S }));
  const start = data => {
    const saved = migrate((data && data.S) || load());
    if (saved) { S = saved; render(); if (!S.alive) showDeath(); }
    else showStart();
  };
  if (hot && hot.ready) hot.ready(start); else start(hot && hot.data || {});
}
document.addEventListener('DOMContentLoaded', boot);
