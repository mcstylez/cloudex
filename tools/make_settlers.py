#!/usr/bin/env python3
"""Writes data/game/settlers.json: the weights the game uses to make random settlers (SettlerGen in
web/template.html). Everything is a weight, not a probability: bigger means more likely, 0 means never,
and a part left out of a table is never picked.

- names: first names by gender. Common names weigh more.
- looks: per gender, a weight for every head shape, hairstyle, brow, eye, nose, mouth, top and bottom,
  plus a chance (0-1) and weights for the optional bits (glasses, beards, hats...). Weights are tuned
  so random settlers look like people you'd draw on purpose: mostly natural hair colours, gentle
  sliders, no party hats or clown paint.
- elder: a share of settlers are older (grey hair, lines, more glasses).
- body: height / width as a mean and spread per gender (the slider range is -5..5).
- traits: how many (1-4) and how likely each category is; a few odd traits are made rarer.
- avoid: combinations that clip or look wrong (tall hair under a hat, dresses with skirts...).
"""
import json, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent

def W(s):
    """'a 3, b 1' -> {"a": 3, "b": 1}"""
    out = {}
    for part in s.split(","):
        k, v = part.split()
        out[k] = float(v)
    return out

NAMES = {
    "male": W("""James 9, Jack 9, Oliver 8, Harry 7, Thomas 7, William 7, Daniel 7, Sam 7, Joe 6, Ben 6, Leo 6, Noah 6, Charlie 6,
        George 6, Alfie 5, Ethan 5, Lucas 5, Max 5, Liam 5, Henry 5, Adam 5, Ryan 5, Matt 5, Owen 4, Felix 4, Theo 4, Hugo 4,
        Isaac 4, Toby 4, Finn 4, Arlo 3, Rory 3, Callum 3, Jamal 3, Marcus 3, Andre 3, Dev 3, Ravi 3, Arjun 3, Omar 3, Yusuf 3,
        Tariq 2, Kofi 2, Kwame 2, Mateo 3, Diego 3, Marco 3, Luca 3, Javier 2, Rafael 2, Kenji 2, Hiro 2, Wei 2, Minh 2, Jin 2,
        Mikhail 2, Ivan 2, Pavel 1, Sven 2, Lars 1, Pierre 1, Seamus 2, Declan 2, Ewan 2, Fergus 1, Rhys 2, Dylan 3, Gareth 1,
        Frank 2, Walter 1, Earl 1, Clive 1, Barry 1, Nigel 1, Stanley 1, Gus 2, Hank 1, Otis 2, Abe 1, Ezra 2, Jude 2, Silas 2"""),
    "female": W("""Olivia 9, Amelia 9, Isla 8, Ava 8, Emily 8, Sophie 8, Grace 7, Lily 7, Ella 7, Mia 7, Chloe 7, Ruby 6, Evie 6,
        Freya 6, Poppy 6, Daisy 5, Alice 6, Hannah 5, Lucy 6, Rosie 5, Holly 4, Jess 5, Kate 5, Megan 4, Zoe 5, Maya 5, Ivy 5,
        Clara 4, Nadia 4, Elsie 4, Hana 3, Iris 4, Nora 4, Esme 3, Mabel 3, Willow 3, Hazel 3, Luna 4, Aisha 3, Amara 3, Zara 3,
        Fatima 2, Leila 3, Yasmin 3, Priya 3, Anika 2, Meera 2, Sofia 4, Lucia 3, Camila 2, Elena 3, Ines 2, Yuki 2, Mei 2,
        Sakura 1, Linh 2, Soo-ah 1, Anya 2, Katya 2, Ingrid 1, Astrid 2, Margot 2, Celine 1, Niamh 2, Siobhan 1, Ffion 2, Cerys 2,
        Imani 2, Adaeze 1, Nia 2, Thandi 1, Peggy 1, Doris 1, Mavis 1, Joan 1, Edith 1, Bea 2, Dot 1, Jo 2, Sam 1, Frankie 1"""),
}

# ---------------------------------------------------------------- faces and clothes, by gender
HEAD = {
    "male": W("head_classic 6, head_gentle 5, head_softoval 5, head_mildsquare 7, head_slim 3, head_broad 5, head_roundchin 4, head_round 3, head_oval 4, head_pointed 1, head_square 5, head_wide 2, head_narrow 2, head_heart 1, head_pear 1, head_long 3, head_diamond 2, head_softsq 5, head_egg 2, head_baby 1"),
    "female": W("head_classic 6, head_gentle 7, head_softoval 8, head_mildsquare 2, head_slim 5, head_broad 1, head_roundchin 5, head_round 4, head_oval 7, head_pointed 2, head_square 1, head_wide 1, head_narrow 3, head_heart 7, head_pear 1, head_long 2, head_diamond 3, head_softsq 3, head_egg 2, head_baby 2"),
}
HAIR = {
    "male": W("hair_classic 8, hair_sideswept 7, hair_messy 6, hair_bowl 2, hair_long 0.2, hair_ponytail 0.3, hair_medium 3, hair_spiky 4, hair_curly 4, hair_afro 3, hair_buzz 7, hair_bald 3, hair_bun 0.3, hair_longside 0.3, hair_centre 4, hair_mohawk 1, hair_slick 5, hair_wavy 1, hair_topknot 1, hair_shaggy 4, hair_tufted 4, hair_scruffy 5, hair_cropfringe 5, hair_curlytop 4, hair_fluffy 3, hair_puffback 2, hair_mullet 2, hair_quiff 5, hair_undercut 5, hair_braids 0.5, hair_dreads 2, hair_pompadour 3"),
    "female": W("hair_classic 2, hair_sideswept 4, hair_messy 3, hair_bowl 1, hair_long 3, hair_ponytail 8, hair_medium 7, hair_spiky 1, hair_bob 7, hair_curly 6, hair_afro 4, hair_buzz 1, hair_twintails 2, hair_bun 6, hair_longside 3, hair_centre 5, hair_slick 1, hair_pixie 5, hair_hime 3, hair_wavy 8, hair_topknot 3, hair_shaggy 3, hair_twinbuns 2, hair_tufted 1, hair_scruffy 1, hair_cropfringe 3, hair_curlytop 3, hair_fluffy 4, hair_puffback 3, hair_mullet 1, hair_quiff 1, hair_undercut 2, hair_braids 5, hair_dreads 2, hair_pompadour 1, hair_highpony 6, hair_afropuffs 3"),
}
BROWS = {
    "male": W("brow_classic 8, brow_thin 1, brow_thick 6, brow_straight 6, brow_arched 1, brow_angled 5, brow_angry 1, brow_worried 2, brow_short 4, brow_bushy 4, brow_tapered 2, brow_round 2, brow_flatthin 2, brow_block 4, brow_dot 0.5, brow_sharp 3, brow_wavy 1, brow_soft 3, brow_unibrowish 0.5, brow_raised 2, brow_scruffy 4, brow_lowflat 4"),
    "female": W("brow_classic 6, brow_thin 7, brow_thick 2, brow_straight 3, brow_arched 8, brow_angled 3, brow_angry 0.5, brow_worried 2, brow_short 2, brow_bushy 1, brow_tapered 7, brow_round 5, brow_flatthin 4, brow_block 1, brow_dot 0.5, brow_sharp 3, brow_wavy 3, brow_soft 6, brow_raised 4, brow_scruffy 0.5, brow_lowflat 1"),
}
# eyes that read as shut (mii04, happy, content, line, glare, wink) or odd (heavy, sleepy, tired, surprised, dots) are kept rare
_eyes_common = "eye_mii01 5, eye_mii02 5, eye_mii03 4, eye_mii04 0.2, eye_mii05 4, eye_mii06 4, eye_mii07 4, eye_mii08 3, eye_mii09 4, eye_mii10 3, eye_round 3, eye_happy 0.3, eye_content 0.3, eye_sleepy 0.3, eye_tired 0.2, eye_droopy 1, eye_halfmoon 1, eye_wide 2, eye_smalliris 1, eye_surprised 0.1, eye_sad 0.5, eye_dot 0.3, eye_tinydot 0.1, eye_line 0.1, eye_wink 0.1, eye_angry 0.3, eye_glare 0.1"
EYES = {
    "male": W(_eyes_common + ", eye_neutral 6, eye_narrow 4, eye_sharp 3, eye_heavy 0.3, eye_almond 3, eye_bright 2, eye_cat 1, eye_bigiris 1, eye_upturned 1, eye_sparkle 0.5"),
    "female": W(_eyes_common + ", eye_neutral 3, eye_narrow 1, eye_sharp 2, eye_heavy 0.2, eye_almond 6, eye_lashes 8, eye_bright 5, eye_cat 3, eye_bigiris 3, eye_upturned 3, eye_sparkle 4"),
}
_nose = "nose_curve 5, nose_hook 2, nose_short 5, nose_point 3, nose_u 5, nose_long 2, nose_dot 3, nose_nostril 3, nose_wide 3, nose_angle 4, nose_bridge 3, nose_bulb 1, nose_check 4, nose_l 4, nose_round 4"
NOSE = {"male": W(_nose + ", nose_button 4, nose_tiny 2, nose_snub 2"), "female": W(_nose + ", nose_button 7, nose_tiny 6, nose_snub 5")}
_mouth = "mouth_smile 8, mouth_straight 5, mouth_frown 1, mouth_wide 3, mouth_grin 4, mouth_open 2, mouth_o 1, mouth_smirk 4, mouth_smirk2 3, mouth_cat 2, mouth_laugh 2, mouth_teeth 3, mouth_tiny 2, mouth_wave 1, mouth_smileends 5, mouth_flat_open 1, mouth_buck 1, mouth_tongue 0.5, mouth_d 1, mouth_thin 4, mouth_triangle 0.5"
MOUTH = {"male": W(_mouth + ", mouth_pout 1"), "female": W(_mouth + ", mouth_pout 3, mouth_lipstick 7")}
TOPS = {
    "male": W("top_plain 6, top_striped 4, top_graphic 4, top_polo 4, top_longsleeve 5, top_buttonup 5, top_hawaiian 1, top_football 2, top_basketball 1, top_tank 2, top_hoodie 5, top_ziphoodie 4, top_sweatshirt 4, top_tracksuit 2, top_denim 3, top_leather 2, top_bomber 3, top_puffer 3, top_cardigan 2, top_knit 3, top_suit 1, top_overalls 2, top_military 2"),
    "female": W("top_plain 5, top_striped 5, top_graphic 3, top_polo 2, top_longsleeve 5, top_buttonup 4, top_hawaiian 1, top_football 1, top_tank 3, top_hoodie 5, top_ziphoodie 3, top_sweatshirt 4, top_tracksuit 1, top_denim 3, top_leather 2, top_bomber 2, top_puffer 3, top_cardigan 5, top_knit 4, top_suit 1, top_casualdress 4, top_summerdress 3, top_gothdress 1, top_overalls 2, top_military 1"),
}
BOTTOMS = {
    "male": W("bottom_trousers 6, bottom_jeans 8, bottom_belted 3, bottom_check 1"),
    "female": W("bottom_trousers 4, bottom_jeans 7, bottom_belted 2, bottom_check 1, bottom_skirt 5, bottom_pleated 3"),
}

# ---------------------------------------------------------------- optional extras: chance, then which
def extra(chance, weights, both=None):
    return {"chance": chance, "w": W(weights)}
EXTRAS = {
    "male": {
        "glasses": extra(.16, "glasses_round 4, glasses_square 5, glasses_thick 2, glasses_sun 1"),
        "beard": extra(.34, "beard_full 5, beard_goatee 4, beard_chinstrap 2, beard_stubble 7, beard_soul 1, beard_short 6, beard_viking 1, beard_mutton 1, beard_anchor 2, beard_circle 3, beard_neck 1, beard_stubblefull 5, beard_gradient 3"),
        "mustache": extra(.2, "mustache_classic 6, mustache_thin 3, mustache_walrus 2, mustache_curl 1, mustache_horseshoe 2, mustache_handlebar 1, mustache_chevron 4, mustache_wispy 2"),
        "hat": extra(.12, "hat_cap 4, hat_baseball 5, hat_beanie 6, hat_bowler 1, hat_sunhat 2, hat_headband 1, hat_hardhat 1"),
        "cheeks": extra(.12, "cheeks_rosy 4, cheeks_blush 1, cheeks_freckles 4, cheeks_both 1, cheeks_lines 1"),
        "mole": extra(.08, "mole_dot 1"),
        "wrinkles": extra(.1, "wrinkle_forehead 3, wrinkle_crowsfeet 2, wrinkle_smile 3, wrinkle_bags 2, wrinkle_frown 1, wrinkle_cheek 1, wrinkle_dimples 2, wrinkle_chin 1"),
        "markings": extra(.07, "mark_scar_eye 2, mark_scar_cheek 3, mark_stitches 1, mark_plaster 2"),
        "tattoo": extra(.04, "tattoo_tear 1, tattoo_star 1, tattoo_dots 1, tattoo_tribal 1, tattoo_cross 1"),
        "backpack": extra(.2, "pack_hiking 4, pack_school 2"),
    },
    "female": {
        "glasses": extra(.16, "glasses_round 6, glasses_square 4, glasses_thick 1, glasses_sun 1"),
        "hat": extra(.1, "hat_cap 2, hat_baseball 3, hat_beanie 6, hat_bowler 1, hat_sunhat 4, hat_headband 3"),
        "cheeks": extra(.3, "cheeks_rosy 4, cheeks_blush 6, cheeks_freckles 5, cheeks_both 2, cheeks_lines 0.5"),
        "mole": extra(.1, "mole_dot 1"),
        "wrinkles": extra(.08, "wrinkle_crowsfeet 2, wrinkle_smile 3, wrinkle_bags 1, wrinkle_dimples 4, wrinkle_chin 1"),
        "markings": extra(.05, "mark_scar_eye 1, mark_scar_cheek 2, mark_plaster 2, mark_bindi 1"),
        "tattoo": extra(.03, "tattoo_tear 1, tattoo_star 1, tattoo_heart 2, tattoo_dots 1"),
        "backpack": extra(.2, "pack_hiking 4, pack_school 2"),
    },
}

# ---------------------------------------------------------------- colours
NATURAL_HAIR = "#1b1512 8, #3a2416 8, #5b3a20 7, #7a4a22 6, #8a5a2a 5, #9b6030 4, #c47a1e 3, #c08a48 3, #e3c279 3, #f1e1b0 2, #7b2a1c 2, #b5452a 2"
COLOURS = {
    "skin": W("#ffe6cf 1, #fad7b7 1, #f6c9a0 1, #eab48a 1, #d99a6c 1, #c0825a 1, #a4683f 1, #87522f 1, #6c3f22 1, #4e2c18 1, #ffd9c8 1, #f2d6b4 1"),
    "hair": {"male": W(NATURAL_HAIR + ", #2b3b6b 0.3, #3e6b3a 0.2, #7e3c8c 0.3, #d8648c 0.2"),
             "female": W(NATURAL_HAIR + ", #2b3b6b 0.4, #3e6b3a 0.2, #7e3c8c 0.5, #d8648c 0.8")},
    "eyes": W("#1b1b1b 4, #5a5a5a 2, #6b4224 8, #8a6a2a 4, #4f8a3a 3, #2f74d8 4, #3aa0e0 3, #6d4fb8 0.3, #2f9c8c 1"),
    "lips": {"male": W("#1a1412 8, #8a4a32 2"), "female": W("#1a1412 4, #c8462e 2, #e2707a 3, #a23050 2, #d9763e 1, #8a4a32 2")},
    "lipstick": W("#c8462e 3, #e2707a 3, #a23050 3, #8a4a32 1"),
    "tops": {"male": W("#f4f4ee 4, #e0302a 3, #f28a1c 2, #f2d02c 1, #8ad040 2, #2a9a3a 3, #3ab0e0 4, #2a50c0 4, #7a40c0 1, #e06ab0 0.5, #7a4a22 3, #2a2a30 4"),
             "female": W("#f4f4ee 4, #e0302a 3, #f28a1c 2, #f2d02c 2, #8ad040 2, #2a9a3a 2, #3ab0e0 4, #2a50c0 3, #7a40c0 3, #e06ab0 4, #7a4a22 2, #2a2a30 3")},
    "trousers": W("#2a2a30 5, #3a3f5a 4, #4a3626 3, #5a5a5a 2, #2a4a8a 6, #6a5a3a 2, #e8e4d8 1, #3a4a2a 2"),
    "hats": W("#e0302a 3, #2a50c0 3, #2a9a3a 2, #f2d02c 1, #f28a1c 2, #7a40c0 1, #e06ab0 1, #2a2a30 4, #f4f4ee 2, #7a4a22 3, #c49a2c 2, #3ab0e0 3"),
    "glasses": W("#1b1512 6, #5a3a20 3, #8a5a2a 2, #c49a2c 2, #2a50c0 1, #e0302a 0.5"),
    "packs": W("#e0302a 2, #2a50c0 3, #2a9a3a 3, #f28a1c 2, #5a6238 3, #2a2a30 2"),
}

# gentle Mii-style sliders: [min, max] (whole steps), per gender
SLIDERS = {
    "male": {"eyes": {"scale": [-1, 1], "spacing": [-1, 1], "y": [-1, 1], "asym": [0, 1]}, "eyebrows": {"y": [-1, 1], "asym": [0, 2], "rot": [-1, 1]},
             "nose": {"scale": [-1, 1], "y": [-1, 1]}, "mouth": {"scale": [-1, 1], "y": [-1, 1], "rot": [0, 0]}},
    "female": {"eyes": {"scale": [0, 2], "spacing": [-1, 1], "y": [-1, 1], "asym": [0, 1]}, "eyebrows": {"y": [-1, 1], "asym": [0, 1], "rot": [-1, 1]},
               "nose": {"scale": [-2, 0], "y": [-1, 1]}, "mouth": {"scale": [-1, 1], "y": [-1, 1], "rot": [0, 0]}},
}
BODY = {"male": {"height": [1.2, 1.5], "width": [.6, 1.4], "depth": [.3, 1.0]}, "female": {"height": [-.8, 1.4], "width": [-.9, 1.2], "depth": [-.4, 1.0]}}

ELDER = {"chance": .15, "hair": W("#8c8a86 5, #d9d6cf 6, #f1e1b0 1, #3a2416 1"), "wrinkles": .8,
         "wrinkle_w": W("wrinkle_forehead 3, wrinkle_crowsfeet 4, wrinkle_smile 3, wrinkle_bags 3, wrinkle_aged 4"), "glasses": .45,
         "hair_bonus": W("hair_bald 4, hair_classic 2, hair_bun 3, hair_curly 3, hair_bob 2")}

# ---------------------------------------------------------------- traits
TRAITS = {
    "count": {"1": 15, "2": 35, "3": 32, "4": 18},
    "categories": {"job": 30, "sexuality": 6, "body": 14, "mind": 16, "misc": 20, "quirk": 18, "ideology": 8},
    "never": ["trait_married"],
    "rare": {"trait_cannibal": .15, "trait_alien": .4, "trait_ghosts": .5, "trait_pirate": .4, "trait_chaosist": .4, "trait_accident": .5},
}

# hats sit badly on tall or wide hair; dresses don't go with skirts or trousers showing (they hide them anyway)
AVOID = {
    "hat_hair": ["hair_afro", "hair_afropuffs", "hair_twinbuns", "hair_mohawk", "hair_bun", "hair_topknot", "hair_highpony", "hair_pompadour", "hair_quiff", "hair_spiky", "hair_twintails"],
    "beard_needs_mustache_chance": .5,   # with a full beard, half the time a matching moustache
}

# blonde and red hair are rare on the darkest skin tones (the weights for those colours are multiplied by "factor")
HAIR_SKIN = {"dark_skin": ["#a4683f", "#87522f", "#6c3f22", "#4e2c18"], "light_hair": ["#c08a48", "#e3c279", "#f1e1b0", "#7b2a1c", "#b5452a", "#c47a1e"], "factor": .12}

out = {"hair_skin": HAIR_SKIN, "names": NAMES, "gender_female": .5, "looks": {"head": HEAD, "hair": HAIR, "eyebrows": BROWS, "eyes": EYES, "nose": NOSE, "mouth": MOUTH, "top": TOPS, "bottom": BOTTOMS},
       "extras": EXTRAS, "colours": COLOURS, "sliders": SLIDERS, "body": BODY, "elder": ELDER, "traits": TRAITS, "avoid": AVOID,
       "visitor_chance": .35}
p = ROOT / "data" / "game" / "settlers.json"
p.write_text(json.dumps(out, indent=1, ensure_ascii=False))
print("wrote", p, sum(len(v) for v in NAMES.values()), "names")
