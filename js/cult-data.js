'use strict';
/* ================= Cult DLC data ================= */
const CULT_TITLES = ['Prophet', 'Grand Poobah', 'Supreme Snack Master', 'Chief Enlightened One', 'Cosmic Overlord', 'Archwizard of Vibes'];

const CULT_BELIEFS = [
  { id: 'sandwich', icon: '🥪', name: 'The Holy Sandwich', pull: 1.1, blurb: 'All of existence is a sandwich. We are the filling.' },
  { id: 'sun', icon: '☀️', name: 'Children of the Sun', pull: 1.0, blurb: 'The sun is watching. Wave back.' },
  { id: 'cats', icon: '🐱', name: 'The Cosmic Cat Council', pull: 1.3, blurb: 'Cats are ancient gods who tolerate us for snacks.' },
  { id: 'mattress', icon: '🛏️', name: 'The Great Mattress', pull: 1.15, blurb: 'Sleep is salvation. Naps are sacraments.' },
  { id: 'aliens', icon: '👽', name: 'Intergalactic Ascension', pull: 1.2, blurb: 'A fleet is coming. Wear your good socks.' },
  { id: 'moon', icon: '🧀', name: 'The Moon Cheese Order', pull: 1.0, blurb: 'The moon is cheese. The government knows.' },
  { id: 'wifi', icon: '📶', name: 'Church of the Eternal Wi-Fi', pull: 1.25, blurb: 'Connection is divine. Never disconnect.' },
  { id: 'plant', icon: '🪴', name: 'Cult of the Mighty Houseplant', pull: 1.0, blurb: 'Plants run everything. Water accordingly.' },
  { id: 'duck', icon: '🦆', name: 'Disciples of Duck', pull: 1.25, blurb: 'Duck sees all. Duck judges silently.' },
  { id: 'potato', icon: '🥔', name: 'The Quantum Potato', pull: 1.0, blurb: 'It is both boiled and unboiled until observed.' }
];

const CULT_OBJECTS = [
  { id: 'cone', icon: '🚧', name: 'traffic cone' },
  { id: 'duckie', icon: '🛁', name: 'rubber duck' },
  { id: 'toaster', icon: '🍞', name: 'toaster' },
  { id: 'gnome', icon: '🧙', name: 'garden gnome' },
  { id: 'bowling', icon: '🎳', name: 'bowling ball' },
  { id: 'sock', icon: '🧦', name: 'lonely left sock' },
  { id: 'lava', icon: '🫧', name: 'lava lamp' },
  { id: 'spoon', icon: '🥄', name: 'giant spoon' },
  { id: 'mannequin', icon: '🗿', name: 'slightly haunted mannequin' },
  { id: 'pillow', icon: '🛋️', name: 'decorative throw pillow' }
];
/* [text, faith change]; {o} is the sacred object */
const CULT_PRAYERS = [
  ['The {o} wobbled slightly. Everyone gasped. It was probably a draft.', 7],
  ['I prayed to the {o}. It said nothing, which my followers called "a profound answer."', 5],
  ['Light hit the {o} just right and a choir of followers burst into tears.', 8],
  ['I whispered my worries to the {o}. It judged me silently.', 3],
  ['The {o} fell over during my prayer. A follower declared it "bowing to our leader."', 6],
  ['I accidentally prayed to the wrong object. We have two sacred objects now.', 4],
  ['A bird landed on the {o}. The followers have argued about its meaning ever since.', 5],
  ['I asked the {o} for a sign. A pigeon walked past. Close enough.', 4],
  ['A follower tripped over the {o} mid-prayer. Faith took a small hit.', -3]
];
const CULT_SERMONS = ['"Why Mondays Are a Lie"', '"The Hidden Meaning of Lukewarm Soup"', '"You Are the Universe (Please Stop Touching It)"', '"Seven Steps to a Slightly Better Tuesday"', '"On the Sacred Duty of Snacking"', '"The Pigeon Knows"', '"Waiting Is Just Walking Slowly in Place"'];

/* weird = how odd the rule is (draws curious people but wears down patience) */
const CULT_RULES = [
  { id: 'backwards', icon: '🔙', text: 'Walk backwards on Tuesdays', weird: 2 },
  { id: 'noq', icon: '🔤', text: 'Never say the letter "Q"', weird: 1, faith: 1 },
  { id: 'colander', icon: '🥣', text: 'Wear a colander hat at all times', weird: 3, income: 0.05 },
  { id: 'haiku', icon: '🌸', text: 'Greet everyone with a haiku', weird: 1, faith: 1 },
  { id: 'hop', icon: '🐸', text: 'Hop instead of walking indoors', weird: 2 },
  { id: 'plants', icon: '🪴', text: 'Whisper all secrets to houseplants', weird: 1 },
  { id: 'dessert', icon: '🍰', text: 'Dessert always comes first', weird: 0, faith: 1 },
  { id: 'noclock', icon: '⏰', text: 'Clocks are banned. Time is a lie', weird: 2 },
  { id: 'friday', icon: '🎤', text: 'Speak only in song on Fridays', weird: 2, heat: 1 },
  { id: 'socks', icon: '🧤', text: 'Wear socks on your hands', weird: 2 },
  { id: 'gong', icon: '🔔', text: 'Every meal starts with a dramatic gong', weird: 1, heat: 2 },
  { id: 'crack', icon: '🪨', text: 'Never step on a crack, ever', weird: 1 },
  { id: 'pineapple', icon: '🍍', text: 'Pineapple on pizza is sacred', weird: 0 },
  { id: 'sevens', icon: '7️⃣', text: 'Everything must come in groups of seven', weird: 1, faith: 1 },
  { id: 'sockfee', icon: '🧦', text: 'Donate one sock per week', weird: 1, income: 0.08 },
  { id: 'mirrors', icon: '🪞', text: 'All mirrors must be covered by a bedsheet', weird: 1 }
];

const CULT_COMMUNES = [
  { name: 'Your Living Room', icon: '🛋️', price: 0, cap: 6, upkeep: 0 },
  { name: 'Backyard Shed Commune', icon: '🛖', price: 3000, cap: 15, upkeep: 300 },
  { name: 'Abandoned Farmhouse', icon: '🏚️', price: 25000, cap: 45, upkeep: 2000 },
  { name: 'Desert Ranch', icon: '🌵', price: 120000, cap: 150, upkeep: 8000 },
  { name: 'Mountain Compound', icon: '🏔️', price: 600000, cap: 500, upkeep: 30000 },
  { name: 'Private Island', icon: '🏝️', price: 4000000, cap: 2500, upkeep: 150000 },
  { name: 'Hollowed-Out Volcano', icon: '🌋', price: 25000000, cap: 10000, upkeep: 800000 }
];

/* min = minimum commune tier */
const CULT_EXPANSIONS = [
  { id: 'coop', icon: '🐔', name: 'Chicken Coop', cost: 2000, min: 1, income: 500, desc: 'Sacred eggs. Occasional uprisings.' },
  { id: 'juice', icon: '🧃', name: 'Juice Bar of Truth', cost: 12000, min: 1, income: 3000, faith: 1, desc: 'Every smoothie comes with a revelation.' },
  { id: 'dome', icon: '🧘', name: 'Meditation Dome', cost: 15000, min: 2, cap: 10, faith: 2, desc: 'Excellent acoustics for chanting.' },
  { id: 'gift', icon: '🎁', name: 'Gift Shop', cost: 25000, min: 2, income: 6000, desc: 'Exit through the gift shop.' },
  { id: 'zoo', icon: '🐐', name: 'Petting Zoo of Prophecy', cost: 35000, min: 2, income: 1000, faith: 2, desc: 'Llamas predict the future (badly).' },
  { id: 'farm', icon: '🥕', name: 'Organic Farm', cost: 40000, min: 2, cap: 25, income: 4000, desc: 'Free food, free labor, free vibes.' },
  { id: 'bounce', icon: '🏰', name: 'Bouncy Castle of Enlightenment', cost: 50000, min: 2, faith: 2, desc: 'Nirvana is inflatable.' },
  { id: 'tub', icon: '♨️', name: 'Hot Tub of Truth', cost: 30000, min: 3, cap: 5, faith: 3, desc: 'Confessions come easy at 104 degrees.' },
  { id: 'statue', icon: '🗽', name: 'Gold Statue of the Leader', cost: 150000, min: 3, faith: 4, heat: 2, desc: 'Humble. Tasteful. 20 feet tall.' },
  { id: 'slide', icon: '🛝', name: 'Waterslide Temple', cost: 200000, min: 3, cap: 20, faith: 3, desc: 'Ascend by stairs, descend by slide.' },
  { id: 'bunker', icon: '🕳️', name: 'Underground Bunker', cost: 500000, min: 4, cap: 30, desc: 'For "emergencies." Has a secret tunnel.' },
  { id: 'pad', icon: '🛸', name: 'Spaceship Landing Pad', cost: 800000, min: 4, faith: 3, desc: 'Just in case. Free parking for aliens.' },
  { id: 'moat', icon: '🦈', name: 'Moat with Sharks', cost: 1500000, min: 4, heat: 3, desc: 'Great for security. Terrible for PR.' },
  { id: 'robot', icon: '🤖', name: 'Robot Butlers', cost: 2000000, min: 5, faith: 4, desc: 'They bow at the leader, endlessly.' },
  { id: 'jet', icon: '✈️', name: 'Private Jet "Cloud One"', cost: 5000000, min: 5, faith: 5, heat: 5, desc: 'Followers pay for it. Followers love it.' },
  { id: 'pyramid', icon: '🔺', name: 'Giant Pyramid', cost: 10000000, min: 5, cap: 200, income: 200000, faith: 6, desc: 'Ancient wisdom, new construction.' },
  { id: 'waterpark', icon: '🎢', name: 'Spiritual Water Park', cost: 15000000, min: 6, cap: 500, income: 900000, faith: 5, heat: 3, desc: 'Tickets sold to non-members. Churros are holy.' }
];

/* outcome texts: [great, okay, mishap] */
const CULT_RITUALS = [
  { id: 'chicken', icon: '🐓', name: 'Midnight Chicken Dance', cost: 50, faith: 6, text: [
    'We flapped our arms under the full moon. Even the neighbors joined from their windows.',
    'We danced the chicken dance until 2 a.m. Several elbows were harmed.',
    'The dance got out of control. A real chicken escaped and judged us.'] },
  { id: 'hug', icon: '🫂', name: 'Mass Group Hug', cost: 0, faith: 4, text: [
    'Forty people hugged for ten full minutes. Somebody cried. It was beautiful.',
    'We hugged. It was awkward but wholesome.',
    'The hug turned into a human pile. Nobody could find their shoes for an hour.'] },
  { id: 'salad', icon: '🥗', name: 'Sacred Salad Offering', cost: 300, faith: 5, text: [
    'We offered a salad to the heavens. A passing cloud looked pleased.',
    'The salad offering went off without a hitch. The croutons were controversial.',
    'A follower ate the offering. Chaos erupted.'] },
  { id: 'disco', icon: '🪩', name: 'Silent Disco Ascension', cost: 1500, faith: 8, text: [
    'We ascended through the power of silent disco. Nobody heard a word and everybody understood.',
    'The headphones were tuned to the wrong channel. We ascended to smooth jazz.',
    'Half the group heard polka. The other half heard whale sounds. There was a schism.'] },
  { id: 'tickle', icon: '🪶', name: 'Tickle Ceremony of Truth', cost: 0, faith: 4, text: [
    'The tickle ceremony exposed everyone\'s deepest truths and ticklish spots.',
    'We tickled each other until giggling filled the compound.',
    'Somebody tickled the wrong person. A feud now lives in the kitchen.'] },
  { id: 'pogo', icon: '🦘', name: 'Synchronized Pogo-Jumping', cost: 100, faith: 5, text: [
    'Two hundred pogo sticks, one heartbeat. The ground shook with enlightenment.',
    'The pogo-jumping went fine, apart from one sprained ankle.',
    'The pogo sticks went out of sync and the sacred lawn is destroyed.'] },
  { id: 'bonfire', icon: '🔥', name: 'Bonfire of Unwanted Gifts', cost: 200, faith: 6, heat: 3, text: [
    'We burned every ugly sweater we ever received. The smoke smelled like freedom.',
    'The bonfire burned bright. The fire department was mildly curious.',
    'The fire got a bit too big. A neighbor called it in.'] },
  { id: 'mud', icon: '🛁', name: 'Mud Bath of Rebirth', cost: 400, faith: 6, text: [
    'We emerged from the mud reborn, glowing and slightly itchy.',
    'The mud bath was warm, damp and weirdly relaxing.',
    'Somebody lost a shoe in the mud. We are still looking.'] },
  { id: 'naming', icon: '🧂', name: 'Naming Ceremony (Spice Rack)', cost: 0, faith: 5, text: [
    'Everyone was given a new name from the spice rack. Paprika is now our deputy.',
    'We renamed everyone after spices. Cumin was disappointed.',
    'Two members both got named Oregano. Bitter rivalry ensued.'] },
  { id: 'stare', icon: '👀', name: 'The Great Staring Contest', cost: 0, faith: 4, text: [
    'Nobody blinked for an hour. We saw God, or possibly just dry eyes.',
    'The staring contest ended in a many-way tie.',
    'Someone blinked first. Eleven people attacked them with glitter.'] }
];

const CULT_QUIRKS = [
  'insists she is a lighthouse', 'communicates only through interpretive dance', 'has named every spoon in the kitchen',
  'believes he is the reincarnation of a Roomba', 'collects belly-button lint for the altar', 'is convinced pigeons are spies',
  'writes angry reviews of the sunrise', 'speaks exclusively in rhetorical questions', 'carries a pet rock named Gerald',
  'thinks Tuesdays are a conspiracy', 'sleeps in the chicken coop "for the vibes"', 'has never once lost an argument with a houseplant',
  'refuses to use the word "the"', 'is sure the moon follows them personally'
];
const CULT_ADVICE = [
  'Never trust a stairway that goes down.', 'A pigeon on Tuesday means a refund on Friday.', 'The soup knows what you did.',
  'If you can see the future, close one eye to blur it.', 'Always whisper to the toaster before bed.', 'Three left socks make a prophecy.',
  'Say nothing and let the snacks speak.', 'Water is wet because it is nervous.'
];
/* [text, faith change, happiness change] */
const CULT_MINGLE = [
  ['A follower asked whether the moon is just a very large nightlight. I said yes. She wept with joy.', 1, 2],
  ['Two followers argued over who loves our leader more. I made them settle it with rock-paper-scissors.', 0, 2],
  ['A member showed me a drawing of me as a wizard. I have it framed now.', 2, 3],
  ['A follower asked for a blessing for her new car. I blessed it. It still won\'t start.', -1, 1],
  ['Somebody taught the chickens to bow. It is deeply unsettling and I love it.', 2, 3],
  ['A man asked me for the meaning of life. I said "soup." He cried and hugged my knees.', 2, 2],
  ['I judged a talent show. A member juggled and set his own sleeve on fire. We gave him first place.', 1, 3],
  ['A follower confessed that she had never liked the colander hats. We hugged and she kept wearing hers.', 1, 1]
];
