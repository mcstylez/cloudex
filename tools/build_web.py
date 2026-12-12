#!/usr/bin/env python3
"""Builds web/character-creator.html from web/template.html by embedding the
shared feature definitions and palettes (the same JSON the Godot project uses)."""
import json, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
defs = root / "data" / "feature_definitions"
data = {}
for name in ["head_shapes", "eyes", "eyebrows", "noses", "mouths", "hairstyles", "traits"]:
    data[name] = json.loads((defs / f"{name}.json").read_text())
for multi in ["accessories.json", "clothing.json"]:
    for k, v in json.loads((defs / multi).read_text()).items():
        data[k] = v
# pixel icons are shared with the Godot UI (string art in scripts/ui/Icons.gd)
import re
icons_src = (root / "scripts" / "ui" / "Icons.gd").read_text()
def grab(name):
    start = icons_src.index("const %s := {" % name) + len("const %s := " % name)
    depth, i = 0, start
    while True:
        ch = icons_src[i]
        depth += ch == "{"
        depth -= ch == "}"
        i += 1
        if depth == 0:
            break
    body = re.sub(r",(\s*[\]}])", r"\1", icons_src[start:i])
    return json.loads(body)
data["icons"] = {"tab": grab("TAB"), "adj": grab("ADJ")}
# intro cinematic: slide texts + the rendered images (base64 jpg)
import base64
intro = json.loads((root / "data" / "cinematics" / "intro.json").read_text())
for sl in intro["slides"]:
    img = root / sl["image"].replace("res://", "")
    sl["image"] = "data:image/jpeg;base64," + base64.b64encode(img.read_bytes()).decode()
data["intro"] = intro
data["wallpapers"] = {w[0]: "data:image/jpeg;base64," + base64.b64encode((root / "assets" / "wallpapers" / (w[0] + ".jpg")).read_bytes()).decode()
                      for w in json.loads((root / "data" / "game" / "homestead.json").read_text())["wallpapers"]}
data["meshes"] = json.loads((root / "data" / "game" / "meshes.json").read_text())
# item pictures: public-domain images, pixelated with the background removed (docs/item-images, tools/make_item_images.py)
ii = root / "data" / "game" / "item_images.json"
data["item_images"] = json.loads(ii.read_text()) if ii.exists() else {}
data["social"] = json.loads((root / "data" / "game" / "social.json").read_text())
data["visitors"] = json.loads((root / "data" / "game" / "visitors.json").read_text())
data["settlers"] = json.loads((root / "data" / "game" / "settlers.json").read_text())
data["homestead"] = json.loads((root / "data" / "game" / "homestead.json").read_text())
data["palettes"] = json.loads((root / "data" / "palettes" / "palettes.json").read_text())
tpl = (root / "web" / "template.html").read_text()
out = tpl.replace("/*__DATA__*/null", json.dumps(data, separators=(",", ":")))
(root / "web" / "character-creator.html").write_text(out)
print("wrote web/character-creator.html", len(out), "bytes")
# --split DIR: a copy for publishing where the page must stay under 32 MiB: the biggest meshes go to DIR/meshes-extra.json
import sys
if "--split" in sys.argv:
    dest = pathlib.Path(sys.argv[sys.argv.index("--split") + 1]); dest.mkdir(parents=True, exist_ok=True)
    meshes = data["meshes"]; sizes = sorted(((len(json.dumps(v, separators=(",", ":"))), k) for k, v in meshes.items()), reverse=True)
    extra, moved = {}, 0
    for n, k in sizes:
        if len(out) - moved < 24_000_000: break
        extra[k] = meshes[k]; moved += n
    data["meshes"] = {k: v for k, v in meshes.items() if k not in extra}; data["meshes_extra"] = "meshes-extra.json"
    page = tpl.replace("/*__DATA__*/null", json.dumps(data, separators=(",", ":")))
    (dest / "index.html").write_text(page); (dest / "meshes-extra.json").write_text(json.dumps(extra, separators=(",", ":")))
    print("split:", len(page), "bytes page,", moved, "bytes of", len(extra), "meshes in meshes-extra.json")
