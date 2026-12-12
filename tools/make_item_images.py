#!/usr/bin/env python3
"""Item pictures: real public-domain images (CC0 / Public Domain Mark, found through
Openverse), with the background removed and pixelated to 32x32 like handheld-game
item sprites (tools/item_images/process.py does the cut-out and pixelation).

  python3 tools/make_item_images.py <processed dir> <download dir>

copies the chosen sprites to assets/items/, writes data/game/item_images.json (the
web build embeds it) and docs/item-images/CREDITS.md (where every picture came from).
Picks whose candidate isn't in the given dirs keep their existing picture and credit,
so a new batch (e.g. weapons) can be added on its own. A pick can also be
{"from": "<candidate>", "tint": "gold"} to recolour a sprite."""
import json, sys, base64, shutil, pathlib, re
from PIL import Image
root = pathlib.Path(__file__).resolve().parent.parent
# item id -> processed candidate name (<search>_<n>)
SALVAGE = ["comet", "arc", "cinder", "sniper_rifle", "compact_smg", "service_pistol"]
DRAWN = ["assault_rifle", "rpg", *SALVAGE]
PICKS = json.loads((root / "tools" / "item_images" / "picks.json").read_text())
px, dl = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
cands = json.loads((px / "cands.json").read_text()); meta = json.loads((dl / "meta.json").read_text())
byname = {c["name"]: c for v in cands.values() for c in v}
old = json.loads((root / "data" / "game" / "item_images.json").read_text()) if (root / "data" / "game" / "item_images.json").exists() else {}
cred_f = root / "docs" / "item-images" / "CREDITS.md"
old_rows = {l.split("|")[1].strip(): l for l in (cred_f.read_text().splitlines() if cred_f.exists() else []) if l.startswith("| ") and not l.startswith("| Item")}
def gold(im):
    im = im.convert("RGBA"); px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a and (r, g, b) != (40, 28, 24):
                v = (r * .3 + g * .59 + b * .11) / 255; px[x, y] = (min(255, int(90 + 190 * v)), min(255, int(60 + 160 * v)), int(10 + 70 * v), a)
    return im
out, credits = {}, ["# Item pictures", "", "Every item picture is a real photo or illustration in the public domain (CC0 or the Public Domain Mark), found through [Openverse](https://openverse.org).",
                    "The background was removed and it was pixelated to 32 x 32 for the game (`tools/item_images/process.py`).", "", "| Item | Original | By | Licence | Source |", "|---|---|---|---|---|"]
(root / "assets" / "items").mkdir(parents=True, exist_ok=True)
for item, pick in PICKS.items():
    name, tint = (pick, None) if isinstance(pick, str) else (pick["from"], pick.get("tint"))
    if name not in byname:
        if item in old: out[item] = old[item]
        if item in old_rows: credits.append(old_rows[item])
        continue
    src = px / (name + ".png"); dst = root / "assets" / "items" / (item + ".png")
    if tint == "gold": gold(Image.open(src)).save(dst)
    else: shutil.copy(src, dst)
    out[item] = "data:image/png;base64," + base64.b64encode(dst.read_bytes()).decode()
    m = meta.get(byname[name]["id"], {}); lic = (m.get("license") or "").upper() + (" " + m["license_version"] if m.get("license_version") else "")
    credits.append(f"| {item} | {re.sub(r'<[^>]+>', '', m.get('title') or '').strip().replace('|', '/')[:60]} | {(m.get('creator') or 'unknown').replace('|', '/')[:40]} | {lic} | [{m.get('source', '')}]({m.get('landing', '')}) |" + (" (gold tint)" if tint else ""))
for item in DRAWN:   # sprites drawn by a script rather than cut from a photo
    out[item] = "data:image/png;base64," + base64.b64encode((root / "assets" / "items" / (item + ".png")).read_bytes()).decode()
    script = "salvage" if item in SALVAGE else item
    credits.append(f"| {item} | drawn for the game (tools/item_images/draw_{script}.py) | | | |")
(root / "data" / "game" / "item_images.json").write_text(json.dumps(out, separators=(",", ":")))
(root / "docs" / "item-images").mkdir(parents=True, exist_ok=True); (root / "docs" / "item-images" / "CREDITS.md").write_text("\n".join(credits) + "\n")
print(len(out), "item pictures")
