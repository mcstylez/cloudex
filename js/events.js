'use strict';
/* ================= Random yearly events =================
   Each event: { id, min, max, w (weight), once, cond(), setup() -> ctx | null,
                 emoji, title, text (string | ctx => string),
                 options: [{ label, cond(ctx), fn(ctx) -> result string }] }
   or { auto: true, fn() -> log line } for events with no choice. */

const EVENTS = [
  /* ---------- Early childhood ---------- */
  { id: 'bug', min: 2, max: 5, emoji: '🐛', title: 'Creepy Crawly', text: 'You found a bug crawling around in the backyard.', options: [
    { label: 'Eat it', fn: () => { stat('health', -2); stat('happy', 2); return 'I ate a bug I found in the backyard. Crunchy!'; } },
    { label: 'Squash it', fn: () => { karma(-1); return 'I squashed a bug in the backyard.'; } },
    { label: 'Leave it alone', fn: () => { karma(1); return 'I let a little bug go on its way.'; } } ] },
  { id: 'broccoli', min: 2, max: 7, emoji: '🥦', title: 'Dinner Time', text: 'Your parents served broccoli for dinner. Yuck!', options: [
    { label: 'Eat it', fn: () => { stat('health', 3); parentsAdj(3); return 'I ate all my broccoli like a good kid.'; } },
    { label: 'Throw a tantrum', fn: () => { parentsAdj(-4); stat('happy', 1); return 'I threw a tantrum at the dinner table.'; } },
    { label: 'Hide it under the table', fn: () => chance(0.5) ? 'I hid my broccoli under the table. Nobody noticed!' : (parentsAdj(-3), 'I tried hiding my broccoli under the table but got caught.') } ] },
  { id: 'nightmare', min: 3, max: 8, emoji: '👻', title: 'Nightmare', text: 'You woke up from a terrible nightmare about monsters under your bed.', options: [
    { label: 'Run to your parents', fn: () => { parentsAdj(3); return 'I had a nightmare and ran to my parents\' room.'; } },
    { label: 'Hide under the blanket', fn: () => { stat('happy', -2); return 'I hid under my blanket all night after a nightmare.'; } },
    { label: 'Check under the bed', fn: () => { stat('happy', 4); return 'I bravely checked under my bed. No monsters!'; } } ] },
  { id: 'cartoons', min: 3, max: 9, emoji: '📺', title: 'Screen Time', text: 'It\'s a sunny Saturday. What do you want to do?', options: [
    { label: 'Watch cartoons all day', fn: () => { stat('happy', 3); stat('smarts', -1); return 'I watched cartoons all day long.'; } },
    { label: 'Play outside', fn: () => { stat('health', 3); stat('happy', 2); return 'I spent the whole day playing outside.'; } },
    { label: 'Read a picture book', fn: () => { stat('smarts', 3); return 'I read picture books all day.'; } } ] },

  /* ---------- School years ---------- */
  { id: 'bully', min: 6, max: 15, emoji: '😠', title: 'Bully', setup: () => ({ b: makePerson({ age: S.age + rand(0, 2) }) }),
    text: c => `${c.b.first} ${c.b.last}, the school bully, is demanding your lunch money.`, options: [
    { label: 'Fight back', fn: c => {
        if (chance(0.45 + (S.stats.health - 50) / 200)) { stat('happy', 6); return `I fought ${c.b.first} the bully and won!`; }
        stat('health', -6); stat('happy', -5); return `I tried to fight ${c.b.first} the bully and got beaten up.`; } },
    { label: 'Tell a teacher', fn: c => { stat('happy', 1); return `I reported ${c.b.first} the bully to a teacher.`; } },
    { label: 'Hand over the money', fn: c => { stat('happy', -5); return `I gave my lunch money to ${c.b.first} the bully.`; } } ] },
  { id: 'newkid', min: 6, max: 17, w: 2, setup: () => ({ p: makePerson({ type: 'friend', age: Math.max(5, S.age + rand(-1, 1)), rel: rand(55, 80) }) }),
    emoji: '👋', title: 'New Kid', text: c => `${c.p.first} ${c.p.last}, a new kid at school, wants to be your friend.`, options: [
    { label: 'Become friends', fn: c => { S.rels.push(c.p); stat('happy', 4); return `I became friends with ${c.p.first} ${c.p.last}.`; } },
    { label: 'Ignore them', fn: c => { karma(-1); return `I ignored ${c.p.first}, the new kid at school.`; } } ] },
  { id: 'sciencefair', min: 8, max: 15, emoji: '🔬', title: 'Science Fair', text: 'Your school is holding a science fair. What will you build?', options: [
    { label: 'A baking soda volcano', fn: () => sciFair(0.3) },
    { label: 'A homemade robot', fn: () => sciFair(0.5) },
    { label: 'Skip it', fn: () => 'I skipped the school science fair.' } ] },
  { id: 'petbeg', min: 6, max: 14, cond: () => !hasPet() && parents().length > 0, emoji: '🐶', title: 'Puppy Eyes', text: 'You really want a pet. Ask your parents?', options: [
    { label: 'Beg for a dog', fn: () => askPet('Dog') },
    { label: 'Beg for a cat', fn: () => askPet('Cat') },
    { label: 'Never mind', fn: () => null } ] },
  { id: 'chores', min: 7, max: 16, cond: () => parents().length > 0, emoji: '🧹', title: 'Chores', text: 'Your parents want you to clean your room.', options: [
    { label: 'Clean it', fn: () => { parentsAdj(4); return 'I cleaned my room without complaining.'; } },
    { label: 'Refuse', fn: () => { parentsAdj(-5); return 'I refused to clean my room.'; } },
    { label: 'Shove everything in the closet', fn: () => { parentsAdj(chance(0.5) ? 2 : -3); return 'I shoved all my mess into the closet.'; } } ] },
  { id: 'cheat', min: 10, max: 17, cond: () => S.edu.current === 'school', emoji: '📝', title: 'Test Answers', text: 'A classmate is offering you the answers to tomorrow\'s big test.', options: [
    { label: 'Take them', fn: () => { karma(-3); if (chance(0.3)) { stat('happy', -8); parentsAdj(-6); return 'I got caught cheating on a test and was suspended!'; } stat('happy', 3); return 'I used stolen answers to ace a test.'; } },
    { label: 'Refuse', fn: () => { stat('smarts', 1); return 'I refused to cheat on a test.'; } },
    { label: 'Report them', fn: () => { karma(3); return 'I reported a classmate for selling test answers.'; } } ] },
  { id: 'talent', min: 9, max: 18, cond: () => S.edu.current === 'school', emoji: '🎤', title: 'Talent Show', text: 'Your school is hosting a talent show. Want to perform?', options: [
    { label: 'Sing a song', fn: () => talent('sang') },
    { label: 'Dance', fn: () => talent('danced') },
    { label: 'Do magic tricks', fn: () => talent('performed magic tricks') },
    { label: 'No thanks', fn: () => null } ] },
  { id: 'pimple', min: 12, max: 18, emoji: '😖', title: 'Picture Day', text: 'You woke up with a giant pimple on school picture day.', options: [
    { label: 'Pop it', fn: () => { stat('looks', -2); return 'I popped a pimple on picture day. Big mistake.'; } },
    { label: 'Cover it up', fn: () => 'I covered up a pimple with makeup for picture day.' },
    { label: 'Embrace it', fn: () => { stat('happy', 2); return 'I proudly showed off my pimple on picture day.'; } } ] },

  /* ---------- Teens ---------- */
  { id: 'cigarette', min: 13, max: 25, emoji: '🚬', title: 'Peer Pressure', text: 'Some older kids are offering you a cigarette.', options: [
    { label: 'Try it', fn: () => { stat('health', -4); stat('happy', 1); if (chance(0.25)) S.flags.smoker = true; return 'I smoked a cigarette for the first time.'; } },
    { label: 'Decline', fn: () => { stat('health', 1); return 'I turned down a cigarette.'; } } ] },
  { id: 'party', min: 14, max: 28, emoji: '🎉', title: 'Party Invite', text: 'You\'ve been invited to a wild party this weekend.', options: [
    { label: 'Go', fn: () => {
        if (chance(0.15)) { stat('health', -5); return 'I went to a party, drank too much and threw up everywhere.'; }
        if (chance(0.2)) { const f = makePerson({ type: 'friend', age: Math.max(13, S.age + rand(-2, 2)) }); S.rels.push(f); stat('happy', 6); return `I went to a party and made a new friend, ${f.first} ${f.last}.`; }
        stat('happy', 6); return 'I went to a party and had an amazing time.'; } },
    { label: 'Stay home and study', fn: () => { stat('smarts', 2); return 'I skipped a party to stay home and study.'; } } ] },
  { id: 'crush', min: 14, max: 17, cond: () => !getPartner(), emoji: '💌', title: 'Secret Admirer',
    setup: () => ({ p: makePerson({ type: 'partner', age: clamp(S.age + rand(-1, 1), 14, 17), gender: chance(0.75) ? opposite(S.gender) : S.gender, rel: rand(55, 80) }) }),
    text: c => `${c.p.first} ${c.p.last} (${c.p.age}) from school asked you out!`, options: [
    { label: 'Say yes', fn: c => { S.rels.push(c.p); stat('happy', 8); return `I started dating ${c.p.first} ${c.p.last}.`; } },
    { label: 'Turn them down', fn: c => `I turned down ${c.p.first}, who asked me out.` } ] },
  { id: 'sneakout', min: 13, max: 17, cond: () => parents().length > 0, emoji: '🌙', title: 'Midnight Adventure', text: 'Your friends want you to sneak out tonight.', options: [
    { label: 'Sneak out', fn: () => { if (chance(0.35)) { parentsAdj(-10); stat('happy', -3); return 'I snuck out at night and my parents caught me. I\'m grounded!'; } stat('happy', 7); return 'I snuck out with friends and had the best night ever.'; } },
    { label: 'Stay in bed', fn: () => 'I decided not to sneak out with my friends.' } ] },

  /* ---------- Adulthood ---------- */
  { id: 'found', min: 6, max: 90, emoji: '💵', title: 'Lucky Find', setup: () => ({ amt: S.age < 16 ? 20 : rand(2, 20) * 10 }),
    text: c => `You found ${fmt(c.amt)} lying on the sidewalk.`, options: [
    { label: 'Keep it', fn: c => { S.money += c.amt; karma(-1); stat('happy', 3); return `I found ${fmt(c.amt)} on the sidewalk and kept it.`; } },
    { label: 'Turn it in', fn: c => { karma(3); return `I found ${fmt(c.amt)} on the sidewalk and turned it in.`; } } ] },
  { id: 'wallet', min: 16, max: 90, emoji: '👛', title: 'Lost Wallet', setup: () => ({ amt: rand(5, 60) * 10 }),
    text: c => `You found a wallet with ${fmt(c.amt)} inside and the owner's ID.`, options: [
    { label: 'Keep the cash', fn: c => { S.money += c.amt; karma(-4); return `I found a wallet and kept the ${fmt(c.amt)} inside.`; } },
    { label: 'Return it', fn: c => { karma(4); stat('happy', 3); if (chance(0.4)) { const r = rand(2, 20) * 10; S.money += r; return `I returned a lost wallet and the grateful owner gave me a ${fmt(r)} reward!`; } return 'I returned a lost wallet to its owner.'; } } ] },
  { id: 'beggar', min: 16, max: 90, emoji: '🥺', title: 'Spare Change?', text: 'A homeless person asks if you can spare some money.', options: [
    { label: 'Give $20', cond: () => S.money >= 20, fn: () => { S.money -= 20; karma(3); stat('happy', 3); return 'I gave $20 to a homeless person.'; } },
    { label: 'Ignore them', fn: () => 'I ignored a homeless person asking for change.' },
    { label: 'Tell them to get a job', fn: () => { karma(-4); return 'I told a homeless person to get a job.'; } } ] },
  { id: 'crypto', min: 18, max: 70, emoji: '🪙', title: 'Hot Tip', setup: () => ({ f: pick(S.rels.filter(r => r.alive && r.type === 'friend')) || makePerson({ age: S.age }) }),
    text: c => `${c.f.first} says a new cryptocurrency called ${pick(['MoonToken','DogeCoin2','HyperChain','BananaCash','QuantumBit'])} is about to explode. Invest?`, options: [
    { label: 'Invest $1,000', cond: () => S.money >= 1000, fn: () => invest(1000) },
    { label: 'Invest $10,000', cond: () => S.money >= 10000, fn: () => invest(10000) },
    { label: 'Pass', fn: () => 'I passed on a risky crypto investment.' } ] },
  { id: 'carbreak', min: 16, max: 90, cond: () => S.assets.some(a => a.kind === 'car'), setup: () => ({ car: pick(S.assets.filter(a => a.kind === 'car')) }),
    emoji: '🔧', title: 'Car Trouble', text: c => `Your ${c.car.name} broke down on the highway.`, options: [
    { label: 'Pay a mechanic ($800)', fn: c => { S.money -= 800; return `I paid $800 to fix my ${c.car.name}.`; } },
    { label: 'Fix it yourself', fn: c => { if (chance(0.4 + S.stats.smarts / 250)) { stat('happy', 4); return `I fixed my ${c.car.name} myself!`; } c.car.value = Math.round(c.car.value * 0.6); stat('happy', -4); return `I tried to fix my ${c.car.name} myself and made it worse.`; } } ] },
  { id: 'credit', min: 18, max: 65, cond: () => S.job && !S.job.pt, emoji: '😤', title: 'Office Politics', text: 'A coworker took credit for your work in a big meeting.', options: [
    { label: 'Confront them', fn: () => { if (chance(0.5)) { S.job.perf = clamp(S.job.perf + 8); return 'I confronted a coworker who stole credit for my work, and my boss took my side.'; } S.job.perf = clamp(S.job.perf - 5); return 'I confronted a credit-stealing coworker and it backfired.'; } },
    { label: 'Report it to the boss', fn: () => { S.job.perf = clamp(S.job.perf + rand(-3, 6)); return 'I reported a coworker for stealing credit for my work.'; } },
    { label: 'Let it go', fn: () => { stat('happy', -4); return 'I let a coworker take credit for my work.'; } } ] },
  { id: 'bribe', min: 20, max: 65, cond: () => S.job && !S.job.pt, emoji: '💼', title: 'Under the Table', text: 'A shady client offers you a $5,000 bribe to bend the rules.', options: [
    { label: 'Accept', fn: () => { karma(-6); if (chance(0.25)) { return goToJail(rand(1, 3), 'Bribery'); } S.money += 5000; return 'I accepted a $5,000 bribe at work.'; } },
    { label: 'Decline', fn: () => { karma(4); S.job.perf = clamp(S.job.perf + 2); return 'I declined a bribe at work.'; } } ] },
  { id: 'mugged', min: 16, max: 90, emoji: '🔪', title: 'Mugging', text: 'A mugger corners you in an alley and demands your wallet.', options: [
    { label: 'Hand it over', fn: () => { const l = Math.min(Math.max(0, S.money), rand(20, 400)); S.money -= l; stat('happy', -5); return l ? `I was mugged and lost ${fmt(l)}.` : 'I was mugged, but I had nothing worth stealing.'; } },
    { label: 'Fight back', fn: () => { if (chance(0.4 + (S.stats.health - 50) / 200)) { stat('happy', 6); return 'A mugger tried to rob me, but I fought them off!'; } stat('health', -15); return 'I fought a mugger and ended up in the hospital.'; } },
    { label: 'Run!', fn: () => chance(0.6) ? 'I outran a mugger.' : (stat('health', -8), 'I tried to run from a mugger but tripped and got hurt.') } ] },
  { id: 'jury', min: 18, max: 75, emoji: '⚖️', title: 'Jury Duty', text: 'You\'ve been summoned for jury duty.', options: [
    { label: 'Serve', fn: () => { karma(2); stat('smarts', 1); return 'I served on a jury.'; } },
    { label: 'Make up an excuse', fn: () => { karma(-1); return 'I made up an excuse to get out of jury duty.'; } } ] },
  { id: 'raffle', auto: true, min: 8, max: 95, w: 0.6, fn: () => { const a = rand(5, 200) * 10; S.money += a; stat('happy', 4); return `I won ${fmt(a)} in a raffle!`; } },
  { id: 'cold', auto: true, min: 1, max: 100, w: 0.8, fn: () => { if (!S.diseases.includes('Common Cold')) { S.diseases.push('Common Cold'); return 'I caught a cold.'; } return null; } },
  { id: 'distant', auto: true, min: 18, max: 90, w: 0.15, once: true, fn: () => { const a = rand(5, 100) * 1000; S.money += a; return `A distant relative I never met died and left me ${fmt(a)}!`; } },
  { id: 'reunion', min: 28, max: 60, once: true, emoji: '🏫', title: 'Class Reunion', text: 'You\'ve been invited to your high school reunion.', options: [
    { label: 'Go', fn: () => { if (S.job && S.job.salary > 80000 || S.money > 200000) { stat('happy', 8); return 'I went to my high school reunion and impressed everyone.'; } if (chance(0.5)) { stat('happy', 4); return 'I went to my high school reunion and caught up with old friends.'; } stat('happy', -4); return 'I went to my high school reunion. It was awkward.'; } },
    { label: 'Skip it', fn: () => 'I skipped my high school reunion.' } ] },
  { id: 'marathon', min: 18, max: 60, emoji: '🏃', title: 'Marathon', text: 'A friend challenges you to run a marathon with them.', options: [
    { label: 'Train and run it', fn: () => { if (chance(0.15)) { stat('health', -8); return 'I tried to run a marathon and injured my knee.'; } stat('health', 8); stat('happy', 5); return 'I trained hard and finished a marathon!'; } },
    { label: 'No way', fn: () => 'I declined to run a marathon.' } ] },
  { id: 'neighbor', min: 18, max: 90, emoji: '🔊', title: 'Noisy Neighbors', text: 'Your neighbors have been blasting music every night.', options: [
    { label: 'Ask them politely', fn: () => chance(0.6) ? (stat('happy', 3), 'I politely asked my neighbors to keep it down, and they did.') : (stat('happy', -3), 'I asked my neighbors to keep it down. They didn\'t.') },
    { label: 'Call the police', fn: () => { karma(-1); return 'I called the police on my noisy neighbors.'; } },
    { label: 'Blast music back', fn: () => { stat('happy', 3); karma(-1); return 'I blasted my own music back at my noisy neighbors.'; } } ] },
  { id: 'charity', min: 20, max: 95, cond: () => S.money > 5000, emoji: '🎗️', title: 'Charity Drive', text: 'A local charity is asking for donations.', options: [
    { label: 'Donate $1,000', fn: () => { S.money -= 1000; karma(6); stat('happy', 5); return 'I donated $1,000 to charity.'; } },
    { label: 'Donate $100', cond: () => S.money >= 100, fn: () => { S.money -= 100; karma(2); stat('happy', 2); return 'I donated $100 to charity.'; } },
    { label: 'Decline', fn: () => 'I declined to donate to charity.' } ] },
  { id: 'audit', min: 25, max: 75, cond: () => S.money > 50000, emoji: '🧾', title: 'Tax Audit', text: 'The tax office has selected you for an audit.', options: [
    { label: 'Cooperate', fn: () => { const f = Math.round(S.money * rand(1, 5) / 100); S.money -= f; return `I was audited and had to pay ${fmt(f)} in back taxes.`; } },
    { label: 'Hire an accountant ($2,000)', fn: () => { S.money -= 2000; if (chance(0.7)) return 'My accountant got me through a tax audit with no penalties.'; const f = Math.round(S.money * 0.04); S.money -= f; return `Despite hiring an accountant, I paid ${fmt(f)} in back taxes.`; } } ] },
  { id: 'midlife', min: 40, max: 55, once: true, emoji: '🤯', title: 'Midlife Crisis', text: 'You\'re having a midlife crisis.', options: [
    { label: 'Buy a sports car', cond: () => S.money >= 90000, fn: () => { const p = rand(80, 90) * 1000; S.money -= p; S.assets.push({ id: S.nextId++, kind: 'car', icon: '🏎️', name: `${pick(CAR_BRANDS)} Sports Car`, value: p, paid: p, year: S.age }); stat('happy', 10); return `I bought a sports car for ${fmt(p)} during my midlife crisis.`; } },
    { label: 'Get a tattoo', fn: () => { S.money -= 200; stat('happy', 4); return 'I got a tattoo during my midlife crisis.'; } },
    { label: 'Take up a new hobby', fn: () => { stat('happy', 5); stat('smarts', 2); return `I took up ${pick(['pottery','guitar','rock climbing','birdwatching','woodworking'])} during my midlife crisis.`; } } ] },
  { id: 'stray', min: 8, max: 85, cond: () => !hasPet(), emoji: '🐱', title: 'A New Friend?', text: 'A stray cat has been following you home every day.', options: [
    { label: 'Adopt it', fn: () => { const p = addPet('Cat'); return `I adopted a stray cat and named it ${p.first}.`; } },
    { label: 'Shoo it away', fn: () => { karma(-1); return 'I shooed away a stray cat.'; } } ] },
  { id: 'flirt', min: 18, max: 65, cond: () => getPartner() && S.job, emoji: '😏', title: 'Temptation', setup: () => ({ p: getPartner() }),
    text: c => `An attractive coworker has been flirting with you. You're with ${c.p.first}.`, options: [
    { label: 'Flirt back', fn: c => { if (chance(0.35)) { relAdj(c.p, -30); if (c.p.rel < 30) return breakUp(c.p, true); return `${c.p.first} found out I was flirting with a coworker. They're furious.`; } stat('happy', 3); return 'I flirted with a coworker.'; } },
    { label: 'Shut it down', fn: c => { relAdj(c.p, 4); karma(2); return 'I shut down a flirty coworker.'; } } ] },
  { id: 'anniv', min: 16, max: 95, cond: () => !!getPartner(), setup: () => ({ p: getPartner() }), emoji: '💔', title: 'Forgotten Anniversary',
    text: c => `${c.p.first} is upset that you forgot your anniversary.`, options: [
    { label: 'Apologize with a gift ($200)', fn: c => { S.money -= 200; relAdj(c.p, 8); return `I apologized to ${c.p.first} with a gift for forgetting our anniversary.`; } },
    { label: 'Argue', fn: c => { relAdj(c.p, -10); return `I argued with ${c.p.first} about our anniversary.`; } },
    { label: 'Say sorry', fn: c => { relAdj(c.p, 2); return `I apologized to ${c.p.first} for forgetting our anniversary.`; } } ] },
  { id: 'kidtrouble', min: 22, max: 80, cond: () => kids().some(k => k.age >= 6 && k.age <= 17), setup: () => ({ k: pick(kids().filter(k => k.age >= 6 && k.age <= 17)) }),
    emoji: '🏫', title: 'Call from School', text: c => `Your ${relLabel(c.k).toLowerCase()} ${c.k.first} got in trouble at school for ${pick(['fighting','skipping class','cheating','talking back to a teacher'])}.`, options: [
    { label: 'Ground them', fn: c => { relAdj(c.k, -6); return `I grounded my ${relLabel(c.k).toLowerCase()} ${c.k.first}.`; } },
    { label: 'Talk it out', fn: c => { relAdj(c.k, 5); return `I had a heart-to-heart with ${c.k.first} about their behavior.`; } },
    { label: 'Ignore it', fn: c => { relAdj(c.k, 1); karma(-1); return `I ignored a call from ${c.k.first}'s school.`; } } ] },
  { id: 'grandkid', auto: true, min: 40, max: 100, cond: () => kids().some(k => k.age >= 22 && k.age <= 45), fn: () => {
      const k = pick(kids().filter(k => k.age >= 22 && k.age <= 45)); S.flags.grandkids = (S.flags.grandkids || 0) + 1; stat('happy', 6);
      return `My ${relLabel(k).toLowerCase()} ${k.first} had a baby! I'm a grandparent.`; } },
  { id: 'skydive', min: 18, max: 70, emoji: '🪂', title: 'Skydiving', text: 'Your friend invites you to go skydiving.', options: [
    { label: 'Jump!', fn: () => { if (chance(0.005)) { die('a skydiving accident'); return 'My parachute failed to open...'; } stat('happy', 10); return 'I went skydiving. What a rush!'; } },
    { label: 'No thanks', fn: () => 'I chickened out of skydiving.' } ] },
  { id: 'scam', min: 60, max: 100, emoji: '☎️', title: 'Phone Call', text: 'A caller says your grandchild is in jail and needs $2,000 for bail right now.', options: [
    { label: 'Send the money', fn: () => { S.money -= 2000; stat('happy', -6); return 'I fell for a phone scam and lost $2,000.'; } },
    { label: 'Hang up', fn: () => { stat('smarts', 1); return 'I hung up on a phone scammer.'; } } ] },
  { id: 'hobby', min: 62, max: 100, emoji: '🌻', title: 'Golden Years', text: 'You have a lot of free time these days. How will you spend it?', options: [
    { label: 'Gardening', fn: () => { stat('happy', 5); stat('health', 2); return 'I took up gardening.'; } },
    { label: 'Bingo night', fn: () => { stat('happy', 5); if (chance(0.2)) { const a = rand(5, 50) * 10; S.money += a; return `I won ${fmt(a)} at bingo night!`; } return 'I started going to bingo night.'; } },
    { label: 'Crossword puzzles', fn: () => { stat('smarts', 4); return 'I started doing crossword puzzles every morning.'; } } ] },
  { id: 'fall', min: 70, max: 120, emoji: '🤕', title: 'Slip and Fall', text: 'You slipped on some ice and hurt your hip.', options: [
    { label: 'Go to the hospital ($1,500)', fn: () => { S.money -= 1500; stat('health', -2); return 'I slipped and fell, and went to the hospital to get checked out.'; } },
    { label: 'Walk it off', fn: () => { stat('health', -rand(6, 14)); return 'I slipped and fell, and tried to walk it off.'; } } ] }
];

const PRISON_EVENTS = [
  { id: 'p_food', emoji: '🍲', title: 'Cafeteria Trouble', text: 'An inmate demands that you hand over your lunch tray.', options: [
    { label: 'Fight them', fn: () => { if (chance(0.5)) { stat('happy', 5); return 'I fought an inmate who tried to take my food, and won. Nobody messes with me now.'; } stat('health', -10); return 'I fought an inmate over food and lost badly.'; } },
    { label: 'Give it up', fn: () => { stat('happy', -5); stat('health', -2); return 'I gave my food to a bullying inmate.'; } },
    { label: 'Tell a guard', fn: () => { stat('happy', -2); return 'I told a guard about an inmate who threatened me.'; } } ] },
  { id: 'p_job', emoji: '🧑‍🍳', title: 'Prison Job', text: 'The warden offers you a job in the prison kitchen.', options: [
    { label: 'Accept', fn: () => { S.money += 300; stat('happy', 2); return 'I worked in the prison kitchen and earned a little money.'; } },
    { label: 'Decline', fn: () => 'I declined a prison job.' } ] },
  { id: 'p_cellmate', emoji: '🛏️', title: 'New Cellmate', setup: () => ({ p: makePerson({ type: 'friend', age: S.age + rand(-8, 10), gender: S.gender }) }),
    text: c => `You have a new cellmate: ${c.p.first} ${c.p.last}.`, options: [
    { label: 'Befriend them', fn: c => { S.rels.push(c.p); stat('happy', 3); return `I befriended my cellmate, ${c.p.first} ${c.p.last}.`; } },
    { label: 'Keep to yourself', fn: () => 'I kept to myself around my new cellmate.' } ] }
];

/* ---------- event helper functions ---------- */
function sciFair(bonus) {
  if (chance(bonus + S.stats.smarts / 250)) { stat('smarts', 3); stat('happy', 6); return 'I won first place at the school science fair!'; }
  stat('smarts', 1); return 'I entered the school science fair but didn\'t place.';
}
function talent(what) {
  const score = (S.stats.looks + S.stats.happy) / 250 + Math.random() * 0.4;
  if (score > 0.75) { stat('happy', 8); return `I ${what} at the school talent show and won!`; }
  if (score < 0.4) { stat('happy', -6); return `I ${what} at the school talent show and got booed off stage.`; }
  stat('happy', 2); return `I ${what} at the school talent show. The crowd politely clapped.`;
}
function askPet(species) {
  const avg = parents().reduce((s, p) => s + p.rel, 0) / Math.max(1, parents().length);
  if (chance(avg / 160)) { const p = addPet(species); stat('happy', 10); return `My parents got me a ${species.toLowerCase()}! I named it ${p.first}.`; }
  stat('happy', -3); return `I begged my parents for a ${species.toLowerCase()}, but they said no.`;
}
function invest(amt) {
  S.money -= amt;
  const r = Math.random();
  let mult = r < 0.45 ? 0 : r < 0.75 ? 0.5 + Math.random() : r < 0.95 ? 2 + Math.random() * 2 : 8;
  const back = Math.round(amt * mult);
  S.money += back;
  if (back > amt) { stat('happy', 8); return `I invested ${fmt(amt)} in crypto and cashed out ${fmt(back)}!`; }
  stat('happy', -6); return back ? `I invested ${fmt(amt)} in crypto and only got ${fmt(back)} back.` : `I invested ${fmt(amt)} in crypto and lost it all.`;
}
