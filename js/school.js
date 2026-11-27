'use strict';
/* ================= Country-specific schooling ================= */
const schoolOf = () => countryOf().school;
const schoolTag = t => schoolOf().tags.includes(t);
const inSchool = () => S.edu.current === 'school';
const finalExam = () => schoolOf().exams.find(e => e.age === 17);

function stageName(age = S.age) {
  let n = schoolOf().stages[0][1];
  for (const [a, name] of schoolOf().stages) if (age >= a) n = name;
  return n;
}

/* Turn a 0–100 exam performance into the country's real grading format */
function gradeFor(scale, s) {
  const pick4 = (pairs) => { for (const [min, g] of pairs) if (s >= min) return g; return pairs[pairs.length - 1][1]; };
  switch (scale) {
    case 'sat': return `${400 + Math.round(s * 1.2) * 10} / 1600`;
    case 'exani': return `${700 + Math.round(s * 6)} / 1300`;
    case 'enem': return `${Math.round(300 + s * 6.5)} / 1000`;
    case 'ten': return `${Math.max(1, s / 10).toFixed(1)} / 10`;
    case 'gcse': return `average grade ${clamp(Math.round(s / 11), 1, 9)} (9 is best)`;
    case 'alevel': return pick4([[90, 'A*A*A*'], [80, 'A*AA'], [70, 'AAB'], [60, 'BBB'], [50, 'BCC'], [40, 'CDD'], [0, 'EEU']]);
    case 'leaving': return `${Math.round(s * 6.25)} points (out of 625)`;
    case 'bac': { const v = s / 5; return `${v.toFixed(1)}/20${v >= 16 ? ' — mention Très bien' : v >= 14 ? ' — mention Bien' : v >= 12 ? ' — mention Assez bien' : v >= 8 ? '' : ' — failed'}`; }
    case 'abitur': return `a grade of ${Math.min(6, Math.max(1, 4 - (s - 40) / 20)).toFixed(1)} (1.0 is best)`;
    case 'dutch': return `${(1 + s * 0.09).toFixed(1)} / 10`;
    case 'merit': return `${(s * 0.225).toFixed(1)} merit points (out of 22.5)`;
    case 'selectividad': return `${(s * 0.14).toFixed(2)} / 14`;
    case 'maturita': return `${s >= 40 ? Math.round(60 + (s - 40) * 40 / 60) : Math.round(s * 1.4)} / 100`;
    case 'ege': return `${s} points on average`;
    case 'yks': return `${Math.round(100 + s * 4.6)} / 560`;
    case 'waec': return 'mostly ' + pick4([[75, 'A1'], [70, 'B2'], [65, 'B3'], [60, 'C4'], [55, 'C5'], [50, 'C6'], [45, 'D7'], [40, 'E8'], [0, 'F9']]) + 's';
    case 'matric': return 'a ' + pick4([[80, 'Bachelor pass with distinction'], [60, 'Bachelor pass'], [50, 'Diploma pass'], [40, 'Higher Certificate pass'], [0, 'fail']]);
    case 'gaokao': return `${Math.round(s * 7.5)} / 750`;
    case 'center': return `${Math.round(s * 9)} / 900`;
    case 'suneung': return `grade ${clamp(10 - Math.ceil(s / 11.2), 1, 9)} (1 is best)`;
    case 'atar': return `an ATAR of ${Math.min(99.95, Math.max(30, s)).toFixed(2)}`;
    case 'ncea': return pick4([[80, 'Excellence'], [60, 'Merit'], [40, 'Achieved'], [0, 'Not Achieved']]);
    default: return `${s}%`;
  }
}

function examEvent(ex) {
  modal({ emoji: '📝', title: ex.name, text: `Your ${ex.name} ${ex.age === 17 ? 'final exams are' : 'exams are'} coming up. How will you prepare?`, options: [
    { label: 'Study day and night', fn: () => takeExam(ex, 14, () => { stat('happy', -6); stat('smarts', 2); }) },
    { label: 'Study a normal amount', fn: () => takeExam(ex, 4) },
    { label: 'Get a private tutor ($500)', cond: () => S.money >= 500 || parents().length, fn: () => { if (S.money >= 500) S.money -= 500; return takeExam(ex, 10); } },
    { label: 'Don\'t bother', fn: () => takeExam(ex, -14, () => stat('happy', 3)) },
    { label: 'Cheat', fn: () => {
      karma(-4);
      if (chance(0.3)) { record(ex, 0); parentsAdj(-10); stat('happy', -10); return { emoji: '🚨', title: 'Caught Cheating', text: `I was caught cheating on my ${ex.name} and got a zero.` }; }
      return takeExam(ex, 22);
    } }
  ].filter(o => !o.cond || o.cond()) });
}
function record(ex, score) {
  S.edu.exams.push({ name: ex.name, score, grade: gradeFor(ex.scale, score), age: S.age });
  if (ex.age === 17) S.edu.examScore = score;
}
function takeExam(ex, bonus, fx) {
  if (fx) fx();
  const score = clamp(Math.round(S.stats.smarts * 0.62 + rand(4, 34) + bonus));
  record(ex, score);
  stat('happy', score >= 75 ? 8 : score >= 40 ? 2 : -8);
  if (score >= 75) parentsAdj(5);
  return { emoji: score >= 75 ? '🌟' : score >= 40 ? '📄' : '😰', title: `${ex.name} Results`, text: `I got ${gradeFor(ex.scale, score)} in my ${ex.name}${score < 40 ? '. I failed.' : '.'}` };
}

/* --- University admissions --- */
const UNI_BARS = [88, 80, 70, 60, 48, 0];
const UNI_COST = [1.5, 1.4, 1.1, 1, 0.9, 0.4];
function admissionScore() { return S.edu.examScore != null ? Math.round(S.edu.examScore * 0.7 + S.stats.smarts * 0.3) : S.stats.smarts; }
function uniChance(i) { return i === 5 ? 0.97 : clamp(0.5 + (admissionScore() - UNI_BARS[i]) / 22, 0.03, 0.95); }
function universityFlow() {
  modal({ emoji: '🏛️', title: 'Choose a Major', text: 'What would you like to study?', options: MAJORS.map(m => ({ label: m, fn: () => { chooseUniversity(m, []); return null; } })).concat([{ label: 'Cancel' }]) }, true);
}
function chooseUniversity(major, rejected) {
  const sc = schoolOf();
  const opts = sc.unis.map((u, i) => ({ u, i })).filter(o => !rejected.includes(o.i)).map(({ u, i }) => ({
    label: `${u} • ${Math.round(uniChance(i) * 100)}% • ${fmt(Math.round(sc.tuition * UNI_COST[i]))}/yr`,
    fn: () => {
      if (!chance(uniChance(i))) {
        log(`I was rejected from ${u}.`); stat('happy', -3);
        chooseUniversity(major, rejected.concat(i));
        return { emoji: '📨', title: 'Rejected', text: `${u} rejected your application. Pick another school.`, nolog: true };
      }
      const tuition = Math.round(sc.tuition * UNI_COST[i]);
      fundingChoice(tuition, fund => {
        Object.assign(S.edu, { current: 'uni', year: 0, major, fund, uni: u, prestige: 5 - i, tuition });
        chargeTuition(); stat('happy', 6);
        return `I was accepted to ${u} and began studying ${major}!`;
      });
      return null;
    }
  }));
  const ex = finalExam();
  const result = S.edu.examScore != null && ex ? ` Your ${ex.name}: ${gradeFor(ex.scale, S.edu.examScore)}.` : '';
  modal({ emoji: '🏛️', title: 'Apply to University', text: `Pick a university for ${major}.${result} Each school shows your admission chance and yearly tuition.`, options: opts.concat([{ label: 'Cancel' }]) }, true);
}
function gradTuition(type) { return Math.round(GRAD[type].tuition * clamp(schoolOf().tuition / 22000, 0.1, 1.6)); }

/* Retaking the national final exam as an adult */
function retakeFinal() {
  const ex = finalExam();
  const name = ex ? ex.name : 'High school equivalency exam';
  if (S.money < 300) return say(`Registering for the ${name} costs $300.`, '💳', '', { nolog: true });
  if (!useAct('ged', 1)) return say('You can only sit the exam once a year.', '📝', '', { nolog: true });
  S.money -= 300;
  const score = clamp(Math.round(S.stats.smarts * 0.7 + rand(0, 35)));
  if (ex) S.edu.examScore = score;
  if (score >= 40) { S.edu.level = 1; S.edu.degrees.push(schoolOf().diploma); return say(`I passed the ${name}${ex ? ` with ${gradeFor(ex.scale, score)}` : ''} and earned my ${schoolOf().diploma}!`, '📝', 'Passed'); }
  return say(`I failed the ${name}.`, '📝', 'Failed');
}

function schoolStartEvents() {
  if (schoolTag('schultuete')) { stat('happy', 6); log('On my first day my parents gave me a Schultüte, a giant paper cone full of sweets and school supplies.'); }
  if (schoolTag('uniform')) log('I wore my school uniform for the first time.');
  if (schoolTag('bike')) log('I started biking to school every day.');
}
