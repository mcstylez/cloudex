#!/usr/bin/env python3
"""Generates data/feature_definitions/traits.json and checks that every trait is
balanced: social + drive + combat + looks + health - hunger == 0
(hunger is a cost: a higher number means the character gets hungry faster).
Fertility is a separate life stat and is not part of the balance."""
import json, pathlib

INK, WHITE = "ink", "#ffffff"
RED, GOLD, BLUE, GREEN, PINK = "#d8323a", "#e6b52c", "#3a72d8", "#3a9a4a", "#e870a8"

def heart(cx, cy, s, c): return ["heart", cx, cy, s, c]
def ring(cx, cy, r, th, c): return ["ring", cx, cy, r, th, c]
def circ(cx, cy, r, c): return ["circle", cx, cy, r, c]
def poly(pts, c): return ["poly", pts, c]
def line(pts, th, c): return ["line", pts, th, c]
def rect(x, y, w, h, c): return ["rect", x, y, w, h, c]
def star(cx, cy, ro, ri, n, c): return ["star", cx, cy, ro, ri, n, c]
def ell(cx, cy, rx, ry, rot, th, c): return ["ellipse", cx, cy, rx, ry, rot, th, c]
def arc(cx, cy, r, a0, a1, th, c, n=12):
    import math
    return line([[round(cx + math.cos(math.radians(a0 + (a1 - a0) * i / n)) * r, 2), round(cy - math.sin(math.radians(a0 + (a1 - a0) * i / n)) * r, 2)] for i in range(n + 1)], th, c)

CATEGORIES = [
    {"id": "sexuality", "name": "Sexuality", "color": "#e8a0c8", "exclusive": True},
    {"id": "job", "name": "Old Job", "color": "#d8b070", "exclusive": True},
    {"id": "body", "name": "Body", "color": "#90c8e8", "exclusive": False},
    {"id": "mind", "name": "Mind", "color": "#b8a0e0", "exclusive": False},
    {"id": "misc", "name": "Misc", "color": "#a0d0a0", "exclusive": False},
    {"id": "ideology", "name": "Ideology", "color": "#e8c070", "exclusive": True},
    {"id": "quirk", "name": "Quirk", "color": "#f0a070", "exclusive": False},
]

# stats: S social, D drive (work), C combat, L looks, Hg hunger (cost), H health, F fertility
T = []
def add(cat, tid, name, desc, icon, S=0, D=0, C=0, L=0, Hg=0, H=0, F=0, flags=None):
    T.append({"id": tid, "category": cat, "name": name, "desc": desc, "icon": icon,
              "stats": {k: v for k, v in [("social", S), ("drive", D), ("combat", C), ("looks", L), ("hunger", Hg), ("health", H), ("fertility", F)] if v},
              **({"flags": flags} if flags else {})})

# --- sexuality ---------------------------------------------------------------
add("sexuality", "trait_gay", "Gay", "Only into their own gender. Their gaydar has a perfect track record.",
    [arc(8, 10.5, 6, 0, 180, 1.3, RED), arc(8, 10.5, 4.6, 0, 180, 1.3, "#f28a1c"), arc(8, 10.5, 3.2, 0, 180, 1.3, "#f2d02c"), arc(8, 10.5, 1.8, 0, 180, 1.3, GREEN)])
add("sexuality", "trait_bi", "Bisexual", "Into more than one gender. Twice the options, twice the drama.",
    [heart(6.3, 8.5, 4.2, PINK), heart(9.7, 8.5, 4.2, BLUE)])
add("sexuality", "trait_ace", "Asexual", "Simply not into it. Cannot be charmed: flirting bounces straight off.",
    [heart(8, 9, -5, INK), poly([[8, 9], [6.2, 13.5], [9.8, 13.5]], INK)], flags=["charm_immune"])

# --- old jobs ----------------------------------------------------------------
add("job", "trait_unemployed", "Unemployed", "Between jobs since forever. World-class napper and job-board refresher.",
    [circ(7, 8, 5, "#f2d02c"), circ(9, 6.8, 4.2, "cat"), line([[10, 9.5], [13, 9.5], [10, 13], [13, 13]], 1.1, INK)], S=1, D=-3, Hg=-1, H=1)
add("job", "trait_soldier", "Ex-Soldier", "Wakes at 5am, folds socks into perfect squares and eats like a horse.",
    [poly([[3, 10], [3.6, 6.5], [6, 4], [10, 4], [12.4, 6.5], [13, 10]], GREEN), rect(1.8, 9.6, 12.4, 2.2, "#2a6a32")], S=-1, D=1, C=3, Hg=2, H=-1)
add("job", "trait_chef", "Ex-Chef", "Shouts 'YES CHEF' at nobody and taste-tests everything twice.",
    [circ(5.5, 6, 2.6, WHITE), circ(8, 4.8, 3, WHITE), circ(10.5, 6, 2.6, WHITE), rect(5, 6.5, 6, 6, WHITE), line([[5, 10.5], [11, 10.5]], .6, "#c8c8c8")], S=1, D=2, L=-1, Hg=2)
add("job", "trait_nurse", "Ex-Nurse", "Can patch up anyone and has seen things that cannot be unseen.",
    [circ(8, 8, 6, WHITE), rect(6.6, 4, 2.8, 8, RED), rect(4, 6.6, 8, 2.8, RED)], D=1, C=-2, Hg=2, H=3)
add("job", "trait_clerk", "Office Clerk", "Twelve years in a cubicle. Thrives on spreadsheets, wilts in sunlight.",
    [rect(2.5, 6, 11, 7.5, "#7a4a22"), line([[6, 6], [6, 4], [10, 4], [10, 6]], 1, INK), rect(7, 8.5, 2, 1.5, GOLD)], S=-1, D=2, C=-1)
add("job", "trait_farmer", "Farmer", "Up before the rooster. Strong hands, muddy boots, opinions about rain.",
    [line([[8, 14], [8, 4]], 1.1, "#8a5a2a"), line([[5, 7], [5, 3]], .9, "#9a9a9a"), line([[8, 7], [8, 3]], .9, "#9a9a9a"), line([[11, 7], [11, 3]], .9, "#9a9a9a"), line([[5, 7], [11, 7]], .9, "#9a9a9a")], S=-1, D=1, C=1, L=-2, H=1)
add("job", "trait_influencer", "Influencer", "Used to film 'what I eat in a day'. Has never once eaten in silence.",
    [rect(5, 2.5, 6, 11, INK), rect(5.8, 3.6, 4.4, 8, "#7ac8f0"), star(8, 7.6, 2, .9, 5, GOLD)], S=2, D=-3, C=-2, L=3)
add("job", "trait_monk", "Monk", "Took vows of silence and celibacy. Broke the first one, never the second. Fertility gone for good.",
    [rect(6, 7, 4, 7, "#f4f0e0"), poly([[8, 2], [9.6, 5], [8, 6.6], [6.4, 5]], "#f28a1c"), line([[8, 6.6], [8, 7.2]], .5, INK)], S=-2, D=2, L=-1, Hg=-1, F=-999)

# --- body --------------------------------------------------------------------
add("body", "trait_strong", "Strong", "Can open any jar. Gets asked to help move house every single weekend.",
    [line([[4, 8], [12, 8]], 1.2, "#5a5a5a"), rect(2, 5, 2.6, 6, INK), rect(11.4, 5, 2.6, 6, INK)], S=-1, C=3, Hg=2)
add("body", "trait_frail", "Frail", "Built like a breadstick. Eats like a bird and catches every cold going.",
    [poly([[11.5, 2.5], [13, 4], [6, 12], [4.5, 12.5], [5, 11]], WHITE), line([[4, 13], [11, 4]], .6, "#9a9a9a")], S=1, C=-3, L=1, Hg=-2, H=-1)
add("body", "trait_athletic", "Athletic", "Runs 10k before breakfast and will tell you about it. Then eats three breakfasts.",
    [ring(8, 9, 5, 1.2, INK), rect(7.2, 2, 1.6, 2, INK), line([[8, 9], [8, 5.8]], 1, RED), line([[8, 9], [10.4, 10.2]], 1, INK)], D=-2, C=1, L=1, Hg=2, H=2)
add("body", "trait_gorgeous", "Gorgeous", "Unfairly attractive. Mirrors lose arguments with them.",
    [star(7, 8, 5, 1.4, 4, GOLD), star(12, 4, 2.4, .7, 4, WHITE), star(12.5, 12, 1.8, .5, 4, WHITE)], S=1, D=-2, C=-2, L=3)
add("body", "trait_ironstomach", "Iron Stomach", "Can eat anything, including that thing at the back of the fridge. Smells like it too.",
    [line([[4, 3], [4, 13]], 1, "#9a9a9a"), line([[2.8, 3], [2.8, 6.5], [5.2, 6.5], [5.2, 3]], .7, "#9a9a9a"), poly([[11, 3], [13, 3.5], [12.6, 9], [11.6, 9]], "#9a9a9a"), line([[12, 9], [12, 13]], 1, "#9a9a9a"), ring(8, 8, 2.4, .9, INK)], S=-2, L=-1, Hg=-2, H=1)
add("body", "trait_metabolism", "Fast Metabolism", "Burns food like a furnace. Always hungry, never gains a gram.",
    [poly([[8, 1.8], [12, 7], [11.5, 11.5], [8, 14], [4.5, 11.5], [4, 7], [6.5, 9]], "#f28a1c"), poly([[8, 7], [10, 10.5], [8, 13], [6, 10.5]], "#f2d02c")], C=1, L=2, Hg=3)
add("body", "trait_clumsy", "Clumsy", "Trips over perfectly flat ground. Adorably, mostly.",
    [poly([[3, 12], [6, 6], [8, 4], [10, 6], [13, 12], [10.5, 9], [8, 12.5], [5.5, 9]], "#f2d02c"), line([[8, 4], [8, 2.5]], .9, "#7a5a1a")], S=2, C=-2, L=1, H=-1)

# --- mind --------------------------------------------------------------------
add("mind", "trait_charming", "Charming", "Could sell sand in a desert. Gets free drinks, forgets to go to work.",
    [heart(8, 8.5, 5.5, RED), star(12.5, 3.5, 2.2, .6, 4, WHITE)], S=3, D=-1, C=-1, Hg=1)
add("mind", "trait_shy", "Shy", "Says 'you too' when the waiter says enjoy your meal. Gets loads done alone.",
    [circ(8, 8, 6, "#f6d3b3"), circ(6, 7.5, .8, INK), circ(10, 7.5, .8, INK), ell(5, 10, 1.4, .8, 0, 1.6, "#f08a8a"), ell(11, 10, 1.4, .8, 0, 1.6, "#f08a8a"), line([[7, 11], [9, 11]], .6, INK)], S=-3, D=2, H=1)
add("mind", "trait_genius", "Genius", "IQ off the charts, coordination off the table.",
    [circ(8, 6.5, 4.6, "#f2d02c"), rect(6.2, 10.5, 3.6, 3, "#9a9a9a"), line([[6.2, 11.6], [9.8, 11.6]], .5, INK), line([[7, 7.5], [8, 5.5], [9, 7.5]], .6, "#c87a1a")], S=-1, D=2, C=-2, H=1)
add("mind", "trait_lazy", "Lazy", "Professional relaxer. Lives a long, calm and spectacularly unproductive life.",
    [line([[3, 4], [7, 4], [3, 8], [7, 8]], 1.1, INK), line([[8.5, 8], [11.5, 8], [8.5, 11], [11.5, 11]], .9, INK), line([[12, 11.5], [14, 11.5], [12, 13.5], [14, 13.5]], .7, INK)], D=-3, Hg=-1, H=2)
add("mind", "trait_workaholic", "Workaholic", "Answers emails in their sleep. Literally.",
    [rect(4, 6.5, 6.5, 7, WHITE), ring(11.6, 9.8, 1.8, 1, WHITE), rect(4, 6.5, 6.5, 2, "#7a4a22"), line([[5.5, 5.5], [6, 3.5], [5.5, 2]], .6, "#9a9a9a"), line([[8.5, 5.5], [9, 3.5], [8.5, 2]], .6, "#9a9a9a")], S=-1, D=3, H=-2)
add("mind", "trait_hothead", "Hothead", "Short fuse, long memory. Do not take the last biscuit.",
    [circ(8, 9.5, 5, RED), line([[5.5, 8], [7, 9]], .8, INK), line([[10.5, 8], [9, 9]], .8, INK), line([[6.5, 12], [8, 11.2], [9.5, 12]], .7, INK), poly([[11, 2], [13.5, 4.5], [12, 5], [13, 7], [10.5, 4.5], [12, 4]], "#f2d02c")], S=-2, C=2)
add("mind", "trait_empath", "Empath", "Feels everyone's feelings. Cries at adverts and can't hurt a fly.",
    [poly([[8, 2], [11.5, 8.5], [11.6, 10.4], [10.4, 12.6], [8, 13.6], [5.6, 12.6], [4.4, 10.4], [4.5, 8.5]], BLUE), circ(6.8, 9.5, 1, "#bfe0ff")], S=2, C=-3, H=1)
add("mind", "trait_paranoid", "Paranoid", "Knows the birds are watching. Always prepared, never invited.",
    [ell(8, 8, 6, 3.6, 0, 0, WHITE), circ(8, 8, 2.6, GREEN), circ(8, 8, 1.2, INK), ell(8, 8, 6, 3.6, 0, 1, INK)], S=-2, C=1, H=1)

# --- misc --------------------------------------------------------------------
add("misc", "trait_cannibal", "Cannibal", "Never goes hungry in a crisis. Please don't ask what's in the stew.",
    [circ(6.5, 7, 4.2, "#a0522d"), line([[8.8, 9.3], [12.5, 13]], 1.6, WHITE), circ(13.2, 12.2, 1, WHITE), circ(12.2, 13.6, 1, WHITE)], S=-3, C=1, L=-1, Hg=-3)
add("misc", "trait_polygamist", "Polygamist", "Hooks up with absolutely everyone. Their family tree is more of a family hedge.",
    [heart(5, 6, 3.4, RED), heart(11, 6, 3.4, PINK), heart(8, 11, 3.4, "#f28a1c")], S=2, D=-2, L=1, H=-1, F=1, flags=["hooks_up_with_everyone"])
add("misc", "trait_fertile", "Fertile", "Very, very fertile. Babies appear if they so much as wink.",
    [ell(8, 8.5, 4.2, 5.4, 0, 0, WHITE), ell(8, 8.5, 4.2, 5.4, 0, .8, INK), line([[8, 6], [8, 11]], 1, GREEN), line([[5.5, 8.5], [10.5, 8.5]], 1, GREEN)], Hg=1, H=1, F=2)
add("misc", "trait_infertile", "Infertile", "No little ones on the way. More money, more naps, fewer crayons on the walls.",
    [ell(8, 8.5, 4.2, 5.4, 0, 0, WHITE), ell(8, 8.5, 4.2, 5.4, 0, .8, INK), line([[4, 13], [12, 4]], 1.2, RED)], S=1, D=1, L=-1, H=-1, F=-2)
add("misc", "trait_accident", "Bike Accident", "A tragic bicycle accident involving a certain area. Rides standing up now. Fertility gone for good.",
    [ring(4, 11, 2.8, .9, INK), ring(12, 11, 2.8, .9, INK), line([[4, 11], [7, 6], [12, 11], [8, 11], [7, 6], [11, 6]], .8, RED), line([[6, 5], [8, 5]], .9, INK), star(13, 3, 2, .6, 6, "#f2d02c")], S=-1, D=1, C=1, L=-1, F=-999)

# --- ideology (the religious ones describe the household they grew up in) ---
add("ideology", "trait_christian", "Traditional Christian", "Raised in a traditional Christian household. Learnt the value of hard work, but not much about portion control at Sunday lunch.",
    [rect(7, 2, 2, 12, WHITE), rect(4, 5, 8, 2, WHITE)], S=1, D=2, Hg=3)
add("ideology", "trait_muslim", "Traditional Muslim", "Raised in a traditional Muslim household. Learnt discipline and healthy habits, but not much about throwing a punch.",
    [circ(7, 8, 5.4, WHITE), circ(9, 7.2, 4.6, "cat"), star(11.5, 7.5, 2.2, .9, 5, WHITE)], C=-3, H=3)
add("ideology", "trait_sikh", "Traditional Sikh", "Raised in a traditional Sikh household. Learnt courage and to stand up for others, but not much about small talk.",
    [ring(8, 9, 3.8, 1, INK), poly([[8, 1.5], [9, 4], [8.8, 13], [8, 14.5], [7.2, 13], [7, 4]], "#5a6a7a"), arc(8, 9, 5.6, 200, 340, .9, INK), arc(8, 9, 5.6, -160, -20, .9, INK)], S=-2, C=3, Hg=1)
add("ideology", "trait_atheist", "Atheist", "Raised in a no-nonsense atheist household. Learnt to win any debate at a party, but not much about looking after themselves.",
    [ell(8, 8, 6, 2.2, 0, .8, BLUE), ell(8, 8, 6, 2.2, 60, .8, BLUE), ell(8, 8, 6, 2.2, 120, .8, BLUE), circ(8, 8, 1.4, RED)], S=3, H=-3)
add("ideology", "trait_anarchist", "Anarchist", "No gods, no masters, no bedtime. Spray-paints the letter A on things.",
    [ring(8, 8, 5.6, 1.1, INK), line([[4, 13.5], [8, 2.5], [12, 13.5]], 1.2, RED), line([[3, 9.5], [13, 9.5]], 1.1, RED)], D=-2, C=2)
add("ideology", "trait_communist", "Communist", "Shares everything, including your snacks. Owns exactly one grey outfit.",
    [star(8, 8.5, 6, 2.4, 5, RED)], S=2, D=1, L=-3)
add("ideology", "trait_capitalist", "Capitalist", "Sees a kid's lemonade stand as a hostile takeover opportunity.",
    [ell(8, 12, 5, 1.6, 0, 0, GOLD), ell(8, 9.5, 5, 1.6, 0, 0, GOLD), ell(8, 7, 5, 1.6, 0, 0, GOLD), ell(8, 4.5, 5, 1.6, 0, 0, "#f2d880"), ell(8, 4.5, 5, 1.6, 0, .6, "#a07a10")], S=-2, D=3, H=-1)
add("ideology", "trait_monarchist", "Monarchist", "Keeps a portrait of the royals in their wallet. Pinky up at all times.",
    [poly([[2.5, 12], [2.5, 4.5], [5.5, 8], [8, 3], [10.5, 8], [13.5, 4.5], [13.5, 12]], GOLD), circ(8, 9.5, 1, RED), circ(5, 10, .8, BLUE), circ(11, 10, .8, BLUE)], S=1, D=-2, C=-1, L=2)
add("ideology", "trait_chaosist", "Chaosist", "Lives to cause as much chaos as possible. Unplugs the router 'just to see what happens'.",
    [line([[8, 1.5], [8, 14.5]], 1, "#7a40c0"), line([[1.5, 8], [14.5, 8]], 1, "#7a40c0"), line([[3.4, 3.4], [12.6, 12.6]], 1, "#7a40c0"), line([[12.6, 3.4], [3.4, 12.6]], 1, "#7a40c0"), circ(8, 8, 2.4, INK)], S=-2, C=3, H=-1)

# --- quirks: built for funny interactions later (flags drive the gameplay) ---
add("quirk", "trait_woke", "Woke", "Extremely socially aware. Will gently explain why your breakfast is problematic.",
    [circ(8, 8, 5.5, "#f2d02c"), circ(6, 7, .8, INK), circ(10, 7, .8, INK), line([[5.5, 10.5], [8, 11.5], [10.5, 10.5]], .7, INK), line([[4, 3.5], [6.5, 4.6]], .8, INK), line([[12, 3.5], [9.5, 4.6]], .8, INK)], S=1, D=1, C=-2, flags=["lectures_others"])
add("quirk", "trait_animallover", "Animal Lover", "Every animal's best friend. Has never walked past a dog without stopping to say hello.",
    [circ(8, 9.5, 3.6, "#8a5a2a"), circ(4.4, 5.6, 1.6, "#8a5a2a"), circ(7, 4, 1.6, "#8a5a2a"), circ(9.8, 4, 1.6, "#8a5a2a"), circ(12.2, 5.8, 1.6, "#8a5a2a"), heart(8, 9.4, 3, PINK)], S=1, D=-2, H=1, flags=["befriends_animals"])
add("quirk", "trait_animalhater", "Animal Hater", "Animals can sense it. Cats hiss, dogs growl and pigeons hold grudges.",
    [circ(8, 9.5, 3.6, "#8a5a2a"), circ(4.4, 5.6, 1.6, "#8a5a2a"), circ(7, 4, 1.6, "#8a5a2a"), circ(9.8, 4, 1.6, "#8a5a2a"), circ(12.2, 5.8, 1.6, "#8a5a2a"), line([[3, 13], [13, 3]], 1.4, RED)], S=-1, C=2, L=-1, flags=["scares_animals"])
add("quirk", "trait_treehugger", "Tree Hugger", "Talks to trees and swears they talk back. The calmest person in any forest.",
    [circ(8, 6, 4.6, GREEN), circ(5, 8, 3, "#2f8a3a"), circ(11, 8, 3, "#2f8a3a"), rect(7, 9, 2, 5, "#8a5a2a"), heart(8, 6, 2.6, PINK)], S=-1, D=-1, H=2, flags=["talks_to_trees"])
add("quirk", "trait_alien", "Alien Contact", "Was abducted in 2011 and insists the aliens were 'very polite about it'.",
    [ell(8, 9, 6.5, 2.2, 0, 0, "#9a9aaa"), ell(8, 7, 3.4, 2.6, 0, 0, "#9ae0c0"), circ(8, 6.6, 1.6, "#3ab060"), circ(7.4, 6.2, .5, INK), circ(8.8, 6.2, .5, INK), line([[5, 11], [3, 14]], .7, "#f2d02c"), line([[11, 11], [13, 14]], .7, "#f2d02c")], S=-2, C=1, H=1, flags=["alien_contact"])
add("quirk", "trait_conspiracy", "Conspiracy Theorist", "Birds aren't real and the moon is a projector. Has the charts to prove it.",
    [rect(2.5, 3, 11, 10, WHITE), line([[4, 5], [8, 9], [12, 5]], .6, RED), line([[4, 11], [8, 9], [12, 11]], .6, RED), circ(8, 9, 1.1, RED), circ(4, 5, .8, INK), circ(12, 5, .8, INK), circ(4, 11, .8, INK), circ(12, 11, .8, INK)], S=-2, D=2, flags=["spreads_rumours"])
add("quirk", "trait_drama", "Drama Magnet", "Wherever they go, drama follows. Reality TV producers have them on speed dial.",
    [ell(5.5, 8, 3.4, 4, 0, 0, WHITE), ell(10.5, 8, 3.4, 4, 0, 0, "#f2d02c"), circ(4.4, 7, .6, INK), circ(6.6, 7, .6, INK), line([[4.4, 10.5], [5.5, 9.6], [6.6, 10.5]], .5, INK), circ(9.4, 7, .6, INK), circ(11.6, 7, .6, INK), line([[9.4, 9.6], [10.5, 10.5], [11.6, 9.6]], .5, INK)], S=2, D=-1, H=-1, flags=["causes_drama"])
add("quirk", "trait_ghosts", "Ghost Whisperer", "Sees ghosts everywhere. Most of them just want to complain about property prices.",
    [poly([[4, 14], [4, 7], [5.5, 3.6], [8, 2.5], [10.5, 3.6], [12, 7], [12, 14], [10.5, 12.5], [9, 14], [8, 12.5], [7, 14], [5.5, 12.5]], WHITE), circ(6.6, 7, .8, INK), circ(9.4, 7, .8, INK), ell(8, 9.8, .8, 1.1, 0, 0, INK)], S=-1, C=1, flags=["sees_ghosts"])
add("quirk", "trait_prankster", "Prankster", "Whoopee cushion in every pocket. Everyone loves them right up until they don't.",
    [ell(8, 9, 6, 4, 0, 0, PINK), ell(8, 9, 6, 4, 0, .7, INK), poly([[7, 4.5], [9, 4.5], [9.5, 2.5], [6.5, 2.5]], PINK), line([[2, 3], [4, 5]], .6, INK), line([[14, 3], [12, 5]], .6, INK)], S=2, D=-1, L=-1, flags=["pranks_others"])
add("quirk", "trait_romantic", "Hopeless Romantic", "Falls in love at least twice a day. Has written three poems about the bus driver.",
    [heart(8, 8.5, 6, RED), line([[2, 13], [14, 3]], .9, GOLD), poly([[13, 2.5], [15, 2], [14.4, 4]], GOLD)], S=1, D=-2, L=1, flags=["falls_in_love"])
add("quirk", "trait_gymbro", "Gym Bro", "Asks if you even lift. Drinks protein shakes for breakfast, lunch and dinner.",
    [rect(5.5, 3, 5, 10, "#3a72d8"), rect(5, 2, 6, 2, INK), rect(6.5, 6.5, 3, 3, WHITE)], S=-1, C=2, L=1, Hg=2, flags=["challenges_others"])
add("quirk", "trait_foodie", "Foodie", "Photographs every meal before eating it. Knows the best taco place in any town.",
    [poly([[2.5, 10], [13.5, 10], [12, 13.5], [4, 13.5]], WHITE), circ(5.5, 8.5, 2, RED), circ(8.5, 7.6, 2.2, "#f28a1c"), circ(11, 8.6, 1.8, GREEN)], S=1, L=1, Hg=2)
add("quirk", "trait_gossip", "Gossip", "Knows everybody's secrets and is spectacularly bad at keeping them.",
    [ell(7, 7, 5.5, 4, 0, 0, WHITE), ell(7, 7, 5.5, 4, 0, .7, INK), poly([[4, 10], [3, 13.5], [7, 10.6]], WHITE), circ(5, 7, .7, INK), circ(7, 7, .7, INK), circ(9, 7, .7, INK)], S=2, D=-2, flags=["spreads_rumours"])
add("quirk", "trait_cleanfreak", "Clean Freak", "Disinfects the disinfectant. Has strong opinions about shoes indoors.",
    [rect(5.5, 5, 5, 9, "#7ac8f0"), rect(6.5, 2.5, 3, 2.6, "#3a72d8"), line([[9.5, 3.5], [12.5, 3.5]], .8, "#3a72d8"), star(8, 9.5, 2, .7, 4, WHITE)], S=-2, H=2)
add("quirk", "trait_nightowl", "Night Owl", "Wide awake at 3am, a zombie at 9am. Raids the fridge at midnight.",
    [circ(8, 8.5, 5.4, "#8a6a4a"), circ(6, 7.5, 2, WHITE), circ(10, 7.5, 2, WHITE), circ(6, 7.5, 1, INK), circ(10, 7.5, 1, INK), poly([[7.2, 9.6], [8.8, 9.6], [8, 11]], GOLD), poly([[3.5, 4.5], [5, 2], [6, 4.5]], "#8a6a4a"), poly([[10, 4.5], [11, 2], [12.5, 4.5]], "#8a6a4a")], D=1, Hg=1)
add("quirk", "trait_daredevil", "Daredevil", "Will try any stunt once. Has broken more bones than most people have.",
    [poly([[2, 13], [7, 3], [9, 7], [14, 2], [10, 13]], "#f28a1c"), poly([[5, 13], [8, 7], [9.5, 10], [11, 13]], "#f2d02c")], C=2, L=1, H=-3, flags=["accepts_dares"])
add("quirk", "trait_superstitious", "Superstitious", "Never walks under ladders and owns fourteen lucky charms, none of which work.",
    [heart(5.6, 6, 3.4, GREEN), heart(10.4, 6, 3.4, GREEN), heart(5.6, 10.4, -3.4, GREEN), heart(10.4, 10.4, -3.4, GREEN), line([[8, 8], [9.5, 14]], .8, "#2a6a32")], D=-1, H=1)
add("quirk", "trait_pirate", "Pirate at Heart", "Says 'arr' completely unironically. Buries their valuables in the back garden.",
    [poly([[3, 7], [8, 2.5], [13, 7]], INK), circ(8, 10, 4, "#f6d3b3"), ell(6.4, 9.6, 1.4, 1.2, 0, 0, INK), line([[3.5, 8], [12.5, 11]], .5, INK), circ(9.8, 9.6, .6, INK), circ(8, 5, .8, WHITE)], S=1, D=-2, C=1, flags=["hunts_treasure"])
add("quirk", "trait_detective", "Wannabe Detective", "Investigates everything, including who ate the last yoghurt.",
    [ring(6.5, 6.5, 4, 1.2, INK), circ(6.5, 6.5, 3.2, "#bfe8ff"), line([[9.4, 9.4], [13.5, 13.5]], 1.8, "#8a5a2a")], S=-1, D=2, C=-1, flags=["investigates"])
add("quirk", "trait_rockstar", "Rock Star", "Plays air guitar at funerals. Destined for fame, or at least for noise complaints.",
    [poly([[3, 12], [5, 8], [8, 9], [7, 12], [5, 14]], RED), line([[6, 10.5], [13, 3]], 1, "#8a5a2a"), rect(12, 1.6, 2.4, 2.4, INK), star(12, 11, 2, .8, 5, GOLD)], S=2, D=-2, L=1, H=-1, flags=["plays_music"])

NEW_MISC = set(['trait_greenthumb', 'trait_woodsman', 'trait_picky', 'trait_forager', 'trait_packrat', 'trait_storyteller', 'trait_peacemaker', 'trait_grudge', 'trait_insomniac', 'trait_lucky', 'trait_butterfingers', 'trait_handy', 'trait_teacher', 'trait_loner', 'trait_butterfly', 'trait_matchmaker', 'trait_sweettooth', 'trait_survivalist', 'trait_homebody', 'trait_lighteater'])
# --- misc traits with no stat changes: they only change how the game plays (see FX below)
add("misc", "trait_greenthumb", "Green Thumb", "Plants grow just to impress them. Talks to seedlings in a soothing voice.",
    [line([[8, 14], [8, 6]], 1.2, GREEN), ell(5.5, 6.5, 2.6, 1.4, -30, 0, GREEN), ell(10.5, 5, 2.6, 1.4, 30, 0, "#5ab84a"), circ(8, 4, 1.4, GOLD)])
add("misc", "trait_woodsman", "Woodsman", "Can fell a tree in their sleep. Smells permanently of pine.",
    [line([[4, 14], [11, 4]], 1.4, "#8a5a2a"), poly([[9, 2.5], [14, 4], [12.5, 8], [10.5, 5.5]], "#b8c0c8")])
add("misc", "trait_picky", "Picky Eater", "Won't touch anything raw. Separates their peas from their carrots.",
    [ell(8, 10, 6, 3, 0, 0, WHITE), ell(8, 10, 6, 3, 0, .7, INK), circ(6, 9.5, 1.2, GREEN), circ(10, 9.5, 1.2, "#f28a1c"), line([[3, 3], [13, 13]], 1.1, RED)])
add("misc", "trait_forager", "Forager", "Comes back from every walk with pockets full of something edible.",
    [poly([[3, 7], [13, 7], [11.5, 13.5], [4.5, 13.5]], "#b08850"), circ(6, 6, 1.8, RED), circ(9, 5.2, 1.8, GREEN), circ(11.5, 6.2, 1.5, "#f28a1c")])
add("misc", "trait_packrat", "Pack Rat", "Never throws anything away, which is suddenly very useful.",
    [rect(3, 6, 10, 7.5, "#a0703a"), line([[3, 9], [13, 9]], .8, INK), rect(4, 3.5, 3, 3, "#c8a070"), rect(8.5, 2.5, 3.5, 4, "#8a5a2a")])
add("misc", "trait_storyteller", "Storyteller", "Every chat turns into a tale. Everyone leaves the fire smiling.",
    [rect(3, 4, 10, 8.5, "#7a2a2a"), rect(4, 5, 3.8, 6.5, WHITE), rect(8.2, 5, 3.8, 6.5, WHITE), star(8, 2.5, 2, .8, 5, GOLD)])
add("misc", "trait_peacemaker", "Peacemaker", "Calms every argument. Nobody can stay cross around them.",
    [ell(8, 8.5, 4.5, 3, 0, 0, WHITE), circ(11.5, 7, 1.8, WHITE), line([[12.8, 7.2], [14.4, 7.6]], .8, GOLD), line([[5, 9], [3, 12]], .8, GREEN), ell(3.5, 11, 1.4, .7, 30, 0, GREEN)])
add("misc", "trait_grudge", "Grudge Holder", "Remembers every slight since 1998. Forgives slowly, if ever.",
    [rect(4, 3, 8, 10, WHITE), line([[5.5, 5.5], [10.5, 5.5]], .7, INK), line([[5.5, 8], [10.5, 8]], .7, INK), line([[5.5, 10.5], [9, 10.5]], .7, RED)])
add("misc", "trait_insomniac", "Insomniac", "Never sleeps. Ever. They look awful, but the night shift is covered.",
    [circ(5.5, 8, 3, WHITE), circ(10.5, 8, 3, WHITE), circ(5.5, 8, 1.6, INK), circ(10.5, 8, 1.6, INK), line([[3, 11.5], [8, 11.5]], .7, "#8a6a9a"), line([[8, 11.5], [13, 11.5]], .7, "#8a6a9a")])
add("misc", "trait_lucky", "Lucky", "Finds coins in the grass and wins every coin toss. Some days everything goes right.",
    [heart(5.6, 6, 3.4, GREEN), heart(10.4, 6, 3.4, GREEN), heart(5.6, 10.4, -3.4, GREEN), heart(10.4, 10.4, -3.4, GREEN), star(13, 3, 1.8, .6, 5, GOLD)])
add("misc", "trait_butterfingers", "Butterfingers", "Drops things. Plates, hammers, the occasional whole pot of stew.",
    [rect(4, 4, 6, 5, "#5a5a60"), line([[10, 6], [13, 4]], .9, "#5a5a60"), circ(6, 12, 1.4, "#b0602a"), circ(9, 13, 1, "#b0602a"), circ(11.5, 11.5, 1.2, "#b0602a")])
add("misc", "trait_handy", "Handy", "Can fix anything with a bit of string and a stern look.",
    [line([[4, 13], [10, 7]], 1.4, "#a87040"), rect(8.5, 3.5, 5, 3, "#5a6068"), line([[3, 3], [6, 6]], 1.2, "#b8c0c8"), circ(3, 3, 1.4, "#b8c0c8")])
add("misc", "trait_teacher", "Teacher", "Shows everyone the right way to do it, whether they asked or not.",
    [rect(2.5, 3, 11, 7.5, "#2a5a3a"), line([[4, 6], [8, 6]], .7, WHITE), line([[4, 8], [10, 8]], .7, WHITE), line([[6, 10.5], [5, 14]], .9, "#8a5a2a"), line([[10, 10.5], [11, 14]], .9, "#8a5a2a")])
add("misc", "trait_loner", "Loner", "Works best with nobody watching. Small talk is their nightmare.",
    [circ(8, 6, 2.6, "#7a8a9a"), poly([[4, 14], [5, 9.5], [11, 9.5], [12, 14]], "#7a8a9a"), ring(8, 8, 6.4, .7, "#c0c8d0")])
add("misc", "trait_butterfly", "Social Butterfly", "Knows everyone's name, birthday and favourite colour. Never stops chatting.",
    [ell(5, 6, 3, 2.4, -20, 0, PINK), ell(11, 6, 3, 2.4, 20, 0, PINK), ell(5.5, 10.5, 2.2, 1.8, 20, 0, "#f28ac8"), ell(10.5, 10.5, 2.2, 1.8, -20, 0, "#f28ac8"), line([[8, 4], [8, 13]], 1, INK)])
add("misc", "trait_matchmaker", "Matchmaker", "Can't help setting people up. Has a list. Everyone is on it.",
    [heart(5.5, 7, 3.4, PINK), heart(10.5, 7, 3.4, RED), line([[3, 12.5], [13, 12.5]], .9, GOLD), poly([[12, 11], [14.5, 12.5], [12, 14]], GOLD)])
add("misc", "trait_sweettooth", "Sweet Tooth", "Lives for bread and anything baked. Works like a demon for a fresh loaf.",
    [ell(8, 9.5, 5.6, 3.6, 0, 0, "#c8842e"), ell(8, 8.6, 4.6, 2.6, 0, 0, "#e0a050"), line([[5.5, 8], [6.5, 9.5]], .6, "#f6e0b0"), line([[8, 7.5], [9, 9]], .6, "#f6e0b0"), line([[10.5, 8], [11.5, 9.5]], .6, "#f6e0b0")])
add("misc", "trait_survivalist", "Survivalist", "Has eaten bark, beetles and boot leather. Hunger barely slows them down.",
    [poly([[8, 2], [13, 13], [3, 13]], "#4a7a3a"), poly([[8, 6], [10.5, 13], [5.5, 13]], "#2a4a22"), rect(7.3, 13, 1.4, 1.2, "#8a5a2a")])
add("misc", "trait_homebody", "Homebody", "Happiest at home with someone to share it. Miserable sleeping rough.",
    [poly([[2.5, 8], [8, 3], [13.5, 8]], RED), rect(4, 8, 8, 6, "#f2c27a"), rect(7, 10, 2, 4, "#8a5a2a"), heart(8, 5.5, 2, PINK)])
add("misc", "trait_married", "Married", "Already spoken for. Comes as a pair, with twice the mouths to feed.",
    [ring(6, 9, 3.6, 1.2, GOLD), ring(10, 9, 3.6, 1.2, "#f2d870"), star(8, 3.5, 1.8, .7, 4, WHITE)])
add("misc", "trait_lighteater", "Light Eater", "Picks at their food like a sparrow. Somehow never seems to need more.",
    [ell(8, 10, 6, 3, 0, 0, WHITE), ell(8, 10, 6, 3, 0, .7, INK), circ(8, 9.5, 1, "#f28a1c"), line([[12.5, 3], [12.5, 8]], .8, "#9a9a9a"), line([[3.5, 3], [3.5, 8]], .8, "#9a9a9a")])

# What every trait DOES in the game (read by the web build's TraitFX). Keys:
#  job:{lumber,farm,build,cook,research} work bonus  work: all jobs  teach: bonus to others on the same job
#  loner: bonus when nobody else has their job  home: bonus when sharing a home (penalty when homeless)
#  eat: food needed x  raw / meal: nutrition from raw food / meals x  starve: extra days before starving  picky: won't eat raw food
#  care: housemates last a day longer without food  cannibal: fed when someone dies
#  talk: relationship +n per chat  talk_often: chats x as often  loss / gain: relationship changes x  peace: nobody in their chats loses relationship
#  love_gain: falls in love x as fast  charm: others fall for them x as fast  partners: how many partners  matchmaker: pushes chat partners' crushes along
#  awake: "always" | "night"  finds: {resource:[min,max]} each morning  lucky / fumble: chance of a double / wasted day's work
#  extra_tree: chance of felling a second tree  wants: always asks for this food  boost / request: food-request boost / chance x  detect: spots infected visitors
FX = {
 "trait_gay": ({}, "Dates their own gender."), "trait_bi": ({}, "Dates anyone."), "trait_ace": ({}, "Never falls in love; can't be flirted with."),
 "trait_unemployed": ({"talk_often": 1.4}, "Plenty of time to chat: talks 40% more often."),
 "trait_soldier": ({"job": {"lumber": .3, "build": .2, "mine": .2}, "starve": 1}, "Lumber +30%, building +20%, mining +20%, lasts a day longer without food."),
 "trait_chef": ({"job": {"cook": .5}, "meal": 1.15}, "Cooking +50%, gets 15% more from meals."),
 "trait_nurse": ({"care": 1, "job": {"doctor": .5}}, "Housemates last a day longer without food; doctoring +50%."),
 "trait_clerk": ({"job": {"research": .4, "build": .1}}, "Research +40%, building +10%."),
 "trait_farmer": ({"job": {"farm": .5}}, "Farming +50%."),
 "trait_influencer": ({"talk_often": 1.5, "charm": 1.2, "work": -.1}, "Chats 50% more, others fall for them 20% faster, works 10% less."),
 "trait_monk": ({"eat": .8, "loss": .5}, "Eats 20% less, relationship losses halved."),
 "trait_strong": ({"job": {"lumber": .3, "build": .3, "mine": .3}}, "Lumber, building and mining +30%."),
 "trait_frail": ({"starve": -1, "job": {"lumber": -.3}}, "Starves a day sooner, lumber -30%."),
 "trait_athletic": ({"job": {"lumber": .15, "farm": .15}}, "Lumber and farming +15%."),
 "trait_gorgeous": ({"charm": 1.4}, "Others fall for them 40% faster."),
 "trait_ironstomach": ({"raw": 1.5}, "Gets 50% more from raw food."),
 "trait_metabolism": ({"starve": -1}, "Starves a day sooner."),
 "trait_clumsy": ({"fumble": .15}, "15% chance a day's work is wasted."),
 "trait_charming": ({"talk": 2, "charm": 1.2}, "+2 relationship per chat, others fall for them 20% faster."),
 "trait_shy": ({"talk_often": .6}, "Chats 40% less often."),
 "trait_genius": ({"job": {"research": .5, "build": .15}}, "Research +50%, building +15%."),
 "trait_lazy": ({"fumble": .1}, "10% chance they nap through a day's work."),
 "trait_workaholic": ({"work": .2, "talk_often": .7}, "Works 20% harder, chats 30% less."),
 "trait_hothead": ({"loss": 1.5}, "Relationship losses x1.5."),
 "trait_empath": ({"talk": 2}, "+2 relationship per chat."),
 "trait_paranoid": ({"gain": .7}, "Relationships grow 30% slower."),
 "trait_cannibal": ({"cannibal": 1, "talk": -1}, "Fed for days when someone dies. -1 relationship per chat."),
 "trait_polygamist": ({"partners": 3}, "Can have up to 3 partners."),
 "trait_fertile": ({"charm": 1.15}, "Others fall for them 15% faster."),
 "trait_infertile": ({"work": .1}, "Works 10% harder."),
 "trait_accident": ({"request": .5}, "Asks for things half as often."),
 "trait_christian": ({"meal": 1.1}, "Grace before meals: meals give 10% more."),
 "trait_muslim": ({"starve": 1}, "Used to fasting: lasts a day longer without food."),
 "trait_sikh": ({"teach": .1}, "Seva: everyone on their job works 10% harder."),
 "trait_atheist": ({"job": {"research": .3}}, "Research +30%."),
 "trait_anarchist": ({"work": -.1, "loner": .3}, "Works 10% less, but 30% more with nobody else on their job."),
 "trait_communist": ({"teach": .15}, "Everyone on their job works 15% harder."),
 "trait_capitalist": ({"request": 1.5, "boost": 1.5}, "Asks for food 50% more often, works 50% harder when they get it."),
 "trait_monarchist": ({"loss": .7}, "Relationship losses x0.7."),
 "trait_chaosist": ({"lucky": .15, "fumble": .1}, "15% chance of a double day's work, 10% of a wasted one."),
 "trait_woke": ({"talk": 1, "loss": 1.2}, "+1 relationship per chat, losses x1.2."),
 "trait_animallover": ({"job": {"farm": .2}}, "Farming +20%."),
 "trait_animalhater": ({"finds": {"raw_meat": [0, 2]}}, "Traps small animals: 0-2 raw meat a day."),
 "trait_treehugger": ({"job": {"lumber": -.4, "farm": .3}}, "Lumber -40%, farming +30%."),
 "trait_alien": ({"job": {"research": .3}, "talk": -1}, "Research +30%, -1 relationship per chat (the alien talk)."),
 "trait_conspiracy": ({"gain": .8, "job": {"research": .2}}, "Relationships grow 20% slower, research +20%."),
 "trait_drama": ({"loss": 1.5, "gain": 1.5}, "Every relationship change x1.5."),
 "trait_ghosts": ({"job": {"research": .2}}, "Research +20%."),
 "trait_prankster": ({"loss": 1.3, "gain": 1.2}, "Relationship gains x1.2, losses x1.3."),
 "trait_romantic": ({"love_gain": 1.5}, "Falls in love 50% faster."),
 "trait_gymbro": ({"job": {"lumber": .25, "build": .15}, "eat": 1.1}, "Lumber +25%, building +15%, eats 10% more."),
 "trait_foodie": ({"meal": 1.3, "raw": .8}, "Meals give 30% more, raw food 20% less."),
 "trait_gossip": ({"talk_often": 1.4}, "Chats 40% more and spreads opinions."),
 "trait_cleanfreak": ({"job": {"cook": .2}}, "Cooking +20%."),
 "trait_nightowl": ({"awake": "night"}, "Asleep in the morning, up at midday and at night."),
 "trait_daredevil": ({"lucky": .1, "job": {"lumber": .2}}, "Lumber +20%, 10% chance of a double day's work."),
 "trait_superstitious": ({"lucky": .1}, "10% chance of a double day's work."),
 "trait_pirate": ({"finds": {"timber": [2, 8]}}, "Scavenges 2-8 timber a day."),
 "trait_detective": ({"detect": 1}, "Spots infected visitors at the gate."),
 "trait_rockstar": ({"talk_often": 1.3, "work": -.1}, "Chats 30% more, works 10% less."),
 "trait_greenthumb": ({"job": {"farm": .6}}, "Farming +60%."),
 "trait_woodsman": ({"extra_tree": .4}, "40% chance to fell a second tree."),
 "trait_picky": ({"picky": 1}, "Won't eat raw food unless starving."),
 "trait_forager": ({"finds": {"lettuce": [1, 3], "carrot": [0, 2]}}, "Finds 1-3 lettuce and 0-2 carrots a day."),
 "trait_packrat": ({"finds": {"timber": [3, 8]}}, "Finds 3-8 timber a day."),
 "trait_storyteller": ({"talk": 3}, "+3 relationship per chat."),
 "trait_peacemaker": ({"peace": 1}, "Nobody loses relationship in their chats."),
 "trait_grudge": ({"loss": 2, "gain": .7}, "Relationship losses x2, gains x0.7."),
 "trait_insomniac": ({"awake": "always", "work": -.15}, "Never sleeps, works 15% less."),
 "trait_lucky": ({"lucky": .25}, "25% chance of a double day's work."),
 "trait_butterfingers": ({"fumble": .2}, "20% chance a day's work is wasted."),
 "trait_handy": ({"job": {"build": .6}}, "Building +60%."),
 "trait_teacher": ({"teach": .2}, "Everyone on their job works 20% harder."),
 "trait_loner": ({"loner": .4, "talk_often": .5}, "Works 40% harder when nobody else has their job; chats half as often."),
 "trait_butterfly": ({"talk_often": 2}, "Chats twice as often."),
 "trait_matchmaker": ({"matchmaker": 1}, "People they chat with fall harder for their crushes."),
 "trait_sweettooth": ({"wants": "bread", "boost": 1.5}, "Always asks for bread; works 50% harder when they get it."),
 "trait_survivalist": ({"starve": 2}, "Lasts 2 days longer without food."),
 "trait_homebody": ({"home": .35}, "Works 35% harder sharing a home, 35% less when homeless."),
 "trait_lighteater": ({"eat": .7}, "Eats 30% less."),
 "trait_married": ({"married": 1, "love_gain": .3}, "You start the game with your spouse (from your field if possible). Rarely falls for anyone else."),
}
for t in T:
    f, txt = FX[t["id"]]; t["fx"] = f; t["fx_text"] = txt

def score(st):

    return st.get("social", 0) + st.get("drive", 0) + st.get("combat", 0) + st.get("looks", 0) + st.get("health", 0) - st.get("hunger", 0)

bad = [(t["id"], score(t["stats"])) for t in T if score(t["stats"]) != 0]
assert not bad, f"unbalanced traits: {bad}"
assert len(T) == 81, len(T)
assert all(t["fx_text"] for t in T)
assert not [t["id"] for t in T if t["category"] == "misc" and t["id"] in NEW_MISC and t["stats"]]
for t in T:
    words = len(t["desc"].replace(". ", ".|").split("|"))
    assert words <= 3, t["id"]

out = {
    "default": "",
    "slots": 4,
    "stats": ["social", "drive", "combat", "looks", "hunger", "health", "fertility"],
    "stat_names": {"social": "Social", "drive": "Drive", "combat": "Combat", "looks": "Looks", "hunger": "Hunger", "health": "Health", "fertility": "Fertility"},
    "note": "Generated by tools/make_traits.py. Each trait balances: social+drive+combat+looks+health-hunger == 0. Hunger is a cost (higher = gets hungry faster). Exclusive categories allow one trait each.",
    "categories": CATEGORIES,
    "conflicts": [["trait_strong", "trait_frail"], ["trait_fertile", "trait_infertile"], ["trait_fertile", "trait_monk"], ["trait_fertile", "trait_accident"],
                   ["trait_charming", "trait_shy"], ["trait_lazy", "trait_workaholic"], ["trait_monk", "trait_polygamist"], ["trait_ace", "trait_polygamist"],
                   ["trait_ironstomach", "trait_metabolism"], ["trait_animallover", "trait_animalhater"],
                   ["trait_insomniac", "trait_nightowl"], ["trait_loner", "trait_butterfly"], ["trait_picky", "trait_ironstomach"], ["trait_lucky", "trait_butterfingers"],
                   ["trait_peacemaker", "trait_grudge"], ["trait_lighteater", "trait_metabolism"]],
    "items": T,
    # plain-English lines shown at the bottom of a character card (TraitSystem.notes)
    "flag_text": {
        "charm_immune": "Cannot be charmed.", "hooks_up_with_everyone": "Hooks up with everyone.",
        "lectures_others": "Lectures everyone.", "befriends_animals": "Animals love them.",
        "scares_animals": "Animals avoid them.", "talks_to_trees": "Talks to trees.",
        "alien_contact": "Has met aliens.", "spreads_rumours": "Spreads rumours.",
        "causes_drama": "Causes drama.", "sees_ghosts": "Sees ghosts.", "pranks_others": "Pranks people.",
        "falls_in_love": "Falls in love easily.", "challenges_others": "Challenges everyone.",
        "accepts_dares": "Accepts any dare.", "hunts_treasure": "Hunts for treasure.",
        "investigates": "Investigates everything.", "plays_music": "Plays music.",
    },
    "no_fertility_text": "Cannot create offspring.",
}
p = pathlib.Path(__file__).resolve().parent.parent / "data" / "feature_definitions" / "traits.json"
p.write_text(json.dumps(out, indent=1))
print("wrote", p, len(T), "traits, all balanced")
