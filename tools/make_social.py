#!/usr/bin/env python3
"""Writes data/game/social.json: how settlers get on and what they say.

Conversations are built from these lines. Tokens: {a} the one saying the line, {b} the one hearing it,
{c} someone they talk about. The game colours every name by how the speaker
feels about that person (blue = likes them, red = doesn't).
"""
import json, pathlib
root = pathlib.Path(__file__).resolve().parent.parent

# trait pairs: how much two settlers' relationship moves per conversation
# ("*" = with anyone). Shared traits also help a little (same_trait).
PAIRS = [
    ["trait_christian", "trait_atheist", -6], ["trait_muslim", "trait_atheist", -5], ["trait_capitalist", "trait_communist", -8],
    ["trait_anarchist", "trait_monarchist", -8], ["trait_anarchist", "trait_soldier", -4], ["trait_animallover", "trait_animalhater", -8],
    ["trait_cleanfreak", "trait_prankster", -5], ["trait_lazy", "trait_workaholic", -6], ["trait_conspiracy", "trait_genius", -3],
    ["trait_chaosist", "trait_monarchist", -6], ["trait_woke", "trait_monarchist", -4], ["trait_paranoid", "trait_prankster", -4],
    ["trait_chef", "trait_foodie", 6], ["trait_farmer", "trait_treehugger", 5], ["trait_nurse", "trait_empath", 4], ["trait_romantic", "trait_charming", 4],
    ["trait_conspiracy", "trait_alien", 6], ["trait_ghosts", "trait_superstitious", 5], ["trait_gymbro", "trait_athletic", 5], ["trait_rockstar", "trait_daredevil", 3],
    ["trait_genius", "trait_detective", 3], ["trait_gossip", "trait_drama", 4],
    ["trait_charming", "*", 2], ["trait_empath", "*", 2], ["trait_hothead", "*", -2], ["trait_paranoid", "*", -1], ["trait_shy", "*", -1], ["trait_drama", "*", -1],
]

L = {
  "greet": ["Hey, {b}.", "Oh, {b}! Got a minute?", "Morning, {b}. Or whatever time it is.", "{b}. Just the person.", "Sit with me a bit, {b}?"],
  "greet_back": ["Hey yourself.", "Sure, {b}. What's up?", "Always, {b}.", "If it's quick.", "Go on then."],
  "good": ["I really like {c}. They make this place feel safe.", "{c} helped me without me even asking. Good heart.", "Honestly? {c} is the best of us.",
           "I trust {c}. That's not something I say lightly any more.", "{c} made me laugh yesterday. First time in weeks."],
  "bad": ["I don't trust {c}. Something about the way they look at the gate.", "{c} got on my nerves again today.", "If {c} says one more word to me I'll scream.",
          "Have you noticed {c} never does their share?", "{c} gives me the creeps, if I'm honest."],
  "neutral": ["What do you make of {c}?", "I haven't figured {c} out yet.", "{c} keeps to themselves, don't they?"],
  "agree": ["I know exactly what you mean.", "Yeah. Same.", "Couldn't agree more.", "You're not wrong."],
  "disagree": ["Really? I see it the other way.", "That's not fair, {b}.", "Hm. Not my experience at all.", "Careful. I like them."],
  "agree_bad": ["Ugh, don't get me started.", "So it's not just me.", "Keep your voice down, but yes."],
  "lore": [
    "They say the growth started in a stem-cell lab. Something meant to heal people.",
    "Do you ever hear it? The hive. A hum, when the wind's right.",
    "My cousin got a lump on his neck. Two weeks later he walked into the trees and didn't come back.",
    "The growth doesn't kill you. That's the worst part. It keeps you. Joins you to the rest.",
    "Saw one of them by the river. Half a person, half... that pink stuff. It was still humming.",
    "Before the fence, we used to check each other for lumps every night.",
    "The radio still gets one station. Just numbers, read out by someone who sounds very tired.",
    "Whatever's out there, it's getting closer every season. The trees past the wall look wrong.",
  ],
  "lore_by_trait": {
    "trait_genius": ["The growth isn't a disease. It's tissue that forgot how to stop. Tumours with a purpose.", "If I had a microscope I swear I could find out why it hums."],
    "trait_ghosts": ["The ones the hive took still talk. Quietly. They're not angry, just lonely.", "I heard my sister in the hum last night."],
    "trait_conspiracy": ["The lab was a cover. They KNEW what it would do. Ask yourself who profits.", "Nineteen seventy-seven. Look it up. Oh wait, you can't. Convenient."],
    "trait_alien": ["It's terraforming us. The hive is making the planet comfortable for someone else."],
    "trait_nurse": ["I saw the first cases come in. Lumps that grew overnight. We had no idea.", "Wash your hands and check your skin. Every day. I mean it."],
    "trait_christian": ["Some nights I think this is a test. Then I pray we're passing it."],
    "trait_soldier": ["We tried to burn it back in the first month. It just grew round the fire lines."],
    "trait_detective": ["Everyone who turns has the same scar on the back of the hand. Everyone. I've been keeping notes."],
    "trait_superstitious": ["Never sleep facing the trees. That's how it finds you."],
    "trait_farmer": ["The soil's still good. The growth doesn't touch plants, only people. Funny, that."],
  },
  "lore_reply": ["Don't. I'll never sleep.", "Yeah... I think about that too.", "Let's talk about something else.", "That's why we keep the gate shut.", "I've heard that too.", "You really believe that?"],
  "small": ["The fire's nice tonight.", "My back is killing me.", "I miss coffee. Real coffee.", "Do you think it'll rain?", "I had the strangest dream.",
            "What did you do, before?", "This place is starting to feel like home."],
  "small_by_trait": {
    "trait_chef": ["Give me salt and a pan and I'll make you cry, in a good way."], "trait_foodie": ["I'd kill for a cheeseburger. Not literally. Mostly."],
    "trait_gossip": ["You did NOT hear this from me, but..."], "trait_prankster": ["I put a frog in someone's boot this morning. Best day of my life."],
    "trait_rockstar": ["If I find a guitar out there, you're all getting a concert."], "trait_workaholic": ["Can't sit still. There's always something to fix."],
    "trait_lazy": ["Is it nap time? It feels like nap time."], "trait_nightowl": ["Night's the only time it's quiet enough to think."],
    "trait_treehugger": ["The old oak by the wall is my favourite. Don't let anyone chop it."], "trait_animallover": ["I saw a fox by the fence. I named him Gerald."],
  },
  "small_reply": ["Ha. Yeah.", "Me too.", "Tell me about it.", "Mm.", "You always say that.", "That's nice."],
  "flirt": ["You look good today, {b}. I mean it.", "I'm always glad when it's you I bump into.", "Has anyone told you you've got a great laugh?",
            "If the world wasn't ending, I'd ask you to dinner.", "I saved you the warm spot by the fire."],
  "flirt_yes": ["You're sweet, {b}.", "Stop it. ...Don't stop it.", "I'd say yes to that dinner.", "You're making me blush."],
  "flirt_no": ["Ha... okay. Anyway.", "That's kind, but no.", "Let's keep it friendly, {b}."],
  "partner": ["I'm glad I've got you, {b}.", "Stay close to me tonight?", "Whatever happens out there, it's us."],
  "partner_reply": ["Always.", "You and me.", "I'm not going anywhere."],
  "bye": ["Anyway. Back to it.", "Good talk.", "See you round, {b}.", "I should go.", "Take care of yourself."],
  # asking the player to pass on a love message
  "ask": ["Can I ask you something? Could you give {b} a message from me?", "Psst. Would you tell {b} something for me? I can't say it myself.",
          "I've been working up the nerve... could you pass a message to {b}?"],
  "message": ["I think about you all the time.", "You make this place feel like home.", "I'd like to sit by the fire with you tonight. Just us.",
              "I'm glad you came through that gate.", "You're the best thing that's happened since everything ended."],
  "deliver_yes": ["{a} said that? ...Tell them yes. Tell them I feel the same.", "Oh! I... I was hoping they would. Thank you.", "That's the nicest thing anyone's said in a long time."],
  "deliver_no": ["Oh. That's sweet, but I don't feel that way about {a}.", "Please tell {a} I'm flattered. Just... no.", "I like {a}, but not like that."],
}

out = {
    "note": "Generated by tools/make_social.py.",
    "talk_every": [18, 40],          # seconds between a settler looking for someone to talk to
    "line_seconds": 3.4,             # how long each line stays up
    "same_trait": 2, "housemates_daily": 4, "housemates_love": 2,
    "friend": 20, "best_friend": 50, "enemy": -20,
    "crush": 30, "partner": 60, "ask_chance": .35, "note_chance": .2,
    "pairs": PAIRS,
    "lines": L,
}
p = root / "data" / "game" / "social.json"
p.write_text(json.dumps(out, ensure_ascii=True, separators=(",", ":")))
print("wrote", p, p.stat().st_size, "bytes")
