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

def score(st):
    return st.get("social", 0) + st.get("drive", 0) + st.get("combat", 0) + st.get("looks", 0) + st.get("health", 0) - st.get("hunger", 0)

bad = [(t["id"], score(t["stats"])) for t in T if score(t["stats"]) != 0]
assert not bad, f"unbalanced traits: {bad}"
assert len(T) == 40, len(T)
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
                   ["trait_ironstomach", "trait_metabolism"]],
    "items": T,
}
p = pathlib.Path(__file__).resolve().parent.parent / "data" / "feature_definitions" / "traits.json"
p.write_text(json.dumps(out, indent=1))
print("wrote", p, len(T), "traits, all balanced")
