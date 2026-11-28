#!/usr/bin/env python3
"""Builds web/character-creator.html from web/template.html by embedding the
shared feature definitions and palettes (the same JSON the Godot project uses)."""
import json, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
defs = root / "data" / "feature_definitions"
data = {}
for name in ["head_shapes", "eyes", "eyebrows", "noses", "mouths", "hairstyles"]:
    data[name] = json.loads((defs / f"{name}.json").read_text())
for k, v in json.loads((defs / "accessories.json").read_text()).items():
    data[k] = v
data["palettes"] = json.loads((root / "data" / "palettes" / "palettes.json").read_text())
tpl = (root / "web" / "template.html").read_text()
out = tpl.replace("/*__DATA__*/null", json.dumps(data, separators=(",", ":")))
(root / "web" / "character-creator.html").write_text(out)
print("wrote web/character-creator.html", len(out), "bytes")
