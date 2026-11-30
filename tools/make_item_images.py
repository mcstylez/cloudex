#!/usr/bin/env python3
"""Item pictures: real public-domain images (CC0 / Public Domain Mark, found through
Openverse), with the background removed and pixelated to 32x32 like handheld-game
item sprites (tools/item_images/process.py does the cut-out and pixelation).

  python3 tools/make_item_images.py <processed dir> <download dir>

copies the chosen sprites to assets/items/, writes data/game/item_images.json (the
web build embeds it) and docs/item-images/CREDITS.md (where every picture came from)."""
import json, sys, base64, shutil, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
# item id -> processed candidate name (<search>_<n>)
PICKS = json.loads((root / "tools" / "item_images" / "picks.json").read_text())
px, dl = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
cands = json.loads((px / "cands.json").read_text()); meta = json.loads((dl / "meta.json").read_text())
byname = {c["name"]: c for v in cands.values() for c in v}
out, credits = {}, ["# Item pictures", "", "Every item picture is a real photo or illustration in the public domain (CC0 or the Public Domain Mark), found through [Openverse](https://openverse.org).",
                    "The background was removed and it was pixelated to 32 x 32 for the game (`tools/item_images/process.py`).", "", "| Item | Original | By | Licence | Source |", "|---|---|---|---|---|"]
(root / "assets" / "items").mkdir(parents=True, exist_ok=True)
for item, name in PICKS.items():
    src = px / (name + ".png"); dst = root / "assets" / "items" / (item + ".png"); shutil.copy(src, dst)
    out[item] = "data:image/png;base64," + base64.b64encode(dst.read_bytes()).decode()
    m = meta.get(byname[name]["id"], {}); lic = (m.get("license") or "").upper() + (" " + m["license_version"] if m.get("license_version") else "")
    credits.append(f"| {item} | {(m.get('title') or '').replace('|', '/')[:60]} | {(m.get('creator') or 'unknown').replace('|', '/')[:40]} | {lic} | [{m.get('source', '')}]({m.get('landing', '')}) |")
(root / "data" / "game" / "item_images.json").write_text(json.dumps(out, separators=(",", ":")))
(root / "docs" / "item-images").mkdir(parents=True, exist_ok=True); (root / "docs" / "item-images" / "CREDITS.md").write_text("\n".join(credits) + "\n")
print(len(out), "item pictures")
