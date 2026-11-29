'use strict';
/* ================= Social media =================
   Each platform plays differently:
   YouTube   – long-form uploads that keep earning for years (back catalog), thumbnails, monetization threshold, strikes
   TikTok    – yearly trends, wildly random virality, followers decay fast when you stop posting, risky challenges, LIVE gifts
   Instagram – looks-driven posts, engagement rate, fake followers & purges, brand deals you can negotiate, verification
   Twitch    – live streams with hours and stamina, concurrent viewers, affiliate/partner tiers, recurring subs, chat moments, strict rules
   Kick      – smaller audience but a 95% revenue split, gambling and edgy IRL streams, exclusive contracts that lock you off Twitch */
const PLATFORMS = {
  yt:   { name: 'YouTube', icon: '▶️', unit: 'subscribers', blurb: 'Long videos that keep earning for years' },
  tt:   { name: 'TikTok', icon: '🎵', unit: 'followers', blurb: 'Ride trends for a shot at going viral' },
  ig:   { name: 'Instagram', icon: '📸', unit: 'followers', blurb: 'Looks, aesthetics and brand deals' },
  tw:   { name: 'Twitch', icon: '🎮', unit: 'followers', blurb: 'Live streaming with paying subscribers' },
  kick: { name: 'Kick', icon: '🟩', unit: 'followers', blurb: 'Edgier streaming with a 95% payout' }
};
const compact = n => n >= 1e9 ? (n / 1e9).toFixed(1) + 'B' : n >= 1e6 ? (n / 1e6).toFixed(1) + 'M' : n >= 1e4 ? Math.round(n / 1e3) + 'K' : n >= 1e3 ? (n / 1e3).toFixed(1) + 'K' : String(Math.round(n));

function followersOf(k) { const a = S.social && S.social[k]; if (!a) return 0; return k === 'yt' ? a.subs : k === 'ig' ? a.followers + a.fake : a.followers; }
function totalFollowers() { return Object.keys(PLATFORMS).reduce((s, k) => s + followersOf(k), 0); }
function fame() {
  if (!S) return 0;
  const social = S.social ? clamp(Math.round(Math.log10(totalFollowers() + 1) * 14 - 14)) : 0;
  const o = S.pol && S.pol.office;
  const pol = o ? (o.key === 'china' ? o.rank * 11 : { council: 5, mayor: 22, regional: 32, legis: 28, minister: 48, head: 85 }[o.key] || 0) : 0;
  const act = S.job && ['actor', 'musician'].includes(S.job.career) ? [5, 20, 45, 75][S.job.level] || 0 : 0;
  const cult = S.cult && S.cult.followers > 0 ? clamp(Math.round(Math.log10(S.cult.followers + 1) * 22 - 12)) : 0;
  return Math.max(social, pol, act, cult);
}
function socialInit() { if (!S.social) S.social = { yearEarned: 0 }; }

function createAccount(k) {
  if (S.age < 13) return say('You must be 13 to sign up.', '🚫', '', { nolog: true });
  const P = PLATFORMS[k];
  const suggestion = `${S.first}${S.last}`.toLowerCase().replace(/[^a-z0-9]/g, '').slice(0, 14) + rand(1, 99);
  modal({ emoji: P.icon, title: `Join ${P.name}`, text: 'Pick a username.', input: { placeholder: suggestion, max: 20 }, options: [
    { label: 'Create account', fn: v => {
      socialInit();
      const handle = '@' + ((v || '').replace(/[^A-Za-z0-9_.]/g, '') || suggestion);
      const base = { handle, earned: 0, created: S.age };
      S.social[k] = Object.assign(base, {
        yt: { subs: 0, views: 0, videos: [], monetized: false, strikes: 0, terminated: false },
        tt: { followers: 0, likes: 0, posts: 0, trends: null, banned: false },
        ig: { followers: 0, fake: 0, engagement: 0.07, posts: 0, verified: false },
        tw: { followers: 0, subs: 0, tier: 'none', hours: 0, avg: 0, peak: 0, banned: 0, streams: 0 },
        kick: { followers: 0, subs: 0, peak: 0, contract: 0, streams: 0 }
      }[k]);
      return { emoji: P.icon, title: 'Account Created', text: `I created a ${P.name} account: ${handle}.` };
    } }, { label: 'Cancel' }] });
}
function earn(k, amt) { amt = Math.round(amt); if (amt <= 0) return 0; S.money += amt; S.social[k].earned += amt; S.social.yearEarned += amt; return amt; }

/* ---------- YouTube ---------- */
const YT_CATS = {
  Gaming:        { pop: 1.1, stat: null, icon: '🕹️' },
  Vlog:          { pop: 0.9, stat: 'looks', icon: '🎥' },
  Comedy:        { pop: 1.2, stat: 'happy', icon: '😂' },
  Tutorial:      { pop: 0.8, stat: 'smarts', evergreen: 1.8, icon: '🧑‍🏫' },
  Commentary:    { pop: 1.3, stat: 'smarts', risk: 0.12, icon: '🗣️' },
  'Music Cover': { pop: 1.0, stat: null, icon: '🎸' },
  Mukbang:       { pop: 1.0, stat: null, health: -2, icon: '🍜' },
  Prank:         { pop: 1.4, stat: null, risk: 0.15, karma: -3, icon: '🤡' }
};
function ytTitle(cat, bait) {
  const topic = { Gaming: pick(['this horror game', 'a 100-day survival challenge', 'the hardest level ever']), Vlog: pick(['a day in my life', 'moving to a new apartment', 'my morning routine']),
    Comedy: pick(['types of people at the gym', 'if pets could talk', 'every group chat ever']), Tutorial: pick(['how to cook rice perfectly', 'learning Excel in 10 minutes', 'fixing a leaky tap']),
    Commentary: pick(['the latest internet drama', 'why everyone is wrong about this', 'reacting to old ads']), 'Music Cover': pick(['a viral pop song', 'a 90s classic', 'a movie theme']),
    Mukbang: pick(['10,000 calories', 'the spiciest noodles', 'every item on the menu']), Prank: pick(['my roommate', 'strangers at the mall', 'my mom']) }[cat];
  return bait ? `${pick(['I TRIED', 'You WON\'T BELIEVE', 'EXPOSING', 'GONE WRONG:', '24 HOURS OF'])} ${topic.toUpperCase()} 😱` : `${cat}: ${topic[0].toUpperCase() + topic.slice(1)}`;
}
function ytUpload() {
  const a = S.social.yt;
  if (a.terminated) return say('Your channel was terminated for community guideline strikes.', '⛔', '', { nolog: true });
  if (!useAct('yt', 4)) return say('Editing takes time. You can upload up to 4 videos a year.', '🎬', '', { nolog: true });
  modal({ emoji: '🎬', title: 'New Video', text: 'What kind of video are you making?', options: Object.keys(YT_CATS).map(cat => ({ label: `${YT_CATS[cat].icon} ${cat}`, fn: () => {
    modal({ emoji: '🖼️', title: 'Thumbnail', text: 'How do you package it?', options: [
      { label: 'Honest title & thumbnail', fn: () => ytPublish(cat, false) },
      { label: 'CLICKBAIT 😱 (more clicks, angrier viewers)', fn: () => ytPublish(cat, true) }
    ] }, true);
    return null;
  } })) });
}
function ytPublish(cat, bait) {
  const a = S.social.yt, C = YT_CATS[cat];
  const q = clamp(Math.round((C.stat ? S.stats[C.stat] : 50) * 0.5 + rand(0, 50)));
  let views = Math.round((a.subs * rand(15, 45) / 100 + rand(40, 400)) * (0.4 + q / 80) * C.pop * (bait ? 1.6 : 1));
  const viral = chance(0.03 + q / 2500);
  if (viral) views *= rand(10, 60);
  let subs = Math.round(views * (bait ? 0.008 : 0.018) * (0.5 + q / 100));
  let note = '';
  if (bait && chance(0.22)) { subs = -Math.round(a.subs * 0.03); note = ' The comments were full of people calling it clickbait.'; }
  if (C.risk && chance(C.risk)) { a.strikes++; note += ` YouTube gave me a community guideline strike (${a.strikes}/3).`; if (a.strikes >= 3) { a.terminated = true; note += ' My channel was terminated.'; } }
  if (C.health) stat('health', C.health);
  if (C.karma) karma(C.karma);
  a.subs = Math.max(0, a.subs + subs); a.views += views;
  const title = ytTitle(cat, bait);
  a.videos.push({ title, views, cat, age: S.age, ever: C.evergreen || 1 });
  if (a.videos.length > 40) a.videos.shift();
  let money = '';
  if (!a.monetized && a.subs >= 1000 && a.views >= 40000) { a.monetized = true; note += ' I hit 1,000 subscribers and qualified for monetization!'; }
  if (a.monetized) money = ` and earned ${fmt(earn('yt', views / 1000 * rand(25, 50) / 10))} in ad revenue`;
  stat('happy', viral ? 10 : 2);
  return { emoji: viral ? '🔥' : '▶️', title: viral ? 'Viral Video!' : 'Video Uploaded', text: `I uploaded "${title}". It got ${compact(views)} views${money}, and I ${subs >= 0 ? 'gained' : 'lost'} ${compact(Math.abs(subs))} subscribers.${note}` };
}
function ytCollab() {
  const a = S.social.yt;
  if (a.subs < 10000) return say('Bigger creators won\'t collab until you have 10K subscribers.', '🤝', '', { nolog: true });
  if (!useAct('ytcollab', 1)) return say('You already did a collab this year.', '🤝', '', { nolog: true });
  const gain = Math.round(a.subs * rand(8, 30) / 100);
  a.subs += gain; a.views += gain * 20;
  return say(`I did a collab with ${pick(['a famous gamer', 'a cooking channel', 'a prank crew', 'a science YouTuber', 'a fitness creator'])} and gained ${compact(gain)} subscribers.`, '🤝', 'Collab');
}

/* ---------- TikTok ---------- */
const TT_TRENDS = ['Silhouette Dance', 'Ice Bucket 2.0', 'Corn Kid Remix', 'Couch Jump', 'Mirror Glitch', 'Milk Crate Climb', 'Grandma Reacts', 'Outfit Transition', 'Lip Sync Battle', 'Sped-Up Sound', 'Blackout Challenge', 'Pet Translation', 'Day in the Life POV', 'Tidal Wave Hands', 'Chef Fail'];
const TT_DANGER = ['Milk Crate Climb', 'Blackout Challenge', 'Couch Jump', 'Ice Bucket 2.0'];
function ttTrends() {
  const a = S.social.tt;
  if (!a.trends || a.trends.age !== S.age) a.trends = { age: S.age, list: TT_TRENDS.slice().sort(() => Math.random() - 0.5).slice(0, 3).map(n => ({ name: n, hot: rand(1, 3), danger: TT_DANGER.includes(n) })) };
  return a.trends.list;
}
function ttPost(trend) {
  const a = S.social.tt;
  if (a.banned) return say('Your TikTok account is banned.', '⛔', '', { nolog: true });
  if (!useAct('tt', 10)) return say('You\'ve posted 10 TikToks this year. Your thumbs need a rest.', '📱', '', { nolog: true });
  const hot = trend ? trend.hot : trend === null ? 1.4 : 1;
  let views = Math.round((a.followers * rand(5, 40) / 100 + rand(100, 2000)) * Math.exp(randn() * 1.1) * hot);
  const fyp = chance(0.05 + hot * 0.03);
  if (fyp) views *= rand(20, 120);
  const gain = Math.round(views * rand(1, 4) / 100);
  a.followers += gain; a.likes += Math.round(views * rand(5, 12) / 100); a.posts++;
  let note = '';
  if (trend && trend.danger && chance(0.3)) { stat('health', -rand(6, 16)); note = ' I got hurt doing it.'; }
  if (trend === null) note += ' I duetted a celebrity\'s video.';
  const pay = a.followers >= 10000 ? ` I earned ${fmt(earn('tt', views / 1000 * 0.6))} from the Creator Rewards program.` : '';
  stat('happy', fyp ? 9 : 1);
  return say(`I posted a TikTok${trend ? ` doing the #${trend.name.replace(/\s/g, '')} trend` : ''}. ${compact(views)} views, +${compact(gain)} followers.${note}${pay}`, fyp ? '🚀' : '🎵', fyp ? 'On the For You Page!' : 'Posted');
}
function ttLive() {
  const a = S.social.tt;
  if (a.followers < 1000) return say('You need 1,000 followers to go LIVE.', '🔴', '', { nolog: true });
  if (!useAct('ttlive', 2)) return say('You\'ve gone LIVE enough this year.', '🔴', '', { nolog: true });
  const gifts = a.followers * rand(1, 12) / 1000 * rand(5, 20) / 10;
  return say(`I went LIVE on TikTok and viewers sent ${pick(['roses', 'lions', 'galaxies', 'universes'])} worth ${fmt(earn('tt', gifts))}.`, '🔴', 'LIVE Gifts');
}

/* ---------- Instagram ---------- */
const IG_POSTS = [
  { k: 'selfie', label: '🤳 Selfie', stat: 'looks' },
  { k: 'travel', label: '✈️ Travel photo', stat: 'looks', mult: 1.5 },
  { k: 'food', label: '🥑 Food pic', stat: null },
  { k: 'outfit', label: '👗 Outfit of the day ($300)', stat: 'looks', mult: 1.3, cost: 300 },
  { k: 'fitness', label: '💪 Gym progress', stat: 'health', mult: 1.2 },
  { k: 'story', label: '⭕ Story (keeps engagement up)', stat: null, mult: 0.4 }
];
function igPost() {
  if (!useAct('ig', 6)) return say('Your feed looks best with no more than 6 posts a year.', '📸', '', { nolog: true });
  modal({ emoji: '📸', title: 'New Post', text: 'What are you posting?', options: IG_POSTS.map(t => ({ label: t.label, fn: () => igPublish(t) })).concat([{ label: 'Cancel', fn: () => { S.yearActs.ig--; return null; } }]) });
}
function igPublish(t) {
  const a = S.social.ig;
  if (t.cost) { if (S.money < t.cost) return { text: 'You can\'t afford a new outfit.', nolog: true, emoji: '💳', title: 'Too Expensive' }; S.money -= t.cost; }
  let note = '';
  if (t.k === 'travel' && !S.yearActs.vacation) {
    if (chance(0.3)) { a.followers = Math.round(a.followers * 0.9); a.engagement = Math.max(0.01, a.engagement - 0.01); return { emoji: '🙈', title: 'Exposed', text: 'I posted a fake "travel" photo and followers spotted the green screen. I lost followers.' }; }
    note = ' (I wasn\'t actually on vacation.)';
  }
  const q = clamp(Math.round((t.stat ? S.stats[t.stat] : 50) * 0.7 + rand(0, 30)));
  const realRatio = a.followers / Math.max(1, a.followers + a.fake);
  const likes = Math.round((a.followers * a.engagement + rand(10, 80)) * (q / 55) * (t.mult || 1));
  const gain = Math.round(likes * rand(5, 15) / 100 * (S.stats.looks / 60) * (t.k === 'story' ? 0.3 : 1));
  a.followers += gain; a.posts++;
  a.engagement = clamp(a.engagement + (t.k === 'story' ? 0.006 : 0.003) - (1 - realRatio) * 0.01, 0.01, 0.15);
  stat('happy', q > 70 ? 4 : 1);
  return { emoji: '❤️', title: 'Posted', text: `I posted a ${t.label.replace(/^\S+\s/, '').toLowerCase()} on Instagram${note}. ${compact(likes)} likes, +${compact(gain)} followers.` };
}
function igBuy() {
  if (S.money < 100) return say('5,000 followers cost $100.', '💳', '', { nolog: true });
  S.money -= 100; S.social.ig.fake += 5000; S.social.ig.engagement = Math.max(0.01, S.social.ig.engagement - 0.01); karma(-1);
  return say('I bought 5,000 followers. They look real... mostly.', '🤖', 'Bought Followers');
}
function igBrandDeal() {
  const a = S.social.ig;
  if (a.followers < 5000) return say('Brands want at least 5,000 real followers.', '🤝', '', { nolog: true });
  if (!useAct('igdeal', 2)) return say('No more brand offers this year.', '📭', '', { nolog: true });
  const brand = pick(['a teeth-whitening kit', 'a detox tea', 'a sneaker brand', 'a meal-kit company', 'a skincare line', 'a VPN', 'an energy drink', 'a luxury watch']);
  const offer = Math.round(a.followers * a.engagement * rand(8, 20) / 10 / 10) * 10 + 50;
  modal({ emoji: '🤝', title: 'Brand Deal', text: `${brand[0].toUpperCase() + brand.slice(1)} offers ${fmt(offer)} for one sponsored post.`, options: [
    { label: 'Accept', fn: () => { earn('ig', offer); a.engagement = Math.max(0.01, a.engagement - 0.004); return `I did a sponsored post for ${brand} and earned ${fmt(offer)}.`; } },
    { label: `Negotiate for ${fmt(offer * 2)}`, fn: () => { if (chance(0.45 + a.engagement * 2)) { earn('ig', offer * 2); return `I negotiated a ${fmt(offer * 2)} sponsored post with ${brand}.`; } return `I tried to negotiate with ${brand} and they walked away.`; } },
    { label: 'Decline', fn: () => { a.engagement = Math.min(0.15, a.engagement + 0.002); return `I turned down a sponsorship from ${brand}. My followers respect that.`; } }
  ] });
}
function igVerify() {
  const a = S.social.ig;
  if (a.verified) return say('You\'re already verified ✔️', '✔️', '', { nolog: true });
  if (a.followers < 100000) return say('You need 100K real followers to apply for verification.', '✔️', '', { nolog: true });
  if (!useAct('igver', 1)) return say('Your application is pending.', '⏳', '', { nolog: true });
  if (chance(0.5)) { a.verified = true; a.engagement = Math.min(0.15, a.engagement + 0.01); return say('Instagram verified my account ✔️', '✔️', 'Verified'); }
  return say('My verification request was denied.', '✖️', 'Denied');
}

/* ---------- Twitch & Kick (live streaming) ---------- */
const STREAM_CATS = {
  tw: [['💬 Just Chatting', 1.2, 'looks'], ['🔫 Popular game', 0.8, null], ['👾 Indie game', 1.1, null], ['⏱️ Speedrun', 1.0, 'smarts'], ['🚶 IRL stream', 1.1, 'happy'], ['🎰 Slots & gambling', 0, null]],
  kick: [['💬 Just Chatting', 1.0, 'looks'], ['🔫 Popular game', 0.8, null], ['🎰 Slots & gambling', 2.4, null], ['😈 Controversial IRL', 3.0, null]]
};
function goLive(k) {
  const a = S.social[k];
  if (k === 'tw' && a.banned) return say(`You're banned from Twitch for ${a.banned} more year${a.banned > 1 ? 's' : ''}.`, '⛔', '', { nolog: true });
  if (k === 'tw' && S.social.kick && S.social.kick.contract) return say('Your exclusive Kick contract doesn\'t allow streaming on Twitch.', '📝', '', { nolog: true });
  if (!useAct(k, 3)) return say('You\'re burnt out from streaming. Try again next year.', '😵', '', { nolog: true });
  modal({ emoji: k === 'tw' ? '🎮' : '🟩', title: 'Go Live', text: 'What are you streaming?', options: STREAM_CATS[k].map(([label, mult, st]) => ({ label: mult ? label : `${label} (not allowed on Twitch)`, fn: () => {
    if (!mult) { S.yearActs[k]--; return { text: 'Twitch banned gambling streams on unlicensed sites. Try Kick.', nolog: true, emoji: '🚫', title: 'Not Allowed' }; }
    modal({ emoji: '⏱️', title: 'Stream Length', text: 'How long will you stream?', options: [[3, 'Casual (3 hours)'], [8, 'Full day (8 hours)'], [24, '24-hour marathon']].map(([h, l]) => ({ label: l, fn: () => stream(k, label, mult, st, h) })) }, true);
    return null;
  } })) });
}
function stream(k, cat, mult, st, hours) {
  const a = S.social[k], tw = k === 'tw';
  const statMult = st ? 0.5 + S.stats[st] / 100 : 1;
  const disc = (tw ? 1 : 0.55) * mult;
  let avg = Math.round(a.followers * rand(2, 6) / 100 * statMult + rand(1, 12) * disc + (a.tier === 'partner' ? a.followers * 0.02 : 0));
  avg = Math.max(1, avg);
  let gain = Math.round(avg * hours * rand(4, 12) / 100 * disc + rand(0, 5));
  if (hours === 24) { stat('health', -10); stat('happy', -4); gain = Math.round(gain * 1.6); } else if (hours === 8) stat('health', -3);
  let notes = [];
  if (cat.includes('gambling')) {
    karma(-3);
    const bet = Math.min(Math.max(0, S.money), rand(5, 50) * 100);
    if (bet) { const win = chance(0.45); S.money += win ? bet : -bet; notes.push(win ? `I won ${fmt(bet)} on stream gambling.` : `I lost ${fmt(bet)} gambling on stream.`); }
  }
  if (cat.includes('Controversial')) { karma(-4); if (chance(0.15)) { S.money -= 2000; notes.push('I got fined $2,000 for causing a public disturbance.'); } }
  a.followers += gain; a.peak = Math.max(a.peak, avg); a.avg = avg; a.streams++;
  if (tw) {
    a.hours += hours;
    if (a.tier === 'none' && a.followers >= 50 && a.hours >= 8) { a.tier = 'affiliate'; notes.push('I became a Twitch Affiliate! Viewers can now subscribe.'); }
    if (a.tier === 'affiliate' && avg >= 75 && a.hours >= 25) { a.tier = 'partner'; notes.push('I became a Twitch Partner! 💜'); }
  }
  const canSub = !tw || a.tier !== 'none';
  if (canSub) a.subs = Math.round(a.followers * rand(2, 5) / 100);
  const tips = earn(k, avg * hours * rand(5, 30) / 100);
  // chat moment
  const after = () => ({ emoji: tw ? '🎮' : '🟩', title: 'Stream Over', text: `I streamed ${cat.replace(/^\S+\s/, '')} for ${hours} hours on ${PLATFORMS[k].name}. Avg ${compact(avg)} viewers, +${compact(gain)} followers, ${fmt(tips)} in ${tw ? 'bits' : 'tips'}.${notes.length ? ' ' + notes.join(' ') : ''}` });
  if (chance(0.45)) { chatMoment(k, after); return null; }
  return after();
}
function chatMoment(k, after) {
  const a = S.social[k], tw = k === 'tw';
  const m = pick(['troll', 'raid', 'donation', 'bait']);
  const done = r => { const x = after(); x.text += ' ' + r; return x; };
  if (m === 'troll') modal({ emoji: '🧌', title: 'Troll Raid', text: 'Trolls are flooding your chat with spam.', options: [
    { label: 'Ban them all', fn: () => done('I banned a wave of trolls.') },
    { label: 'Roast them back', fn: () => { a.followers += rand(10, 200); return done('I roasted the trolls and chat loved it.'); } },
    { label: 'End stream early', fn: () => { stat('happy', -3); return done('Trolls ended my stream early.'); } } ] }, true);
  else if (m === 'raid') { const v = Math.round(rand(50, 3000) * (1 + a.followers / 50000)); a.followers += Math.round(v * 0.3); modal({ emoji: '⚔️', title: 'Incoming Raid!', text: `A bigger streamer raided you with ${compact(v)} viewers!`, options: [{ label: 'Welcome them!', fn: () => done(`A raid brought ${compact(v)} viewers into my stream.`) }] }, true); }
  else if (m === 'donation') { const d = rand(1, 50) * 10; modal({ emoji: '💸', title: 'Big Donation', text: `A viewer donated ${fmt(d)} with a text-to-speech message: "${pick(['say hi to my mom', 'you\'re my favorite streamer', 'do a backflip', 'what is the meaning of life'])}"`, options: [
    { label: 'Read it out', fn: () => { earn(k, d); return done(`A viewer donated ${fmt(d)}.`); } }] }, true); }
  else modal({ emoji: '😬', title: 'Hot Topic', text: 'Chat keeps pushing you to share your opinion on a controversial topic.', options: [
    { label: 'Change the subject', fn: () => done('I steered chat away from drama.') },
    { label: 'Go off', fn: () => { if (tw && chance(0.35)) { a.banned = rand(1, 2); return done(`Twitch suspended me for ${a.banned} year${a.banned > 1 ? 's' : ''} for what I said.`); } a.followers += rand(20, 500); karma(-2); return done(tw ? 'I went off on stream. Clips went viral.' : 'I went off on stream. On Kick, nobody banned me, and my numbers went up.'); } } ] }, true);
}

/* ---------- yearly upkeep ---------- */
function yearSocial() {
  if (!S.social) return;
  const s = S.social; s.yearEarned = 0;
  const yt = s.yt;
  if (yt && !yt.terminated) {
    let passive = 0;
    yt.videos.forEach(v => { const age = S.age - v.age; const p = Math.round(v.views * 0.12 * v.ever / (1 + age * 0.5)); v.views += p; passive += p; });
    yt.views += passive; yt.subs = Math.round(yt.subs * (S.yearActs.yt ? 1 : 0.97) + passive * 0.004);
    if (yt.monetized && passive) { earn('yt', passive / 1000 * 3.5); }
  }
  const tt = s.tt;
  if (tt) tt.followers = Math.round(tt.followers * (S.yearActs.tt ? 0.92 : 0.7));
  const ig = s.ig;
  if (ig) {
    if (!S.yearActs.ig) { ig.engagement = Math.max(0.01, ig.engagement - 0.01); ig.followers = Math.round(ig.followers * 0.95); }
    if (ig.fake && chance(0.3)) { const purge = Math.round(ig.fake * 0.6); ig.fake -= purge; log(`Instagram purged ${compact(purge)} fake followers from my account.`); }
  }
  const tw = s.tw;
  if (tw) {
    if (tw.banned) tw.banned--;
    if (tw.tier !== 'none') earn('tw', tw.subs * (tw.tier === 'partner' ? 21 : 15));
    if (!S.yearActs.tw) { tw.followers = Math.round(tw.followers * 0.93); tw.subs = Math.round(tw.subs * 0.5); }
  }
  const kick = s.kick;
  if (kick) {
    earn('kick', kick.subs * 28.5);
    if (kick.contract) { kick.contract--; if (!kick.contract) log('My exclusive Kick contract ended.'); }
    if (!S.yearActs.kick) { kick.followers = Math.round(kick.followers * 0.92); kick.subs = Math.round(kick.subs * 0.5); }
  }
  if (s.yearEarned) log(`I earned ${fmt(s.yearEarned)} from social media this year.`);
  socialEvents();
}
function socialEvents() {
  const s = S.social, f = fame();
  const big = Math.max(followersOf('tw'), followersOf('kick'));
  if (s.tw && big >= 15000 && !(s.kick && s.kick.contract) && chance(0.3)) {
    const bonus = Math.round(big * rand(15, 40) / 10) * 10;
    modal({ emoji: '🟩', title: 'Kick Contract Offer', text: `Kick offers you ${fmt(bonus)} to stream exclusively on Kick for 2 years. Some of your Twitch audience would follow you.`, options: [
      { label: 'Sign it', fn: () => { socialInit(); if (!s.kick) s.kick = { handle: s.tw.handle, earned: 0, created: S.age, followers: 0, subs: 0, peak: 0, contract: 0, streams: 0 }; s.kick.contract = 2; earn('kick', bonus); const mig = Math.round(s.tw.followers * 0.3); s.kick.followers += mig; return `I signed a ${fmt(bonus)} exclusive deal with Kick. ${compact(mig)} followers came with me.`; } },
      { label: 'Stay on Twitch', fn: () => { if (s.tw) s.tw.followers += Math.round(s.tw.followers * 0.03); return 'I turned down a Kick contract and stayed loyal to Twitch.'; } }
    ] });
    return;
  }
  if (f < 20 || !chance(0.35)) return;
  const e = pick(['hate', 'fan', 'cancel', 'feud', 'paparazzi']);
  if (e === 'hate') modal({ emoji: '💬', title: 'Hate Comments', text: 'People are leaving cruel comments about your appearance.', options: [
    { label: 'Clap back', fn: () => chance(0.5) ? 'I clapped back at haters and it went viral.' : (stat('happy', -5), 'I clapped back at haters and made it worse.') },
    { label: 'Log off for a while', fn: () => { stat('happy', 2); return 'I took a break from social media.'; } },
    { label: 'Read every one', fn: () => { stat('happy', -8); return 'I read every hate comment. Bad idea.'; } }] });
  else if (e === 'fan') modal({ emoji: '🤩', title: 'Recognized!', text: 'A fan recognized you in public and asked for a selfie.', options: [
    { label: 'Take a selfie', fn: () => { stat('happy', 5); karma(1); return 'A fan recognized me and we took a selfie.'; } },
    { label: 'Pretend you\'re not you', fn: () => 'A fan recognized me. I pretended to be someone else.' }] });
  else if (e === 'cancel' && S.karma < 45) modal({ emoji: '🚫', title: 'Getting Cancelled', text: 'Old posts of yours resurfaced and people are outraged.', options: [
    { label: 'Post a tearful apology', fn: () => { Object.keys(PLATFORMS).forEach(k => { const a = s[k]; if (a) { if (k === 'yt') a.subs = Math.round(a.subs * 0.92); else a.followers = Math.round(a.followers * 0.92); } }); return 'Old posts resurfaced and I posted an apology video.'; } },
    { label: 'Double down', fn: () => { Object.keys(PLATFORMS).forEach(k => { const a = s[k]; if (a) { const m = chance(0.5) ? 1.1 : 0.75; if (k === 'yt') a.subs = Math.round(a.subs * m); else a.followers = Math.round(a.followers * m); } }); karma(-3); return 'Old posts resurfaced and I doubled down.'; } },
    { label: 'Stay silent', fn: () => { Object.keys(PLATFORMS).forEach(k => { const a = s[k]; if (a) { if (k === 'yt') a.subs = Math.round(a.subs * 0.85); else a.followers = Math.round(a.followers * 0.85); } }); return 'Old posts resurfaced. I stayed silent while followers left.'; } }] });
  else if (e === 'feud') modal({ emoji: '🥊', title: 'Creator Feud', text: 'Another creator is talking trash about you.', options: [
    { label: 'Make a diss video', fn: () => { const k = Object.keys(PLATFORMS).find(k => s[k]); if (k) { if (k === 'yt') s.yt.subs += rand(100, 5000); else s[k].followers += rand(100, 5000); } return 'I made a diss video about a rival creator. The drama brought views.'; } },
    { label: 'Take the high road', fn: () => { karma(2); return 'I ignored a rival creator\'s trash talk.'; } }] });
  else if (e === 'paparazzi') { stat('happy', -2); log('Paparazzi photographed me buying groceries.'); }
}

/* ---------- sheets ---------- */
function socialSheet() {
  socialInit();
  const items = [{ html: `<div class="ctitle">Fame ${fame()}%</div>${barHtml(fame())}<div class="kv"><span>Total followers</span><b>${compact(totalFollowers())}</b></div><div class="kv"><span>Lifetime earnings</span><b>${fmt(Object.keys(PLATFORMS).reduce((t, k) => t + (S.social[k] ? S.social[k].earned : 0), 0))}</b></div><p class="muted">Fame helps in politics, dating and acting.</p>` }];
  if (S.age < 13) return items.concat([{ html: '<p class="muted">You can join social media at 13.</p>' }]);
  if (S.jail) items.push({ html: '<p class="muted">No phones in prison. You can\'t post until you\'re out.</p>' });
  for (const k in PLATFORMS) {
    const P = PLATFORMS[k], a = S.social[k];
    items.push(a ? { icon: P.icon, title: `${P.name} · ${a.handle}`, sub: `${compact(followersOf(k))} ${P.unit} · ${fmt(a.earned)} earned`, disabled: !!S.jail, fn: () => openSheet(P.name, () => platformSheet(k)) }
      : { icon: P.icon, title: `Join ${P.name}`, sub: P.blurb, disabled: !!S.jail, fn: () => createAccount(k) });
  }
  return items;
}
function platformSheet(k) {
  const a = S.social[k], P = PLATFORMS[k];
  const rows = [];
  const items = [];
  if (k === 'yt') {
    rows.push(['Subscribers', compact(a.subs)], ['Total views', compact(a.views)], ['Videos', a.videos.length], ['Monetized', a.monetized ? 'Yes ($3–5 per 1K views)' : `No (need 1K subs & 40K views)`], ['Strikes', `${a.strikes}/3`]);
    items.push({ icon: '🎬', title: 'Upload a video', sub: `${4 - (S.yearActs.yt || 0)} uploads left this year`, fn: ytUpload });
    items.push({ icon: '🤝', title: 'Collab with a bigger creator', sub: '10K+ subscribers', fn: ytCollab });
    if (a.videos.length) { items.push({ h: 'Top videos (keep earning every year)' }); a.videos.slice().sort((x, y) => y.views - x.views).slice(0, 5).forEach(v => items.push({ icon: YT_CATS[v.cat].icon, title: v.title, sub: `${compact(v.views)} views · uploaded at age ${v.age}` })); }
  } else if (k === 'tt') {
    rows.push(['Followers', compact(a.followers)], ['Likes', compact(a.likes)], ['Posts', a.posts], ['Creator Rewards', a.followers >= 10000 ? 'Yes' : 'Need 10K followers']);
    items.push({ h: 'Trending this year' });
    ttTrends().forEach(t => items.push({ icon: t.danger ? '⚠️' : '🔥', title: `#${t.name.replace(/\s/g, '')}`, sub: `${'🔥'.repeat(t.hot)} hot${t.danger ? ' · dangerous' : ''}`, fn: () => ttPost(t) }));
    items.push({ h: 'Other posts' });
    items.push({ icon: '💡', title: 'Post an original idea', fn: () => ttPost(undefined) });
    items.push({ icon: '🎭', title: 'Duet a celebrity', fn: () => ttPost(null) });
    items.push({ icon: '🔴', title: 'Go LIVE for gifts', sub: '1K+ followers', fn: ttLive });
    items.push({ html: '<p class="muted small">Followers drop fast if you stop posting: −30% in a year with no posts.</p>' });
  } else if (k === 'ig') {
    const real = a.followers, total = a.followers + a.fake;
    rows.push(['Followers', compact(total) + (a.fake ? ` (${compact(a.fake)} fake)` : '')], ['Engagement rate', (a.engagement * 100).toFixed(1) + '%'], ['Posts', a.posts], ['Verified', a.verified ? 'Yes ✔️' : 'No']);
    items.push({ icon: '📸', title: 'New post', sub: `${6 - (S.yearActs.ig || 0)} posts left this year${S.yearActs.vacation ? ' · you went on vacation, so travel pics are real' : ''}`, fn: igPost });
    items.push({ icon: '🤝', title: 'Check brand deal offers', sub: real >= 5000 ? 'Up to 2 a year' : 'Need 5K real followers', fn: igBrandDeal });
    items.push({ icon: '✔️', title: 'Apply for verification', sub: '100K real followers', fn: igVerify });
    items.push({ icon: '🤖', title: 'Buy 5,000 followers ($100)', sub: 'Hurts engagement; Instagram purges fakes', cls: 'danger', fn: igBuy });
  } else {
    const tw = k === 'tw';
    rows.push(['Followers', compact(a.followers)], ['Subscribers', compact(a.subs)], ['Peak viewers', compact(a.peak)]);
    if (tw) rows.push(['Status', a.tier === 'none' ? 'Regular (Affiliate at 50 followers & 8 hrs)' : a.tier === 'affiliate' ? 'Affiliate (Partner at 75 avg viewers & 25 hrs)' : 'Partner 💜'], ['Hours streamed', a.hours], ['Sub revenue split', a.tier === 'partner' ? '70%' : '50%']);
    else rows.push(['Sub revenue split', '95%'], ['Exclusive contract', a.contract ? `${a.contract} yr left` : 'None']);
    items.push({ icon: '🔴', title: 'Go live', sub: `${3 - (S.yearActs[k] || 0)} streams left this year${tw && a.banned ? ' · BANNED' : ''}`, fn: () => goLive(k) });
    items.push({ html: `<p class="muted small">${tw ? 'Subscribers pay every month: Affiliates keep 50%, Partners 70%. Twitch bans gambling streams and suspends streamers who break the rules.' : 'Kick has a smaller audience, but streamers keep 95% of sub revenue. Gambling and edgy IRL streams pull huge numbers, at the cost of karma.'}</p>` });
  }
  return [{ html: `<div class="big">${P.icon}</div><div class="ctitle">${esc(a.handle)}</div><div class="muted">${P.name}</div>${rows.map(([x, y]) => `<div class="kv"><span>${x}</span><b>${esc(String(y))}</b></div>`).join('')}<div class="kv"><span>Earned</span><b>${fmt(a.earned)}</b></div>` }].concat(items);
}
