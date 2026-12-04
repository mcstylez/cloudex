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


# Back-and-forth chats. Each is a list of [speaker, line]: "a" starts the topic, "b" answers.
# In a line, {a} is whoever says it and {b} whoever hears it.
CHATS = [
  [["a", "Do you remember what rain sounded like on a car roof?"], ["b", "Ugh, yes. Best sound in the world."], ["a", "I'd sit in the car park just to listen."], ["b", "That's oddly beautiful, {b}."]],
  [["a", "If you could have one thing back from before, what would it be?"], ["b", "Hot showers. No contest."], ["a", "I'd have said my dog."], ["b", "...Okay, the dog. The dog wins."]],
  [["a", "I tried to whistle at a bird this morning."], ["b", "And?"], ["a", "It whistled back. I think we're friends now."], ["b", "Don't get attached. Birds are fickle."]],
  [["a", "Who do you think snores the loudest in the cabin?"], ["b", "Not me."], ["a", "It's definitely you."], ["b", "Lies. Slander."]],
  [["a", "I counted the logs in the fence. Four hundred and twelve."], ["b", "Why would you do that?"], ["a", "Couldn't sleep."], ["b", "Next time wake me. I'll tell you a boring story."]],
  [["a", "What was your first job?"], ["b", "Paper round. Got chased by a goose every Tuesday."], ["a", "Every Tuesday?"], ["b", "Same goose. We had history."]],
  [["a", "Sometimes I forget what day it is."], ["b", "Does it matter any more?"], ["a", "I suppose not. It's just... Tuesday used to mean something."], ["b", "Make it mean something again. Tuesday is now pancake day."], ["a", "We don't have pancakes."], ["b", "Then it's pretend pancake day."]],
  [["a", "I found a book in the old shed. Half the pages are missing."], ["b", "What's it about?"], ["a", "A man who loses everything and builds a boat."], ["b", "How does it end?"], ["a", "Those are the missing pages."]],
  [["a", "Do you think there are other settlements out there?"], ["b", "There have to be."], ["a", "I hope they've got a doctor. And a piano."], ["b", "A piano? Priorities, {b}."]],
  [["a", "My hands have so many blisters."], ["b", "Let me see. ...Yeah, wrap those tonight."], ["a", "You sound like my mum."], ["b", "Your mum sounds sensible."]],
  [["a", "I had a dream we were all at the seaside."], ["b", "Was it nice?"], ["a", "Lovely. Then the sea started humming."], ["b", "Right. Never tell me your dreams again."]],
  [["a", "What's the first thing you'll do when this is over?"], ["b", "Sleep for a week."], ["a", "Then?"], ["b", "Eat for a week. Then sleep again."]],
  [["a", "I think the fox by the fence is getting braver."], ["b", "Don't feed it."], ["a", "I haven't. Much."], ["b", "{b}!"]],
  [["a", "Be honest. Am I a good cook?"], ["b", "...You're a brave cook."], ["a", "That's not the same thing."], ["b", "No. No it isn't."]],
  [["a", "Look at the sky tonight. You can see every star."], ["b", "No streetlights any more."], ["a", "The world ended and the sky got better."], ["b", "Funny how that works."]],
  [["a", "Want to hear a joke?"], ["b", "Is it the one about the chicken?"], ["a", "...No."], ["b", "It is, isn't it."], ["a", "It's a different chicken."]],
  [["a", "I miss music. Real music, loud."], ["b", "I can hum."], ["a", "Please don't."], ["b", "Too late. Hmm hmm hmmm..."]],
  [["a", "How long have you been out here now?"], ["b", "Lost count. You?"], ["a", "Long enough to stop flinching at every noise."], ["b", "That's progress, I suppose."]],
  [["a", "I'm going to plant flowers by the gate."], ["b", "Flowers? We need food."], ["a", "We need something to look at too."], ["b", "...Fine. Plant yellow ones."]],
  [["a", "Did you hear something last night? Past the wall."], ["b", "Just the wind."], ["a", "The wind doesn't hum."], ["b", "Let's not do this before breakfast."]],
  [["a", "What did you want to be when you were little?"], ["b", "An astronaut. You?"], ["a", "A dinosaur."], ["b", "A dinosaur isn't a job."], ["a", "Not with that attitude."]],
  [["a", "I made a list of everyone's birthdays."], ["b", "Why?"], ["a", "So we don't forget we're people."], ["b", "...Put mine down for a cake."]],
]
# small talk that uses what they actually do: {j} = their job, {f} = something they ate today
JOB_TALK = [
  [["a", "How's the {j} going?"], ["b", "Hard work. Good work, though."], ["a", "You're doing well. Everyone says so."]],
  [["a", "My back's killing me from all the {j}."], ["b", "Stretch before you start. Trust me."]],
  [["a", "We had {f} again."], ["b", "Better than nothing."], ["a", "I suppose. I'd kill for something different."]],
  [["a", "That {f} this morning wasn't bad, was it?"], ["b", "Honestly? I've had worse. Much worse."]],
]
# romance, by how far along they are
ROMANCE = {
  # one of them is falling for the other, the other doesn't know yet
  "crush": [
    [["a", "I, um. I saved you a seat by the fire. If you want it."], ["b", "Oh! Thanks, {b}."], ["a", "No reason. Just... it's warm there."]],
    [["a", "You've got something on your cheek. No, other side. ...There."], ["b", "Thanks."], ["a", "*clears throat* Right. Work. Lots of work to do."]],
    [["a", "Do you like stars? I know all the constellations. Well, three of them."], ["b", "Show me sometime."], ["a", "Really? I mean. Yes. Sure. Whenever."]],
    [["a", "I picked these flowers. For the table. For everyone. Not for anyone in particular."], ["b", "They're pretty."], ["a", "You think so? Good. Great. For the table."]],
  ],
  # both like each other
  "mutual": [
    [["a", "I keep finding excuses to work near you."], ["b", "I'd noticed."], ["a", "Is that... okay?"], ["b", "It's more than okay, {b}."]],
    [["a", "When I can't sleep, I think about you."], ["b", "What do you think about?"], ["a", "Your laugh, mostly."], ["b", "Then I'll laugh more. Just for you."]],
    [["a", "Walk with me along the fence tonight?"], ["b", "Just us?"], ["a", "Just us."], ["b", "I'd like that."]],
    [["a", "You look really nice today."], ["b", "I look the same as every day."], ["a", "Then you look nice every day."], ["b", "Stop it, you're making me blush."]],
    [["a", "Can I hold your hand? Just for a bit."], ["b", "...Okay."], ["a", "Your hands are cold."], ["b", "Then hold them longer."]],
  ],
  # partners: deeper talks
  "partners": [
    [["a", "Do you ever think about the future? Like, a real one?"], ["b", "With you? All the time."], ["a", "A little house. A garden. No fence."], ["b", "A dog that steals socks."], ["a", "Two dogs."], ["b", "Deal."]],
    [["a", "I'm scared of losing you. Out there."], ["b", "Hey. Look at me. I'm not going anywhere."], ["a", "You can't promise that."], ["b", "Then I promise I'll try. Every day."]],
    [["a", "I never told anyone this, but before all this I was so lonely."], ["b", "And now?"], ["a", "Now I've got you."], ["b", "Now you've got me. Always."]],
    [["a", "Good morning, love."], ["b", "Morning. You stole the blanket again."], ["a", "I was cold."], ["b", "You were a burrito. A blanket burrito."]],
    [["a", "Tell me something about you I don't know yet."], ["b", "I used to sing in a choir."], ["a", "No! Sing for me."], ["b", "Only if you never tell anyone."], ["a", "Your secret's safe with me, {b}."]],
    [["a", "If the hive ever... If I start changing..."], ["b", "Don't."], ["a", "I need to know you'd do what you have to."], ["b", "...I would. And then I'd never forgive the world."]],
    [["a", "I made you something. It's a ring. Out of wire. It's terrible."], ["b", "It's perfect."], ["a", "You don't have to wear it."], ["b", "Try and stop me."]],
  ],
}

# deeper relationships: arguments between people who can't stand each other, gifts, proposals, break-ups
DRAMA = {
  # an argument: "a" starts it
  "argue": [
    [["a", "You left the gate open again."], ["b", "I did not."], ["a", "Then who did? The infected?"], ["b", "Maybe! Ask them!"]],
    [["a", "Do you ever actually work, or just walk round looking busy?"], ["b", "Says the one who naps behind the woodpile."], ["a", "That was ONE time."]],
    [["a", "You took the last of the stew."], ["b", "There was plenty."], ["a", "There was plenty before you got to it."]],
    [["a", "Stop telling everyone what to do."], ["b", "Someone has to."], ["a", "It doesn't have to be you."]],
    [["a", "I heard what you said about me."], ["b", "Good. Saves me saying it twice."]],
    [["a", "Why are you always in my way?"], ["b", "Maybe stop standing where I'm going."]],
  ],
  # it boils over
  "fight": ["{a} shoved {b}, and it turned into a proper fight.", "{a} and {b} came to blows by the woodpile.", "Words turned to fists between {a} and {b}."],
  # someone flirts with a person who's taken, and their partner finds out
  "jealous": ["{a} saw {b} flirting with {c}, and isn't happy about it.", "{a} heard {b} was making eyes at {c}."],
  "gift": ["a bunch of wildflowers", "a little carved bird", "a smooth river stone", "a bracelet of plaited grass", "a pressed leaf in a scrap of paper", "the last sweet berries from the bush", "a drawing of the two of them", "a wooden spoon, whittled by hand"],
  "propose": ["{a} got down on one knee by the fire and asked {b} to marry them. {b} said yes!", "{a} made a ring out of wire and asked {b} to marry them. {b} cried and said yes!"],
  "wedding": "{a} and {b} got married. The whole settlement turned out to watch.",
  "breakup": ["{a} and {b} have broken up.", "It's over between {a} and {b}."],
  "divorce": "{a} and {b} have split up. The wire rings went in the fire.",
  "reunion": "{a} ran to meet {b} at the gate.",
}
out = {
    "note": "Generated by tools/make_social.py.",
    "talk_every": [18, 40],          # seconds between a settler looking for someone to talk to
    "line_seconds": 3.4,             # how long each line stays up
    "same_trait": 2, "housemates_daily": 4, "housemates_love": 2,
    "friend": 20, "best_friend": 50, "enemy": -20,
    "crush": 30, "partner": 60, "ask_chance": .35, "note_chance": .2,
    "pairs": PAIRS,
    "lines": L, "chats": CHATS, "job_talk": JOB_TALK, "romance": ROMANCE, "drama": DRAMA,
    # deeper relationships (see Social in web/template.html)
    "argue_chance": .55,               # chance someone who can't stand the other picks a fight instead of chatting
    "fight_below": -50, "fight_chance": .3,   # an argument turns physical when both are this hostile
    "jealous_chance": .5,              # chance a partner hears about a flirt
    "breakup_love": 25, "breakup_rel": -10,   # partners split when love falls below this, or they grow to dislike each other
    "propose_days": 4, "propose_love": 80, "propose_chance": .3,   # days together, love both ways, chance a night
    "drift_days": 3,                   # relationships drift back towards neutral after this many days without talking
    "gift_chance": .25, "gift_love": 6, "gift_rel": 4,
    "trip_bond": 5, "trip_hurt_bond": 5,      # travelling together, and getting hurt together, brings people closer
    "rival_daily": -2,                 # two people in love with the same person
    "work_friend": .1, "work_enemy": -.12, "worry": -.08,   # working beside a friend / an enemy, worrying about a partner away
    "reunion_love": 5, "wedding_rel": 3,
}
p = root / "data" / "game" / "social.json"
p.write_text(json.dumps(out, ensure_ascii=True, separators=(",", ":")))
print("wrote", p, p.stat().st_size, "bytes")
