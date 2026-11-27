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

/* ================= Country-specific school life ================= */
const inTag = t => inSchool() && schoolTag(t);
EVENTS.push(
  { id: 'uniform', min: 6, max: 17, cond: () => inTag('uniform'), emoji: '👔', title: 'Uniform Check', text: 'A teacher says your school uniform is breaking the rules.', options: [
    { label: 'Fix it right away', fn: () => { stat('happy', -1); return 'I fixed my uniform after a teacher told me off.'; } },
    { label: 'Argue it looks fine', fn: () => chance(0.4) ? 'I argued with a teacher about my uniform and won!' : (stat('happy', -4), 'I argued about my uniform and got detention.') },
    { label: 'Customize it even more', fn: () => { stat('happy', 3); stat('looks', 1); return 'I customized my school uniform even more. Rebel.'; } } ] },
  { id: 'cram', min: 10, max: 17, cond: () => inTag('cram'), emoji: '📚', title: 'Cram School', text: () => `Your parents want to enroll you in ${{ Japan: 'juku', 'South Korea': 'a hagwon', China: 'after-school tutoring', India: 'a coaching center', Turkey: 'a dershane', Egypt: 'private lessons' }[S.country] || 'cram school'} every evening.`, options: [
    { label: 'Go every night', fn: () => { stat('smarts', rand(3, 6)); stat('happy', -5); parentsAdj(4); return 'I studied at cram school every night.'; } },
    { label: 'Go, but skip sometimes', fn: () => { stat('smarts', rand(1, 3)); return 'I went to cram school, but skipped now and then.'; } },
    { label: 'Refuse', fn: () => { parentsAdj(-6); stat('happy', 3); return 'I refused to go to cram school.'; } } ] },
  { id: 'prom', min: 16, max: 17, cond: () => inTag('prom'), once: true, emoji: '🪩', title: () => S.country === 'South Africa' ? 'Matric Dance' : S.country === 'Poland' ? 'Studniówka' : 'Prom', text: () => `${S.country === 'South Africa' ? 'The matric dance' : S.country === 'Poland' ? 'The studniówka ball' : 'Prom'} is coming up. Who will you go with?`, options: [
    { label: 'Ask my crush', fn: () => { if (chance(0.3 + S.stats.looks / 200)) { const p = makePerson({ type: 'partner', age: S.age, gender: chance(0.75) ? opposite(S.gender) : S.gender }); if (!getPartner()) { S.rels.push(p); stat('happy', 10); return `I went to the dance with ${nm(p)} and we started dating!`; } stat('happy', 8); return 'I went to the dance with my crush. Magical.'; } stat('happy', -6); return 'My crush turned me down for the dance.'; } },
    { label: 'Go with friends', fn: () => { stat('happy', 6); return 'I went to the school dance with my friends and had a blast.'; } },
    { label: 'Skip it', fn: () => 'I skipped the school dance.' } ] },
  { id: 'spelling', min: 8, max: 13, cond: () => inTag('spelling'), emoji: '🐝', title: 'Spelling Bee', text: 'You made it to the final round of the spelling bee. Your word is "onomatopoeia".', options: [
    { label: 'O-N-O-M-A-T-O-P-O-E-I-A', fn: () => { stat('smarts', 3); stat('happy', 8); return 'I won the school spelling bee!'; } },
    { label: 'O-N-O-M-A-T-O-P-E-I-A', fn: () => { stat('happy', -3); return 'I misspelled "onomatopoeia" in the spelling bee final.'; } } ] },
  { id: 'quince', min: 15, max: 15, once: true, cond: () => S.gender === 'female' && countryOf().school.tags.includes('quince'), emoji: '👑', title: 'Quinceañera', text: 'Your family wants to throw you a big quinceañera.', options: [
    { label: 'A huge party!', fn: () => { stat('happy', 12); parentsAdj(5); return 'I celebrated my quinceañera with a huge party, a beautiful dress and a waltz with my father.'; } },
    { label: 'Something small', fn: () => { stat('happy', 5); return 'I had a small, sweet quinceañera with close family.'; } },
    { label: 'Take a trip instead', fn: () => { stat('happy', 8); return 'Instead of a quinceañera, my family took me on a trip.'; } } ] },
  { id: 'carnival', min: 4, max: 90, cond: () => S.country === 'Brazil', emoji: '🎭', title: 'Carnaval', text: 'Carnaval is here! The whole city is partying.', options: [
    { label: 'Join a samba school parade', fn: () => { stat('happy', 10); stat('health', 2); return 'I danced in a samba school parade at Carnaval!'; } },
    { label: 'Party in the street blocos', fn: () => { stat('happy', 8); if (chance(0.15)) { stat('health', -4); return 'I partied too hard at a Carnaval bloco.'; } return 'I partied at the street blocos during Carnaval.'; } },
    { label: 'Stay home', fn: () => 'I stayed home during Carnaval.' } ] },
  { id: 'service', min: 19, max: 26, once: true, cond: () => S.country === 'South Korea' && S.gender === 'male' && S.jail === 0, emoji: '🪖', title: 'Military Service', text: 'You\'ve received your notice for mandatory military service (about 18 months).', options: [
    { label: 'Serve', fn: () => { stat('health', 8); stat('happy', -6); stat('smarts', 1); S.flags.served = true; return 'I completed my mandatory military service.'; } },
    { label: 'Dodge the draft', fn: () => { if (chance(0.6)) return goToJail(rand(1, 2), 'Draft Evasion'); karma(-4); return 'I dodged my military service and got away with it... for now.'; } } ] },
  { id: 'cleaning', min: 6, max: 17, cond: () => inTag('cleaning'), emoji: '🧽', title: 'Cleaning Duty', text: 'It\'s your turn for o-soji, cleaning the classroom after school.', options: [
    { label: 'Scrub it spotless', fn: () => { karma(2); return 'I scrubbed the classroom spotless during cleaning duty.'; } },
    { label: 'Sweep dust into a corner', fn: () => chance(0.5) ? 'I did the bare minimum on cleaning duty.' : (stat('happy', -3), 'My teacher caught me slacking on cleaning duty.') } ] },
  { id: 'strike', min: 6, max: 17, cond: () => inTag('strike'), emoji: '🪧', title: 'Grève!', text: 'The teachers are on strike today. No school!', options: [
    { label: 'Sleep in', fn: () => { stat('happy', 4); return 'The teachers went on strike, so I slept in.'; } },
    { label: 'Join the protest march', fn: () => { stat('happy', 3); karma(1); return 'I marched alongside the striking teachers.'; } },
    { label: 'Study at home anyway', fn: () => { stat('smarts', 2); return 'I studied at home during the teachers\' strike.'; } } ] },
  { id: 'schoolies', min: 17, max: 18, once: true, cond: () => schoolTag('schoolies'), emoji: '🏄', title: 'Schoolies Week', text: 'Your mates are heading to the coast for schoolies week after exams.', options: [
    { label: 'Go!', fn: () => { stat('happy', 10); if (chance(0.15)) { stat('health', -5); return 'I went to schoolies week and got badly sunburned.'; } return 'I celebrated finishing school at schoolies week.'; } },
    { label: 'Stay home', fn: () => 'I skipped schoolies week.' } ] },
  { id: 'transition', min: 15, max: 16, once: true, cond: () => inTag('transition'), emoji: '🧭', title: 'Transition Year', text: 'Do you want to do Transition Year, a year of work experience and projects?', options: [
    { label: 'Yes', fn: () => { stat('happy', 6); stat('smarts', 2); return 'I did Transition Year, with work experience and a mini company project.'; } },
    { label: 'Skip straight to the Leaving Cert', fn: () => { stat('smarts', 1); return 'I skipped Transition Year.'; } } ] },
  { id: 'lastbell', min: 17, max: 17, once: true, cond: () => inTag('lastbell'), emoji: '🔔', title: 'Last Bell', text: 'It\'s the Last Bell ceremony, your final day of school before exams.', options: [
    { label: 'Give a speech', fn: () => { stat('happy', 6); return 'I gave a speech at the Last Bell ceremony.'; } },
    { label: 'Ring the bell', fn: () => { stat('happy', 5); return 'I got to ring the bell at the Last Bell ceremony.'; } } ] },
  { id: 'studenten', auto: true, min: 18, max: 18, cond: () => schoolTag('studenten') && S.edu.level >= 1, fn: () => { stat('happy', 8); return 'I celebrated studenten, running out of school in my white cap and riding through the city on a decorated truck.'; } },
  { id: 'sportsday', min: 5, max: 15, cond: () => inTag('sportsday'), emoji: '🏅', title: 'Sports Day', text: 'It\'s sports day. Which race will you enter?', options: [
    { label: 'Sack race', fn: () => chance(0.4 + S.stats.health / 300) ? (stat('happy', 6), 'I won the sack race on sports day!') : 'I fell over in the sack race.' },
    { label: 'Egg and spoon race', fn: () => chance(0.5) ? (stat('happy', 5), 'I won the egg and spoon race!') : 'I dropped my egg in the egg and spoon race.' },
    { label: '100m sprint', fn: () => chance(S.stats.health / 150) ? (stat('happy', 8), 'I won the 100m sprint on sports day!') : 'I came last in the 100m sprint.' } ] },
  { id: 'bike', min: 6, max: 17, cond: () => inTag('bike'), emoji: '🚲', title: 'Storm Ride', text: 'There\'s a fierce headwind and pouring rain on your bike ride to school.', options: [
    { label: 'Push through it', fn: () => { stat('health', 3); return 'I biked to school through a storm.'; } },
    { label: 'Ask for a ride', fn: () => { parentsAdj(-1); return 'I begged my parents for a ride to school in the rain.'; } } ] }
);

/* ================= More general events ================= */
EVENTS.push(
  { id: 'tooth', min: 5, max: 8, once: true, emoji: '🦷', title: 'Wiggly Tooth', text: 'Your front tooth fell out!', options: [
    { label: 'Put it under my pillow', fn: () => { const a = rand(1, 5); S.money += a; stat('happy', 4); return `The tooth fairy left me ${fmt(a)}!`; } },
    { label: 'Keep it in a jar', fn: () => 'I kept my baby tooth in a jar.' } ] },
  { id: 'imaginary', min: 3, max: 7, once: true, emoji: '🦄', title: 'Imaginary Friend', text: 'You\'ve made an imaginary friend. What are they?', options: [
    { label: 'A talking dragon', fn: () => { stat('happy', 4); return 'My imaginary friend is a talking dragon named Sparky.'; } },
    { label: 'A secret agent', fn: () => { stat('smarts', 2); return 'My imaginary friend is a secret agent.'; } },
    { label: 'I don\'t need one', fn: () => 'I decided I didn\'t need an imaginary friend.' } ] },
  { id: 'babysitter', min: 3, max: 9, cond: () => parents().length > 0, emoji: '😬', title: 'Mean Babysitter', text: 'Your new babysitter is really mean to you.', options: [
    { label: 'Tell my parents', fn: () => { parentsAdj(3); return 'I told my parents about my mean babysitter. They fired her.'; } },
    { label: 'Prank her', fn: () => { stat('happy', 5); parentsAdj(-2); return 'I put a whoopee cushion on my babysitter\'s chair.'; } },
    { label: 'Behave', fn: () => 'I behaved for my mean babysitter.' } ] },
  { id: 'birthday', min: 5, max: 13, emoji: '🎂', title: 'Birthday Party', text: 'Your parents are planning your birthday party.', options: [
    { label: 'Invite the whole class', fn: () => { stat('happy', 6); if (chance(0.5)) { const f = makePerson({ type: 'friend', age: S.age }); S.rels.push(f); return `I invited my whole class to my birthday party and became friends with ${nm(f)}.`; } return 'I invited my whole class to my birthday party.'; } },
    { label: 'Just a few friends', fn: () => { stat('happy', 4); S.rels.filter(r => r.alive && r.type === 'friend').forEach(r => relAdj(r, 4)); return 'I had a small birthday party with my best friends.'; } },
    { label: 'No party', fn: () => 'I didn\'t want a birthday party this year.' } ] },
  { id: 'sports', min: 8, max: 18, emoji: '⚽', title: 'Team Tryouts', text: () => `Tryouts for the ${pick(['soccer', 'basketball', 'volleyball', 'swim', 'track', 'cricket', 'baseball'])} team are this week.`, options: [
    { label: 'Try out', fn: () => chance(0.3 + S.stats.health / 200) ? (stat('happy', 8), stat('health', 4), 'I made the team!') : (stat('happy', -4), 'I tried out for the team but didn\'t make it.') },
    { label: 'No thanks', fn: () => 'I skipped sports tryouts.' } ] },
  { id: 'debate', min: 12, max: 18, cond: () => inSchool(), emoji: '🎙️', title: 'Debate Club', text: 'The debate club wants you to join.', options: [
    { label: 'Join', fn: () => { stat('smarts', 3); return 'I joined the debate club.'; } },
    { label: 'Not for me', fn: () => 'I passed on the debate club.' } ] },
  { id: 'videogame', min: 8, max: 30, emoji: '🎮', title: 'New Game', text: 'The game everyone\'s talking about just came out.', options: [
    { label: 'Play all night', fn: () => { stat('happy', 6); stat('smarts', -1); stat('health', -1); return 'I stayed up all night playing a new video game.'; } },
    { label: 'Play a little', fn: () => { stat('happy', 3); return 'I played the new video game for a bit.'; } },
    { label: 'Skip it', fn: () => 'I skipped the new video game.' } ] },
  { id: 'haunted', min: 10, max: 40, emoji: '🏚️', title: 'Haunted House', text: 'Your friends dare you to spend the night in an abandoned "haunted" house.', options: [
    { label: 'Accept the dare', fn: () => chance(0.7) ? (stat('happy', 6), 'I spent the night in a haunted house. Nothing happened... I think.') : (stat('happy', -6), 'I spent the night in a haunted house and heard footsteps. I haven\'t slept since.') },
    { label: 'No way', fn: () => 'I chickened out of a night in a haunted house.' } ] },
  { id: 'viral', min: 13, max: 45, emoji: '📱', title: 'Gone Viral', text: 'A video you posted is going viral!', options: [
    { label: 'Ride the fame', fn: () => { stat('happy', 8); const m = rand(1, 50) * 100; S.money += m; return `My video went viral and I made ${fmt(m)} from sponsors.`; } },
    { label: 'Delete it', fn: () => 'I deleted my viral video.' } ] },
  { id: 'firstkiss', min: 13, max: 17, once: true, cond: () => !!getPartner(), setup: () => ({ p: getPartner() }), emoji: '💋', title: 'First Kiss', text: c => `${c.p.first} is leaning in for a kiss.`, options: [
    { label: 'Kiss them', fn: c => { relAdj(c.p, 10); stat('happy', 8); return `I had my first kiss with ${c.p.first}.`; } },
    { label: 'Panic and run', fn: c => { relAdj(c.p, -8); return `${c.p.first} tried to kiss me and I panicked.`; } } ] },
  { id: 'tattoo', min: 18, max: 40, emoji: '🖋️', title: 'Tattoo Dare', text: 'Your friends dare you to get a tattoo tonight.', options: [
    { label: 'Face tattoo', fn: () => { stat('looks', -8); stat('happy', 3); return 'I got a face tattoo on a dare.'; } },
    { label: 'Small tattoo', fn: () => { S.money -= 100; stat('happy', 3); return `I got a small ${pick(['star', 'rose', 'anchor', 'butterfly', 'lightning bolt'])} tattoo.`; } },
    { label: 'Pass', fn: () => 'I passed on getting a tattoo.' } ] },
  { id: 'roommate', min: 18, max: 30, emoji: '🧦', title: 'Messy Roommate', text: 'Your roommate never cleans up after themselves.', options: [
    { label: 'Have a chat', fn: () => chance(0.6) ? 'I talked to my roommate and they started cleaning up.' : (stat('happy', -3), 'I talked to my roommate. Nothing changed.') },
    { label: 'Leave passive-aggressive notes', fn: () => { stat('happy', 2); return 'I left passive-aggressive sticky notes for my roommate.'; } },
    { label: 'Clean it myself', fn: () => { stat('happy', -2); karma(1); return 'I cleaned up after my messy roommate.'; } } ] },
  { id: 'headhunter', min: 22, max: 60, cond: () => S.job && !S.job.pt, emoji: '🎯', title: 'Headhunter', setup: () => ({ co: pick((CAREER[S.job.career].co || DEFAULT_CO).filter(c => c !== S.job.company)) || 'a rival firm', bump: rand(10, 30) }),
    text: c => `A recruiter from ${c.co} offers you the same role for ${c.bump}% more pay.`, options: [
    { label: 'Accept', fn: c => { S.job.company = c.co; S.job.salary = Math.round(S.job.salary * (1 + c.bump / 100)); S.job.perf = 50; S.job.years = 0; stat('happy', 6); return `I took a job at ${c.co} for ${c.bump}% more money.`; } },
    { label: 'Use it to ask for a raise', fn: c => { if (chance(0.5)) { S.job.salary = Math.round(S.job.salary * (1 + c.bump / 200)); return `I used a competing offer to get a ${Math.round(c.bump / 2)}% raise.`; } S.job.perf = clamp(S.job.perf - 6); return 'My boss called my bluff on a competing offer.'; } },
    { label: 'Decline', fn: () => 'I turned down a headhunter.' } ] },
  { id: 'stocks', min: 25, max: 75, cond: () => S.money > 5000, emoji: '📈', title: 'Investment Advice', text: 'A financial advisor suggests investing $5,000.', options: [
    { label: 'Index fund (safe)', fn: () => { const r = rand(-5, 25); S.money += Math.round(5000 * r / 100); return `My index fund investment returned ${r}%.`; } },
    { label: 'Hot tech stock (risky)', fn: () => { const r = rand(-80, 150); S.money += Math.round(5000 * r / 100); stat('happy', r > 0 ? 5 : -5); return `My tech stock ${r >= 0 ? 'gained' : 'lost'} ${Math.abs(r)}%.`; } },
    { label: 'No thanks', fn: () => 'I kept my money in the bank.' } ] },
  { id: 'wedinvite', min: 20, max: 60, cond: () => S.rels.some(r => r.alive && r.type === 'friend' && r.age >= 20), setup: () => ({ f: pick(S.rels.filter(r => r.alive && r.type === 'friend' && r.age >= 20)) }), emoji: '💌', title: 'Wedding Invitation',
    text: c => `Your friend ${c.f.first} invited you to their wedding.`, options: [
    { label: 'Go and bring a gift ($200)', fn: c => { S.money -= 200; relAdj(c.f, 12); stat('happy', 5); return `I went to ${c.f.first}'s wedding.`; } },
    { label: 'RSVP no', fn: c => { relAdj(c.f, -10); return `I skipped ${c.f.first}'s wedding.`; } } ] },
  { id: 'volunteer', min: 14, max: 90, emoji: '🤲', title: 'Volunteer', text: 'A local shelter needs volunteers this weekend.', options: [
    { label: 'Animal shelter', fn: () => { karma(3); stat('happy', 5); return 'I volunteered at an animal shelter.'; } },
    { label: 'Soup kitchen', fn: () => { karma(4); stat('happy', 4); return 'I volunteered at a soup kitchen.'; } },
    { label: 'I\'m busy', fn: () => 'I was too busy to volunteer.' } ] },
  { id: 'storm', min: 18, max: 100, cond: () => S.assets.some(a => a.kind === 'house'), setup: () => ({ h: pick(S.assets.filter(a => a.kind === 'house')) }), emoji: '🌪️', title: 'Severe Storm', text: c => `A storm damaged your ${c.h.name.toLowerCase()}.`, options: [
    { label: 'Pay for repairs', fn: c => { const cost = Math.round(c.h.value * 0.04); S.money -= cost; return `I paid ${fmt(cost)} to repair storm damage to my home.`; } },
    { label: 'Leave it', fn: c => { c.h.value = Math.round(c.h.value * 0.88); return 'I left the storm damage on my house unrepaired. Its value dropped.'; } } ] },
  { id: 'carcrash', min: 16, max: 90, cond: () => S.license, emoji: '💥', title: 'Fender Bender', text: 'You rear-ended someone at a red light.', options: [
    { label: 'Exchange insurance', fn: () => { S.money -= 500; return 'I rear-ended someone and paid my $500 insurance deductible.'; } },
    { label: 'Drive away', fn: () => { karma(-5); if (chance(0.3)) return goToJail(1, 'Hit and Run'); return 'I fled the scene of a minor car accident.'; } } ] },
  { id: 'blinddate', min: 20, max: 50, cond: () => !getPartner() && S.jail === 0, emoji: '🙈', title: 'Blind Date', setup: () => ({ p: makePerson({ type: 'partner', age: S.age + rand(-4, 4), gender: chance(0.8) ? opposite(S.gender) : S.gender }) }),
    text: c => `A friend wants to set you up on a blind date with ${c.p.first}, ${aOrAn(c.p.job || 'person')} ${(c.p.job || 'person').toLowerCase()}.`, options: [
    { label: 'Go on the date', fn: c => { if (chance(0.45)) { S.rels.push(c.p); stat('happy', 8); return `I went on a blind date with ${nm(c.p)} and we hit it off!`; } stat('happy', -2); return `My blind date with ${c.p.first} was a disaster.`; } },
    { label: 'No thanks', fn: () => 'I declined a blind date.' } ] },
  { id: 'theypropose', min: 20, max: 60, cond: () => { const p = getPartner(); return p && p.type === 'partner' && p.rel > 65; }, setup: () => ({ p: getPartner() }), emoji: '💍', title: 'A Proposal!',
    text: c => `${c.p.first} got down on one knee and asked you to marry them!`, options: [
    { label: 'Yes!', fn: c => { c.p.type = 'fiance'; stat('happy', 15); return `${c.p.first} proposed and I said yes!`; } },
    { label: 'I need more time', fn: c => { relAdj(c.p, -10); return `${c.p.first} proposed, but I asked for more time.`; } },
    { label: 'No', fn: c => { relAdj(c.p, -30); return `${c.p.first} proposed and I said no.`; } } ] },
  { id: 'suspicious', min: 18, max: 70, cond: () => !!getPartner(), setup: () => ({ p: getPartner(), cheating: chance(0.35) }), emoji: '🕵️', title: 'Suspicious', text: c => `${c.p.first} has been texting someone late at night.`, options: [
    { label: 'Confront them', fn: c => c.cheating ? (stat('happy', -10), breakUp(c.p, false) + ` I found out ${c.p.first} was cheating.`) : (relAdj(c.p, -8), `I confronted ${c.p.first}. It was their mom. Awkward.`) },
    { label: 'Snoop through their phone', fn: c => { karma(-2); return c.cheating ? (stat('happy', -12), relAdj(c.p, -25), `I snooped and found out ${c.p.first} is cheating on me.`) : `I snooped through ${c.p.first}'s phone. Nothing there.`; } },
    { label: 'Trust them', fn: c => { relAdj(c.p, 3); return `I decided to trust ${c.p.first}.`; } } ] },
  { id: 'kidmoney', min: 34, max: 85, cond: () => kids().some(k => k.age >= 16 && k.age <= 30), setup: () => ({ k: pick(kids().filter(k => k.age >= 16 && k.age <= 30)), amt: rand(5, 50) * 100 }), emoji: '🙏', title: 'Can I Borrow Some Money?',
    text: c => `Your ${relLabel(c.k).toLowerCase()} ${c.k.first} asks for ${fmt(c.amt)} for ${pick(['a car', 'rent', 'college books', 'a business idea', 'a trip'])}.`, options: [
    { label: 'Give it', cond: c => S.money >= c.amt, fn: c => { S.money -= c.amt; relAdj(c.k, 12); return `I gave ${c.k.first} ${fmt(c.amt)}.`; } },
    { label: 'Say no', fn: c => { relAdj(c.k, -8); return `I refused to give ${c.k.first} money.`; } } ] },
  { id: 'parentsick', min: 25, max: 80, cond: () => parents().some(p => p.age >= 60), setup: () => ({ p: pick(parents().filter(p => p.age >= 60)) }), emoji: '🏥', title: 'Hospital Call', text: c => `Your ${relLabel(c.p).toLowerCase()} ${c.p.first} was admitted to the hospital.`, options: [
    { label: 'Visit every day', fn: c => { relAdj(c.p, 12); stat('happy', -2); return `I visited my ${relLabel(c.p).toLowerCase()} in the hospital every day.`; } },
    { label: 'Pay for a private room ($3,000)', cond: () => S.money >= 3000, fn: c => { S.money -= 3000; relAdj(c.p, 8); return `I paid for a private hospital room for my ${relLabel(c.p).toLowerCase()}.`; } },
    { label: 'I\'m too busy', fn: c => { relAdj(c.p, -15); karma(-2); return `I didn't visit my ${relLabel(c.p).toLowerCase()} in the hospital.`; } } ] },
  { id: 'mlm', min: 20, max: 60, emoji: '🧴', title: 'Business Opportunity', text: 'An old friend wants you to "be your own boss" selling essential oils. Starter kit: $500.', options: [
    { label: 'Join', fn: () => { S.money -= 500; const back = chance(0.1) ? rand(600, 3000) : rand(0, 200); S.money += back; return back > 500 ? `I joined an MLM and actually made ${fmt(back)}.` : `I joined an MLM and only made back ${fmt(back)}.`; } },
    { label: 'Hard pass', fn: () => 'I turned down a pyramid scheme.' } ] },
  { id: 'unionstrike', min: 18, max: 65, cond: () => S.job && !S.job.pt, emoji: '✊', title: 'Strike Vote', text: 'Your coworkers are going on strike for better pay.', options: [
    { label: 'Join the strike', fn: () => { if (chance(0.5)) { S.job.salary = Math.round(S.job.salary * 1.06); return 'I joined a strike and we won a 6% raise.'; } S.money -= Math.round(S.job.salary * 0.05); return 'I joined a strike. We lost a month\'s pay and won nothing.'; } },
    { label: 'Cross the picket line', fn: () => { S.job.perf = clamp(S.job.perf + 6); stat('happy', -5); karma(-2); return 'I crossed the picket line during a strike.'; } } ] },
  { id: 'identity', min: 18, max: 95, w: 0.4, emoji: '🪪', title: 'Identity Theft', text: 'Someone opened credit cards in your name.', options: [
    { label: 'Report it immediately', fn: () => { S.money -= 100; return 'Someone stole my identity. I reported it quickly and lost only $100.'; } },
    { label: 'Deal with it later', fn: () => { const l = rand(10, 60) * 100; S.money -= l; return `Someone stole my identity and I lost ${fmt(l)}.`; } } ] },
  { id: 'lostdog', min: 8, max: 80, emoji: '🐕', title: 'Lost Dog', text: 'A friendly dog with a collar is wandering around your street.', options: [
    { label: 'Return it to the owner', fn: () => { karma(3); if (chance(0.4)) { S.money += 100; return 'I returned a lost dog and got a $100 reward.'; } return 'I returned a lost dog to its owner.'; } },
    { label: 'Keep it', cond: () => !hasPet(), fn: () => { karma(-3); const p = addPet('Dog'); return `I kept a lost dog and renamed it ${p.first}.`; } } ] },
  { id: 'scout', min: 15, max: 30, cond: () => S.stats.looks >= 65, emoji: '📸', title: 'Model Scout', text: 'A talent scout says you could be a model.', options: [
    { label: 'Do a photoshoot', fn: () => { if (chance(0.25)) { S.money -= 400; return 'The "talent scout" was a scam. I lost $400 on a fake portfolio.'; } const m = rand(5, 40) * 100; S.money += m; stat('happy', 8); return `I did a modeling photoshoot and earned ${fmt(m)}.`; } },
    { label: 'Not interested', fn: () => 'I turned down a modeling scout.' } ] },
  { id: 'roadrage', min: 18, max: 85, cond: () => S.license, emoji: '🚗', title: 'Road Rage', text: 'Someone cut you off in traffic and flipped you off.', options: [
    { label: 'Let it go', fn: () => { karma(1); return 'Someone cut me off in traffic. I let it go.'; } },
    { label: 'Honk and yell', fn: () => { stat('happy', 1); return 'I honked and yelled at someone who cut me off.'; } },
    { label: 'Chase them', fn: () => chance(0.25) ? (stat('health', -10), S.money -= 2000, 'I chased a driver who cut me off and crashed my car.') : 'I chased down a rude driver and gave them a piece of my mind.' } ] },
  { id: 'shootingstar', auto: true, min: 5, max: 100, w: 0.4, fn: () => { stat('happy', 3); return `I saw a shooting star and wished for ${pick(['money', 'love', 'good health', 'world peace', 'a puppy'])}.`; } },
  { id: 'grandparent', auto: true, min: 3, max: 15, w: 0.5, fn: () => { const a = rand(1, 10) * 10; S.money += a; return `My grandparents gave me ${fmt(a)} for my birthday.`; } }
);

/* ================= More prison events ================= */
PRISON_EVENTS.push(
  { id: 'p_contraband', emoji: '📦', title: 'Contraband', text: 'A guard offers to smuggle in a phone for $500.', options: [
    { label: 'Buy it', cond: () => S.money >= 500, fn: () => { S.money -= 500; if (chance(0.3)) { S.jail += 1; return 'I bought a smuggled phone and got caught. One year added.'; } stat('happy', 6); return 'I bought a smuggled phone and called my family.'; } },
    { label: 'Report the guard', fn: () => { S.prison.behavior += 2; S.prison.respect = clamp(S.prison.respect - 10); return 'I reported a corrupt guard. The warden was impressed. The inmates were not.'; } },
    { label: 'Decline', fn: () => 'I declined a smuggled phone.' } ] },
  { id: 'p_gangwar', emoji: '⚔️', title: 'Gang War', text: 'Two gangs are about to fight in the yard.', options: [
    { label: 'Join the fight', fn: () => { if (chance(0.5)) { S.prison.respect = clamp(S.prison.respect + 12); return 'I joined a gang fight in the yard and held my own.'; } stat('health', -14); return 'I joined a gang fight and ended up in the infirmary.'; } },
    { label: 'Stay in my cell', fn: () => { S.prison.behavior++; return 'I stayed in my cell during a gang fight.'; } } ] },
  { id: 'p_visit', cond: () => parents().length || getPartner(), setup: () => ({ v: getPartner() || pick(parents()) }), emoji: '🪟', title: 'Visitor', text: c => `Your ${relLabel(c.v).toLowerCase()} ${c.v.first} came to visit you.`, options: [
    { label: 'Thank them', fn: c => { relAdj(c.v, 8); stat('happy', 6); return `My ${relLabel(c.v).toLowerCase()} ${c.v.first} visited me in prison.`; } },
    { label: 'Ask them to sneak in snacks', fn: c => chance(0.6) ? (stat('happy', 5), `${c.v.first} snuck snacks in for me.`) : (relAdj(c.v, -6), `${c.v.first} refused to smuggle snacks.`) },
    { label: 'Refuse the visit', fn: c => { relAdj(c.v, -10); return `I refused a visit from ${c.v.first}.`; } } ] },
  { id: 'p_tunnel', emoji: '🕳️', title: 'Secret Tunnel', text: 'Your cellmate whispers that he\'s been digging a tunnel. Want in?', options: [
    { label: 'Help dig', fn: () => { if (chance(0.25)) { S.fugitiveLeft = S.jail; S.jail = 0; S.fugitive = true; return 'We finished the tunnel and escaped! I\'m a fugitive.'; } if (chance(0.4)) { S.jail += 2; return 'Guards found our tunnel. Two years were added.'; } return 'We kept digging. Still a long way to go.'; } },
    { label: 'Snitch', fn: () => { S.prison.behavior += 2; S.prison.respect = clamp(S.prison.respect - 15); return 'I told the guards about my cellmate\'s tunnel.'; } },
    { label: 'Pretend you didn\'t hear', fn: () => 'I pretended not to know about the tunnel.' } ] }
);
